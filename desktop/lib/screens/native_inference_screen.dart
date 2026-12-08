import 'dart:convert';
import 'dart:io';
import 'dart:ui' show ImageFilter;

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../design_system/myagent_tokens.dart';
import '../design_system/myagent_components.dart';
import '../services/native_inference_service.dart';
import '../services/native_inference_tuning_settings.dart';
import '../services/runtime_engine_catalog.dart';
import '../services/runtime_install_target_policy.dart';
import '../models/model_catalog_presentation.dart';
import 'bundled_inference_engines_section.dart';
import 'managed_runtime_inference_section.dart';
import 'managed_whisper_asr_section.dart';
import '../widgets/video_components_dialog.dart';

class NativeInferenceScreen extends StatefulWidget {
  const NativeInferenceScreen({super.key});

  @override
  State<NativeInferenceScreen> createState() => _NativeInferenceScreenState();
}

class _NativeInferenceScreenState extends State<NativeInferenceScreen> {
  Map<String, dynamic>? status;
  String? error;
  bool loading = true;
  bool _reviewingRuntimeCandidates = false;
  final Set<String> _runtimeConsentPending = <String>{};
  List<Map<String, dynamic>> _runtimeConsentCandidates = const [];
  String? _runtimeConsentError;
  String? _runtimeConsentMessage;
  final List<Map<String, dynamic>> _installedRuntimeCandidates = [];
  bool _runtimeInventoryAvailable = false;
  Map<String, dynamic>? _runtimeActivationStatus;
  bool _runtimeActivationBusy = false;
  String? _runtimeActivationError;
  String? _runtimeActivationMessage;
  Map<String, dynamic>? _runtimeInstallOperation;
  bool _runtimeInstallCancelling = false;
  String? _runtimeHandoffModelId;
  String? _runtimeHandoffSourceModelId;
  String? _runtimeHandoffSourceKind;
  String? _runtimeHandoffRevision;
  String? _runtimeHandoffArtifactId;
  String? _runtimeHandoffTask;
  Map<String, dynamic>? _runtimeCompatibility;
  List<Map<String, dynamic>> _runtimeEngineCatalog = const [];
  String? _focusedRuntimeId;
  bool _managedRuntimeInferenceBusy = false;
  String? _managedRuntimeInferenceError;
  String? _managedRuntimeInferenceResponse;
  String? _runtimeConsentReviewModelId;
  String? _runtimeConsentReviewTask;
  String? _runtimeConsentRuntimeFilter;
  bool _checkingRuntimeCompatibility = false;
  final TextEditingController _repoController = TextEditingController();
  final TextEditingController _revisionController = TextEditingController();
  final TextEditingController _filenameController = TextEditingController();
  bool _connectingHuggingFace = false;
  bool _huggingFaceTokenConfigured = false;
  String? _huggingFaceCredentialError;
  Map<String, dynamic>? _pendingHuggingFacePackageAuth;
  Map<String, dynamic>? _pendingHuggingFaceGateDetail;
  final Set<String> _acceptedHuggingFaceGates = {};
  String? _pendingHuggingFaceDetailRepo;
  String? _pendingHuggingFaceDownloadRepo;
  final TextEditingController _catalogQueryController = TextEditingController(
    text: 'small instruct',
  );
  final TextEditingController _ollamaPullController = TextEditingController(
    text: 'qwen2.5:0.5b',
  );
  bool _pullingOllamaModel = false;
  String? _ollamaPullMessage;
  String? _ollamaPullError;
  String _catalogSource = 'hugging_face';
  bool _searchingOnlineModels = false;
  String? _loadingOnlineDetailModelId;
  bool _loadingRecommendations = false;
  bool _showDeviceMatchOnly = false;
  String _discoverySort = 'default';
  String? _selectedTaskSpecialty;
  List<String> get _discoveryTaskSpecialties =>
      _onlineModels
          .map(ModelCatalogPresentation.taskLabel)
          .where((label) => label.isNotEmpty && label != 'Task unspecified')
          .toSet()
          .toList()
        ..sort(
          (left, right) => left.toLowerCase().compareTo(right.toLowerCase()),
        );
  List<Map<String, dynamic>> _onlineModels = const [];
  List<Map<String, dynamic>> _recommendedModels = const [];
  Map<String, dynamic>? _onlineModelDetail;
  String? _catalogError;
  Map<String, dynamic>? _reviewedArtifact;
  bool _reviewingArtifact = false;
  bool _downloadingArtifact = false;
  bool _cancellingArtifactDownload = false;
  String? _activeArtifactDownloadTaskId;
  int? _artifactDownloadProgressPercent;
  int _artifactDownloadBytesReceived = 0;
  int? _artifactDownloadTotalBytes;
  bool _downloadConsent = false;
  final Map<String, Map<String, dynamic>> _packageTasksByModel = {};
  final Set<String> _packageStartingModels = {};
  final Set<String> _packageStoppingModels = {};
  final Set<String> _packageCompletingModels = {};
  String? _artifactMessage;
  String? _artifactError;
  Map<String, dynamic>? _managedStorage;
  bool _settingUpStorage = false;
  bool _editingStoragePath = false;
  bool _editingRuntimeStoragePath = false;
  bool _importingLocalModel = false;
  String? _storageError;
  String? _storageMessage;
  String? _localModelImportError;
  String? _localModelImportMessage;
  List<Map<String, dynamic>> _managedModels = const [];
  List<Map<String, dynamic>> _managedLocalPackages = const [];
  List<Map<String, dynamic>> _managedProjectors = const [];
  List<Map<String, dynamic>> _imageGenerationModels = const [];
  bool _loadingImageGenerationModels = false;
  String? _imageGenerationError;
  String? _imageGenerationMessage;
  final Map<String, Map<String, dynamic>> _imageGenerationActivations = {};
  final Set<String> _imageGenerationActivating = {};
  int _downloadedModelsPage = 0;
  int _discoveryModelsPage = 0;
  bool _discoveryHasNextPage = false;
  List<String?> _huggingFaceDiscoveryCursors = [null];
  String _activeCatalogQuery = '';
  int _recommendationsPage = 0;
  bool _loadingModels = false;
  bool _checkingLocalOllama = false;
  List<Map<String, dynamic>> _localOllamaModels = const [];
  String? _localOllamaError;
  bool _loadingWhisperModels = false;
  bool _transcribingWhisper = false;
  List<Map<String, dynamic>> _managedWhisperModels = const [];
  String? _selectedWhisperModelId;
  File? _selectedWhisperAudio;
  String? _whisperError;
  String? _whisperTranscript;
  final NativeInferenceTuningSettingsStore _tuningStore =
      NativeInferenceTuningSettingsStore();
  NativeInferenceTuningSettings _savedTuning =
      NativeInferenceTuningSettings.defaults;
  bool _loadingTuning = true;
  bool _savingTuning = false;
  String? _tuningError;
  String? _tuningMessage;

  @override
  void initState() {
    super.initState();
    _catalogQueryController.text = 'llama';
    _loadHardwareTuningSettings();
    _refresh();
    _refreshManagedStorage();
    _refreshManagedModels();
    _refreshLocalOllamaModels();
    _refreshManagedWhisperModels();
    _refreshManagedLocalPackages();
    _refreshImageGenerationModels();
    _refreshRuntimeActivationStatus();
    _restoreRuntimeInstallOperation();
    _refreshHuggingFaceCredentialStatus();
    _loadRuntimeEngineCatalog();
  }

  Future<void> _loadRuntimeEngineCatalog() async {
    try {
      final engines = await RuntimeEngineCatalog.load();
      if (!mounted) return;
      setState(() => _runtimeEngineCatalog = engines);
    } catch (_) {
      if (mounted) setState(() => _runtimeEngineCatalog = const []);
    }
  }

  String? _runtimeIdForDownloadedModel(Map<String, dynamic> model) {
    final declaredRuntimeId = model['runtime_id'];
    if (declaredRuntimeId is String && declaredRuntimeId.trim().isNotEmpty) {
      return declaredRuntimeId.trim();
    }
    // The Backend inspects the model files; its answer, including "unknown",
    // wins over the metadata-only fallback below.
    if (model.containsKey('required_engine_id')) {
      final required = model['required_engine_id'];
      return required is String && required.isNotEmpty ? required : null;
    }
    final modelMetadata = model['model_metadata'];
    final artifactMetadata = model['metadata'];
    final rawFormat =
        model['format'] ??
        (modelMetadata is Map ? modelMetadata['format'] : null) ??
        (artifactMetadata is Map ? artifactMetadata['format'] : null);
    if (rawFormat is! String || rawFormat.trim().isEmpty) return null;
    final rawTask =
        model['task'] ??
        model['pipeline_tag'] ??
        model['task_label'] ??
        (modelMetadata is Map
            ? modelMetadata['task'] ??
                  modelMetadata['pipeline_tag'] ??
                  modelMetadata['task_label']
            : null) ??
        (artifactMetadata is Map
            ? artifactMetadata['task'] ??
                  artifactMetadata['pipeline_tag'] ??
                  artifactMetadata['task_label']
            : null);
    final rawArchitecture =
        model['architecture'] ??
        (artifactMetadata is Map ? artifactMetadata['architecture'] : null) ??
        (modelMetadata is Map
            ? modelMetadata['architectures'] ??
                  modelMetadata['architecture'] ??
                  modelMetadata['model_type']
            : null);
    final source = model['source'];
    final modelNames = <Object?>[
      model['model_id'],
      model['display_name'],
      model['primary_artifact'],
      source is Map ? source['model_id'] : null,
      artifactMetadata is Map ? artifactMetadata['model_name'] : null,
    ].whereType<String>();
    return RuntimeEngineCatalog.runtimeIdForModel(
      _runtimeEngineCatalog,
      format: rawFormat,
      task: rawTask is String ? rawTask : null,
      architecture: rawArchitecture,
      modelNames: modelNames,
      tags: modelMetadata is Map ? modelMetadata['tags'] : null,
    );
  }

  void _focusRuntimeEngine(String runtimeId) {
    setState(() {
      _focusedRuntimeId = runtimeId;
      _runtimeHandoffModelId = null;
      _runtimeHandoffSourceModelId = null;
      _runtimeHandoffSourceKind = null;
      _runtimeHandoffRevision = null;
      _runtimeHandoffArtifactId = null;
      _runtimeHandoffTask = null;
      _runtimeCompatibility = null;
      _runtimeConsentReviewModelId = null;
      _runtimeConsentReviewTask = null;
      _runtimeConsentRuntimeFilter = null;
      _runtimeConsentCandidates = const [];
      _runtimeConsentError = null;
      _runtimeConsentMessage = null;
      _selectedNavigationIndex = 0;
    });
  }

  Future<void> _loadHardwareTuningSettings() async {
    try {
      final settings = await _tuningStore.load();
      if (!mounted) return;
      setState(() {
        _hardwareTarget = settings.hardwareTarget;
        _hardwareBudgetPercent = settings.cpuBudgetPercent;
        _gpuLayers = settings.gpuLayers;
        _contextSize = settings.contextSize;
        _responseProfile = settings.responseProfile;
        _savedTuning = settings;
        _tuningError = null;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(
        () =>
            _tuningError = 'Could not load saved hardware settings: $exception',
      );
    } finally {
      if (mounted) setState(() => _loadingTuning = false);
    }
  }

  NativeInferenceTuningSettings _currentTuning({
    required bool metalSupported,
  }) => NativeInferenceTuningSettings(
    hardwareTarget: _hardwareTarget,
    cpuBudgetPercent: _hardwareBudgetPercent,
    gpuLayers: _gpuLayers,
    contextSize: _contextSize,
    responseProfile: _responseProfile,
    metalSupported: metalSupported,
  );

  bool _hasUnsavedTuningChanges({required bool metalSupported}) =>
      _tuningError != null ||
      !_currentTuning(
        metalSupported: metalSupported,
      ).hasSameValues(_savedTuning);

  Future<void> _saveHardwareTuning({required bool metalSupported}) async {
    if (_savingTuning || _loadingTuning) return;
    final settings = _currentTuning(metalSupported: metalSupported);
    setState(() {
      _savingTuning = true;
      _tuningError = null;
      _tuningMessage = null;
    });
    try {
      await _tuningStore.save(settings);
      if (!mounted) return;
      setState(() {
        _savedTuning = settings;
        _tuningMessage =
            'Settings saved. They will apply to the next GGUF request.';
      });
    } catch (exception) {
      if (mounted) {
        setState(
          () => _tuningError = 'Could not save hardware settings: $exception',
        );
      }
    } finally {
      if (mounted) setState(() => _savingTuning = false);
    }
  }

  void _discardHardwareTuning() {
    final saved = _savedTuning;
    setState(() {
      _hardwareTarget = saved.hardwareTarget;
      _hardwareBudgetPercent = saved.cpuBudgetPercent;
      _gpuLayers = saved.gpuLayers;
      _contextSize = saved.contextSize;
      _responseProfile = saved.responseProfile;
      _tuningError = null;
      _tuningMessage = 'Unsaved changes discarded.';
    });
  }

  Future<void> _refreshRuntimeActivationStatus() async {
    try {
      final inventory =
          await NativeInferenceService.getManagedRuntimeInventory();
      if (!mounted) return;
      final installed = (inventory['installed_runtimes'] as List)
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .toList(growable: false);
      setState(() {
        _installedRuntimeCandidates
          ..clear()
          ..addAll(installed);
        _runtimeInventoryAvailable = true;
        _runtimeActivationError = null;
      });
    } catch (_) {
      // Preserve the last known inventory; a read failure is not "not installed".
      if (mounted) {
        setState(() {
          _runtimeInventoryAvailable = false;
          _runtimeActivationError = 'Managed runtime inventory is unavailable.';
        });
      }
    }

    try {
      final next =
          await NativeInferenceService.getManagedRuntimeActivationStatus();
      if (!mounted) return;
      setState(() {
        _runtimeActivationStatus = next;
        _runtimeActivationError = null;
      });
    } catch (_) {
      // Inventory remains authoritative for Installed; activation is separately gated.
      if (mounted) setState(() => _runtimeActivationStatus = null);
    }
  }

  Future<void> _activateInstalledRuntime(Map<String, dynamic> candidate) async {
    if (_runtimeActivationBusy) return;
    final runtimeId = candidate['runtime_id'];
    final version = candidate['version'];
    if (runtimeId is! String || version is! String) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Activate managed runtime?'),
        content: Text(
          'MYAGENT will validate the installed dependency closure, run the configured health and capability probes, and then switch the active runtime. Continue with $runtimeId $version?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Activate runtime'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() {
      _runtimeActivationBusy = true;
      _runtimeActivationError = null;
      _runtimeActivationMessage = null;
    });
    try {
      await NativeInferenceService.activateManagedRuntime(
        runtimeId: runtimeId,
        version: version,
      );
      await _refreshRuntimeActivationStatus();
      if (!mounted) return;
      setState(() {
        _runtimeActivationMessage = 'Runtime $runtimeId $version is active.';
      });
      if (_runtimeHandoffModelId != null && _runtimeHandoffTask != null) {
        await _checkRuntimeCompatibility();
      }
    } catch (exception) {
      if (mounted) {
        setState(() => _runtimeActivationError = exception.toString());
      }
    } finally {
      if (mounted) setState(() => _runtimeActivationBusy = false);
    }
  }

  Future<void> _rollbackManagedRuntime() async {
    if (_runtimeActivationBusy) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Roll back active runtime?'),
        content: const Text(
          'The previous installed runtime will be revalidated with the configured health and capability probes before it becomes active.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Roll back'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() {
      _runtimeActivationBusy = true;
      _runtimeActivationError = null;
      _runtimeActivationMessage = null;
    });
    try {
      final result = await NativeInferenceService.rollbackManagedRuntime();
      await _refreshRuntimeActivationStatus();
      if (!mounted) return;
      setState(() {
        _runtimeActivationMessage = result['status'] == 'deactivated'
            ? 'No healthy previous runtime was available; runtime activation is disabled.'
            : 'The previous managed runtime was restored.';
      });
      if (_runtimeHandoffModelId != null && _runtimeHandoffTask != null) {
        await _checkRuntimeCompatibility();
      }
    } catch (exception) {
      if (mounted) {
        setState(() => _runtimeActivationError = exception.toString());
      }
    } finally {
      if (mounted) setState(() => _runtimeActivationBusy = false);
    }
  }

  Future<void> _generateManagedRuntimeModel(String prompt) async {
    final modelId = _runtimeHandoffSourceModelId ?? _runtimeHandoffModelId;
    final task = _runtimeHandoffTask;
    if (_managedRuntimeInferenceBusy ||
        modelId == null ||
        modelId.trim().isEmpty ||
        task != 'text_generation' ||
        _runtimeCompatibility?['model_ready'] != true ||
        prompt.trim().isEmpty) {
      return;
    }
    setState(() {
      _managedRuntimeInferenceBusy = true;
      _managedRuntimeInferenceError = null;
      _managedRuntimeInferenceResponse = null;
    });
    try {
      final result = await NativeInferenceService.generateManagedModel(
        modelId: modelId,
        task: task,
        prompt: prompt.trim(),
        maxTokens: 512,
        threads: 4,
        gpuLayers: _gpuLayers,
        contextSize: _contextSize,
      );
      if (!mounted) return;
      setState(() {
        _managedRuntimeInferenceResponse = result['response'] as String;
      });
    } catch (exception) {
      if (mounted) {
        setState(() {
          _managedRuntimeInferenceError = exception.toString();
        });
      }
    } finally {
      if (mounted) setState(() => _managedRuntimeInferenceBusy = false);
    }
  }

  Future<void> _checkRuntimeCompatibility() async {
    final modelId = _runtimeHandoffModelId;
    final task = _runtimeHandoffTask;
    final sourceModelId = _runtimeHandoffSourceModelId;
    final sourceKind = _runtimeHandoffSourceKind;
    final revision = _runtimeHandoffRevision;
    final artifactId = _runtimeHandoffArtifactId;
    final compatibilityModelId = sourceKind == null ? modelId : sourceModelId;
    if (modelId == null ||
        modelId.trim().isEmpty ||
        compatibilityModelId == null ||
        compatibilityModelId.trim().isEmpty ||
        (sourceKind != null && sourceModelId == null) ||
        _checkingRuntimeCompatibility) {
      return;
    }
    setState(() {
      _checkingRuntimeCompatibility = true;
      _runtimeCompatibility = null;
      _managedRuntimeInferenceError = null;
      _managedRuntimeInferenceResponse = null;
      _runtimeConsentError = null;
      _runtimeConsentMessage = null;
      _runtimeConsentReviewModelId = null;
      _runtimeConsentReviewTask = null;
      _runtimeConsentRuntimeFilter = null;
      _runtimeConsentCandidates = const [];
      _runtimeConsentError = null;
      _runtimeConsentMessage = null;
    });
    try {
      final result =
          await NativeInferenceService.inspectModelRuntimeCompatibility(
            modelId: compatibilityModelId,
            task: task,
            sourceKind: sourceKind,
            revision: _runtimeHandoffRevision,
            artifactId: _runtimeHandoffArtifactId,
          );
      if (!mounted ||
          _runtimeHandoffModelId != modelId ||
          _runtimeHandoffTask != task ||
          _runtimeHandoffSourceModelId != sourceModelId ||
          _runtimeHandoffSourceKind != sourceKind ||
          _runtimeHandoffRevision != revision ||
          _runtimeHandoffArtifactId != artifactId) {
        return;
      }
      setState(() {
        _runtimeCompatibility = result;
        _runtimeConsentMessage = result['model_ready'] == true
            ? 'Model Ready: the active Runtime, signed candidate identity, host target and registered inference adapter match this model.'
            : result['recommendation_status'] == 'compatible' &&
                  result['installable'] == true
            ? 'A signed Runtime candidate and registered inference adapter match this model. Review its exact package, install it and activate it to make the model ready.'
            : result['recommendation_status'] == 'incompatible'
            ? 'The inspected model requirements do not match any signed Runtime candidate for this host. Installation is disabled.'
            : result['recommendation_status'] == 'unknown'
            ? 'Runtime compatibility is unknown because the trusted catalog or supported source evidence is unavailable. No recommendation is made.'
            : result['recommendation_status'] == 'requirements_incomplete'
            ? 'Model requirements are incomplete. MYAGENT will not infer a task, architecture or runtime requirement.'
            : result['readiness'] == 'runtime_inference_adapter_unavailable'
            ? 'A signed Runtime may match the model, but this application has no trusted inference adapter registered for it. Installation is withheld.'
            : 'No compatible installable signed Runtime is verified for this model. Installation is disabled.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeConsentError = exception.toString());
    } finally {
      if (mounted) setState(() => _checkingRuntimeCompatibility = false);
    }
  }

  bool _hasInstallableRuntimeCandidate({String? runtimeId}) {
    final rawCandidates = _runtimeCompatibility?['candidates'];
    if (rawCandidates is! List) return false;
    return rawCandidates.whereType<Map>().any(
      (candidate) =>
          candidate['installable'] == true &&
          candidate['inference_adapter_available'] == true &&
          (runtimeId == null || candidate['runtime_id'] == runtimeId),
    );
  }

  Set<String> _installableRuntimeIds() {
    final rawCandidates = _runtimeCompatibility?['candidates'];
    if (rawCandidates is! List) return const {};
    return rawCandidates
        .whereType<Map>()
        .where(
          (candidate) =>
              candidate['installable'] == true &&
              candidate['inference_adapter_available'] == true &&
              candidate['runtime_id'] is String,
        )
        .map((candidate) => candidate['runtime_id'] as String)
        .toSet();
  }

  Set<String> _standaloneReviewRuntimeIds() {
    final system = status?['system'];
    if (system is! Map) return const {};
    final target = system['runtime_target'];
    final isMacArm64 = target is Map
        ? target['os_name'] == 'darwin' &&
            target['architecture'] == 'arm64' &&
            target['abi'] == 'macos-arm64'
        : target is List &&
            target.length == 4 &&
            target[0] == 'darwin' &&
            target[1] == 'arm64' &&
            target[3] == 'macos-arm64';
    return {
      if (supportsDiffusersStandaloneReviewTarget(target)) 'diffusers',
      if (isMacArm64) 'stable-diffusion.cpp',
    };
  }

  Future<void> _reviewRuntimeCandidates({String? runtimeId}) async {
    if (_reviewingRuntimeCandidates) return;
    if ((runtimeId == 'llama.cpp-cli' || runtimeId == 'stable-diffusion.cpp') &&
        _runtimeHandoffModelId == null) {
      final standaloneReviewScope = jsonEncode(['legacy', '', '', '', '']);
      setState(() {
        _reviewingRuntimeCandidates = true;
        _runtimeConsentError = null;
        _runtimeConsentMessage = null;
        _runtimeConsentReviewModelId = null;
        _runtimeConsentReviewTask = null;
        _runtimeConsentRuntimeFilter = runtimeId;
        _runtimeConsentCandidates = const [];
      });
      try {
        final reviewed = await NativeInferenceService.reviewRuntimeCandidates(
          runtimeId: runtimeId,
        );
        final matchingTarget = reviewed
            .where((candidate) {
              final target = candidate['target'];
              return candidate['runtime_id'] == runtimeId &&
                  candidate['installable'] == true &&
                  target is List &&
                  target.length == 4 &&
                  target[0] == 'darwin' &&
                  target[1] == 'arm64' &&
                  target[2] == 'cpu' &&
                  target[3] == 'macos-arm64';
            })
            .toList(growable: false);
        final directReleaseCandidates = matchingTarget
            .where(
              (candidate) =>
                  candidate['source_kind'] == 'direct_upstream_release',
            )
            .toList(growable: false);
        final candidates = directReleaseCandidates.isNotEmpty
            ? directReleaseCandidates
            : matchingTarget
                  .where(
                    (candidate) =>
                        candidate['source_kind'] == 'signed_manifest_v2',
                  )
                  .toList(growable: false);
        if (!mounted) return;
        setState(() {
          _runtimeConsentReviewModelId = standaloneReviewScope;
          _runtimeConsentReviewTask = null;
          _runtimeConsentCandidates = candidates.length == 1
              ? candidates
              : const [];
          _runtimeConsentMessage = candidates.length == 1
              ? candidates.single['source_kind'] == 'direct_upstream_release'
                    ? "The official ${runtimeId == 'llama.cpp-cli' ? 'llama.cpp' : 'stable-diffusion.cpp'} GitHub Release CPU-compatible build for this Mac is ready for review (Metal acceleration is not yet verified). Selecting Install is the one-time consent; the Runtime remains inactive after installation."
                    : 'A signed ${runtimeId == 'llama.cpp-cli' ? 'llama.cpp' : 'stable-diffusion.cpp'} candidate for this Mac is ready for review. Approval starts the managed download and installation; activation remains separate.'
              : candidates.isEmpty
              ? "No trusted, installable ${runtimeId == 'llama.cpp-cli' ? 'llama.cpp' : 'stable-diffusion.cpp'} release candidate is currently available for macOS arm64 CPU. No download can start without an exact official release candidate."
              : "More than one installable ${runtimeId == 'llama.cpp-cli' ? 'llama.cpp' : 'stable-diffusion.cpp'} candidate matched this host. The operation is withheld until the release selection is unambiguous.";
        });
      } catch (exception) {
        if (!mounted) return;
        setState(() => _runtimeConsentError = exception.toString());
      } finally {
        if (mounted) setState(() => _reviewingRuntimeCandidates = false);
      }
      return;
    }
    final modelId = _runtimeHandoffModelId;
    final task = _runtimeHandoffTask;
    final sourceKind = _runtimeHandoffSourceKind;
    final sourceModelId = _runtimeHandoffSourceModelId;
    final revision = _runtimeHandoffRevision;
    final artifactId = _runtimeHandoffArtifactId;
    final reviewModelId = sourceKind == null ? modelId : sourceModelId;
    if (reviewModelId == null ||
        reviewModelId.trim().isEmpty ||
        (sourceKind == null && task == null)) {
      setState(
        () => _runtimeConsentError =
            'Select a downloaded model with an exact source identity before reviewing installable Runtime candidates.',
      );
      return;
    }
    if (!_hasInstallableRuntimeCandidate(runtimeId: runtimeId)) {
      await _checkRuntimeCompatibility();
      if (!mounted ||
          _runtimeHandoffModelId != modelId ||
          _runtimeHandoffTask != task ||
          _runtimeHandoffSourceModelId != sourceModelId ||
          _runtimeHandoffSourceKind != sourceKind ||
          _runtimeHandoffRevision != revision ||
          _runtimeHandoffArtifactId != artifactId ||
          !_hasInstallableRuntimeCandidate(runtimeId: runtimeId)) {
        if (mounted) {
          setState(
            () => _runtimeConsentError =
                'No compatible, installable and adapter-backed signed candidate is available for this engine and model.',
          );
        }
        return;
      }
    }
    final reviewScope = jsonEncode([
      sourceKind ?? 'legacy',
      reviewModelId,
      revision ?? '',
      artifactId ?? '',
      task ?? '',
    ]);
    setState(() {
      _reviewingRuntimeCandidates = true;
      _runtimeConsentError = null;
      _runtimeConsentMessage = null;
      _runtimeConsentReviewModelId = null;
      _runtimeConsentReviewTask = null;
      _runtimeConsentRuntimeFilter = runtimeId;
      _runtimeConsentCandidates = const [];
    });
    try {
      final reviewedCandidates =
          await NativeInferenceService.reviewRuntimeCandidates(
            modelId: reviewModelId,
            task: task,
            sourceKind: sourceKind,
            revision: revision,
            artifactId: artifactId,
          );
      final candidates = reviewedCandidates
          .where(
            (candidate) =>
                (runtimeId == null || candidate['runtime_id'] == runtimeId) &&
                candidate['installable'] == true,
          )
          .toList(growable: false);
      if (!mounted ||
          _runtimeHandoffModelId != modelId ||
          _runtimeHandoffTask != task ||
          _runtimeHandoffSourceModelId != sourceModelId ||
          _runtimeHandoffSourceKind != sourceKind ||
          _runtimeHandoffRevision != revision ||
          _runtimeHandoffArtifactId != artifactId ||
          !_hasInstallableRuntimeCandidate(runtimeId: runtimeId)) {
        return;
      }
      setState(() {
        _runtimeConsentReviewModelId = reviewScope;
        _runtimeConsentReviewTask = task;
        _runtimeConsentCandidates = candidates;
        _runtimeConsentMessage = candidates.isEmpty
            ? 'No exact installable Runtime candidate is available for this model source.'
            : candidates.every(
                (item) => item['source_kind'] == 'direct_upstream_pypi',
              )
            ? 'The exact PyPI wheelhouse and every wheel digest are bound to this review. Selecting Install is the explicit consent to install it offline.'
            : candidates.every(
                (item) => item['source_kind'] == 'direct_upstream_release',
              )
            ? candidates.first['runtime_id'] == 'stable-diffusion.cpp'
                ? 'The exact official stable-diffusion.cpp GitHub Release and macOS arm64 CPU-compatible archive is bound to this review. Metal acceleration is not yet verified; publisher authenticity is not claimed unless GitHub supplies a matching SHA-256 digest.'
                : 'The exact official llama.cpp GitHub Release and macOS arm64 archive are bound to this review. Publisher authenticity is not claimed unless GitHub supplies a matching SHA-256 digest.'
            : 'The exact signed candidate, immutable artifact and dependency closure are bound. Explicit approval is still required before installation.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeConsentError = exception.toString());
    } finally {
      if (mounted) setState(() => _reviewingRuntimeCandidates = false);
    }
  }

  /// Standalone Diffusers Install: asks the Backend for the exact official-PyPI
  /// wheelhouse review for this Mac. Nothing is downloaded or installed here;
  /// the reviewed candidate's Install button is the one-time consent, exactly
  /// like the standalone llama.cpp flow.
  Future<void> _reviewDiffusersDirectPyPiRuntime() async {
    if (_reviewingRuntimeCandidates) return;
    if (!Platform.isMacOS) {
      setState(
        () => _runtimeConsentError =
            'Diffusers installation is currently supported only on Apple Silicon macOS.',
      );
      return;
    }
    final standaloneReviewScope = jsonEncode([
      'standalone-direct-pypi',
      'diffusers',
    ]);
    setState(() {
      _reviewingRuntimeCandidates = true;
      _runtimeConsentError = null;
      _runtimeConsentMessage = null;
      _runtimeConsentReviewModelId = null;
      _runtimeConsentReviewTask = null;
      _runtimeConsentRuntimeFilter = 'diffusers';
      _runtimeConsentCandidates = const [];
    });
    try {
      final reviewed = await NativeInferenceService.reviewRuntimeCandidates(
        runtimeId: 'diffusers',
      );
      final candidates = reviewed
          .where((candidate) {
            final target = candidate['target'];
            return candidate['runtime_id'] == 'diffusers' &&
                candidate['source_kind'] == 'direct_upstream_pypi' &&
                target is List &&
                target.length == 4 &&
                target[0] == 'darwin' &&
                target[1] == 'arm64' &&
                target[2] == 'metal' &&
                target[3] == 'macos-arm64';
          })
          .toList(growable: false);
      if (!mounted) return;
      setState(() {
        _runtimeConsentReviewModelId = standaloneReviewScope;
        _runtimeConsentReviewTask = null;
        _runtimeConsentCandidates = candidates.length == 1
            ? candidates
            : const [];
        _runtimeConsentMessage = candidates.length == 1
            ? candidates.single['installable'] == true
                  ? 'The exact official PyPI wheelhouse for this Mac is ready for review; every wheel digest is bound to it. Selecting Install is the one-time consent to download and install it offline. The Runtime remains inactive after installation.'
                  : 'The Diffusers wheelhouse was reviewed, but the local Backend Python environment is unavailable (readiness: ${candidates.single['backend_readiness_code']}).'
            : candidates.isEmpty
            ? 'No installable Diffusers wheelhouse is available for this Mac. It requires Apple Silicon macOS 15 or newer and Backend CPython 3.14; no download can start without an exact reviewed candidate.'
            : 'More than one Diffusers candidate matched this host. The operation is withheld until the selection is unambiguous.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeConsentError = exception.toString());
    } finally {
      if (mounted) setState(() => _reviewingRuntimeCandidates = false);
    }
  }

  /// Retained offline-bundle entry point (local release-bundle ZIP). It is no
  /// longer bound to the engine card's Install button, which now uses
  /// [_reviewDiffusersDirectPyPiRuntime].
  // ignore: unused_element
  Future<void> _reviewDiffusersRuntime() async {
    if (_reviewingRuntimeCandidates) return;
    if (!Platform.isMacOS) {
      setState(
        () => _runtimeConsentError =
            'Offline Diffusers bundles are currently supported only on Apple Silicon macOS.',
      );
      return;
    }
    setState(() {
      _reviewingRuntimeCandidates = true;
      _runtimeConsentError = null;
      _runtimeConsentMessage = null;
      _runtimeConsentReviewModelId = null;
      _runtimeConsentReviewTask = null;
      _runtimeConsentRuntimeFilter = 'diffusers';
      _runtimeConsentCandidates = const [];
    });
    Directory? temporaryDirectory;
    try {
      final selection = await FilePicker.pickFile(type: FileType.any);
      if (selection == null || !mounted) return;
      final sourcePath = selection.path;
      if (sourcePath == null ||
          sourcePath.trim().isEmpty ||
          !sourcePath.toLowerCase().endsWith('.zip')) {
        throw StateError('Select the Diffusers release-bundle ZIP file.');
      }
      final sourceType = await FileSystemEntity.type(
        sourcePath,
        followLinks: false,
      );
      if (sourceType != FileSystemEntityType.file) {
        throw StateError(
          'The selected release bundle must be a regular file, not a symbolic link or special file.',
        );
      }
      final source = File(sourcePath);
      final sourceSize = await source.length();
      const maxArchiveBytes = 1024 * 1024 * 1024 + 16 * 1024 * 1024;
      if (sourceSize < 1 || sourceSize > maxArchiveBytes) {
        throw StateError(
          'The selected release bundle exceeds the 1 GiB archive limit.',
        );
      }
      temporaryDirectory = await Directory.systemTemp.createTemp(
        'myagent-diffusers-offline-bundle-',
      );
      final stagedArchive = File(
        '${temporaryDirectory.path}/selected-diffusers-release.zip',
      );
      await source.copy(stagedArchive.path);
      final candidate =
          await NativeInferenceService.reviewDiffusersOfflineBundle(
            archivePath: stagedArchive.path,
          );
      if (!mounted) return;
      setState(() {
        _runtimeConsentReviewModelId = jsonEncode([
          'standalone-offline-bundle',
          'diffusers',
        ]);
        _runtimeConsentReviewTask = null;
        _runtimeConsentRuntimeFilter = 'diffusers';
        _runtimeConsentCandidates = [candidate];
        _runtimeConsentMessage =
            'Offline bundle integrity verified and copied into private app storage. Installation remains locked until wheel-by-wheel security review is approved and the macOS deny-network isolation preflight passes.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeConsentError = exception.toString());
    } finally {
      if (temporaryDirectory != null) {
        try {
          if (await temporaryDirectory.exists()) {
            await temporaryDirectory.delete(recursive: true);
          }
        } catch (_) {
          // The Backend has already copied and verified the selected archive;
          // cleanup failure must not mask the review result.
        }
      }
      if (mounted) setState(() => _reviewingRuntimeCandidates = false);
    }
  }

  Future<void> _reviewOpenVinoRuntime() async {
    if (_reviewingRuntimeCandidates) return;
    const reviewScope = 'direct-upstream-openvino';
    setState(() {
      _reviewingRuntimeCandidates = true;
      _runtimeConsentError = null;
      _runtimeConsentMessage = null;
      _runtimeConsentRuntimeFilter = 'openvino';
      _runtimeConsentCandidates = const [];
    });
    try {
      final reviewed = await NativeInferenceService.reviewRuntimeCandidates(
        runtimeId: 'openvino',
      );
      final candidates = reviewed
          .where(
            (candidate) =>
                candidate['source_kind'] == 'direct_upstream_pypi' &&
                candidate['runtime_id'] == 'openvino' &&
                candidate['installable'] == true,
          )
          .toList(growable: false);
      if (!mounted) return;
      setState(() {
        _runtimeConsentReviewModelId = reviewScope;
        _runtimeConsentReviewTask = null;
        _runtimeConsentCandidates = candidates;
        _runtimeConsentMessage = candidates.isEmpty
            ? 'No complete, byte-verified OpenVINO PyPI wheelhouse is available for this host and Python version.'
            : 'Review each PyPI wheel and digest. Selecting Install is the explicit consent to install the exact wheelhouse offline.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeConsentError = exception.toString());
    } finally {
      if (mounted) {
        setState(() => _reviewingRuntimeCandidates = false);
      }
    }
  }

  Future<void> _installMlxLmRuntime() async {
    if (_reviewingRuntimeCandidates) return;
    setState(() {
      _reviewingRuntimeCandidates = true;
      _runtimeConsentError = null;
      _runtimeConsentMessage = 'Preparing the MLX-LM PyPI dependency review.';
      _runtimeConsentRuntimeFilter = 'mlx-lm';
      _runtimeConsentCandidates = const [];
    });
    try {
      final result = await NativeInferenceService.installMlxLmRuntime(
        onProgress: (message) {
          if (!mounted) return;
          setState(() => _runtimeConsentMessage = message);
        },
      );
      if (!mounted) return;
      final operationId = result['operation_id'];
      if (operationId is! String) {
        throw const FormatException(
          'MLX-LM installation response omitted its operation ID.',
        );
      }
      setState(() {
        _runtimeConsentCandidates = const [];
        _runtimeConsentMessage =
            'Installation operation started. Progress and cancellation are available below.';
      });
      await _followRuntimeInstallOperation(operationId);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeConsentError = exception.toString());
    } finally {
      if (mounted) setState(() => _reviewingRuntimeCandidates = false);
    }
  }

  Future<void> _decideRuntimeCandidate(
    Map<String, dynamic> candidate,
    String action,
  ) async {
    final reviewId = candidate['review_id'];
    if (reviewId is! String || _runtimeConsentPending.contains(reviewId))
      return;
    final currentReviewScope = jsonEncode([
      _runtimeHandoffSourceKind ?? 'legacy',
      (_runtimeHandoffSourceKind == null
              ? _runtimeHandoffModelId
              : _runtimeHandoffSourceModelId) ??
          '',
      _runtimeHandoffRevision ?? '',
      _runtimeHandoffArtifactId ?? '',
      _runtimeHandoffTask ?? '',
    ]);
    final directUpstream =
        candidate['source_kind'] == 'direct_upstream_pypi' ||
        candidate['source_kind'] == 'direct_upstream_release';
    final standaloneLlamaCandidate =
        _runtimeHandoffModelId == null &&
        {'llama.cpp-cli', 'stable-diffusion.cpp'}
            .contains(_runtimeConsentRuntimeFilter) &&
        candidate['runtime_id'] == _runtimeConsentRuntimeFilter &&
        (candidate['source_kind'] == 'signed_manifest_v2' ||
            candidate['source_kind'] == 'direct_upstream_release');
    final standaloneSignedEngineCandidate =
        candidate['source_kind'] == 'signed_manifest_v2' &&
        _runtimeConsentRuntimeFilter == candidate['runtime_id'] &&
        _runtimeConsentReviewModelId ==
            jsonEncode(['standalone-engine', candidate['runtime_id']]) &&
        _runtimeConsentReviewTask == null;
    if (action == 'approve' && candidate['installable'] != true) {
      return;
    }
    if (action == 'approve' &&
        !directUpstream &&
        !standaloneLlamaCandidate &&
        !standaloneSignedEngineCandidate &&
        (_runtimeConsentReviewModelId != currentReviewScope ||
            _runtimeConsentReviewTask != _runtimeHandoffTask ||
            !_hasInstallableRuntimeCandidate(
              runtimeId: _runtimeConsentRuntimeFilter,
            ) ||
            (_runtimeConsentRuntimeFilter != null &&
                candidate['runtime_id'] != _runtimeConsentRuntimeFilter))) {
      return;
    }
    final isUpdate = candidate['is_update'] == true;
    if (action == 'approve' && isUpdate && !directUpstream) {
      final confirmed = await showDialog<bool>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Approve runtime update?'),
          content: Text(
            'This explicitly approves replacing version ${candidate['installed_version']} with ${candidate['version']}. After fresh signature and candidate verification, the runtime and its required dependencies will be downloaded and installed. The installed version remains inactive until the separate activation step.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(dialogContext).pop(true),
              child: const Text('Approve update'),
            ),
          ],
        ),
      );
      if (confirmed != true || !mounted) return;
    }
    final isDiffusersPyPi =
        candidate['runtime_id'] == 'diffusers' &&
        candidate['source_kind'] == 'direct_upstream_pypi';
    setState(() {
      _runtimeConsentPending.add(reviewId);
      _runtimeConsentError = null;
      _runtimeConsentMessage = action == 'approve' && isDiffusersPyPi
          ? 'Revalidating the reviewed Diffusers wheelhouse and macOS XPC Worker readiness. Installation will start automatically when this check succeeds.'
          : null;
    });
    try {
      final result = await NativeInferenceService.decideRuntimeCandidate(
        reviewId: reviewId,
        action: action,
        explicitUpdateApproval: action == 'approve' && isUpdate,
        timeout: isDiffusersPyPi
            ? const Duration(seconds: 180)
            : const Duration(seconds: 20),
      );
      if (!mounted) return;
      setState(() {
        _runtimeConsentCandidates = _runtimeConsentCandidates
            .where((item) => item['review_id'] != reviewId)
            .toList(growable: false);
        _runtimeConsentMessage = result['status'] == 'installing'
            ? 'Installation operation started. Progress and cancellation are available below.'
            : result['status'] == 'review_required'
            ? 'Candidate changed or expired. Review the current candidate again.'
            : result['status'] == 'decline'
            ? 'Candidate declined. No download or installation was started.'
            : 'Candidate deferred. No download or installation was started.';
      });
      if (result['status'] == 'installing') {
        final operationId = result['operation_id'];
        if (operationId is! String) {
          throw const FormatException(
            'Runtime install response omitted its operation ID.',
          );
        }
        await _followRuntimeInstallOperation(operationId);
      }
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeConsentError = exception.toString());
    } finally {
      if (mounted) {
        setState(() => _runtimeConsentPending.remove(reviewId));
      }
    }
  }

  Future<void> _restoreRuntimeInstallOperation() async {
    try {
      final operation =
          await NativeInferenceService.getLatestRuntimeInstallOperation();
      if (!mounted || operation == null) return;

      // A terminal result belongs to a previous user-initiated attempt. Do not
      // present it as a new/current installation when the app is reopened.
      // Active operations are still recovered and followed across restarts.
      if (!const {'queued', 'running'}.contains(operation['status'])) {
        if (operation['status'] == 'completed') {
          await _refreshRuntimeActivationStatus();
        }
        return;
      }

      setState(() => _runtimeInstallOperation = operation);
      final operationId = operation['operation_id'];
      if (operationId is String) {
        await _followRuntimeInstallOperation(operationId);
      }
    } catch (exception) {
      if (mounted) {
        setState(() => _runtimeConsentError = exception.toString());
      }
    }
  }

  Future<void> _followRuntimeInstallOperation(String operationId) async {
    while (mounted) {
      final operation = await NativeInferenceService.getRuntimeInstallOperation(
        operationId: operationId,
      );
      if (!mounted) return;
      setState(() => _runtimeInstallOperation = operation);
      final state = operation['status'];
      if (!const {'queued', 'running'}.contains(state)) {
        if (state == 'completed' && operation['result'] is Map) {
          final result = Map<String, dynamic>.from(operation['result'] as Map);
          final packages = result['installed_packages'];
          if (packages is List) {
            setState(() {
              for (final raw in packages.whereType<Map>()) {
                final item = Map<String, dynamic>.from(raw);
                _installedRuntimeCandidates.removeWhere(
                  (installed) =>
                      installed['runtime_id'] == item['runtime_id'] &&
                      installed['version'] == item['version'],
                );
                _installedRuntimeCandidates.add(item);
              }
              _runtimeConsentMessage =
                  'Runtime dependency closure installed and verified. It remains inactive until the separate Health Check and activation step.';
            });
          }
          await _refreshRuntimeActivationStatus();
        } else if (state == 'cancelled') {
          if (mounted) {
            setState(
              () => _runtimeConsentMessage =
                  'Runtime installation cancelled. Any incomplete staging was handled by the installer recovery rules.',
            );
          }
        } else if (state == 'failed') {
          if (mounted) {
            setState(
              () => _runtimeConsentError =
                  'Runtime installation failed: ${operation['error_code'] ?? 'RUNTIME_INSTALL_FAILED'}',
            );
          }
        }
        return;
      }
      await Future<void>.delayed(const Duration(milliseconds: 500));
    }
  }

  Future<void> _cancelRuntimeInstallOperation() async {
    final operationId = _runtimeInstallOperation?['operation_id'];
    if (operationId is! String || _runtimeInstallCancelling) return;
    setState(() => _runtimeInstallCancelling = true);
    try {
      final operation =
          await NativeInferenceService.cancelRuntimeInstallOperation(
            operationId: operationId,
          );
      if (mounted) setState(() => _runtimeInstallOperation = operation);
    } catch (exception) {
      if (mounted) setState(() => _runtimeConsentError = exception.toString());
    } finally {
      if (mounted) setState(() => _runtimeInstallCancelling = false);
    }
  }

  Future<void> _refresh() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final next = await NativeInferenceService.getStatus();
      if (!mounted) return;
      setState(() {
        status = next;
        loading = false;
      });
      // The backend status call profiles this host's OS, architecture, and RAM.
      // Use that scan to fetch compatible suggestions and probe the local Ollama
      // daemon, so users do not have to discover either action manually.
      await Future.wait([
        _refreshLocalOllamaModels(),
        _searchOnlineModels(page: 0),
      ]);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        error = exception.toString();
        loading = false;
      });
    }
  }

  @override
  void dispose() {
    // Managed Runtime inference panel owns its prompt controller.
    _repoController.dispose();
    _revisionController.dispose();
    _filenameController.dispose();
    _catalogQueryController.dispose();
    _ollamaPullController.dispose();
    super.dispose();
  }

  Future<void> _refreshHuggingFaceCredentialStatus() async {
    try {
      final configured =
          await NativeInferenceService.getHuggingFaceCredentialStatus();
      if (mounted) {
        setState(() {
          _huggingFaceTokenConfigured = configured;
          _huggingFaceCredentialError = null;
        });
      }
    } catch (exception) {
      if (mounted) {
        setState(() => _huggingFaceCredentialError = exception.toString());
      }
    }
  }

  Future<void> _connectHuggingFace() async {
    if (_connectingHuggingFace) return;
    setState(() {
      _connectingHuggingFace = true;
      _huggingFaceCredentialError = null;
    });
    try {
      await NativeInferenceService.authenticateHuggingFace(
        onAuthorizationRequired: (authorizationUri) async {
          final opened = await launchUrl(
            authorizationUri,
            mode: LaunchMode.externalApplication,
          );
          if (!opened) {
            throw StateError('Could not open the Hugging Face sign-in page.');
          }
        },
      );
      final pendingPackage = _pendingHuggingFacePackageAuth;
      final pendingDownloadRepo = _pendingHuggingFaceDownloadRepo;
      final pendingDetailRepo = _pendingHuggingFaceDetailRepo;
      if (mounted) {
        setState(() {
          _huggingFaceTokenConfigured = true;
          _pendingHuggingFacePackageAuth = null;
          _pendingHuggingFaceDownloadRepo = null;
          _pendingHuggingFaceDetailRepo = null;
        });
      }
      if (!mounted) return;
      if (pendingPackage != null) {
        await _startHuggingFaceModelPackage(pendingPackage);
      } else if (pendingDownloadRepo != null) {
        await _downloadHuggingFaceModelFromCard(pendingDownloadRepo);
      } else if (pendingDetailRepo != null) {
        await _showOnlineModelDetail(pendingDetailRepo);
      }
    } catch (exception) {
      if (mounted) {
        setState(() {
          _huggingFaceCredentialError = exception.toString();
        });
      }
    } finally {
      if (mounted) {
        setState(() => _connectingHuggingFace = false);
      }
    }
  }

  Future<void> _deleteHuggingFaceCredential() async {
    if (_connectingHuggingFace) return;
    setState(() {
      _connectingHuggingFace = true;
      _huggingFaceCredentialError = null;
    });
    try {
      await NativeInferenceService.deleteHuggingFaceToken();
      if (mounted) {
        setState(() => _huggingFaceTokenConfigured = false);
      }
    } catch (exception) {
      if (mounted) {
        setState(() => _huggingFaceCredentialError = exception.toString());
      }
    } finally {
      if (mounted) {
        setState(() => _connectingHuggingFace = false);
      }
    }
  }

  Future<void> _refreshManagedStorage() async {
    try {
      final result = await NativeInferenceService.getManagedStorageStatus();
      if (!mounted) return;
      setState(() {
        _managedStorage = result;
        _storageError = null;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _storageError = exception.toString());
    }
  }

  Future<void> _refreshManagedLocalPackages() async {
    try {
      final result =
          await NativeInferenceService.listManagedLocalModelPackages();
      final rawPackages = result['packages'];
      final rawFolders = result['folders'];
      if (!mounted || rawPackages is! List || rawFolders is! List) return;
      setState(() {
        _localModelImportError = null;
        final importedPackages = rawPackages.whereType<Map>().map((item) {
          final package = Map<String, dynamic>.from(item);
          final packageId =
              package['package_id']?.toString() ?? 'local-package';
          final fileCount = package['file_count'] ?? 0;
          final size = package['total_size_bytes'] ?? 0;
          final capabilities =
              (package['detected_capabilities'] as List?)
                  ?.whereType<String>()
                  .toList(growable: false) ??
              const <String>[];
          final specialty = capabilities.isEmpty
              ? 'Specialty not identified'
              : 'Specialty: ${capabilities.join(', ')}';
          return {
            ...package,
            'model_id': packageId,
            'display_name': package['display_name'] ?? packageId,
            'size_bytes': size,
            'format': 'local package',
            'artifact_type': 'local_package',
            'description':
                'Imported local package · $fileCount files · $specialty. Runtime compatibility has not been verified.',
            'source_kind': 'Imported from this computer',
          };
        });
        final discoveredFolders = rawFolders.whereType<Map>().map((item) {
          final folder = Map<String, dynamic>.from(item);
          final folderId = folder['model_id']?.toString() ?? 'local-folder';
          final fileCount = folder['file_count'] ?? 0;
          final size = folder['total_size_bytes'] ?? 0;
          final complete = folder['inventory_complete'] == true;
          final capabilities =
              (folder['detected_capabilities'] as List?)
                  ?.whereType<String>()
                  .toList(growable: false) ??
              const <String>[];
          final specialty = capabilities.isEmpty
              ? 'Specialty not identified'
              : 'Specialty: ${capabilities.join(', ')}';
          return {
            ...folder,
            'model_id': folderId,
            'display_name': folder['display_name'] ?? folderId,
            'size_bytes': size,
            'format': 'local folder',
            'artifact_type': 'local_folder',
            'description':
                'Folder detected in managed model storage · $fileCount files · $specialty'
                '${complete ? '' : ' (inventory capped)'}. Runtime compatibility has not been verified.',
            'source_kind': 'Copied into MYAGENT model storage',
          };
        });
        _managedLocalPackages = [...importedPackages, ...discoveredFolders];
      });
    } catch (exception) {
      if (mounted)
        setState(() => _localModelImportError = exception.toString());
    }
  }

  Future<void> _setupManagedStorage() async {
    if (_settingUpStorage) return;
    setState(() {
      _settingUpStorage = true;
      _storageError = null;
      _storageMessage = null;
    });
    try {
      final result = await NativeInferenceService.setupManagedStorage();
      if (!mounted) return;
      setState(() {
        _managedStorage = result;
        _storageMessage = 'Private model and Runtime storage are ready.';
      });
      await _refreshManagedModels();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _storageError = exception.toString());
    } finally {
      if (mounted) setState(() => _settingUpStorage = false);
    }
  }

  Future<void> _editManagedStoragePath() async {
    if (_editingStoragePath || _settingUpStorage || _importingLocalModel)
      return;
    final currentPath = _managedStorage?['model_root'];
    final controller = TextEditingController(
      text: currentPath is String ? currentPath : '',
    );
    String? selectedPath;
    try {
      selectedPath = await showDialog<String>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Edit model storage location'),
          content: SizedBox(
            width: 560,
            child: TextField(
              controller: controller,
              autofocus: true,
              autocorrect: false,
              decoration: const InputDecoration(
                labelText: 'Existing absolute directory',
                helperText:
                    'The backend validates safety and write access. Existing files are not moved.',
                border: OutlineInputBorder(),
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () =>
                  Navigator.of(dialogContext).pop(controller.text.trim()),
              child: const Text('Validate and save'),
            ),
          ],
        ),
      );
      if (selectedPath == null || selectedPath.trim().isEmpty) return;
      setState(() {
        _editingStoragePath = true;
        _storageError = null;
        _storageMessage = null;
      });
      final result = await NativeInferenceService.updateManagedStorageLocation(
        storageKind: 'model_root',
        path: selectedPath,
      );
      if (!mounted) return;
      setState(() {
        _managedStorage = result;
        _storageMessage =
            'Model location updated. Existing files were not moved.';
      });
      await _refreshManagedModels();
    } catch (exception) {
      if (mounted) setState(() => _storageError = exception.toString());
    } finally {
      controller.dispose();
      if (mounted) setState(() => _editingStoragePath = false);
    }
  }

  Future<void> _importLocalModel() async {
    if (_importingLocalModel) return;
    setState(() {
      _importingLocalModel = true;
      _localModelImportError = null;
      _localModelImportMessage = null;
    });
    Directory? temporaryDirectory;
    String? managedStorageAccessToken;
    try {
      final choice = await showDialog<String>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Import a local model'),
          content: const Text(
            'Choose a model file or a complete model folder. The original source will remain untouched.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancel'),
            ),
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop('file'),
              child: const Text('Choose file'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(dialogContext).pop('folder'),
              child: const Text('Choose folder'),
            ),
          ],
        ),
      );
      if (choice == null || !mounted) return;

      String? sourcePath;
      if (choice == 'folder') {
        sourcePath = await FilePicker.getDirectoryPath(
          dialogTitle: 'Choose model folder',
        );
      } else {
        final selection = await FilePicker.pickFile(type: FileType.any);
        sourcePath = selection?.path;
      }
      if (sourcePath == null || sourcePath.trim().isEmpty) return;

      final entityType = await FileSystemEntity.type(
        sourcePath,
        followLinks: false,
      );
      if (entityType == FileSystemEntityType.link ||
          (entityType != FileSystemEntityType.file &&
              entityType != FileSystemEntityType.directory)) {
        throw StateError(
          'The selected source must be a regular file or directory, not a symbolic link or special file.',
        );
      }
      if (entityType == FileSystemEntityType.directory) {
        await for (final entry in Directory(
          sourcePath,
        ).list(recursive: true, followLinks: false)) {
          final type = await FileSystemEntity.type(
            entry.path,
            followLinks: false,
          );
          if (type == FileSystemEntityType.link ||
              (type != FileSystemEntityType.file &&
                  type != FileSystemEntityType.directory)) {
            throw StateError(
              'The selected model folder contains a symbolic link or unsupported filesystem entry.',
            );
          }
        }
      }

      if (!Platform.isMacOS) {
        throw UnsupportedError(
          'Folder/file packaging currently requires macOS Finder tooling.',
        );
      }
      final managedModelRoot = _managedStorage?['model_root'];
      if (managedModelRoot is! String || managedModelRoot.trim().isEmpty) {
        throw StateError('Managed model storage is not ready.');
      }
      if (entityType == FileSystemEntityType.directory) {
        final sourceCanonical = await Directory(
          sourcePath,
        ).resolveSymbolicLinks();
        final managedCanonical = await Directory(
          managedModelRoot,
        ).resolveSymbolicLinks();
        if (managedCanonical == sourceCanonical ||
            managedCanonical.startsWith(
              '$sourceCanonical${Platform.pathSeparator}',
            )) {
          throw StateError(
            'Choose a model folder that does not contain MYAGENT managed model storage.',
          );
        }
      }
      managedStorageAccessToken =
          await NativeInferenceService.beginManagedModelStorageAccess(
            expectedPath: managedModelRoot,
          );
      if (managedStorageAccessToken == null) return;
      temporaryDirectory = await Directory(
        managedModelRoot,
      ).createTemp('.myagent-local-model-import-');
      final sourceName = sourcePath
          .split(Platform.pathSeparator)
          .where((part) => part.isNotEmpty)
          .last;
      final normalizedName = sourceName
          .replaceAll(RegExp(r'[^A-Za-z0-9._ -]'), '_')
          .trim();
      final safeName = normalizedName.isEmpty ? 'model' : normalizedName;
      final archiveBaseName = safeName.length > 180
          ? safeName.substring(0, 180)
          : safeName;
      final archiveName = '$archiveBaseName.zip';
      final archivePath = '${temporaryDirectory.path}/$archiveName';
      final archiveArguments = <String>['-c', '-k', '--norsrc'];
      if (entityType == FileSystemEntityType.directory) {
        archiveArguments.add('--keepParent');
      }
      archiveArguments.addAll([sourcePath, archivePath]);
      final process = await Process.run('/usr/bin/ditto', archiveArguments);
      if (process.exitCode != 0) {
        throw StateError(
          'Could not package the selected model (ditto exit ${process.exitCode}): '
          '${process.stderr.toString().trim()}',
        );
      }
      final archiveValidation = await Process.run('/usr/bin/unzip', [
        '-t',
        archivePath,
      ]);
      if (archiveValidation.exitCode != 0) {
        final diagnostic = [
          archiveValidation.stdout.toString().trim(),
          archiveValidation.stderr.toString().trim(),
        ].where((value) => value.isNotEmpty).join('\n');
        final boundedDiagnostic = diagnostic.length > 4000
            ? diagnostic.substring(diagnostic.length - 4000)
            : diagnostic;
        final archiveSize = await File(archivePath).length();
        throw StateError(
          'The generated model ZIP failed local integrity validation '
          '(unzip exit ${archiveValidation.exitCode}, '
          'archive size $archiveSize bytes). '
          '${boundedDiagnostic.isEmpty ? 'No diagnostic output was reported.' : boundedDiagnostic}',
        );
      }
      final existingModelIds = _managedModels
          .map((model) => model['model_id'])
          .whereType<String>()
          .toSet();
      final result = await NativeInferenceService.importLocalModelPackage(
        archivePath: archivePath,
        archiveName: archiveName,
      );
      if (!mounted) return;
      final package = result['package'] is Map
          ? Map<String, dynamic>.from(result['package'] as Map)
          : const <String, dynamic>{};
      setState(() {
        _localModelImportMessage =
            'Imported ${package['display_name'] ?? archiveBaseName}. The original source was not moved or deleted. Runtime compatibility will be checked from inspected metadata; missing task metadata remains requirements-incomplete.';
        _selectedNavigationIndex = 0;
      });
      await _refreshManagedModels();
      await _refreshManagedLocalPackages();
      final importedModels = _managedModels
          .where(
            (model) =>
                model['model_id'] is String &&
                !existingModelIds.contains(model['model_id']),
          )
          .toList(growable: false);
      if (mounted && importedModels.length == 1) {
        setState(() {
          _runtimeHandoffModelId = importedModels.single['model_id'] as String;
          _runtimeHandoffSourceModelId =
              importedModels.single['model_id'] as String;
          _runtimeHandoffSourceKind = 'local_file';
          _runtimeHandoffRevision = null;
          _runtimeHandoffArtifactId = null;
          final modelMetadata = package['model_metadata'];
          final pipelineTag = modelMetadata is Map
              ? modelMetadata['pipeline_tag']
              : null;
          _runtimeHandoffTask =
              pipelineTag is String && pipelineTag.trim().isNotEmpty
              ? pipelineTag.trim().toLowerCase()
              : null;
          _runtimeCompatibility = null;
          _runtimeConsentReviewModelId = null;
          _runtimeConsentReviewTask = null;
        });
      }
      if (mounted && importedModels.length == 1) {
        await _checkRuntimeCompatibility();
      }
    } catch (exception) {
      if (mounted)
        setState(() => _localModelImportError = exception.toString());
    } finally {
      try {
        if (temporaryDirectory != null && await temporaryDirectory.exists()) {
          await temporaryDirectory.delete(recursive: true);
        }
      } catch (_) {
        // A failed temporary-archive cleanup must not leave the import control locked.
      }
      try {
        if (managedStorageAccessToken != null) {
          await NativeInferenceService.endManagedModelStorageAccess(
            managedStorageAccessToken,
          );
        }
      } catch (_) {
        // The native host also releases outstanding scopes on application exit.
      }
      if (mounted) setState(() => _importingLocalModel = false);
    }
  }

  Widget _managedStorageSection() {
    final configured = _managedStorage?['storage_configured'] == true;
    final ready = _managedStorage?['model_root_ready'] == true;
    final setupRequired = _managedStorage?['setup_required'] != false;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'Model files use a dedicated local folder. Changing its location affects future model operations only; existing files are not moved.',
          style: TextStyle(
            color: MyAgentTokens.textSecondary,
            fontSize: 14,
            height: 1.35,
          ),
        ),
        const SizedBox(height: 24),
        _statusRow(
          'Model storage',
          ready ? 'Ready' : 'Not initialized',
          color: ready ? MyAgentTokens.success : MyAgentTokens.warning,
        ),
        if (_managedStorage?['model_root'] is String)
          _statusRow(
            'Model location',
            _managedStorage!['model_root'] as String,
          ),
        if (_storageError != null)
          Text(
            _storageError!,
            style: const TextStyle(color: MyAgentTokens.danger),
          ),
        if (_storageMessage != null)
          Text(
            _storageMessage!,
            style: const TextStyle(color: MyAgentTokens.success),
          ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 18,
          runSpacing: 6,
          children: [
            FilledButton.icon(
              key: const ValueKey<String>(
                'native-inference-edit-managed-storage',
              ),
              onPressed: _editingStoragePath || _settingUpStorage || !configured
                  ? null
                  : _editManagedStoragePath,
              icon: _editingStoragePath
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.edit_location_alt_outlined),
              label: Text(
                _editingStoragePath
                    ? 'Validating location…'
                    : 'Edit model location',
              ),
            ),
            TextButton.icon(
              key: const ValueKey<String>(
                'native-inference-setup-managed-storage',
              ),
              onPressed: _settingUpStorage || !configured || !setupRequired
                  ? null
                  : _setupManagedStorage,
              icon: _settingUpStorage
                  ? const SizedBox(
                      width: 14,
                      height: 14,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.folder_open, size: 18),
              label: Text(
                _settingUpStorage
                    ? 'Preparing private storage…'
                    : setupRequired
                    ? 'Set up storage'
                    : 'Storage ready',
              ),
            ),
          ],
        ),
        if (!configured)
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: Text(
              'The platform launcher has not supplied a safe application storage root. Setup is blocked; no fallback path will be guessed.',
              style: TextStyle(color: MyAgentTokens.warning),
            ),
          ),
      ],
    );
  }

  Widget _runtimeStorageSection() {
    final configured = _managedStorage?['storage_configured'] == true;
    final ready = _managedStorage?['runtime_root_ready'] == true;
    final setupRequired = _managedStorage?['setup_required'] != false;
    return _section('Runtime Storage', [
      const Text(
        'Runtime engines are installed locally in this folder, independently of Model Storage. Changing it does not move or remove installed engines.',
        style: TextStyle(
          color: MyAgentTokens.textSecondary,
          fontSize: 13,
          height: 1.35,
        ),
      ),
      const SizedBox(height: 10),
      _statusRow(
        'Runtime storage',
        ready ? 'Ready' : 'Not initialized',
        color: ready ? MyAgentTokens.success : MyAgentTokens.warning,
      ),
      if (_managedStorage?['runtime_root'] is String)
        _statusRow(
          'Runtime location',
          _managedStorage!['runtime_root'] as String,
        ),
      if (_storageError != null)
        Text(
          _storageError!,
          style: const TextStyle(color: MyAgentTokens.danger),
        ),
      if (_storageMessage != null)
        Text(
          _storageMessage!,
          style: const TextStyle(color: MyAgentTokens.success),
        ),
      const SizedBox(height: 10),
      Wrap(
        spacing: 12,
        runSpacing: 6,
        children: [
          OutlinedButton.icon(
            key: const ValueKey<String>(
              'native-inference-edit-runtime-storage',
            ),
            onPressed:
                _editingRuntimeStoragePath || _settingUpStorage || !configured
                ? null
                : _editRuntimeStoragePath,
            icon: _editingRuntimeStoragePath
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.drive_file_move_outline),
            label: Text(
              _editingRuntimeStoragePath
                  ? 'Validating location…'
                  : 'Change Runtime location',
            ),
          ),
          TextButton(
            onPressed: _settingUpStorage || !configured || !setupRequired
                ? null
                : _setupManagedStorage,
            child: Text(
              setupRequired
                  ? 'Set up storage folders'
                  : 'Storage folders ready',
            ),
          ),
        ],
      ),
    ]);
  }

  Future<void> _editRuntimeStoragePath() async {
    if (_editingRuntimeStoragePath || _settingUpStorage || _importingLocalModel)
      return;
    final current = _managedStorage?['runtime_root'];
    final controller = TextEditingController(
      text: current is String ? current : '',
    );
    String? selected;
    try {
      selected = await showDialog<String>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Change Runtime storage location'),
          content: SizedBox(
            width: 560,
            child: TextField(
              controller: controller,
              autofocus: true,
              autocorrect: false,
              decoration: const InputDecoration(
                labelText: 'Existing absolute directory',
                helperText:
                    'The backend validates safety and write access. Existing Runtime files are not moved.',
                border: OutlineInputBorder(),
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () =>
                  Navigator.of(dialogContext).pop(controller.text.trim()),
              child: const Text('Validate and save'),
            ),
          ],
        ),
      );
      if (selected == null || selected.trim().isEmpty) return;
      setState(() {
        _editingRuntimeStoragePath = true;
        _storageError = null;
        _storageMessage = null;
      });
      final result = await NativeInferenceService.updateManagedStorageLocation(
        storageKind: 'runtime_root',
        path: selected,
      );
      if (!mounted) return;
      setState(() {
        _managedStorage = result;
        _storageMessage =
            'Runtime location updated. Existing engines were not moved.';
      });
      await _refreshRuntimeActivationStatus();
    } catch (exception) {
      if (mounted) setState(() => _storageError = exception.toString());
    } finally {
      controller.dispose();
      if (mounted) setState(() => _editingRuntimeStoragePath = false);
    }
  }

  void _invalidateArtifactReview() {
    if (_reviewedArtifact == null && !_downloadConsent) return;
    setState(() {
      _reviewedArtifact = null;
      _downloadConsent = false;
      _artifactMessage =
          'Artifact inputs changed. Review the source metadata again before downloading.';
      _artifactError = null;
    });
  }

  Future<void> _reviewArtifact() async {
    FocusScope.of(context).unfocus();
    setState(() {
      _reviewingArtifact = true;
      _reviewedArtifact = null;
      _downloadConsent = false;
      _artifactMessage = null;
      _artifactError = null;
    });
    try {
      final result = await NativeInferenceService.reviewHuggingFaceArtifact(
        repoId: _repoController.text,
        revision: _revisionController.text,
        filename: _filenameController.text,
      );
      if (!mounted) return;
      setState(() {
        _reviewedArtifact = result;
        _artifactMessage = result['review_metadata_complete'] == true
            ? 'Pinned source metadata verified. Review the digest and license before consenting.'
            : 'Source metadata is incomplete; download is disabled.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _artifactError = exception.toString());
    } finally {
      if (mounted) setState(() => _reviewingArtifact = false);
    }
  }

  Future<void> _downloadReviewedArtifact() async {
    final review = _reviewedArtifact;
    if (review == null ||
        review['review_metadata_complete'] != true ||
        !_downloadConsent ||
        _downloadingArtifact)
      return;
    setState(() {
      _downloadingArtifact = true;
      _cancellingArtifactDownload = false;
      _activeArtifactDownloadTaskId = null;
      _artifactDownloadProgressPercent = null;
      _artifactDownloadBytesReceived = 0;
      _artifactDownloadTotalBytes = null;
      _artifactError = null;
      _artifactMessage = null;
    });
    try {
      final task = await NativeInferenceService.startHuggingFaceDownloadTask(
        repoId: review['model_id'] as String,
        revision: review['revision'] as String,
        filename: review['artifact_filename'] as String,
        expectedSha256: review['expected_sha256'] as String,
        consentGranted: true,
      );
      final taskId = task['task_id'] as String;
      if (!mounted) return;
      setState(() => _activeArtifactDownloadTaskId = taskId);
      var current = task;
      while (mounted &&
          current['status'] is String &&
          const {
            'queued',
            'running',
            'cancelling',
          }.contains(current['status'])) {
        if (current['bytes_received'] is int) {
          setState(() {
            _artifactDownloadBytesReceived = current['bytes_received'] as int;
            _artifactDownloadTotalBytes = current['total_bytes'] is int
                ? current['total_bytes'] as int
                : null;
            _artifactDownloadProgressPercent =
                current['progress_percent'] is int
                ? current['progress_percent'] as int
                : null;
          });
        }
        await Future<void>.delayed(const Duration(milliseconds: 500));
        if (!mounted) return;
        current = await NativeInferenceService.getHuggingFaceDownloadTask(
          taskId: taskId,
        );
      }
      if (!mounted) return;
      if (current['status'] == 'completed') {
        final result = current['result'];
        if (result is! Map ||
            result['status'] != 'downloaded_and_digest_verified') {
          throw const FormatException(
            'Completed task omitted the verified artifact result.',
          );
        }
        final completed = Map<String, dynamic>.from(result);
        await _refreshManagedModels();
        if (!mounted) return;
        setState(() {
          _artifactMessage =
              'Download completed and SHA-256 verified. Saved '
              '${completed['artifact_filename']} (${_humanBytes(completed['size_bytes'])}). '
              'The file is available in managed storage; runtime discovery requires a reliable task identifier in the model metadata.';
          _runtimeHandoffModelId = completed['artifact_filename'] is String
              ? completed['artifact_filename'] as String
              : null;
          _runtimeHandoffSourceModelId = null;
          _runtimeHandoffSourceKind = null;
          _runtimeHandoffRevision = null;
          _runtimeHandoffArtifactId = null;
          _runtimeHandoffTask = null;
          _runtimeCompatibility = null;
          _runtimeConsentReviewModelId = null;
          _runtimeConsentReviewTask = null;
          _runtimeConsentCandidates = const [];
          _selectedNavigationIndex = 0;
          _downloadConsent = false;
        });
      } else if (current['status'] == 'cancelled') {
        setState(() {
          _artifactMessage =
              'Download cancelled. The incomplete file was not added to the model library; you can retry when ready.';
          _cancellingArtifactDownload = false;
        });
      } else {
        throw Exception(
          'Model download failed: ${current['error_code'] ?? current['status'] ?? 'unknown task state'}',
        );
      }
    } catch (exception) {
      if (!mounted) return;
      setState(() => _artifactError = exception.toString());
    } finally {
      if (mounted) {
        setState(() {
          _downloadingArtifact = false;
          _cancellingArtifactDownload = false;
          _activeArtifactDownloadTaskId = null;
        });
      }
    }
  }

  Future<void> _cancelReviewedArtifactDownload() async {
    final taskId = _activeArtifactDownloadTaskId;
    if (taskId == null || _cancellingArtifactDownload) return;
    setState(() {
      _cancellingArtifactDownload = true;
      _artifactError = null;
    });
    try {
      final result = await NativeInferenceService.cancelHuggingFaceDownloadTask(
        taskId: taskId,
      );
      if (!mounted) return;
      if (result['status'] == 'cancelled') {
        setState(
          () => _artifactMessage = 'Cancellation confirmed by the backend.',
        );
      } else if (result['status'] == 'completed') {
        setState(
          () => _artifactMessage =
              'The download completed before cancellation could take effect.',
        );
      } else {
        setState(
          () => _artifactMessage =
              'Cancellation requested; waiting for the backend task to settle.',
        );
      }
    } catch (exception) {
      if (!mounted) return;
      setState(() => _artifactError = exception.toString());
    } finally {
      if (mounted) setState(() => _cancellingArtifactDownload = false);
    }
  }

  Future<void> _pullOllamaModel({String? modelOverride}) async {
    final model = (modelOverride ?? _ollamaPullController.text).trim();
    if (_pullingOllamaModel || model.isEmpty) return;
    final approved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Download Ollama model?'),
        content: Text(
          'Ask the already-running local Ollama service to download "$model". '
          'The model may be several gigabytes. This does not install the Ollama runtime itself.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Download model'),
          ),
        ],
      ),
    );
    if (approved != true || !mounted) return;
    setState(() {
      _pullingOllamaModel = true;
      _ollamaPullMessage = null;
      _ollamaPullError = null;
    });
    try {
      final result = await NativeInferenceService.pullOllamaModel(
        model: model,
        consentGranted: true,
      );
      if (!mounted) return;
      setState(
        () => _ollamaPullMessage =
            'Downloaded ${result['model_id']} into the local Ollama service. Refreshing the installed-model list.',
      );
      await _refreshLocalOllamaModels();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _ollamaPullError = exception.toString());
    } finally {
      if (mounted) setState(() => _pullingOllamaModel = false);
    }
  }

  Future<void> _searchOnlineModels({int page = 0}) async {
    final query = _catalogQueryController.text.trim();
    if (query.length < 2) {
      setState(
        () => _catalogError = 'Enter at least two characters to search.',
      );
      return;
    }
    if (page > 0 && query != _activeCatalogQuery) page = 0;
    setState(() {
      _searchingOnlineModels = true;
      _catalogError = null;
      _onlineModelDetail = null;
      _loadingOnlineDetailModelId = null;
      _onlineModels = const [];
      _discoveryModelsPage = page;
      _discoveryHasNextPage = false;
      if (page == 0) {
        _activeCatalogQuery = query;
        _huggingFaceDiscoveryCursors = [null];
      }
    });
    try {
      late final List<Map<String, dynamic>> results;
      String? nextCursor;
      if (_catalogSource == 'ollama') {
        results = await NativeInferenceService.searchOllamaCatalog(
          query: query,
          limit: 9,
          offset: page * 8,
        );
      } else {
        if (page >= _huggingFaceDiscoveryCursors.length) {
          throw StateError(
            'Hugging Face pagination cursor is unavailable. Restart the search.',
          );
        }
        final response = await NativeInferenceService.searchHuggingFaceCatalog(
          query: query,
          limit: 9,
          cursor: _huggingFaceDiscoveryCursors[page],
          task: 'all',
        );
        results = (response['models'] as List).cast<Map<String, dynamic>>();
        nextCursor = response['next_cursor'] as String?;
      }
      if (mounted) {
        setState(() {
          if (_catalogSource == 'hugging_face') {
            if (_huggingFaceDiscoveryCursors.length > page + 1) {
              _huggingFaceDiscoveryCursors.removeRange(
                page + 1,
                _huggingFaceDiscoveryCursors.length,
              );
            }
            if (nextCursor != null) {
              if (_huggingFaceDiscoveryCursors.length == page + 1) {
                _huggingFaceDiscoveryCursors.add(nextCursor);
              } else {
                _huggingFaceDiscoveryCursors[page + 1] = nextCursor;
              }
            }
            _discoveryHasNextPage = nextCursor != null;
          } else {
            _discoveryHasNextPage = results.length > 8;
          }
          _onlineModels = results.take(8).toList(growable: false);
        });
      }
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) {
        setState(() {
          _searchingOnlineModels = false;
        });
      }
    }
  }

  Future<void> _showOnlineModelDetail(String repoId) async {
    setState(() {
      _loadingOnlineDetailModelId = repoId;
      _onlineModelDetail = null;
      _catalogError = null;
      _pendingHuggingFacePackageAuth = null;
      _pendingHuggingFaceDetailRepo = null;
      _pendingHuggingFaceDownloadRepo = null;
    });
    try {
      final detail = await NativeInferenceService.getHuggingFaceCatalogDetail(
        repoId: repoId,
      );
      if (mounted && _loadingOnlineDetailModelId == repoId) {
        setState(() => _onlineModelDetail = detail);
      }
    } catch (exception) {
      if (mounted && _loadingOnlineDetailModelId == repoId) {
        final rawError = exception.toString();
        final code = RegExp(
          r'HUGGING_FACE_[A-Z_]+',
        ).firstMatch(rawError)?.group(0);
        setState(() {
          if (code == 'HUGGING_FACE_AUTHENTICATION_REQUIRED') {
            _pendingHuggingFaceDetailRepo = repoId;
          }
          _catalogError = rawError;
        });
      }
    } finally {
      if (mounted && _loadingOnlineDetailModelId == repoId) {
        setState(() => _loadingOnlineDetailModelId = null);
      }
    }
  }

  Future<void> _runCatalogSearch() async {
    if (_showDeviceMatchOnly) {
      await _loadModelRecommendations();
    } else {
      await _searchOnlineModels();
    }
  }

  Future<void> _selectDiscoveryFilter(String value) async {
    final wasImageGenerationTask = _selectedTaskSpecialty == 'Image generation';
    final selectedTask = value.startsWith('task:')
        ? value.substring('task:'.length)
        : null;
    setState(() {
      _showDeviceMatchOnly = value == 'device_match';
      _discoverySort = value == 'popular' || value == 'most_downloaded'
          ? value
          : 'default';
      _selectedTaskSpecialty = selectedTask;
      if (selectedTask == 'Image generation') _catalogSource = 'hugging_face';
      _onlineModelDetail = null;
      _catalogError = null;
      _recommendationsPage = 0;
    });
    if (_showDeviceMatchOnly) {
      await _loadModelRecommendations();
    } else if (selectedTask != null || wasImageGenerationTask) {
      await _searchOnlineModels();
    }
  }

  Future<void> _loadModelRecommendations() async {
    if (_loadingRecommendations) return;
    final query = _catalogQueryController.text.trim().length >= 2
        ? _catalogQueryController.text.trim()
        : 'instruct';
    setState(() {
      _loadingRecommendations = true;
      _catalogError = null;
    });
    try {
      final results = await NativeInferenceService.getModelRecommendations(
        query: query,
      );
      if (mounted)
        setState(() {
          _recommendedModels = results;
          _recommendationsPage = 0;
        });
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingRecommendations = false);
    }
  }

  int? _firstPositiveInt(Map<dynamic, dynamic> values, List<String> keys) {
    for (final key in keys) {
      final value = values[key];
      if (value is num && value.isFinite && value > 0) return value.round();
    }
    return null;
  }

  String _modelCompatibility(Map<String, dynamic> model) {
    if (model['artifact_type'] == 'local_package') return 'Not verified';
    if (model['artifact_type'] == 'mmproj') {
      return 'Auxiliary · not runnable';
    }
    // Device-match metadata is authoritative when it confirms a fit. A RAM
    // miss is evaluated below so oversized-but-potentially-runnable models can
    // be identified as difficult rather than being collapsed into a hard fail.
    final artifact = model['recommended_artifact'];
    bool? recommendationFitsRam;
    if (artifact is Map) {
      final fitsRam = artifact['fits_available_ram'];
      final fitsStorage = artifact['fits_available_storage'];
      if (fitsRam is bool) recommendationFitsRam = fitsRam;
      if (fitsRam == true && fitsStorage == true) return 'Compatible';
      if (fitsStorage == false) return 'Not compatible';
    }

    final rawCompatibility =
        model['compatibility_status'] ?? model['compatibility'];
    if (rawCompatibility is String) {
      final normalized = rawCompatibility.toLowerCase();
      if (const {'compatible', 'supported', 'fits'}.contains(normalized))
        return 'Compatible';
      if (const {
        'incompatible',
        'unsupported',
        'does_not_fit',
      }.contains(normalized)) {
        return 'Not compatible';
      }
    }
    if (rawCompatibility is Map) {
      final state = rawCompatibility['status']?.toString().toLowerCase();
      if (const {'compatible', 'supported', 'fits'}.contains(state))
        return 'Compatible';
      if (const {
        'incompatible',
        'unsupported',
        'does_not_fit',
      }.contains(state)) {
        return 'Not compatible';
      }
    }

    final supportedOs =
        Platform.isMacOS || Platform.isWindows || Platform.isLinux;
    if (!supportedOs) return 'Not compatible';

    final system = status?['system'] is Map
        ? Map<dynamic, dynamic>.from(status!['system'] as Map)
        : const <dynamic, dynamic>{};
    final totalRam = _firstPositiveInt(system, const [
      'total_ram_bytes',
      'total_memory_bytes',
      'memory_total_bytes',
      'ram_total_bytes',
    ]);
    final availableRam = _firstPositiveInt(system, const [
      'available_ram_bytes',
      'available_memory_bytes',
      'memory_available_bytes',
      'ram_available_bytes',
    ]);
    final artifactSize =
        _firstPositiveInt(artifact is Map ? artifact : model, const [
          'size_bytes',
          'size',
        ]) ??
        _firstPositiveInt(model, const ['size_bytes', 'size']);
    if (totalRam == null || artifactSize == null) return 'Not compatible';

    final usableRam = availableRam ?? (totalRam * 0.75).round();
    final reserveRam = (totalRam ~/ 8).clamp(
      512 * 1024 * 1024,
      2 * 1024 * 1024 * 1024,
    );
    final estimatedRequiredRam = (artifactSize * 1.25).round() + reserveRam;
    final normalBudget = (usableRam < (totalRam * 0.75).round()
        ? usableRam
        : (totalRam * 0.75).round());

    if (recommendationFitsRam == true || estimatedRequiredRam <= normalBudget) {
      return 'Compatible';
    }

    // This is a best-effort / swap-pressure tier, not a guarantee. The model
    // may start with memory pressure or SSD swap, but can be very slow or fail.
    // CPU/GPU capability affects throughput, not the memory required to hold
    // model weights; Metal support is recorded as acceleration evidence only.
    final difficultBudget = (totalRam * 1.5).round();
    if (estimatedRequiredRam <= difficultBudget) return 'Difficult to run';
    return 'Not compatible';
  }

  Widget _installedRuntimeBadge({
    required String label,
    required String tooltip,
  }) {
    const accent = Color(0xFF4F7DFF);
    return Tooltip(
      message: tooltip,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [
              accent.withValues(alpha: 0.22),
              const Color(0xFF0A1D4A).withValues(alpha: 0.82),
            ],
          ),
          border: Border.all(color: accent.withValues(alpha: 0.78), width: 0.9),
          borderRadius: BorderRadius.circular(999),
          boxShadow: [
            BoxShadow(
              color: accent.withValues(alpha: 0.22),
              blurRadius: 13,
              spreadRadius: 0.2,
            ),
          ],
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.memory_rounded, size: 13, color: accent),
            const SizedBox(width: 5),
            Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: Color(0xFFDCE7FF),
                fontSize: 11,
                fontWeight: FontWeight.w800,
                letterSpacing: 0.18,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _modelCardsGrid({
    required List<Map<String, dynamic>> models,
    required int page,
    required ValueChanged<int> onPageChanged,
    required Widget Function(Map<String, dynamic>) actionBuilder,
    Widget? Function(Map<String, dynamic>)? completionActionBuilder,
    required String emptyMessage,
    bool glassy = false,
    bool actionsInHeader = false,
  }) {
    const pageSize = 20;
    final cardFill = glassy
        ? MyAgentTokens.surfaceRaised.withValues(alpha: 0.48)
        : MyAgentTokens.surfaceRaised;
    const cardImageFallback = MyAgentTokens.surfaceInset;
    final pageCount = models.isEmpty ? 0 : (models.length / pageSize).ceil();
    final safePage = pageCount == 0 ? 0 : page.clamp(0, pageCount - 1).toInt();
    final visibleModels = models
        .skip(safePage * pageSize)
        .take(pageSize)
        .toList(growable: false);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (models.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 24),
            child: Text(
              emptyMessage,
              style: const TextStyle(color: MyAgentTokens.textSecondary),
            ),
          )
        else ...[
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth;
              final columns = width >= 790
                  ? 4
                  : width >= 500
                  ? 2
                  : 1;
              return GridView.builder(
                key: ValueKey<String>(
                  'model-grid-page-$safePage-${models.length}',
                ),
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: visibleModels.length,
                gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: columns,
                  crossAxisSpacing: 20,
                  mainAxisSpacing: 20,
                  mainAxisExtent: 326,
                ),
                itemBuilder: (context, index) {
                  final model = visibleModels[index];
                  final modelId =
                      (model['model_id'] ?? model['name'] ?? 'Unknown model')
                          .toString();
                  final displayName = (model['display_name'] ?? modelId)
                      .toString();
                  final isProjector = model['artifact_type'] == 'mmproj';
                  final compatibility = _modelCompatibility(model);
                  final compatibilityColor = switch (compatibility) {
                    'Compatible' => const Color(0xFF39FF14),
                    'Difficult to run' => const Color(0xFFFFC400),
                    'Auxiliary · not runnable' => MyAgentTokens.textSecondary,
                    'Not verified' => MyAgentTokens.textSecondary,
                    _ => const Color(0xFFFF1744),
                  };
                  final description =
                      model['description'] is String &&
                          (model['description'] as String).trim().isNotEmpty
                      ? model['description'] as String
                      : isProjector
                      ? 'Auxiliary multimodal projector bundled with the related text-generation package. It is not a standalone model.'
                      : 'Description unavailable';
                  final recommendedArtifact = model['recommended_artifact'];
                  final size =
                      model['size_bytes'] ??
                      model['size'] ??
                      (recommendedArtifact is Map
                          ? recommendedArtifact['size_bytes']
                          : null);
                  const sizeLabel = 'Total size';
                  final taskLabel = isProjector
                      ? 'Vision projector'
                      : ModelCatalogPresentation.taskLabel(model);
                  final taskTextColor = ModelCatalogPresentation.taskTextColor(
                    taskLabel,
                  );
                  final trustedPublisher =
                      model['trust_tier'] == 'verified_publisher';
                  final publisherLabel =
                      model['publisher_label'] is String &&
                          (model['publisher_label'] as String).trim().isNotEmpty
                      ? model['publisher_label'] as String
                      : 'Verified publisher';
                  final imageUrl =
                      model['thumbnail_url'] ??
                      model['image_url'] ??
                      model['avatar_url'];

                  return Card(
                    key: ValueKey<String>('model-card-$modelId'),
                    color: glassy
                        ? Colors.white.withValues(alpha: 0.035)
                        : cardFill,
                    elevation: 0,
                    clipBehavior: Clip.antiAlias,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(22),
                      side: BorderSide(
                        color: MyAgentTokens.glassBorder,
                        width: 1,
                      ),
                    ),
                    child: BackdropFilter(
                      filter: ImageFilter.blur(
                        sigmaX: glassy ? 14 : 0,
                        sigmaY: glassy ? 14 : 0,
                      ),
                      child: Container(
                        decoration: glassy
                            ? BoxDecoration(
                                gradient: LinearGradient(
                                  begin: Alignment.topLeft,
                                  end: Alignment.bottomRight,
                                  colors: [
                                    Colors.white.withValues(alpha: 0.12),
                                    MyAgentTokens.surfaceRaised.withValues(
                                      alpha: 0.38,
                                    ),
                                    MyAgentTokens.primary.withValues(
                                      alpha: 0.055,
                                    ),
                                  ],
                                ),
                              )
                            : null,
                        child: Padding(
                          padding: const EdgeInsets.all(10),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              ClipRRect(
                                borderRadius: BorderRadius.circular(15),
                                child: SizedBox(
                                  height: 94,
                                  child:
                                      imageUrl is String &&
                                          imageUrl.startsWith('https://')
                                      ? Image.network(
                                          imageUrl,
                                          fit: BoxFit.cover,
                                          errorBuilder: (_, _, _) =>
                                              _modelImageFallback(
                                                cardImageFallback,
                                                modelId,
                                              ),
                                        )
                                      : _modelImageFallback(
                                          cardImageFallback,
                                          modelId,
                                        ),
                                ),
                              ),
                              const SizedBox(height: 12),
                              Text(
                                displayName,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  color: MyAgentTokens.textPrimary,
                                  fontWeight: FontWeight.w800,
                                  fontSize: 14,
                                ),
                              ),
                              const SizedBox(height: 5),
                              Wrap(
                                spacing: 6,
                                runSpacing: 5,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                children: [
                                  Container(
                                    padding: const EdgeInsets.symmetric(
                                      horizontal: 9,
                                      vertical: 4,
                                    ),
                                    decoration: BoxDecoration(
                                      color:
                                          ModelCatalogPresentation.taskChipBackgroundColor(
                                            taskLabel,
                                          ),
                                      border: Border.all(
                                        color:
                                            ModelCatalogPresentation.taskChipBorderColor(
                                              taskLabel,
                                            ),
                                        width: 0.8,
                                      ),
                                      borderRadius: BorderRadius.circular(999),
                                      boxShadow: [
                                        BoxShadow(
                                          color:
                                              ModelCatalogPresentation.taskAccentColor(
                                                taskLabel,
                                              ).withValues(alpha: 0.18),
                                          blurRadius: 12,
                                          spreadRadius: 0.3,
                                        ),
                                      ],
                                    ),
                                    child: Text(
                                      taskLabel,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: TextStyle(
                                        color: taskTextColor,
                                        fontSize: 11,
                                        fontWeight: FontWeight.w700,
                                        letterSpacing: 0.12,
                                      ),
                                    ),
                                  ),
                                  if (trustedPublisher) ...[
                                    const SizedBox(width: 5),
                                    Tooltip(
                                      message: publisherLabel,
                                      child: const Icon(
                                        Icons.verified_rounded,
                                        size: 15,
                                        color: Color(0xFFFFC857),
                                      ),
                                    ),
                                  ],
                                  if (actionsInHeader) ...[
                                    if (completionActionBuilder != null)
                                      completionActionBuilder(model) ??
                                          const SizedBox.shrink(),
                                    actionBuilder(model),
                                  ],
                                ],
                              ),
                              const SizedBox(height: 3),
                              Expanded(
                                child: Text(
                                  description,
                                  maxLines: 2,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                    color: MyAgentTokens.textSecondary,
                                    fontSize: 11,
                                  ),
                                ),
                              ),
                              Text(
                                '$sizeLabel: ${size is num ? _humanBytes(size) : 'Not published'}',
                                style: const TextStyle(
                                  fontSize: 11,
                                  color: MyAgentTokens.textSecondary,
                                ),
                              ),
                              const SizedBox(height: 4),
                              Row(
                                children: [
                                  const Icon(
                                    Icons.download_rounded,
                                    size: 13,
                                    color: MyAgentTokens.textSecondary,
                                  ),
                                  const SizedBox(width: 4),
                                  Tooltip(
                                    message: 'Downloads',
                                    child: Text(
                                      ModelCatalogPresentation.compactCount(
                                        model['downloads'],
                                      ),
                                      style: const TextStyle(
                                        fontSize: 10,
                                        color: MyAgentTokens.textSecondary,
                                      ),
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  const Icon(
                                    Icons.thumb_up_alt_outlined,
                                    size: 12,
                                    color: MyAgentTokens.textSecondary,
                                  ),
                                  const SizedBox(width: 4),
                                  Tooltip(
                                    message: 'Likes',
                                    child: Text(
                                      ModelCatalogPresentation.compactCount(
                                        model['likes'],
                                      ),
                                      style: const TextStyle(
                                        fontSize: 10,
                                        color: MyAgentTokens.textSecondary,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 3),
                              Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      compatibility,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: TextStyle(
                                        fontSize: 11,
                                        color: compatibilityColor,
                                        fontWeight: FontWeight.w900,
                                        letterSpacing: 0.35,
                                        shadows: [
                                          Shadow(
                                            color: compatibilityColor
                                                .withValues(alpha: 0.9),
                                            blurRadius: 10,
                                          ),
                                          Shadow(
                                            color: compatibilityColor
                                                .withValues(alpha: 0.55),
                                            blurRadius: 18,
                                          ),
                                        ],
                                      ),
                                    ),
                                  ),
                                  if (!actionsInHeader)
                                    Flexible(
                                      fit: FlexFit.loose,
                                      child: IconTheme(
                                        data: const IconThemeData(
                                          color: MyAgentTokens.textPrimary,
                                        ),
                                        child: DefaultTextStyle(
                                          style: const TextStyle(
                                            color: MyAgentTokens.textPrimary,
                                            fontSize: 11,
                                          ),
                                          child: actionBuilder(model),
                                        ),
                                      ),
                                    ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  );
                },
              );
            },
          ),
          if (pageCount > 1) ...[
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                IconButton(
                  tooltip: 'Previous page',
                  onPressed: safePage > 0
                      ? () => onPageChanged(safePage - 1)
                      : null,
                  icon: const Icon(Icons.chevron_left),
                ),
                Text(
                  'Page ${safePage + 1} of $pageCount · ${models.length} models',
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                IconButton(
                  tooltip: 'Next page',
                  onPressed: safePage + 1 < pageCount
                      ? () => onPageChanged(safePage + 1)
                      : null,
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
          ],
        ],
      ],
    );
  }

  Widget _modelImageFallback(Color background, String modelId) {
    return CustomPaint(
      painter: _CyberpunkModelArtworkPainter(
        background: background,
        seed: modelId.hashCode,
      ),
      child: const SizedBox.expand(),
    );
  }

  List<Map<String, dynamic>> get _downloadedModelCards {
    final imagePaths = _imageGenerationModels
        .map((model) => model['path']?.toString())
        .whereType<String>()
        .where((path) => path.isNotEmpty)
        .toSet();
    final cards = <Map<String, dynamic>>[
      ..._managedModels,
      ..._imageGenerationModels.map(
        (model) => {
          ...model,
          'artifact_type': 'mlx_image',
          'format': 'MLX image model',
          'display_name':
              model['display_name'] ??
              model['repo_id']?.toString().split('/').last ??
              'Image model',
          'description':
              'Specialty: Image generation & editing · Runtime activation is required before use.',
          'source_kind': 'Downloaded image model',
        },
      ),
      ..._managedLocalPackages.where(
        (model) => !imagePaths.contains(model['path']?.toString()),
      ),
      ..._managedProjectors.map((projector) {
        final packageModelIds =
            (projector['package_model_ids'] as List?)
                ?.whereType<String>()
                .toList() ??
            const <String>[];
        final associationLabel = packageModelIds.isEmpty
            ? 'no verified parent model association'
            : packageModelIds.join(', ');
        return {
          ...projector,
          'artifact_type': 'mmproj',
          'display_name': projector['filename'] ?? projector['model_id'],
          'description':
              'Auxiliary multimodal projector; associated model: $associationLabel. Not a standalone runnable model.',
          'source_kind': 'Managed GGUF package · auxiliary projector',
        };
      }),
      ..._localOllamaModels.map(
        (model) => {
          ...model,
          'source': {
            'kind': 'ollama',
            'model_id': model['model_id'],
            'revision':
                model['digest'] is String &&
                    RegExp(
                      r'^sha256:[0-9a-fA-F]{64}$',
                    ).hasMatch(model['digest'] as String)
                ? (model['digest'] as String).toLowerCase()
                : null,
            'artifact_id': null,
          },
          'source_kind': 'ollama',
          'source_label': 'Ollama installed',
        },
      ),
    ];
    final seen = <String>{};
    return cards
        .where((model) {
          final path = model['path']?.toString();
          final identity = path != null && path.isNotEmpty
              ? path
              : model['model_id']?.toString() ?? '';
          return identity.isNotEmpty && seen.add(identity);
        })
        .toList(growable: false);
  }

  Future<void> _openModelRuntimeDiscovery(Map<String, dynamic> model) async {
    final modelId = model['model_id'];
    final source = model['source'] is Map
        ? Map<String, dynamic>.from(model['source'] as Map)
        : <String, dynamic>{};
    final metadata = model['model_metadata'];
    final rawTask =
        model['task'] ?? (metadata is Map ? metadata['pipeline_tag'] : null);
    final sourceKind = source['kind'] is String
        ? source['kind'] as String
        : const {
            'hugging_face',
            'ollama',
            'local_file',
          }.contains(model['source_kind'])
        ? model['source_kind'] as String
        : 'local_file';
    final sourceModelId = source['model_id'] is String
        ? source['model_id'] as String
        : model['source_kind'] == 'ollama'
        ? modelId
        : model['model_id'];
    final rawRevision =
        source['revision'] ?? (sourceKind == 'ollama' ? model['digest'] : null);
    final revision = rawRevision is String ? rawRevision.toLowerCase() : null;
    final artifactId = source['artifact_id'];
    if (modelId is! String ||
        modelId.trim().isEmpty ||
        sourceModelId is! String ||
        sourceModelId.trim().isEmpty ||
        !const {'hugging_face', 'ollama', 'local_file'}.contains(sourceKind)) {
      return;
    }
    setState(() {
      _runtimeHandoffModelId = modelId;
      _runtimeHandoffSourceModelId = sourceModelId;
      _runtimeHandoffSourceKind = sourceKind;
      _runtimeHandoffRevision = revision;
      _runtimeHandoffArtifactId = artifactId is String ? artifactId : null;
      _runtimeHandoffTask = rawTask is String && rawTask.trim().isNotEmpty
          ? rawTask.trim()
          : null;
      _runtimeCompatibility = null;
      _runtimeConsentReviewModelId = null;
      _runtimeConsentReviewTask = null;
      _runtimeConsentCandidates = const [];
      _selectedNavigationIndex = 0;
    });
    await _checkRuntimeCompatibility();
  }

  Widget? _downloadedModelCompletionAction(
    Map<String, dynamic> model,
  ) {
    final source = model['source'] is Map
        ? Map<String, dynamic>.from(model['source'] as Map)
        : const <String, dynamic>{};
    final repoId = source['model_id'];
    final revision = source['revision'];
    if (source['kind'] != 'hugging_face' ||
        model['package_complete'] == true ||
        model['artifact_type'] == 'mlx_image' ||
        model['artifact_type'] == 'mmproj' ||
        !const {'managed_model_package', 'managed_model_store'}
            .contains(model['source_kind']) ||
        repoId is! String ||
        revision is! String ||
        !RegExp(r'^[0-9a-f]{40}
    final modelReady = _managedStorage?['model_root_ready'] == true;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            IconButton(
              key: const ValueKey<String>('refresh-downloaded-model-inventory'),
              tooltip: 'Refresh downloaded models',
              onPressed: () async {
                await Future.wait([
                  _refreshManagedModels(),
                  _refreshLocalOllamaModels(),
                  _refreshManagedLocalPackages(),
                  _refreshImageGenerationModels(),
                ]);
              },
              icon: const Icon(Icons.refresh_rounded),
            ),
            const Spacer(),
            FilledButton.icon(
              key: const ValueKey<String>(
                'native-inference-import-local-model',
              ),
              onPressed:
                  _importingLocalModel || !modelReady || !Platform.isMacOS
                  ? null
                  : _importLocalModel,
              icon: _importingLocalModel
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.file_open_outlined, size: 18),
              label: Text(
                _importingLocalModel
                    ? 'Importing model…'
                    : 'Load model from this computer',
              ),
            ),
          ],
        ),
        if (!Platform.isMacOS)
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: Text(
              'Local file and folder import is currently supported on macOS only.',
              style: TextStyle(color: MyAgentTokens.textSecondary),
            ),
          ),
        const SizedBox(height: 12),
        if (_localModelImportError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _localModelImportError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_localModelImportMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _localModelImportMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        if (_imageGenerationError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _imageGenerationError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_imageGenerationMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _imageGenerationMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        if (_ollamaPullMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              _ollamaPullMessage!,
              style: const TextStyle(
                color: MyAgentTokens.success,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        if (_ollamaPullError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              _ollamaPullError!,
              style: const TextStyle(
                color: MyAgentTokens.danger,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        _modelCardsGrid(
          glassy: true,
          actionsInHeader: true,
          models: _downloadedModelCards,
          page: _downloadedModelsPage,
          onPageChanged: (page) => setState(() => _downloadedModelsPage = page),
          completionActionBuilder: _downloadedModelCompletionAction,
          emptyMessage:
              'No local or downloaded models yet. Load a model from this computer or choose a verified artifact in Discovery Models.',
          actionBuilder: (model) {
            final artifactType = model['artifact_type'];
            final sourceKind = model['source_kind'];
            final modelId = model['model_id']?.toString() ?? '';

            if (artifactType == 'mlx_image') {
              final repoId = model['repo_id']?.toString() ?? '';
              final revision = model['revision']?.toString() ?? '';
              final key = '$repoId@$revision';
              final activation = _imageGenerationActivations[key];
              final activating = _imageGenerationActivating.contains(key);
              return OutlinedButton(
                key: ValueKey<String>('image-model-activate-$key'),
                onPressed: activating || repoId.isEmpty || revision.isEmpty
                    ? null
                    : () => _activateImageGenerationModel(repoId, revision),
                child: activating
                    ? const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(activation == null ? 'Prepare' : 'Re-prepare'),
              );
            }

            if (artifactType == 'mmproj') {
              return const Text(
                'Not a standalone model',
                style: TextStyle(
                  fontSize: 10,
                  color: MyAgentTokens.textSecondary,
                ),
              );
            }

            final declaredRuntimeId = _runtimeIdForDownloadedModel(model);
            Map<String, dynamic>? installedRuntime;
            if (declaredRuntimeId != null) {
              for (final runtime in _installedRuntimeCandidates) {
                if (runtime['runtime_id'] == declaredRuntimeId) {
                  installedRuntime = runtime;
                  break;
                }
              }
            }

            if (sourceKind == 'ollama' || sourceKind == 'Ollama installed') {
              return _installedRuntimeBadge(
                label: 'Ollama',
                tooltip: 'Ollama runtime detected for this model',
              );
            }

            if (installedRuntime != null) {
              final runtimeId = installedRuntime['runtime_id'] as String;
              final version = installedRuntime['version']?.toString();
              final shortName = runtimeId == 'llama.cpp-cli'
                  ? 'llama.cpp'
                  : runtimeId;
              return _installedRuntimeBadge(
                label: shortName,
                tooltip: version == null || version.isEmpty
                    ? runtimeId
                    : '$runtimeId · $version',
              );
            }

            return TextButton.icon(
              key: ValueKey<String>('install-inference-engine-$modelId'),
              onPressed: modelId.isEmpty
                  ? null
                  : () async {
                      var runtimeId = _runtimeIdForDownloadedModel(model);
                      if (runtimeId == null && _runtimeEngineCatalog.isEmpty) {
                        await _loadRuntimeEngineCatalog();
                        runtimeId = _runtimeIdForDownloadedModel(model);
                      }
                      if (!mounted) return;
                      if (runtimeId == null) {
                        await _openModelRuntimeDiscovery(model);
                      } else {
                        _focusRuntimeEngine(runtimeId);
                      }
                    },
              style: TextButton.styleFrom(
                visualDensity: VisualDensity.compact,
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
              icon: const Icon(Icons.download_rounded, size: 13),
              label: const Text('Install engine'),
            );
          },
        ),
      ],
    );
  }

  Widget _onlineModelCatalogSection() {
    final detail = _onlineModelDetail;
    final sourceModels = _showDeviceMatchOnly
        ? _recommendedModels
              .map((model) {
                final artifact = model['recommended_artifact'] is Map
                    ? Map<String, dynamic>.from(
                        model['recommended_artifact'] as Map,
                      )
                    : const <String, dynamic>{};
                return <String, dynamic>{
                  ...model,
                  'size_bytes': artifact['size_bytes'],
                  'description': model['description'] is String
                      ? model['description']
                      : 'Recommendation is advisory; resource estimates are not a guarantee of successful execution.',
                  'compatibility_status':
                      model['compatibility_status'] ?? 'unknown',
                  if (model['compatibility'] is Map)
                    'compatibility': model['compatibility'],
                };
              })
              .toList(growable: false)
        : _onlineModels;
    final displayedModels = ModelCatalogPresentation.filterAndSortModels(
      sourceModels,
      taskLabel: _selectedTaskSpecialty,
      sortBy: _discoverySort,
    );
    final packageType = detail?['package_type'] == 'whisper_cpp'
        ? 'whisper_cpp'
        : detail?['package_type'] == 'mlx_image'
        ? 'mlx_image'
        : detail?['package_type'] == 'gguf'
        ? 'gguf'
        : 'model_package';
    final filesKey = packageType == 'whisper_cpp'
        ? 'whisper_cpp_files'
        : 'model_files';
    final files = detail?[filesKey] is List
        ? (detail![filesKey] as List)
              .whereType<Map>()
              .map((raw) => Map<String, dynamic>.from(raw))
              .toList()
        : const <Map<String, dynamic>>[];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 2),
        if (_catalogSource == 'hugging_face' &&
            _huggingFaceCredentialError != null) ...[
          Text(
            _huggingFaceCredentialError!,
            style: const TextStyle(color: MyAgentTokens.danger),
          ),
          const SizedBox(height: 8),
        ],
        LayoutBuilder(
          builder: (context, constraints) => Row(
            children: [
              SizedBox(
                width: constraints.maxWidth * 0.25,
                height: 52,
                child: TextField(
                  controller: _catalogQueryController,
                  enabled: !_searchingOnlineModels,
                  textAlignVertical: TextAlignVertical.center,
                  decoration: const InputDecoration(
                    hintText: 'Search models…',
                    isDense: true,
                    contentPadding: EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 14,
                    ),
                  ),
                  onSubmitted: (_) => _runCatalogSearch(),
                ),
              ),
              const SizedBox(width: 8),
              Tooltip(
                message: 'Search catalog',
                child: SizedBox(
                  width: 44,
                  height: 44,
                  child: OutlinedButton(
                    onPressed: _searchingOnlineModels || _loadingRecommendations
                        ? null
                        : _runCatalogSearch,
                    style: OutlinedButton.styleFrom(
                      padding: EdgeInsets.zero,
                      minimumSize: const Size(44, 44),
                    ),
                    child: const Icon(Icons.search, size: 20),
                  ),
                ),
              ),
              const SizedBox(width: 6),
              PopupMenuButton<String>(
                tooltip: 'Filter and sort models',
                onSelected: _searchingOnlineModels || _loadingRecommendations
                    ? null
                    : _selectDiscoveryFilter,
                itemBuilder: (context) => <PopupMenuEntry<String>>[
                  const PopupMenuItem<String>(
                    value: 'all',
                    child: Text('All models'),
                  ),
                  const PopupMenuDivider(),
                  const PopupMenuItem<String>(
                    value: 'device_match',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.auto_awesome_outlined),
                      title: Text('Device match'),
                    ),
                  ),
                  const PopupMenuItem<String>(
                    value: 'popular',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.trending_up),
                      title: Text('Popular'),
                    ),
                  ),
                  const PopupMenuItem<String>(
                    value: 'most_downloaded',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.download_outlined),
                      title: Text('Most downloaded'),
                    ),
                  ),
                  const PopupMenuDivider(),
                  const PopupMenuItem<String>(
                    enabled: false,
                    child: Text('MODEL SPECIALTY'),
                  ),
                  ..._discoveryTaskSpecialties.map(
                    (specialty) => PopupMenuItem<String>(
                      value: 'task:$specialty',
                      child: Text(specialty),
                    ),
                  ),
                ],
                child: Container(
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(
                    color:
                        (_showDeviceMatchOnly ||
                            _discoverySort != 'default' ||
                            _selectedTaskSpecialty != null)
                        ? MyAgentTokens.surfaceInset
                        : null,
                    border: Border.all(
                      color:
                          (_showDeviceMatchOnly ||
                              _discoverySort != 'default' ||
                              _selectedTaskSpecialty != null)
                          ? MyAgentTokens.primary
                          : MyAgentTokens.glassBorder,
                    ),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: _loadingRecommendations
                      ? const Padding(
                          padding: EdgeInsets.all(12),
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Icon(
                          Icons.filter_list_rounded,
                          size: 20,
                          color:
                              (_showDeviceMatchOnly ||
                                  _discoverySort != 'default' ||
                                  _selectedTaskSpecialty != null)
                              ? MyAgentTokens.primary
                              : null,
                        ),
                ),
              ),
            ],
          ),
        ),
        if (_catalogError != null) ...[
          const SizedBox(height: 8),
          Text(
            _catalogError!,
            style: const TextStyle(color: MyAgentTokens.danger),
          ),
          if (_pendingHuggingFaceGateDetail != null) ...[
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerLeft,
              child: FilledButton.icon(
                key: const ValueKey<String>('hf-gated-model-review-retry'),
                onPressed:
                    _packageStartingModels.contains(
                      _pendingHuggingFaceGateDetail!['model_id'],
                    )
                    ? null
                    : () => _startHuggingFaceModelPackage(
                        _pendingHuggingFaceGateDetail!,
                        forceGatePrompt: true,
                      ),
                icon: const Icon(Icons.policy_outlined, size: 17),
                label: const Text('Review Hugging Face access and retry'),
              ),
            ),
          ],
        ],
        ...[
          const Divider(height: 24),
          if (_showDeviceMatchOnly && _loadingRecommendations)
            const LinearProgressIndicator(),
          if (_showDeviceMatchOnly)
            _modelCardsGrid(
              glassy: true,
              models: displayedModels,
              page: _recommendationsPage,
              onPageChanged: (page) =>
                  setState(() => _recommendationsPage = page),
              emptyMessage: 'No recommended models match this search.',
              actionBuilder: (model) {
                final modelId = model['model_id']?.toString() ?? '';
                return IconButton(
                  tooltip: 'View details',
                  onPressed: modelId.isEmpty
                      ? null
                      : () => _showOnlineModelDetail(modelId),
                  icon: const Icon(Icons.info_outline),
                );
              },
            )
          else
            LayoutBuilder(
              builder: (context, constraints) {
                final columns = constraints.maxWidth >= 790
                    ? 4
                    : constraints.maxWidth >= 500
                    ? 2
                    : 1;
                final rows = (8 / columns).ceil();
                final resultsHeight = rows * 286.0 + (rows - 1) * 20.0;
                return SizedBox(
                  height: resultsHeight,
                  child: _modelCardsGrid(
                    glassy: true,
                    models: displayedModels,
                    page: 0,
                    onPageChanged: (_) {},
                    emptyMessage:
                        'No discovery results. Search the selected library.',
                    actionBuilder: (model) {
                      final modelId = model['model_id']?.toString() ?? '';
                      return Wrap(
                        alignment: WrapAlignment.end,
                        spacing: 4,
                        children: [
                          if (_catalogSource == 'hugging_face') ...[
                            IconButton(
                              tooltip: 'View model files and details',
                              onPressed: modelId.isEmpty
                                  ? null
                                  : () => _showOnlineModelDetail(modelId),
                              icon: const Icon(Icons.info_outline, size: 19),
                            ),
                            _huggingFaceCardDownloadAction(modelId),
                          ] else
                            IconButton(
                              tooltip: _pullingOllamaModel
                                  ? 'Downloading model'
                                  : 'Download model',
                              onPressed: _pullingOllamaModel || modelId.isEmpty
                                  ? null
                                  : () => _pullOllamaModel(
                                      modelOverride: modelId,
                                    ),
                              icon: _pullingOllamaModel
                                  ? const SizedBox(
                                      width: 18,
                                      height: 18,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                      ),
                                    )
                                  : const Icon(
                                      Icons.download_rounded,
                                      size: 19,
                                    ),
                            ),
                        ],
                      );
                    },
                  ),
                );
              },
            ),
          if (_pullingOllamaModel ||
              _ollamaPullError != null ||
              _ollamaPullMessage != null) ...[
            const SizedBox(height: 12),
            if (_pullingOllamaModel)
              const Row(
                children: [
                  SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  ),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Downloading through the local Ollama service. Large models may take several minutes.',
                    ),
                  ),
                ],
              ),
            if (_ollamaPullMessage != null)
              Text(
                _ollamaPullMessage!,
                style: const TextStyle(
                  color: MyAgentTokens.success,
                  fontWeight: FontWeight.w600,
                ),
              ),
            if (_ollamaPullError != null)
              Text(
                _ollamaPullError!,
                style: const TextStyle(
                  color: MyAgentTokens.danger,
                  fontWeight: FontWeight.w600,
                ),
              ),
          ],
          if (!_showDeviceMatchOnly) ...[
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                IconButton(
                  tooltip: 'Previous page',
                  onPressed: _searchingOnlineModels || _discoveryModelsPage == 0
                      ? null
                      : () =>
                            _searchOnlineModels(page: _discoveryModelsPage - 1),
                  icon: const Icon(Icons.chevron_left),
                ),
                const SizedBox(width: 16),
                Text(
                  'Page ${_discoveryModelsPage + 1}',
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(width: 16),
                IconButton(
                  tooltip: 'Next page',
                  onPressed: _searchingOnlineModels || !_discoveryHasNextPage
                      ? null
                      : () =>
                            _searchOnlineModels(page: _discoveryModelsPage + 1),
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
          ],
        ],
        if (_loadingOnlineDetailModelId != null)
          const LinearProgressIndicator(),
        if (detail != null) ...[
          const Divider(height: 24),
          Text(
            '${detail['model_id']} details',
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          _statusRow('Pinned revision', detail['revision'].toString()),
          _statusRow(
            'Access',
            detail['gated'] == true
                ? 'Gated · Hugging Face approval required'
                : 'Public',
          ),
          _statusRow(
            'License',
            detail['license_id']?.toString() ?? 'Not provided',
          ),
          _statusRow(
            'Task',
            detail['pipeline_tag']?.toString() ?? 'Not specified',
          ),
          _statusRow('Downloads', detail['downloads']?.toString() ?? 'Unknown'),
          _statusRow(
            'Source',
            detail['source_url']?.toString() ?? 'Unavailable',
          ),
          _statusRow(
            'Provenance',
            detail['provenance_url']?.toString() ?? 'Unavailable',
          ),
          if (detail['description'] is String)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Text(detail['description'] as String),
            ),
          if (files.isEmpty)
            Text(
              packageType == 'whisper_cpp'
                  ? 'No root-level GGML Whisper model files were listed for this revision.'
                  : packageType == 'mlx_image'
                  ? 'No supported MLX image model files were listed for this revision.'
                  : packageType == 'gguf'
                  ? 'No GGUF files were listed for this revision.'
                  : 'No downloadable model package files with verified source digests were listed for this revision.',
            ),
          if (packageType == 'mlx_image' &&
              files.any((file) => file['downloadable'] != true))
            const Text(
              'Some supported files lack a verified digest or size. The complete package cannot be downloaded safely.',
              style: TextStyle(color: MyAgentTokens.warning),
            ),
          if ((packageType == 'mlx_image' &&
                  detail['image_files_truncated'] == true) ||
              (packageType == 'model_package' &&
                  detail['model_files_truncated'] == true))
            const Text(
              'This repository has more than 256 supported files. It cannot be downloaded as one package.',
              style: TextStyle(color: MyAgentTokens.warning),
            ),
          Builder(
            builder: (context) {
              final repo = detail['model_id']?.toString() ?? '';
              final task = _packageTasksByModel[repo];
              final active =
                  task != null &&
                  const {
                    'queued',
                    'running',
                    'cancelling',
                  }.contains(task['status']);
              final progress = task?['progress_percent'] is num
                  ? (task!['progress_percent'] as num).toDouble()
                  : null;
              final received = task?['bytes_received'] is int
                  ? task!['bytes_received'] as int
                  : 0;
              final total = task?['total_bytes'] is int
                  ? task!['total_bytes'] as int
                  : null;
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    '${files.where((f) => f['downloadable'] == true).length} ${packageType == 'mlx_image'
                        ? 'MLX model files'
                        : packageType == 'gguf'
                        ? 'GGUF files'
                        : 'model package files'} · one click downloads the complete pinned set',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  ...files.map(
                    (file) => ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(file['filename'].toString()),
                      subtitle: Text(
                        'Size: ${_humanBytes(file['size_bytes'])} · Digest: ${file['sha256']?.toString() ?? file['git_sha1']?.toString() ?? 'not provided'}',
                      ),
                      trailing: const Icon(
                        Icons.verified_user_outlined,
                        size: 18,
                      ),
                    ),
                  ),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: active
                        ? Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              SizedBox(
                                width: 52,
                                height: 52,
                                child: Stack(
                                  alignment: Alignment.center,
                                  children: [
                                    CircularProgressIndicator(
                                      value: progress == null
                                          ? null
                                          : (progress / 100).clamp(0.0, 1.0),
                                      strokeWidth: 3,
                                    ),
                                    Tooltip(
                                      message: progress == null
                                          ? 'Stop download · progress unavailable'
                                          : 'Stop download · ${progress.toStringAsFixed(0)}%',
                                      child: IconButton(
                                        tooltip: null,
                                        onPressed:
                                            _packageStoppingModels.contains(
                                              repo,
                                            )
                                            ? null
                                            : () =>
                                                  _stopHuggingFaceModelPackage(
                                                    repo,
                                                  ),
                                        icon: const Icon(
                                          Icons.stop_circle_outlined,
                                          size: 22,
                                        ),
                                        padding: EdgeInsets.zero,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 10),
                              Text(
                                progress == null
                                    ? 'Downloading · ${_humanBytes(received)}'
                                    : 'Downloading ${progress.toStringAsFixed(0)}% · ${_humanBytes(received)} / ${_humanBytes(total)}',
                              ),
                            ],
                          )
                        : FilledButton.icon(
                            onPressed:
                                repo.isEmpty ||
                                    _packageStartingModels.contains(repo) ||
                                    _managedStorage?['model_root_ready'] !=
                                        true ||
                                    files.isEmpty ||
                                    files.length > 256 ||
                                    (packageType == 'mlx_image' &&
                                        detail['image_files_truncated'] ==
                                            true) ||
                                    (packageType == 'model_package' &&
                                        detail['model_files_truncated'] ==
                                            true) ||
                                    (packageType == 'whisper_cpp'
                                        ? !files.any(
                                            (file) =>
                                                file['downloadable'] == true,
                                          )
                                        : files.any(
                                            (file) =>
                                                file['downloadable'] != true,
                                          ))
                                ? null
                                : () => _startHuggingFaceModelPackage(detail),
                            icon: _packageStartingModels.contains(repo)
                                ? const SizedBox(
                                    width: 16,
                                    height: 16,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                    ),
                                  )
                                : const Icon(Icons.download_outlined),
                            label: Text(
                              task?['status'] == 'completed'
                                  ? 'Downloaded'
                                  : const {
                                      'cancelled',
                                      'interrupted',
                                      'failed',
                                    }.contains(task?['status'])
                                  ? 'Resume'
                                  : packageType == 'whisper_cpp'
                                  ? 'Choose Whisper model file'
                                  : 'Download all',
                            ),
                          ),
                  ),
                ],
              );
            },
          ),
          const Text(
            'Resource estimates are advisory. Actual memory use depends on quantization, context length and runtime overhead.',
            style: TextStyle(color: MyAgentTokens.textSecondary),
          ),
        ],
      ],
    );
  }

  Widget _huggingFaceDownloadSection() {
    final review = _reviewedArtifact;
    final reviewComplete = review?['review_metadata_complete'] == true;
    final modelStorageReady = _managedStorage?['model_root_ready'] == true;
    return _section('Download a model artifact', [
      const Text(
        'Downloads one selected file from a pinned Hugging Face commit. After digest verification, add the downloaded GGUF through Settings → Providers → Add Local AI Providers, then select it in the main chat composer. A configured compatible llama.cpp executable is still required.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      if (!modelStorageReady) ...[
        const SizedBox(height: 8),
        const Text(
          'Set up app-managed storage above before downloading. Model downloads stay disabled until the private model directory is ready.',
          style: TextStyle(color: MyAgentTokens.warning),
        ),
      ],
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('hf-model-repo-id'),
        controller: _repoController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Repository ID',
          hintText: 'organization/model',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-revision'),
        controller: _revisionController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Immutable commit SHA',
          hintText: '40-character commit SHA',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-filename'),
        controller: _filenameController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Exact artifact filename',
          hintText: 'model.gguf',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          key: const ValueKey<String>('hf-model-review-button'),
          onPressed: _reviewingArtifact || _downloadingArtifact
              ? null
              : _reviewArtifact,
          icon: _reviewingArtifact
              ? const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Icon(Icons.fact_check_outlined),
          label: Text(
            _reviewingArtifact ? 'Reviewing source…' : 'Review source metadata',
          ),
        ),
      ),
      if (review != null) ...[
        const Divider(height: 24),
        _statusRow('Pinned repository', '${review['model_id']}'),
        _statusRow('Commit SHA', '${review['revision']}'),
        _statusRow('Filename', '${review['artifact_filename']}'),
        _statusRow(
          'Expected SHA-256',
          '${review['expected_sha256'] ?? 'Unavailable'}',
        ),
        _statusRow('License', '${review['license_id'] ?? 'Not provided'}'),
        _statusRow('Source', '${review['source_url'] ?? 'Unavailable'}'),
        _statusRow(
          'Provenance',
          '${review['provenance_url'] ?? 'Unavailable'}',
        ),
        if (reviewComplete)
          CheckboxListTile(
            key: const ValueKey<String>('hf-model-download-consent'),
            contentPadding: EdgeInsets.zero,
            value: _downloadConsent,
            onChanged: _downloadingArtifact
                ? null
                : (value) => setState(() => _downloadConsent = value == true),
            title: const Text(
              'I reviewed this exact artifact and explicitly consent to downloading it.',
            ),
            subtitle: const Text(
              'The backend rechecks the pinned source metadata and digest before saving.',
            ),
            controlAffinity: ListTileControlAffinity.leading,
          )
        else
          const Text(
            'Source review is incomplete. Download is disabled because a verified SHA-256 or required metadata is missing.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        if (_downloadingArtifact)
          Row(
            children: [
              SizedBox(
                width: 48,
                height: 48,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    CircularProgressIndicator(
                      value: _artifactDownloadProgressPercent == null
                          ? null
                          : _artifactDownloadProgressPercent! / 100,
                      strokeWidth: 3,
                    ),
                    IconButton(
                      tooltip: _cancellingArtifactDownload
                          ? 'Cancelling download'
                          : 'Stop download',
                      onPressed: _cancellingArtifactDownload
                          ? null
                          : _cancelReviewedArtifactDownload,
                      icon: const Icon(Icons.stop_circle_outlined, size: 22),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints.tightFor(
                        width: 32,
                        height: 32,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  _artifactDownloadProgressPercent == null
                      ? 'Downloading… ${_humanBytes(_artifactDownloadBytesReceived)} received'
                      : 'Downloading… $_artifactDownloadProgressPercent% '
                            '(${_humanBytes(_artifactDownloadBytesReceived)} / ${_humanBytes(_artifactDownloadTotalBytes)})',
                ),
              ),
            ],
          )
        else
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.icon(
              key: const ValueKey<String>('hf-model-download-button'),
              onPressed: modelStorageReady && reviewComplete && _downloadConsent
                  ? _downloadReviewedArtifact
                  : null,
              icon: const Icon(Icons.download_outlined),
              label: const Text('Download reviewed artifact'),
            ),
          ),
      ],
      if (_artifactMessage != null) ...[
        const SizedBox(height: 8),
        Text(
          _artifactMessage!,
          style: const TextStyle(color: MyAgentTokens.textSecondary),
        ),
      ],
      if (_artifactError != null) ...[
        const SizedBox(height: 8),
        Text(
          _artifactError!,
          style: const TextStyle(color: MyAgentTokens.danger),
        ),
      ],
    ]);
  }

  Future<void> _refreshLocalOllamaModels() async {
    if (_checkingLocalOllama) return;
    setState(() {
      _checkingLocalOllama = true;
      _localOllamaError = null;
    });
    try {
      final models = await NativeInferenceService.listLocalOllamaModels();
      if (!mounted) return;
      setState(() => _localOllamaModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _localOllamaModels = const [];
        _localOllamaError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _checkingLocalOllama = false);
    }
  }

  Future<void> _refreshManagedWhisperModels() async {
    if (!mounted || _loadingWhisperModels) return;
    setState(() {
      _loadingWhisperModels = true;
      _whisperError = null;
    });
    try {
      final models = await NativeInferenceService.listManagedWhisperModels();
      if (!mounted) return;
      final availableIds = models
          .map((model) => model['model_id'])
          .whereType<String>()
          .toSet();
      setState(() {
        _managedWhisperModels = models;
        if (_selectedWhisperModelId != null &&
            !availableIds.contains(_selectedWhisperModelId)) {
          _selectedWhisperModelId = null;
        }
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _managedWhisperModels = const [];
        _selectedWhisperModelId = null;
        _whisperError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _loadingWhisperModels = false);
    }
  }

  Future<void> _pickWhisperAudio() async {
    if (_transcribingWhisper) return;
    try {
      final picked = await FilePicker.pickFile(
        type: FileType.custom,
        allowedExtensions: const ['wav', 'mp3', 'flac', 'ogg'],
      );
      if (!mounted || picked == null) return;
      final path = picked.path;
      if (path == null || path.isEmpty) {
        setState(
          () => _whisperError =
              'The selected audio file has no readable local path.',
        );
        return;
      }
      setState(() {
        _selectedWhisperAudio = File(path);
        _whisperError = null;
        _whisperTranscript = null;
      });
    } catch (exception) {
      if (mounted) setState(() => _whisperError = exception.toString());
    }
  }

  Future<void> _transcribeWhisperAudio() async {
    final modelId = _selectedWhisperModelId;
    final audioFile = _selectedWhisperAudio;
    if (_transcribingWhisper || modelId == null || audioFile == null) return;
    setState(() {
      _transcribingWhisper = true;
      _whisperError = null;
      _whisperTranscript = null;
    });
    try {
      final result = await NativeInferenceService.transcribeManagedWhisper(
        modelId: modelId,
        audioFile: audioFile,
      );
      if (!mounted) return;
      setState(() => _whisperTranscript = result['text'] as String);
    } catch (exception) {
      if (mounted) setState(() => _whisperError = exception.toString());
    } finally {
      if (mounted) setState(() => _transcribingWhisper = false);
    }
  }

  Future<void> _refreshImageGenerationModels() async {
    if (_loadingImageGenerationModels) return;
    setState(() {
      _loadingImageGenerationModels = true;
      _imageGenerationError = null;
    });
    try {
      final response =
          await NativeInferenceService.listDownloadedImageGenerationModels();
      final rawModels = response['models'];
      if (rawModels is! List) {
        throw const FormatException('Image model inventory is malformed.');
      }
      final models = rawModels
          .whereType<Map>()
          .map((model) => Map<String, dynamic>.from(model))
          .where(
            (model) =>
                model['repo_id'] is String &&
                model['revision'] is String &&
                model['downloaded'] == true,
          )
          .toList(growable: false);
      if (!mounted) return;
      setState(() => _imageGenerationModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _imageGenerationModels = const [];
        _imageGenerationError =
            'Could not refresh image model inventory: $exception';
      });
    } finally {
      if (mounted) setState(() => _loadingImageGenerationModels = false);
    }
  }

  Future<void> _activateImageGenerationModel(
    String repoId,
    String revision,
  ) async {
    final key = '$repoId@$revision';
    if (_imageGenerationActivating.contains(key)) return;
    setState(() {
      _imageGenerationActivating.add(key);
      _imageGenerationError = null;
      _imageGenerationMessage = null;
    });
    try {
      final result = await NativeInferenceService.activateImageGenerationModel(
        repoId: repoId,
        revision: revision,
      );
      final activation = result['activation'];
      if (activation is! Map ||
          result['capability_state'] != 'declared' ||
          result['generation_enabled'] != false ||
          result['model_loaded'] != false) {
        throw const FormatException(
          'Image activation response violates the declared-capability contract.',
        );
      }
      if (!mounted) return;
      setState(() {
        _imageGenerationActivations[key] = Map<String, dynamic>.from(
          activation,
        );
        _imageGenerationMessage =
            'Model activated for this Backend session. A successful local generation is still required to verify capability.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(
        () =>
            _imageGenerationError = 'Image model activation failed: $exception',
      );
    } finally {
      if (mounted) setState(() => _imageGenerationActivating.remove(key));
    }
  }

  Future<void> _refreshManagedModels() async {
    if (_loadingModels) return;
    setState(() => _loadingModels = true);
    try {
      final inventory =
          await NativeInferenceService.listManagedModelInventory();
      if (!mounted) return;
      setState(() {
        _managedModels = inventory['models'] ?? const [];
        _managedProjectors = inventory['projectors'] ?? const [];
      });
    } catch (_) {
      // Keep the current downloaded-model inventory when refresh fails.
    } finally {
      if (mounted) setState(() => _loadingModels = false);
    }
  }

  Widget _hardwareTuningSection({required Map<String, dynamic> system}) {
    final metalSupported = system['metal_supported'] == true;
    final processorCount = Platform.numberOfProcessors.clamp(1, 64);
    final dirty = _hasUnsavedTuningChanges(metalSupported: metalSupported);
    final displayedTuning = dirty
        ? _currentTuning(metalSupported: metalSupported)
        : _savedTuning;
    final threads = ((processorCount * _hardwareBudgetPercent) / 100)
        .round()
        .clamp(1, 64);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_loadingTuning) const LinearProgressIndicator(),
        _section('Inference target', [
          _statusRow(
            'Metal support',
            metalSupported ? 'Detected by backend' : 'Not reported by backend',
            color: metalSupported
                ? MyAgentTokens.success
                : MyAgentTokens.warning,
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: _hardwareTarget,
            decoration: const InputDecoration(
              labelText: 'Inference hardware',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(
                value: 'auto',
                child: Text('Automatic (recommended)'),
              ),
              DropdownMenuItem(value: 'cpu', child: Text('CPU only')),
              DropdownMenuItem(
                value: 'gpu',
                child: Text('GPU / Metal offload layers'),
              ),
            ],
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _hardwareTarget = value ?? 'auto';
                    _tuningMessage = null;
                  }),
          ),
          if (_hardwareTarget == 'gpu' && !metalSupported)
            const Padding(
              padding: EdgeInsets.only(top: 8),
              child: Text(
                'The backend has not reported Metal support. GPU offload is not confirmed on this device.',
                style: TextStyle(color: MyAgentTokens.warning),
              ),
            ),
          if (_hardwareTarget == 'gpu') ...[
            const SizedBox(height: 10),
            Text('GPU offload layers: $_gpuLayers'),
            Slider(
              value: _gpuLayers.toDouble(),
              min: 1,
              max: 999,
              divisions: 998,
              label: _gpuLayers.toString(),
              onChanged: _loadingTuning
                  ? null
                  : (value) => setState(() {
                      _gpuLayers = value.round();
                      _tuningMessage = null;
                    }),
            ),
          ],
          const Text(
            'Engine installation is intentionally unavailable in this build. This panel configures the existing bundled llama.cpp runtime; it does not install drivers or third-party engines.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
        ]),
        _section('Resource budget', [
          Text(
            'CPU thread budget: $_hardwareBudgetPercent% · $threads of $processorCount logical processors',
          ),
          Slider(
            value: _hardwareBudgetPercent.toDouble(),
            min: 10,
            max: 100,
            divisions: 18,
            label: '$_hardwareBudgetPercent%',
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _hardwareBudgetPercent = value.round();
                    _tuningMessage = null;
                  }),
          ),
          const Text(
            'Approximate thread allocation, not an operating-system CPU quota. GPU memory and total system load can still limit performance.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
          const SizedBox(height: 10),
          Text('Context window: $_contextSize tokens'),
          Slider(
            value: _contextSize.toDouble(),
            min: 512,
            max: 16384,
            divisions: 31,
            label: _contextSize.toString(),
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _contextSize = value.round();
                    _tuningMessage = null;
                  }),
          ),
        ]),
        _section('Response behavior', [
          DropdownButtonFormField<String>(
            initialValue: _responseProfile,
            decoration: const InputDecoration(
              labelText: 'Optimization profile',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(
                value: 'fast',
                child: Text('Fast response · lower token budget'),
              ),
              DropdownMenuItem(
                value: 'balanced',
                child: Text('Balanced · default'),
              ),
              DropdownMenuItem(
                value: 'reasoning',
                child: Text('Complex reasoning · larger token budget'),
              ),
            ],
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _responseProfile = value ?? 'balanced';
                    _tuningMessage = null;
                  }),
          ),
          const SizedBox(height: 8),
          _statusRow('Effective threads', displayedTuning.threads.toString()),
          _statusRow(
            'Effective GPU layers',
            displayedTuning.effectiveGpuLayers.toString(),
          ),
          _statusRow(
            'Effective context size',
            displayedTuning.effectiveContextSize.toString(),
          ),
          _statusRow(
            'Effective token budget',
            displayedTuning.maxTokens.toString(),
          ),
          const SizedBox(height: 8),
          const Text(
            'Saved settings are passed to llama.cpp on each subsequent local GGUF generation request. Ollama uses a separate runtime and is not controlled by these GGUF-specific parameters.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
        ]),
        if (_tuningError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Text(
              _tuningError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_tuningMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Text(
              _tuningMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        Row(
          children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: dirty && !_savingTuning && !_loadingTuning
                    ? _discardHardwareTuning
                    : null,
                icon: const Icon(Icons.undo_rounded),
                label: const Text('Discard changes'),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: FilledButton.icon(
                onPressed: dirty && !_savingTuning && !_loadingTuning
                    ? () => _saveHardwareTuning(metalSupported: metalSupported)
                    : null,
                icon: _savingTuning
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.save_rounded),
                label: Text(_savingTuning ? 'Saving…' : 'Save Changes'),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Text(
          dirty
              ? 'Unsaved changes'
              : 'No pending changes · current settings apply to the next GGUF request',
          style: TextStyle(
            color: dirty ? MyAgentTokens.warning : MyAgentTokens.success,
            fontSize: 12,
          ),
        ),
      ],
    );
  }

  String _humanBytes(dynamic raw) {
    if (raw is! num || raw < 0) return 'Unknown';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    var value = raw.toDouble();
    var unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit++;
    }
    return '${value.toStringAsFixed(unit == 0 ? 0 : 1)} ${units[unit]}';
  }

  Widget _statusRow(String label, String value, {Color? color}) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 7),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          flex: 2,
          child: Text(
            label,
            style: const TextStyle(
              color: MyAgentTokens.textSecondary,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          flex: 3,
          child: SelectableText(
            value,
            style: TextStyle(
              color: color ?? MyAgentTokens.textPrimary,
              fontWeight: FontWeight.w500,
            ),
          ),
        ),
      ],
    ),
  );

  Widget _statusGrid(List<Widget> rows) => LayoutBuilder(
    builder: (context, constraints) {
      final columns = constraints.maxWidth >= 760 ? 2 : 1;
      return GridView.count(
        crossAxisCount: columns,
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        crossAxisSpacing: 34,
        mainAxisSpacing: 2,
        childAspectRatio: columns == 2 ? 10.5 : 5.8,
        children: rows,
      );
    },
  );

  Widget _section(
    String title,
    List<Widget> children, {
    bool showTitle = true,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 28),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (showTitle)
          Padding(
            padding: const EdgeInsets.only(left: 2, bottom: 16),
            child: Text(
              title,
              style: const TextStyle(
                color: MyAgentTokens.textPrimary,
                fontSize: 22,
                fontWeight: FontWeight.w800,
                letterSpacing: -0.35,
              ),
            ),
          ),
        ...children,
      ],
    ),
  );

  Widget _hardwareAndModelTuningPage({required Map<String, dynamic> system}) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _section('Hardware specifications', [
          _statusGrid([
            _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
            _statusRow(
              'Architecture',
              '${system['architecture'] ?? 'Unknown'}',
            ),
            _statusRow('Processor', '${system['processor'] ?? 'Unknown'}'),
            _statusRow(
              'Accelerator',
              '${system['accelerator'] ?? 'Not detected'}',
            ),
            _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
            _statusRow(
              'Available RAM',
              _humanBytes(system['available_ram_bytes']),
            ),
            _statusRow(
              'Available storage on app volume',
              _humanBytes(system['available_storage_bytes']),
            ),
            _statusRow(
              'Reported accelerator memory (total)',
              _humanBytes(system['accelerator_memory_bytes']),
            ),
            _statusRow(
              'Available accelerator memory',
              _humanBytes(system['available_device_memory_bytes']),
            ),
          ]),
        ]),
        const SizedBox(height: 14),
        _hardwareTuningSection(system: system),
      ],
    );
  }

  Widget _systemAndEnginesSection({
    required Map<String, dynamic> runtime,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    final activeRuntime = _runtimeActivationStatus?['active_runtime'];
    final whisperRuntimeActive =
        activeRuntime is Map && activeRuntime['runtime_id'] == 'whisper.cpp';
    return _section('System & Inference Engines', [
      if (error != null) ...[
        Text(error!, style: const TextStyle(color: MyAgentTokens.danger)),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton.icon(
            onPressed: loading ? null : _refresh,
            icon: const Icon(Icons.refresh),
            label: const Text('Retry'),
          ),
        ),
        const Divider(height: 28),
      ],
      const Text(
        'Runtime status',
        style: TextStyle(fontWeight: FontWeight.w700),
      ),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow(
          'Runtime',
          runtimeReady
              ? 'Ready for generation'
              : runtimeVerified
              ? 'Verified; generation not yet proven'
              : 'Not bundled/verified',
          color: runtimeReady || runtimeVerified
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        _statusRow('Runtime reason', '${runtime['reason_code'] ?? 'UNKNOWN'}'),
        if (runtime['reason'] is String)
          _statusRow('Details', runtime['reason'] as String),
        _statusRow(
          'GGUF runtime',
          runtimeReady
              ? 'Real generation smoke test passed'
              : runtimeVerified
              ? 'Integrity verified; real generation pending'
              : 'Bundled engine verification pending',
          color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning,
        ),
        _statusRow(
          'Managed engine installation',
          acquisitionEnabled
              ? 'Legacy signed-candidate path configured'
              : 'Direct upstream candidate integration pending',
          color: acquisitionEnabled
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        _statusRow(
          'Ollama service',
          _checkingLocalOllama
              ? 'Checking local service…'
              : _localOllamaError != null
              ? 'Not reachable'
              : 'Available (${_localOllamaModels.length} model(s))',
          color: !_checkingLocalOllama && _localOllamaError == null
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        if (_localOllamaModels.isNotEmpty)
          _statusRow(
            'Installed Ollama models',
            _localOllamaModels.map((model) => model['model_id']).join(', '),
          ),
      ]),
      if (_runtimeHandoffModelId != null) ...[
        const SizedBox(height: 14),
        Card(
          key: const ValueKey('managed-runtime-compatibility-review'),
          color: MyAgentTokens.surface,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Managed Runtime compatibility',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                Text(
                  'Model: ${_runtimeHandoffSourceModelId ?? _runtimeHandoffModelId} · Task: ${_runtimeHandoffTask ?? 'not identified'}',
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 12,
                  ),
                ),
                if (_checkingRuntimeCompatibility)
                  const Padding(
                    padding: EdgeInsets.only(top: 8),
                    child: LinearProgressIndicator(),
                  ),
                if (_runtimeConsentMessage != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _runtimeConsentMessage!,
                      style: const TextStyle(
                        color: MyAgentTokens.textSecondary,
                        fontSize: 12,
                      ),
                    ),
                  ),
                if (_runtimeConsentError != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _runtimeConsentError!,
                      style: const TextStyle(
                        color: MyAgentTokens.danger,
                        fontSize: 12,
                      ),
                    ),
                  ),
                if (_runtimeCompatibility?['installable'] == true)
                  Padding(
                    padding: const EdgeInsets.only(top: 10),
                    child: OutlinedButton.icon(
                      key: const ValueKey('review-managed-runtime-candidates'),
                      onPressed:
                          _checkingRuntimeCompatibility ||
                              _reviewingRuntimeCandidates
                          ? null
                          : _reviewRuntimeCandidates,
                      icon: _reviewingRuntimeCandidates
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.verified_user_outlined),
                      label: const Text('Review signed Runtime candidates'),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ],
      const SizedBox(height: 14),
      ManagedWhisperAsrSection(
        models: _managedWhisperModels,
        selectedModelId: _selectedWhisperModelId,
        audioFileName: _selectedWhisperAudio?.path
            .split(Platform.pathSeparator)
            .last,
        loadingModels: _loadingWhisperModels,
        busy: _transcribingWhisper,
        runtimeActive: whisperRuntimeActive,
        error: _whisperError,
        response: _whisperTranscript,
        onRefresh: _refreshManagedWhisperModels,
        onSelectModel: (value) => setState(() {
          _selectedWhisperModelId = value;
          _whisperTranscript = null;
        }),
        onPickAudio: _pickWhisperAudio,
        onTranscribe: _transcribeWhisperAudio,
      ),
      const SizedBox(height: 14),
      if (_runtimeCompatibility?['model_ready'] == true &&
          _runtimeCompatibility?['readiness'] == 'ready' &&
          _runtimeCompatibility?['inference_adapter_available'] == true &&
          _runtimeHandoffTask == 'text_generation' &&
          _runtimeHandoffModelId != null &&
          _runtimeCompatibility?['model'] is Map &&
          (_runtimeCompatibility!['model'] as Map)['format'] == 'gguf' &&
          _runtimeActivationStatus?['active_runtime'] is Map)
        Padding(
          padding: const EdgeInsets.only(top: 14),
          child: ManagedRuntimeInferenceSection(
            key: ValueKey(
              'managed-runtime-inference-${_runtimeHandoffSourceModelId ?? _runtimeHandoffModelId}',
            ),
            modelId: _runtimeHandoffSourceModelId ?? _runtimeHandoffModelId!,
            task: _runtimeHandoffTask!,
            runtimeId:
                (_runtimeActivationStatus!['active_runtime']
                        as Map)['runtime_id']
                    as String,
            runtimeVersion:
                (_runtimeActivationStatus!['active_runtime'] as Map)['version']
                    as String,
            busy: _managedRuntimeInferenceBusy,
            error: _managedRuntimeInferenceError,
            response: _managedRuntimeInferenceResponse,
            onGenerate: _generateManagedRuntimeModel,
          ),
        ),
      const SizedBox(height: 14),
      const Divider(height: 28),
      if (_runtimeActivationStatus != null) ...[
        const SizedBox(height: 14),
        Card(
          key: const ValueKey('runtime-activation-panel'),
          color: MyAgentTokens.surface,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Managed Runtime Activation',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                Text(
                  (_runtimeActivationStatus!['active_runtime'] is Map)
                      ? 'Active: ${(_runtimeActivationStatus!['active_runtime'] as Map)['runtime_id']} · ${(_runtimeActivationStatus!['active_runtime'] as Map)['version']}'
                      : 'No managed runtime is active.',
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 12,
                  ),
                ),
                if (_runtimeActivationError != null)
                  Text(
                    _runtimeActivationError!,
                    style: const TextStyle(
                      color: MyAgentTokens.danger,
                      fontSize: 12,
                    ),
                  ),
                if (_runtimeActivationMessage != null)
                  Text(
                    _runtimeActivationMessage!,
                    style: const TextStyle(
                      color: MyAgentTokens.textSecondary,
                      fontSize: 12,
                    ),
                  ),
                for (final installed in _installedRuntimeCandidates)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Row(
                      children: [
                        Expanded(
                          child: Text(
                            '${installed['runtime_id']} · ${installed['version']}',
                          ),
                        ),
                        OutlinedButton(
                          onPressed: _runtimeActivationBusy
                              ? null
                              : () => _activateInstalledRuntime(installed),
                          child: const Text('Activate'),
                        ),
                      ],
                    ),
                  ),
                if (_runtimeActivationStatus!['rollback_available'] == true)
                  Align(
                    alignment: Alignment.centerRight,
                    child: OutlinedButton(
                      onPressed: _runtimeActivationBusy
                          ? null
                          : _rollbackManagedRuntime,
                      child: const Text('Roll back'),
                    ),
                  ),
                if (_runtimeActivationBusy) const LinearProgressIndicator(),
              ],
            ),
          ),
        ),
      ],
      BundledInferenceEnginesSection(
        installedRuntimes: List<Map<String, dynamic>>.unmodifiable(
          _installedRuntimeCandidates,
        ),
        installedInventoryAvailable: _runtimeInventoryAvailable,
        activeRuntime: _runtimeActivationStatus?['active_runtime'] is Map
            ? Map<String, dynamic>.from(
                _runtimeActivationStatus!['active_runtime'] as Map,
              )
            : null,
        installableRuntimeIds: _installableRuntimeIds(),
        standaloneReviewRuntimeIds: _standaloneReviewRuntimeIds(),
        focusRuntimeId: _focusedRuntimeId,
        onInstallRuntime: (runtimeId) => runtimeId == 'openvino'
            ? _reviewOpenVinoRuntime()
            : runtimeId == 'mlx-lm'
            ? _installMlxLmRuntime()
            : runtimeId == 'diffusers'
            ? _reviewDiffusersDirectPyPiRuntime()
            : _reviewRuntimeCandidates(runtimeId: runtimeId),
        runtimeConsentCandidates: _runtimeConsentCandidates,
        reviewRuntimeId: _runtimeConsentRuntimeFilter,
        reviewingRuntime: _reviewingRuntimeCandidates,
        pendingReviewIds: Set<String>.unmodifiable(_runtimeConsentPending),
        installOperation: _runtimeInstallOperation,
        installCancelling: _runtimeInstallCancelling,
        installError: _runtimeConsentRuntimeFilter == null
            ? null
            : _runtimeConsentError,
        installMessage: _runtimeConsentRuntimeFilter == null
            ? null
            : _runtimeConsentMessage,
        onDecideRuntimeCandidate: _decideRuntimeCandidate,
        onCancelInstall: _cancelRuntimeInstallOperation,
      ),
    ], showTitle: false);
  }

  int _selectedNavigationIndex = 3;
  int _hardwareBudgetPercent = 70;
  int _gpuLayers = 32;
  int _contextSize = 4096;
  String _hardwareTarget = 'cpu';
  String _responseProfile = 'balanced';

  Widget _systemAndInferenceEnginesPage({
    required Map<String, dynamic> runtime,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 14),
        _runtimeStorageSection(),
        const SizedBox(height: 14),
        _systemAndEnginesSection(
          runtime: runtime,
          runtimeVerified: runtimeVerified,
          runtimeReady: runtimeReady,
          acquisitionEnabled: acquisitionEnabled,
        ),
      ],
    );
  }

  Widget _navigationRail() {
    const labels = <String>[
      'System & Inference Engines',
      'Hardware & Model Tuning',
      'Model Storage',
      'Discovery Models',
      'Downloaded Models',
    ];
    const icons = <IconData>[
      Icons.extension_rounded,
      Icons.memory_rounded,
      Icons.storage_rounded,
      Icons.search_rounded,
      Icons.download_for_offline_rounded,
    ];

    return Container(
      width: 76,
      padding: const EdgeInsets.symmetric(vertical: 18),
      color: Colors.transparent,
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          for (var index = 0; index < labels.length; index++)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 6),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  boxShadow: _selectedNavigationIndex == index
                      ? [
                          BoxShadow(
                            color: MyAgentTokens.primary.withValues(
                              alpha: 0.38,
                            ),
                            blurRadius: 16,
                          ),
                        ]
                      : null,
                ),
                child: Tooltip(
                  message: labels[index],
                  child: Semantics(
                    button: true,
                    selected: _selectedNavigationIndex == index,
                    label: labels[index],
                    child: IconButton(
                      key: ValueKey<String>('local-ai-navigation-$index'),
                      onPressed: () => setState(() {
                        _selectedNavigationIndex = index;
                        _focusedRuntimeId = null;
                      }),
                      icon: index == 3
                          ? Stack(
                              clipBehavior: Clip.none,
                              children: [
                                Icon(icons[index], size: 20),
                                Positioned(
                                  top: -4,
                                  right: -5,
                                  child: Icon(
                                    Icons.auto_awesome_rounded,
                                    size: 10,
                                  ),
                                ),
                              ],
                            )
                          : Icon(icons[index], size: 19),
                      style: IconButton.styleFrom(
                        fixedSize: const Size(42, 42),
                        backgroundColor: _selectedNavigationIndex == index
                            ? MyAgentTokens.primary.withValues(alpha: 0.22)
                            : Colors.transparent,
                        foregroundColor: _selectedNavigationIndex == index
                            ? MyAgentTokens.primaryBright
                            : MyAgentTokens.textSecondary,
                        shape: const CircleBorder(),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _pageContent({
    required Map<String, dynamic> runtime,
    required Map<String, dynamic> system,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    switch (_selectedNavigationIndex) {
      case 0:
        return _systemAndInferenceEnginesPage(
          runtime: runtime,
          runtimeVerified: runtimeVerified,
          runtimeReady: runtimeReady,
          acquisitionEnabled: acquisitionEnabled,
        );
      case 1:
        return _hardwareAndModelTuningPage(system: system);
      case 2:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [_managedStorageSection()],
        );
      case 3:
        if (_searchingOnlineModels || _loadingRecommendations) {
          return SizedBox(
            height: 560,
            child: Center(
              child: CircularProgressIndicator(
                color: MyAgentTokens.primaryBright,
              ),
            ),
          );
        }
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _onlineModelCatalogSection(),
            if (_catalogSource == 'hugging_face' &&
                _repoController.text.trim().isNotEmpty)
              _huggingFaceDownloadSection(),
          ],
        );
      case 4:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [_downloadedModelsSection()],
        );
      default:
        return const SizedBox.shrink();
    }
  }

  Widget _providerSelector() => PopupMenuButton<String>(
    tooltip: 'Filter model library',
    position: PopupMenuPosition.under,
    offset: const Offset(0, 8),
    color: MyAgentTokens.surfaceRaised,
    elevation: 10,
    style: const ButtonStyle(
      overlayColor: WidgetStatePropertyAll(Colors.transparent),
      splashFactory: NoSplash.splashFactory,
    ),
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(16),
      side: const BorderSide(color: MyAgentTokens.glassBorder),
    ),
    constraints: const BoxConstraints(minWidth: 184, maxWidth: 200),
    onSelected: (source) {
      if (source == _catalogSource || _searchingOnlineModels) return;
      setState(() {
        _catalogSource = source;
        _onlineModels = const [];
        _discoveryModelsPage = 0;
        _discoveryHasNextPage = false;
        _huggingFaceDiscoveryCursors = [null];
        _recommendationsPage = 0;
        _onlineModelDetail = null;
      });
      if (_catalogQueryController.text.trim().length >= 2) {
        _searchOnlineModels();
      }
    },
    itemBuilder: (context) => [
      PopupMenuItem<String>(
        value: 'hugging_face',
        height: 44,
        child: Text(
          'Hugging Face',
          style: TextStyle(
            color: _catalogSource == 'hugging_face'
                ? MyAgentTokens.primary
                : MyAgentTokens.textPrimary,
            fontWeight: _catalogSource == 'hugging_face'
                ? FontWeight.w700
                : FontWeight.w500,
          ),
        ),
      ),
      PopupMenuItem<String>(
        value: 'ollama',
        height: 44,
        child: Text(
          'Ollama Library',
          style: TextStyle(
            color: _catalogSource == 'ollama'
                ? MyAgentTokens.primary
                : MyAgentTokens.textPrimary,
            fontWeight: _catalogSource == 'ollama'
                ? FontWeight.w700
                : FontWeight.w500,
          ),
        ),
      ),
    ],
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          _catalogSource == 'ollama' ? 'Ollama Library' : 'Hugging Face',
          style: const TextStyle(
            color: MyAgentTokens.textSecondary,
            fontSize: 12,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(width: 8),
        const Icon(
          Icons.filter_list_rounded,
          size: 20,
          color: MyAgentTokens.textPrimary,
        ),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) {
    final runtime = status?['runtime'] is Map
        ? Map<String, dynamic>.from(status!['runtime'] as Map)
        : const <String, dynamic>{};
    final system = status?['system'] is Map
        ? Map<String, dynamic>.from(status!['system'] as Map)
        : const <String, dynamic>{};
    final runtimeVerified = runtime['supported'] == true;
    final runtimeReady = runtime['ready_for_generation'] == true;
    final acquisitionEnabled = status?['runtime_acquisition_enabled'] == true;

    return Theme(
      data: Theme.of(context).copyWith(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: Colors.transparent,
        colorScheme: ColorScheme.fromSeed(
          seedColor: MyAgentTokens.primary,
          brightness: Brightness.dark,
        ),
        textTheme: Theme.of(context).textTheme.apply(
          bodyColor: MyAgentTokens.textPrimary,
          displayColor: MyAgentTokens.textPrimary,
        ),
      ),
      child: MyAgentBackdrop(
        child: Scaffold(
          backgroundColor: Colors.transparent,
          body: SafeArea(
            child: loading && status == null
                ? const Center(child: CircularProgressIndicator())
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _navigationRail(),
                      Expanded(
                        child: LayoutBuilder(
                          builder: (context, constraints) {
                            return SingleChildScrollView(
                              padding: EdgeInsets.fromLTRB(
                                constraints.maxWidth > 1150 ? 48 : 28,
                                18,
                                constraints.maxWidth > 1150 ? 50 : 28,
                                40,
                              ),
                              child: Center(
                                child: ConstrainedBox(
                                  constraints: const BoxConstraints(
                                    maxWidth: 1450,
                                  ),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.stretch,
                                    children: [
                                      Padding(
                                        padding: const EdgeInsets.only(
                                          bottom: 30,
                                        ),
                                        child: Row(
                                          children: [
                                            IconButton(
                                              key: const ValueKey<String>(
                                                'local-ai-setup-back-button',
                                              ),
                                              tooltip: 'Back to MyAgent',
                                              onPressed: () => Navigator.of(
                                                context,
                                              ).maybePop(),
                                              icon: const Icon(
                                                Icons.arrow_back_rounded,
                                              ),
                                              color: MyAgentTokens.textPrimary,
                                            ),
                                            const SizedBox(width: 12),
                                            Expanded(
                                              child: Text(
                                                _selectedNavigationIndex == 0
                                                    ? 'System & Inference Engines'
                                                    : _selectedNavigationIndex ==
                                                          1
                                                    ? 'Hardware & Model Tuning'
                                                    : _selectedNavigationIndex ==
                                                          2
                                                    ? 'Model Storage'
                                                    : _selectedNavigationIndex ==
                                                          3
                                                    ? 'Discovery models'
                                                    : 'Downloaded models',
                                                style: const TextStyle(
                                                  color:
                                                      MyAgentTokens.textPrimary,
                                                  fontSize: 27,
                                                  fontWeight: FontWeight.w800,
                                                  letterSpacing: -0.5,
                                                ),
                                              ),
                                            ),
                                            if (_selectedNavigationIndex ==
                                                3) ...[
                                              _providerSelector(),
                                              if (_catalogSource ==
                                                  'hugging_face') ...[
                                                const SizedBox(width: 10),
                                                FilledButton.icon(
                                                  key: const ValueKey<String>(
                                                    'hugging-face-connect-toggle',
                                                  ),
                                                  onPressed:
                                                      _connectingHuggingFace
                                                      ? null
                                                      : _huggingFaceTokenConfigured
                                                      ? _deleteHuggingFaceCredential
                                                      : _connectHuggingFace,
                                                  icon: _connectingHuggingFace
                                                      ? const SizedBox(
                                                          width: 14,
                                                          height: 14,
                                                          child:
                                                              CircularProgressIndicator(
                                                                strokeWidth: 2,
                                                              ),
                                                        )
                                                      : Icon(
                                                          _huggingFaceTokenConfigured
                                                              ? Icons
                                                                    .link_off_rounded
                                                              : Icons
                                                                    .link_rounded,
                                                          size: 17,
                                                        ),
                                                  label: Text(
                                                    _connectingHuggingFace
                                                        ? 'Connecting…'
                                                        : _huggingFaceTokenConfigured
                                                        ? 'Disconnect'
                                                        : 'Connect',
                                                  ),
                                                ),
                                              ],
                                            ],
                                          ],
                                        ),
                                      ),
                                      _pageContent(
                                        runtime: runtime,
                                        system: system,
                                        runtimeVerified: runtimeVerified,
                                        runtimeReady: runtimeReady,
                                        acquisitionEnabled: acquisitionEnabled,
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                    ],
                  ),
          ),
        ),
      ),
    );
  }

  Future<void> _downloadHuggingFaceModelFromCard(String repoId) async {
    if (repoId.isEmpty ||
        _packageStartingModels.contains(repoId) ||
        _packageTasksByModel[repoId]?['status'] == 'completed' ||
        _managedStorage?['model_root_ready'] != true) {
      return;
    }
    setState(() {
      _packageStartingModels.add(repoId);
      _catalogError = null;
      _pendingHuggingFacePackageAuth = null;
      _pendingHuggingFaceDetailRepo = null;
      _pendingHuggingFaceDownloadRepo = null;
    });
    try {
      final detail = await NativeInferenceService.getHuggingFaceCatalogDetail(
        repoId: repoId,
      );
      if (!mounted) return;
      setState(() => _packageStartingModels.remove(repoId));
      await _startHuggingFaceModelPackage(detail);
    } catch (exception) {
      if (mounted) {
        final rawError = exception.toString();
        final code = RegExp(
          r'HUGGING_FACE_[A-Z_]+',
        ).firstMatch(rawError)?.group(0);
        setState(() {
          if (code == 'HUGGING_FACE_AUTHENTICATION_REQUIRED') {
            _pendingHuggingFaceDownloadRepo = repoId;
          }
          _catalogError = rawError;
        });
      }
    } finally {
      if (mounted) setState(() => _packageStartingModels.remove(repoId));
    }
  }

  Widget _huggingFaceCardDownloadAction(String repoId) {
    final task = _packageTasksByModel[repoId];
    final status = task?['status'];
    final active = const {'queued', 'running', 'cancelling'}.contains(status);
    final starting = _packageStartingModels.contains(repoId);
    final completed = status == 'completed';
    final progress = task?['progress_percent'] is num
        ? (task!['progress_percent'] as num).toDouble()
        : null;
    if (active) {
      return SizedBox(
        width: 42,
        height: 42,
        child: Stack(
          alignment: Alignment.center,
          children: [
            CircularProgressIndicator(
              value: progress == null ? null : (progress / 100).clamp(0.0, 1.0),
              strokeWidth: 2.8,
            ),
            Tooltip(
              message: progress == null
                  ? 'Stop download · progress unavailable'
                  : 'Stop download · ${progress.toStringAsFixed(0)}%',
              child: IconButton(
                tooltip: null,
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints.tightFor(
                  width: 32,
                  height: 32,
                ),
                onPressed: _packageStoppingModels.contains(repoId)
                    ? null
                    : () => _stopHuggingFaceModelPackage(repoId),
                icon: const Icon(Icons.stop_rounded, size: 19),
              ),
            ),
          ],
        ),
      );
    }
    if (starting) {
      return const SizedBox(
        width: 42,
        height: 42,
        child: Center(child: CircularProgressIndicator(strokeWidth: 2.2)),
      );
    }
    final resumable = const {
      'cancelled',
      'interrupted',
      'failed',
    }.contains(status);
    final progressLabel = progress == null
        ? 'Resume download'
        : 'Resume download · ${progress.toStringAsFixed(0)}%';
    return IconButton(
      tooltip: completed
          ? 'Model package downloaded'
          : resumable
          ? progressLabel
          : 'Download model',
      onPressed:
          repoId.isEmpty ||
              completed ||
              _managedStorage?['model_root_ready'] != true
          ? null
          : () => _downloadHuggingFaceModelFromCard(repoId),
      icon: Icon(
        completed
            ? Icons.check_circle_rounded
            : resumable
            ? Icons.play_circle_outline_rounded
            : Icons.download_rounded,
        size: 20,
        color: completed ? MyAgentTokens.success : null,
      ),
    );
  }

  Future<Map<String, dynamic>?> _chooseWhisperCppArtifact(
    List<Map<String, dynamic>> candidates,
  ) {
    return showDialog<Map<String, dynamic>>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => AlertDialog(
        key: const ValueKey<String>('whisper-cpp-artifact-selection'),
        title: const Text('Choose a Whisper model file'),
        content: SizedBox(
          width: 520,
          child: ListView(
            shrinkWrap: true,
            children: candidates
                .map((file) {
                  final name = file['filename'] as String;
                  final size = file['size_bytes'] as int;
                  return ListTile(
                    key: ValueKey<String>('whisper-artifact-$name'),
                    title: Text(name),
                    subtitle: Text(_humanBytes(size)),
                    onTap: () => Navigator.of(dialogContext).pop(file),
                  );
                })
                .toList(growable: false),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Cancel'),
          ),
        ],
      ),
    );
  }

  Future<void> _startHuggingFaceModelPackage(
    Map<String, dynamic> detail, {
    bool forceGatePrompt = false,
    bool keepDownloadedModels = false,
  }) async {
    final repo = detail['model_id'];
    final revision = detail['revision'];
    final packageType = detail['package_type'] == 'whisper_cpp'
        ? 'whisper_cpp'
        : detail['package_type'] == 'mlx_image'
        ? 'mlx_image'
        : detail['package_type'] == 'gguf'
        ? 'gguf'
        : 'model_package';
    final rawFiles = packageType == 'whisper_cpp'
        ? detail['whisper_cpp_files']
        : detail['model_files'];
    if (repo is! String ||
        revision is! String ||
        rawFiles is! List ||
        !RegExp(r'^[0-9a-f]{40}$').hasMatch(revision)) {
      setState(
        () =>
            _catalogError = 'Pinned revision or package file list is invalid.',
      );
      return;
    }

    var selectedRawFiles = rawFiles;
    if (packageType == 'whisper_cpp') {
      final candidates = rawFiles
          .whereType<Map>()
          .where((file) => file['downloadable'] == true)
          .map((file) => Map<String, dynamic>.from(file))
          .toList(growable: false);
      if (candidates.isEmpty) {
        setState(
          () => _catalogError =
              'The official Whisper repository has no root-level GGML artifact with a verified digest and size.',
        );
        return;
      }
      final selected = await _chooseWhisperCppArtifact(candidates);
      if (selected == null || !mounted) return;
      selectedRawFiles = [selected];
    }

    final files = <Map<String, dynamic>>[];
    for (final raw in selectedRawFiles) {
      if (raw is! Map) continue;
      final file = Map<String, dynamic>.from(raw);
      final hasSha256 = file['sha256'] is String;
      final hasGitSha1 = file['git_sha1'] is String;
      if (file['downloadable'] == true &&
          file['filename'] is String &&
          (hasSha256 || hasGitSha1) &&
          file['size_bytes'] is int &&
          (file['size_bytes'] as int) > 0) {
        files.add({
          'filename': file['filename'],
          if (hasSha256) 'expected_sha256': file['sha256'],
          if (hasGitSha1) 'expected_git_sha1': file['git_sha1'],
          'size_bytes': file['size_bytes'],
        });
      }
    }
    final downloadableCount = selectedRawFiles
        .where((value) => value is Map && value['downloadable'] == true)
        .length;
    if (files.isEmpty ||
        files.length != selectedRawFiles.length ||
        files.length != downloadableCount) {
      setState(
        () => _catalogError =
            'All downloadable model files must include a verified source digest and known size.',
      );
      return;
    }

    final gateKey = '$repo@$revision';
    if (ModelCatalogPresentation.requiresHuggingFaceGateReview(detail) &&
        (forceGatePrompt || !_acceptedHuggingFaceGates.contains(gateKey))) {
      final shouldCheckAccess = await _showHuggingFaceGateDialog(detail);
      if (shouldCheckAccess != true || !mounted) return;
      _acceptedHuggingFaceGates.add(gateKey);
    }
    if (_packageStartingModels.contains(repo)) return;
    setState(() {
      _packageStartingModels.add(repo);
      _catalogError = null;
      _pendingHuggingFaceGateDetail = null;
    });
    try {
      final task =
          await NativeInferenceService.startHuggingFaceModelPackageTask(
            repoId: repo,
            revision: revision,
            files: files,
            packageType: packageType,
          );
      if (!mounted) return;
      setState(() => _packageTasksByModel[repo] = task);
      await _pollHuggingFaceModelPackage(
        repo,
        task,
        detail: detail,
        keepDownloadedModels: keepDownloadedModels,
      );
    } catch (exception) {
      final rawError = exception.toString();
      final code = RegExp(
        r'HUGGING_FACE_[A-Z_]+',
      ).firstMatch(rawError)?.group(0);
      if (mounted) {
        setState(() {
          if (code == 'HUGGING_FACE_AUTHENTICATION_REQUIRED') {
            _pendingHuggingFacePackageAuth = Map<String, dynamic>.from(detail);
          } else if (code == 'HUGGING_FACE_ACCESS_DENIED') {
            _pendingHuggingFaceGateDetail = Map<String, dynamic>.from(detail);
          }
          final message = code == null
              ? rawError
              : _huggingFaceDownloadErrorMessage(code);
          if (keepDownloadedModels) {
            _localModelImportError = message;
          } else {
            _catalogError = message;
          }
        });
      }
    } finally {
      if (mounted) setState(() => _packageStartingModels.remove(repo));
    }
  }

  /// Some files a video model needs live in another repository.
  Future<void> _downloadMissingVideoComponents(String repo) async {
    if (!RegExp(r'wan[-_ ]?2[._]2.*ti2v', caseSensitive: false)
        .hasMatch(repo)) {
      return;
    }
    try {
      final state = await NativeInferenceService.videoComponents('GET');
      if (!mounted || (state['missing'] as List? ?? const []).isEmpty) return;
      await showDialog<bool>(
        context: context,
        barrierDismissible: false,
        builder: (_) => const VideoComponentsDialog(),
      );
    } catch (error) {
      if (mounted) {
        setState(
          () => _catalogError = 'Could not check required video files: $error',
        );
      }
    }
  }

  Future<void> _pollHuggingFaceModelPackage(
    String repo,
    Map<String, dynamic> initial, {
    required Map<String, dynamic> detail,
    bool keepDownloadedModels = false,
  }) async {
    var task = initial;
    while (mounted &&
        const {'queued', 'running', 'cancelling'}.contains(task['status'])) {
      setState(() => _packageTasksByModel[repo] = task);
      await Future<void>.delayed(const Duration(milliseconds: 750));
      if (!mounted) return;
      try {
        final taskId = task['task_id'];
        if (taskId is! String || taskId.isEmpty) {
          throw const FormatException(
            'Package task response omitted its task id.',
          );
        }
        task = await NativeInferenceService.getHuggingFaceModelPackageTask(
          taskId: taskId,
        );
      } catch (exception) {
        if (mounted) {
          setState(
            () => _catalogError =
                'Could not refresh package download status. Last known progress is retained: $exception',
          );
        }
        return;
      }
    }
    if (!mounted) return;
    setState(() => _packageTasksByModel[repo] = task);
    if (task['status'] == 'completed') {
      if (detail['package_type'] == 'whisper_cpp') {
        await _refreshManagedWhisperModels();
        return;
      }
      final previousModelIds = _managedModels
          .map((model) => model['model_id'])
          .whereType<String>()
          .toSet();
      if (detail['package_type'] == 'mlx_image') {
        await _refreshImageGenerationModels();
      } else {
        await _refreshManagedModels();
      }
      if (keepDownloadedModels) {
        if (mounted) {
          setState(() {
            _localModelImportError = null;
            _localModelImportMessage =
                'Complete download finished. All pinned repository files were verified.';
            _selectedNavigationIndex = 4;
          });
        }
        return;
      }
      await _downloadMissingVideoComponents(repo);
      if (mounted) {
        final downloadedModels = detail['package_type'] == 'mlx_image'
            ? const <Map<String, dynamic>>[]
            : _managedModels
                  .where(
                    (model) =>
                        model['model_id'] is String &&
                        !previousModelIds.contains(model['model_id']),
                  )
                  .toList(growable: false);
        final requestedModelId = detail['model_id'];
        final handoffModelId =
            requestedModelId is String &&
                _managedModels.any(
                  (model) => model['model_id'] == requestedModelId,
                )
            ? requestedModelId
            : downloadedModels.length == 1
            ? downloadedModels.single['model_id'] as String
            : null;
        final handoffModel = handoffModelId == null
            ? null
            : _managedModels.cast<Map<String, dynamic>?>().firstWhere(
                (model) => model?['model_id'] == handoffModelId,
                orElse: () => null,
              );
        final source = handoffModel?['source'] is Map
            ? Map<String, dynamic>.from(handoffModel!['source'] as Map)
            : <String, dynamic>{};
        final sourceKind = source['kind'];
        final sourceModelId = source['model_id'];
        final sourceRevision = source['revision'];
        final sourceArtifactId = source['artifact_id'];
        final hasCanonicalHuggingFaceIdentity =
            sourceKind == 'hugging_face' &&
            sourceModelId is String &&
            sourceRevision is String;
        setState(() {
          _runtimeHandoffModelId = handoffModelId;
          _runtimeHandoffSourceKind = hasCanonicalHuggingFaceIdentity
              ? 'hugging_face'
              : null;
          _runtimeHandoffSourceModelId = hasCanonicalHuggingFaceIdentity
              ? sourceModelId
              : null;
          _runtimeHandoffRevision = hasCanonicalHuggingFaceIdentity
              ? sourceRevision
              : null;
          _runtimeHandoffArtifactId =
              hasCanonicalHuggingFaceIdentity && sourceArtifactId is String
              ? sourceArtifactId
              : null;
          final pipelineTag = detail['pipeline_tag'];
          _runtimeHandoffTask =
              pipelineTag is String && pipelineTag.trim().isNotEmpty
              ? pipelineTag.trim().toLowerCase()
              : null;
          _runtimeCompatibility = null;
          _runtimeConsentReviewModelId = null;
          _runtimeConsentReviewTask = null;
          _runtimeConsentCandidates = const [];
          _selectedNavigationIndex = 0;
          _catalogError =
              'Package downloaded and source digests verified. Checking model requirements against the signed Runtime catalog.';
        });
        if (_runtimeHandoffModelId != null) {
          await _checkRuntimeCompatibility();
        } else if (mounted) {
          setState(
            () => _runtimeConsentError =
                'The source did not publish a reliable task identifier. Runtime selection is withheld; compatibility discovery remains unavailable until reliable task metadata is available.',
          );
        }
      }
    } else if (task['status'] == 'cancelled') {
      setState(() {
        final message =
            'Download stopped. Partial data was retained; use Complete Download to resume.';
        if (keepDownloadedModels) {
          _localModelImportError = message;
        } else {
          _catalogError = message;
        }
      });
    } else if (task['status'] == 'failed') {
      final code = task['error_code']?.toString() ?? 'unknown';
      setState(() {
        if (code.toUpperCase() == 'HUGGING_FACE_ACCESS_DENIED') {
          _pendingHuggingFaceGateDetail = Map<String, dynamic>.from(detail);
        }
        final message =
            '${_huggingFaceDownloadErrorMessage(code)} Complete Download retries the package; retained partial bytes are reused when safe.';
        if (keepDownloadedModels) {
          _localModelImportError = message;
        } else {
          _catalogError = message;
        }
      });
    }
  }

  Future<bool?> _showHuggingFaceGateDialog(Map<String, dynamic> detail) async {
    final repo = detail['model_id'];
    if (repo is! String ||
        !RegExp(
          r'^[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$',
        ).hasMatch(repo)) {
      setState(
        () => _catalogError =
            'The Hugging Face repository identifier is invalid.',
      );
      return false;
    }
    final license = detail['license_id'] is String
        ? detail['license_id'] as String
        : 'Not specified by the repository';
    final uri = Uri.https('huggingface.co', '/$repo');

    // Use the system browser so the gated review shares the browser profile
    // used by the preceding OAuth sign-in. Never inject the OAuth bearer token
    // into a browser page or attempt to manufacture a web session from it.
    final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!opened) {
      if (mounted) {
        setState(() {
          _catalogError =
              'Could not open the Hugging Face model page in the system browser.';
        });
      }
      return false;
    }

    if (!mounted) return false;
    return showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => AlertDialog(
        key: const ValueKey<String>('hf-gated-model-access-dialog'),
        title: const Text('Complete Hugging Face model access'),
        content: SizedBox(
          width: 520,
          child: Text(
            'The repository $repo is gated. Licence: $license. '
            'The model page has been opened in your system browser. '
            'Complete sign-in and the licence/access step there using the same Hugging Face account and browser profile you used to connect MYAGENT. '
            'Return here and choose “Check access & continue”. '
            'This check uses the credential securely stored by MYAGENT; it does not accept terms or grant access. '
            'A submitted manual request may need approval from the repository author.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          OutlinedButton.icon(
            onPressed: () async {
              final reopened = await launchUrl(
                uri,
                mode: LaunchMode.externalApplication,
              );
              if (!reopened && mounted) {
                setState(() {
                  _catalogError =
                      'Could not reopen the Hugging Face model page.';
                });
              }
            },
            icon: const Icon(Icons.open_in_browser),
            label: const Text('Open model page again'),
          ),
          FilledButton(
            key: const ValueKey<String>('hf-gated-check-access'),
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Check access & continue'),
          ),
        ],
      ),
    );
  }

  String _huggingFaceDownloadErrorMessage(String code) {
    switch (code.toUpperCase()) {
      case 'HUGGING_FACE_AUTHENTICATION_REQUIRED':
        return 'This model requires Hugging Face sign-in. Connect your account; MYAGENT will resume this download automatically after browser approval.';
      case 'HUGGING_FACE_ACCESS_DENIED':
        return 'Hugging Face still has not granted access to the connected account. Sign in to the model page with that same account and complete its licence/access step, then choose “Review Hugging Face access and retry”. The retry button only checks permission; it cannot accept terms. If your access request is pending, wait for the repository owner to approve it. Existing partial download data is retained when safe.';
      case 'INSUFFICIENT_DISK_SPACE':
        return 'There is not enough free disk space. Free space and retry.';
      case 'DOWNLOAD_TIMEOUT':
        return 'The download timed out. Check your connection.';
      case 'DOWNLOAD_NETWORK_ERROR':
        return 'The network connection was interrupted. Check your connection.';
      case 'HUGGING_FACE_RATE_LIMITED':
        return 'Hugging Face is rate-limiting requests. Wait briefly before retrying.';
      case 'HUGGING_FACE_SERVICE_UNAVAILABLE':
        return 'Hugging Face is temporarily unavailable.';
      case 'HUGGING_FACE_FILE_NOT_FOUND':
        return 'The selected file is not present at this Hugging Face revision.';
      case 'HUGGING_FACE_HTTP_ERROR':
        return 'Hugging Face rejected the request. Check the repository, revision and access permissions.';
      case 'MODEL_DOWNLOAD_INTERNAL_ERROR':
        return 'The download stopped because of an unexpected internal error. Retry and report the error code if it repeats.';
      case 'STORAGE_PERMISSION_DENIED':
        return 'MYAGENT cannot write to the model folder. Check folder permissions.';
      case 'STORAGE_IO_ERROR':
        return 'A local storage error interrupted the download. Check the disk.';
      default:
        return 'Hugging Face download failed ($code).';
    }
  }

  Future<void> _stopHuggingFaceModelPackage(String repo) async {
    final task = _packageTasksByModel[repo];
    final id = task?['task_id'];
    if (id is! String || _packageStoppingModels.contains(repo)) return;
    setState(() => _packageStoppingModels.add(repo));
    try {
      final stopped =
          await NativeInferenceService.cancelHuggingFaceModelPackageTask(
            taskId: id,
          );
      if (mounted) setState(() => _packageTasksByModel[repo] = stopped);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _packageStoppingModels.remove(repo));
    }
  }
}

/// Model-specific abstract artwork for catalogs that publish no thumbnail.
class _CyberpunkModelArtworkPainter extends CustomPainter {
  const _CyberpunkModelArtworkPainter({
    required this.background,
    required this.seed,
  });

  final Color background;
  final int seed;

  @override
  void paint(Canvas canvas, Size size) {
    final bounds = Offset.zero & size;
    final hue = seed.abs() % 3;
    final primary = [
      const Color(0xFF00D9FF),
      const Color(0xFF9B5CFF),
      const Color(0xFF00E6B8),
    ][hue];
    final secondary = [
      const Color(0xFFB34CFF),
      const Color(0xFFFF3D9A),
      const Color(0xFF397BFF),
    ][hue];
    final base = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [Color(0xFF081326), Color(0xFF10102B), Color(0xFF070D1A)],
      ).createShader(bounds);
    canvas.drawRect(bounds, base);

    final center = Offset(size.width * 0.52, size.height * 0.48);
    final radius = size.height * 0.29;
    final glow = Paint()
      ..shader = RadialGradient(
        colors: [
          primary.withValues(alpha: 0.34),
          secondary.withValues(alpha: 0.12),
          Colors.transparent,
        ],
      ).createShader(Rect.fromCircle(center: center, radius: radius * 2.4));
    canvas.drawCircle(center, radius * 2.4, glow);

    final ring = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..color = primary.withValues(alpha: 0.85);
    canvas.drawCircle(center, radius, ring);
    ring.color = secondary.withValues(alpha: 0.8);
    ring.strokeWidth = 1;
    canvas.drawCircle(center, radius * 1.23, ring);
    ring.color = primary.withValues(alpha: 0.34);
    canvas.drawCircle(center, radius * 1.48, ring);

    final core = Paint()
      ..shader = RadialGradient(
        colors: [
          Colors.white.withValues(alpha: 0.95),
          primary,
          secondary.withValues(alpha: 0.35),
        ],
      ).createShader(Rect.fromCircle(center: center, radius: radius * 0.68));
    canvas.drawCircle(center, radius * 0.68, core);

    final circuit = Paint()
      ..color = primary.withValues(alpha: 0.72)
      ..strokeWidth = 1
      ..style = PaintingStyle.stroke;
    for (var i = 0; i < 6; i++) {
      final y = size.height * (0.16 + i * 0.13);
      final left = Path()
        ..moveTo(0, y)
        ..lineTo(size.width * 0.16, y)
        ..lineTo(size.width * 0.23, y + (i.isEven ? 9 : -9))
        ..lineTo(size.width * 0.32, y + (i.isEven ? 9 : -9));
      canvas.drawPath(left, circuit);
      final right = Path()
        ..moveTo(size.width, y + 7)
        ..lineTo(size.width * 0.84, y + 7)
        ..lineTo(size.width * 0.77, y - 2)
        ..lineTo(size.width * 0.68, y - 2);
      canvas.drawPath(right, circuit);
    }

    final nodePaint = Paint()..color = secondary.withValues(alpha: 0.95);
    for (var i = 0; i < 10; i++) {
      final x = size.width * ((i * 37 % 91 + 4) / 100);
      final y = size.height * ((i * 23 % 83 + 8) / 100);
      canvas.drawCircle(Offset(x, y), i.isEven ? 2.2 : 1.4, nodePaint);
    }

    final scan = Paint()..color = Colors.white.withValues(alpha: 0.035);
    for (var y = 0.0; y < size.height; y += 5) {
      canvas.drawRect(Rect.fromLTWH(0, y, size.width, 1), scan);
    }

    final label = TextPainter(
      text: TextSpan(
        text: 'AI  /  NEURAL CORE',
        style: TextStyle(
          color: Colors.white.withValues(alpha: 0.78),
          fontSize: 8,
          fontWeight: FontWeight.w700,
          letterSpacing: 2.1,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    label.paint(canvas, Offset(12, size.height - label.height - 9));
  }

  @override
  bool shouldRepaint(covariant _CyberpunkModelArtworkPainter oldDelegate) =>
      oldDelegate.background != background || oldDelegate.seed != seed;
}
).hasMatch(revision)) {
      return null;
    }
    final busy = _packageCompletingModels.contains(repoId);
    return OutlinedButton.icon(
      key: ValueKey<String>('complete-model-download-$repoId-$revision'),
      onPressed: busy ? null : () => _completeHuggingFaceModelPackage(model),
      style: OutlinedButton.styleFrom(
        visualDensity: VisualDensity.compact,
        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
      ),
      icon: busy
          ? const SizedBox(
              width: 12,
              height: 12,
              child: CircularProgressIndicator(strokeWidth: 1.5),
            )
          : const Icon(Icons.download_for_offline_outlined, size: 13),
      label: Text(busy ? 'Completing…' : 'Complete Download'),
    );
  }

  Future<void> _completeHuggingFaceModelPackage(
    Map<String, dynamic> model,
  ) async {
    final source = model['source'] is Map
        ? Map<String, dynamic>.from(model['source'] as Map)
        : const <String, dynamic>{};
    final repoId = source['model_id'];
    final revision = source['revision'];
    if (source['kind'] != 'hugging_face' ||
        repoId is! String ||
        revision is! String ||
        !RegExp(r'^[0-9a-f]{40}
    final modelReady = _managedStorage?['model_root_ready'] == true;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            IconButton(
              key: const ValueKey<String>('refresh-downloaded-model-inventory'),
              tooltip: 'Refresh downloaded models',
              onPressed: () async {
                await Future.wait([
                  _refreshManagedModels(),
                  _refreshLocalOllamaModels(),
                  _refreshManagedLocalPackages(),
                  _refreshImageGenerationModels(),
                ]);
              },
              icon: const Icon(Icons.refresh_rounded),
            ),
            const Spacer(),
            FilledButton.icon(
              key: const ValueKey<String>(
                'native-inference-import-local-model',
              ),
              onPressed:
                  _importingLocalModel || !modelReady || !Platform.isMacOS
                  ? null
                  : _importLocalModel,
              icon: _importingLocalModel
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.file_open_outlined, size: 18),
              label: Text(
                _importingLocalModel
                    ? 'Importing model…'
                    : 'Load model from this computer',
              ),
            ),
          ],
        ),
        if (!Platform.isMacOS)
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: Text(
              'Local file and folder import is currently supported on macOS only.',
              style: TextStyle(color: MyAgentTokens.textSecondary),
            ),
          ),
        const SizedBox(height: 12),
        if (_localModelImportError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _localModelImportError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_localModelImportMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _localModelImportMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        if (_imageGenerationError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _imageGenerationError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_imageGenerationMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _imageGenerationMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        if (_ollamaPullMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              _ollamaPullMessage!,
              style: const TextStyle(
                color: MyAgentTokens.success,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        if (_ollamaPullError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              _ollamaPullError!,
              style: const TextStyle(
                color: MyAgentTokens.danger,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        _modelCardsGrid(
          glassy: true,
          actionsInHeader: true,
          models: _downloadedModelCards,
          page: _downloadedModelsPage,
          onPageChanged: (page) => setState(() => _downloadedModelsPage = page),
          completionActionBuilder: _downloadedModelCompletionAction,
          emptyMessage:
              'No local or downloaded models yet. Load a model from this computer or choose a verified artifact in Discovery Models.',
          actionBuilder: (model) {
            final artifactType = model['artifact_type'];
            final sourceKind = model['source_kind'];
            final modelId = model['model_id']?.toString() ?? '';

            if (artifactType == 'mlx_image') {
              final repoId = model['repo_id']?.toString() ?? '';
              final revision = model['revision']?.toString() ?? '';
              final key = '$repoId@$revision';
              final activation = _imageGenerationActivations[key];
              final activating = _imageGenerationActivating.contains(key);
              return OutlinedButton(
                key: ValueKey<String>('image-model-activate-$key'),
                onPressed: activating || repoId.isEmpty || revision.isEmpty
                    ? null
                    : () => _activateImageGenerationModel(repoId, revision),
                child: activating
                    ? const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(activation == null ? 'Prepare' : 'Re-prepare'),
              );
            }

            if (artifactType == 'mmproj') {
              return const Text(
                'Not a standalone model',
                style: TextStyle(
                  fontSize: 10,
                  color: MyAgentTokens.textSecondary,
                ),
              );
            }

            final declaredRuntimeId = _runtimeIdForDownloadedModel(model);
            Map<String, dynamic>? installedRuntime;
            if (declaredRuntimeId != null) {
              for (final runtime in _installedRuntimeCandidates) {
                if (runtime['runtime_id'] == declaredRuntimeId) {
                  installedRuntime = runtime;
                  break;
                }
              }
            }

            if (sourceKind == 'ollama' || sourceKind == 'Ollama installed') {
              return _installedRuntimeBadge(
                label: 'Ollama',
                tooltip: 'Ollama runtime detected for this model',
              );
            }

            if (installedRuntime != null) {
              final runtimeId = installedRuntime['runtime_id'] as String;
              final version = installedRuntime['version']?.toString();
              final shortName = runtimeId == 'llama.cpp-cli'
                  ? 'llama.cpp'
                  : runtimeId;
              return _installedRuntimeBadge(
                label: shortName,
                tooltip: version == null || version.isEmpty
                    ? runtimeId
                    : '$runtimeId · $version',
              );
            }

            return TextButton.icon(
              key: ValueKey<String>('install-inference-engine-$modelId'),
              onPressed: modelId.isEmpty
                  ? null
                  : () async {
                      var runtimeId = _runtimeIdForDownloadedModel(model);
                      if (runtimeId == null && _runtimeEngineCatalog.isEmpty) {
                        await _loadRuntimeEngineCatalog();
                        runtimeId = _runtimeIdForDownloadedModel(model);
                      }
                      if (!mounted) return;
                      if (runtimeId == null) {
                        await _openModelRuntimeDiscovery(model);
                      } else {
                        _focusRuntimeEngine(runtimeId);
                      }
                    },
              style: TextButton.styleFrom(
                visualDensity: VisualDensity.compact,
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
              icon: const Icon(Icons.download_rounded, size: 13),
              label: const Text('Install engine'),
            );
          },
        ),
      ],
    );
  }

  Widget _onlineModelCatalogSection() {
    final detail = _onlineModelDetail;
    final sourceModels = _showDeviceMatchOnly
        ? _recommendedModels
              .map((model) {
                final artifact = model['recommended_artifact'] is Map
                    ? Map<String, dynamic>.from(
                        model['recommended_artifact'] as Map,
                      )
                    : const <String, dynamic>{};
                return <String, dynamic>{
                  ...model,
                  'size_bytes': artifact['size_bytes'],
                  'description': model['description'] is String
                      ? model['description']
                      : 'Recommendation is advisory; resource estimates are not a guarantee of successful execution.',
                  'compatibility_status':
                      model['compatibility_status'] ?? 'unknown',
                  if (model['compatibility'] is Map)
                    'compatibility': model['compatibility'],
                };
              })
              .toList(growable: false)
        : _onlineModels;
    final displayedModels = ModelCatalogPresentation.filterAndSortModels(
      sourceModels,
      taskLabel: _selectedTaskSpecialty,
      sortBy: _discoverySort,
    );
    final packageType = detail?['package_type'] == 'whisper_cpp'
        ? 'whisper_cpp'
        : detail?['package_type'] == 'mlx_image'
        ? 'mlx_image'
        : detail?['package_type'] == 'gguf'
        ? 'gguf'
        : 'model_package';
    final filesKey = packageType == 'whisper_cpp'
        ? 'whisper_cpp_files'
        : 'model_files';
    final files = detail?[filesKey] is List
        ? (detail![filesKey] as List)
              .whereType<Map>()
              .map((raw) => Map<String, dynamic>.from(raw))
              .toList()
        : const <Map<String, dynamic>>[];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 2),
        if (_catalogSource == 'hugging_face' &&
            _huggingFaceCredentialError != null) ...[
          Text(
            _huggingFaceCredentialError!,
            style: const TextStyle(color: MyAgentTokens.danger),
          ),
          const SizedBox(height: 8),
        ],
        LayoutBuilder(
          builder: (context, constraints) => Row(
            children: [
              SizedBox(
                width: constraints.maxWidth * 0.25,
                height: 52,
                child: TextField(
                  controller: _catalogQueryController,
                  enabled: !_searchingOnlineModels,
                  textAlignVertical: TextAlignVertical.center,
                  decoration: const InputDecoration(
                    hintText: 'Search models…',
                    isDense: true,
                    contentPadding: EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 14,
                    ),
                  ),
                  onSubmitted: (_) => _runCatalogSearch(),
                ),
              ),
              const SizedBox(width: 8),
              Tooltip(
                message: 'Search catalog',
                child: SizedBox(
                  width: 44,
                  height: 44,
                  child: OutlinedButton(
                    onPressed: _searchingOnlineModels || _loadingRecommendations
                        ? null
                        : _runCatalogSearch,
                    style: OutlinedButton.styleFrom(
                      padding: EdgeInsets.zero,
                      minimumSize: const Size(44, 44),
                    ),
                    child: const Icon(Icons.search, size: 20),
                  ),
                ),
              ),
              const SizedBox(width: 6),
              PopupMenuButton<String>(
                tooltip: 'Filter and sort models',
                onSelected: _searchingOnlineModels || _loadingRecommendations
                    ? null
                    : _selectDiscoveryFilter,
                itemBuilder: (context) => <PopupMenuEntry<String>>[
                  const PopupMenuItem<String>(
                    value: 'all',
                    child: Text('All models'),
                  ),
                  const PopupMenuDivider(),
                  const PopupMenuItem<String>(
                    value: 'device_match',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.auto_awesome_outlined),
                      title: Text('Device match'),
                    ),
                  ),
                  const PopupMenuItem<String>(
                    value: 'popular',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.trending_up),
                      title: Text('Popular'),
                    ),
                  ),
                  const PopupMenuItem<String>(
                    value: 'most_downloaded',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.download_outlined),
                      title: Text('Most downloaded'),
                    ),
                  ),
                  const PopupMenuDivider(),
                  const PopupMenuItem<String>(
                    enabled: false,
                    child: Text('MODEL SPECIALTY'),
                  ),
                  ..._discoveryTaskSpecialties.map(
                    (specialty) => PopupMenuItem<String>(
                      value: 'task:$specialty',
                      child: Text(specialty),
                    ),
                  ),
                ],
                child: Container(
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(
                    color:
                        (_showDeviceMatchOnly ||
                            _discoverySort != 'default' ||
                            _selectedTaskSpecialty != null)
                        ? MyAgentTokens.surfaceInset
                        : null,
                    border: Border.all(
                      color:
                          (_showDeviceMatchOnly ||
                              _discoverySort != 'default' ||
                              _selectedTaskSpecialty != null)
                          ? MyAgentTokens.primary
                          : MyAgentTokens.glassBorder,
                    ),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: _loadingRecommendations
                      ? const Padding(
                          padding: EdgeInsets.all(12),
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Icon(
                          Icons.filter_list_rounded,
                          size: 20,
                          color:
                              (_showDeviceMatchOnly ||
                                  _discoverySort != 'default' ||
                                  _selectedTaskSpecialty != null)
                              ? MyAgentTokens.primary
                              : null,
                        ),
                ),
              ),
            ],
          ),
        ),
        if (_catalogError != null) ...[
          const SizedBox(height: 8),
          Text(
            _catalogError!,
            style: const TextStyle(color: MyAgentTokens.danger),
          ),
          if (_pendingHuggingFaceGateDetail != null) ...[
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerLeft,
              child: FilledButton.icon(
                key: const ValueKey<String>('hf-gated-model-review-retry'),
                onPressed:
                    _packageStartingModels.contains(
                      _pendingHuggingFaceGateDetail!['model_id'],
                    )
                    ? null
                    : () => _startHuggingFaceModelPackage(
                        _pendingHuggingFaceGateDetail!,
                        forceGatePrompt: true,
                      ),
                icon: const Icon(Icons.policy_outlined, size: 17),
                label: const Text('Review Hugging Face access and retry'),
              ),
            ),
          ],
        ],
        ...[
          const Divider(height: 24),
          if (_showDeviceMatchOnly && _loadingRecommendations)
            const LinearProgressIndicator(),
          if (_showDeviceMatchOnly)
            _modelCardsGrid(
              glassy: true,
              models: displayedModels,
              page: _recommendationsPage,
              onPageChanged: (page) =>
                  setState(() => _recommendationsPage = page),
              emptyMessage: 'No recommended models match this search.',
              actionBuilder: (model) {
                final modelId = model['model_id']?.toString() ?? '';
                return IconButton(
                  tooltip: 'View details',
                  onPressed: modelId.isEmpty
                      ? null
                      : () => _showOnlineModelDetail(modelId),
                  icon: const Icon(Icons.info_outline),
                );
              },
            )
          else
            LayoutBuilder(
              builder: (context, constraints) {
                final columns = constraints.maxWidth >= 790
                    ? 4
                    : constraints.maxWidth >= 500
                    ? 2
                    : 1;
                final rows = (8 / columns).ceil();
                final resultsHeight = rows * 286.0 + (rows - 1) * 20.0;
                return SizedBox(
                  height: resultsHeight,
                  child: _modelCardsGrid(
                    glassy: true,
                    models: displayedModels,
                    page: 0,
                    onPageChanged: (_) {},
                    emptyMessage:
                        'No discovery results. Search the selected library.',
                    actionBuilder: (model) {
                      final modelId = model['model_id']?.toString() ?? '';
                      return Wrap(
                        alignment: WrapAlignment.end,
                        spacing: 4,
                        children: [
                          if (_catalogSource == 'hugging_face') ...[
                            IconButton(
                              tooltip: 'View model files and details',
                              onPressed: modelId.isEmpty
                                  ? null
                                  : () => _showOnlineModelDetail(modelId),
                              icon: const Icon(Icons.info_outline, size: 19),
                            ),
                            _huggingFaceCardDownloadAction(modelId),
                          ] else
                            IconButton(
                              tooltip: _pullingOllamaModel
                                  ? 'Downloading model'
                                  : 'Download model',
                              onPressed: _pullingOllamaModel || modelId.isEmpty
                                  ? null
                                  : () => _pullOllamaModel(
                                      modelOverride: modelId,
                                    ),
                              icon: _pullingOllamaModel
                                  ? const SizedBox(
                                      width: 18,
                                      height: 18,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                      ),
                                    )
                                  : const Icon(
                                      Icons.download_rounded,
                                      size: 19,
                                    ),
                            ),
                        ],
                      );
                    },
                  ),
                );
              },
            ),
          if (_pullingOllamaModel ||
              _ollamaPullError != null ||
              _ollamaPullMessage != null) ...[
            const SizedBox(height: 12),
            if (_pullingOllamaModel)
              const Row(
                children: [
                  SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  ),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Downloading through the local Ollama service. Large models may take several minutes.',
                    ),
                  ),
                ],
              ),
            if (_ollamaPullMessage != null)
              Text(
                _ollamaPullMessage!,
                style: const TextStyle(
                  color: MyAgentTokens.success,
                  fontWeight: FontWeight.w600,
                ),
              ),
            if (_ollamaPullError != null)
              Text(
                _ollamaPullError!,
                style: const TextStyle(
                  color: MyAgentTokens.danger,
                  fontWeight: FontWeight.w600,
                ),
              ),
          ],
          if (!_showDeviceMatchOnly) ...[
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                IconButton(
                  tooltip: 'Previous page',
                  onPressed: _searchingOnlineModels || _discoveryModelsPage == 0
                      ? null
                      : () =>
                            _searchOnlineModels(page: _discoveryModelsPage - 1),
                  icon: const Icon(Icons.chevron_left),
                ),
                const SizedBox(width: 16),
                Text(
                  'Page ${_discoveryModelsPage + 1}',
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(width: 16),
                IconButton(
                  tooltip: 'Next page',
                  onPressed: _searchingOnlineModels || !_discoveryHasNextPage
                      ? null
                      : () =>
                            _searchOnlineModels(page: _discoveryModelsPage + 1),
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
          ],
        ],
        if (_loadingOnlineDetailModelId != null)
          const LinearProgressIndicator(),
        if (detail != null) ...[
          const Divider(height: 24),
          Text(
            '${detail['model_id']} details',
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          _statusRow('Pinned revision', detail['revision'].toString()),
          _statusRow(
            'Access',
            detail['gated'] == true
                ? 'Gated · Hugging Face approval required'
                : 'Public',
          ),
          _statusRow(
            'License',
            detail['license_id']?.toString() ?? 'Not provided',
          ),
          _statusRow(
            'Task',
            detail['pipeline_tag']?.toString() ?? 'Not specified',
          ),
          _statusRow('Downloads', detail['downloads']?.toString() ?? 'Unknown'),
          _statusRow(
            'Source',
            detail['source_url']?.toString() ?? 'Unavailable',
          ),
          _statusRow(
            'Provenance',
            detail['provenance_url']?.toString() ?? 'Unavailable',
          ),
          if (detail['description'] is String)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Text(detail['description'] as String),
            ),
          if (files.isEmpty)
            Text(
              packageType == 'whisper_cpp'
                  ? 'No root-level GGML Whisper model files were listed for this revision.'
                  : packageType == 'mlx_image'
                  ? 'No supported MLX image model files were listed for this revision.'
                  : packageType == 'gguf'
                  ? 'No GGUF files were listed for this revision.'
                  : 'No downloadable model package files with verified source digests were listed for this revision.',
            ),
          if (packageType == 'mlx_image' &&
              files.any((file) => file['downloadable'] != true))
            const Text(
              'Some supported files lack a verified digest or size. The complete package cannot be downloaded safely.',
              style: TextStyle(color: MyAgentTokens.warning),
            ),
          if ((packageType == 'mlx_image' &&
                  detail['image_files_truncated'] == true) ||
              (packageType == 'model_package' &&
                  detail['model_files_truncated'] == true))
            const Text(
              'This repository has more than 256 supported files. It cannot be downloaded as one package.',
              style: TextStyle(color: MyAgentTokens.warning),
            ),
          Builder(
            builder: (context) {
              final repo = detail['model_id']?.toString() ?? '';
              final task = _packageTasksByModel[repo];
              final active =
                  task != null &&
                  const {
                    'queued',
                    'running',
                    'cancelling',
                  }.contains(task['status']);
              final progress = task?['progress_percent'] is num
                  ? (task!['progress_percent'] as num).toDouble()
                  : null;
              final received = task?['bytes_received'] is int
                  ? task!['bytes_received'] as int
                  : 0;
              final total = task?['total_bytes'] is int
                  ? task!['total_bytes'] as int
                  : null;
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    '${files.where((f) => f['downloadable'] == true).length} ${packageType == 'mlx_image'
                        ? 'MLX model files'
                        : packageType == 'gguf'
                        ? 'GGUF files'
                        : 'model package files'} · one click downloads the complete pinned set',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  ...files.map(
                    (file) => ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(file['filename'].toString()),
                      subtitle: Text(
                        'Size: ${_humanBytes(file['size_bytes'])} · Digest: ${file['sha256']?.toString() ?? file['git_sha1']?.toString() ?? 'not provided'}',
                      ),
                      trailing: const Icon(
                        Icons.verified_user_outlined,
                        size: 18,
                      ),
                    ),
                  ),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: active
                        ? Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              SizedBox(
                                width: 52,
                                height: 52,
                                child: Stack(
                                  alignment: Alignment.center,
                                  children: [
                                    CircularProgressIndicator(
                                      value: progress == null
                                          ? null
                                          : (progress / 100).clamp(0.0, 1.0),
                                      strokeWidth: 3,
                                    ),
                                    Tooltip(
                                      message: progress == null
                                          ? 'Stop download · progress unavailable'
                                          : 'Stop download · ${progress.toStringAsFixed(0)}%',
                                      child: IconButton(
                                        tooltip: null,
                                        onPressed:
                                            _packageStoppingModels.contains(
                                              repo,
                                            )
                                            ? null
                                            : () =>
                                                  _stopHuggingFaceModelPackage(
                                                    repo,
                                                  ),
                                        icon: const Icon(
                                          Icons.stop_circle_outlined,
                                          size: 22,
                                        ),
                                        padding: EdgeInsets.zero,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 10),
                              Text(
                                progress == null
                                    ? 'Downloading · ${_humanBytes(received)}'
                                    : 'Downloading ${progress.toStringAsFixed(0)}% · ${_humanBytes(received)} / ${_humanBytes(total)}',
                              ),
                            ],
                          )
                        : FilledButton.icon(
                            onPressed:
                                repo.isEmpty ||
                                    _packageStartingModels.contains(repo) ||
                                    _managedStorage?['model_root_ready'] !=
                                        true ||
                                    files.isEmpty ||
                                    files.length > 256 ||
                                    (packageType == 'mlx_image' &&
                                        detail['image_files_truncated'] ==
                                            true) ||
                                    (packageType == 'model_package' &&
                                        detail['model_files_truncated'] ==
                                            true) ||
                                    (packageType == 'whisper_cpp'
                                        ? !files.any(
                                            (file) =>
                                                file['downloadable'] == true,
                                          )
                                        : files.any(
                                            (file) =>
                                                file['downloadable'] != true,
                                          ))
                                ? null
                                : () => _startHuggingFaceModelPackage(detail),
                            icon: _packageStartingModels.contains(repo)
                                ? const SizedBox(
                                    width: 16,
                                    height: 16,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                    ),
                                  )
                                : const Icon(Icons.download_outlined),
                            label: Text(
                              task?['status'] == 'completed'
                                  ? 'Downloaded'
                                  : const {
                                      'cancelled',
                                      'interrupted',
                                      'failed',
                                    }.contains(task?['status'])
                                  ? 'Resume'
                                  : packageType == 'whisper_cpp'
                                  ? 'Choose Whisper model file'
                                  : 'Download all',
                            ),
                          ),
                  ),
                ],
              );
            },
          ),
          const Text(
            'Resource estimates are advisory. Actual memory use depends on quantization, context length and runtime overhead.',
            style: TextStyle(color: MyAgentTokens.textSecondary),
          ),
        ],
      ],
    );
  }

  Widget _huggingFaceDownloadSection() {
    final review = _reviewedArtifact;
    final reviewComplete = review?['review_metadata_complete'] == true;
    final modelStorageReady = _managedStorage?['model_root_ready'] == true;
    return _section('Download a model artifact', [
      const Text(
        'Downloads one selected file from a pinned Hugging Face commit. After digest verification, add the downloaded GGUF through Settings → Providers → Add Local AI Providers, then select it in the main chat composer. A configured compatible llama.cpp executable is still required.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      if (!modelStorageReady) ...[
        const SizedBox(height: 8),
        const Text(
          'Set up app-managed storage above before downloading. Model downloads stay disabled until the private model directory is ready.',
          style: TextStyle(color: MyAgentTokens.warning),
        ),
      ],
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('hf-model-repo-id'),
        controller: _repoController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Repository ID',
          hintText: 'organization/model',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-revision'),
        controller: _revisionController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Immutable commit SHA',
          hintText: '40-character commit SHA',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-filename'),
        controller: _filenameController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Exact artifact filename',
          hintText: 'model.gguf',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          key: const ValueKey<String>('hf-model-review-button'),
          onPressed: _reviewingArtifact || _downloadingArtifact
              ? null
              : _reviewArtifact,
          icon: _reviewingArtifact
              ? const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Icon(Icons.fact_check_outlined),
          label: Text(
            _reviewingArtifact ? 'Reviewing source…' : 'Review source metadata',
          ),
        ),
      ),
      if (review != null) ...[
        const Divider(height: 24),
        _statusRow('Pinned repository', '${review['model_id']}'),
        _statusRow('Commit SHA', '${review['revision']}'),
        _statusRow('Filename', '${review['artifact_filename']}'),
        _statusRow(
          'Expected SHA-256',
          '${review['expected_sha256'] ?? 'Unavailable'}',
        ),
        _statusRow('License', '${review['license_id'] ?? 'Not provided'}'),
        _statusRow('Source', '${review['source_url'] ?? 'Unavailable'}'),
        _statusRow(
          'Provenance',
          '${review['provenance_url'] ?? 'Unavailable'}',
        ),
        if (reviewComplete)
          CheckboxListTile(
            key: const ValueKey<String>('hf-model-download-consent'),
            contentPadding: EdgeInsets.zero,
            value: _downloadConsent,
            onChanged: _downloadingArtifact
                ? null
                : (value) => setState(() => _downloadConsent = value == true),
            title: const Text(
              'I reviewed this exact artifact and explicitly consent to downloading it.',
            ),
            subtitle: const Text(
              'The backend rechecks the pinned source metadata and digest before saving.',
            ),
            controlAffinity: ListTileControlAffinity.leading,
          )
        else
          const Text(
            'Source review is incomplete. Download is disabled because a verified SHA-256 or required metadata is missing.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        if (_downloadingArtifact)
          Row(
            children: [
              SizedBox(
                width: 48,
                height: 48,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    CircularProgressIndicator(
                      value: _artifactDownloadProgressPercent == null
                          ? null
                          : _artifactDownloadProgressPercent! / 100,
                      strokeWidth: 3,
                    ),
                    IconButton(
                      tooltip: _cancellingArtifactDownload
                          ? 'Cancelling download'
                          : 'Stop download',
                      onPressed: _cancellingArtifactDownload
                          ? null
                          : _cancelReviewedArtifactDownload,
                      icon: const Icon(Icons.stop_circle_outlined, size: 22),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints.tightFor(
                        width: 32,
                        height: 32,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  _artifactDownloadProgressPercent == null
                      ? 'Downloading… ${_humanBytes(_artifactDownloadBytesReceived)} received'
                      : 'Downloading… $_artifactDownloadProgressPercent% '
                            '(${_humanBytes(_artifactDownloadBytesReceived)} / ${_humanBytes(_artifactDownloadTotalBytes)})',
                ),
              ),
            ],
          )
        else
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.icon(
              key: const ValueKey<String>('hf-model-download-button'),
              onPressed: modelStorageReady && reviewComplete && _downloadConsent
                  ? _downloadReviewedArtifact
                  : null,
              icon: const Icon(Icons.download_outlined),
              label: const Text('Download reviewed artifact'),
            ),
          ),
      ],
      if (_artifactMessage != null) ...[
        const SizedBox(height: 8),
        Text(
          _artifactMessage!,
          style: const TextStyle(color: MyAgentTokens.textSecondary),
        ),
      ],
      if (_artifactError != null) ...[
        const SizedBox(height: 8),
        Text(
          _artifactError!,
          style: const TextStyle(color: MyAgentTokens.danger),
        ),
      ],
    ]);
  }

  Future<void> _refreshLocalOllamaModels() async {
    if (_checkingLocalOllama) return;
    setState(() {
      _checkingLocalOllama = true;
      _localOllamaError = null;
    });
    try {
      final models = await NativeInferenceService.listLocalOllamaModels();
      if (!mounted) return;
      setState(() => _localOllamaModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _localOllamaModels = const [];
        _localOllamaError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _checkingLocalOllama = false);
    }
  }

  Future<void> _refreshManagedWhisperModels() async {
    if (!mounted || _loadingWhisperModels) return;
    setState(() {
      _loadingWhisperModels = true;
      _whisperError = null;
    });
    try {
      final models = await NativeInferenceService.listManagedWhisperModels();
      if (!mounted) return;
      final availableIds = models
          .map((model) => model['model_id'])
          .whereType<String>()
          .toSet();
      setState(() {
        _managedWhisperModels = models;
        if (_selectedWhisperModelId != null &&
            !availableIds.contains(_selectedWhisperModelId)) {
          _selectedWhisperModelId = null;
        }
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _managedWhisperModels = const [];
        _selectedWhisperModelId = null;
        _whisperError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _loadingWhisperModels = false);
    }
  }

  Future<void> _pickWhisperAudio() async {
    if (_transcribingWhisper) return;
    try {
      final picked = await FilePicker.pickFile(
        type: FileType.custom,
        allowedExtensions: const ['wav', 'mp3', 'flac', 'ogg'],
      );
      if (!mounted || picked == null) return;
      final path = picked.path;
      if (path == null || path.isEmpty) {
        setState(
          () => _whisperError =
              'The selected audio file has no readable local path.',
        );
        return;
      }
      setState(() {
        _selectedWhisperAudio = File(path);
        _whisperError = null;
        _whisperTranscript = null;
      });
    } catch (exception) {
      if (mounted) setState(() => _whisperError = exception.toString());
    }
  }

  Future<void> _transcribeWhisperAudio() async {
    final modelId = _selectedWhisperModelId;
    final audioFile = _selectedWhisperAudio;
    if (_transcribingWhisper || modelId == null || audioFile == null) return;
    setState(() {
      _transcribingWhisper = true;
      _whisperError = null;
      _whisperTranscript = null;
    });
    try {
      final result = await NativeInferenceService.transcribeManagedWhisper(
        modelId: modelId,
        audioFile: audioFile,
      );
      if (!mounted) return;
      setState(() => _whisperTranscript = result['text'] as String);
    } catch (exception) {
      if (mounted) setState(() => _whisperError = exception.toString());
    } finally {
      if (mounted) setState(() => _transcribingWhisper = false);
    }
  }

  Future<void> _refreshImageGenerationModels() async {
    if (_loadingImageGenerationModels) return;
    setState(() {
      _loadingImageGenerationModels = true;
      _imageGenerationError = null;
    });
    try {
      final response =
          await NativeInferenceService.listDownloadedImageGenerationModels();
      final rawModels = response['models'];
      if (rawModels is! List) {
        throw const FormatException('Image model inventory is malformed.');
      }
      final models = rawModels
          .whereType<Map>()
          .map((model) => Map<String, dynamic>.from(model))
          .where(
            (model) =>
                model['repo_id'] is String &&
                model['revision'] is String &&
                model['downloaded'] == true,
          )
          .toList(growable: false);
      if (!mounted) return;
      setState(() => _imageGenerationModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _imageGenerationModels = const [];
        _imageGenerationError =
            'Could not refresh image model inventory: $exception';
      });
    } finally {
      if (mounted) setState(() => _loadingImageGenerationModels = false);
    }
  }

  Future<void> _activateImageGenerationModel(
    String repoId,
    String revision,
  ) async {
    final key = '$repoId@$revision';
    if (_imageGenerationActivating.contains(key)) return;
    setState(() {
      _imageGenerationActivating.add(key);
      _imageGenerationError = null;
      _imageGenerationMessage = null;
    });
    try {
      final result = await NativeInferenceService.activateImageGenerationModel(
        repoId: repoId,
        revision: revision,
      );
      final activation = result['activation'];
      if (activation is! Map ||
          result['capability_state'] != 'declared' ||
          result['generation_enabled'] != false ||
          result['model_loaded'] != false) {
        throw const FormatException(
          'Image activation response violates the declared-capability contract.',
        );
      }
      if (!mounted) return;
      setState(() {
        _imageGenerationActivations[key] = Map<String, dynamic>.from(
          activation,
        );
        _imageGenerationMessage =
            'Model activated for this Backend session. A successful local generation is still required to verify capability.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(
        () =>
            _imageGenerationError = 'Image model activation failed: $exception',
      );
    } finally {
      if (mounted) setState(() => _imageGenerationActivating.remove(key));
    }
  }

  Future<void> _refreshManagedModels() async {
    if (_loadingModels) return;
    setState(() => _loadingModels = true);
    try {
      final inventory =
          await NativeInferenceService.listManagedModelInventory();
      if (!mounted) return;
      setState(() {
        _managedModels = inventory['models'] ?? const [];
        _managedProjectors = inventory['projectors'] ?? const [];
      });
    } catch (_) {
      // Keep the current downloaded-model inventory when refresh fails.
    } finally {
      if (mounted) setState(() => _loadingModels = false);
    }
  }

  Widget _hardwareTuningSection({required Map<String, dynamic> system}) {
    final metalSupported = system['metal_supported'] == true;
    final processorCount = Platform.numberOfProcessors.clamp(1, 64);
    final dirty = _hasUnsavedTuningChanges(metalSupported: metalSupported);
    final displayedTuning = dirty
        ? _currentTuning(metalSupported: metalSupported)
        : _savedTuning;
    final threads = ((processorCount * _hardwareBudgetPercent) / 100)
        .round()
        .clamp(1, 64);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_loadingTuning) const LinearProgressIndicator(),
        _section('Inference target', [
          _statusRow(
            'Metal support',
            metalSupported ? 'Detected by backend' : 'Not reported by backend',
            color: metalSupported
                ? MyAgentTokens.success
                : MyAgentTokens.warning,
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: _hardwareTarget,
            decoration: const InputDecoration(
              labelText: 'Inference hardware',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(
                value: 'auto',
                child: Text('Automatic (recommended)'),
              ),
              DropdownMenuItem(value: 'cpu', child: Text('CPU only')),
              DropdownMenuItem(
                value: 'gpu',
                child: Text('GPU / Metal offload layers'),
              ),
            ],
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _hardwareTarget = value ?? 'auto';
                    _tuningMessage = null;
                  }),
          ),
          if (_hardwareTarget == 'gpu' && !metalSupported)
            const Padding(
              padding: EdgeInsets.only(top: 8),
              child: Text(
                'The backend has not reported Metal support. GPU offload is not confirmed on this device.',
                style: TextStyle(color: MyAgentTokens.warning),
              ),
            ),
          if (_hardwareTarget == 'gpu') ...[
            const SizedBox(height: 10),
            Text('GPU offload layers: $_gpuLayers'),
            Slider(
              value: _gpuLayers.toDouble(),
              min: 1,
              max: 999,
              divisions: 998,
              label: _gpuLayers.toString(),
              onChanged: _loadingTuning
                  ? null
                  : (value) => setState(() {
                      _gpuLayers = value.round();
                      _tuningMessage = null;
                    }),
            ),
          ],
          const Text(
            'Engine installation is intentionally unavailable in this build. This panel configures the existing bundled llama.cpp runtime; it does not install drivers or third-party engines.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
        ]),
        _section('Resource budget', [
          Text(
            'CPU thread budget: $_hardwareBudgetPercent% · $threads of $processorCount logical processors',
          ),
          Slider(
            value: _hardwareBudgetPercent.toDouble(),
            min: 10,
            max: 100,
            divisions: 18,
            label: '$_hardwareBudgetPercent%',
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _hardwareBudgetPercent = value.round();
                    _tuningMessage = null;
                  }),
          ),
          const Text(
            'Approximate thread allocation, not an operating-system CPU quota. GPU memory and total system load can still limit performance.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
          const SizedBox(height: 10),
          Text('Context window: $_contextSize tokens'),
          Slider(
            value: _contextSize.toDouble(),
            min: 512,
            max: 16384,
            divisions: 31,
            label: _contextSize.toString(),
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _contextSize = value.round();
                    _tuningMessage = null;
                  }),
          ),
        ]),
        _section('Response behavior', [
          DropdownButtonFormField<String>(
            initialValue: _responseProfile,
            decoration: const InputDecoration(
              labelText: 'Optimization profile',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(
                value: 'fast',
                child: Text('Fast response · lower token budget'),
              ),
              DropdownMenuItem(
                value: 'balanced',
                child: Text('Balanced · default'),
              ),
              DropdownMenuItem(
                value: 'reasoning',
                child: Text('Complex reasoning · larger token budget'),
              ),
            ],
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _responseProfile = value ?? 'balanced';
                    _tuningMessage = null;
                  }),
          ),
          const SizedBox(height: 8),
          _statusRow('Effective threads', displayedTuning.threads.toString()),
          _statusRow(
            'Effective GPU layers',
            displayedTuning.effectiveGpuLayers.toString(),
          ),
          _statusRow(
            'Effective context size',
            displayedTuning.effectiveContextSize.toString(),
          ),
          _statusRow(
            'Effective token budget',
            displayedTuning.maxTokens.toString(),
          ),
          const SizedBox(height: 8),
          const Text(
            'Saved settings are passed to llama.cpp on each subsequent local GGUF generation request. Ollama uses a separate runtime and is not controlled by these GGUF-specific parameters.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
        ]),
        if (_tuningError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Text(
              _tuningError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_tuningMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Text(
              _tuningMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        Row(
          children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: dirty && !_savingTuning && !_loadingTuning
                    ? _discardHardwareTuning
                    : null,
                icon: const Icon(Icons.undo_rounded),
                label: const Text('Discard changes'),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: FilledButton.icon(
                onPressed: dirty && !_savingTuning && !_loadingTuning
                    ? () => _saveHardwareTuning(metalSupported: metalSupported)
                    : null,
                icon: _savingTuning
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.save_rounded),
                label: Text(_savingTuning ? 'Saving…' : 'Save Changes'),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Text(
          dirty
              ? 'Unsaved changes'
              : 'No pending changes · current settings apply to the next GGUF request',
          style: TextStyle(
            color: dirty ? MyAgentTokens.warning : MyAgentTokens.success,
            fontSize: 12,
          ),
        ),
      ],
    );
  }

  String _humanBytes(dynamic raw) {
    if (raw is! num || raw < 0) return 'Unknown';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    var value = raw.toDouble();
    var unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit++;
    }
    return '${value.toStringAsFixed(unit == 0 ? 0 : 1)} ${units[unit]}';
  }

  Widget _statusRow(String label, String value, {Color? color}) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 7),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          flex: 2,
          child: Text(
            label,
            style: const TextStyle(
              color: MyAgentTokens.textSecondary,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          flex: 3,
          child: SelectableText(
            value,
            style: TextStyle(
              color: color ?? MyAgentTokens.textPrimary,
              fontWeight: FontWeight.w500,
            ),
          ),
        ),
      ],
    ),
  );

  Widget _statusGrid(List<Widget> rows) => LayoutBuilder(
    builder: (context, constraints) {
      final columns = constraints.maxWidth >= 760 ? 2 : 1;
      return GridView.count(
        crossAxisCount: columns,
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        crossAxisSpacing: 34,
        mainAxisSpacing: 2,
        childAspectRatio: columns == 2 ? 10.5 : 5.8,
        children: rows,
      );
    },
  );

  Widget _section(
    String title,
    List<Widget> children, {
    bool showTitle = true,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 28),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (showTitle)
          Padding(
            padding: const EdgeInsets.only(left: 2, bottom: 16),
            child: Text(
              title,
              style: const TextStyle(
                color: MyAgentTokens.textPrimary,
                fontSize: 22,
                fontWeight: FontWeight.w800,
                letterSpacing: -0.35,
              ),
            ),
          ),
        ...children,
      ],
    ),
  );

  Widget _hardwareAndModelTuningPage({required Map<String, dynamic> system}) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _section('Hardware specifications', [
          _statusGrid([
            _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
            _statusRow(
              'Architecture',
              '${system['architecture'] ?? 'Unknown'}',
            ),
            _statusRow('Processor', '${system['processor'] ?? 'Unknown'}'),
            _statusRow(
              'Accelerator',
              '${system['accelerator'] ?? 'Not detected'}',
            ),
            _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
            _statusRow(
              'Available RAM',
              _humanBytes(system['available_ram_bytes']),
            ),
            _statusRow(
              'Available storage on app volume',
              _humanBytes(system['available_storage_bytes']),
            ),
            _statusRow(
              'Reported accelerator memory (total)',
              _humanBytes(system['accelerator_memory_bytes']),
            ),
            _statusRow(
              'Available accelerator memory',
              _humanBytes(system['available_device_memory_bytes']),
            ),
          ]),
        ]),
        const SizedBox(height: 14),
        _hardwareTuningSection(system: system),
      ],
    );
  }

  Widget _systemAndEnginesSection({
    required Map<String, dynamic> runtime,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    final activeRuntime = _runtimeActivationStatus?['active_runtime'];
    final whisperRuntimeActive =
        activeRuntime is Map && activeRuntime['runtime_id'] == 'whisper.cpp';
    return _section('System & Inference Engines', [
      if (error != null) ...[
        Text(error!, style: const TextStyle(color: MyAgentTokens.danger)),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton.icon(
            onPressed: loading ? null : _refresh,
            icon: const Icon(Icons.refresh),
            label: const Text('Retry'),
          ),
        ),
        const Divider(height: 28),
      ],
      const Text(
        'Runtime status',
        style: TextStyle(fontWeight: FontWeight.w700),
      ),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow(
          'Runtime',
          runtimeReady
              ? 'Ready for generation'
              : runtimeVerified
              ? 'Verified; generation not yet proven'
              : 'Not bundled/verified',
          color: runtimeReady || runtimeVerified
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        _statusRow('Runtime reason', '${runtime['reason_code'] ?? 'UNKNOWN'}'),
        if (runtime['reason'] is String)
          _statusRow('Details', runtime['reason'] as String),
        _statusRow(
          'GGUF runtime',
          runtimeReady
              ? 'Real generation smoke test passed'
              : runtimeVerified
              ? 'Integrity verified; real generation pending'
              : 'Bundled engine verification pending',
          color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning,
        ),
        _statusRow(
          'Managed engine installation',
          acquisitionEnabled
              ? 'Legacy signed-candidate path configured'
              : 'Direct upstream candidate integration pending',
          color: acquisitionEnabled
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        _statusRow(
          'Ollama service',
          _checkingLocalOllama
              ? 'Checking local service…'
              : _localOllamaError != null
              ? 'Not reachable'
              : 'Available (${_localOllamaModels.length} model(s))',
          color: !_checkingLocalOllama && _localOllamaError == null
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        if (_localOllamaModels.isNotEmpty)
          _statusRow(
            'Installed Ollama models',
            _localOllamaModels.map((model) => model['model_id']).join(', '),
          ),
      ]),
      if (_runtimeHandoffModelId != null) ...[
        const SizedBox(height: 14),
        Card(
          key: const ValueKey('managed-runtime-compatibility-review'),
          color: MyAgentTokens.surface,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Managed Runtime compatibility',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                Text(
                  'Model: ${_runtimeHandoffSourceModelId ?? _runtimeHandoffModelId} · Task: ${_runtimeHandoffTask ?? 'not identified'}',
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 12,
                  ),
                ),
                if (_checkingRuntimeCompatibility)
                  const Padding(
                    padding: EdgeInsets.only(top: 8),
                    child: LinearProgressIndicator(),
                  ),
                if (_runtimeConsentMessage != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _runtimeConsentMessage!,
                      style: const TextStyle(
                        color: MyAgentTokens.textSecondary,
                        fontSize: 12,
                      ),
                    ),
                  ),
                if (_runtimeConsentError != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _runtimeConsentError!,
                      style: const TextStyle(
                        color: MyAgentTokens.danger,
                        fontSize: 12,
                      ),
                    ),
                  ),
                if (_runtimeCompatibility?['installable'] == true)
                  Padding(
                    padding: const EdgeInsets.only(top: 10),
                    child: OutlinedButton.icon(
                      key: const ValueKey('review-managed-runtime-candidates'),
                      onPressed:
                          _checkingRuntimeCompatibility ||
                              _reviewingRuntimeCandidates
                          ? null
                          : _reviewRuntimeCandidates,
                      icon: _reviewingRuntimeCandidates
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.verified_user_outlined),
                      label: const Text('Review signed Runtime candidates'),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ],
      const SizedBox(height: 14),
      ManagedWhisperAsrSection(
        models: _managedWhisperModels,
        selectedModelId: _selectedWhisperModelId,
        audioFileName: _selectedWhisperAudio?.path
            .split(Platform.pathSeparator)
            .last,
        loadingModels: _loadingWhisperModels,
        busy: _transcribingWhisper,
        runtimeActive: whisperRuntimeActive,
        error: _whisperError,
        response: _whisperTranscript,
        onRefresh: _refreshManagedWhisperModels,
        onSelectModel: (value) => setState(() {
          _selectedWhisperModelId = value;
          _whisperTranscript = null;
        }),
        onPickAudio: _pickWhisperAudio,
        onTranscribe: _transcribeWhisperAudio,
      ),
      const SizedBox(height: 14),
      if (_runtimeCompatibility?['model_ready'] == true &&
          _runtimeCompatibility?['readiness'] == 'ready' &&
          _runtimeCompatibility?['inference_adapter_available'] == true &&
          _runtimeHandoffTask == 'text_generation' &&
          _runtimeHandoffModelId != null &&
          _runtimeCompatibility?['model'] is Map &&
          (_runtimeCompatibility!['model'] as Map)['format'] == 'gguf' &&
          _runtimeActivationStatus?['active_runtime'] is Map)
        Padding(
          padding: const EdgeInsets.only(top: 14),
          child: ManagedRuntimeInferenceSection(
            key: ValueKey(
              'managed-runtime-inference-${_runtimeHandoffSourceModelId ?? _runtimeHandoffModelId}',
            ),
            modelId: _runtimeHandoffSourceModelId ?? _runtimeHandoffModelId!,
            task: _runtimeHandoffTask!,
            runtimeId:
                (_runtimeActivationStatus!['active_runtime']
                        as Map)['runtime_id']
                    as String,
            runtimeVersion:
                (_runtimeActivationStatus!['active_runtime'] as Map)['version']
                    as String,
            busy: _managedRuntimeInferenceBusy,
            error: _managedRuntimeInferenceError,
            response: _managedRuntimeInferenceResponse,
            onGenerate: _generateManagedRuntimeModel,
          ),
        ),
      const SizedBox(height: 14),
      const Divider(height: 28),
      if (_runtimeActivationStatus != null) ...[
        const SizedBox(height: 14),
        Card(
          key: const ValueKey('runtime-activation-panel'),
          color: MyAgentTokens.surface,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Managed Runtime Activation',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                Text(
                  (_runtimeActivationStatus!['active_runtime'] is Map)
                      ? 'Active: ${(_runtimeActivationStatus!['active_runtime'] as Map)['runtime_id']} · ${(_runtimeActivationStatus!['active_runtime'] as Map)['version']}'
                      : 'No managed runtime is active.',
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 12,
                  ),
                ),
                if (_runtimeActivationError != null)
                  Text(
                    _runtimeActivationError!,
                    style: const TextStyle(
                      color: MyAgentTokens.danger,
                      fontSize: 12,
                    ),
                  ),
                if (_runtimeActivationMessage != null)
                  Text(
                    _runtimeActivationMessage!,
                    style: const TextStyle(
                      color: MyAgentTokens.textSecondary,
                      fontSize: 12,
                    ),
                  ),
                for (final installed in _installedRuntimeCandidates)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Row(
                      children: [
                        Expanded(
                          child: Text(
                            '${installed['runtime_id']} · ${installed['version']}',
                          ),
                        ),
                        OutlinedButton(
                          onPressed: _runtimeActivationBusy
                              ? null
                              : () => _activateInstalledRuntime(installed),
                          child: const Text('Activate'),
                        ),
                      ],
                    ),
                  ),
                if (_runtimeActivationStatus!['rollback_available'] == true)
                  Align(
                    alignment: Alignment.centerRight,
                    child: OutlinedButton(
                      onPressed: _runtimeActivationBusy
                          ? null
                          : _rollbackManagedRuntime,
                      child: const Text('Roll back'),
                    ),
                  ),
                if (_runtimeActivationBusy) const LinearProgressIndicator(),
              ],
            ),
          ),
        ),
      ],
      BundledInferenceEnginesSection(
        installedRuntimes: List<Map<String, dynamic>>.unmodifiable(
          _installedRuntimeCandidates,
        ),
        installedInventoryAvailable: _runtimeInventoryAvailable,
        activeRuntime: _runtimeActivationStatus?['active_runtime'] is Map
            ? Map<String, dynamic>.from(
                _runtimeActivationStatus!['active_runtime'] as Map,
              )
            : null,
        installableRuntimeIds: _installableRuntimeIds(),
        standaloneReviewRuntimeIds: _standaloneReviewRuntimeIds(),
        focusRuntimeId: _focusedRuntimeId,
        onInstallRuntime: (runtimeId) => runtimeId == 'openvino'
            ? _reviewOpenVinoRuntime()
            : runtimeId == 'mlx-lm'
            ? _installMlxLmRuntime()
            : runtimeId == 'diffusers'
            ? _reviewDiffusersDirectPyPiRuntime()
            : _reviewRuntimeCandidates(runtimeId: runtimeId),
        runtimeConsentCandidates: _runtimeConsentCandidates,
        reviewRuntimeId: _runtimeConsentRuntimeFilter,
        reviewingRuntime: _reviewingRuntimeCandidates,
        pendingReviewIds: Set<String>.unmodifiable(_runtimeConsentPending),
        installOperation: _runtimeInstallOperation,
        installCancelling: _runtimeInstallCancelling,
        installError: _runtimeConsentRuntimeFilter == null
            ? null
            : _runtimeConsentError,
        installMessage: _runtimeConsentRuntimeFilter == null
            ? null
            : _runtimeConsentMessage,
        onDecideRuntimeCandidate: _decideRuntimeCandidate,
        onCancelInstall: _cancelRuntimeInstallOperation,
      ),
    ], showTitle: false);
  }

  int _selectedNavigationIndex = 3;
  int _hardwareBudgetPercent = 70;
  int _gpuLayers = 32;
  int _contextSize = 4096;
  String _hardwareTarget = 'cpu';
  String _responseProfile = 'balanced';

  Widget _systemAndInferenceEnginesPage({
    required Map<String, dynamic> runtime,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 14),
        _runtimeStorageSection(),
        const SizedBox(height: 14),
        _systemAndEnginesSection(
          runtime: runtime,
          runtimeVerified: runtimeVerified,
          runtimeReady: runtimeReady,
          acquisitionEnabled: acquisitionEnabled,
        ),
      ],
    );
  }

  Widget _navigationRail() {
    const labels = <String>[
      'System & Inference Engines',
      'Hardware & Model Tuning',
      'Model Storage',
      'Discovery Models',
      'Downloaded Models',
    ];
    const icons = <IconData>[
      Icons.extension_rounded,
      Icons.memory_rounded,
      Icons.storage_rounded,
      Icons.search_rounded,
      Icons.download_for_offline_rounded,
    ];

    return Container(
      width: 76,
      padding: const EdgeInsets.symmetric(vertical: 18),
      color: Colors.transparent,
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          for (var index = 0; index < labels.length; index++)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 6),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  boxShadow: _selectedNavigationIndex == index
                      ? [
                          BoxShadow(
                            color: MyAgentTokens.primary.withValues(
                              alpha: 0.38,
                            ),
                            blurRadius: 16,
                          ),
                        ]
                      : null,
                ),
                child: Tooltip(
                  message: labels[index],
                  child: Semantics(
                    button: true,
                    selected: _selectedNavigationIndex == index,
                    label: labels[index],
                    child: IconButton(
                      key: ValueKey<String>('local-ai-navigation-$index'),
                      onPressed: () => setState(() {
                        _selectedNavigationIndex = index;
                        _focusedRuntimeId = null;
                      }),
                      icon: index == 3
                          ? Stack(
                              clipBehavior: Clip.none,
                              children: [
                                Icon(icons[index], size: 20),
                                Positioned(
                                  top: -4,
                                  right: -5,
                                  child: Icon(
                                    Icons.auto_awesome_rounded,
                                    size: 10,
                                  ),
                                ),
                              ],
                            )
                          : Icon(icons[index], size: 19),
                      style: IconButton.styleFrom(
                        fixedSize: const Size(42, 42),
                        backgroundColor: _selectedNavigationIndex == index
                            ? MyAgentTokens.primary.withValues(alpha: 0.22)
                            : Colors.transparent,
                        foregroundColor: _selectedNavigationIndex == index
                            ? MyAgentTokens.primaryBright
                            : MyAgentTokens.textSecondary,
                        shape: const CircleBorder(),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _pageContent({
    required Map<String, dynamic> runtime,
    required Map<String, dynamic> system,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    switch (_selectedNavigationIndex) {
      case 0:
        return _systemAndInferenceEnginesPage(
          runtime: runtime,
          runtimeVerified: runtimeVerified,
          runtimeReady: runtimeReady,
          acquisitionEnabled: acquisitionEnabled,
        );
      case 1:
        return _hardwareAndModelTuningPage(system: system);
      case 2:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [_managedStorageSection()],
        );
      case 3:
        if (_searchingOnlineModels || _loadingRecommendations) {
          return SizedBox(
            height: 560,
            child: Center(
              child: CircularProgressIndicator(
                color: MyAgentTokens.primaryBright,
              ),
            ),
          );
        }
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _onlineModelCatalogSection(),
            if (_catalogSource == 'hugging_face' &&
                _repoController.text.trim().isNotEmpty)
              _huggingFaceDownloadSection(),
          ],
        );
      case 4:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [_downloadedModelsSection()],
        );
      default:
        return const SizedBox.shrink();
    }
  }

  Widget _providerSelector() => PopupMenuButton<String>(
    tooltip: 'Filter model library',
    position: PopupMenuPosition.under,
    offset: const Offset(0, 8),
    color: MyAgentTokens.surfaceRaised,
    elevation: 10,
    style: const ButtonStyle(
      overlayColor: WidgetStatePropertyAll(Colors.transparent),
      splashFactory: NoSplash.splashFactory,
    ),
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(16),
      side: const BorderSide(color: MyAgentTokens.glassBorder),
    ),
    constraints: const BoxConstraints(minWidth: 184, maxWidth: 200),
    onSelected: (source) {
      if (source == _catalogSource || _searchingOnlineModels) return;
      setState(() {
        _catalogSource = source;
        _onlineModels = const [];
        _discoveryModelsPage = 0;
        _discoveryHasNextPage = false;
        _huggingFaceDiscoveryCursors = [null];
        _recommendationsPage = 0;
        _onlineModelDetail = null;
      });
      if (_catalogQueryController.text.trim().length >= 2) {
        _searchOnlineModels();
      }
    },
    itemBuilder: (context) => [
      PopupMenuItem<String>(
        value: 'hugging_face',
        height: 44,
        child: Text(
          'Hugging Face',
          style: TextStyle(
            color: _catalogSource == 'hugging_face'
                ? MyAgentTokens.primary
                : MyAgentTokens.textPrimary,
            fontWeight: _catalogSource == 'hugging_face'
                ? FontWeight.w700
                : FontWeight.w500,
          ),
        ),
      ),
      PopupMenuItem<String>(
        value: 'ollama',
        height: 44,
        child: Text(
          'Ollama Library',
          style: TextStyle(
            color: _catalogSource == 'ollama'
                ? MyAgentTokens.primary
                : MyAgentTokens.textPrimary,
            fontWeight: _catalogSource == 'ollama'
                ? FontWeight.w700
                : FontWeight.w500,
          ),
        ),
      ),
    ],
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          _catalogSource == 'ollama' ? 'Ollama Library' : 'Hugging Face',
          style: const TextStyle(
            color: MyAgentTokens.textSecondary,
            fontSize: 12,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(width: 8),
        const Icon(
          Icons.filter_list_rounded,
          size: 20,
          color: MyAgentTokens.textPrimary,
        ),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) {
    final runtime = status?['runtime'] is Map
        ? Map<String, dynamic>.from(status!['runtime'] as Map)
        : const <String, dynamic>{};
    final system = status?['system'] is Map
        ? Map<String, dynamic>.from(status!['system'] as Map)
        : const <String, dynamic>{};
    final runtimeVerified = runtime['supported'] == true;
    final runtimeReady = runtime['ready_for_generation'] == true;
    final acquisitionEnabled = status?['runtime_acquisition_enabled'] == true;

    return Theme(
      data: Theme.of(context).copyWith(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: Colors.transparent,
        colorScheme: ColorScheme.fromSeed(
          seedColor: MyAgentTokens.primary,
          brightness: Brightness.dark,
        ),
        textTheme: Theme.of(context).textTheme.apply(
          bodyColor: MyAgentTokens.textPrimary,
          displayColor: MyAgentTokens.textPrimary,
        ),
      ),
      child: MyAgentBackdrop(
        child: Scaffold(
          backgroundColor: Colors.transparent,
          body: SafeArea(
            child: loading && status == null
                ? const Center(child: CircularProgressIndicator())
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _navigationRail(),
                      Expanded(
                        child: LayoutBuilder(
                          builder: (context, constraints) {
                            return SingleChildScrollView(
                              padding: EdgeInsets.fromLTRB(
                                constraints.maxWidth > 1150 ? 48 : 28,
                                18,
                                constraints.maxWidth > 1150 ? 50 : 28,
                                40,
                              ),
                              child: Center(
                                child: ConstrainedBox(
                                  constraints: const BoxConstraints(
                                    maxWidth: 1450,
                                  ),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.stretch,
                                    children: [
                                      Padding(
                                        padding: const EdgeInsets.only(
                                          bottom: 30,
                                        ),
                                        child: Row(
                                          children: [
                                            IconButton(
                                              key: const ValueKey<String>(
                                                'local-ai-setup-back-button',
                                              ),
                                              tooltip: 'Back to MyAgent',
                                              onPressed: () => Navigator.of(
                                                context,
                                              ).maybePop(),
                                              icon: const Icon(
                                                Icons.arrow_back_rounded,
                                              ),
                                              color: MyAgentTokens.textPrimary,
                                            ),
                                            const SizedBox(width: 12),
                                            Expanded(
                                              child: Text(
                                                _selectedNavigationIndex == 0
                                                    ? 'System & Inference Engines'
                                                    : _selectedNavigationIndex ==
                                                          1
                                                    ? 'Hardware & Model Tuning'
                                                    : _selectedNavigationIndex ==
                                                          2
                                                    ? 'Model Storage'
                                                    : _selectedNavigationIndex ==
                                                          3
                                                    ? 'Discovery models'
                                                    : 'Downloaded models',
                                                style: const TextStyle(
                                                  color:
                                                      MyAgentTokens.textPrimary,
                                                  fontSize: 27,
                                                  fontWeight: FontWeight.w800,
                                                  letterSpacing: -0.5,
                                                ),
                                              ),
                                            ),
                                            if (_selectedNavigationIndex ==
                                                3) ...[
                                              _providerSelector(),
                                              if (_catalogSource ==
                                                  'hugging_face') ...[
                                                const SizedBox(width: 10),
                                                FilledButton.icon(
                                                  key: const ValueKey<String>(
                                                    'hugging-face-connect-toggle',
                                                  ),
                                                  onPressed:
                                                      _connectingHuggingFace
                                                      ? null
                                                      : _huggingFaceTokenConfigured
                                                      ? _deleteHuggingFaceCredential
                                                      : _connectHuggingFace,
                                                  icon: _connectingHuggingFace
                                                      ? const SizedBox(
                                                          width: 14,
                                                          height: 14,
                                                          child:
                                                              CircularProgressIndicator(
                                                                strokeWidth: 2,
                                                              ),
                                                        )
                                                      : Icon(
                                                          _huggingFaceTokenConfigured
                                                              ? Icons
                                                                    .link_off_rounded
                                                              : Icons
                                                                    .link_rounded,
                                                          size: 17,
                                                        ),
                                                  label: Text(
                                                    _connectingHuggingFace
                                                        ? 'Connecting…'
                                                        : _huggingFaceTokenConfigured
                                                        ? 'Disconnect'
                                                        : 'Connect',
                                                  ),
                                                ),
                                              ],
                                            ],
                                          ],
                                        ),
                                      ),
                                      _pageContent(
                                        runtime: runtime,
                                        system: system,
                                        runtimeVerified: runtimeVerified,
                                        runtimeReady: runtimeReady,
                                        acquisitionEnabled: acquisitionEnabled,
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                    ],
                  ),
          ),
        ),
      ),
    );
  }

  Future<void> _downloadHuggingFaceModelFromCard(String repoId) async {
    if (repoId.isEmpty ||
        _packageStartingModels.contains(repoId) ||
        _packageTasksByModel[repoId]?['status'] == 'completed' ||
        _managedStorage?['model_root_ready'] != true) {
      return;
    }
    setState(() {
      _packageStartingModels.add(repoId);
      _catalogError = null;
      _pendingHuggingFacePackageAuth = null;
      _pendingHuggingFaceDetailRepo = null;
      _pendingHuggingFaceDownloadRepo = null;
    });
    try {
      final detail = await NativeInferenceService.getHuggingFaceCatalogDetail(
        repoId: repoId,
      );
      if (!mounted) return;
      setState(() => _packageStartingModels.remove(repoId));
      await _startHuggingFaceModelPackage(detail);
    } catch (exception) {
      if (mounted) {
        final rawError = exception.toString();
        final code = RegExp(
          r'HUGGING_FACE_[A-Z_]+',
        ).firstMatch(rawError)?.group(0);
        setState(() {
          if (code == 'HUGGING_FACE_AUTHENTICATION_REQUIRED') {
            _pendingHuggingFaceDownloadRepo = repoId;
          }
          _catalogError = rawError;
        });
      }
    } finally {
      if (mounted) setState(() => _packageStartingModels.remove(repoId));
    }
  }

  Widget _huggingFaceCardDownloadAction(String repoId) {
    final task = _packageTasksByModel[repoId];
    final status = task?['status'];
    final active = const {'queued', 'running', 'cancelling'}.contains(status);
    final starting = _packageStartingModels.contains(repoId);
    final completed = status == 'completed';
    final progress = task?['progress_percent'] is num
        ? (task!['progress_percent'] as num).toDouble()
        : null;
    if (active) {
      return SizedBox(
        width: 42,
        height: 42,
        child: Stack(
          alignment: Alignment.center,
          children: [
            CircularProgressIndicator(
              value: progress == null ? null : (progress / 100).clamp(0.0, 1.0),
              strokeWidth: 2.8,
            ),
            Tooltip(
              message: progress == null
                  ? 'Stop download · progress unavailable'
                  : 'Stop download · ${progress.toStringAsFixed(0)}%',
              child: IconButton(
                tooltip: null,
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints.tightFor(
                  width: 32,
                  height: 32,
                ),
                onPressed: _packageStoppingModels.contains(repoId)
                    ? null
                    : () => _stopHuggingFaceModelPackage(repoId),
                icon: const Icon(Icons.stop_rounded, size: 19),
              ),
            ),
          ],
        ),
      );
    }
    if (starting) {
      return const SizedBox(
        width: 42,
        height: 42,
        child: Center(child: CircularProgressIndicator(strokeWidth: 2.2)),
      );
    }
    final resumable = const {
      'cancelled',
      'interrupted',
      'failed',
    }.contains(status);
    final progressLabel = progress == null
        ? 'Resume download'
        : 'Resume download · ${progress.toStringAsFixed(0)}%';
    return IconButton(
      tooltip: completed
          ? 'Model package downloaded'
          : resumable
          ? progressLabel
          : 'Download model',
      onPressed:
          repoId.isEmpty ||
              completed ||
              _managedStorage?['model_root_ready'] != true
          ? null
          : () => _downloadHuggingFaceModelFromCard(repoId),
      icon: Icon(
        completed
            ? Icons.check_circle_rounded
            : resumable
            ? Icons.play_circle_outline_rounded
            : Icons.download_rounded,
        size: 20,
        color: completed ? MyAgentTokens.success : null,
      ),
    );
  }

  Future<Map<String, dynamic>?> _chooseWhisperCppArtifact(
    List<Map<String, dynamic>> candidates,
  ) {
    return showDialog<Map<String, dynamic>>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => AlertDialog(
        key: const ValueKey<String>('whisper-cpp-artifact-selection'),
        title: const Text('Choose a Whisper model file'),
        content: SizedBox(
          width: 520,
          child: ListView(
            shrinkWrap: true,
            children: candidates
                .map((file) {
                  final name = file['filename'] as String;
                  final size = file['size_bytes'] as int;
                  return ListTile(
                    key: ValueKey<String>('whisper-artifact-$name'),
                    title: Text(name),
                    subtitle: Text(_humanBytes(size)),
                    onTap: () => Navigator.of(dialogContext).pop(file),
                  );
                })
                .toList(growable: false),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Cancel'),
          ),
        ],
      ),
    );
  }

  Future<void> _startHuggingFaceModelPackage(
    Map<String, dynamic> detail, {
    bool forceGatePrompt = false,
    bool keepDownloadedModels = false,
  }) async {
    final repo = detail['model_id'];
    final revision = detail['revision'];
    final packageType = detail['package_type'] == 'whisper_cpp'
        ? 'whisper_cpp'
        : detail['package_type'] == 'mlx_image'
        ? 'mlx_image'
        : detail['package_type'] == 'gguf'
        ? 'gguf'
        : 'model_package';
    final rawFiles = packageType == 'whisper_cpp'
        ? detail['whisper_cpp_files']
        : detail['model_files'];
    if (repo is! String ||
        revision is! String ||
        rawFiles is! List ||
        !RegExp(r'^[0-9a-f]{40}$').hasMatch(revision)) {
      setState(
        () =>
            _catalogError = 'Pinned revision or package file list is invalid.',
      );
      return;
    }

    var selectedRawFiles = rawFiles;
    if (packageType == 'whisper_cpp') {
      final candidates = rawFiles
          .whereType<Map>()
          .where((file) => file['downloadable'] == true)
          .map((file) => Map<String, dynamic>.from(file))
          .toList(growable: false);
      if (candidates.isEmpty) {
        setState(
          () => _catalogError =
              'The official Whisper repository has no root-level GGML artifact with a verified digest and size.',
        );
        return;
      }
      final selected = await _chooseWhisperCppArtifact(candidates);
      if (selected == null || !mounted) return;
      selectedRawFiles = [selected];
    }

    final files = <Map<String, dynamic>>[];
    for (final raw in selectedRawFiles) {
      if (raw is! Map) continue;
      final file = Map<String, dynamic>.from(raw);
      final hasSha256 = file['sha256'] is String;
      final hasGitSha1 = file['git_sha1'] is String;
      if (file['downloadable'] == true &&
          file['filename'] is String &&
          (hasSha256 || hasGitSha1) &&
          file['size_bytes'] is int &&
          (file['size_bytes'] as int) > 0) {
        files.add({
          'filename': file['filename'],
          if (hasSha256) 'expected_sha256': file['sha256'],
          if (hasGitSha1) 'expected_git_sha1': file['git_sha1'],
          'size_bytes': file['size_bytes'],
        });
      }
    }
    final downloadableCount = selectedRawFiles
        .where((value) => value is Map && value['downloadable'] == true)
        .length;
    if (files.isEmpty ||
        files.length != selectedRawFiles.length ||
        files.length != downloadableCount) {
      setState(
        () => _catalogError =
            'All downloadable model files must include a verified source digest and known size.',
      );
      return;
    }

    final gateKey = '$repo@$revision';
    if (ModelCatalogPresentation.requiresHuggingFaceGateReview(detail) &&
        (forceGatePrompt || !_acceptedHuggingFaceGates.contains(gateKey))) {
      final shouldCheckAccess = await _showHuggingFaceGateDialog(detail);
      if (shouldCheckAccess != true || !mounted) return;
      _acceptedHuggingFaceGates.add(gateKey);
    }
    if (_packageStartingModels.contains(repo)) return;
    setState(() {
      _packageStartingModels.add(repo);
      _catalogError = null;
      _pendingHuggingFaceGateDetail = null;
    });
    try {
      final task =
          await NativeInferenceService.startHuggingFaceModelPackageTask(
            repoId: repo,
            revision: revision,
            files: files,
            packageType: packageType,
          );
      if (!mounted) return;
      setState(() => _packageTasksByModel[repo] = task);
      await _pollHuggingFaceModelPackage(
        repo,
        task,
        detail: detail,
        keepDownloadedModels: keepDownloadedModels,
      );
    } catch (exception) {
      final rawError = exception.toString();
      final code = RegExp(
        r'HUGGING_FACE_[A-Z_]+',
      ).firstMatch(rawError)?.group(0);
      if (mounted) {
        setState(() {
          if (code == 'HUGGING_FACE_AUTHENTICATION_REQUIRED') {
            _pendingHuggingFacePackageAuth = Map<String, dynamic>.from(detail);
          } else if (code == 'HUGGING_FACE_ACCESS_DENIED') {
            _pendingHuggingFaceGateDetail = Map<String, dynamic>.from(detail);
          }
          final message = code == null
              ? rawError
              : _huggingFaceDownloadErrorMessage(code);
          if (keepDownloadedModels) {
            _localModelImportError = message;
          } else {
            _catalogError = message;
          }
        });
      }
    } finally {
      if (mounted) setState(() => _packageStartingModels.remove(repo));
    }
  }

  /// Some files a video model needs live in another repository.
  Future<void> _downloadMissingVideoComponents(String repo) async {
    if (!RegExp(r'wan[-_ ]?2[._]2.*ti2v', caseSensitive: false)
        .hasMatch(repo)) {
      return;
    }
    try {
      final state = await NativeInferenceService.videoComponents('GET');
      if (!mounted || (state['missing'] as List? ?? const []).isEmpty) return;
      await showDialog<bool>(
        context: context,
        barrierDismissible: false,
        builder: (_) => const VideoComponentsDialog(),
      );
    } catch (error) {
      if (mounted) {
        setState(
          () => _catalogError = 'Could not check required video files: $error',
        );
      }
    }
  }

  Future<void> _pollHuggingFaceModelPackage(
    String repo,
    Map<String, dynamic> initial, {
    required Map<String, dynamic> detail,
    bool keepDownloadedModels = false,
  }) async {
    var task = initial;
    while (mounted &&
        const {'queued', 'running', 'cancelling'}.contains(task['status'])) {
      setState(() => _packageTasksByModel[repo] = task);
      await Future<void>.delayed(const Duration(milliseconds: 750));
      if (!mounted) return;
      try {
        final taskId = task['task_id'];
        if (taskId is! String || taskId.isEmpty) {
          throw const FormatException(
            'Package task response omitted its task id.',
          );
        }
        task = await NativeInferenceService.getHuggingFaceModelPackageTask(
          taskId: taskId,
        );
      } catch (exception) {
        if (mounted) {
          setState(
            () => _catalogError =
                'Could not refresh package download status. Last known progress is retained: $exception',
          );
        }
        return;
      }
    }
    if (!mounted) return;
    setState(() => _packageTasksByModel[repo] = task);
    if (task['status'] == 'completed') {
      if (detail['package_type'] == 'whisper_cpp') {
        await _refreshManagedWhisperModels();
        return;
      }
      final previousModelIds = _managedModels
          .map((model) => model['model_id'])
          .whereType<String>()
          .toSet();
      if (detail['package_type'] == 'mlx_image') {
        await _refreshImageGenerationModels();
      } else {
        await _refreshManagedModels();
      }
      if (keepDownloadedModels) {
        if (mounted) {
          setState(() {
            _localModelImportError = null;
            _localModelImportMessage =
                'Complete download finished. All pinned repository files were verified.';
            _selectedNavigationIndex = 4;
          });
        }
        return;
      }
      await _downloadMissingVideoComponents(repo);
      if (mounted) {
        final downloadedModels = detail['package_type'] == 'mlx_image'
            ? const <Map<String, dynamic>>[]
            : _managedModels
                  .where(
                    (model) =>
                        model['model_id'] is String &&
                        !previousModelIds.contains(model['model_id']),
                  )
                  .toList(growable: false);
        final requestedModelId = detail['model_id'];
        final handoffModelId =
            requestedModelId is String &&
                _managedModels.any(
                  (model) => model['model_id'] == requestedModelId,
                )
            ? requestedModelId
            : downloadedModels.length == 1
            ? downloadedModels.single['model_id'] as String
            : null;
        final handoffModel = handoffModelId == null
            ? null
            : _managedModels.cast<Map<String, dynamic>?>().firstWhere(
                (model) => model?['model_id'] == handoffModelId,
                orElse: () => null,
              );
        final source = handoffModel?['source'] is Map
            ? Map<String, dynamic>.from(handoffModel!['source'] as Map)
            : <String, dynamic>{};
        final sourceKind = source['kind'];
        final sourceModelId = source['model_id'];
        final sourceRevision = source['revision'];
        final sourceArtifactId = source['artifact_id'];
        final hasCanonicalHuggingFaceIdentity =
            sourceKind == 'hugging_face' &&
            sourceModelId is String &&
            sourceRevision is String;
        setState(() {
          _runtimeHandoffModelId = handoffModelId;
          _runtimeHandoffSourceKind = hasCanonicalHuggingFaceIdentity
              ? 'hugging_face'
              : null;
          _runtimeHandoffSourceModelId = hasCanonicalHuggingFaceIdentity
              ? sourceModelId
              : null;
          _runtimeHandoffRevision = hasCanonicalHuggingFaceIdentity
              ? sourceRevision
              : null;
          _runtimeHandoffArtifactId =
              hasCanonicalHuggingFaceIdentity && sourceArtifactId is String
              ? sourceArtifactId
              : null;
          final pipelineTag = detail['pipeline_tag'];
          _runtimeHandoffTask =
              pipelineTag is String && pipelineTag.trim().isNotEmpty
              ? pipelineTag.trim().toLowerCase()
              : null;
          _runtimeCompatibility = null;
          _runtimeConsentReviewModelId = null;
          _runtimeConsentReviewTask = null;
          _runtimeConsentCandidates = const [];
          _selectedNavigationIndex = 0;
          _catalogError =
              'Package downloaded and source digests verified. Checking model requirements against the signed Runtime catalog.';
        });
        if (_runtimeHandoffModelId != null) {
          await _checkRuntimeCompatibility();
        } else if (mounted) {
          setState(
            () => _runtimeConsentError =
                'The source did not publish a reliable task identifier. Runtime selection is withheld; compatibility discovery remains unavailable until reliable task metadata is available.',
          );
        }
      }
    } else if (task['status'] == 'cancelled') {
      setState(() {
        final message =
            'Download stopped. Partial data was retained; use Complete Download to resume.';
        if (keepDownloadedModels) {
          _localModelImportError = message;
        } else {
          _catalogError = message;
        }
      });
    } else if (task['status'] == 'failed') {
      final code = task['error_code']?.toString() ?? 'unknown';
      setState(() {
        if (code.toUpperCase() == 'HUGGING_FACE_ACCESS_DENIED') {
          _pendingHuggingFaceGateDetail = Map<String, dynamic>.from(detail);
        }
        final message =
            '${_huggingFaceDownloadErrorMessage(code)} Complete Download retries the package; retained partial bytes are reused when safe.';
        if (keepDownloadedModels) {
          _localModelImportError = message;
        } else {
          _catalogError = message;
        }
      });
    }
  }

  Future<bool?> _showHuggingFaceGateDialog(Map<String, dynamic> detail) async {
    final repo = detail['model_id'];
    if (repo is! String ||
        !RegExp(
          r'^[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$',
        ).hasMatch(repo)) {
      setState(
        () => _catalogError =
            'The Hugging Face repository identifier is invalid.',
      );
      return false;
    }
    final license = detail['license_id'] is String
        ? detail['license_id'] as String
        : 'Not specified by the repository';
    final uri = Uri.https('huggingface.co', '/$repo');

    // Use the system browser so the gated review shares the browser profile
    // used by the preceding OAuth sign-in. Never inject the OAuth bearer token
    // into a browser page or attempt to manufacture a web session from it.
    final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!opened) {
      if (mounted) {
        setState(() {
          _catalogError =
              'Could not open the Hugging Face model page in the system browser.';
        });
      }
      return false;
    }

    if (!mounted) return false;
    return showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => AlertDialog(
        key: const ValueKey<String>('hf-gated-model-access-dialog'),
        title: const Text('Complete Hugging Face model access'),
        content: SizedBox(
          width: 520,
          child: Text(
            'The repository $repo is gated. Licence: $license. '
            'The model page has been opened in your system browser. '
            'Complete sign-in and the licence/access step there using the same Hugging Face account and browser profile you used to connect MYAGENT. '
            'Return here and choose “Check access & continue”. '
            'This check uses the credential securely stored by MYAGENT; it does not accept terms or grant access. '
            'A submitted manual request may need approval from the repository author.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          OutlinedButton.icon(
            onPressed: () async {
              final reopened = await launchUrl(
                uri,
                mode: LaunchMode.externalApplication,
              );
              if (!reopened && mounted) {
                setState(() {
                  _catalogError =
                      'Could not reopen the Hugging Face model page.';
                });
              }
            },
            icon: const Icon(Icons.open_in_browser),
            label: const Text('Open model page again'),
          ),
          FilledButton(
            key: const ValueKey<String>('hf-gated-check-access'),
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Check access & continue'),
          ),
        ],
      ),
    );
  }

  String _huggingFaceDownloadErrorMessage(String code) {
    switch (code.toUpperCase()) {
      case 'HUGGING_FACE_AUTHENTICATION_REQUIRED':
        return 'This model requires Hugging Face sign-in. Connect your account; MYAGENT will resume this download automatically after browser approval.';
      case 'HUGGING_FACE_ACCESS_DENIED':
        return 'Hugging Face still has not granted access to the connected account. Sign in to the model page with that same account and complete its licence/access step, then choose “Review Hugging Face access and retry”. The retry button only checks permission; it cannot accept terms. If your access request is pending, wait for the repository owner to approve it. Existing partial download data is retained when safe.';
      case 'INSUFFICIENT_DISK_SPACE':
        return 'There is not enough free disk space. Free space and retry.';
      case 'DOWNLOAD_TIMEOUT':
        return 'The download timed out. Check your connection.';
      case 'DOWNLOAD_NETWORK_ERROR':
        return 'The network connection was interrupted. Check your connection.';
      case 'HUGGING_FACE_RATE_LIMITED':
        return 'Hugging Face is rate-limiting requests. Wait briefly before retrying.';
      case 'HUGGING_FACE_SERVICE_UNAVAILABLE':
        return 'Hugging Face is temporarily unavailable.';
      case 'HUGGING_FACE_FILE_NOT_FOUND':
        return 'The selected file is not present at this Hugging Face revision.';
      case 'HUGGING_FACE_HTTP_ERROR':
        return 'Hugging Face rejected the request. Check the repository, revision and access permissions.';
      case 'MODEL_DOWNLOAD_INTERNAL_ERROR':
        return 'The download stopped because of an unexpected internal error. Retry and report the error code if it repeats.';
      case 'STORAGE_PERMISSION_DENIED':
        return 'MYAGENT cannot write to the model folder. Check folder permissions.';
      case 'STORAGE_IO_ERROR':
        return 'A local storage error interrupted the download. Check the disk.';
      default:
        return 'Hugging Face download failed ($code).';
    }
  }

  Future<void> _stopHuggingFaceModelPackage(String repo) async {
    final task = _packageTasksByModel[repo];
    final id = task?['task_id'];
    if (id is! String || _packageStoppingModels.contains(repo)) return;
    setState(() => _packageStoppingModels.add(repo));
    try {
      final stopped =
          await NativeInferenceService.cancelHuggingFaceModelPackageTask(
            taskId: id,
          );
      if (mounted) setState(() => _packageTasksByModel[repo] = stopped);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _packageStoppingModels.remove(repo));
    }
  }
}

/// Model-specific abstract artwork for catalogs that publish no thumbnail.
class _CyberpunkModelArtworkPainter extends CustomPainter {
  const _CyberpunkModelArtworkPainter({
    required this.background,
    required this.seed,
  });

  final Color background;
  final int seed;

  @override
  void paint(Canvas canvas, Size size) {
    final bounds = Offset.zero & size;
    final hue = seed.abs() % 3;
    final primary = [
      const Color(0xFF00D9FF),
      const Color(0xFF9B5CFF),
      const Color(0xFF00E6B8),
    ][hue];
    final secondary = [
      const Color(0xFFB34CFF),
      const Color(0xFFFF3D9A),
      const Color(0xFF397BFF),
    ][hue];
    final base = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [Color(0xFF081326), Color(0xFF10102B), Color(0xFF070D1A)],
      ).createShader(bounds);
    canvas.drawRect(bounds, base);

    final center = Offset(size.width * 0.52, size.height * 0.48);
    final radius = size.height * 0.29;
    final glow = Paint()
      ..shader = RadialGradient(
        colors: [
          primary.withValues(alpha: 0.34),
          secondary.withValues(alpha: 0.12),
          Colors.transparent,
        ],
      ).createShader(Rect.fromCircle(center: center, radius: radius * 2.4));
    canvas.drawCircle(center, radius * 2.4, glow);

    final ring = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..color = primary.withValues(alpha: 0.85);
    canvas.drawCircle(center, radius, ring);
    ring.color = secondary.withValues(alpha: 0.8);
    ring.strokeWidth = 1;
    canvas.drawCircle(center, radius * 1.23, ring);
    ring.color = primary.withValues(alpha: 0.34);
    canvas.drawCircle(center, radius * 1.48, ring);

    final core = Paint()
      ..shader = RadialGradient(
        colors: [
          Colors.white.withValues(alpha: 0.95),
          primary,
          secondary.withValues(alpha: 0.35),
        ],
      ).createShader(Rect.fromCircle(center: center, radius: radius * 0.68));
    canvas.drawCircle(center, radius * 0.68, core);

    final circuit = Paint()
      ..color = primary.withValues(alpha: 0.72)
      ..strokeWidth = 1
      ..style = PaintingStyle.stroke;
    for (var i = 0; i < 6; i++) {
      final y = size.height * (0.16 + i * 0.13);
      final left = Path()
        ..moveTo(0, y)
        ..lineTo(size.width * 0.16, y)
        ..lineTo(size.width * 0.23, y + (i.isEven ? 9 : -9))
        ..lineTo(size.width * 0.32, y + (i.isEven ? 9 : -9));
      canvas.drawPath(left, circuit);
      final right = Path()
        ..moveTo(size.width, y + 7)
        ..lineTo(size.width * 0.84, y + 7)
        ..lineTo(size.width * 0.77, y - 2)
        ..lineTo(size.width * 0.68, y - 2);
      canvas.drawPath(right, circuit);
    }

    final nodePaint = Paint()..color = secondary.withValues(alpha: 0.95);
    for (var i = 0; i < 10; i++) {
      final x = size.width * ((i * 37 % 91 + 4) / 100);
      final y = size.height * ((i * 23 % 83 + 8) / 100);
      canvas.drawCircle(Offset(x, y), i.isEven ? 2.2 : 1.4, nodePaint);
    }

    final scan = Paint()..color = Colors.white.withValues(alpha: 0.035);
    for (var y = 0.0; y < size.height; y += 5) {
      canvas.drawRect(Rect.fromLTWH(0, y, size.width, 1), scan);
    }

    final label = TextPainter(
      text: TextSpan(
        text: 'AI  /  NEURAL CORE',
        style: TextStyle(
          color: Colors.white.withValues(alpha: 0.78),
          fontSize: 8,
          fontWeight: FontWeight.w700,
          letterSpacing: 2.1,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    label.paint(canvas, Offset(12, size.height - label.height - 9));
  }

  @override
  bool shouldRepaint(covariant _CyberpunkModelArtworkPainter oldDelegate) =>
      oldDelegate.background != background || oldDelegate.seed != seed;
}
).hasMatch(revision)) {
      setState(() {
        _localModelImportError =
            'This downloaded model has no valid pinned Hugging Face source identity.';
      });
      return;
    }
    if (_packageCompletingModels.contains(repoId)) return;
    setState(() {
      _packageCompletingModels.add(repoId);
      _localModelImportError = null;
      _localModelImportMessage = null;
    });
    try {
      final detail = await NativeInferenceService.getHuggingFaceCatalogDetail(
        repoId: repoId,
        revision: revision,
      );
      if (detail['revision'] != revision) {
        throw StateError('The source revision changed; completion was stopped.');
      }
      await _startHuggingFaceModelPackage(
        detail,
        keepDownloadedModels: true,
      );
    } catch (exception) {
      if (mounted) {
        setState(() {
          _localModelImportError = 'Complete download failed: $exception';
        });
      }
    } finally {
      if (mounted) {
        setState(() => _packageCompletingModels.remove(repoId));
      }
    }
  }

  Widget _downloadedModelsSection() {
    final modelReady = _managedStorage?['model_root_ready'] == true;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            IconButton(
              key: const ValueKey<String>('refresh-downloaded-model-inventory'),
              tooltip: 'Refresh downloaded models',
              onPressed: () async {
                await Future.wait([
                  _refreshManagedModels(),
                  _refreshLocalOllamaModels(),
                  _refreshManagedLocalPackages(),
                  _refreshImageGenerationModels(),
                ]);
              },
              icon: const Icon(Icons.refresh_rounded),
            ),
            const Spacer(),
            FilledButton.icon(
              key: const ValueKey<String>(
                'native-inference-import-local-model',
              ),
              onPressed:
                  _importingLocalModel || !modelReady || !Platform.isMacOS
                  ? null
                  : _importLocalModel,
              icon: _importingLocalModel
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.file_open_outlined, size: 18),
              label: Text(
                _importingLocalModel
                    ? 'Importing model…'
                    : 'Load model from this computer',
              ),
            ),
          ],
        ),
        if (!Platform.isMacOS)
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: Text(
              'Local file and folder import is currently supported on macOS only.',
              style: TextStyle(color: MyAgentTokens.textSecondary),
            ),
          ),
        const SizedBox(height: 12),
        if (_localModelImportError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _localModelImportError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_localModelImportMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _localModelImportMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        if (_imageGenerationError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _imageGenerationError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_imageGenerationMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              _imageGenerationMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        if (_ollamaPullMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              _ollamaPullMessage!,
              style: const TextStyle(
                color: MyAgentTokens.success,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        if (_ollamaPullError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(
              _ollamaPullError!,
              style: const TextStyle(
                color: MyAgentTokens.danger,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        _modelCardsGrid(
          glassy: true,
          actionsInHeader: true,
          models: _downloadedModelCards,
          page: _downloadedModelsPage,
          onPageChanged: (page) => setState(() => _downloadedModelsPage = page),
          completionActionBuilder: _downloadedModelCompletionAction,
          emptyMessage:
              'No local or downloaded models yet. Load a model from this computer or choose a verified artifact in Discovery Models.',
          actionBuilder: (model) {
            final artifactType = model['artifact_type'];
            final sourceKind = model['source_kind'];
            final modelId = model['model_id']?.toString() ?? '';

            if (artifactType == 'mlx_image') {
              final repoId = model['repo_id']?.toString() ?? '';
              final revision = model['revision']?.toString() ?? '';
              final key = '$repoId@$revision';
              final activation = _imageGenerationActivations[key];
              final activating = _imageGenerationActivating.contains(key);
              return OutlinedButton(
                key: ValueKey<String>('image-model-activate-$key'),
                onPressed: activating || repoId.isEmpty || revision.isEmpty
                    ? null
                    : () => _activateImageGenerationModel(repoId, revision),
                child: activating
                    ? const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(activation == null ? 'Prepare' : 'Re-prepare'),
              );
            }

            if (artifactType == 'mmproj') {
              return const Text(
                'Not a standalone model',
                style: TextStyle(
                  fontSize: 10,
                  color: MyAgentTokens.textSecondary,
                ),
              );
            }

            final declaredRuntimeId = _runtimeIdForDownloadedModel(model);
            Map<String, dynamic>? installedRuntime;
            if (declaredRuntimeId != null) {
              for (final runtime in _installedRuntimeCandidates) {
                if (runtime['runtime_id'] == declaredRuntimeId) {
                  installedRuntime = runtime;
                  break;
                }
              }
            }

            if (sourceKind == 'ollama' || sourceKind == 'Ollama installed') {
              return _installedRuntimeBadge(
                label: 'Ollama',
                tooltip: 'Ollama runtime detected for this model',
              );
            }

            if (installedRuntime != null) {
              final runtimeId = installedRuntime['runtime_id'] as String;
              final version = installedRuntime['version']?.toString();
              final shortName = runtimeId == 'llama.cpp-cli'
                  ? 'llama.cpp'
                  : runtimeId;
              return _installedRuntimeBadge(
                label: shortName,
                tooltip: version == null || version.isEmpty
                    ? runtimeId
                    : '$runtimeId · $version',
              );
            }

            return TextButton.icon(
              key: ValueKey<String>('install-inference-engine-$modelId'),
              onPressed: modelId.isEmpty
                  ? null
                  : () async {
                      var runtimeId = _runtimeIdForDownloadedModel(model);
                      if (runtimeId == null && _runtimeEngineCatalog.isEmpty) {
                        await _loadRuntimeEngineCatalog();
                        runtimeId = _runtimeIdForDownloadedModel(model);
                      }
                      if (!mounted) return;
                      if (runtimeId == null) {
                        await _openModelRuntimeDiscovery(model);
                      } else {
                        _focusRuntimeEngine(runtimeId);
                      }
                    },
              style: TextButton.styleFrom(
                visualDensity: VisualDensity.compact,
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
              icon: const Icon(Icons.download_rounded, size: 13),
              label: const Text('Install engine'),
            );
          },
        ),
      ],
    );
  }

  Widget _onlineModelCatalogSection() {
    final detail = _onlineModelDetail;
    final sourceModels = _showDeviceMatchOnly
        ? _recommendedModels
              .map((model) {
                final artifact = model['recommended_artifact'] is Map
                    ? Map<String, dynamic>.from(
                        model['recommended_artifact'] as Map,
                      )
                    : const <String, dynamic>{};
                return <String, dynamic>{
                  ...model,
                  'size_bytes': artifact['size_bytes'],
                  'description': model['description'] is String
                      ? model['description']
                      : 'Recommendation is advisory; resource estimates are not a guarantee of successful execution.',
                  'compatibility_status':
                      model['compatibility_status'] ?? 'unknown',
                  if (model['compatibility'] is Map)
                    'compatibility': model['compatibility'],
                };
              })
              .toList(growable: false)
        : _onlineModels;
    final displayedModels = ModelCatalogPresentation.filterAndSortModels(
      sourceModels,
      taskLabel: _selectedTaskSpecialty,
      sortBy: _discoverySort,
    );
    final packageType = detail?['package_type'] == 'whisper_cpp'
        ? 'whisper_cpp'
        : detail?['package_type'] == 'mlx_image'
        ? 'mlx_image'
        : detail?['package_type'] == 'gguf'
        ? 'gguf'
        : 'model_package';
    final filesKey = packageType == 'whisper_cpp'
        ? 'whisper_cpp_files'
        : 'model_files';
    final files = detail?[filesKey] is List
        ? (detail![filesKey] as List)
              .whereType<Map>()
              .map((raw) => Map<String, dynamic>.from(raw))
              .toList()
        : const <Map<String, dynamic>>[];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 2),
        if (_catalogSource == 'hugging_face' &&
            _huggingFaceCredentialError != null) ...[
          Text(
            _huggingFaceCredentialError!,
            style: const TextStyle(color: MyAgentTokens.danger),
          ),
          const SizedBox(height: 8),
        ],
        LayoutBuilder(
          builder: (context, constraints) => Row(
            children: [
              SizedBox(
                width: constraints.maxWidth * 0.25,
                height: 52,
                child: TextField(
                  controller: _catalogQueryController,
                  enabled: !_searchingOnlineModels,
                  textAlignVertical: TextAlignVertical.center,
                  decoration: const InputDecoration(
                    hintText: 'Search models…',
                    isDense: true,
                    contentPadding: EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 14,
                    ),
                  ),
                  onSubmitted: (_) => _runCatalogSearch(),
                ),
              ),
              const SizedBox(width: 8),
              Tooltip(
                message: 'Search catalog',
                child: SizedBox(
                  width: 44,
                  height: 44,
                  child: OutlinedButton(
                    onPressed: _searchingOnlineModels || _loadingRecommendations
                        ? null
                        : _runCatalogSearch,
                    style: OutlinedButton.styleFrom(
                      padding: EdgeInsets.zero,
                      minimumSize: const Size(44, 44),
                    ),
                    child: const Icon(Icons.search, size: 20),
                  ),
                ),
              ),
              const SizedBox(width: 6),
              PopupMenuButton<String>(
                tooltip: 'Filter and sort models',
                onSelected: _searchingOnlineModels || _loadingRecommendations
                    ? null
                    : _selectDiscoveryFilter,
                itemBuilder: (context) => <PopupMenuEntry<String>>[
                  const PopupMenuItem<String>(
                    value: 'all',
                    child: Text('All models'),
                  ),
                  const PopupMenuDivider(),
                  const PopupMenuItem<String>(
                    value: 'device_match',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.auto_awesome_outlined),
                      title: Text('Device match'),
                    ),
                  ),
                  const PopupMenuItem<String>(
                    value: 'popular',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.trending_up),
                      title: Text('Popular'),
                    ),
                  ),
                  const PopupMenuItem<String>(
                    value: 'most_downloaded',
                    child: ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.download_outlined),
                      title: Text('Most downloaded'),
                    ),
                  ),
                  const PopupMenuDivider(),
                  const PopupMenuItem<String>(
                    enabled: false,
                    child: Text('MODEL SPECIALTY'),
                  ),
                  ..._discoveryTaskSpecialties.map(
                    (specialty) => PopupMenuItem<String>(
                      value: 'task:$specialty',
                      child: Text(specialty),
                    ),
                  ),
                ],
                child: Container(
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(
                    color:
                        (_showDeviceMatchOnly ||
                            _discoverySort != 'default' ||
                            _selectedTaskSpecialty != null)
                        ? MyAgentTokens.surfaceInset
                        : null,
                    border: Border.all(
                      color:
                          (_showDeviceMatchOnly ||
                              _discoverySort != 'default' ||
                              _selectedTaskSpecialty != null)
                          ? MyAgentTokens.primary
                          : MyAgentTokens.glassBorder,
                    ),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: _loadingRecommendations
                      ? const Padding(
                          padding: EdgeInsets.all(12),
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Icon(
                          Icons.filter_list_rounded,
                          size: 20,
                          color:
                              (_showDeviceMatchOnly ||
                                  _discoverySort != 'default' ||
                                  _selectedTaskSpecialty != null)
                              ? MyAgentTokens.primary
                              : null,
                        ),
                ),
              ),
            ],
          ),
        ),
        if (_catalogError != null) ...[
          const SizedBox(height: 8),
          Text(
            _catalogError!,
            style: const TextStyle(color: MyAgentTokens.danger),
          ),
          if (_pendingHuggingFaceGateDetail != null) ...[
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerLeft,
              child: FilledButton.icon(
                key: const ValueKey<String>('hf-gated-model-review-retry'),
                onPressed:
                    _packageStartingModels.contains(
                      _pendingHuggingFaceGateDetail!['model_id'],
                    )
                    ? null
                    : () => _startHuggingFaceModelPackage(
                        _pendingHuggingFaceGateDetail!,
                        forceGatePrompt: true,
                      ),
                icon: const Icon(Icons.policy_outlined, size: 17),
                label: const Text('Review Hugging Face access and retry'),
              ),
            ),
          ],
        ],
        ...[
          const Divider(height: 24),
          if (_showDeviceMatchOnly && _loadingRecommendations)
            const LinearProgressIndicator(),
          if (_showDeviceMatchOnly)
            _modelCardsGrid(
              glassy: true,
              models: displayedModels,
              page: _recommendationsPage,
              onPageChanged: (page) =>
                  setState(() => _recommendationsPage = page),
              emptyMessage: 'No recommended models match this search.',
              actionBuilder: (model) {
                final modelId = model['model_id']?.toString() ?? '';
                return IconButton(
                  tooltip: 'View details',
                  onPressed: modelId.isEmpty
                      ? null
                      : () => _showOnlineModelDetail(modelId),
                  icon: const Icon(Icons.info_outline),
                );
              },
            )
          else
            LayoutBuilder(
              builder: (context, constraints) {
                final columns = constraints.maxWidth >= 790
                    ? 4
                    : constraints.maxWidth >= 500
                    ? 2
                    : 1;
                final rows = (8 / columns).ceil();
                final resultsHeight = rows * 286.0 + (rows - 1) * 20.0;
                return SizedBox(
                  height: resultsHeight,
                  child: _modelCardsGrid(
                    glassy: true,
                    models: displayedModels,
                    page: 0,
                    onPageChanged: (_) {},
                    emptyMessage:
                        'No discovery results. Search the selected library.',
                    actionBuilder: (model) {
                      final modelId = model['model_id']?.toString() ?? '';
                      return Wrap(
                        alignment: WrapAlignment.end,
                        spacing: 4,
                        children: [
                          if (_catalogSource == 'hugging_face') ...[
                            IconButton(
                              tooltip: 'View model files and details',
                              onPressed: modelId.isEmpty
                                  ? null
                                  : () => _showOnlineModelDetail(modelId),
                              icon: const Icon(Icons.info_outline, size: 19),
                            ),
                            _huggingFaceCardDownloadAction(modelId),
                          ] else
                            IconButton(
                              tooltip: _pullingOllamaModel
                                  ? 'Downloading model'
                                  : 'Download model',
                              onPressed: _pullingOllamaModel || modelId.isEmpty
                                  ? null
                                  : () => _pullOllamaModel(
                                      modelOverride: modelId,
                                    ),
                              icon: _pullingOllamaModel
                                  ? const SizedBox(
                                      width: 18,
                                      height: 18,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                      ),
                                    )
                                  : const Icon(
                                      Icons.download_rounded,
                                      size: 19,
                                    ),
                            ),
                        ],
                      );
                    },
                  ),
                );
              },
            ),
          if (_pullingOllamaModel ||
              _ollamaPullError != null ||
              _ollamaPullMessage != null) ...[
            const SizedBox(height: 12),
            if (_pullingOllamaModel)
              const Row(
                children: [
                  SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  ),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Downloading through the local Ollama service. Large models may take several minutes.',
                    ),
                  ),
                ],
              ),
            if (_ollamaPullMessage != null)
              Text(
                _ollamaPullMessage!,
                style: const TextStyle(
                  color: MyAgentTokens.success,
                  fontWeight: FontWeight.w600,
                ),
              ),
            if (_ollamaPullError != null)
              Text(
                _ollamaPullError!,
                style: const TextStyle(
                  color: MyAgentTokens.danger,
                  fontWeight: FontWeight.w600,
                ),
              ),
          ],
          if (!_showDeviceMatchOnly) ...[
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                IconButton(
                  tooltip: 'Previous page',
                  onPressed: _searchingOnlineModels || _discoveryModelsPage == 0
                      ? null
                      : () =>
                            _searchOnlineModels(page: _discoveryModelsPage - 1),
                  icon: const Icon(Icons.chevron_left),
                ),
                const SizedBox(width: 16),
                Text(
                  'Page ${_discoveryModelsPage + 1}',
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(width: 16),
                IconButton(
                  tooltip: 'Next page',
                  onPressed: _searchingOnlineModels || !_discoveryHasNextPage
                      ? null
                      : () =>
                            _searchOnlineModels(page: _discoveryModelsPage + 1),
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
          ],
        ],
        if (_loadingOnlineDetailModelId != null)
          const LinearProgressIndicator(),
        if (detail != null) ...[
          const Divider(height: 24),
          Text(
            '${detail['model_id']} details',
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
          _statusRow('Pinned revision', detail['revision'].toString()),
          _statusRow(
            'Access',
            detail['gated'] == true
                ? 'Gated · Hugging Face approval required'
                : 'Public',
          ),
          _statusRow(
            'License',
            detail['license_id']?.toString() ?? 'Not provided',
          ),
          _statusRow(
            'Task',
            detail['pipeline_tag']?.toString() ?? 'Not specified',
          ),
          _statusRow('Downloads', detail['downloads']?.toString() ?? 'Unknown'),
          _statusRow(
            'Source',
            detail['source_url']?.toString() ?? 'Unavailable',
          ),
          _statusRow(
            'Provenance',
            detail['provenance_url']?.toString() ?? 'Unavailable',
          ),
          if (detail['description'] is String)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Text(detail['description'] as String),
            ),
          if (files.isEmpty)
            Text(
              packageType == 'whisper_cpp'
                  ? 'No root-level GGML Whisper model files were listed for this revision.'
                  : packageType == 'mlx_image'
                  ? 'No supported MLX image model files were listed for this revision.'
                  : packageType == 'gguf'
                  ? 'No GGUF files were listed for this revision.'
                  : 'No downloadable model package files with verified source digests were listed for this revision.',
            ),
          if (packageType == 'mlx_image' &&
              files.any((file) => file['downloadable'] != true))
            const Text(
              'Some supported files lack a verified digest or size. The complete package cannot be downloaded safely.',
              style: TextStyle(color: MyAgentTokens.warning),
            ),
          if ((packageType == 'mlx_image' &&
                  detail['image_files_truncated'] == true) ||
              (packageType == 'model_package' &&
                  detail['model_files_truncated'] == true))
            const Text(
              'This repository has more than 256 supported files. It cannot be downloaded as one package.',
              style: TextStyle(color: MyAgentTokens.warning),
            ),
          Builder(
            builder: (context) {
              final repo = detail['model_id']?.toString() ?? '';
              final task = _packageTasksByModel[repo];
              final active =
                  task != null &&
                  const {
                    'queued',
                    'running',
                    'cancelling',
                  }.contains(task['status']);
              final progress = task?['progress_percent'] is num
                  ? (task!['progress_percent'] as num).toDouble()
                  : null;
              final received = task?['bytes_received'] is int
                  ? task!['bytes_received'] as int
                  : 0;
              final total = task?['total_bytes'] is int
                  ? task!['total_bytes'] as int
                  : null;
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    '${files.where((f) => f['downloadable'] == true).length} ${packageType == 'mlx_image'
                        ? 'MLX model files'
                        : packageType == 'gguf'
                        ? 'GGUF files'
                        : 'model package files'} · one click downloads the complete pinned set',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  ...files.map(
                    (file) => ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(file['filename'].toString()),
                      subtitle: Text(
                        'Size: ${_humanBytes(file['size_bytes'])} · Digest: ${file['sha256']?.toString() ?? file['git_sha1']?.toString() ?? 'not provided'}',
                      ),
                      trailing: const Icon(
                        Icons.verified_user_outlined,
                        size: 18,
                      ),
                    ),
                  ),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: active
                        ? Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              SizedBox(
                                width: 52,
                                height: 52,
                                child: Stack(
                                  alignment: Alignment.center,
                                  children: [
                                    CircularProgressIndicator(
                                      value: progress == null
                                          ? null
                                          : (progress / 100).clamp(0.0, 1.0),
                                      strokeWidth: 3,
                                    ),
                                    Tooltip(
                                      message: progress == null
                                          ? 'Stop download · progress unavailable'
                                          : 'Stop download · ${progress.toStringAsFixed(0)}%',
                                      child: IconButton(
                                        tooltip: null,
                                        onPressed:
                                            _packageStoppingModels.contains(
                                              repo,
                                            )
                                            ? null
                                            : () =>
                                                  _stopHuggingFaceModelPackage(
                                                    repo,
                                                  ),
                                        icon: const Icon(
                                          Icons.stop_circle_outlined,
                                          size: 22,
                                        ),
                                        padding: EdgeInsets.zero,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 10),
                              Text(
                                progress == null
                                    ? 'Downloading · ${_humanBytes(received)}'
                                    : 'Downloading ${progress.toStringAsFixed(0)}% · ${_humanBytes(received)} / ${_humanBytes(total)}',
                              ),
                            ],
                          )
                        : FilledButton.icon(
                            onPressed:
                                repo.isEmpty ||
                                    _packageStartingModels.contains(repo) ||
                                    _managedStorage?['model_root_ready'] !=
                                        true ||
                                    files.isEmpty ||
                                    files.length > 256 ||
                                    (packageType == 'mlx_image' &&
                                        detail['image_files_truncated'] ==
                                            true) ||
                                    (packageType == 'model_package' &&
                                        detail['model_files_truncated'] ==
                                            true) ||
                                    (packageType == 'whisper_cpp'
                                        ? !files.any(
                                            (file) =>
                                                file['downloadable'] == true,
                                          )
                                        : files.any(
                                            (file) =>
                                                file['downloadable'] != true,
                                          ))
                                ? null
                                : () => _startHuggingFaceModelPackage(detail),
                            icon: _packageStartingModels.contains(repo)
                                ? const SizedBox(
                                    width: 16,
                                    height: 16,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                    ),
                                  )
                                : const Icon(Icons.download_outlined),
                            label: Text(
                              task?['status'] == 'completed'
                                  ? 'Downloaded'
                                  : const {
                                      'cancelled',
                                      'interrupted',
                                      'failed',
                                    }.contains(task?['status'])
                                  ? 'Resume'
                                  : packageType == 'whisper_cpp'
                                  ? 'Choose Whisper model file'
                                  : 'Download all',
                            ),
                          ),
                  ),
                ],
              );
            },
          ),
          const Text(
            'Resource estimates are advisory. Actual memory use depends on quantization, context length and runtime overhead.',
            style: TextStyle(color: MyAgentTokens.textSecondary),
          ),
        ],
      ],
    );
  }

  Widget _huggingFaceDownloadSection() {
    final review = _reviewedArtifact;
    final reviewComplete = review?['review_metadata_complete'] == true;
    final modelStorageReady = _managedStorage?['model_root_ready'] == true;
    return _section('Download a model artifact', [
      const Text(
        'Downloads one selected file from a pinned Hugging Face commit. After digest verification, add the downloaded GGUF through Settings → Providers → Add Local AI Providers, then select it in the main chat composer. A configured compatible llama.cpp executable is still required.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      if (!modelStorageReady) ...[
        const SizedBox(height: 8),
        const Text(
          'Set up app-managed storage above before downloading. Model downloads stay disabled until the private model directory is ready.',
          style: TextStyle(color: MyAgentTokens.warning),
        ),
      ],
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('hf-model-repo-id'),
        controller: _repoController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Repository ID',
          hintText: 'organization/model',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-revision'),
        controller: _revisionController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Immutable commit SHA',
          hintText: '40-character commit SHA',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-filename'),
        controller: _filenameController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(
          labelText: 'Exact artifact filename',
          hintText: 'model.gguf',
        ),
        autocorrect: false,
      ),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          key: const ValueKey<String>('hf-model-review-button'),
          onPressed: _reviewingArtifact || _downloadingArtifact
              ? null
              : _reviewArtifact,
          icon: _reviewingArtifact
              ? const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Icon(Icons.fact_check_outlined),
          label: Text(
            _reviewingArtifact ? 'Reviewing source…' : 'Review source metadata',
          ),
        ),
      ),
      if (review != null) ...[
        const Divider(height: 24),
        _statusRow('Pinned repository', '${review['model_id']}'),
        _statusRow('Commit SHA', '${review['revision']}'),
        _statusRow('Filename', '${review['artifact_filename']}'),
        _statusRow(
          'Expected SHA-256',
          '${review['expected_sha256'] ?? 'Unavailable'}',
        ),
        _statusRow('License', '${review['license_id'] ?? 'Not provided'}'),
        _statusRow('Source', '${review['source_url'] ?? 'Unavailable'}'),
        _statusRow(
          'Provenance',
          '${review['provenance_url'] ?? 'Unavailable'}',
        ),
        if (reviewComplete)
          CheckboxListTile(
            key: const ValueKey<String>('hf-model-download-consent'),
            contentPadding: EdgeInsets.zero,
            value: _downloadConsent,
            onChanged: _downloadingArtifact
                ? null
                : (value) => setState(() => _downloadConsent = value == true),
            title: const Text(
              'I reviewed this exact artifact and explicitly consent to downloading it.',
            ),
            subtitle: const Text(
              'The backend rechecks the pinned source metadata and digest before saving.',
            ),
            controlAffinity: ListTileControlAffinity.leading,
          )
        else
          const Text(
            'Source review is incomplete. Download is disabled because a verified SHA-256 or required metadata is missing.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        if (_downloadingArtifact)
          Row(
            children: [
              SizedBox(
                width: 48,
                height: 48,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    CircularProgressIndicator(
                      value: _artifactDownloadProgressPercent == null
                          ? null
                          : _artifactDownloadProgressPercent! / 100,
                      strokeWidth: 3,
                    ),
                    IconButton(
                      tooltip: _cancellingArtifactDownload
                          ? 'Cancelling download'
                          : 'Stop download',
                      onPressed: _cancellingArtifactDownload
                          ? null
                          : _cancelReviewedArtifactDownload,
                      icon: const Icon(Icons.stop_circle_outlined, size: 22),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints.tightFor(
                        width: 32,
                        height: 32,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  _artifactDownloadProgressPercent == null
                      ? 'Downloading… ${_humanBytes(_artifactDownloadBytesReceived)} received'
                      : 'Downloading… $_artifactDownloadProgressPercent% '
                            '(${_humanBytes(_artifactDownloadBytesReceived)} / ${_humanBytes(_artifactDownloadTotalBytes)})',
                ),
              ),
            ],
          )
        else
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.icon(
              key: const ValueKey<String>('hf-model-download-button'),
              onPressed: modelStorageReady && reviewComplete && _downloadConsent
                  ? _downloadReviewedArtifact
                  : null,
              icon: const Icon(Icons.download_outlined),
              label: const Text('Download reviewed artifact'),
            ),
          ),
      ],
      if (_artifactMessage != null) ...[
        const SizedBox(height: 8),
        Text(
          _artifactMessage!,
          style: const TextStyle(color: MyAgentTokens.textSecondary),
        ),
      ],
      if (_artifactError != null) ...[
        const SizedBox(height: 8),
        Text(
          _artifactError!,
          style: const TextStyle(color: MyAgentTokens.danger),
        ),
      ],
    ]);
  }

  Future<void> _refreshLocalOllamaModels() async {
    if (_checkingLocalOllama) return;
    setState(() {
      _checkingLocalOllama = true;
      _localOllamaError = null;
    });
    try {
      final models = await NativeInferenceService.listLocalOllamaModels();
      if (!mounted) return;
      setState(() => _localOllamaModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _localOllamaModels = const [];
        _localOllamaError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _checkingLocalOllama = false);
    }
  }

  Future<void> _refreshManagedWhisperModels() async {
    if (!mounted || _loadingWhisperModels) return;
    setState(() {
      _loadingWhisperModels = true;
      _whisperError = null;
    });
    try {
      final models = await NativeInferenceService.listManagedWhisperModels();
      if (!mounted) return;
      final availableIds = models
          .map((model) => model['model_id'])
          .whereType<String>()
          .toSet();
      setState(() {
        _managedWhisperModels = models;
        if (_selectedWhisperModelId != null &&
            !availableIds.contains(_selectedWhisperModelId)) {
          _selectedWhisperModelId = null;
        }
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _managedWhisperModels = const [];
        _selectedWhisperModelId = null;
        _whisperError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _loadingWhisperModels = false);
    }
  }

  Future<void> _pickWhisperAudio() async {
    if (_transcribingWhisper) return;
    try {
      final picked = await FilePicker.pickFile(
        type: FileType.custom,
        allowedExtensions: const ['wav', 'mp3', 'flac', 'ogg'],
      );
      if (!mounted || picked == null) return;
      final path = picked.path;
      if (path == null || path.isEmpty) {
        setState(
          () => _whisperError =
              'The selected audio file has no readable local path.',
        );
        return;
      }
      setState(() {
        _selectedWhisperAudio = File(path);
        _whisperError = null;
        _whisperTranscript = null;
      });
    } catch (exception) {
      if (mounted) setState(() => _whisperError = exception.toString());
    }
  }

  Future<void> _transcribeWhisperAudio() async {
    final modelId = _selectedWhisperModelId;
    final audioFile = _selectedWhisperAudio;
    if (_transcribingWhisper || modelId == null || audioFile == null) return;
    setState(() {
      _transcribingWhisper = true;
      _whisperError = null;
      _whisperTranscript = null;
    });
    try {
      final result = await NativeInferenceService.transcribeManagedWhisper(
        modelId: modelId,
        audioFile: audioFile,
      );
      if (!mounted) return;
      setState(() => _whisperTranscript = result['text'] as String);
    } catch (exception) {
      if (mounted) setState(() => _whisperError = exception.toString());
    } finally {
      if (mounted) setState(() => _transcribingWhisper = false);
    }
  }

  Future<void> _refreshImageGenerationModels() async {
    if (_loadingImageGenerationModels) return;
    setState(() {
      _loadingImageGenerationModels = true;
      _imageGenerationError = null;
    });
    try {
      final response =
          await NativeInferenceService.listDownloadedImageGenerationModels();
      final rawModels = response['models'];
      if (rawModels is! List) {
        throw const FormatException('Image model inventory is malformed.');
      }
      final models = rawModels
          .whereType<Map>()
          .map((model) => Map<String, dynamic>.from(model))
          .where(
            (model) =>
                model['repo_id'] is String &&
                model['revision'] is String &&
                model['downloaded'] == true,
          )
          .toList(growable: false);
      if (!mounted) return;
      setState(() => _imageGenerationModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _imageGenerationModels = const [];
        _imageGenerationError =
            'Could not refresh image model inventory: $exception';
      });
    } finally {
      if (mounted) setState(() => _loadingImageGenerationModels = false);
    }
  }

  Future<void> _activateImageGenerationModel(
    String repoId,
    String revision,
  ) async {
    final key = '$repoId@$revision';
    if (_imageGenerationActivating.contains(key)) return;
    setState(() {
      _imageGenerationActivating.add(key);
      _imageGenerationError = null;
      _imageGenerationMessage = null;
    });
    try {
      final result = await NativeInferenceService.activateImageGenerationModel(
        repoId: repoId,
        revision: revision,
      );
      final activation = result['activation'];
      if (activation is! Map ||
          result['capability_state'] != 'declared' ||
          result['generation_enabled'] != false ||
          result['model_loaded'] != false) {
        throw const FormatException(
          'Image activation response violates the declared-capability contract.',
        );
      }
      if (!mounted) return;
      setState(() {
        _imageGenerationActivations[key] = Map<String, dynamic>.from(
          activation,
        );
        _imageGenerationMessage =
            'Model activated for this Backend session. A successful local generation is still required to verify capability.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(
        () =>
            _imageGenerationError = 'Image model activation failed: $exception',
      );
    } finally {
      if (mounted) setState(() => _imageGenerationActivating.remove(key));
    }
  }

  Future<void> _refreshManagedModels() async {
    if (_loadingModels) return;
    setState(() => _loadingModels = true);
    try {
      final inventory =
          await NativeInferenceService.listManagedModelInventory();
      if (!mounted) return;
      setState(() {
        _managedModels = inventory['models'] ?? const [];
        _managedProjectors = inventory['projectors'] ?? const [];
      });
    } catch (_) {
      // Keep the current downloaded-model inventory when refresh fails.
    } finally {
      if (mounted) setState(() => _loadingModels = false);
    }
  }

  Widget _hardwareTuningSection({required Map<String, dynamic> system}) {
    final metalSupported = system['metal_supported'] == true;
    final processorCount = Platform.numberOfProcessors.clamp(1, 64);
    final dirty = _hasUnsavedTuningChanges(metalSupported: metalSupported);
    final displayedTuning = dirty
        ? _currentTuning(metalSupported: metalSupported)
        : _savedTuning;
    final threads = ((processorCount * _hardwareBudgetPercent) / 100)
        .round()
        .clamp(1, 64);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_loadingTuning) const LinearProgressIndicator(),
        _section('Inference target', [
          _statusRow(
            'Metal support',
            metalSupported ? 'Detected by backend' : 'Not reported by backend',
            color: metalSupported
                ? MyAgentTokens.success
                : MyAgentTokens.warning,
          ),
          const SizedBox(height: 10),
          DropdownButtonFormField<String>(
            initialValue: _hardwareTarget,
            decoration: const InputDecoration(
              labelText: 'Inference hardware',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(
                value: 'auto',
                child: Text('Automatic (recommended)'),
              ),
              DropdownMenuItem(value: 'cpu', child: Text('CPU only')),
              DropdownMenuItem(
                value: 'gpu',
                child: Text('GPU / Metal offload layers'),
              ),
            ],
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _hardwareTarget = value ?? 'auto';
                    _tuningMessage = null;
                  }),
          ),
          if (_hardwareTarget == 'gpu' && !metalSupported)
            const Padding(
              padding: EdgeInsets.only(top: 8),
              child: Text(
                'The backend has not reported Metal support. GPU offload is not confirmed on this device.',
                style: TextStyle(color: MyAgentTokens.warning),
              ),
            ),
          if (_hardwareTarget == 'gpu') ...[
            const SizedBox(height: 10),
            Text('GPU offload layers: $_gpuLayers'),
            Slider(
              value: _gpuLayers.toDouble(),
              min: 1,
              max: 999,
              divisions: 998,
              label: _gpuLayers.toString(),
              onChanged: _loadingTuning
                  ? null
                  : (value) => setState(() {
                      _gpuLayers = value.round();
                      _tuningMessage = null;
                    }),
            ),
          ],
          const Text(
            'Engine installation is intentionally unavailable in this build. This panel configures the existing bundled llama.cpp runtime; it does not install drivers or third-party engines.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
        ]),
        _section('Resource budget', [
          Text(
            'CPU thread budget: $_hardwareBudgetPercent% · $threads of $processorCount logical processors',
          ),
          Slider(
            value: _hardwareBudgetPercent.toDouble(),
            min: 10,
            max: 100,
            divisions: 18,
            label: '$_hardwareBudgetPercent%',
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _hardwareBudgetPercent = value.round();
                    _tuningMessage = null;
                  }),
          ),
          const Text(
            'Approximate thread allocation, not an operating-system CPU quota. GPU memory and total system load can still limit performance.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
          const SizedBox(height: 10),
          Text('Context window: $_contextSize tokens'),
          Slider(
            value: _contextSize.toDouble(),
            min: 512,
            max: 16384,
            divisions: 31,
            label: _contextSize.toString(),
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _contextSize = value.round();
                    _tuningMessage = null;
                  }),
          ),
        ]),
        _section('Response behavior', [
          DropdownButtonFormField<String>(
            initialValue: _responseProfile,
            decoration: const InputDecoration(
              labelText: 'Optimization profile',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(
                value: 'fast',
                child: Text('Fast response · lower token budget'),
              ),
              DropdownMenuItem(
                value: 'balanced',
                child: Text('Balanced · default'),
              ),
              DropdownMenuItem(
                value: 'reasoning',
                child: Text('Complex reasoning · larger token budget'),
              ),
            ],
            onChanged: _loadingTuning
                ? null
                : (value) => setState(() {
                    _responseProfile = value ?? 'balanced';
                    _tuningMessage = null;
                  }),
          ),
          const SizedBox(height: 8),
          _statusRow('Effective threads', displayedTuning.threads.toString()),
          _statusRow(
            'Effective GPU layers',
            displayedTuning.effectiveGpuLayers.toString(),
          ),
          _statusRow(
            'Effective context size',
            displayedTuning.effectiveContextSize.toString(),
          ),
          _statusRow(
            'Effective token budget',
            displayedTuning.maxTokens.toString(),
          ),
          const SizedBox(height: 8),
          const Text(
            'Saved settings are passed to llama.cpp on each subsequent local GGUF generation request. Ollama uses a separate runtime and is not controlled by these GGUF-specific parameters.',
            style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
          ),
        ]),
        if (_tuningError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Text(
              _tuningError!,
              style: const TextStyle(color: MyAgentTokens.danger),
            ),
          ),
        if (_tuningMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Text(
              _tuningMessage!,
              style: const TextStyle(color: MyAgentTokens.success),
            ),
          ),
        Row(
          children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: dirty && !_savingTuning && !_loadingTuning
                    ? _discardHardwareTuning
                    : null,
                icon: const Icon(Icons.undo_rounded),
                label: const Text('Discard changes'),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: FilledButton.icon(
                onPressed: dirty && !_savingTuning && !_loadingTuning
                    ? () => _saveHardwareTuning(metalSupported: metalSupported)
                    : null,
                icon: _savingTuning
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.save_rounded),
                label: Text(_savingTuning ? 'Saving…' : 'Save Changes'),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Text(
          dirty
              ? 'Unsaved changes'
              : 'No pending changes · current settings apply to the next GGUF request',
          style: TextStyle(
            color: dirty ? MyAgentTokens.warning : MyAgentTokens.success,
            fontSize: 12,
          ),
        ),
      ],
    );
  }

  String _humanBytes(dynamic raw) {
    if (raw is! num || raw < 0) return 'Unknown';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    var value = raw.toDouble();
    var unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit++;
    }
    return '${value.toStringAsFixed(unit == 0 ? 0 : 1)} ${units[unit]}';
  }

  Widget _statusRow(String label, String value, {Color? color}) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 7),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          flex: 2,
          child: Text(
            label,
            style: const TextStyle(
              color: MyAgentTokens.textSecondary,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          flex: 3,
          child: SelectableText(
            value,
            style: TextStyle(
              color: color ?? MyAgentTokens.textPrimary,
              fontWeight: FontWeight.w500,
            ),
          ),
        ),
      ],
    ),
  );

  Widget _statusGrid(List<Widget> rows) => LayoutBuilder(
    builder: (context, constraints) {
      final columns = constraints.maxWidth >= 760 ? 2 : 1;
      return GridView.count(
        crossAxisCount: columns,
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        crossAxisSpacing: 34,
        mainAxisSpacing: 2,
        childAspectRatio: columns == 2 ? 10.5 : 5.8,
        children: rows,
      );
    },
  );

  Widget _section(
    String title,
    List<Widget> children, {
    bool showTitle = true,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 28),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (showTitle)
          Padding(
            padding: const EdgeInsets.only(left: 2, bottom: 16),
            child: Text(
              title,
              style: const TextStyle(
                color: MyAgentTokens.textPrimary,
                fontSize: 22,
                fontWeight: FontWeight.w800,
                letterSpacing: -0.35,
              ),
            ),
          ),
        ...children,
      ],
    ),
  );

  Widget _hardwareAndModelTuningPage({required Map<String, dynamic> system}) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _section('Hardware specifications', [
          _statusGrid([
            _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
            _statusRow(
              'Architecture',
              '${system['architecture'] ?? 'Unknown'}',
            ),
            _statusRow('Processor', '${system['processor'] ?? 'Unknown'}'),
            _statusRow(
              'Accelerator',
              '${system['accelerator'] ?? 'Not detected'}',
            ),
            _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
            _statusRow(
              'Available RAM',
              _humanBytes(system['available_ram_bytes']),
            ),
            _statusRow(
              'Available storage on app volume',
              _humanBytes(system['available_storage_bytes']),
            ),
            _statusRow(
              'Reported accelerator memory (total)',
              _humanBytes(system['accelerator_memory_bytes']),
            ),
            _statusRow(
              'Available accelerator memory',
              _humanBytes(system['available_device_memory_bytes']),
            ),
          ]),
        ]),
        const SizedBox(height: 14),
        _hardwareTuningSection(system: system),
      ],
    );
  }

  Widget _systemAndEnginesSection({
    required Map<String, dynamic> runtime,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    final activeRuntime = _runtimeActivationStatus?['active_runtime'];
    final whisperRuntimeActive =
        activeRuntime is Map && activeRuntime['runtime_id'] == 'whisper.cpp';
    return _section('System & Inference Engines', [
      if (error != null) ...[
        Text(error!, style: const TextStyle(color: MyAgentTokens.danger)),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton.icon(
            onPressed: loading ? null : _refresh,
            icon: const Icon(Icons.refresh),
            label: const Text('Retry'),
          ),
        ),
        const Divider(height: 28),
      ],
      const Text(
        'Runtime status',
        style: TextStyle(fontWeight: FontWeight.w700),
      ),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow(
          'Runtime',
          runtimeReady
              ? 'Ready for generation'
              : runtimeVerified
              ? 'Verified; generation not yet proven'
              : 'Not bundled/verified',
          color: runtimeReady || runtimeVerified
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        _statusRow('Runtime reason', '${runtime['reason_code'] ?? 'UNKNOWN'}'),
        if (runtime['reason'] is String)
          _statusRow('Details', runtime['reason'] as String),
        _statusRow(
          'GGUF runtime',
          runtimeReady
              ? 'Real generation smoke test passed'
              : runtimeVerified
              ? 'Integrity verified; real generation pending'
              : 'Bundled engine verification pending',
          color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning,
        ),
        _statusRow(
          'Managed engine installation',
          acquisitionEnabled
              ? 'Legacy signed-candidate path configured'
              : 'Direct upstream candidate integration pending',
          color: acquisitionEnabled
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        _statusRow(
          'Ollama service',
          _checkingLocalOllama
              ? 'Checking local service…'
              : _localOllamaError != null
              ? 'Not reachable'
              : 'Available (${_localOllamaModels.length} model(s))',
          color: !_checkingLocalOllama && _localOllamaError == null
              ? MyAgentTokens.success
              : MyAgentTokens.warning,
        ),
        if (_localOllamaModels.isNotEmpty)
          _statusRow(
            'Installed Ollama models',
            _localOllamaModels.map((model) => model['model_id']).join(', '),
          ),
      ]),
      if (_runtimeHandoffModelId != null) ...[
        const SizedBox(height: 14),
        Card(
          key: const ValueKey('managed-runtime-compatibility-review'),
          color: MyAgentTokens.surface,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Managed Runtime compatibility',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                Text(
                  'Model: ${_runtimeHandoffSourceModelId ?? _runtimeHandoffModelId} · Task: ${_runtimeHandoffTask ?? 'not identified'}',
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 12,
                  ),
                ),
                if (_checkingRuntimeCompatibility)
                  const Padding(
                    padding: EdgeInsets.only(top: 8),
                    child: LinearProgressIndicator(),
                  ),
                if (_runtimeConsentMessage != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _runtimeConsentMessage!,
                      style: const TextStyle(
                        color: MyAgentTokens.textSecondary,
                        fontSize: 12,
                      ),
                    ),
                  ),
                if (_runtimeConsentError != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _runtimeConsentError!,
                      style: const TextStyle(
                        color: MyAgentTokens.danger,
                        fontSize: 12,
                      ),
                    ),
                  ),
                if (_runtimeCompatibility?['installable'] == true)
                  Padding(
                    padding: const EdgeInsets.only(top: 10),
                    child: OutlinedButton.icon(
                      key: const ValueKey('review-managed-runtime-candidates'),
                      onPressed:
                          _checkingRuntimeCompatibility ||
                              _reviewingRuntimeCandidates
                          ? null
                          : _reviewRuntimeCandidates,
                      icon: _reviewingRuntimeCandidates
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.verified_user_outlined),
                      label: const Text('Review signed Runtime candidates'),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ],
      const SizedBox(height: 14),
      ManagedWhisperAsrSection(
        models: _managedWhisperModels,
        selectedModelId: _selectedWhisperModelId,
        audioFileName: _selectedWhisperAudio?.path
            .split(Platform.pathSeparator)
            .last,
        loadingModels: _loadingWhisperModels,
        busy: _transcribingWhisper,
        runtimeActive: whisperRuntimeActive,
        error: _whisperError,
        response: _whisperTranscript,
        onRefresh: _refreshManagedWhisperModels,
        onSelectModel: (value) => setState(() {
          _selectedWhisperModelId = value;
          _whisperTranscript = null;
        }),
        onPickAudio: _pickWhisperAudio,
        onTranscribe: _transcribeWhisperAudio,
      ),
      const SizedBox(height: 14),
      if (_runtimeCompatibility?['model_ready'] == true &&
          _runtimeCompatibility?['readiness'] == 'ready' &&
          _runtimeCompatibility?['inference_adapter_available'] == true &&
          _runtimeHandoffTask == 'text_generation' &&
          _runtimeHandoffModelId != null &&
          _runtimeCompatibility?['model'] is Map &&
          (_runtimeCompatibility!['model'] as Map)['format'] == 'gguf' &&
          _runtimeActivationStatus?['active_runtime'] is Map)
        Padding(
          padding: const EdgeInsets.only(top: 14),
          child: ManagedRuntimeInferenceSection(
            key: ValueKey(
              'managed-runtime-inference-${_runtimeHandoffSourceModelId ?? _runtimeHandoffModelId}',
            ),
            modelId: _runtimeHandoffSourceModelId ?? _runtimeHandoffModelId!,
            task: _runtimeHandoffTask!,
            runtimeId:
                (_runtimeActivationStatus!['active_runtime']
                        as Map)['runtime_id']
                    as String,
            runtimeVersion:
                (_runtimeActivationStatus!['active_runtime'] as Map)['version']
                    as String,
            busy: _managedRuntimeInferenceBusy,
            error: _managedRuntimeInferenceError,
            response: _managedRuntimeInferenceResponse,
            onGenerate: _generateManagedRuntimeModel,
          ),
        ),
      const SizedBox(height: 14),
      const Divider(height: 28),
      if (_runtimeActivationStatus != null) ...[
        const SizedBox(height: 14),
        Card(
          key: const ValueKey('runtime-activation-panel'),
          color: MyAgentTokens.surface,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Managed Runtime Activation',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 6),
                Text(
                  (_runtimeActivationStatus!['active_runtime'] is Map)
                      ? 'Active: ${(_runtimeActivationStatus!['active_runtime'] as Map)['runtime_id']} · ${(_runtimeActivationStatus!['active_runtime'] as Map)['version']}'
                      : 'No managed runtime is active.',
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 12,
                  ),
                ),
                if (_runtimeActivationError != null)
                  Text(
                    _runtimeActivationError!,
                    style: const TextStyle(
                      color: MyAgentTokens.danger,
                      fontSize: 12,
                    ),
                  ),
                if (_runtimeActivationMessage != null)
                  Text(
                    _runtimeActivationMessage!,
                    style: const TextStyle(
                      color: MyAgentTokens.textSecondary,
                      fontSize: 12,
                    ),
                  ),
                for (final installed in _installedRuntimeCandidates)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Row(
                      children: [
                        Expanded(
                          child: Text(
                            '${installed['runtime_id']} · ${installed['version']}',
                          ),
                        ),
                        OutlinedButton(
                          onPressed: _runtimeActivationBusy
                              ? null
                              : () => _activateInstalledRuntime(installed),
                          child: const Text('Activate'),
                        ),
                      ],
                    ),
                  ),
                if (_runtimeActivationStatus!['rollback_available'] == true)
                  Align(
                    alignment: Alignment.centerRight,
                    child: OutlinedButton(
                      onPressed: _runtimeActivationBusy
                          ? null
                          : _rollbackManagedRuntime,
                      child: const Text('Roll back'),
                    ),
                  ),
                if (_runtimeActivationBusy) const LinearProgressIndicator(),
              ],
            ),
          ),
        ),
      ],
      BundledInferenceEnginesSection(
        installedRuntimes: List<Map<String, dynamic>>.unmodifiable(
          _installedRuntimeCandidates,
        ),
        installedInventoryAvailable: _runtimeInventoryAvailable,
        activeRuntime: _runtimeActivationStatus?['active_runtime'] is Map
            ? Map<String, dynamic>.from(
                _runtimeActivationStatus!['active_runtime'] as Map,
              )
            : null,
        installableRuntimeIds: _installableRuntimeIds(),
        standaloneReviewRuntimeIds: _standaloneReviewRuntimeIds(),
        focusRuntimeId: _focusedRuntimeId,
        onInstallRuntime: (runtimeId) => runtimeId == 'openvino'
            ? _reviewOpenVinoRuntime()
            : runtimeId == 'mlx-lm'
            ? _installMlxLmRuntime()
            : runtimeId == 'diffusers'
            ? _reviewDiffusersDirectPyPiRuntime()
            : _reviewRuntimeCandidates(runtimeId: runtimeId),
        runtimeConsentCandidates: _runtimeConsentCandidates,
        reviewRuntimeId: _runtimeConsentRuntimeFilter,
        reviewingRuntime: _reviewingRuntimeCandidates,
        pendingReviewIds: Set<String>.unmodifiable(_runtimeConsentPending),
        installOperation: _runtimeInstallOperation,
        installCancelling: _runtimeInstallCancelling,
        installError: _runtimeConsentRuntimeFilter == null
            ? null
            : _runtimeConsentError,
        installMessage: _runtimeConsentRuntimeFilter == null
            ? null
            : _runtimeConsentMessage,
        onDecideRuntimeCandidate: _decideRuntimeCandidate,
        onCancelInstall: _cancelRuntimeInstallOperation,
      ),
    ], showTitle: false);
  }

  int _selectedNavigationIndex = 3;
  int _hardwareBudgetPercent = 70;
  int _gpuLayers = 32;
  int _contextSize = 4096;
  String _hardwareTarget = 'cpu';
  String _responseProfile = 'balanced';

  Widget _systemAndInferenceEnginesPage({
    required Map<String, dynamic> runtime,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 14),
        _runtimeStorageSection(),
        const SizedBox(height: 14),
        _systemAndEnginesSection(
          runtime: runtime,
          runtimeVerified: runtimeVerified,
          runtimeReady: runtimeReady,
          acquisitionEnabled: acquisitionEnabled,
        ),
      ],
    );
  }

  Widget _navigationRail() {
    const labels = <String>[
      'System & Inference Engines',
      'Hardware & Model Tuning',
      'Model Storage',
      'Discovery Models',
      'Downloaded Models',
    ];
    const icons = <IconData>[
      Icons.extension_rounded,
      Icons.memory_rounded,
      Icons.storage_rounded,
      Icons.search_rounded,
      Icons.download_for_offline_rounded,
    ];

    return Container(
      width: 76,
      padding: const EdgeInsets.symmetric(vertical: 18),
      color: Colors.transparent,
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          for (var index = 0; index < labels.length; index++)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 6),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  boxShadow: _selectedNavigationIndex == index
                      ? [
                          BoxShadow(
                            color: MyAgentTokens.primary.withValues(
                              alpha: 0.38,
                            ),
                            blurRadius: 16,
                          ),
                        ]
                      : null,
                ),
                child: Tooltip(
                  message: labels[index],
                  child: Semantics(
                    button: true,
                    selected: _selectedNavigationIndex == index,
                    label: labels[index],
                    child: IconButton(
                      key: ValueKey<String>('local-ai-navigation-$index'),
                      onPressed: () => setState(() {
                        _selectedNavigationIndex = index;
                        _focusedRuntimeId = null;
                      }),
                      icon: index == 3
                          ? Stack(
                              clipBehavior: Clip.none,
                              children: [
                                Icon(icons[index], size: 20),
                                Positioned(
                                  top: -4,
                                  right: -5,
                                  child: Icon(
                                    Icons.auto_awesome_rounded,
                                    size: 10,
                                  ),
                                ),
                              ],
                            )
                          : Icon(icons[index], size: 19),
                      style: IconButton.styleFrom(
                        fixedSize: const Size(42, 42),
                        backgroundColor: _selectedNavigationIndex == index
                            ? MyAgentTokens.primary.withValues(alpha: 0.22)
                            : Colors.transparent,
                        foregroundColor: _selectedNavigationIndex == index
                            ? MyAgentTokens.primaryBright
                            : MyAgentTokens.textSecondary,
                        shape: const CircleBorder(),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _pageContent({
    required Map<String, dynamic> runtime,
    required Map<String, dynamic> system,
    required bool runtimeVerified,
    required bool runtimeReady,
    required bool acquisitionEnabled,
  }) {
    switch (_selectedNavigationIndex) {
      case 0:
        return _systemAndInferenceEnginesPage(
          runtime: runtime,
          runtimeVerified: runtimeVerified,
          runtimeReady: runtimeReady,
          acquisitionEnabled: acquisitionEnabled,
        );
      case 1:
        return _hardwareAndModelTuningPage(system: system);
      case 2:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [_managedStorageSection()],
        );
      case 3:
        if (_searchingOnlineModels || _loadingRecommendations) {
          return SizedBox(
            height: 560,
            child: Center(
              child: CircularProgressIndicator(
                color: MyAgentTokens.primaryBright,
              ),
            ),
          );
        }
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _onlineModelCatalogSection(),
            if (_catalogSource == 'hugging_face' &&
                _repoController.text.trim().isNotEmpty)
              _huggingFaceDownloadSection(),
          ],
        );
      case 4:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [_downloadedModelsSection()],
        );
      default:
        return const SizedBox.shrink();
    }
  }

  Widget _providerSelector() => PopupMenuButton<String>(
    tooltip: 'Filter model library',
    position: PopupMenuPosition.under,
    offset: const Offset(0, 8),
    color: MyAgentTokens.surfaceRaised,
    elevation: 10,
    style: const ButtonStyle(
      overlayColor: WidgetStatePropertyAll(Colors.transparent),
      splashFactory: NoSplash.splashFactory,
    ),
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(16),
      side: const BorderSide(color: MyAgentTokens.glassBorder),
    ),
    constraints: const BoxConstraints(minWidth: 184, maxWidth: 200),
    onSelected: (source) {
      if (source == _catalogSource || _searchingOnlineModels) return;
      setState(() {
        _catalogSource = source;
        _onlineModels = const [];
        _discoveryModelsPage = 0;
        _discoveryHasNextPage = false;
        _huggingFaceDiscoveryCursors = [null];
        _recommendationsPage = 0;
        _onlineModelDetail = null;
      });
      if (_catalogQueryController.text.trim().length >= 2) {
        _searchOnlineModels();
      }
    },
    itemBuilder: (context) => [
      PopupMenuItem<String>(
        value: 'hugging_face',
        height: 44,
        child: Text(
          'Hugging Face',
          style: TextStyle(
            color: _catalogSource == 'hugging_face'
                ? MyAgentTokens.primary
                : MyAgentTokens.textPrimary,
            fontWeight: _catalogSource == 'hugging_face'
                ? FontWeight.w700
                : FontWeight.w500,
          ),
        ),
      ),
      PopupMenuItem<String>(
        value: 'ollama',
        height: 44,
        child: Text(
          'Ollama Library',
          style: TextStyle(
            color: _catalogSource == 'ollama'
                ? MyAgentTokens.primary
                : MyAgentTokens.textPrimary,
            fontWeight: _catalogSource == 'ollama'
                ? FontWeight.w700
                : FontWeight.w500,
          ),
        ),
      ),
    ],
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          _catalogSource == 'ollama' ? 'Ollama Library' : 'Hugging Face',
          style: const TextStyle(
            color: MyAgentTokens.textSecondary,
            fontSize: 12,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(width: 8),
        const Icon(
          Icons.filter_list_rounded,
          size: 20,
          color: MyAgentTokens.textPrimary,
        ),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) {
    final runtime = status?['runtime'] is Map
        ? Map<String, dynamic>.from(status!['runtime'] as Map)
        : const <String, dynamic>{};
    final system = status?['system'] is Map
        ? Map<String, dynamic>.from(status!['system'] as Map)
        : const <String, dynamic>{};
    final runtimeVerified = runtime['supported'] == true;
    final runtimeReady = runtime['ready_for_generation'] == true;
    final acquisitionEnabled = status?['runtime_acquisition_enabled'] == true;

    return Theme(
      data: Theme.of(context).copyWith(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: Colors.transparent,
        colorScheme: ColorScheme.fromSeed(
          seedColor: MyAgentTokens.primary,
          brightness: Brightness.dark,
        ),
        textTheme: Theme.of(context).textTheme.apply(
          bodyColor: MyAgentTokens.textPrimary,
          displayColor: MyAgentTokens.textPrimary,
        ),
      ),
      child: MyAgentBackdrop(
        child: Scaffold(
          backgroundColor: Colors.transparent,
          body: SafeArea(
            child: loading && status == null
                ? const Center(child: CircularProgressIndicator())
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _navigationRail(),
                      Expanded(
                        child: LayoutBuilder(
                          builder: (context, constraints) {
                            return SingleChildScrollView(
                              padding: EdgeInsets.fromLTRB(
                                constraints.maxWidth > 1150 ? 48 : 28,
                                18,
                                constraints.maxWidth > 1150 ? 50 : 28,
                                40,
                              ),
                              child: Center(
                                child: ConstrainedBox(
                                  constraints: const BoxConstraints(
                                    maxWidth: 1450,
                                  ),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.stretch,
                                    children: [
                                      Padding(
                                        padding: const EdgeInsets.only(
                                          bottom: 30,
                                        ),
                                        child: Row(
                                          children: [
                                            IconButton(
                                              key: const ValueKey<String>(
                                                'local-ai-setup-back-button',
                                              ),
                                              tooltip: 'Back to MyAgent',
                                              onPressed: () => Navigator.of(
                                                context,
                                              ).maybePop(),
                                              icon: const Icon(
                                                Icons.arrow_back_rounded,
                                              ),
                                              color: MyAgentTokens.textPrimary,
                                            ),
                                            const SizedBox(width: 12),
                                            Expanded(
                                              child: Text(
                                                _selectedNavigationIndex == 0
                                                    ? 'System & Inference Engines'
                                                    : _selectedNavigationIndex ==
                                                          1
                                                    ? 'Hardware & Model Tuning'
                                                    : _selectedNavigationIndex ==
                                                          2
                                                    ? 'Model Storage'
                                                    : _selectedNavigationIndex ==
                                                          3
                                                    ? 'Discovery models'
                                                    : 'Downloaded models',
                                                style: const TextStyle(
                                                  color:
                                                      MyAgentTokens.textPrimary,
                                                  fontSize: 27,
                                                  fontWeight: FontWeight.w800,
                                                  letterSpacing: -0.5,
                                                ),
                                              ),
                                            ),
                                            if (_selectedNavigationIndex ==
                                                3) ...[
                                              _providerSelector(),
                                              if (_catalogSource ==
                                                  'hugging_face') ...[
                                                const SizedBox(width: 10),
                                                FilledButton.icon(
                                                  key: const ValueKey<String>(
                                                    'hugging-face-connect-toggle',
                                                  ),
                                                  onPressed:
                                                      _connectingHuggingFace
                                                      ? null
                                                      : _huggingFaceTokenConfigured
                                                      ? _deleteHuggingFaceCredential
                                                      : _connectHuggingFace,
                                                  icon: _connectingHuggingFace
                                                      ? const SizedBox(
                                                          width: 14,
                                                          height: 14,
                                                          child:
                                                              CircularProgressIndicator(
                                                                strokeWidth: 2,
                                                              ),
                                                        )
                                                      : Icon(
                                                          _huggingFaceTokenConfigured
                                                              ? Icons
                                                                    .link_off_rounded
                                                              : Icons
                                                                    .link_rounded,
                                                          size: 17,
                                                        ),
                                                  label: Text(
                                                    _connectingHuggingFace
                                                        ? 'Connecting…'
                                                        : _huggingFaceTokenConfigured
                                                        ? 'Disconnect'
                                                        : 'Connect',
                                                  ),
                                                ),
                                              ],
                                            ],
                                          ],
                                        ),
                                      ),
                                      _pageContent(
                                        runtime: runtime,
                                        system: system,
                                        runtimeVerified: runtimeVerified,
                                        runtimeReady: runtimeReady,
                                        acquisitionEnabled: acquisitionEnabled,
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                            );
                          },
                        ),
                      ),
                    ],
                  ),
          ),
        ),
      ),
    );
  }

  Future<void> _downloadHuggingFaceModelFromCard(String repoId) async {
    if (repoId.isEmpty ||
        _packageStartingModels.contains(repoId) ||
        _packageTasksByModel[repoId]?['status'] == 'completed' ||
        _managedStorage?['model_root_ready'] != true) {
      return;
    }
    setState(() {
      _packageStartingModels.add(repoId);
      _catalogError = null;
      _pendingHuggingFacePackageAuth = null;
      _pendingHuggingFaceDetailRepo = null;
      _pendingHuggingFaceDownloadRepo = null;
    });
    try {
      final detail = await NativeInferenceService.getHuggingFaceCatalogDetail(
        repoId: repoId,
      );
      if (!mounted) return;
      setState(() => _packageStartingModels.remove(repoId));
      await _startHuggingFaceModelPackage(detail);
    } catch (exception) {
      if (mounted) {
        final rawError = exception.toString();
        final code = RegExp(
          r'HUGGING_FACE_[A-Z_]+',
        ).firstMatch(rawError)?.group(0);
        setState(() {
          if (code == 'HUGGING_FACE_AUTHENTICATION_REQUIRED') {
            _pendingHuggingFaceDownloadRepo = repoId;
          }
          _catalogError = rawError;
        });
      }
    } finally {
      if (mounted) setState(() => _packageStartingModels.remove(repoId));
    }
  }

  Widget _huggingFaceCardDownloadAction(String repoId) {
    final task = _packageTasksByModel[repoId];
    final status = task?['status'];
    final active = const {'queued', 'running', 'cancelling'}.contains(status);
    final starting = _packageStartingModels.contains(repoId);
    final completed = status == 'completed';
    final progress = task?['progress_percent'] is num
        ? (task!['progress_percent'] as num).toDouble()
        : null;
    if (active) {
      return SizedBox(
        width: 42,
        height: 42,
        child: Stack(
          alignment: Alignment.center,
          children: [
            CircularProgressIndicator(
              value: progress == null ? null : (progress / 100).clamp(0.0, 1.0),
              strokeWidth: 2.8,
            ),
            Tooltip(
              message: progress == null
                  ? 'Stop download · progress unavailable'
                  : 'Stop download · ${progress.toStringAsFixed(0)}%',
              child: IconButton(
                tooltip: null,
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints.tightFor(
                  width: 32,
                  height: 32,
                ),
                onPressed: _packageStoppingModels.contains(repoId)
                    ? null
                    : () => _stopHuggingFaceModelPackage(repoId),
                icon: const Icon(Icons.stop_rounded, size: 19),
              ),
            ),
          ],
        ),
      );
    }
    if (starting) {
      return const SizedBox(
        width: 42,
        height: 42,
        child: Center(child: CircularProgressIndicator(strokeWidth: 2.2)),
      );
    }
    final resumable = const {
      'cancelled',
      'interrupted',
      'failed',
    }.contains(status);
    final progressLabel = progress == null
        ? 'Resume download'
        : 'Resume download · ${progress.toStringAsFixed(0)}%';
    return IconButton(
      tooltip: completed
          ? 'Model package downloaded'
          : resumable
          ? progressLabel
          : 'Download model',
      onPressed:
          repoId.isEmpty ||
              completed ||
              _managedStorage?['model_root_ready'] != true
          ? null
          : () => _downloadHuggingFaceModelFromCard(repoId),
      icon: Icon(
        completed
            ? Icons.check_circle_rounded
            : resumable
            ? Icons.play_circle_outline_rounded
            : Icons.download_rounded,
        size: 20,
        color: completed ? MyAgentTokens.success : null,
      ),
    );
  }

  Future<Map<String, dynamic>?> _chooseWhisperCppArtifact(
    List<Map<String, dynamic>> candidates,
  ) {
    return showDialog<Map<String, dynamic>>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => AlertDialog(
        key: const ValueKey<String>('whisper-cpp-artifact-selection'),
        title: const Text('Choose a Whisper model file'),
        content: SizedBox(
          width: 520,
          child: ListView(
            shrinkWrap: true,
            children: candidates
                .map((file) {
                  final name = file['filename'] as String;
                  final size = file['size_bytes'] as int;
                  return ListTile(
                    key: ValueKey<String>('whisper-artifact-$name'),
                    title: Text(name),
                    subtitle: Text(_humanBytes(size)),
                    onTap: () => Navigator.of(dialogContext).pop(file),
                  );
                })
                .toList(growable: false),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Cancel'),
          ),
        ],
      ),
    );
  }

  Future<void> _startHuggingFaceModelPackage(
    Map<String, dynamic> detail, {
    bool forceGatePrompt = false,
    bool keepDownloadedModels = false,
  }) async {
    final repo = detail['model_id'];
    final revision = detail['revision'];
    final packageType = detail['package_type'] == 'whisper_cpp'
        ? 'whisper_cpp'
        : detail['package_type'] == 'mlx_image'
        ? 'mlx_image'
        : detail['package_type'] == 'gguf'
        ? 'gguf'
        : 'model_package';
    final rawFiles = packageType == 'whisper_cpp'
        ? detail['whisper_cpp_files']
        : detail['model_files'];
    if (repo is! String ||
        revision is! String ||
        rawFiles is! List ||
        !RegExp(r'^[0-9a-f]{40}$').hasMatch(revision)) {
      setState(
        () =>
            _catalogError = 'Pinned revision or package file list is invalid.',
      );
      return;
    }

    var selectedRawFiles = rawFiles;
    if (packageType == 'whisper_cpp') {
      final candidates = rawFiles
          .whereType<Map>()
          .where((file) => file['downloadable'] == true)
          .map((file) => Map<String, dynamic>.from(file))
          .toList(growable: false);
      if (candidates.isEmpty) {
        setState(
          () => _catalogError =
              'The official Whisper repository has no root-level GGML artifact with a verified digest and size.',
        );
        return;
      }
      final selected = await _chooseWhisperCppArtifact(candidates);
      if (selected == null || !mounted) return;
      selectedRawFiles = [selected];
    }

    final files = <Map<String, dynamic>>[];
    for (final raw in selectedRawFiles) {
      if (raw is! Map) continue;
      final file = Map<String, dynamic>.from(raw);
      final hasSha256 = file['sha256'] is String;
      final hasGitSha1 = file['git_sha1'] is String;
      if (file['downloadable'] == true &&
          file['filename'] is String &&
          (hasSha256 || hasGitSha1) &&
          file['size_bytes'] is int &&
          (file['size_bytes'] as int) > 0) {
        files.add({
          'filename': file['filename'],
          if (hasSha256) 'expected_sha256': file['sha256'],
          if (hasGitSha1) 'expected_git_sha1': file['git_sha1'],
          'size_bytes': file['size_bytes'],
        });
      }
    }
    final downloadableCount = selectedRawFiles
        .where((value) => value is Map && value['downloadable'] == true)
        .length;
    if (files.isEmpty ||
        files.length != selectedRawFiles.length ||
        files.length != downloadableCount) {
      setState(
        () => _catalogError =
            'All downloadable model files must include a verified source digest and known size.',
      );
      return;
    }

    final gateKey = '$repo@$revision';
    if (ModelCatalogPresentation.requiresHuggingFaceGateReview(detail) &&
        (forceGatePrompt || !_acceptedHuggingFaceGates.contains(gateKey))) {
      final shouldCheckAccess = await _showHuggingFaceGateDialog(detail);
      if (shouldCheckAccess != true || !mounted) return;
      _acceptedHuggingFaceGates.add(gateKey);
    }
    if (_packageStartingModels.contains(repo)) return;
    setState(() {
      _packageStartingModels.add(repo);
      _catalogError = null;
      _pendingHuggingFaceGateDetail = null;
    });
    try {
      final task =
          await NativeInferenceService.startHuggingFaceModelPackageTask(
            repoId: repo,
            revision: revision,
            files: files,
            packageType: packageType,
          );
      if (!mounted) return;
      setState(() => _packageTasksByModel[repo] = task);
      await _pollHuggingFaceModelPackage(
        repo,
        task,
        detail: detail,
        keepDownloadedModels: keepDownloadedModels,
      );
    } catch (exception) {
      final rawError = exception.toString();
      final code = RegExp(
        r'HUGGING_FACE_[A-Z_]+',
      ).firstMatch(rawError)?.group(0);
      if (mounted) {
        setState(() {
          if (code == 'HUGGING_FACE_AUTHENTICATION_REQUIRED') {
            _pendingHuggingFacePackageAuth = Map<String, dynamic>.from(detail);
          } else if (code == 'HUGGING_FACE_ACCESS_DENIED') {
            _pendingHuggingFaceGateDetail = Map<String, dynamic>.from(detail);
          }
          final message = code == null
              ? rawError
              : _huggingFaceDownloadErrorMessage(code);
          if (keepDownloadedModels) {
            _localModelImportError = message;
          } else {
            _catalogError = message;
          }
        });
      }
    } finally {
      if (mounted) setState(() => _packageStartingModels.remove(repo));
    }
  }

  /// Some files a video model needs live in another repository.
  Future<void> _downloadMissingVideoComponents(String repo) async {
    if (!RegExp(r'wan[-_ ]?2[._]2.*ti2v', caseSensitive: false)
        .hasMatch(repo)) {
      return;
    }
    try {
      final state = await NativeInferenceService.videoComponents('GET');
      if (!mounted || (state['missing'] as List? ?? const []).isEmpty) return;
      await showDialog<bool>(
        context: context,
        barrierDismissible: false,
        builder: (_) => const VideoComponentsDialog(),
      );
    } catch (error) {
      if (mounted) {
        setState(
          () => _catalogError = 'Could not check required video files: $error',
        );
      }
    }
  }

  Future<void> _pollHuggingFaceModelPackage(
    String repo,
    Map<String, dynamic> initial, {
    required Map<String, dynamic> detail,
    bool keepDownloadedModels = false,
  }) async {
    var task = initial;
    while (mounted &&
        const {'queued', 'running', 'cancelling'}.contains(task['status'])) {
      setState(() => _packageTasksByModel[repo] = task);
      await Future<void>.delayed(const Duration(milliseconds: 750));
      if (!mounted) return;
      try {
        final taskId = task['task_id'];
        if (taskId is! String || taskId.isEmpty) {
          throw const FormatException(
            'Package task response omitted its task id.',
          );
        }
        task = await NativeInferenceService.getHuggingFaceModelPackageTask(
          taskId: taskId,
        );
      } catch (exception) {
        if (mounted) {
          setState(
            () => _catalogError =
                'Could not refresh package download status. Last known progress is retained: $exception',
          );
        }
        return;
      }
    }
    if (!mounted) return;
    setState(() => _packageTasksByModel[repo] = task);
    if (task['status'] == 'completed') {
      if (detail['package_type'] == 'whisper_cpp') {
        await _refreshManagedWhisperModels();
        return;
      }
      final previousModelIds = _managedModels
          .map((model) => model['model_id'])
          .whereType<String>()
          .toSet();
      if (detail['package_type'] == 'mlx_image') {
        await _refreshImageGenerationModels();
      } else {
        await _refreshManagedModels();
      }
      if (keepDownloadedModels) {
        if (mounted) {
          setState(() {
            _localModelImportError = null;
            _localModelImportMessage =
                'Complete download finished. All pinned repository files were verified.';
            _selectedNavigationIndex = 4;
          });
        }
        return;
      }
      await _downloadMissingVideoComponents(repo);
      if (mounted) {
        final downloadedModels = detail['package_type'] == 'mlx_image'
            ? const <Map<String, dynamic>>[]
            : _managedModels
                  .where(
                    (model) =>
                        model['model_id'] is String &&
                        !previousModelIds.contains(model['model_id']),
                  )
                  .toList(growable: false);
        final requestedModelId = detail['model_id'];
        final handoffModelId =
            requestedModelId is String &&
                _managedModels.any(
                  (model) => model['model_id'] == requestedModelId,
                )
            ? requestedModelId
            : downloadedModels.length == 1
            ? downloadedModels.single['model_id'] as String
            : null;
        final handoffModel = handoffModelId == null
            ? null
            : _managedModels.cast<Map<String, dynamic>?>().firstWhere(
                (model) => model?['model_id'] == handoffModelId,
                orElse: () => null,
              );
        final source = handoffModel?['source'] is Map
            ? Map<String, dynamic>.from(handoffModel!['source'] as Map)
            : <String, dynamic>{};
        final sourceKind = source['kind'];
        final sourceModelId = source['model_id'];
        final sourceRevision = source['revision'];
        final sourceArtifactId = source['artifact_id'];
        final hasCanonicalHuggingFaceIdentity =
            sourceKind == 'hugging_face' &&
            sourceModelId is String &&
            sourceRevision is String;
        setState(() {
          _runtimeHandoffModelId = handoffModelId;
          _runtimeHandoffSourceKind = hasCanonicalHuggingFaceIdentity
              ? 'hugging_face'
              : null;
          _runtimeHandoffSourceModelId = hasCanonicalHuggingFaceIdentity
              ? sourceModelId
              : null;
          _runtimeHandoffRevision = hasCanonicalHuggingFaceIdentity
              ? sourceRevision
              : null;
          _runtimeHandoffArtifactId =
              hasCanonicalHuggingFaceIdentity && sourceArtifactId is String
              ? sourceArtifactId
              : null;
          final pipelineTag = detail['pipeline_tag'];
          _runtimeHandoffTask =
              pipelineTag is String && pipelineTag.trim().isNotEmpty
              ? pipelineTag.trim().toLowerCase()
              : null;
          _runtimeCompatibility = null;
          _runtimeConsentReviewModelId = null;
          _runtimeConsentReviewTask = null;
          _runtimeConsentCandidates = const [];
          _selectedNavigationIndex = 0;
          _catalogError =
              'Package downloaded and source digests verified. Checking model requirements against the signed Runtime catalog.';
        });
        if (_runtimeHandoffModelId != null) {
          await _checkRuntimeCompatibility();
        } else if (mounted) {
          setState(
            () => _runtimeConsentError =
                'The source did not publish a reliable task identifier. Runtime selection is withheld; compatibility discovery remains unavailable until reliable task metadata is available.',
          );
        }
      }
    } else if (task['status'] == 'cancelled') {
      setState(() {
        final message =
            'Download stopped. Partial data was retained; use Complete Download to resume.';
        if (keepDownloadedModels) {
          _localModelImportError = message;
        } else {
          _catalogError = message;
        }
      });
    } else if (task['status'] == 'failed') {
      final code = task['error_code']?.toString() ?? 'unknown';
      setState(() {
        if (code.toUpperCase() == 'HUGGING_FACE_ACCESS_DENIED') {
          _pendingHuggingFaceGateDetail = Map<String, dynamic>.from(detail);
        }
        final message =
            '${_huggingFaceDownloadErrorMessage(code)} Complete Download retries the package; retained partial bytes are reused when safe.';
        if (keepDownloadedModels) {
          _localModelImportError = message;
        } else {
          _catalogError = message;
        }
      });
    }
  }

  Future<bool?> _showHuggingFaceGateDialog(Map<String, dynamic> detail) async {
    final repo = detail['model_id'];
    if (repo is! String ||
        !RegExp(
          r'^[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$',
        ).hasMatch(repo)) {
      setState(
        () => _catalogError =
            'The Hugging Face repository identifier is invalid.',
      );
      return false;
    }
    final license = detail['license_id'] is String
        ? detail['license_id'] as String
        : 'Not specified by the repository';
    final uri = Uri.https('huggingface.co', '/$repo');

    // Use the system browser so the gated review shares the browser profile
    // used by the preceding OAuth sign-in. Never inject the OAuth bearer token
    // into a browser page or attempt to manufacture a web session from it.
    final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!opened) {
      if (mounted) {
        setState(() {
          _catalogError =
              'Could not open the Hugging Face model page in the system browser.';
        });
      }
      return false;
    }

    if (!mounted) return false;
    return showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (dialogContext) => AlertDialog(
        key: const ValueKey<String>('hf-gated-model-access-dialog'),
        title: const Text('Complete Hugging Face model access'),
        content: SizedBox(
          width: 520,
          child: Text(
            'The repository $repo is gated. Licence: $license. '
            'The model page has been opened in your system browser. '
            'Complete sign-in and the licence/access step there using the same Hugging Face account and browser profile you used to connect MYAGENT. '
            'Return here and choose “Check access & continue”. '
            'This check uses the credential securely stored by MYAGENT; it does not accept terms or grant access. '
            'A submitted manual request may need approval from the repository author.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          OutlinedButton.icon(
            onPressed: () async {
              final reopened = await launchUrl(
                uri,
                mode: LaunchMode.externalApplication,
              );
              if (!reopened && mounted) {
                setState(() {
                  _catalogError =
                      'Could not reopen the Hugging Face model page.';
                });
              }
            },
            icon: const Icon(Icons.open_in_browser),
            label: const Text('Open model page again'),
          ),
          FilledButton(
            key: const ValueKey<String>('hf-gated-check-access'),
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Check access & continue'),
          ),
        ],
      ),
    );
  }

  String _huggingFaceDownloadErrorMessage(String code) {
    switch (code.toUpperCase()) {
      case 'HUGGING_FACE_AUTHENTICATION_REQUIRED':
        return 'This model requires Hugging Face sign-in. Connect your account; MYAGENT will resume this download automatically after browser approval.';
      case 'HUGGING_FACE_ACCESS_DENIED':
        return 'Hugging Face still has not granted access to the connected account. Sign in to the model page with that same account and complete its licence/access step, then choose “Review Hugging Face access and retry”. The retry button only checks permission; it cannot accept terms. If your access request is pending, wait for the repository owner to approve it. Existing partial download data is retained when safe.';
      case 'INSUFFICIENT_DISK_SPACE':
        return 'There is not enough free disk space. Free space and retry.';
      case 'DOWNLOAD_TIMEOUT':
        return 'The download timed out. Check your connection.';
      case 'DOWNLOAD_NETWORK_ERROR':
        return 'The network connection was interrupted. Check your connection.';
      case 'HUGGING_FACE_RATE_LIMITED':
        return 'Hugging Face is rate-limiting requests. Wait briefly before retrying.';
      case 'HUGGING_FACE_SERVICE_UNAVAILABLE':
        return 'Hugging Face is temporarily unavailable.';
      case 'HUGGING_FACE_FILE_NOT_FOUND':
        return 'The selected file is not present at this Hugging Face revision.';
      case 'HUGGING_FACE_HTTP_ERROR':
        return 'Hugging Face rejected the request. Check the repository, revision and access permissions.';
      case 'MODEL_DOWNLOAD_INTERNAL_ERROR':
        return 'The download stopped because of an unexpected internal error. Retry and report the error code if it repeats.';
      case 'STORAGE_PERMISSION_DENIED':
        return 'MYAGENT cannot write to the model folder. Check folder permissions.';
      case 'STORAGE_IO_ERROR':
        return 'A local storage error interrupted the download. Check the disk.';
      default:
        return 'Hugging Face download failed ($code).';
    }
  }

  Future<void> _stopHuggingFaceModelPackage(String repo) async {
    final task = _packageTasksByModel[repo];
    final id = task?['task_id'];
    if (id is! String || _packageStoppingModels.contains(repo)) return;
    setState(() => _packageStoppingModels.add(repo));
    try {
      final stopped =
          await NativeInferenceService.cancelHuggingFaceModelPackageTask(
            taskId: id,
          );
      if (mounted) setState(() => _packageTasksByModel[repo] = stopped);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _packageStoppingModels.remove(repo));
    }
  }
}

/// Model-specific abstract artwork for catalogs that publish no thumbnail.
class _CyberpunkModelArtworkPainter extends CustomPainter {
  const _CyberpunkModelArtworkPainter({
    required this.background,
    required this.seed,
  });

  final Color background;
  final int seed;

  @override
  void paint(Canvas canvas, Size size) {
    final bounds = Offset.zero & size;
    final hue = seed.abs() % 3;
    final primary = [
      const Color(0xFF00D9FF),
      const Color(0xFF9B5CFF),
      const Color(0xFF00E6B8),
    ][hue];
    final secondary = [
      const Color(0xFFB34CFF),
      const Color(0xFFFF3D9A),
      const Color(0xFF397BFF),
    ][hue];
    final base = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [Color(0xFF081326), Color(0xFF10102B), Color(0xFF070D1A)],
      ).createShader(bounds);
    canvas.drawRect(bounds, base);

    final center = Offset(size.width * 0.52, size.height * 0.48);
    final radius = size.height * 0.29;
    final glow = Paint()
      ..shader = RadialGradient(
        colors: [
          primary.withValues(alpha: 0.34),
          secondary.withValues(alpha: 0.12),
          Colors.transparent,
        ],
      ).createShader(Rect.fromCircle(center: center, radius: radius * 2.4));
    canvas.drawCircle(center, radius * 2.4, glow);

    final ring = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..color = primary.withValues(alpha: 0.85);
    canvas.drawCircle(center, radius, ring);
    ring.color = secondary.withValues(alpha: 0.8);
    ring.strokeWidth = 1;
    canvas.drawCircle(center, radius * 1.23, ring);
    ring.color = primary.withValues(alpha: 0.34);
    canvas.drawCircle(center, radius * 1.48, ring);

    final core = Paint()
      ..shader = RadialGradient(
        colors: [
          Colors.white.withValues(alpha: 0.95),
          primary,
          secondary.withValues(alpha: 0.35),
        ],
      ).createShader(Rect.fromCircle(center: center, radius: radius * 0.68));
    canvas.drawCircle(center, radius * 0.68, core);

    final circuit = Paint()
      ..color = primary.withValues(alpha: 0.72)
      ..strokeWidth = 1
      ..style = PaintingStyle.stroke;
    for (var i = 0; i < 6; i++) {
      final y = size.height * (0.16 + i * 0.13);
      final left = Path()
        ..moveTo(0, y)
        ..lineTo(size.width * 0.16, y)
        ..lineTo(size.width * 0.23, y + (i.isEven ? 9 : -9))
        ..lineTo(size.width * 0.32, y + (i.isEven ? 9 : -9));
      canvas.drawPath(left, circuit);
      final right = Path()
        ..moveTo(size.width, y + 7)
        ..lineTo(size.width * 0.84, y + 7)
        ..lineTo(size.width * 0.77, y - 2)
        ..lineTo(size.width * 0.68, y - 2);
      canvas.drawPath(right, circuit);
    }

    final nodePaint = Paint()..color = secondary.withValues(alpha: 0.95);
    for (var i = 0; i < 10; i++) {
      final x = size.width * ((i * 37 % 91 + 4) / 100);
      final y = size.height * ((i * 23 % 83 + 8) / 100);
      canvas.drawCircle(Offset(x, y), i.isEven ? 2.2 : 1.4, nodePaint);
    }

    final scan = Paint()..color = Colors.white.withValues(alpha: 0.035);
    for (var y = 0.0; y < size.height; y += 5) {
      canvas.drawRect(Rect.fromLTWH(0, y, size.width, 1), scan);
    }

    final label = TextPainter(
      text: TextSpan(
        text: 'AI  /  NEURAL CORE',
        style: TextStyle(
          color: Colors.white.withValues(alpha: 0.78),
          fontSize: 8,
          fontWeight: FontWeight.w700,
          letterSpacing: 2.1,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    label.paint(canvas, Offset(12, size.height - label.height - 9));
  }

  @override
  bool shouldRepaint(covariant _CyberpunkModelArtworkPainter oldDelegate) =>
      oldDelegate.background != background || oldDelegate.seed != seed;
}
