import asyncio
import unittest
from unittest.mock import patch

from agent.inference.runtime_consent_provider import (
    RuntimeConsentCandidateProvider,
    RuntimeConsentCandidateProviderError,
)


class RuntimeConsentCandidateProviderTests(unittest.TestCase):
    def test_empty_release_config_fails_closed_without_network_or_state_creation(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        with (
            patch.dict("os.environ", {"MYAGENT_RUNTIME_ACQUISITION_CONFIG": "{}"}, clear=False),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            asyncio.run(provider.list_reviews())

    def test_missing_release_config_fails_closed(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        with (
            patch.dict("os.environ", {}, clear=True),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            asyncio.run(provider.list_reviews())

    def test_duplicate_keys_in_release_config_are_rejected(self):
        provider = RuntimeConsentCandidateProvider(app_version="0.1.0")
        raw = '{"schema_version":1,"schema_version":1}'
        with (
            patch.dict("os.environ", {"MYAGENT_RUNTIME_ACQUISITION_CONFIG": raw}, clear=False),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            asyncio.run(provider.list_reviews())

    def test_missing_release_bundle_version_fails_closed(self):
        provider = RuntimeConsentCandidateProvider(app_version=None)
        with (
            patch.dict("os.environ", {"MYAGENT_RUNTIME_ACQUISITION_CONFIG": "{}"}, clear=False),
            self.assertRaises(RuntimeConsentCandidateProviderError),
        ):
            asyncio.run(provider.list_reviews())

    def test_invalid_provider_capability_set_is_rejected(self):
        with self.assertRaises(ValueError):
            RuntimeConsentCandidateProvider(app_version="0.1.0", capabilities=())

    
if __name__ == "__main__":
    unittest.main()
