import unittest
from types import SimpleNamespace

from fastapi import Request

from agent.inference.runtime import RuntimeRegistry
from api.native_inference_dependencies import get_native_runtime_registry


def request_with_state(**state_values):
    app = SimpleNamespace(state=SimpleNamespace(**state_values))
    return Request({"type": "http", "app": app, "headers": [], "query_string": b"", "server": ("test", 80), "method": "GET", "path": "/", "scheme": "http", "client": ("test", 1), "root_path": ""})


class NativeInferenceDependencyTests(unittest.TestCase):
    def test_returns_startup_composed_registry(self):
        registry = RuntimeRegistry()
        request = request_with_state(native_runtime_registry=registry)

        self.assertIs(get_native_runtime_registry(request), registry)

    def test_missing_registry_fails_closed(self):
        request = request_with_state()

        with self.assertRaisesRegex(RuntimeError, "not configured"):
            get_native_runtime_registry(request)

    def test_wrong_state_type_fails_closed(self):
        request = request_with_state(native_runtime_registry=object())

        with self.assertRaisesRegex(RuntimeError, "not configured"):
            get_native_runtime_registry(request)


if __name__ == "__main__":
    unittest.main()
