from __future__ import annotations

import os
import unittest

from agent.inference.comfyui_user_process_binding import (
    ComfyUIUserProcessBinding,
    ComfyUIUserProcessBindingError,
    _ProcessIdentity,
)


class ComfyUIUserProcessBindingTests(unittest.TestCase):
    def setUp(self):
        self.identity = _ProcessIdentity(
            uid=os.getuid(),
            start_identity="Sun Dec 14 07:41:20 2026|python ComfyUI/main.py",
        )
        self.current_identity = self.identity
        self.listener_available = True

    def _attach(self):
        return ComfyUIUserProcessBinding.attach(
            process_id=4321,
            port=8188,
            identity_reader=lambda process_id: self.current_identity,
            listener_checker=lambda process_id, port: (
                self.listener_available and process_id == 4321 and port == 8188
            ),
        )

    def test_attaches_only_to_selected_same_user_loopback_process(self):
        binding = self._attach()
        self.assertEqual(binding.endpoint, "http://127.0.0.1:8188")
        self.assertTrue(binding.is_bound())

    def test_rejects_process_owned_by_another_os_user(self):
        self.current_identity = _ProcessIdentity(
            uid=os.getuid() + 1,
            start_identity=self.identity.start_identity,
        )
        with self.assertRaisesRegex(
            ComfyUIUserProcessBindingError,
            "COMFYUI_USER_PROCESS_BINDING_REJECTED",
        ):
            self._attach()

    def test_rejects_process_without_exact_loopback_listener(self):
        self.listener_available = False
        with self.assertRaisesRegex(
            ComfyUIUserProcessBindingError,
            "COMFYUI_USER_PROCESS_BINDING_REJECTED",
        ):
            self._attach()

    def test_detects_pid_reuse_or_process_restart(self):
        binding = self._attach()
        self.current_identity = _ProcessIdentity(
            uid=os.getuid(),
            start_identity="Sun Dec 14 08:00:00 2026|python ComfyUI/main.py",
        )
        self.assertFalse(binding.is_bound())

    def test_rejects_invalid_process_and_port_values(self):
        for process_id, port in ((0, 8188), (True, 8188), (4321, 80), (4321, True)):
            with self.subTest(process_id=process_id, port=port):
                with self.assertRaises(ComfyUIUserProcessBindingError):
                    ComfyUIUserProcessBinding.attach(
                        process_id=process_id,
                        port=port,
                        identity_reader=lambda _: self.identity,
                        listener_checker=lambda *_: True,
                    )


if __name__ == "__main__":
    unittest.main()
