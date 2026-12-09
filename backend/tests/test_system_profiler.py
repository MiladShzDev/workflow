import json
import stat
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from agent.inference.system_profiler import SystemProfiler


class LinuxNvidiaAcceleratorProbeTests(unittest.TestCase):
    @patch("agent.inference.system_profiler.sys.platform", "linux")
    @patch.object(
        SystemProfiler,
        "_linux_nvidia_smi_path",
        return_value=Path("/usr/bin/nvidia-smi"),
    )
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_reports_nvidia_device_memory_and_driver_from_fixed_probe(self, run, _path):
        run.return_value = Mock(
            stdout="NVIDIA GeForce RTX 4090, 24564, 550.90.07\n"
        )
        name, memory = SystemProfiler._accelerator_info()
        self.assertEqual(name, "NVIDIA GeForce RTX 4090 (driver 550.90.07)")
        self.assertEqual(memory, 24564 * 1024**2)
        self.assertEqual(
            run.call_args.args[0],
            [
                "/usr/bin/nvidia-smi",
                "--query-gpu=name,memory.total,driver_version",
                "--format=csv,noheader,nounits",
            ],
        )
        self.assertEqual(run.call_args.kwargs["timeout"], 2.0)
        self.assertEqual(run.call_args.kwargs["env"]["PATH"], "/usr/bin:/bin")

    @patch.object(
        Path,
        "resolve",
        return_value=Path("/usr/bin/nvidia-smi"),
    )
    @patch.object(
        Path,
        "stat",
        return_value=SimpleNamespace(st_mode=stat.S_IFREG | 0o755, st_uid=1000),
    )
    @patch("agent.inference.system_profiler.os.access", return_value=True)
    def test_rejects_non_root_owned_nvidia_smi(self, _access, _stat, _resolve):
        self.assertIsNone(SystemProfiler._linux_nvidia_smi_path())

    @patch.object(
        Path,
        "resolve",
        return_value=Path("/tmp/nvidia-smi"),
    )
    @patch.object(
        Path,
        "stat",
        return_value=SimpleNamespace(st_mode=stat.S_IFREG | 0o755, st_uid=0),
    )
    @patch("agent.inference.system_profiler.os.access", return_value=True)
    def test_rejects_nvidia_smi_outside_system_roots(self, _access, _stat, _resolve):
        self.assertIsNone(SystemProfiler._linux_nvidia_smi_path())

    @patch("agent.inference.system_profiler.sys.platform", "linux")
    @patch.object(SystemProfiler, "_linux_nvidia_smi_path", return_value=None)
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_missing_nvidia_smi_is_unknown_not_cuda(self, run, _path):
        self.assertEqual(SystemProfiler._accelerator_info(), (None, None))
        run.assert_not_called()

    @patch("agent.inference.system_profiler.sys.platform", "linux")
    @patch.object(
        SystemProfiler,
        "_linux_nvidia_smi_path",
        return_value=Path("/usr/bin/nvidia-smi"),
    )
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_malformed_nvidia_smi_output_is_unknown(self, run, _path):
        run.return_value = Mock(stdout="NVIDIA GPU, N/A, driver\n")
        self.assertEqual(SystemProfiler._accelerator_info(), (None, None))


class MacCpuTopologyProbeTests(unittest.TestCase):
    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_reports_bounded_physical_cpu_count_from_fixed_sysctl(self, run):
        run.return_value = SimpleNamespace(stdout="8\n")
        self.assertEqual(SystemProfiler._physical_cpu_count(), 8)
        self.assertEqual(run.call_args.args[0], ["/usr/sbin/sysctl", "-n", "hw.physicalcpu"])
        self.assertEqual(run.call_args.kwargs["timeout"], 1.0)
        self.assertEqual(run.call_args.kwargs["env"]["PATH"], "/usr/bin:/bin")

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_rejects_malformed_or_out_of_range_physical_cpu_count(self, run):
        for value in ("0\n", "513\n", "eight\n", "8\nextra"):
            run.return_value = SimpleNamespace(stdout=value)
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                SystemProfiler._physical_cpu_count()

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run", side_effect=TimeoutError("timeout"))
    def test_cpu_topology_timeout_is_not_guessed(self, _run):
        with self.assertRaisesRegex(RuntimeError, "physical_cpu_topology_unavailable"):
            SystemProfiler._physical_cpu_count()


