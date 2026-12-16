import unittest

from agent.inference.model_sources import (
    ModelSourceKind,
    ModelSourceReference,
    ModelSourceValidationError,
    ModelTrustTier,
    validate_hugging_face_repo_id,
    validate_hugging_face_revision,
    validate_ollama_model_name,
    validate_sha256,
)


class ModelSourceContractTests(unittest.TestCase):
    def test_ollama_name_accepts_tagged_identifier(self):
        self.assertEqual(validate_ollama_model_name("llama3.2:latest"), "llama3.2:latest")

    def test_ollama_name_rejects_url_and_traversal(self):
        for value in ("https://host/model", "../model", "-m", "model\\name"):
            with self.subTest(value=value), self.assertRaises(ModelSourceValidationError):
                validate_ollama_model_name(value)

    def test_hugging_face_requires_owner_and_repo(self):
        self.assertEqual(validate_hugging_face_repo_id("org/model-name"), "org/model-name")
        for value in ("model", "../repo/model", "org/repo/extra", "org/../repo"):
            with self.subTest(value=value), self.assertRaises(ModelSourceValidationError):
                validate_hugging_face_repo_id(value)

    def test_hugging_face_revision_must_be_immutable_sha(self):
        sha = "A" * 40
        self.assertEqual(validate_hugging_face_revision(sha), "a" * 40)
        with self.assertRaises(ModelSourceValidationError):
            validate_hugging_face_revision("main")

    def test_sha256_is_normalized_and_validated(self):
        self.assertEqual(validate_sha256("A" * 64), "a" * 64)
        with self.assertRaises(ModelSourceValidationError):
            validate_sha256("abc")

    def test_hugging_face_reference_requires_explicit_file_and_revision(self):
        with self.assertRaises(ModelSourceValidationError):
            ModelSourceReference(
                ModelSourceKind.HUGGING_FACE, ModelTrustTier.USER_SUPPLIED, "org/model"
            )
        ref = ModelSourceReference(
            source_kind=ModelSourceKind.HUGGING_FACE,
            trust_tier=ModelTrustTier.USER_SUPPLIED,
            model_id="org/model",
            revision="a" * 40,
            artifact_filename="model.gguf",
        )
        self.assertFalse(ref.review_metadata_complete)

    def test_review_metadata_requires_digest_license_and_provenance(self):
        ref = ModelSourceReference(
            source_kind=ModelSourceKind.OLLAMA,
            trust_tier=ModelTrustTier.CURATED,
            model_id="llama3.2",
            expected_sha256="b" * 64,
            license_id="apache-2.0",
            source_url="https://huggingface.co/org/model",
            provenance_url="https://huggingface.co/org/model/commit/abc",
        )
        self.assertTrue(ref.review_metadata_complete)

    def test_nested_hugging_face_file_can_use_git_blob_integrity(self):
        ref = ModelSourceReference(
            source_kind=ModelSourceKind.HUGGING_FACE,
            trust_tier=ModelTrustTier.USER_SUPPLIED,
            model_id="org/model",
            revision="a" * 40,
            artifact_filename="transformer/config/model_config.json",
            expected_git_sha1="C" * 40,
            license_id="mit",
            source_url="https://huggingface.co/org/model",
            provenance_url="https://huggingface.co/org/model/commit/" + "a" * 40,
        )
        self.assertEqual(ref.expected_git_sha1, "c" * 40)
        self.assertTrue(ref.review_metadata_complete)

    def test_nested_hugging_face_file_rejects_traversal(self):
        with self.assertRaises(ModelSourceValidationError):
            ModelSourceReference(
                source_kind=ModelSourceKind.HUGGING_FACE,
                trust_tier=ModelTrustTier.USER_SUPPLIED,
                model_id="org/model",
                revision="a" * 40,
                artifact_filename="transformer/../outside.json",
            )

    def test_metadata_urls_reject_non_https_credentials_and_fragments(self):
        base = dict(
            source_kind=ModelSourceKind.OLLAMA,
            trust_tier=ModelTrustTier.USER_SUPPLIED,
            model_id="llama3.2",
        )
        for url in ("http://example.com/model", "https://user:pass@example.com/model",
                    "https://example.com/model#fragment"):
            with self.subTest(url=url), self.assertRaises(ModelSourceValidationError):
                ModelSourceReference(**base, source_url=url)


if __name__ == "__main__":
    unittest.main()
