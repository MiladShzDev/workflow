import 'dart:convert';
import 'dart:io';

/// User-controlled tuning for the local llama.cpp GGUF execution path.
///
/// Ollama has its own runtime options and is intentionally not affected.
class NativeInferenceTuningSettings {
  const NativeInferenceTuningSettings({
    this.hardwareTarget = 'auto',
    this.cpuBudgetPercent = 70,
    this.gpuLayers = 32,
    this.contextSize = 4096,
    this.responseProfile = 'balanced',
    this.metalSupported = false,
  });

  final String hardwareTarget;
  final int cpuBudgetPercent;
  final int gpuLayers;
  final int contextSize;
  final String responseProfile;

  /// Capability snapshot from the backend when the user saves the settings.
  /// It lets the actual inference path resolve Automatic without another
  /// status/network request for every prompt.
  final bool metalSupported;

  static const defaults = NativeInferenceTuningSettings();

  int get threads {
    final processors = Platform.numberOfProcessors.clamp(1, 64);
    return ((processors * cpuBudgetPercent) / 100).round().clamp(1, 64);
  }

  int get effectiveGpuLayers {
    switch (hardwareTarget) {
      case 'cpu':
        return 0;
      case 'gpu':
        return gpuLayers;
      default:
        return metalSupported ? 999 : 0;
    }
  }

  int get effectiveContextSize =>
      responseProfile == 'fast' ? 2048 : contextSize;

  int get maxTokens {
    switch (responseProfile) {
      case 'fast':
        return 256;
      case 'reasoning':
        return 1024;
      default:
        return 512;
    }
  }

  Map<String, dynamic> toJson() => {
        'schema_version': 1,
        'hardware_target': hardwareTarget,
        'cpu_budget_percent': cpuBudgetPercent,
        'gpu_layers': gpuLayers,
        'context_size': contextSize,
        'response_profile': responseProfile,
        'metal_supported': metalSupported,
      };

  factory NativeInferenceTuningSettings.fromJson(Object? raw) {
    if (raw is! Map<String, dynamic> || raw['schema_version'] != 1) {
      throw const FormatException('Unsupported local inference settings format.');
    }
    final target = raw['hardware_target'];
    final budget = raw['cpu_budget_percent'];
    final layers = raw['gpu_layers'];
    final context = raw['context_size'];
    final profile = raw['response_profile'];
    final metal = raw['metal_supported'];
    if (target is! String ||
        !const {'auto', 'cpu', 'gpu'}.contains(target) ||
        budget is! int ||
        budget < 10 ||
        budget > 100 ||
        layers is! int ||
        layers < 1 ||
        layers > 999 ||
        context is! int ||
        context < 512 ||
        context > 16384 ||
        profile is! String ||
        !const {'fast', 'balanced', 'reasoning'}.contains(profile) ||
        metal is! bool) {
      throw const FormatException('Local inference settings contain invalid values.');
    }
    return NativeInferenceTuningSettings(
      hardwareTarget: target,
      cpuBudgetPercent: budget,
      gpuLayers: layers,
      contextSize: context,
      responseProfile: profile,
      metalSupported: metal,
    );
  }

  bool hasSameValues(NativeInferenceTuningSettings other) =>
      hardwareTarget == other.hardwareTarget &&
      cpuBudgetPercent == other.cpuBudgetPercent &&
      gpuLayers == other.gpuLayers &&
      contextSize == other.contextSize &&
      responseProfile == other.responseProfile &&
      metalSupported == other.metalSupported;
}

/// Small, versioned per-user settings file; no backend or network dependency.
class NativeInferenceTuningSettingsStore {
  NativeInferenceTuningSettingsStore({File? file}) : _file = file;

  final File? _file;

  File get _settingsFile {
    if (_file != null) return _file!;
    final environment = Platform.environment;
    final home = environment['HOME'] ??
        environment['USERPROFILE'] ??
        Directory.current.path;
    final String root;
    if (Platform.isMacOS) {
      root = _join(home, 'Library', 'Application Support');
    } else if (Platform.isWindows) {
      root = environment['APPDATA'] ?? _join(home, 'AppData', 'Roaming');
    } else {
      root = environment['XDG_CONFIG_HOME'] ?? _join(home, '.config');
    }
    return File(_join(root, 'MYAGENT', 'native-inference-tuning.json'));
  }

  static String _join(String first, String second, [String? third]) {
    final parts = [first, second, if (third != null) third];
    return parts.join(Platform.pathSeparator);
  }

  Future<NativeInferenceTuningSettings> load() async {
    final file = _settingsFile;
    if (!await file.exists()) return NativeInferenceTuningSettings.defaults;
    final decoded = jsonDecode(await file.readAsString());
    return NativeInferenceTuningSettings.fromJson(decoded);
  }

  Future<void> save(NativeInferenceTuningSettings settings) async {
    // Round-trip validation ensures invalid values are never persisted.
    final validated = NativeInferenceTuningSettings.fromJson(settings.toJson());
    final file = _settingsFile;
    await file.parent.create(recursive: true);
    final temporary = File('${file.path}.tmp');
    try {
      await temporary.writeAsString(
        jsonEncode(validated.toJson()),
        flush: true,
      );
      await temporary.rename(file.path);
    } finally {
      if (await temporary.exists()) await temporary.delete();
    }
  }
}
