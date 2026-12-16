from __future__ import annotations

import multiprocessing
import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_file_lock import (
    managed_runtime_file_lock,
    managed_runtime_install_lock,
)


def _acquire_in_child(root: str, started, acquired) -> None:
    started.set()
    with managed_runtime_file_lock(root):
        acquired.set()


def _acquire_install_lock_in_child(root: str, started, acquired) -> None:
    started.set()
    with managed_runtime_install_lock(root):
        acquired.set()


class ManagedRuntimeFileLockTests(unittest.TestCase):
    def test_lock_serializes_independent_processes(self) -> None:
        context = multiprocessing.get_context("spawn")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            started = context.Event()
            acquired = context.Event()
            process = context.Process(
                target=_acquire_in_child,
                args=(str(root), started, acquired),
            )
            with managed_runtime_file_lock(root):
                process.start()
                self.assertTrue(started.wait(5))
                self.assertFalse(acquired.wait(0.2))

            self.assertTrue(acquired.wait(5))
            process.join(timeout=5)
            self.assertFalse(process.is_alive())
            self.assertEqual(process.exitcode, 0)

    def test_install_lock_serializes_independent_installers(self) -> None:
        context = multiprocessing.get_context("spawn")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            started = context.Event()
            acquired = context.Event()
            process = context.Process(
                target=_acquire_install_lock_in_child,
                args=(str(root), started, acquired),
            )
            with managed_runtime_install_lock(root):
                process.start()
                self.assertTrue(started.wait(5))
                self.assertFalse(acquired.wait(0.2))

            self.assertTrue(acquired.wait(5))
            process.join(timeout=5)
            self.assertFalse(process.is_alive())
            self.assertEqual(process.exitcode, 0)

    def test_install_lock_does_not_block_activation_transaction_lock(self) -> None:
        context = multiprocessing.get_context("spawn")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            started = context.Event()
            acquired = context.Event()
            process = context.Process(
                target=_acquire_in_child,
                args=(str(root), started, acquired),
            )
            with managed_runtime_install_lock(root):
                process.start()
                self.assertTrue(started.wait(5))
                self.assertTrue(acquired.wait(5))

            process.join(timeout=5)
            self.assertFalse(process.is_alive())
            self.assertEqual(process.exitcode, 0)

    def test_install_lock_rejects_same_thread_reentrancy(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with (
                managed_runtime_install_lock(root),
                self.assertRaisesRegex(
                    RuntimeError,
                    "managed_runtime_install_reentrancy_rejected",
                ),
                managed_runtime_install_lock(root),
            ):
                self.fail("recursive installer lock must be rejected")

    def test_lock_rejects_symlinked_lock_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "target"
            target.write_bytes(b"\\0")
            (root / ".managed-runtime.lock").symlink_to(target)
            with (
                self.assertRaisesRegex(RuntimeError, "managed_runtime_lock_symlink_rejected"),
                managed_runtime_file_lock(root),
            ):
                self.fail("symlinked lock file must not be acquired")


if __name__ == "__main__":
    unittest.main()