class MacAcceleratorProbeTests(unittest.TestCase):
    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_reports_gpu_identity_and_explicit_vram_only(self, run):
        run.return_value = Mock(stdout=json.dumps({
            "SPDisplaysDataType": [{"sppci_model": "Apple M-series", "spdisplays_vram": "16 GB"}]
        }))
        name, memory = SystemProfiler._accelerator_info()
        self.assertEqual(name, "Apple M-series")
        self.assertEqual(memory, 16 * 1024**3)
        self.assertEqual(run.call_args.args[0], ["/usr/sbin/system_profiler", "-json", "SPDisplaysDataType"])
        self.assertEqual(run.call_args.kwargs["timeout"], 1.5)

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_does_not_infer_unified_memory_as_available_gpu_memory(self, run):
        run.return_value = Mock(stdout=json.dumps({"SPDisplaysDataType": [{"sppci_model": "Apple Silicon", "spdisplays_vram_shared": "16 GB"}]}))
        self.assertEqual(SystemProfiler._accelerator_info(), ("Apple Silicon", None))

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    def test_profile_keeps_total_vram_separate_from_available_device_memory(self):
        with patch.object(SystemProfiler, "_memory_bytes", return_value=(32 * 1024**3, 8 * 1024**3)), patch.object(
            SystemProfiler, "_accelerator_info", return_value=("Discrete GPU", 8 * 1024**3)
        ):
            profile = SystemProfiler().profile_system()
        self.assertEqual(profile.accelerator_memory_bytes, 8 * 1024**3)
        self.assertIsNone(profile.available_device_memory_bytes)

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_thermal_probe_rejects_unbounded_numeric_values(self, run):
        run.return_value = Mock(stdout="CPU_Speed_Limit: " + "9" * 4000)
        self.assertEqual(SystemProfiler._thermal_pressure(), "unknown")

    @patch("agent.inference.system_profiler.subprocess.run", side_effect=TimeoutError("timed out"))
    def test_probe_failure_is_unknown_not_fatal(self, _run):
        self.assertEqual(SystemProfiler._accelerator_info(), (None, None))

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_thermal_probe_reports_constrained_only_for_explicit_throttling(self, run):
        run.return_value = Mock(stdout="CPU_Speed_Limit: 80\nScheduler_Limit: 100\n")
        self.assertEqual(SystemProfiler._thermal_pressure(), "constrained")
        self.assertEqual(run.call_args.args[0], ["/usr/bin/pmset", "-g", "therm"])

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_thermal_probe_requires_both_normal_limits(self, run):
        run.return_value = Mock(stdout="CPU_Speed_Limit: 100\nScheduler_Limit: 100\n")
        self.assertEqual(SystemProfiler._thermal_pressure(), "normal")

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_thermal_probe_unknown_output_is_not_treated_as_normal(self, run):
        run.return_value = Mock(stdout="Thermal level: 0\\n")
        self.assertEqual(SystemProfiler._thermal_pressure(), "unknown")

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run", side_effect=TimeoutError("timed out"))
    def test_thermal_probe_timeout_is_unknown(self, _run):
        self.assertEqual(SystemProfiler._thermal_pressure(), "unknown")

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_metal_probe_requires_explicit_reported_support(self, run):
        run.return_value = Mock(stdout="Graphics/Displays:\n  Apple M-series:\n    Metal Support: Metal 3\n")
        self.assertIs(SystemProfiler._metal_support(), True)
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/sbin/system_profiler", "SPDisplaysDataType"],
        )

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_metal_probe_reports_explicit_unsupported(self, run):
        run.return_value = Mock(stdout="Metal Support: Not supported\n")
        self.assertIs(SystemProfiler._metal_support(), False)

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_metal_probe_unknown_output_fails_closed(self, run):
        run.return_value = Mock(stdout="Graphics/Displays: no support field\n")
        self.assertIsNone(SystemProfiler._metal_support())

    @patch("agent.inference.system_profiler.sys.platform", "darwin")
    @patch("agent.inference.system_profiler.subprocess.run", side_effect=TimeoutError("timed out"))
    def test_metal_probe_timeout_is_unknown(self, _run):
        self.assertIsNone(SystemProfiler._metal_support())

    @patch("agent.inference.system_profiler.sys.platform", "win32")
    @patch("agent.inference.system_profiler.subprocess.run")
    def test_unsupported_non_macos_non_linux_probe_is_not_attempted(self, run):
        self.assertEqual(SystemProfiler._accelerator_info(), (None, None))
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
