import unittest

from pydantic import ValidationError

from agent.inference.runtime_install_request import RuntimeInstallConsentRequestModel


class RuntimeInstallConsentRequestModelTests(unittest.TestCase):
    def valid_payload(self):
        return {
            "manifest_sequence": 1,
            "manifest_sha256": "a" * 64,
            "runtime_id": "llama.cpp",
            "version": "1.2.3",
            "candidate_fingerprint": "b" * 64,
            "approved": True,
        }

    def test_accepts_exact_valid_candidate_bound_decision(self):
        model = RuntimeInstallConsentRequestModel.model_validate(self.valid_payload())
        self.assertEqual(model.manifest_sequence, 1)
        self.assertTrue(model.approved)

    def test_rejects_unknown_fields(self):
        payload = self.valid_payload()
        payload["package_url"] = "https://example.invalid/runtime.zip"
        with self.assertRaises(ValidationError):
            RuntimeInstallConsentRequestModel.model_validate(payload)

    def test_rejects_boolean_manifest_sequence(self):
        payload = self.valid_payload()
        payload["manifest_sequence"] = True
        with self.assertRaises(ValidationError):
            RuntimeInstallConsentRequestModel.model_validate(payload)

    def test_rejects_non_positive_manifest_sequence(self):
        payload = self.valid_payload()
        payload["manifest_sequence"] = 0
        with self.assertRaises(ValidationError):
            RuntimeInstallConsentRequestModel.model_validate(payload)

    def test_rejects_integer_as_approval_boolean(self):
        payload = self.valid_payload()
        payload["approved"] = 1
        with self.assertRaises(ValidationError):
            RuntimeInstallConsentRequestModel.model_validate(payload)

    def test_rejects_uppercase_or_malformed_digests(self):
        for digest in ("A" * 64, "g" * 64, "a" * 63):
            for field in ("manifest_sha256", "candidate_fingerprint"):
                with self.subTest(field=field, digest=digest):
                    payload = self.valid_payload()
                    payload[field] = digest
                    with self.assertRaises(ValidationError):
                        RuntimeInstallConsentRequestModel.model_validate(payload)

    def test_rejects_empty_or_overlong_identity_strings(self):
        for field, value in (("runtime_id", " "), ("version", ""), ("runtime_id", "r" * 129)):
            with self.subTest(field=field, value=value):
                payload = self.valid_payload()
                payload[field] = value
                with self.assertRaises(ValidationError):
                    RuntimeInstallConsentRequestModel.model_validate(payload)


if __name__ == "__main__":
    unittest.main()
