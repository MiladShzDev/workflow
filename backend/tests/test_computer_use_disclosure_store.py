import tempfile
import unittest

from agent.computer_use.data_envelope import (
    ComputerUseDataDirection,
    ComputerUseDataSensitivity,
)
from agent.computer_use.disclosure_service import ComputerUseDisclosureService
from agent.computer_use.disclosure_store import (
    ComputerUseDisclosureStore,
    DisclosureConflict,
)
from agent.computer_use.payload_store import ComputerUsePayloadStore


class ComputerUseDisclosureStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUseDisclosureStore(self.temp.name)
        self.identity = {
            "request_id": "request-1",
            "conversation_id": "c" * 32,
            "provider_id": "provider-a",
            "model_id": "model-a",
        }
        self.metadata = {
            **self.identity,
            "payload_ref": "opaque-ref",
            "source": "text:file:selection",
            "media_type": "text/plain",
            "byte_length": 7,
            "sha256": "a" * 64,
            "sensitivity": "confidential",
            "idempotency_key": "capture-1",
        }

    def tearDown(self):
        self.temp.cleanup()

    def _create(self):
        return self.store.create(**self.metadata)

    def test_create_requires_explicit_approval_and_binds_payload_metadata(self):
        record = self._create()
        self.assertEqual(record["status"], "pending_approval")
        self.assertEqual(record["payload_ref"], "opaque-ref")
        self.assertNotIn("idempotency_key", record)
        self.assertEqual(record["digest"], ComputerUseDisclosureStore.digest_payload(
            request_id=self.identity["request_id"],
            conversation_id=self.identity["conversation_id"],
            provider_id=self.identity["provider_id"],
            model_id=self.identity["model_id"],
            payload_ref="opaque-ref",
            source="text:file:selection",
            media_type="text/plain",
            byte_length=7,
            sha256="a" * 64,
            sensitivity="confidential",
        ))

    def test_create_rejects_media_mime(self):
        with self.assertRaises(ValueError):
            self.store.create(**dict(self.metadata, media_type="text/plain"))

    def test_exact_idempotent_create_returns_same_record(self):
        first = self._create()
        second = self._create()
        self.assertEqual(first["disclosure_id"], second["disclosure_id"])

    def test_idempotency_key_cannot_be_rebound(self):
        self._create()
        changed = dict(self.metadata, model_id="model-b")
        with self.assertRaises(DisclosureConflict):
            self.store.create(**changed)

    def test_decision_is_digest_bound_and_conflict_safe(self):
        record = self._create()
        with self.assertRaises(DisclosureConflict):
            self.store.decide(record["disclosure_id"], decision="approved", expected_digest="b" * 64)
        approved = self.store.decide(
            record["disclosure_id"], decision="approved", expected_digest=record["digest"]
        )
        self.assertEqual(approved["status"], "approved")
        with self.assertRaises(DisclosureConflict):
            self.store.decide(
                record["disclosure_id"], decision="rejected", expected_digest=record["digest"]
            )

    def test_release_requires_approval_and_exact_destination(self):
        record = self._create()
        with self.assertRaises(DisclosureConflict):
            self.store.claim_release(
                record["disclosure_id"], expected_digest=record["digest"], **self.identity
            )
        self.store.decide(record["disclosure_id"], decision="approved", expected_digest=record["digest"])
        with self.assertRaises(DisclosureConflict):
            self.store.claim_release(
                record["disclosure_id"], expected_digest=record["digest"],
                request_id="request-1", conversation_id="c" * 32,
                provider_id="other-provider", model_id="model-a",
            )

    def test_release_is_one_time_and_terminal_outcome_is_bound_to_claim(self):
        record = self._create()
        self.store.decide(record["disclosure_id"], decision="approved", expected_digest=record["digest"])
        claim = self.store.claim_release(
            record["disclosure_id"], expected_digest=record["digest"], **self.identity
        )
        self.assertEqual(claim["status"], "releasing")
        with self.assertRaises(DisclosureConflict):
            self.store.claim_release(
                record["disclosure_id"], expected_digest=record["digest"], **self.identity
            )
        finished = self.store.finish_release(
            record["disclosure_id"], release_id=claim["release_id"],
            outcome="released", result_code="payload_released",
        )
        self.assertEqual(finished["status"], "released")
        self.assertEqual(self.store.finish_release(
            record["disclosure_id"], release_id=claim["release_id"],
            outcome="released", result_code="payload_released",
        )["status"], "released")

    def test_interrupted_release_recovers_to_unknown_without_replay(self):
        record = self._create()
        self.store.decide(record["disclosure_id"], decision="approved", expected_digest=record["digest"])
        self.store.claim_release(
            record["disclosure_id"], expected_digest=record["digest"], **self.identity
        )
        self.assertEqual(self.store.recover_interrupted_releases(), 1)
        self.assertEqual(self.store.get(record["disclosure_id"])["status"], "unknown")
        with self.assertRaises(DisclosureConflict):
            self.store.claim_release(
                record["disclosure_id"], expected_digest=record["digest"], **self.identity
            )

    def test_cancel_invalidates_pending_and_approved_disclosures(self):
        pending = self._create()
        approved = self.store.create(**dict(self.metadata, idempotency_key="capture-2"))
        self.store.decide(approved["disclosure_id"], decision="approved", expected_digest=approved["digest"])
        self.assertEqual(self.store.cancel_unconsumed_for_request("request-1"), 2)
        self.assertEqual(self.store.get(pending["disclosure_id"])["status"], "cancelled")
        self.assertEqual(self.store.get(approved["disclosure_id"])["status"], "cancelled")

    def test_service_releases_exact_payload_once(self):
        with tempfile.TemporaryDirectory() as payload_dir:
            payloads = ComputerUsePayloadStore(payload_dir)
            envelope = payloads.stage(
                data=b"approved text",
                direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
                media_type="text/plain",
                source="text:file:selection",
                destination=ComputerUsePayloadStore.provider_destination("provider-a", "model-a"),
                request_id="request-1",
                sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
            )
            metadata = dict(
                self.identity,
                payload_ref=envelope.payload_ref,
                source=envelope.source,
                media_type=envelope.media_type,
                byte_length=envelope.byte_length,
                sha256=envelope.sha256,
                sensitivity=envelope.sensitivity.value,
                idempotency_key="capture-service",
            )
            disclosure = self.store.create(**metadata)
            self.store.decide(
                disclosure["disclosure_id"], decision="approved",
                expected_digest=disclosure["digest"],
            )
            service = ComputerUseDisclosureService(self.store, payloads)
            self.assertEqual(service.release(
                disclosure["disclosure_id"], expected_digest=disclosure["digest"],
                **self.identity,
            ), b"approved text")
            self.assertEqual(self.store.get(disclosure["disclosure_id"])["status"], "released")
            with self.assertRaises(DisclosureConflict):
                service.release(
                    disclosure["disclosure_id"], expected_digest=disclosure["digest"],
                    **self.identity,
                )
            payloads.close()

    def test_service_fails_closed_for_wrong_destination_without_replay(self):
        with tempfile.TemporaryDirectory() as payload_dir:
            payloads = ComputerUsePayloadStore(payload_dir)
            envelope = payloads.stage(
                data=b"approved text",
                direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
                media_type="text/plain",
                source="text:file:selection",
                destination=ComputerUsePayloadStore.provider_destination("provider-a", "model-a"),
                request_id="request-1",
                sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
            )
            metadata = dict(
                self.identity, payload_ref=envelope.payload_ref, source=envelope.source,
                media_type=envelope.media_type, byte_length=envelope.byte_length,
                sha256=envelope.sha256, sensitivity=envelope.sensitivity.value,
                idempotency_key="capture-fail",
            )
            disclosure = self.store.create(**metadata)
            self.store.decide(disclosure["disclosure_id"], decision="approved", expected_digest=disclosure["digest"])
            service = ComputerUseDisclosureService(self.store, payloads)
            with self.assertRaises(DisclosureConflict):
                service.release(
                    disclosure["disclosure_id"], expected_digest=disclosure["digest"],
                    request_id="request-1", conversation_id="c" * 32,
                    provider_id="provider-b", model_id="model-a",
                )
            self.assertEqual(self.store.get(disclosure["disclosure_id"])["status"], "approved")
            payloads.close()


if __name__ == "__main__":
    unittest.main()
