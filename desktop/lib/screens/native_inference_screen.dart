import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import '../design_system/myagent_components.dart';
import '../design_system/myagent_tokens.dart';
import '../services/native_inference_service.dart';

class NativeInferenceScreen extends StatefulWidget {
  const NativeInferenceScreen({super.key});

  @override
  State<NativeInferenceScreen> createState() => _NativeInferenceScreenState();
}

class _NativeInferenceScreenState extends State<NativeInferenceScreen> {
  Map<String, dynamic>? status;
  String? error;
  bool loading = true;
  bool checkingCatalog = false;
  Map<String, dynamic>? _runtimeSetupDiagnostics;
  Map<String, dynamic>? _officialRuntimeDiscovery;
  bool _loadingOfficialRuntimeDiscovery = false;
  String? _officialRuntimeDiscoveryError;
  bool _loadingRuntimeSetupDiagnostics = false;
  bool _installingRuntimeBuildTools = false;
  bool _buildingRuntimeFromSource = false;
  String? _runtimeSetupMessage;
  String? _runtimeSetupError;
  String? _runtimeBuildArtifactPath;
  String _runtimeBuildBackend = 'cpu';
  final TextEditingController _runtimeBuildRevisionController = TextEditingController();
  bool _settingUpRuntimeSecurity = false;
  String? _runtimeSecurityMessage;
  String? _runtimeSecurityError;
  String? _installingRuntimeId;
  String? _runtimeInstallMessage;
  String? _runtimeInstallError;
  String? _runtimeInstallOperationId;
  String? _runtimeInstallStage;
  int _runtimeInstallCompleted = 0;
  int _runtimeInstallTotal = 0;
  bool _runtimeInstallCancelRequested = false;
  bool _runtimeInstallPolling = false;
  String? catalogMessage;
  String? catalogError;
  int? manifestSequence;
  String? manifestSha256;
  List<Map<String, dynamic>> catalogCandidates = const [];
  List<Map<String, dynamic>> rejectedCatalogCandidates = const [];
  final TextEditingController _repoController = TextEditingController();
  final TextEditingController _revisionController = TextEditingController();
  final TextEditingController _filenameController = TextEditingController();
  final TextEditingController _catalogQueryController = TextEditingController(text: 'small instruct');
  final TextEditingController _ollamaPullController = TextEditingController(text: 'qwen2.5:0.5b');
  bool _pullingOllamaModel = false;
  String? _ollamaPullMessage;
  String? _ollamaPullError;
  String _catalogSource = 'hugging_face';
  bool _searchingOnlineModels = false;
  bool _loadingOnlineDetail = false;
  bool _loadingRecommendations = false;
  List<Map<String, dynamic>> _onlineModels = const [];
  List<Map<String, dynamic>> _recommendedModels = const [];
  Map<String, dynamic>? _onlineModelDetail;
  String? _catalogError;
  Map<String, dynamic>? _reviewedArtifact;
  bool _reviewingArtifact = false;
  bool _downloadingArtifact = false;
  bool _downloadConsent = false;
  String? _artifactMessage;
  String? _artifactError;
  Map<String, dynamic>? _managedStorage;
  bool _settingUpStorage = false;
  String? _storageError;
  String? _storageMessage;
  List<Map<String, dynamic>> _managedModels = const [];
  String? _selectedModelPath;
  bool _loadingModels = false;
  bool _generating = false;
  bool _checkingLocalOllama = false;
  List<Map<String, dynamic>> _localOllamaModels = const [];
  String? _localOllamaError;
  final TextEditingController _promptController = TextEditingController();
  String? _generationResponse;
  String? _generationError;

