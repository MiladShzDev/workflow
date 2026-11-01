from tempfile import TemporaryDirectory
from unittest.mock import patch

from agent.storage.request_store import RequestStore


class RequestStoreIsolationMixin:
    """Give every unittest case a fresh durable request store."""

    def setUp(self):
        super().setUp()
        self._request_store_directory = TemporaryDirectory(
            prefix="myagent-request-tests-"
        )
        self._request_store_patch = patch(
            "agent.core.request_state.RequestStore",
            lambda: RequestStore(self._request_store_directory.name),
        )
        self._request_store_patch.start()

    def tearDown(self):
        self._request_store_patch.stop()
        self._request_store_directory.cleanup()
        super().tearDown()
