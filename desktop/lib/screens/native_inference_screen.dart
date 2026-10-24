import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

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
  String? catalogMessage;
  String? catalogError;
  int? manifestSequence;
  String? manifestSha256;
  List<Map<String, dynamic>> catalogCandidates = const [];
  final TextEditingController _repoController = TextEditingController();
  final TextEditingController _revisionController = TextEditingController();
  final TextEditingController _filenameController = TextEditingController();
  Map<String, dynamic>? _reviewedArtifact;
  bool _reviewingArtifact = false;
  bool _downloadingArtifact = false;
  bool _downloadConsent = false;
  String? _artifactMessage;
  String? _artifactError;
  List<Map<String, dynamic>> _localModels = const [];
  String? _selectedLocalModel;
  bool _loadingLocalModels = false;
  bool _generating = false;
  final TextEditingController _promptController = TextEditingController();
  String? _generationResponse;
  String? _generationError;
  String? _selectedGgufPath;
  bool _ggufGenerating = false;
  final TextEditingController _ggufPromptController = TextEditingController();
  String? _ggufResponse;
  String? _ggufError;
  Map<String, dynamic>? _managedStorage;
  bool _settingUpStorage = false;
  String? _storageError;
  String? _storageMessage;

  @override
  void initState() {
    super.initState();
    _refresh();
    _refreshLocalModels();
    _refreshManagedStorage();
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
    _filenameController.dispose();
    _promptController.dispose();
    _ggufPromptController.dispose();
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

  Future<void> _refreshLocalModels() async {
    setState(() {
      _loadingLocalModels = true;
      _generationError = null;
    });
    try {
      final models = await NativeInferenceService.listLocalOllamaModels();
      if (!mounted) return;
      setState(() {
        _localModels = models;
        if (_selectedLocalModel == null ||
            !models.any((model) => model['model_id'] == _selectedLocalModel)) {
          _selectedLocalModel = models.isEmpty ? null : models.first['model_id'] as String;
        }
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _localModels = const [];
        _selectedLocalModel = null;
        _generationError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _loadingLocalModels = false);
    }
  }

  Future<void> _generateLocalPrompt() async {
    final model = _selectedLocalModel;
    final prompt = _promptController.text.trim();
    if (model == null || prompt.isEmpty || _generating) return;
    setState(() {
      _generating = true;
      _generationError = null;
      _generationResponse = null;
    });
    try {
      final result = await NativeInferenceService.generateWithLocalOllama(
        model: model,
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

  Widget _localInferenceSection() {
    return _section('Run a local model', [
      const Text(
        'Runs a prompt against an already-installed Ollama model on this machine. This does not download or install a model or Runtime.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 12),
      Row(
        children: [
          Expanded(
            child: DropdownButtonFormField<String>(
              key: const ValueKey<String>('native-inference-local-model'),
              initialValue: _selectedLocalModel,
              decoration: const InputDecoration(labelText: 'Installed local model'),
              items: _localModels.map((model) {
                final id = model['model_id'] as String;
                return DropdownMenuItem<String>(value: id, child: Text(id));
              }).toList(growable: false),
              onChanged: _generating ? null : (value) => setState(() => _selectedLocalModel = value),
            ),
          ),
          const SizedBox(width: 8),
          IconButton(
            key: const ValueKey<String>('native-inference-refresh-local-models'),
            tooltip: 'Refresh local models',
            onPressed: _loadingLocalModels || _generating ? null : _refreshLocalModels,
            icon: _loadingLocalModels
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.refresh),
          ),
        ],
      ),
      if (_localModels.isEmpty)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text(
            'No local Ollama models found. Start Ollama and install a model, then refresh this list.',
            style: TextStyle(color: MyAgentTokens.textSecondary),
          ),
        ),
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('native-inference-prompt'),
        controller: _promptController,
        minLines: 3,
        maxLines: 8,
        maxLength: 100000,
        onChanged: (_) => setState(() {}),
        enabled: !_generating,
        decoration: const InputDecoration(
          labelText: 'Prompt',
          hintText: 'Enter a prompt to run locally…',
          alignLabelWithHint: true,
          border: OutlineInputBorder(),
        ),
      ),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-run-prompt'),
          onPressed: _selectedLocalModel != null && _promptController.text.trim().isNotEmpty && !_generating
              ? _generateLocalPrompt
              : null,
          icon: _generating
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.play_arrow),
          label: Text(_generating ? 'Generating…' : 'Run prompt'),
        ),
      ),
      if (_generationError != null) ...[
        const SizedBox(height: 8),
        Text(_generationError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_generationResponse != null) ...[
        const SizedBox(height: 12),
        const Text('Model response', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 6),
        SelectableText(_generationResponse!),
      ],
    ]);
  }

  Future<void> _pickGgufModel() async {
    try {
      final result = await FilePicker.pickFile(
        type: FileType.custom,
        allowedExtensions: const ['gguf'],
      );
      if (!mounted || result == null) return;
      final path = result.path;
      if (path == null || path.trim().isEmpty) {
        setState(() => _ggufError = 'The selected file did not expose a local filesystem path.');
        return;
      }
      setState(() {
        _selectedGgufPath = path;
        _ggufError = null;
        _ggufResponse = null;
      });
    } catch (exception) {
      if (mounted) setState(() => _ggufError = exception.toString());
    }
  }

  Future<void> _generateGgufPrompt() async {
    final path = _selectedGgufPath;
    final prompt = _ggufPromptController.text.trim();
    if (path == null || prompt.isEmpty || _ggufGenerating) return;
    setState(() {
      _ggufGenerating = true;
      _ggufError = null;
      _ggufResponse = null;
    });
    try {
      final result = await NativeInferenceService.generateWithLocalGGUF(
        modelPath: path,
        prompt: prompt,
      );
      if (!mounted) return;
      setState(() => _ggufResponse = result['response'] as String);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _ggufError = exception.toString());
    } finally {
      if (mounted) setState(() => _ggufGenerating = false);
    }
  }

  Widget _localGgufSection() {
    return _section('Load and run a local GGUF model', [
      const Text(
        'Choose a .gguf file from this computer. When you run a prompt, the configured llama.cpp CLI loads that file and generates a response. No Release build or runtime download is required; a compatible llama.cpp executable must already be configured for the development backend.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 12),
      Wrap(
        spacing: 8,
        runSpacing: 8,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          OutlinedButton.icon(
            key: const ValueKey<String>('native-inference-pick-gguf'),
            onPressed: _ggufGenerating ? null : _pickGgufModel,
            icon: const Icon(Icons.folder_open_outlined),
            label: const Text('Choose GGUF file'),
          ),
          if (_selectedGgufPath != null)
            OutlinedButton(
              onPressed: _ggufGenerating ? null : () => setState(() {
                _selectedGgufPath = null;
                _ggufResponse = null;
                _ggufError = null;
              }),
              child: const Text('Clear selection'),
            ),
        ],
      ),
      if (_selectedGgufPath != null) ...[
        const SizedBox(height: 8),
        SelectableText(_selectedGgufPath!, key: const ValueKey<String>('native-inference-selected-gguf-path')),
      ] else
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text('No GGUF file selected.', style: TextStyle(color: MyAgentTokens.textSecondary)),
        ),
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('native-inference-gguf-prompt'),
        controller: _ggufPromptController,
        minLines: 3,
        maxLines: 8,
        maxLength: 100000,
        enabled: !_ggufGenerating,
        onChanged: (_) => setState(() {}),
        decoration: const InputDecoration(
          labelText: 'Prompt for GGUF model',
          hintText: 'Ask the selected local model…',
          alignLabelWithHint: true,
          border: OutlineInputBorder(),
        ),
      ),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-run-gguf-prompt'),
          onPressed: _selectedGgufPath != null &&
                  _ggufPromptController.text.trim().isNotEmpty &&
                  !_ggufGenerating
              ? _generateGgufPrompt
              : null,
          icon: _ggufGenerating
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.play_arrow),
          label: Text(_ggufGenerating ? 'Loading model and generating…' : 'Load model and run prompt'),
        ),
      ),
      if (_ggufGenerating)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text('The model is loaded by the local runtime for this generation request. Large models may take several minutes.', style: TextStyle(color: MyAgentTokens.textSecondary)),
        ),
      if (_ggufError != null) ...[
        const SizedBox(height: 8),
        Text(_ggufError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_ggufResponse != null) ...[
        const SizedBox(height: 12),
        const Text('GGUF model response', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 6),
        SelectableText(_ggufResponse!),
      ],
    ]);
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
      setState(() {
        _artifactMessage = 'Download completed and SHA-256 verified. Saved '
            '${result['artifact_filename']} (${_humanBytes(result['size_bytes'])}). '
            'The downloaded file is now selected in the local GGUF runner.';
        _selectedGgufPath = result['path'] as String;
        _ggufError = null;
        _ggufResponse = null;
        _downloadConsent = false;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _artifactError = exception.toString());
    } finally {
      if (mounted) setState(() => _downloadingArtifact = false);
    }
  }

  Widget _huggingFaceDownloadSection() {
    final review = _reviewedArtifact;
    final reviewComplete = review?['review_metadata_complete'] == true;
    return _section('Download a model artifact', [
      const Text(
        'Downloads one selected file from a pinned Hugging Face commit. After digest verification, the downloaded GGUF is selected in the local runner; a configured compatible llama.cpp executable is still required.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('hf-model-repo-id'),
        controller: _repoController,
        decoration: const InputDecoration(labelText: 'Repository ID', hintText: 'organization/model'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-revision'),
        controller: _revisionController,
        decoration: const InputDecoration(labelText: 'Immutable commit SHA', hintText: '40-character commit SHA'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-filename'),
        controller: _filenameController,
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
            onPressed: reviewComplete && _downloadConsent && !_downloadingArtifact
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

  Future<void> _checkCatalog() async {
    setState(() {
      checkingCatalog = true;
      catalogError = null;
      catalogMessage = null;
      catalogCandidates = const [];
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
      setState(() {
        manifestSequence = result['manifest_sequence'] is int
            ? result['manifest_sequence'] as int
            : null;
        manifestSha256 = result['manifest_sha256'] is String
            ? result['manifest_sha256'] as String
            : null;
        catalogCandidates = parsedCandidates;
        catalogMessage = 'Signed catalog verified. Compatible candidates: '
            '${parsedCandidates.length}. Review details below; no package was downloaded or installed.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => checkingCatalog = false);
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
            _statusRow('Package size', _humanBytes(candidate['size_bytes'])),
            _statusRow('Minimum app version',
                '${candidate['minimum_app_version'] ?? 'Not specified'}'),
            _statusRow('SHA-256', digest),
            _statusRow('Candidate fingerprint', fingerprint),
            const Divider(height: 24),
            _statusRow('License identifier', licenseId),
            _statusRow('Upstream source', sourceUrl),
            _statusRow('Build provenance', provenanceUrl),
            _statusRow('Source revision', sourceRevision),
            const SizedBox(height: 8),
            Text(
              reviewMetadataComplete
                  ? 'Signed review metadata is present. Approval, download and installation remain disabled pending the candidate-bound consent and safe activation lifecycle.'
                  : 'Cannot approve this candidate: the signed manifest does not include all required license/provenance fields. Approval, download and installation remain disabled.',
              style: TextStyle(
                color: reviewMetadataComplete
                    ? MyAgentTokens.textSecondary
                    : MyAgentTokens.warning,
              ),
            ),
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
    final runtimeReady = runtime['supported'] == true;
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
                    ]),
                    _section('This device', [
                      _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
                      _statusRow('Architecture', '${system['architecture'] ?? 'Unknown'}'),
                      _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
                      _statusRow('Available RAM', _humanBytes(system['available_ram_bytes'])),
                      _statusRow('Accelerator', '${system['accelerator'] ?? 'Not detected'}'),
                      _statusRow('Available accelerator memory',
                          _humanBytes(system['available_device_memory_bytes'])),
                    ]),
                    _managedStorageSection(),
                    _localGgufSection(),
                    _localInferenceSection(),
                    _huggingFaceDownloadSection(),
                    _section('Setup status', [
                      const Text(
                        'Startup remains read-only: MyAgent does not fetch a catalog, download a runtime, or install anything automatically.',
                        style: TextStyle(color: MyAgentTokens.textSecondary),
                      ),
                      const SizedBox(height: 12),
                      const Text(
                        'A verified catalog is only a discovery step. Candidate approval and installation remain disabled until license/provenance review, explicit fingerprint-bound consent, and the runtime staging/health-check/rollback flow are connected.',
                        style: TextStyle(color: MyAgentTokens.textSecondary),
                      ),
                      const SizedBox(height: 14),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: FilledButton.icon(
                          key: const ValueKey<String>('native-inference-check-catalog-button'),
                          onPressed: checkingCatalog ? null : _checkCatalog,
                          icon: checkingCatalog
                              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                              : const Icon(Icons.verified_outlined),
                          label: Text(checkingCatalog ? 'Checking trusted catalog…' : 'Check runtime catalog'),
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
                            child: Text('No compatible runtime candidates were returned.',
                                style: TextStyle(color: MyAgentTokens.textSecondary)),
                          )
                        else
                          ...catalogCandidates.asMap().entries.map(
                                (entry) => _candidateCard(entry.value, entry.key),
                              ),
                      ],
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
