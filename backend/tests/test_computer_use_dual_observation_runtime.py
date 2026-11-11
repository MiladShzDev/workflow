import unittest

from agent.computer_use.dual_observation_runtime import (
    DualObservationLifecycle,
    ModalityLifecycle,
)


class DualObservationLifecycleTests(unittest.TestCase):
    def test_ax_and_visual_have_independent_terminal_states_and_references(self):
        lifecycle = DualObservationLifecycle()
        lifecycle.ax.transition("running")
        lifecycle.visual.transition("running")
        lifecycle.ax.transition("complete", reference="ax-ref")
        lifecycle.visual.transition("unavailable", metadata={"reason": "screen_recording_denied"})
        result = lifecycle.to_dict()
        self.assertEqual(result["accessibility"]["status"], "complete")
        self.assertEqual(result["accessibility"]["reference"], "ax-ref")
        self.assertEqual(result["visual_capture"]["status"], "unavailable")
        self.assertEqual(result["visual_capture"]["metadata"]["reason"], "screen_recording_denied")
        self.assertNotEqual(
            result["accessibility"]["finished_at"],
            None,
        )

    def test_parent_cancellation_cancels_both_running_modalities(self):
        lifecycle = DualObservationLifecycle()
        lifecycle.ax.transition("running")
        lifecycle.visual.transition("running")
        lifecycle.cancel()
        self.assertEqual(lifecycle.ax.status, "cancelled")
        self.assertEqual(lifecycle.visual.status, "cancelled")

    def test_deadline_expires_only_nonterminal_modalities(self):
        lifecycle = DualObservationLifecycle()
        lifecycle.ax.transition("running")
        lifecycle.ax.transition("complete")
        lifecycle.expire()
        self.assertEqual(lifecycle.ax.status, "complete")
        self.assertEqual(lifecycle.visual.status, "expired")

    def test_terminal_state_cannot_be_reopened(self):
        modality = ModalityLifecycle("visual_capture")
        modality.transition("running")
        modality.transition("complete")
        with self.assertRaises(ValueError):
            modality.transition("running")


if __name__ == "__main__":
    unittest.main()