  @override
  void initState() {
    super.initState();
    _refresh();
    _refreshManagedStorage();
    _refreshManagedModels();
    _resumeRuntimeInstallOperation();
    _refreshRuntimeSetupDiagnostics();
    _refreshOfficialRuntimeDiscovery();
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
        _checkCatalog(),
        _loadModelRecommendations(),
        _refreshLocalOllamaModels(),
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
    _repoController.dispose();
    _revisionController.dispose();
    _runtimeBuildRevisionController.dispose();
    _filenameController.dispose();
    _catalogQueryController.dispose();
    _ollamaPullController.dispose();
    _promptController.dispose();
    super.dispose();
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
        _storageMessage = 'Private model and runtime storage is ready.';
      });
      await _refreshManagedModels();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _storageError = exception.toString());
    } finally {
      if (mounted) setState(() => _settingUpStorage = false);
    }
  }

  Widget _managedStorageSection() {
    final configured = _managedStorage?['storage_configured'] == true;
    final runtimeReady = _managedStorage?['runtime_root_ready'] == true;
    final modelReady = _managedStorage?['model_root_ready'] == true;
    final setupRequired = _managedStorage?['setup_required'] != false;
    return _section('App-managed storage', [
      const Text(
        'MYAGENT creates private per-user storage only after you request setup. This step creates folders; it does not yet download or install the Runtime.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 10),
      _statusRow('Application storage root', configured ? 'Available' : 'Unavailable',
          color: configured ? MyAgentTokens.success : MyAgentTokens.warning),
      _statusRow('Runtime storage', runtimeReady ? 'Ready' : 'Not initialized',
          color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning),
      _statusRow('Model storage', modelReady ? 'Ready' : 'Not initialized',
          color: modelReady ? MyAgentTokens.success : MyAgentTokens.warning),
      if (_managedStorage?['runtime_root'] is String)
        _statusRow('Runtime location', _managedStorage!['runtime_root'] as String),
      if (_managedStorage?['model_root'] is String)
        _statusRow('Model location', _managedStorage!['model_root'] as String),
      if (_storageError != null) ...[
        const SizedBox(height: 8),
        Text(_storageError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_storageMessage != null) ...[
        const SizedBox(height: 8),
        Text(_storageMessage!, style: const TextStyle(color: MyAgentTokens.success)),
      ],
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-setup-managed-storage'),
          onPressed: _settingUpStorage || !configured || !setupRequired
              ? null
              : _setupManagedStorage,
          icon: _settingUpStorage
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.folder_open),
          label: Text(_settingUpStorage
              ? 'Preparing private storage…'
              : setupRequired ? 'Set up storage' : 'Storage ready'),
        ),
      ),
      if (!configured)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text(
            'The platform launcher has not supplied a safe application storage root. Setup is blocked; no fallback path will be guessed.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        ),
    ]);
  }

  void _invalidateArtifactReview() {
    if (_reviewedArtifact == null && !_downloadConsent) return;
    setState(() {
      _reviewedArtifact = null;
      _downloadConsent = false;
      _artifactMessage = 'Artifact inputs changed. Review the source metadata again before downloading.';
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
    if (review == null || review['review_metadata_complete'] != true || !_downloadConsent) return;
    setState(() {
      _downloadingArtifact = true;
      _artifactError = null;
      _artifactMessage = null;
    });
    try {
      final result = await NativeInferenceService.downloadHuggingFaceArtifact(
        repoId: review['model_id'] as String,
        revision: review['revision'] as String,
        filename: review['artifact_filename'] as String,
        expectedSha256: review['expected_sha256'] as String,
        consentGranted: true,
      );
      if (!mounted) return;
      await _refreshManagedModels(preferredPath: result['path'] is String ? result['path'] as String : null);
      if (!mounted) return;
      setState(() {
        _artifactMessage = 'Download completed and SHA-256 verified. Saved '
            '${result['artifact_filename']} (${_humanBytes(result['size_bytes'])}). '
            'The file is now available in the local prompt runner below; a compatible llama.cpp runtime is still required.';
        _downloadConsent = false;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _artifactError = exception.toString());
    } finally {
      if (mounted) setState(() => _downloadingArtifact = false);
    }
  }


  Future<void> _pullOllamaModel() async {
    final model = _ollamaPullController.text.trim();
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
      setState(() => _ollamaPullMessage =
          'Downloaded ${result['model_id']} into the local Ollama service. Refreshing the installed-model list.');
      await _refreshLocalOllamaModels();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _ollamaPullError = exception.toString());
    } finally {
      if (mounted) setState(() => _pullingOllamaModel = false);
    }
  }

  Widget _ollamaModelPullSection() => _section('Download an Ollama model', [
        const Text(
          'Requests a model download from an already-running Ollama service on this device. This does not install Ollama itself.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        ),
        const SizedBox(height: 10),
        TextField(
          key: const ValueKey<String>('native-inference-ollama-pull-model'),
          controller: _ollamaPullController,
          enabled: !_pullingOllamaModel,
          autocorrect: false,
          decoration: const InputDecoration(
            labelText: 'Ollama model identifier',
            hintText: 'qwen2.5:0.5b',
          ),
        ),
        const SizedBox(height: 8),
        Align(
          alignment: Alignment.centerLeft,
          child: FilledButton.icon(
            key: const ValueKey<String>('native-inference-ollama-pull-button'),
            onPressed: _pullingOllamaModel ? null : _pullOllamaModel,
            icon: _pullingOllamaModel
                ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.download_outlined),
            label: Text(_pullingOllamaModel ? 'Downloading model…' : 'Download Ollama model'),
          ),
        ),
        if (_ollamaPullMessage != null) ...[
          const SizedBox(height: 8),
          Text(_ollamaPullMessage!, style: const TextStyle(color: MyAgentTokens.success)),
        ],
        if (_ollamaPullError != null) ...[
          const SizedBox(height: 8),
          Text(_ollamaPullError!, style: const TextStyle(color: MyAgentTokens.danger)),
        ],
      ]);

  Future<void> _searchOnlineModels() async {
    final query = _catalogQueryController.text.trim();
    if (query.length < 2) {
      setState(() => _catalogError = 'Enter at least two characters to search.');
      return;
    }
    setState(() { _searchingOnlineModels = true; _catalogError = null; _onlineModelDetail = null; _onlineModels = const []; });
    try {
      final results = _catalogSource == 'ollama'
          ? await NativeInferenceService.searchOllamaCatalog(query: query)
          : await NativeInferenceService.searchHuggingFaceCatalog(query: query);
      if (mounted) setState(() => _onlineModels = results);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _searchingOnlineModels = false);
    }
  }

  Future<void> _showOnlineModelDetail(String repoId) async {
    setState(() { _loadingOnlineDetail = true; _catalogError = null; });
    try {
      final detail = await NativeInferenceService.getHuggingFaceCatalogDetail(repoId: repoId);
      if (mounted) setState(() => _onlineModelDetail = detail);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingOnlineDetail = false);
    }
  }

  void _selectCatalogArtifact(Map<String, dynamic> detail, Map<String, dynamic> file) {
    final repo = detail['model_id'];
    final revision = detail['revision'];
    final filename = file['filename'];
    if (repo is! String || revision is! String || filename is! String) return;
    setState(() {
      _repoController.text = repo;
      _revisionController.text = revision;
      _filenameController.text = filename;
      _reviewedArtifact = null;
      _downloadConsent = false;
      _artifactMessage = 'Selected catalog artifact. Review its pinned metadata and digest before downloading.';
      _artifactError = null;
    });
  }

  Future<void> _loadModelRecommendations() async {
    if (_loadingRecommendations) return;
    final query = _catalogQueryController.text.trim().length >= 2
        ? _catalogQueryController.text.trim()
        : 'instruct';
    setState(() { _loadingRecommendations = true; _catalogError = null; });
    try {
      final results = await NativeInferenceService.getModelRecommendations(query: query);
      if (mounted) setState(() => _recommendedModels = results);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingRecommendations = false);
    }
  }

  Widget _onlineModelCatalogSection() {
    final detail = _onlineModelDetail;
    final files = detail?['gguf_files'] is List
        ? (detail!['gguf_files'] as List).whereType<Map>().map((raw) => Map<String, dynamic>.from(raw)).toList()
        : const <Map<String, dynamic>>[];
    return _section('Discover models online', [
      const Text(
        'Search public Hugging Face GGUF metadata or the Ollama library. Search and recommendations are advisory only; downloading still requires a pinned revision, verified SHA-256 and explicit consent.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 10),
      SegmentedButton<String>(
        segments: const [
          ButtonSegment(value: 'hugging_face', label: Text('Hugging Face')),
          ButtonSegment(value: 'ollama', label: Text('Ollama library')),
        ],
        selected: {_catalogSource},
        onSelectionChanged: _searchingOnlineModels ? null : (selection) => setState(() {
          _catalogSource = selection.first;
          _onlineModels = const [];
          _onlineModelDetail = null;
        }),
      ),
      const SizedBox(height: 10),
      TextField(
        controller: _catalogQueryController,
        enabled: !_searchingOnlineModels,
        decoration: const InputDecoration(labelText: 'Model search', hintText: 'small instruct, llama, qwen…'),
        onSubmitted: (_) => _searchOnlineModels(),
      ),
      const SizedBox(height: 8),
      Wrap(spacing: 8, runSpacing: 8, children: [
        OutlinedButton.icon(
          onPressed: _searchingOnlineModels ? null : _searchOnlineModels,
          icon: _searchingOnlineModels
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.search),
          label: Text(_searchingOnlineModels ? 'Searching…' : 'Search catalog'),
        ),
        OutlinedButton.icon(
          onPressed: _loadingRecommendations ? null : _loadModelRecommendations,
          icon: _loadingRecommendations
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.recommend_outlined),
          label: const Text('Recommend for this device'),
        ),
      ]),
      if (_catalogError != null) ...[
        const SizedBox(height: 8),
        Text(_catalogError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_onlineModels.isNotEmpty) ...[
        const Divider(height: 24),
        Text('${_onlineModels.length} catalog result(s)', style: const TextStyle(fontWeight: FontWeight.w700)),
        ..._onlineModels.map((model) {
          final modelId = model['model_id'] as String;
          final downloads = model['downloads'];
          final sourceUrl = model['source_url'];
          return ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(modelId),
            subtitle: Text(_catalogSource == 'ollama'
                ? 'Ollama public library · ${sourceUrl is String ? sourceUrl : 'metadata only'}'
                : 'Downloads: ${downloads?.toString() ?? 'unknown'} · License: ${model['license_id']?.toString() ?? 'not provided'}'),
            trailing: _catalogSource == 'hugging_face'
                ? IconButton(
                    tooltip: 'View model details',
                    onPressed: _loadingOnlineDetail ? null : () => _showOnlineModelDetail(modelId),
                    icon: const Icon(Icons.info_outline),
                  )
                : (sourceUrl is String
                    ? IconButton(
                        tooltip: 'Copy Ollama library URL',
                        onPressed: () async {
                          await Clipboard.setData(ClipboardData(text: sourceUrl));
                          if (mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(content: Text('Ollama library URL copied.')),
                            );
                          }
                        },
                        icon: const Icon(Icons.copy_outlined),
                      )
                    : null),
          );
        }),
      ],
      if (_loadingOnlineDetail) const LinearProgressIndicator(),
      if (detail != null) ...[
        const Divider(height: 24),
        Text('${detail['model_id']} details', style: const TextStyle(fontWeight: FontWeight.w700)),
        _statusRow('Pinned revision', detail['revision'].toString()),
        _statusRow('License', detail['license_id']?.toString() ?? 'Not provided'),
        _statusRow('Task', detail['pipeline_tag']?.toString() ?? 'Not specified'),
        _statusRow('Downloads', detail['downloads']?.toString() ?? 'Unknown'),
        _statusRow('Source', detail['source_url']?.toString() ?? 'Unavailable'),
        _statusRow('Provenance', detail['provenance_url']?.toString() ?? 'Unavailable'),
        if (detail['description'] is String)
          Padding(padding: const EdgeInsets.symmetric(vertical: 8), child: Text(detail['description'] as String)),
        if (files.isEmpty) const Text('No GGUF files were listed for this revision.'),
        ...files.map((file) => ListTile(
          contentPadding: EdgeInsets.zero,
          title: Text(file['filename'].toString()),
          subtitle: Text('Size: ${_humanBytes(file['size_bytes'])} · SHA-256: ${file['sha256']?.toString() ?? 'not provided'}'),
          trailing: IconButton(
            tooltip: 'Use this artifact in the verified download form',
            onPressed: file['downloadable'] == true ? () => _selectCatalogArtifact(detail, file) : null,
            icon: const Icon(Icons.file_download_outlined),
          ),
        )),
        const Text(
          'Resource estimates are advisory. Actual memory use depends on quantization, context length and runtime overhead.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        ),
      ],
      if (_recommendedModels.isNotEmpty) ...[
        const Divider(height: 24),
        const Text('Device-aware recommendations (advisory)', style: TextStyle(fontWeight: FontWeight.w700)),
        ..._recommendedModels.map((model) {
          final artifact = model['recommended_artifact'] is Map
              ? Map<String, dynamic>.from(model['recommended_artifact'] as Map)
              : const <String, dynamic>{};
          final storageFits = artifact['fits_available_storage'];
          final memoryEstimate = _humanBytes(artifact['estimated_required_ram_bytes']);
          final storageEstimate = _humanBytes(artifact['estimated_required_storage_bytes']);
          return ListTile(
            contentPadding: EdgeInsets.zero,
            leading: Icon(model['recommended'] == true ? Icons.check_circle_outline : Icons.info_outline),
            title: Text(model['model_id'].toString()),
            subtitle: Text(
              '${artifact['filename']?.toString() ?? 'No size-verified GGUF file'} · ${_humanBytes(artifact['size_bytes'])} · RAM est. $memoryEstimate · storage est. $storageEstimate · ${model['recommended'] == true ? 'fits estimates' : storageFits == false ? 'storage/RAM fit failed' : 'fit not established'}',
            ),
            trailing: IconButton(
              tooltip: 'View details',
              onPressed: () => _showOnlineModelDetail(model['model_id'].toString()),
              icon: const Icon(Icons.info_outline),
            ),
          );
        }),
      ],
    ]);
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
        decoration: const InputDecoration(labelText: 'Repository ID', hintText: 'organization/model'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-revision'),
        controller: _revisionController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Immutable commit SHA', hintText: '40-character commit SHA'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-filename'),
        controller: _filenameController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Exact artifact filename', hintText: 'model.gguf'),
        autocorrect: false,
      ),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          key: const ValueKey<String>('hf-model-review-button'),
          onPressed: _reviewingArtifact || _downloadingArtifact ? null : _reviewArtifact,
          icon: _reviewingArtifact
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.fact_check_outlined),
          label: Text(_reviewingArtifact ? 'Reviewing source…' : 'Review source metadata'),
        ),
      ),
      if (review != null) ...[
        const Divider(height: 24),
        _statusRow('Pinned repository', '${review['model_id']}'),
        _statusRow('Commit SHA', '${review['revision']}'),
        _statusRow('Filename', '${review['artifact_filename']}'),
        _statusRow('Expected SHA-256', '${review['expected_sha256'] ?? 'Unavailable'}'),
        _statusRow('License', '${review['license_id'] ?? 'Not provided'}'),
        _statusRow('Source', '${review['source_url'] ?? 'Unavailable'}'),
        _statusRow('Provenance', '${review['provenance_url'] ?? 'Unavailable'}'),
        if (reviewComplete)
          CheckboxListTile(
            key: const ValueKey<String>('hf-model-download-consent'),
            contentPadding: EdgeInsets.zero,
            value: _downloadConsent,
            onChanged: _downloadingArtifact ? null : (value) => setState(() => _downloadConsent = value == true),
            title: const Text('I reviewed this exact artifact and explicitly consent to downloading it.'),
            subtitle: const Text('The backend rechecks the pinned source metadata and digest before saving.'),
            controlAffinity: ListTileControlAffinity.leading,
          )
        else
          const Text(
            'Source review is incomplete. Download is disabled because a verified SHA-256 or required metadata is missing.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        Align(
          alignment: Alignment.centerLeft,
          child: FilledButton.icon(
            key: const ValueKey<String>('hf-model-download-button'),
            onPressed: modelStorageReady && reviewComplete && _downloadConsent && !_downloadingArtifact
                ? _downloadReviewedArtifact
                : null,
            icon: _downloadingArtifact
                ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.download_outlined),
            label: Text(_downloadingArtifact ? 'Downloading and verifying…' : 'Download reviewed artifact'),
          ),
        ),
      ],
      if (_artifactMessage != null) ...[
        const SizedBox(height: 8),
        Text(_artifactMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
      ],
      if (_artifactError != null) ...[
        const SizedBox(height: 8),
        Text(_artifactError!, style: const TextStyle(color: MyAgentTokens.danger)),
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

  Future<void> _refreshManagedModels({String? preferredPath}) async {
    if (_loadingModels) return;
    setState(() => _loadingModels = true);
    try {
      final models = await NativeInferenceService.listManagedGgufModels();
      if (!mounted) return;
      final availablePaths = models
          .map((model) => model['path'])
          .whereType<String>()
          .toSet();
      setState(() {
        _managedModels = models;
        if (preferredPath != null && availablePaths.contains(preferredPath)) {
          _selectedModelPath = preferredPath;
        } else if (_selectedModelPath == null || !availablePaths.contains(_selectedModelPath)) {
          _selectedModelPath = models.isEmpty ? null : models.first['path'] as String?;
        }
        _generationError = null;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _generationError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingModels = false);
    }
  }

  Future<void> _runLocalPrompt() async {
    final modelPath = _selectedModelPath;
    final prompt = _promptController.text.trim();
    if (_generating || modelPath == null || prompt.isEmpty) return;
    setState(() {
      _generating = true;
      _generationError = null;
      _generationResponse = null;
    });
    try {
      final result = await NativeInferenceService.generateWithLocalGGUF(
        modelPath: modelPath,
        prompt: prompt,
      );
      if (!mounted) return;
      setState(() => _generationResponse = result['response'] as String);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _generationError = exception.toString());
    } finally {
      if (mounted) setState(() => _generating = false);
    }
  }

  Widget _localPromptSection() {
    final runtimeStatus = status?['runtime'] is Map
        ? Map<String, dynamic>.from(status!['runtime'] as Map)
        : const <String, dynamic>{};
    final runtimeConfigured = runtimeStatus['supported'] == true;
    final runtimeReady = runtimeStatus['ready_for_generation'] == true &&
        runtimeStatus['signature_verified'] == true &&
        runtimeStatus['artifact_digest_verified'] == true;
    return _section('Try a local model', [
      const Text(
        'Choose a GGUF model in app-managed storage and send a prompt without leaving this screen. This uses the already-configured local runtime; it does not download or install runtime dependencies.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 10),
      if (_loadingModels)
        const LinearProgressIndicator()
      else if (_managedModels.isEmpty)
        const Text(
          'No downloaded GGUF models found. Complete a verified model download above or select a local GGUF file through the existing provider flow.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        )
      else
        DropdownButtonFormField<String>(
          key: const ValueKey<String>('native-inference-local-model-selector'),
          initialValue: _selectedModelPath,
          isExpanded: true,
          decoration: const InputDecoration(labelText: 'Downloaded GGUF model'),
          items: _managedModels.map((model) {
            final path = model['path'] as String;
            final name = model['model_id'] as String;
            return DropdownMenuItem<String>(
              value: path,
              child: Text('$name · ${_humanBytes(model['size_bytes'])}', overflow: TextOverflow.ellipsis),
            );
          }).toList(growable: false),
          onChanged: _generating ? null : (value) => setState(() {
            _selectedModelPath = value;
            _generationResponse = null;
            _generationError = null;
          }),
        ),
      const SizedBox(height: 10),
      TextField(
        key: const ValueKey<String>('native-inference-local-prompt'),
        controller: _promptController,
        minLines: 3,
        maxLines: 8,
        enabled: !_generating,
        onChanged: (_) => setState(() {}),
        decoration: const InputDecoration(
          labelText: 'Prompt',
          hintText: 'Ask the selected local model something…',
          border: OutlineInputBorder(),
        ),
      ),
      const SizedBox(height: 10),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-run-local-prompt'),
          onPressed: !_generating && runtimeConfigured && _selectedModelPath != null &&
                  _promptController.text.trim().isNotEmpty
              ? _runLocalPrompt
              : null,
          icon: _generating
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.chat_bubble_outline),
          label: Text(_generating ? 'Generating…' : 'Send prompt'),
        ),
      ),
      if (!runtimeReady)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text(
            'The executable may be configured, but MYAGENT does not yet have verified signature, artifact-digest, and real-generation evidence. You may run a test prompt, but the runtime is not marked ready until all gates are verified.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        ),
      if (_generationError != null) ...[
        const SizedBox(height: 8),
        Text(_generationError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_generationResponse != null) ...[
        const Divider(height: 24),
        const Text('Model response', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        SelectableText(_generationResponse!),
      ],
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(
          onPressed: _loadingModels || _generating ? null : _refreshManagedModels,
          icon: const Icon(Icons.refresh),
          label: const Text('Refresh downloaded models'),
        ),
      ),
    ]);
  }

  static const List<Map<String, String>> _officialRuntimeSources = [
    {
      'id': 'llama.cpp',
      'title': 'llama.cpp',
      'category': 'Local LLM · GGUF',
      'description': 'Primary runtime candidate for the first native GGUF vertical slice. Source code is official; a MYAGENT-approved signed package is not yet published.',
      'url': 'https://github.com/ggml-org/llama.cpp',
    },
    {
      'id': 'onnxruntime',
      'title': 'ONNX Runtime',
      'category': 'ONNX · execution providers',
      'description': 'Candidate for ONNX models and supported CPU/GPU execution providers. Integration and target compatibility require a separate review.',
      'url': 'https://onnxruntime.ai/docs/install/',
    },
    {
      'id': 'mlc-llm',
      'title': 'MLC LLM',
      'category': 'Compiled LLM deployment',
      'description': 'Candidate for optimized LLM deployment. Build, licensing, and platform support must be reviewed before packaging.',
      'url': 'https://github.com/mlc-ai/mlc-llm',
    },
    {
      'id': 'whisper.cpp',
      'title': 'whisper.cpp',
      'category': 'Speech-to-text · separate capability',
      'description': 'Speech recognition engine, not a general-purpose LLM runtime. It is listed as a separate future capability.',
      'url': 'https://github.com/ggml-org/whisper.cpp',
    },
  ];

  Future<void> _openOfficialRuntimeSource(String rawUrl) async {
    final uri = Uri.tryParse(rawUrl);
    if (uri == null || uri.scheme != 'https' || uri.host.isEmpty) return;
    try {
      final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
      if (!opened && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Could not open the official source page.')),
        );
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Could not open the official source page.')),
        );
      }
    }
  }

  Widget _officialRuntimeSourcesSection() => _section('Official runtime source projects', [
        const Text(
          'These four official project sources are now listed for discovery and review. They are source references, not installable packages. Only packages delivered through MYAGENT’s signed, device-compatible runtime manifest may be installed.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        ),
        const SizedBox(height: 8),
        ..._officialRuntimeSources.map((source) => Card(
              key: ValueKey<String>('runtime-source-${source['id']}'),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(source['title']!, style: const TextStyle(fontWeight: FontWeight.w700)),
                    const SizedBox(height: 3),
                    Text(source['category']!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
                    const SizedBox(height: 6),
                    Text(source['description']!),
                    const SizedBox(height: 6),
                    Align(
                      alignment: Alignment.centerLeft,
                      child: TextButton.icon(
                        key: ValueKey<String>('open-runtime-source-${source['id']}'),
                        onPressed: () => _openOfficialRuntimeSource(source['url']!),
                        icon: const Icon(Icons.open_in_new),
                        label: const Text('Open official source'),
                      ),
                    ),
                  ],
                ),
              ),
            )),
      ]);



  Future<void> _refreshOfficialRuntimeDiscovery() async {
    if (_loadingOfficialRuntimeDiscovery) return;
    setState(() {
      _loadingOfficialRuntimeDiscovery = true;
      _officialRuntimeDiscoveryError = null;
    });
    try {
      final result = await NativeInferenceService.discoverOfficialRuntimeSources();
      if (!mounted) return;
      setState(() => _officialRuntimeDiscovery = result);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _officialRuntimeDiscoveryError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingOfficialRuntimeDiscovery = false);
    }
  }

  Future<void> _refreshRuntimeSetupDiagnostics() async {
    if (_loadingRuntimeSetupDiagnostics) return;
    setState(() {
      _loadingRuntimeSetupDiagnostics = true;
      _runtimeSetupError = null;
    });
    try {
      final result = await NativeInferenceService.getRuntimeSetupDiagnostics();
      if (!mounted) return;
      setState(() => _runtimeSetupDiagnostics = result);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeSetupError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingRuntimeSetupDiagnostics = false);
    }
  }

  Future<void> _installRuntimeBuildTools() async {
    if (_installingRuntimeBuildTools) return;
    final approved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Install build tools?'),
        content: const Text(
          'On macOS, MYAGENT will run the fixed Homebrew command to install CMake and Ninja. '
          'Homebrew must already be installed. This changes your Homebrew environment, does not install a runtime, '
          'and does not make any runtime trusted or ready.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(dialogContext).pop(false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.of(dialogContext).pop(true), child: const Text('Install tools')),
        ],
      ),
    );
    if (approved != true || !mounted) return;
    setState(() { _installingRuntimeBuildTools = true; _runtimeSetupError = null; _runtimeSetupMessage = null; });
    try {
      final result = await NativeInferenceService.installRuntimeBuildTools(consentGranted: true);
      if (!mounted) return;
      setState(() => _runtimeSetupMessage =
          'Build tools setup finished. Runtime installed: ${result['runtime_installed']}; trusted: ${result['runtime_trusted']}; ready: ${result['runtime_ready']}.');
      await _refreshRuntimeSetupDiagnostics();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeSetupError = exception.toString());
      await _refreshRuntimeSetupDiagnostics();
    } finally {
      if (mounted) setState(() => _installingRuntimeBuildTools = false);
    }
  }

  Future<void> _buildRuntimeFromSource() async {
    if (_buildingRuntimeFromSource) return;
    final revision = _runtimeBuildRevisionController.text.trim().toLowerCase();
    if (!RegExp(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})    final system = status?['system'] is Map
        ? Map<String, dynamic>.from(status!['system'] as Map)
        : const <String, dynamic>{};
    final target = system['runtime_target'] is Map
        ? Map<String, dynamic>.from(system['runtime_target'] as Map)
        : const <String, dynamic>{};
    return _section('Compatible inference runtime catalog', [
      const Text(
        'The catalog is checked automatically when this page opens. Only signed, verified runtime packages matching this device’s OS, architecture, backend and ABI, and passing declared RAM/storage preflight, are shown as compatible. Rejected signed-manifest entries are listed with their reasons. Installation still requires the release trust and consent gates.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 8),
      _statusRow(
        'Detected target',
        target.isEmpty
            ? 'Unavailable'
            : '${target['os'] ?? 'unknown'} · ${target['architecture'] ?? 'unknown'} · ${target['backend'] ?? 'unknown'} · ${target['abi'] ?? 'unknown'}',
      ),
      _statusRow('Total RAM', _humanBytes(system['total_ram_bytes'])),
      _statusRow('Available RAM', _humanBytes(system['available_ram_bytes'])),
      _statusRow('CPU model reported by OS', '${system['processor'] ?? 'Not reported by OS'}'),
      _statusRow('CPU architecture', '${system['architecture'] ?? 'Unknown'}'),
      _statusRow('Detected accelerator', '${system['accelerator'] ?? 'Not detected'}'),
      _statusRow('Reported accelerator memory', _humanBytes(system['accelerator_memory_bytes'])),
      _statusRow('Available app-volume storage', _humanBytes(system['available_storage_bytes'])),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-check-catalog-button'),
          onPressed: checkingCatalog ? null : _checkCatalog,
          icon: checkingCatalog
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.verified_outlined),
          label: Text(checkingCatalog ? 'Checking trusted catalog…' : 'Refresh runtime catalog'),
        ),
      ),
      if (catalogError != null) ...[
        const SizedBox(height: 8),
        Text(catalogError!, style: const TextStyle(color: MyAgentTokens.warning)),
      ],
      if (catalogMessage != null) ...[
        const SizedBox(height: 8),
        Text(catalogMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
        if (manifestSequence != null)
          _statusRow('Manifest sequence', '$manifestSequence'),
        if (manifestSha256 != null)
          _statusRow('Manifest SHA-256', manifestSha256!),
        if (catalogCandidates.isEmpty)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 8),
            child: Text('No hardware/resource-compatible runtime candidates were returned.',
                style: TextStyle(color: MyAgentTokens.textSecondary)),
          )
        else
          ...catalogCandidates.asMap().entries.map(
                (entry) => _candidateCard(entry.value, entry.key),
              ),
        if (rejectedCatalogCandidates.isNotEmpty) ...[
          const Divider(height: 24),
          const Text(
            'Excluded candidates and reasons',
            style: TextStyle(fontWeight: FontWeight.w700),
          ),
          ...rejectedCatalogCandidates.asMap().entries.map(
                (entry) => _rejectedCandidateCard(entry.value, entry.key),
              ),
        ],
      ],
    ]);
  }

  Widget _rejectedCandidateCard(Map<String, dynamic> candidate, int index) {
    const reasonLabels = <String, String>{
      'device_target_unavailable': 'Device OS/architecture target could not be determined.',
      'operating_system_mismatch': 'Package targets a different operating system.',
      'cpu_architecture_mismatch': 'Package targets a different CPU architecture.',
      'execution_backend_unavailable': 'Required CPU/GPU execution backend is not available on this device.',
      'runtime_abi_mismatch': 'Package ABI does not match this application target.',
      'required_capability_unverified': 'A required CPU/GPU capability has not been verified by the current device probe.',
      'device_resource_profile_unavailable': 'RAM or storage capacity could not be measured safely.',
      'runtime_dependency_closure_unresolved': 'Required runtime dependencies could not be resolved.',
      'runtime_review_metadata_incomplete': 'The signed package is missing required source, license or provenance review metadata.',
      'runtime_entrypoint_kind_not_supported_for_inference': 'The package entrypoint is not supported by the current inference integration.',
      'runtime_adapter_not_supported': 'MYAGENT does not yet have an inference adapter for this runtime engine.',
      'insufficient_available_ram': 'Available RAM is below the signed package requirement.',
      'insufficient_available_storage': 'Available storage is below the required download, extraction and rollback space.',
      'runtime_download_size_limit_exceeded': 'Dependency download exceeds the current installer limit.',
      'runtime_unpacked_size_limit_exceeded': 'Unpacked dependency size exceeds the current installer limit.',
    };
    final rawReasons = candidate['reason_codes'];
    final reasons = rawReasons is List
        ? rawReasons.whereType<String>().map((code) => reasonLabels[code] ?? code).toList()
        : const <String>[];
    final target = [
      candidate['os'],
      candidate['architecture'],
      candidate['backend'],
      candidate['abi'],
    ].whereType<String>().join(' · ');
    return Card(
      key: ValueKey<String>('native-inference-rejected-candidate-$index'),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '${candidate['runtime_id'] ?? 'Unknown runtime'} · ${candidate['version'] ?? 'Unknown version'}',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            if (target.isNotEmpty) _statusRow('Package target', target),
            if (candidate['required_capabilities'] is List)
              _statusRow(
                'Required capabilities',
                (candidate['required_capabilities'] as List).whereType<String>().join(', '),
              ),
            if (candidate['minimum_ram_bytes'] != null)
              _statusRow('Required RAM', _humanBytes(candidate['minimum_ram_bytes'])),
            if (candidate['available_ram_bytes'] != null)
              _statusRow('Available RAM', _humanBytes(candidate['available_ram_bytes'])),
            if (candidate['required_disk_bytes'] != null)
              _statusRow('Required disk space', _humanBytes(candidate['required_disk_bytes'])),
            if (candidate['available_disk_bytes'] != null)
              _statusRow('Available disk space', _humanBytes(candidate['available_disk_bytes'])),
            const SizedBox(height: 6),
            ...reasons.map((reason) => Padding(
                  padding: const EdgeInsets.only(top: 3),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(Icons.info_outline, size: 16, color: MyAgentTokens.warning),
                      const SizedBox(width: 6),
                      Expanded(child: Text(reason)),
                    ],
                  ),
                )),
          ],
        ),
      ),
    );
  }

  Future<void> _setupRuntimeSecurityState() async {
    if (_settingUpRuntimeSecurity) return;
    final approved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Prepare runtime security state?'),
        content: const Text(
          'This creates the private anti-replay checkpoint for the configured trusted runtime manifest. '
          'It does not download or install any runtime. Existing state is never reset or overwritten.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Prepare security state'),
          ),
        ],
      ),
    );
    if (approved != true || !mounted) return;
    setState(() {
      _settingUpRuntimeSecurity = true;
      _runtimeSecurityError = null;
      _runtimeSecurityMessage = null;
    });
    try {
      final result = await NativeInferenceService.setupRuntimeSecurityState(
        consentGranted: true,
      );
      if (!mounted) return;
      setState(() {
        _runtimeSecurityMessage = result['created'] == true
            ? 'Private runtime security state was initialized for trust domain ${result['trust_domain']}.'
            : 'Existing runtime security state is valid for trust domain ${result['trust_domain']}.';
      });
      await _checkCatalog();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeSecurityError = exception.toString());
    } finally {
      if (mounted) setState(() => _settingUpRuntimeSecurity = false);
    }
  }

  String _runtimeCatalogErrorMessage(Object exception) {
    final message = exception.toString();
    if (message.contains('RUNTIME_CATALOG_NOT_CONFIGURED') ||
        message.contains('RUNTIME_CATALOG_CONFIGURATION_INVALID')) {
      return 'No valid release-owned runtime catalog is configured in this build. '
          'The app can report this device profile, but it cannot safely determine which signed runtime packages are available or compatible until the release trust configuration is provisioned.';
    }
    if (message.contains('RUNTIME_CATALOG_TRUST_OR_STATE_REJECTED')) {
      return 'The signed runtime catalog could not be trusted or its anti-replay state is unavailable. No candidates are treated as compatible.';
    }
    return message;
  }

  Future<void> _checkCatalog() async {
    setState(() {
      checkingCatalog = true;
      catalogError = null;
      catalogMessage = null;
      catalogCandidates = const [];
      rejectedCatalogCandidates = const [];
      manifestSequence = null;
      manifestSha256 = null;
    });
    try {
      final result = await NativeInferenceService.checkRuntimeCatalog();
      if (!mounted) return;
      final rawCandidates = result['candidates'];
      final parsedCandidates = rawCandidates is List
          ? rawCandidates
              .whereType<Map>()
              .map((candidate) => Map<String, dynamic>.from(candidate))
              .toList(growable: false)
          : const <Map<String, dynamic>>[];
      final rawRejectedCandidates = result['rejected_candidates'];
      final parsedRejectedCandidates = rawRejectedCandidates is List
          ? rawRejectedCandidates
              .whereType<Map>()
              .map((candidate) => Map<String, dynamic>.from(candidate))
              .toList(growable: false)
          : const <Map<String, dynamic>>[];
      setState(() {
        manifestSequence = result['manifest_sequence'] is int
            ? result['manifest_sequence'] as int
            : null;
        manifestSha256 = result['manifest_sha256'] is String
            ? result['manifest_sha256'] as String
            : null;
        catalogCandidates = parsedCandidates;
        rejectedCatalogCandidates = parsedRejectedCandidates;
        catalogMessage = 'Signed catalog verified. Hardware/resource-compatible candidates: '
            '${parsedCandidates.length}; excluded candidates: ${parsedRejectedCandidates.length}. '
            'No package was downloaded or installed.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => catalogError = _runtimeCatalogErrorMessage(exception));
    } finally {
      if (mounted) setState(() => checkingCatalog = false);
    }
  }

  Future<void> _installRuntimeCandidate(Map<String, dynamic> candidate) async {
    final runtimeId = candidate['runtime_id'];
    final version = candidate['version'];
    final fingerprint = candidate['install_consent_fingerprint'];
    if (_installingRuntimeId != null ||
        candidate['installable'] != true ||
        runtimeId is! String ||
        version is! String ||
        fingerprint is! String) {
      return;
    }

    final rawClosure = candidate['install_closure'];
    final installClosure = rawClosure is List
        ? rawClosure.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList()
        : const <Map<String, dynamic>>[];
    final dependencySummary = installClosure.map((item) =>
        '${item['runtime_id']} ${item['version']} — ${_humanBytes(item['size_bytes'])}, SHA-256 ${item['sha256']}, '
        'license ${item['license_id']}, source ${item['source_url']}@${item['source_revision']}, provenance ${item['provenance_url']}'
    ).join('\n');

    final approved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Install runtime dependency?'),
        content: SingleChildScrollView(
          child: Text(
            'MyAgent will download and install the verified runtime dependency closure.\n\n'
            'Runtime: $runtimeId\nVersion: $version\n'
            'Dependency closure download: ${_humanBytes(candidate['closure_download_bytes'] ?? candidate['size_bytes'])}\n'
            'Unpacked size: ${_humanBytes(candidate['closure_unpacked_bytes'])}\n'
            'Minimum RAM: ${_humanBytes(candidate['closure_minimum_ram_bytes'])} (available: ${_humanBytes(candidate['available_ram_bytes'])})\n'
            'Required disk incl. rollback: ${_humanBytes(candidate['closure_required_disk_bytes'])} (available: ${_humanBytes(candidate['available_disk_bytes'])})\n'
            'Rollback disk reserve: ${_humanBytes(candidate['closure_rollback_reserve_bytes'])}\n'
            'Dependencies:\n${dependencySummary.isEmpty ? runtimeId : dependencySummary}\n\n'
            'The app will re-verify the signed manifest after consent, verify each package digest, '
            'stage and health-check the dependency closure, and activate it atomically. '
            'The current development installer has a 512 MiB total download limit.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Download and install'),
          ),
        ],
      ),
    );
    if (approved != true || !mounted) return;

    setState(() {
      _installingRuntimeId = runtimeId;
      _runtimeInstallOperationId = null;
      _runtimeInstallStage = 'queued';
      _runtimeInstallCompleted = 0;
      _runtimeInstallTotal = 0;
      _runtimeInstallCancelRequested = false;
      _runtimeInstallPolling = true;
      _runtimeInstallError = null;
      _runtimeInstallMessage = null;
    });
    try {
      final operation = await NativeInferenceService.startRuntimeInstallOperation(
        runtimeId: runtimeId,
        version: version,
        candidateFingerprint: fingerprint,
        consentGranted: true,
      );
      final operationId = operation['operation_id'] as String;
      if (!mounted) return;
      setState(() => _runtimeInstallOperationId = operationId);

      await _watchRuntimeInstallOperation(operationId, initial: operation);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeInstallError = exception.toString());
    } finally {
      if (mounted) {
        setState(() {
          _installingRuntimeId = null;
          _runtimeInstallOperationId = null;
          _runtimeInstallCancelRequested = false;
          _runtimeInstallPolling = false;
        });
      }
    }
  }

  Future<void> _resumeRuntimeInstallOperation() async {
    if (_runtimeInstallPolling || !mounted) return;
    setState(() {
      _runtimeInstallPolling = true;
      _runtimeInstallError = null;
      _runtimeInstallMessage = 'Recovering the latest runtime installation status…';
    });
    try {
      final knownId = NativeInferenceService.activeRuntimeInstallOperationId;
      final operation = knownId == null ? await NativeInferenceService.getLatestRuntimeInstallOperation() : await NativeInferenceService.getRuntimeInstallOperation(operationId: knownId);
      if (operation == null) { if (mounted) setState(() => _runtimeInstallMessage = null); return; }
      final operationId = operation['operation_id'] as String;
      if (const {'completed', 'failed', 'cancelled'}.contains(operation['status'])) {
        await _applyRuntimeInstallTerminalState(operation);
        return;
      }
      if (mounted) setState(() => _runtimeInstallOperationId = operationId);
      if (!mounted) return;
      setState(() {
        _installingRuntimeId = operation['runtime_id'] as String? ?? 'runtime';
        _runtimeInstallStage = operation['stage'] as String?;
        _runtimeInstallCompleted = operation['completed'] is int ? operation['completed'] as int : 0;
        _runtimeInstallTotal = operation['total'] is int ? operation['total'] as int : 0;
      });
      await _watchRuntimeInstallOperation(operationId, initial: operation);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeInstallError = 'Could not restore runtime operation status: $exception');
    } finally {
      if (mounted) setState(() => _runtimeInstallPolling = false);
    }
  }

  Future<void> _watchRuntimeInstallOperation(
    String operationId, {
    required Map<String, dynamic> initial,
  }) async {
    var current = initial;
    while (mounted &&
        !const {'completed', 'failed', 'cancelled'}.contains(current['status'])) {
      setState(() {
        _runtimeInstallStage = current['stage'] as String?;
        _runtimeInstallCompleted = current['completed'] is int ? current['completed'] as int : 0;
        _runtimeInstallTotal = current['total'] is int ? current['total'] as int : 0;
      });
      await Future<void>.delayed(const Duration(seconds: 1));
      if (!mounted) return;
      current = await NativeInferenceService.getRuntimeInstallOperation(
        operationId: operationId,
      );
    }
    if (!mounted) return;
    await _applyRuntimeInstallTerminalState(current);
  }

  Future<void> _applyRuntimeInstallTerminalState(Map<String, dynamic> current) async {
    if (!mounted) return;
    setState(() {
      _runtimeInstallStage = current['stage'] as String?;
      _runtimeInstallCompleted = current['completed'] is int ? current['completed'] as int : 0;
      _runtimeInstallTotal = current['total'] is int ? current['total'] as int : 0;
      if (current['status'] == 'completed') {
        final result = current['result'] is Map ? Map<String, dynamic>.from(current['result'] as Map) : <String, dynamic>{};
        _runtimeInstallMessage = result['runtime_selected_for_inference'] == true ? 'Runtime installed, activated, and selected for inference.' : 'Runtime installed and activated. An explicitly configured executable still takes precedence for inference.';
        _runtimeInstallError = null;
      } else if (current['status'] == 'cancelled') {
        _runtimeInstallMessage = 'Runtime installation was cancelled.';
        _runtimeInstallError = null;
      } else {
        final code = current['error_code'] is String ? current['error_code'] as String : 'RUNTIME_INSTALL_FAILED';
        _runtimeInstallError = 'Runtime installation failed: $code';
        _runtimeInstallMessage = null;
      }
      _installingRuntimeId = null;
      _runtimeInstallOperationId = null;
      _runtimeInstallCancelRequested = false;
    });
    if (current['status'] == 'completed') { await _refresh(); await _refreshManagedStorage(); }
  }

  Future<void> _cancelRuntimeInstall() async {
    final operationId = _runtimeInstallOperationId;
    if (operationId == null || _runtimeInstallCancelRequested) return;
    setState(() => _runtimeInstallCancelRequested = true);
    try {
      final operation = await NativeInferenceService.cancelRuntimeInstallOperation(
        operationId: operationId,
      );
      if (!mounted) return;
      setState(() {
        _runtimeInstallStage = operation['stage'] as String?;
        _runtimeInstallMessage = operation['status'] == 'completed'
            ? 'Runtime activation completed before cancellation could take effect.'
            : 'Cancellation requested; waiting for a safe installer checkpoint…';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _runtimeInstallCancelRequested = false;
        _runtimeInstallError = 'Could not request runtime cancellation: $exception';
      });
    }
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

  Widget _candidateCard(Map<String, dynamic> candidate, int index) {
    final runtimeId = candidate['runtime_id'] is String
        ? candidate['runtime_id'] as String
        : 'Unknown runtime';
    final version = candidate['version'] is String
        ? candidate['version'] as String
        : 'Unknown version';
    final target = [
      candidate['os'],
      candidate['architecture'],
      candidate['backend'],
      candidate['abi'],
    ].whereType<String>().where((value) => value.isNotEmpty).join(' · ');
    final digest = candidate['sha256'] is String
        ? candidate['sha256'] as String
        : 'Unavailable';
    final fingerprint = candidate['candidate_fingerprint'] is String
        ? candidate['candidate_fingerprint'] as String
        : 'Unavailable';
    final licenseId = candidate['license_id'] is String
        ? candidate['license_id'] as String
        : 'Not provided by signed manifest';
    final sourceUrl = candidate['source_url'] is String
        ? candidate['source_url'] as String
        : 'Not provided by signed manifest';
    final provenanceUrl = candidate['provenance_url'] is String
        ? candidate['provenance_url'] as String
        : 'Not provided by signed manifest';
    final sourceRevision = candidate['source_revision'] is String
        ? candidate['source_revision'] as String
        : 'Not provided by signed manifest';
    final reviewMetadataComplete = candidate['review_metadata_complete'] == true;
    final rawClosure = candidate['install_closure'];
    final installClosure = rawClosure is List
        ? rawClosure.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList()
        : const <Map<String, dynamic>>[];
    final dependencySummary = installClosure.map((item) =>
        '${item['runtime_id']} ${item['version']} — ${_humanBytes(item['size_bytes'])}, SHA-256 ${item['sha256']}, '
        'license ${item['license_id']}, source ${item['source_url']}@${item['source_revision']}, provenance ${item['provenance_url']}'
    ).join('\n');

    return Card(
      key: ValueKey<String>('native-inference-candidate-$index'),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('$runtimeId · $version',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
            const SizedBox(height: 8),
            _statusRow('Target', target.isEmpty ? 'Unknown' : target),
            _statusRow('Dependency closure download', _humanBytes(candidate['closure_download_bytes'] ?? candidate['size_bytes'])),
            _statusRow('Unpacked size', _humanBytes(candidate['closure_unpacked_bytes'])),
            _statusRow('Minimum RAM', _humanBytes(candidate['closure_minimum_ram_bytes'])),
            _statusRow('Available RAM', _humanBytes(candidate['available_ram_bytes'])),
            _statusRow('Required disk incl. rollback', _humanBytes(candidate['closure_required_disk_bytes'])),
            _statusRow('Available disk', _humanBytes(candidate['available_disk_bytes'])),
            _statusRow('Rollback disk reserve', _humanBytes(candidate['closure_rollback_reserve_bytes'])),
            _statusRow('Minimum app version',
                '${candidate['minimum_app_version'] ?? 'Not specified'}'),
            _statusRow('SHA-256', digest),
            _statusRow('Candidate fingerprint', fingerprint),
            _statusRow(
              'Install closure fingerprint',
              candidate['install_consent_fingerprint'] is String
                  ? candidate['install_consent_fingerprint'] as String
                  : 'Unavailable',
            ),
            const Divider(height: 24),
            _statusRow('License identifier', licenseId),
            _statusRow('Upstream source', sourceUrl),
            _statusRow('Build provenance', provenanceUrl),
            _statusRow('Source revision', sourceRevision),
            if (installClosure.length > 1) ...[
              const Divider(height: 24),
              const Text('Required dependency closure',
                  style: TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              SelectableText(dependencySummary),
            ],
            const SizedBox(height: 8),
            Text(
              reviewMetadataComplete
                  ? (candidate['installable'] == true
                      ? 'Signed license and provenance metadata is present for the full dependency closure. Installation requires your explicit consent.'
                      : 'Review metadata is present, but the backend reports this candidate is not currently installable: ${(candidate['installability_reason_codes'] as List? ?? const []).join(', ')}')
                  : 'Cannot install this candidate: signed license, upstream source, immutable source revision, and build provenance metadata are required for every package in the dependency closure.',
              style: TextStyle(
                color: candidate['installable'] == true
                    ? MyAgentTokens.textSecondary
                    : MyAgentTokens.warning,
              ),
            ),
            if (candidate['installable'] == true) ...[
              const SizedBox(height: 12),
              Align(
                alignment: Alignment.centerLeft,
                child: FilledButton.icon(
                  key: ValueKey<String>('native-inference-install-runtime-$index'),
                  onPressed: _installingRuntimeId == null
                      ? () => _installRuntimeCandidate(candidate)
                      : null,
                  icon: _installingRuntimeId == runtimeId
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.download_for_offline_outlined),
                  label: Text(
                    _installingRuntimeId == runtimeId
                        ? 'Installing runtime…'
                        : 'Download and install runtime',
                  ),
                ),
              ),
            ],
            if (_installingRuntimeId != null) ...[
              const SizedBox(height: 12),
              Text(
                'Install stage: ${_runtimeInstallStage ?? 'starting'}'
                '${_runtimeInstallTotal > 0 ? ' — $_runtimeInstallCompleted / $_runtimeInstallTotal' : ''}',
                style: const TextStyle(color: MyAgentTokens.textSecondary),
              ),
              const SizedBox(height: 6),
              LinearProgressIndicator(
                value: _runtimeInstallTotal > 0
                    ? (_runtimeInstallCompleted / _runtimeInstallTotal).clamp(0.0, 1.0).toDouble()
                    : null,
              ),
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerRight,
                child: OutlinedButton.icon(
                  onPressed: _runtimeInstallOperationId == null || _runtimeInstallCancelRequested
                      ? null
                      : _cancelRuntimeInstall,
                  icon: const Icon(Icons.cancel_outlined),
                  label: Text(_runtimeInstallCancelRequested ? 'Cancellation requested…' : 'Cancel installation'),
                ),
              ),
            ],
            if (_runtimeInstallMessage != null) ...[
              const SizedBox(height: 8),
              Text(_runtimeInstallMessage!,
                  style: TextStyle(
                    color: _runtimeInstallMessage!.contains('cancelled')
                        ? MyAgentTokens.textSecondary
                        : MyAgentTokens.success,
                  )),
            ],
            if (_runtimeInstallError != null) ...[
              const SizedBox(height: 8),
              Text(_runtimeInstallError!,
                  style: const TextStyle(color: MyAgentTokens.warning)),
            ],
          ],
        ),
      ),
    );
  }

  Widget _statusRow(String label, String value, {Color? color}) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 7),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              flex: 2,
              child: Text(label, style: const TextStyle(color: MyAgentTokens.textSecondary)),
            ),
            const SizedBox(width: 16),
            Expanded(
              flex: 3,
              child: SelectableText(value,
                  style: TextStyle(color: color ?? MyAgentTokens.textPrimary)),
            ),
          ],
        ),
      );

  Widget _section(String title, List<Widget> children) => Card(
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
              const SizedBox(height: 10),
              ...children,
            ],
          ),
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
    final runtimeReady = runtime['ready_for_generation'] == true && runtime['signature_verified'] == true && runtime['artifact_digest_verified'] == true;
    final acquisitionEnabled = status?['runtime_acquisition_enabled'] == true;

    return MyAgentBackdrop(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        appBar: AppBar(
          title: const Text('Local AI setup'),
          leading: IconButton(
            tooltip: 'Back',
            icon: const Icon(Icons.arrow_back),
            onPressed: () => Navigator.maybePop(context),
          ),
          actions: [
            IconButton(
              key: const ValueKey<String>('native-inference-refresh-button'),
              tooltip: 'Refresh status',
              onPressed: loading ? null : _refresh,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        body: loading && status == null
            ? const Center(child: CircularProgressIndicator())
            : ListView(
                padding: const EdgeInsets.all(24),
                children: [
                  if (error != null)
                    _section('Backend connection', [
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
                    ]),
                  if (status != null) ...[
                    _section('Readiness', [
                      _statusRow(
                        'Runtime',
                        runtimeReady ? 'Verified and ready' : (runtime['supported'] == true ? 'Configured; verification pending' : 'Not configured'),
                        color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning,
                      ),
                      _statusRow('Runtime reason', '${runtime['reason_code'] ?? 'UNKNOWN'}'),
                      if (runtime['reason'] is String)
                        _statusRow('Details', runtime['reason'] as String),
                      _statusRow('GGUF runtime', runtimeReady ? 'Trust and real-generation checks passed' : (runtime['supported'] == true ? 'Executable found; trust and real-generation checks pending' : 'Not configured'),
                          color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning),
                      _statusRow('Runtime acquisition', acquisitionEnabled ? 'Enabled' : 'Disabled',
                          color: acquisitionEnabled ? MyAgentTokens.success : MyAgentTokens.warning),
                      _statusRow(
                        'Ollama engine',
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
                    _section('This device', [
                      _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
                      _statusRow('Architecture', '${system['architecture'] ?? 'Unknown'}'),
                      _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
                      _statusRow('Available RAM', _humanBytes(system['available_ram_bytes'])),
                      _statusRow('Available storage on app volume', _humanBytes(system['available_storage_bytes'])),
                      _statusRow(
                        'Runtime status',
                        runtimeReady
                            ? 'GGUF / llama.cpp verified'
                            : runtime['supported'] == true
                                ? 'llama.cpp configured; verification pending'
                                : _checkingLocalOllama
                                ? 'Checking local Ollama…'
                                : _localOllamaError == null
                                    ? 'Ollama'
                                    : 'No compatible local engine detected',
                        color: runtimeReady ||
                                (!_checkingLocalOllama && _localOllamaError == null)
                            ? MyAgentTokens.success
                            : MyAgentTokens.warning,
                      ),
                      _statusRow('Accelerator', '${system['accelerator'] ?? 'Not detected'}'),
                      _statusRow('Reported accelerator memory (total)',
                          _humanBytes(system['accelerator_memory_bytes'])),
                      _statusRow('Available accelerator memory',
                          _humanBytes(system['available_device_memory_bytes'])),
                    ]),
                    _managedStorageSection(),
                    _runtimeCatalogSection(),
                    _runtimeBuildFallbackSection(),
      _officialRuntimeSourcesSection(),
                    _onlineModelCatalogSection(),
                    _ollamaModelPullSection(),
                    _huggingFaceDownloadSection(),
                    _localPromptSection(),
                    _section('Setup status', [
                      const Text(
                        'Device profiling and the signed inference-runtime catalog check run on startup. Model discovery remains separate from runtime discovery; downloads and installation require explicit user action.',
                        style: TextStyle(color: MyAgentTokens.textSecondary),
                      ),
                      const SizedBox(height: 12),
                      const Text(
                        'Runtime installation is currently blocked because this build has no release-owned trusted runtime catalog configured. The install and verification flow is present, but it must stay disabled until the signed manifest endpoint, allowed hosts, and public trust key are supplied by a reviewed release. Do not use guessed URLs, digests, or trust keys.',
                        style: TextStyle(color: MyAgentTokens.textSecondary),
                      ),
                      const SizedBox(height: 14),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: OutlinedButton.icon(
                          key: const ValueKey<String>('native-inference-setup-runtime-security-button'),
                          onPressed: _settingUpRuntimeSecurity ? null : _setupRuntimeSecurityState,
                          icon: _settingUpRuntimeSecurity
                              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                              : const Icon(Icons.security_outlined),
                          label: Text(_settingUpRuntimeSecurity ? 'Preparing security state…' : 'Prepare runtime security state'),
                        ),
                      ),
                      if (_runtimeSecurityMessage != null) ...[
                        const SizedBox(height: 8),
                        Text(_runtimeSecurityMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
                      ],
                      if (_runtimeSecurityError != null) ...[
                        const SizedBox(height: 8),
                        Text(_runtimeSecurityError!, style: const TextStyle(color: MyAgentTokens.warning)),
                      ],
                      const SizedBox(height: 12),
                      if (!runtimeReady)
                        const ListTile(
                          contentPadding: EdgeInsets.zero,
                          leading: Icon(Icons.info_outline, color: MyAgentTokens.warning),
                          title: Text('Runtime not verified'),
                          subtitle: Text(
                            'A configured executable is not enough to mark the runtime ready. Verify its trusted signature, artifact digest, and real GGUF generation before relying on it.',
                          ),
                        ),
                    ]),
                  ],
                ],
              ),
      ),
    );
  }
}
).hasMatch(revision)) {
      setState(() => _runtimeSetupError = 'Enter an immutable 40- or 64-character source commit SHA.');
      return;
    }
    final approved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Build an untrusted runtime candidate?'),
        content: Text(
          'MYAGENT will build llama.cpp from the configured clean source checkout at commit $revision '
          'using backend $_runtimeBuildBackend. This can consume significant CPU, memory, disk and time. '
          'The result will not be installed, activated, trusted, or marked ready; release review and a signed manifest remain required.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(dialogContext).pop(false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.of(dialogContext).pop(true), child: const Text('Build candidate')),
        ],
      ),
    );
    if (approved != true || !mounted) return;
    setState(() {
      _buildingRuntimeFromSource = true;
      _runtimeSetupError = null;
      _runtimeSetupMessage = null;
      _runtimeBuildArtifactPath = null;
    });
    try {
      final result = await NativeInferenceService.buildRuntimeFromSource(
        sourceRevision: revision,
        backend: _runtimeBuildBackend,
        consentGranted: true,
      );
      if (!mounted) return;
      setState(() {
        _runtimeBuildArtifactPath = result['artifact_path'] as String?;
        _runtimeSetupMessage = 'Built an untrusted candidate (${_humanBytes(result['artifact_size_bytes'])}). '
            'It is not installable or ready until signed release review, verified installation and real GGUF generation pass.';
      });
      await _refreshRuntimeSetupDiagnostics();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeSetupError = exception.toString());
      await _refreshRuntimeSetupDiagnostics();
    } finally {
      if (mounted) setState(() => _buildingRuntimeFromSource = false);
    }
  }

  Widget _runtimeBuildFallbackSection() {
    final diagnostics = _runtimeSetupDiagnostics ?? const <String, dynamic>{};
    final target = diagnostics['target'] is Map
        ? Map<String, dynamic>.from(diagnostics['target'] as Map)
        : const <String, dynamic>{};
    final tools = diagnostics['build_tools'] is Map
        ? Map<String, dynamic>.from(diagnostics['build_tools'] as Map)
        : const <String, dynamic>{};
    final trust = diagnostics['runtime_trust'] is Map
        ? Map<String, dynamic>.from(diagnostics['runtime_trust'] as Map)
        : const <String, dynamic>{};
    final fallback = diagnostics['source_build_fallback'] is Map
        ? Map<String, dynamic>.from(diagnostics['source_build_fallback'] as Map)
        : const <String, dynamic>{};
    final missingTools = diagnostics['missing_build_tools'] is List
        ? (diagnostics['missing_build_tools'] as List).whereType<String>().toList()
        : const <String>[];
    final canInstallBuildTools = target['os'] == 'darwin' &&
        missingTools.any((name) => name == 'cmake' || name == 'ninja');
    return _section('Runtime setup and source-build fallback', [
      const Text(
        'The official release feed is discovery-only. MYAGENT installs only a package accepted by the signed Runtime Manifest. If no compatible signed package is available, this fallback can prepare build tools and produce a review candidate; it never bypasses signature, digest, install or inference checks.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 8),
      _statusRow('Detected target', '${target['os'] ?? 'Unknown'} · ${target['architecture'] ?? 'Unknown'}'),
      _statusRow('Signed catalog', '${(diagnostics['signed_runtime_catalog'] is Map ? (diagnostics['signed_runtime_catalog'] as Map)['status'] : null) ?? 'Diagnostics unavailable'}'),
      _statusRow('Source build', '${fallback['status'] ?? 'Not checked'}'),
      for (final name in ['git', 'cmake', 'ninja', 'clang'])
        _statusRow('Build tool: $name', tools[name] is Map && (tools[name] as Map)['available'] == true ? 'Available' : 'Missing'),
      _statusRow('Signature verified', trust['signature_verified'] == true ? 'Yes' : 'No'),
      _statusRow('Artifact digest verified', trust['artifact_digest_verified'] == true ? 'Yes' : 'No'),
      _statusRow('Real inference verified', trust['real_inference_verified'] == true ? 'Yes' : 'No'),
      _statusRow('Runtime ready', trust['runtime_ready'] == true ? 'Yes' : 'No'),
      if (_runtimeSetupError != null) ...[
        const SizedBox(height: 8),
        Text(_runtimeSetupError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_runtimeSetupMessage != null) ...[
        const SizedBox(height: 8),
        Text(_runtimeSetupMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
      ],
      if (_runtimeBuildArtifactPath != null)
        SelectableText('Untrusted build candidate: $_runtimeBuildArtifactPath'),
      const Divider(height: 24),
      const Text('Official release discovery', style: TextStyle(fontWeight: FontWeight.w700)),
      const Text(
        'Latest upstream assets are inspected for this device. This list is not an installation source: an official project URL or upstream API digest does not replace MYAGENT release-signature verification.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 8),
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          onPressed: _loadingOfficialRuntimeDiscovery ? null : _refreshOfficialRuntimeDiscovery,
          icon: _loadingOfficialRuntimeDiscovery
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.cloud_sync_outlined),
          label: Text(_loadingOfficialRuntimeDiscovery ? 'Checking official release…' : 'Discover official release assets'),
        ),
      ),
      if (_officialRuntimeDiscoveryError != null)
        Text(_officialRuntimeDiscoveryError!, style: const TextStyle(color: MyAgentTokens.warning)),
      if (_officialRuntimeDiscovery != null) ...[
        _statusRow('Upstream release', '${_officialRuntimeDiscovery!['release_tag'] ?? 'Not available'}'),
        _statusRow('Discovery status', '${_officialRuntimeDiscovery!['status'] ?? 'Unknown'}'),
        _statusRow('Installation authorized', 'No'),
        if ((_officialRuntimeDiscovery!['candidates'] as List? ?? const []).isEmpty)
          const Text('No matching official release assets were found for the detected target.',
              style: TextStyle(color: MyAgentTokens.textSecondary)),
        ...(_officialRuntimeDiscovery!['candidates'] as List? ?? const []).whereType<Map>().map((raw) {
          final asset = Map<String, dynamic>.from(raw);
          final reasons = asset['installability_reason_codes'] is List
              ? (asset['installability_reason_codes'] as List).whereType<String>().join(', ')
              : 'official_source_discovery_is_not_a_signed_runtime_manifest';
          return Card(
            key: ValueKey<String>('official-runtime-asset-${asset['asset_name'] ?? 'unknown'}'),
            child: Padding(
              padding: const EdgeInsets.all(10),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${asset['asset_name'] ?? 'Unknown asset'}', style: const TextStyle(fontWeight: FontWeight.w700)),
                _statusRow('Size', _humanBytes(asset['size_bytes'])),
                _statusRow('SHA-256 reported', asset['sha256'] is String ? 'Available from upstream API' : 'Unavailable'),
                _statusRow('Trust', 'Unverified upstream artifact'),
                Text('Not installable: $reasons', style: const TextStyle(color: MyAgentTokens.warning)),
              ]),
            ),
          );
        }),
      ],
      const Divider(height: 24),
      const Text('Source-build fallback', style: TextStyle(fontWeight: FontWeight.w700)),
      const SizedBox(height: 10),
      Wrap(spacing: 8, runSpacing: 8, children: [
        OutlinedButton.icon(
          onPressed: _loadingRuntimeSetupDiagnostics || _installingRuntimeBuildTools || _buildingRuntimeFromSource
              ? null : _refreshRuntimeSetupDiagnostics,
          icon: _loadingRuntimeSetupDiagnostics
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.refresh),
          label: const Text('Refresh setup status'),
        ),
        FilledButton.icon(
          onPressed: _installingRuntimeBuildTools || _buildingRuntimeFromSource || !canInstallBuildTools
              ? null : _installRuntimeBuildTools,
          icon: _installingRuntimeBuildTools
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.build_outlined),
          label: Text(_installingRuntimeBuildTools ? 'Installing build tools…' : 'Install macOS build tools'),
        ),
      ]),
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('runtime-source-build-revision'),
        controller: _runtimeBuildRevisionController,
        enabled: !_buildingRuntimeFromSource,
        autocorrect: false,
        decoration: const InputDecoration(
          labelText: 'Immutable llama.cpp source commit SHA',
          hintText: '40- or 64-character commit hash',
        ),
      ),
      const SizedBox(height: 8),
      DropdownButtonFormField<String>(
        key: const ValueKey<String>('runtime-source-build-backend'),
        initialValue: _runtimeBuildBackend,
        decoration: const InputDecoration(labelText: 'Build backend'),
        items: const [
          DropdownMenuItem(value: 'cpu', child: Text('CPU')),
          DropdownMenuItem(value: 'metal', child: Text('Metal (macOS)')),
          DropdownMenuItem(value: 'cuda', child: Text('CUDA (Windows)')),
          DropdownMenuItem(value: 'vulkan', child: Text('Vulkan')),
        ],
        onChanged: _buildingRuntimeFromSource ? null : (value) {
          if (value != null) setState(() => _runtimeBuildBackend = value);
        },
      ),
      const SizedBox(height: 8),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          onPressed: _buildingRuntimeFromSource || _runtimeBuildRevisionController.text.trim().isEmpty
              ? null : _buildRuntimeFromSource,
          icon: _buildingRuntimeFromSource
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.construction_outlined),
          label: Text(_buildingRuntimeFromSource ? 'Building from source…' : 'Build untrusted candidate'),
        ),
      ),
      if (missingTools.isNotEmpty)
        Padding(
          padding: const EdgeInsets.only(top: 8),
          child: Text('Missing: ${missingTools.join(', ')}. CMake/Ninja can be installed automatically only on macOS with Homebrew already installed; missing Clang requires Apple's Command Line Tools and is not installed silently.',
              style: const TextStyle(color: MyAgentTokens.warning)),
        ),
      if (trust['runtime_ready'] != true)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text('Runtime is deliberately not marked ready. Signature, artifact integrity, and real inference must be verified before activation is accepted.',
              style: TextStyle(color: MyAgentTokens.warning)),
        ),
    ]);
  }

  Widget _runtimeCatalogSection() {
    final system = status?['system'] is Map
        ? Map<String, dynamic>.from(status!['system'] as Map)
        : const <String, dynamic>{};
    final target = system['runtime_target'] is Map
        ? Map<String, dynamic>.from(system['runtime_target'] as Map)
        : const <String, dynamic>{};
    return _section('Compatible inference runtime catalog', [
      const Text(
        'The catalog is checked automatically when this page opens. Only signed, verified runtime packages matching this device’s OS, architecture, backend and ABI, and passing declared RAM/storage preflight, are shown as compatible. Rejected signed-manifest entries are listed with their reasons. Installation still requires the release trust and consent gates.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 8),
      _statusRow(
        'Detected target',
        target.isEmpty
            ? 'Unavailable'
            : '${target['os'] ?? 'unknown'} · ${target['architecture'] ?? 'unknown'} · ${target['backend'] ?? 'unknown'} · ${target['abi'] ?? 'unknown'}',
      ),
      _statusRow('Total RAM', _humanBytes(system['total_ram_bytes'])),
      _statusRow('Available RAM', _humanBytes(system['available_ram_bytes'])),
      _statusRow('CPU model reported by OS', '${system['processor'] ?? 'Not reported by OS'}'),
      _statusRow('CPU architecture', '${system['architecture'] ?? 'Unknown'}'),
      _statusRow('Detected accelerator', '${system['accelerator'] ?? 'Not detected'}'),
      _statusRow('Reported accelerator memory', _humanBytes(system['accelerator_memory_bytes'])),
      _statusRow('Available app-volume storage', _humanBytes(system['available_storage_bytes'])),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-check-catalog-button'),
          onPressed: checkingCatalog ? null : _checkCatalog,
          icon: checkingCatalog
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.verified_outlined),
          label: Text(checkingCatalog ? 'Checking trusted catalog…' : 'Refresh runtime catalog'),
        ),
      ),
      if (catalogError != null) ...[
        const SizedBox(height: 8),
        Text(catalogError!, style: const TextStyle(color: MyAgentTokens.warning)),
      ],
      if (catalogMessage != null) ...[
        const SizedBox(height: 8),
        Text(catalogMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
        if (manifestSequence != null)
          _statusRow('Manifest sequence', '$manifestSequence'),
        if (manifestSha256 != null)
          _statusRow('Manifest SHA-256', manifestSha256!),
        if (catalogCandidates.isEmpty)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 8),
            child: Text('No hardware/resource-compatible runtime candidates were returned.',
                style: TextStyle(color: MyAgentTokens.textSecondary)),
          )
        else
          ...catalogCandidates.asMap().entries.map(
                (entry) => _candidateCard(entry.value, entry.key),
              ),
        if (rejectedCatalogCandidates.isNotEmpty) ...[
          const Divider(height: 24),
          const Text(
            'Excluded candidates and reasons',
            style: TextStyle(fontWeight: FontWeight.w700),
          ),
          ...rejectedCatalogCandidates.asMap().entries.map(
                (entry) => _rejectedCandidateCard(entry.value, entry.key),
              ),
        ],
      ],
    ]);
  }

  Widget _rejectedCandidateCard(Map<String, dynamic> candidate, int index) {
    const reasonLabels = <String, String>{
      'device_target_unavailable': 'Device OS/architecture target could not be determined.',
      'operating_system_mismatch': 'Package targets a different operating system.',
      'cpu_architecture_mismatch': 'Package targets a different CPU architecture.',
      'execution_backend_unavailable': 'Required CPU/GPU execution backend is not available on this device.',
      'runtime_abi_mismatch': 'Package ABI does not match this application target.',
      'required_capability_unverified': 'A required CPU/GPU capability has not been verified by the current device probe.',
      'device_resource_profile_unavailable': 'RAM or storage capacity could not be measured safely.',
      'runtime_dependency_closure_unresolved': 'Required runtime dependencies could not be resolved.',
      'runtime_review_metadata_incomplete': 'The signed package is missing required source, license or provenance review metadata.',
      'runtime_entrypoint_kind_not_supported_for_inference': 'The package entrypoint is not supported by the current inference integration.',
      'runtime_adapter_not_supported': 'MYAGENT does not yet have an inference adapter for this runtime engine.',
      'insufficient_available_ram': 'Available RAM is below the signed package requirement.',
      'insufficient_available_storage': 'Available storage is below the required download, extraction and rollback space.',
      'runtime_download_size_limit_exceeded': 'Dependency download exceeds the current installer limit.',
      'runtime_unpacked_size_limit_exceeded': 'Unpacked dependency size exceeds the current installer limit.',
    };
    final rawReasons = candidate['reason_codes'];
    final reasons = rawReasons is List
        ? rawReasons.whereType<String>().map((code) => reasonLabels[code] ?? code).toList()
        : const <String>[];
    final target = [
      candidate['os'],
      candidate['architecture'],
      candidate['backend'],
      candidate['abi'],
    ].whereType<String>().join(' · ');
    return Card(
      key: ValueKey<String>('native-inference-rejected-candidate-$index'),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '${candidate['runtime_id'] ?? 'Unknown runtime'} · ${candidate['version'] ?? 'Unknown version'}',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            if (target.isNotEmpty) _statusRow('Package target', target),
            if (candidate['required_capabilities'] is List)
              _statusRow(
                'Required capabilities',
                (candidate['required_capabilities'] as List).whereType<String>().join(', '),
              ),
            if (candidate['minimum_ram_bytes'] != null)
              _statusRow('Required RAM', _humanBytes(candidate['minimum_ram_bytes'])),
            if (candidate['available_ram_bytes'] != null)
              _statusRow('Available RAM', _humanBytes(candidate['available_ram_bytes'])),
            if (candidate['required_disk_bytes'] != null)
              _statusRow('Required disk space', _humanBytes(candidate['required_disk_bytes'])),
            if (candidate['available_disk_bytes'] != null)
              _statusRow('Available disk space', _humanBytes(candidate['available_disk_bytes'])),
            const SizedBox(height: 6),
            ...reasons.map((reason) => Padding(
                  padding: const EdgeInsets.only(top: 3),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(Icons.info_outline, size: 16, color: MyAgentTokens.warning),
                      const SizedBox(width: 6),
                      Expanded(child: Text(reason)),
                    ],
                  ),
                )),
          ],
        ),
      ),
    );
  }

  Future<void> _setupRuntimeSecurityState() async {
    if (_settingUpRuntimeSecurity) return;
    final approved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Prepare runtime security state?'),
        content: const Text(
          'This creates the private anti-replay checkpoint for the configured trusted runtime manifest. '
          'It does not download or install any runtime. Existing state is never reset or overwritten.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Prepare security state'),
          ),
        ],
      ),
    );
    if (approved != true || !mounted) return;
    setState(() {
      _settingUpRuntimeSecurity = true;
      _runtimeSecurityError = null;
      _runtimeSecurityMessage = null;
    });
    try {
      final result = await NativeInferenceService.setupRuntimeSecurityState(
        consentGranted: true,
      );
      if (!mounted) return;
      setState(() {
        _runtimeSecurityMessage = result['created'] == true
            ? 'Private runtime security state was initialized for trust domain ${result['trust_domain']}.'
            : 'Existing runtime security state is valid for trust domain ${result['trust_domain']}.';
      });
      await _checkCatalog();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeSecurityError = exception.toString());
    } finally {
      if (mounted) setState(() => _settingUpRuntimeSecurity = false);
    }
  }

  String _runtimeCatalogErrorMessage(Object exception) {
    final message = exception.toString();
    if (message.contains('RUNTIME_CATALOG_NOT_CONFIGURED') ||
        message.contains('RUNTIME_CATALOG_CONFIGURATION_INVALID')) {
      return 'No valid release-owned runtime catalog is configured in this build. '
          'The app can report this device profile, but it cannot safely determine which signed runtime packages are available or compatible until the release trust configuration is provisioned.';
    }
    if (message.contains('RUNTIME_CATALOG_TRUST_OR_STATE_REJECTED')) {
      return 'The signed runtime catalog could not be trusted or its anti-replay state is unavailable. No candidates are treated as compatible.';
    }
    return message;
  }

  Future<void> _checkCatalog() async {
    setState(() {
      checkingCatalog = true;
      catalogError = null;
      catalogMessage = null;
      catalogCandidates = const [];
      rejectedCatalogCandidates = const [];
      manifestSequence = null;
      manifestSha256 = null;
    });
    try {
      final result = await NativeInferenceService.checkRuntimeCatalog();
      if (!mounted) return;
      final rawCandidates = result['candidates'];
      final parsedCandidates = rawCandidates is List
          ? rawCandidates
              .whereType<Map>()
              .map((candidate) => Map<String, dynamic>.from(candidate))
              .toList(growable: false)
          : const <Map<String, dynamic>>[];
      final rawRejectedCandidates = result['rejected_candidates'];
      final parsedRejectedCandidates = rawRejectedCandidates is List
          ? rawRejectedCandidates
              .whereType<Map>()
              .map((candidate) => Map<String, dynamic>.from(candidate))
              .toList(growable: false)
          : const <Map<String, dynamic>>[];
      setState(() {
        manifestSequence = result['manifest_sequence'] is int
            ? result['manifest_sequence'] as int
            : null;
        manifestSha256 = result['manifest_sha256'] is String
            ? result['manifest_sha256'] as String
            : null;
        catalogCandidates = parsedCandidates;
        rejectedCatalogCandidates = parsedRejectedCandidates;
        catalogMessage = 'Signed catalog verified. Hardware/resource-compatible candidates: '
            '${parsedCandidates.length}; excluded candidates: ${parsedRejectedCandidates.length}. '
            'No package was downloaded or installed.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => catalogError = _runtimeCatalogErrorMessage(exception));
    } finally {
      if (mounted) setState(() => checkingCatalog = false);
    }
  }

  Future<void> _installRuntimeCandidate(Map<String, dynamic> candidate) async {
    final runtimeId = candidate['runtime_id'];
    final version = candidate['version'];
    final fingerprint = candidate['install_consent_fingerprint'];
    if (_installingRuntimeId != null ||
        candidate['installable'] != true ||
        runtimeId is! String ||
        version is! String ||
        fingerprint is! String) {
      return;
    }

    final rawClosure = candidate['install_closure'];
    final installClosure = rawClosure is List
        ? rawClosure.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList()
        : const <Map<String, dynamic>>[];
    final dependencySummary = installClosure.map((item) =>
        '${item['runtime_id']} ${item['version']} — ${_humanBytes(item['size_bytes'])}, SHA-256 ${item['sha256']}, '
        'license ${item['license_id']}, source ${item['source_url']}@${item['source_revision']}, provenance ${item['provenance_url']}'
    ).join('\n');

    final approved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Install runtime dependency?'),
        content: SingleChildScrollView(
          child: Text(
            'MyAgent will download and install the verified runtime dependency closure.\n\n'
            'Runtime: $runtimeId\nVersion: $version\n'
            'Dependency closure download: ${_humanBytes(candidate['closure_download_bytes'] ?? candidate['size_bytes'])}\n'
            'Unpacked size: ${_humanBytes(candidate['closure_unpacked_bytes'])}\n'
            'Minimum RAM: ${_humanBytes(candidate['closure_minimum_ram_bytes'])} (available: ${_humanBytes(candidate['available_ram_bytes'])})\n'
            'Required disk incl. rollback: ${_humanBytes(candidate['closure_required_disk_bytes'])} (available: ${_humanBytes(candidate['available_disk_bytes'])})\n'
            'Rollback disk reserve: ${_humanBytes(candidate['closure_rollback_reserve_bytes'])}\n'
            'Dependencies:\n${dependencySummary.isEmpty ? runtimeId : dependencySummary}\n\n'
            'The app will re-verify the signed manifest after consent, verify each package digest, '
            'stage and health-check the dependency closure, and activate it atomically. '
            'The current development installer has a 512 MiB total download limit.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Download and install'),
          ),
        ],
      ),
    );
    if (approved != true || !mounted) return;

    setState(() {
      _installingRuntimeId = runtimeId;
      _runtimeInstallOperationId = null;
      _runtimeInstallStage = 'queued';
      _runtimeInstallCompleted = 0;
      _runtimeInstallTotal = 0;
      _runtimeInstallCancelRequested = false;
      _runtimeInstallPolling = true;
      _runtimeInstallError = null;
      _runtimeInstallMessage = null;
    });
    try {
      final operation = await NativeInferenceService.startRuntimeInstallOperation(
        runtimeId: runtimeId,
        version: version,
        candidateFingerprint: fingerprint,
        consentGranted: true,
      );
      final operationId = operation['operation_id'] as String;
      if (!mounted) return;
      setState(() => _runtimeInstallOperationId = operationId);

      await _watchRuntimeInstallOperation(operationId, initial: operation);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeInstallError = exception.toString());
    } finally {
      if (mounted) {
        setState(() {
          _installingRuntimeId = null;
          _runtimeInstallOperationId = null;
          _runtimeInstallCancelRequested = false;
          _runtimeInstallPolling = false;
        });
      }
    }
  }

  Future<void> _resumeRuntimeInstallOperation() async {
    if (_runtimeInstallPolling || !mounted) return;
    setState(() {
      _runtimeInstallPolling = true;
      _runtimeInstallError = null;
      _runtimeInstallMessage = 'Recovering the latest runtime installation status…';
    });
    try {
      final knownId = NativeInferenceService.activeRuntimeInstallOperationId;
      final operation = knownId == null ? await NativeInferenceService.getLatestRuntimeInstallOperation() : await NativeInferenceService.getRuntimeInstallOperation(operationId: knownId);
      if (operation == null) { if (mounted) setState(() => _runtimeInstallMessage = null); return; }
      final operationId = operation['operation_id'] as String;
      if (const {'completed', 'failed', 'cancelled'}.contains(operation['status'])) {
        await _applyRuntimeInstallTerminalState(operation);
        return;
      }
      if (mounted) setState(() => _runtimeInstallOperationId = operationId);
      if (!mounted) return;
      setState(() {
        _installingRuntimeId = operation['runtime_id'] as String? ?? 'runtime';
        _runtimeInstallStage = operation['stage'] as String?;
        _runtimeInstallCompleted = operation['completed'] is int ? operation['completed'] as int : 0;
        _runtimeInstallTotal = operation['total'] is int ? operation['total'] as int : 0;
      });
      await _watchRuntimeInstallOperation(operationId, initial: operation);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _runtimeInstallError = 'Could not restore runtime operation status: $exception');
    } finally {
      if (mounted) setState(() => _runtimeInstallPolling = false);
    }
  }

  Future<void> _watchRuntimeInstallOperation(
    String operationId, {
    required Map<String, dynamic> initial,
  }) async {
    var current = initial;
    while (mounted &&
        !const {'completed', 'failed', 'cancelled'}.contains(current['status'])) {
      setState(() {
        _runtimeInstallStage = current['stage'] as String?;
        _runtimeInstallCompleted = current['completed'] is int ? current['completed'] as int : 0;
        _runtimeInstallTotal = current['total'] is int ? current['total'] as int : 0;
      });
      await Future<void>.delayed(const Duration(seconds: 1));
      if (!mounted) return;
      current = await NativeInferenceService.getRuntimeInstallOperation(
        operationId: operationId,
      );
    }
    if (!mounted) return;
    await _applyRuntimeInstallTerminalState(current);
  }

  Future<void> _applyRuntimeInstallTerminalState(Map<String, dynamic> current) async {
    if (!mounted) return;
    setState(() {
      _runtimeInstallStage = current['stage'] as String?;
      _runtimeInstallCompleted = current['completed'] is int ? current['completed'] as int : 0;
      _runtimeInstallTotal = current['total'] is int ? current['total'] as int : 0;
      if (current['status'] == 'completed') {
        final result = current['result'] is Map ? Map<String, dynamic>.from(current['result'] as Map) : <String, dynamic>{};
        _runtimeInstallMessage = result['runtime_selected_for_inference'] == true ? 'Runtime installed, activated, and selected for inference.' : 'Runtime installed and activated. An explicitly configured executable still takes precedence for inference.';
        _runtimeInstallError = null;
      } else if (current['status'] == 'cancelled') {
        _runtimeInstallMessage = 'Runtime installation was cancelled.';
        _runtimeInstallError = null;
      } else {
        final code = current['error_code'] is String ? current['error_code'] as String : 'RUNTIME_INSTALL_FAILED';
        _runtimeInstallError = 'Runtime installation failed: $code';
        _runtimeInstallMessage = null;
      }
      _installingRuntimeId = null;
      _runtimeInstallOperationId = null;
      _runtimeInstallCancelRequested = false;
    });
    if (current['status'] == 'completed') { await _refresh(); await _refreshManagedStorage(); }
  }

  Future<void> _cancelRuntimeInstall() async {
    final operationId = _runtimeInstallOperationId;
    if (operationId == null || _runtimeInstallCancelRequested) return;
    setState(() => _runtimeInstallCancelRequested = true);
    try {
      final operation = await NativeInferenceService.cancelRuntimeInstallOperation(
        operationId: operationId,
      );
      if (!mounted) return;
      setState(() {
        _runtimeInstallStage = operation['stage'] as String?;
        _runtimeInstallMessage = operation['status'] == 'completed'
            ? 'Runtime activation completed before cancellation could take effect.'
            : 'Cancellation requested; waiting for a safe installer checkpoint…';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _runtimeInstallCancelRequested = false;
        _runtimeInstallError = 'Could not request runtime cancellation: $exception';
      });
    }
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

  Widget _candidateCard(Map<String, dynamic> candidate, int index) {
    final runtimeId = candidate['runtime_id'] is String
        ? candidate['runtime_id'] as String
        : 'Unknown runtime';
    final version = candidate['version'] is String
        ? candidate['version'] as String
        : 'Unknown version';
    final target = [
      candidate['os'],
      candidate['architecture'],
      candidate['backend'],
      candidate['abi'],
    ].whereType<String>().where((value) => value.isNotEmpty).join(' · ');
    final digest = candidate['sha256'] is String
        ? candidate['sha256'] as String
        : 'Unavailable';
    final fingerprint = candidate['candidate_fingerprint'] is String
        ? candidate['candidate_fingerprint'] as String
        : 'Unavailable';
    final licenseId = candidate['license_id'] is String
        ? candidate['license_id'] as String
        : 'Not provided by signed manifest';
    final sourceUrl = candidate['source_url'] is String
        ? candidate['source_url'] as String
        : 'Not provided by signed manifest';
    final provenanceUrl = candidate['provenance_url'] is String
        ? candidate['provenance_url'] as String
        : 'Not provided by signed manifest';
    final sourceRevision = candidate['source_revision'] is String
        ? candidate['source_revision'] as String
        : 'Not provided by signed manifest';
    final reviewMetadataComplete = candidate['review_metadata_complete'] == true;
    final rawClosure = candidate['install_closure'];
    final installClosure = rawClosure is List
        ? rawClosure.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList()
        : const <Map<String, dynamic>>[];
    final dependencySummary = installClosure.map((item) =>
        '${item['runtime_id']} ${item['version']} — ${_humanBytes(item['size_bytes'])}, SHA-256 ${item['sha256']}, '
        'license ${item['license_id']}, source ${item['source_url']}@${item['source_revision']}, provenance ${item['provenance_url']}'
    ).join('\n');

    return Card(
      key: ValueKey<String>('native-inference-candidate-$index'),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('$runtimeId · $version',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
            const SizedBox(height: 8),
            _statusRow('Target', target.isEmpty ? 'Unknown' : target),
            _statusRow('Dependency closure download', _humanBytes(candidate['closure_download_bytes'] ?? candidate['size_bytes'])),
            _statusRow('Unpacked size', _humanBytes(candidate['closure_unpacked_bytes'])),
            _statusRow('Minimum RAM', _humanBytes(candidate['closure_minimum_ram_bytes'])),
            _statusRow('Available RAM', _humanBytes(candidate['available_ram_bytes'])),
            _statusRow('Required disk incl. rollback', _humanBytes(candidate['closure_required_disk_bytes'])),
            _statusRow('Available disk', _humanBytes(candidate['available_disk_bytes'])),
            _statusRow('Rollback disk reserve', _humanBytes(candidate['closure_rollback_reserve_bytes'])),
            _statusRow('Minimum app version',
                '${candidate['minimum_app_version'] ?? 'Not specified'}'),
            _statusRow('SHA-256', digest),
            _statusRow('Candidate fingerprint', fingerprint),
            _statusRow(
              'Install closure fingerprint',
              candidate['install_consent_fingerprint'] is String
                  ? candidate['install_consent_fingerprint'] as String
                  : 'Unavailable',
            ),
            const Divider(height: 24),
            _statusRow('License identifier', licenseId),
            _statusRow('Upstream source', sourceUrl),
            _statusRow('Build provenance', provenanceUrl),
            _statusRow('Source revision', sourceRevision),
            if (installClosure.length > 1) ...[
              const Divider(height: 24),
              const Text('Required dependency closure',
                  style: TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              SelectableText(dependencySummary),
            ],
            const SizedBox(height: 8),
            Text(
              reviewMetadataComplete
                  ? (candidate['installable'] == true
                      ? 'Signed license and provenance metadata is present for the full dependency closure. Installation requires your explicit consent.'
                      : 'Review metadata is present, but the backend reports this candidate is not currently installable: ${(candidate['installability_reason_codes'] as List? ?? const []).join(', ')}')
                  : 'Cannot install this candidate: signed license, upstream source, immutable source revision, and build provenance metadata are required for every package in the dependency closure.',
              style: TextStyle(
                color: candidate['installable'] == true
                    ? MyAgentTokens.textSecondary
                    : MyAgentTokens.warning,
              ),
            ),
            if (candidate['installable'] == true) ...[
              const SizedBox(height: 12),
              Align(
                alignment: Alignment.centerLeft,
                child: FilledButton.icon(
                  key: ValueKey<String>('native-inference-install-runtime-$index'),
                  onPressed: _installingRuntimeId == null
                      ? () => _installRuntimeCandidate(candidate)
                      : null,
                  icon: _installingRuntimeId == runtimeId
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.download_for_offline_outlined),
                  label: Text(
                    _installingRuntimeId == runtimeId
                        ? 'Installing runtime…'
                        : 'Download and install runtime',
                  ),
                ),
              ),
            ],
            if (_installingRuntimeId != null) ...[
              const SizedBox(height: 12),
              Text(
                'Install stage: ${_runtimeInstallStage ?? 'starting'}'
                '${_runtimeInstallTotal > 0 ? ' — $_runtimeInstallCompleted / $_runtimeInstallTotal' : ''}',
                style: const TextStyle(color: MyAgentTokens.textSecondary),
              ),
              const SizedBox(height: 6),
              LinearProgressIndicator(
                value: _runtimeInstallTotal > 0
                    ? (_runtimeInstallCompleted / _runtimeInstallTotal).clamp(0.0, 1.0).toDouble()
                    : null,
              ),
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerRight,
                child: OutlinedButton.icon(
                  onPressed: _runtimeInstallOperationId == null || _runtimeInstallCancelRequested
                      ? null
                      : _cancelRuntimeInstall,
                  icon: const Icon(Icons.cancel_outlined),
                  label: Text(_runtimeInstallCancelRequested ? 'Cancellation requested…' : 'Cancel installation'),
                ),
              ),
            ],
            if (_runtimeInstallMessage != null) ...[
              const SizedBox(height: 8),
              Text(_runtimeInstallMessage!,
                  style: TextStyle(
                    color: _runtimeInstallMessage!.contains('cancelled')
                        ? MyAgentTokens.textSecondary
                        : MyAgentTokens.success,
                  )),
            ],
            if (_runtimeInstallError != null) ...[
              const SizedBox(height: 8),
              Text(_runtimeInstallError!,
                  style: const TextStyle(color: MyAgentTokens.warning)),
            ],
          ],
        ),
      ),
    );
  }

  Widget _statusRow(String label, String value, {Color? color}) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 7),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              flex: 2,
              child: Text(label, style: const TextStyle(color: MyAgentTokens.textSecondary)),
            ),
            const SizedBox(width: 16),
            Expanded(
              flex: 3,
              child: SelectableText(value,
                  style: TextStyle(color: color ?? MyAgentTokens.textPrimary)),
            ),
          ],
        ),
      );

  Widget _section(String title, List<Widget> children) => Card(
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
              const SizedBox(height: 10),
              ...children,
            ],
          ),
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
    final runtimeReady = runtime['ready_for_generation'] == true && runtime['signature_verified'] == true && runtime['artifact_digest_verified'] == true;
    final acquisitionEnabled = status?['runtime_acquisition_enabled'] == true;

    return MyAgentBackdrop(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        appBar: AppBar(
          title: const Text('Local AI setup'),
          leading: IconButton(
            tooltip: 'Back',
            icon: const Icon(Icons.arrow_back),
            onPressed: () => Navigator.maybePop(context),
          ),
          actions: [
            IconButton(
              key: const ValueKey<String>('native-inference-refresh-button'),
              tooltip: 'Refresh status',
              onPressed: loading ? null : _refresh,
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        body: loading && status == null
            ? const Center(child: CircularProgressIndicator())
            : ListView(
                padding: const EdgeInsets.all(24),
                children: [
                  if (error != null)
                    _section('Backend connection', [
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
                    ]),
                  if (status != null) ...[
                    _section('Readiness', [
                      _statusRow(
                        'Runtime',
                        runtimeReady ? 'Available' : 'Not available',
                        color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning,
                      ),
                      _statusRow('Runtime reason', '${runtime['reason_code'] ?? 'UNKNOWN'}'),
                      if (runtime['reason'] is String)
                        _statusRow('Details', runtime['reason'] as String),
                      _statusRow('GGUF runtime', runtimeReady ? 'CLI found; model compatibility is checked during generation' : 'Not configured',
                          color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning),
                      _statusRow('Runtime acquisition', acquisitionEnabled ? 'Enabled' : 'Disabled',
                          color: acquisitionEnabled ? MyAgentTokens.success : MyAgentTokens.warning),
                      _statusRow(
                        'Ollama engine',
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
                    _section('This device', [
                      _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
                      _statusRow('Architecture', '${system['architecture'] ?? 'Unknown'}'),
                      _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
                      _statusRow('Available RAM', _humanBytes(system['available_ram_bytes'])),
                      _statusRow('Available storage on app volume', _humanBytes(system['available_storage_bytes'])),
                      _statusRow(
                        'Recommended available engine',
                        runtimeReady
                            ? 'GGUF / llama.cpp'
                            : _checkingLocalOllama
                                ? 'Checking local Ollama…'
                                : _localOllamaError == null
                                    ? 'Ollama'
                                    : 'No compatible local engine detected',
                        color: runtimeReady ||
                                (!_checkingLocalOllama && _localOllamaError == null)
                            ? MyAgentTokens.success
                            : MyAgentTokens.warning,
                      ),
                      _statusRow('Accelerator', '${system['accelerator'] ?? 'Not detected'}'),
                      _statusRow('Reported accelerator memory (total)',
                          _humanBytes(system['accelerator_memory_bytes'])),
                      _statusRow('Available accelerator memory',
                          _humanBytes(system['available_device_memory_bytes'])),
                    ]),
                    _managedStorageSection(),
                    _runtimeCatalogSection(),
      _officialRuntimeSourcesSection(),
                    _onlineModelCatalogSection(),
                    _ollamaModelPullSection(),
                    _huggingFaceDownloadSection(),
                    _localPromptSection(),
                    _section('Setup status', [
                      const Text(
                        'Device profiling and the signed inference-runtime catalog check run on startup. Model discovery remains separate from runtime discovery; downloads and installation require explicit user action.',
                        style: TextStyle(color: MyAgentTokens.textSecondary),
                      ),
                      const SizedBox(height: 12),
                      const Text(
                        'Runtime installation is currently blocked because this build has no release-owned trusted runtime catalog configured. The install and verification flow is present, but it must stay disabled until the signed manifest endpoint, allowed hosts, and public trust key are supplied by a reviewed release. Do not use guessed URLs, digests, or trust keys.',
                        style: TextStyle(color: MyAgentTokens.textSecondary),
                      ),
                      const SizedBox(height: 14),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: OutlinedButton.icon(
                          key: const ValueKey<String>('native-inference-setup-runtime-security-button'),
                          onPressed: _settingUpRuntimeSecurity ? null : _setupRuntimeSecurityState,
                          icon: _settingUpRuntimeSecurity
                              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                              : const Icon(Icons.security_outlined),
                          label: Text(_settingUpRuntimeSecurity ? 'Preparing security state…' : 'Prepare runtime security state'),
                        ),
                      ),
                      if (_runtimeSecurityMessage != null) ...[
                        const SizedBox(height: 8),
                        Text(_runtimeSecurityMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
                      ],
                      if (_runtimeSecurityError != null) ...[
                        const SizedBox(height: 8),
                        Text(_runtimeSecurityError!, style: const TextStyle(color: MyAgentTokens.warning)),
                      ],
                      const SizedBox(height: 12),
                      if (!runtimeReady)
                        const ListTile(
                          contentPadding: EdgeInsets.zero,
                          leading: Icon(Icons.info_outline, color: MyAgentTokens.warning),
                          title: Text('Runtime not configured'),
                          subtitle: Text(
                            'You can continue running Flutter and FastAPI separately during development. This screen reports readiness but does not change your environment.',
                          ),
                        ),
                    ]),
                  ],
                ],
              ),
      ),
    );
  }
}
