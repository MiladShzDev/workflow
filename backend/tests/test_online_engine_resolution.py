import asyncio
import struct
import tempfile
import unittest
from pathlib import Path

from agent.inference.hugging_face_review import HuggingFaceReviewError
from agent.inference.online_engine_resolution import (
    clear_online_resolution_cache,
    resolve_engine_online,
)


def _gguf(path: Path, architecture: str) -> None:
    key = b"general.architecture"
    value = architecture.encode()
    body = (
        struct.pack("<Q", len(key)) + key + struct.pack("<I", 8)
        + struct.pack("<Q", len(value)) + value
    )
    path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 1) + body)


class FakeSource:
    def __init__(self, evidence=None, error=None):
        self.evidence = evidence or {}
        self.error = error
        self.calls = []

    async def fetch_engine_evidence(self, repo_id, revision, *, hf_token=None):
        self.calls.append((repo_id, revision))
        if self.error is not None:
            raise self.error
        return self.evidence.get(repo_id, {})


class OnlineEngineResolutionTests(unittest.TestCase):
    def setUp(self):
        clear_online_resolution_cache()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        weight = self.root / "model.gguf"
        _gguf(weight, "zimage")  # no tokenizer, unknown architecture
        self.entry = {
            "model_id": "org/model@" + "a" * 40,
            "path": str(weight),
            "format": "gguf",
            "source": {
                "kind": "hugging_face", "model_id": "org/model",
                "revision": "a" * 40, "artifact_id": "model.gguf",
            },
        }

    def _run(self, source, entry=None):
        return asyncio.run(resolve_engine_online(
            entry or self.entry, model_root=self.root, source=source,
        ))

    def test_repository_task_resolves_a_locally_unresolved_model(self):
        source = FakeSource({"org/model": {"pipeline_tag": "text_generation", "tags": ["gguf"]}})
        payload = self._run(source)
        self.assertEqual(payload["status"], "resolved")
        self.assertEqual(payload["engine_id"], "llama.cpp-cli")
        self.assertEqual(payload["evidence"]["online_source"], "online_pinned_revision")
        self.assertEqual(payload["online_lookup"], {"status": "ok"})
        self.assertEqual(source.calls, [("org/model", "a" * 40)])

    def test_declared_base_model_supplies_a_missing_task(self):
        source = FakeSource({
            "org/model": {"base_models": ["base/llm"]},
            "base/llm": {"pipeline_tag": "text_generation", "library_name": "transformers"},
        })
        payload = self._run(source)
        self.assertEqual(payload["engine_id"], "llama.cpp-cli")
        self.assertEqual(payload["evidence"]["online_source"], "online_base_model:base/llm")
        self.assertEqual(source.calls[-1], ("base/llm", None))

    def test_online_evidence_never_overrides_local_evidence(self):
        task_entry = {**self.entry, "task": "text_to_speech"}
        source = FakeSource({"org/model": {"pipeline_tag": "text_generation"}})
        payload = self._run(source, task_entry)
        self.assertIsNone(payload["engine_id"])
        self.assertEqual(payload["reason_code"], "GGUF_TASK_NOT_SERVED")

    def test_still_unresolved_keeps_an_explanation(self):
        payload = self._run(FakeSource({"org/model": {}}))
        self.assertIsNone(payload["engine_id"])
        self.assertEqual(payload["status"], "unresolved")
        self.assertEqual(payload["reason_code"], "GGUF_ARCHITECTURE_UNRECOGNIZED")

    def test_lookup_failure_keeps_the_local_result_and_is_not_cached(self):
        failing = FakeSource(error=HuggingFaceReviewError("hugging_face_access_denied"))
        payload = self._run(failing)
        self.assertEqual(payload["reason_code"], "GGUF_ARCHITECTURE_UNRECOGNIZED")
        self.assertEqual(
            payload["online_lookup"],
            {"status": "failed", "code": "HUGGING_FACE_ACCESS_DENIED"},
        )
        recovered = FakeSource({"org/model": {"pipeline_tag": "text_generation"}})
        self.assertEqual(self._run(recovered)["engine_id"], "llama.cpp-cli")
        self.assertEqual(len(recovered.calls), 1)

    def test_no_network_when_local_resolution_succeeds_or_no_source_exists(self):
        resolved_entry = {**self.entry, "task": "text_generation"}
        source = FakeSource()
        self.assertEqual(self._run(source, resolved_entry)["online_lookup"], {"status": "not_needed"})
        local_only = {k: v for k, v in self.entry.items() if k != "source"}
        payload = self._run(source, local_only)
        self.assertEqual(payload["online_lookup"], {"status": "skipped", "code": "NO_ONLINE_SOURCE"})
        self.assertEqual(source.calls, [])

    def test_unmarked_local_files_use_the_repository_listing_for_format(self):
        (self.root / "readme.txt").write_text("x")
        entry = {"model_id": "org/m@" + "b" * 40, "path": str(self.root / "pkg"),
                 "source": {"kind": "hugging_face", "model_id": "org/m", "revision": "b" * 40}}
        (self.root / "pkg").mkdir()
        (self.root / "pkg" / "notes.txt").write_text("x")
        source = FakeSource({"org/m": {
            "pipeline_tag": "text_generation", "file_names": ["m-Q4.gguf"],
        }})
        payload = self._run(source, entry)
        self.assertEqual(payload["engine_id"], "llama.cpp-cli")

    def test_model_without_hugging_face_source_is_found_by_exact_name(self):
        class Finder(FakeSource):
            async def find_engine_evidence_repo(self, name, *, hf_token=None):
                self.found = name
                return "org/model" if name == "model" else None

        source = Finder({"org/model": {"pipeline_tag": "text_generation"}})
        entry = {k: v for k, v in self.entry.items() if k != "source"}
        entry["display_name"] = "model.gguf"
        payload = self._run(source, entry)
        self.assertEqual(payload["engine_id"], "llama.cpp-cli")
        self.assertEqual(payload["evidence"]["online_source"], "online_repository_head")
        self.assertEqual(source.calls, [("org/model", None)])

    def test_successful_lookups_are_cached(self):
        source = FakeSource({"org/model": {"pipeline_tag": "text_generation"}})
        self._run(source)
        self._run(source)
        self.assertEqual(len(source.calls), 1)


if __name__ == "__main__":
    unittest.main()
