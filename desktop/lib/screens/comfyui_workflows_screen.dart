import 'dart:math';
import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';

import '../design_system/myagent_components.dart';
import '../design_system/myagent_tokens.dart';
import '../services/comfyui_workflow_service.dart';
import '../services/task_service.dart';

typedef ComfyUIWorkflowPicker = Future<Uint8List?> Function();
typedef ComfyUIAssetLoader =
    Future<Uint8List> Function({
      required String task,
      required String assetId,
      required String requestId,
      required String conversationId,
    });
typedef ComfyUIWorkflowExecutor =
    Future<Map<String, dynamic>> Function({
      required Map<String, dynamic> graph,
      required String task,
      required List<String> outputNodeIds,
      required String requestId,
      required String conversationId,
    });
typedef ComfyUIProcessAttacher =
    Future<Map<String, dynamic>> Function({
      required int processId,
      required int port,
      required bool trustedLocalAcknowledged,
    });
typedef ComfyUIProcessDetacher = Future<Map<String, dynamic>> Function();
typedef ComfyUITranscriptPublisher =
    Future<bool> Function({
      required String conversationId,
      required String content,
      required String requestId,
    });

class ComfyUIWorkflowsScreen extends StatefulWidget {
  const ComfyUIWorkflowsScreen({
    super.key,
    this.loadStatus = ComfyUIWorkflowService.getStatus,
    this.attachProcess = ComfyUIWorkflowService.attachUserProcess,
    this.detachProcess = ComfyUIWorkflowService.detachUserProcess,
    this.pickWorkflow = _pickWorkflowFile,
    this.executeWorkflow,
    this.createExecutionClient,
    this.loadAssetBytes,
    this.ensureConversation,
    this.onConversationUpdated,
    this.publishMessage = _publishTranscriptMessage,
  });

  final Future<Map<String, dynamic>> Function() loadStatus;
  final ComfyUIProcessAttacher attachProcess;
  final ComfyUIProcessDetacher detachProcess;
  final ComfyUIWorkflowPicker pickWorkflow;
  final ComfyUIWorkflowExecutor? executeWorkflow;
  final http.Client Function()? createExecutionClient;
  final ComfyUIAssetLoader? loadAssetBytes;
  final Future<String?> Function()? ensureConversation;
  final Future<void> Function()? onConversationUpdated;
  final ComfyUITranscriptPublisher publishMessage;

  static Future<bool> _publishTranscriptMessage({
    required String conversationId,
    required String content,
    required String requestId,
  }) => TaskService.appendConversationMessage(
    conversationId,
    role: 'assistant',
    content: content,
    requestId: requestId,
  );

  static Future<Uint8List?> _pickWorkflowFile() async {
    final file = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: const ['json'],
    );
    if (file == null) return null;
    return file.readAsBytes();
  }

  @override
  State<ComfyUIWorkflowsScreen> createState() => _ComfyUIWorkflowsScreenState();
}

class _ComfyUIWorkflowsScreenState extends State<ComfyUIWorkflowsScreen> {
  final TextEditingController _outputNodeController = TextEditingController();
  final TextEditingController _processIdController = TextEditingController();
  final TextEditingController _portController = TextEditingController(
    text: '8188',
  );
  Map<String, dynamic>? _status;
  Map<String, dynamic>? _graph;
  Map<String, dynamic>? _execution;
  String? _workflowFileName;
  String _task = 'image';
  Object? _error;
  late http.Client _executionClient;
  bool _loading = true;
  bool _importing = false;
  bool _executing = false;
  bool _cancelling = false;
  bool _published = false;
  bool _publishing = false;
  bool _refreshingConversation = false;
  bool _attaching = false;
  bool _detaching = false;
  bool _trustedLocalAcknowledged = false;
  String? _publicationError;
  String? _conversationRefreshError;

  @override
  void initState() {
    super.initState();
    _executionClient = widget.createExecutionClient?.call() ?? http.Client();
    _refresh();
  }

  @override
  void dispose() {
    _outputNodeController.dispose();
    _processIdController.dispose();
    _portController.dispose();
    _executionClient.close();
    super.dispose();
  }

  Future<Uint8List> _loadAssetBytes({
    required String task,
    required String assetId,
    required String requestId,
    required String conversationId,
  }) {
    final injectedLoader = widget.loadAssetBytes;
    if (injectedLoader != null) {
      return injectedLoader(
        task: task,
        assetId: assetId,
        requestId: requestId,
        conversationId: conversationId,
      );
    }
    return ComfyUIWorkflowService.getAssetBytes(
      task: task,
      assetId: assetId,
      requestId: requestId,
      conversationId: conversationId,
      client: _executionClient,
    );
  }

  Future<void> _refresh() async {
    if (_loading && _status != null) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final status = await widget.loadStatus();
      if (!mounted) return;
      setState(() {
        _status = status;
        _loading = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error;
        _loading = false;
      });
    }
  }

  Future<void> _attachUserProcess() async {
    final processId = int.tryParse(_processIdController.text.trim());
    final port = int.tryParse(_portController.text.trim());
    if (processId == null ||
        processId <= 1 ||
        port == null ||
        port < 1024 ||
        port > 65535) {
      setState(
        () => _error = const FormatException(
          'Enter a valid ComfyUI process ID and TCP port (1024–65535).',
        ),
      );
      return;
    }
    if (!_trustedLocalAcknowledged) {
      setState(
        () => _error = StateError(
          'Explicit Trusted Local acknowledgement is required before attachment.',
        ),
      );
      return;
    }
    setState(() {
      _attaching = true;
      _error = null;
    });
    try {
      await widget.attachProcess(
        processId: processId,
        port: port,
        trustedLocalAcknowledged: true,
      );
      if (!mounted) return;
      await _refresh();
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _attaching = false);
    }
  }

  Future<void> _detachUserProcess() async {
    if (_executing || _attaching || _detaching) return;
    setState(() {
      _detaching = true;
      _error = null;
    });
    try {
      await widget.detachProcess();
      if (!mounted) return;
      setState(() => _trustedLocalAcknowledged = false);
      await _refresh();
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _detaching = false);
    }
  }

  Future<void> _importWorkflow() async {
    setState(() {
      _importing = true;
      _error = null;
    });
    try {
      final bytes = await widget.pickWorkflow();
      if (bytes == null) return;
      final graph = ComfyUIWorkflowService.parseWorkflowGraph(bytes);
      if (!mounted) return;
      setState(() {
        _graph = graph;
        _workflowFileName = 'Imported ComfyUI JSON';
        _execution = null;
      });
    } catch (error) {
      if (mounted) setState(() => _error = error);
    } finally {
      if (mounted) setState(() => _importing = false);
    }
  }

  List<String> _selectedOutputNodeIds() => _outputNodeController.text
      .split(',')
      .map((value) => value.trim())
      .where((value) => value.isNotEmpty)
      .toList(growable: false);

  String _newRequestIdentity() {
    final random = Random.secure();
    final value = List.generate(
      16,
      (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
    ).join();
    return value;
  }

  void _cancelExecution() {
    if (!_executing || _cancelling) return;
    final activeClient = _executionClient;
    final replacement = widget.createExecutionClient?.call() ?? http.Client();
    setState(() {
      _cancelling = true;
      _error = null;
    });
    _executionClient = identical(replacement, activeClient)
        ? http.Client()
        : replacement;
    // Closing the request's HTTP client drops the local API connection. The
    // Backend observes the disconnect and cancels this request; it does not
    // terminate or take ownership of the user's ComfyUI process.
    activeClient.close();
  }

  Future<void> _execute() async {
    final graph = _graph;
    final outputNodeIds = _selectedOutputNodeIds();
    if (graph == null || outputNodeIds.isEmpty) {
      setState(
        () => _error = StateError(
          'Import a workflow and enter at least one output node ID.',
        ),
      );
      return;
    }
    if (outputNodeIds.toSet().length != outputNodeIds.length) {
      setState(() => _error = StateError('Output node IDs must be unique.'));
      return;
    }
    setState(() {
      _executing = true;
      _cancelling = false;
      _error = null;
      _publicationError = null;
      _conversationRefreshError = null;
      _published = false;
      _publishing = false;
      _execution = null;
    });
    try {
      final conversationId = await widget.ensureConversation?.call();
      if (!mounted || _cancelling) return;
      if (conversationId == null || conversationId.trim().isEmpty) {
        throw StateError(
          'Start or select a Chat conversation before executing a ComfyUI workflow.',
        );
      }
      final identity = _newRequestIdentity();
      final executor = widget.executeWorkflow;
      final result = executor == null
          ? await ComfyUIWorkflowService.executeWorkflow(
              graph: graph,
              task: _task,
              outputNodeIds: outputNodeIds,
              requestId: identity,
              conversationId: conversationId,
              client: _executionClient,
            )
          : await executor(
              graph: graph,
              task: _task,
              outputNodeIds: outputNodeIds,
              requestId: identity,
              conversationId: conversationId,
            );
      if (!mounted || _cancelling) return;
      setState(() {
        _execution = {
          ...result,
          'request_id': identity,
          'conversation_id': conversationId,
        };
        _executing = false;
      });
      await _publishExecution(result, identity, conversationId);
    } catch (error) {
      if (mounted && !_cancelling) setState(() => _error = error);
    } finally {
      if (mounted) {
        setState(() {
          _executing = false;
          if (_cancelling) {
            _error = StateError('Workflow execution cancelled.');
            _cancelling = false;
          }
        });
      }
    }
  }

  Future<void> _publishCurrentExecution() async {
    final execution = _execution;
    if (execution == null) return;
    final requestId = execution['request_id'];
    final conversationId = execution['conversation_id'];
    if (requestId is! String || conversationId is! String) return;
    await _publishExecution(execution, requestId, conversationId);
  }

  Future<void> _refreshPublishedConversation() async {
    if (!_published || _refreshingConversation) return;
    setState(() {
      _refreshingConversation = true;
      _conversationRefreshError = null;
    });
    try {
      await widget.onConversationUpdated?.call();
    } catch (error) {
      if (mounted) {
        setState(
          () => _conversationRefreshError =
              'Output was published, but the active Chat view could not refresh: $error',
        );
      }
    } finally {
      if (mounted) {
        setState(() => _refreshingConversation = false);
      }
    }
  }

  Future<void> _publishExecution(
    Map<String, dynamic> execution,
    String requestId,
    String conversationId,
  ) async {
    if (_published || _publishing) return;
    final task = execution['task'];
    final assets = execution['assets'];
    if ((task != 'image' && task != 'video') ||
        assets is! List ||
        assets.isEmpty ||
        assets.length > 64) {
      if (mounted)
        setState(
          () => _publicationError =
              'The execution returned no publishable Chat assets.',
        );
      return;
    }
    final idPattern = task == 'image'
        ? RegExp(r'^ast_[A-Za-z0-9_-]{32}

  @override
  Widget build(BuildContext context) => MyAgentBackdrop(
    child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        title: const Text('ComfyUI Workflows'),
        backgroundColor: Colors.transparent,
        elevation: 0,
        actions: [
          IconButton(
            key: const ValueKey('comfyui-status-refresh'),
            tooltip: 'Refresh status',
            onPressed: _loading ? null : _refresh,
            icon: const Icon(Icons.refresh_rounded),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: _loading && _status == null
                ? const Center(child: CircularProgressIndicator())
                : _content(),
          ),
        ),
      ),
    ),
  );

  Widget _content() {
    final status = _status;
    if (status == null) {
      return _Panel(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'ComfyUI status unavailable',
              style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 10),
            Text(
              _error?.toString() ?? 'The Backend did not return a status.',
              style: const TextStyle(color: MyAgentTokens.textSecondary),
            ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: _loading ? null : _refresh,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Retry'),
            ),
          ],
        ),
      );
    }

    final available = status['available'] == true;
    final tasks = (status['supported_tasks'] as List).cast<String>();
    final disclosure = status['custom_nodes_disclosure'] as String?;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Panel(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    available
                        ? Icons.check_circle_outline
                        : Icons.pause_circle_outline,
                    color: available
                        ? MyAgentTokens.success
                        : MyAgentTokens.warning,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      available
                          ? 'ComfyUI Product is available'
                          : 'ComfyUI Product is not configured',
                      style: const TextStyle(
                        fontSize: 19,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              _StatusRow(
                label: 'Execution mode',
                value: status['execution_mode'].toString(),
              ),
              _StatusRow(
                label: 'Process lifecycle',
                value: status['process_lifecycle'].toString(),
              ),
              _StatusRow(label: 'Supported tasks', value: tasks.join(', ')),
              if (available &&
                  status['execution_mode'] == 'user_owned_trusted_local') ...[
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  key: const ValueKey('comfyui-detach-process'),
                  onPressed: _detaching || _executing || _attaching
                      ? null
                      : _detachUserProcess,
                  icon: _detaching
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.link_off_rounded),
                  label: Text(
                    _detaching
                        ? 'Detaching ComfyUI…'
                        : 'Detach ComfyUI (leave process running)',
                  ),
                ),
              ],
              if (!available) ...[
                const SizedBox(height: 16),
                const Divider(),
                const Text(
                  'Attach your running ComfyUI process',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 6),
                const Text(
                  'MYAGENT will attach to the exact process ID and loopback port you provide. It will verify same-user ownership, process identity, the 127.0.0.1 listener and the ComfyUI API before enabling execution. MYAGENT will not launch, stop or manage this process.',
                  style: TextStyle(color: MyAgentTokens.textSecondary),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-process-id'),
                  controller: _processIdController,
                  enabled: !_attaching,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'ComfyUI process ID (PID)',
                    hintText: 'e.g. 12345',
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-process-port'),
                  controller: _portController,
                  enabled: !_attaching,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'ComfyUI API port',
                    hintText: '8188',
                  ),
                ),
                const SizedBox(height: 8),
                Material(
                  color: Colors.transparent,
                  child: CheckboxListTile(
                    key: const ValueKey('comfyui-trusted-local-ack'),
                    contentPadding: EdgeInsets.zero,
                    controlAffinity: ListTileControlAffinity.leading,
                    value: _trustedLocalAcknowledged,
                    onChanged: _attaching
                        ? null
                        : (value) => setState(
                            () => _trustedLocalAcknowledged = value == true,
                          ),
                    title: const Text(
                      'I understand and accept Trusted Local execution',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: const Text(
                      'Selected workflows and Custom Nodes may execute arbitrary code with my user privileges. MYAGENT provides no OS sandbox, network-egress denial or filesystem confinement.',
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                FilledButton.icon(
                  key: const ValueKey('comfyui-attach-process'),
                  onPressed: _attaching || !_trustedLocalAcknowledged
                      ? null
                      : _attachUserProcess,
                  icon: _attaching
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.link_rounded),
                  label: Text(
                    _attaching
                        ? 'Verifying process…'
                        : 'Attach ComfyUI process',
                  ),
                ),
              ],
            ],
          ),
        ),
        if (disclosure != null) ...[
          const SizedBox(height: 16),
          _Panel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(
                  children: [
                    Icon(
                      Icons.warning_amber_rounded,
                      color: MyAgentTokens.warning,
                    ),
                    SizedBox(width: 9),
                    Expanded(
                      child: Text(
                        'Trusted Local execution disclosure',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text(
                  disclosure,
                  style: const TextStyle(color: MyAgentTokens.textSecondary),
                ),
              ],
            ),
          ),
        ],
        const SizedBox(height: 16),
        _Panel(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Import and execute a native ComfyUI workflow',
                style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 8),
              const Text(
                'Choose a ComfyUI API-format prompt JSON (Save (API Format)). The ordinary UI workflow export is not the API prompt graph. Model family, weights and nodes remain user-selected; MYAGENT forwards the native graph without an application-owned model or template catalog.',
                style: TextStyle(color: MyAgentTokens.textSecondary),
              ),
              const SizedBox(height: 14),
              OutlinedButton.icon(
                key: const ValueKey('comfyui-import-workflow'),
                onPressed: _importing ? null : _importWorkflow,
                icon: const Icon(Icons.file_open_outlined),
                label: Text(_importing ? 'Importing…' : 'Import workflow JSON'),
              ),
              if (_graph != null) ...[
                const SizedBox(height: 8),
                Text(
                  '${_workflowFileName ?? 'Workflow'} · ${_graph!.length} nodes',
                  key: const ValueKey('comfyui-imported-workflow'),
                  style: const TextStyle(color: MyAgentTokens.success),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: _task,
                  decoration: const InputDecoration(labelText: 'Output task'),
                  items: const [
                    DropdownMenuItem(value: 'image', child: Text('Image')),
                    DropdownMenuItem(value: 'video', child: Text('Video')),
                  ],
                  onChanged: _executing
                      ? null
                      : (value) => setState(() => _task = value ?? 'image'),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-output-node-ids'),
                  controller: _outputNodeController,
                  enabled: !_executing,
                  decoration: const InputDecoration(
                    labelText: 'Output node IDs',
                    hintText: 'e.g. 9, 12',
                    helperText:
                        'Enter the ComfyUI output node IDs, comma-separated.',
                  ),
                ),
                const SizedBox(height: 14),
                FilledButton.icon(
                  key: const ValueKey('comfyui-execute-workflow'),
                  onPressed: !available || _executing ? null : _execute,
                  icon: _executing
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.play_arrow_rounded),
                  label: Text(
                    _executing ? 'Executing workflow…' : 'Execute workflow',
                  ),
                ),
                if (_executing) ...[
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: const ValueKey('comfyui-cancel-execution'),
                    onPressed: _cancelling ? null : _cancelExecution,
                    icon: const Icon(Icons.cancel_outlined),
                    label: Text(
                      _cancelling ? 'Cancelling workflow…' : 'Cancel workflow',
                    ),
                  ),
                ],
              ],
            ],
          ),
        ),
        if (_execution != null) ...[
          const SizedBox(height: 16),
          _Panel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Workflow execution completed',
                  style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 8),
                _StatusRow(
                  label: 'Workflow fingerprint',
                  value: (_execution!['workflow_fingerprint'] as String)
                      .substring(0, 16),
                ),
                for (final item in (_execution!['assets'] as List))
                  _OutputAsset(
                    item: Map<String, dynamic>.from(item as Map),
                    task: _execution!['task'] as String,
                    requestId: _execution!['request_id'] as String,
                    conversationId: _execution!['conversation_id'] as String,
                    loadAssetBytes: _loadAssetBytes,
                  ),
                const SizedBox(height: 8),
                if (_published) ...[
                  const Text(
                    'Output added to the active Chat conversation. Assets remain transient until explicitly saved.',
                    key: ValueKey('comfyui-output-published'),
                  ),
                  if (_conversationRefreshError != null) ...[
                    const SizedBox(height: 8),
                    Text(
                      _conversationRefreshError!,
                      key: const ValueKey('comfyui-conversation-refresh-error'),
                      style: const TextStyle(color: MyAgentTokens.warning),
                    ),
                    OutlinedButton.icon(
                      key: const ValueKey('comfyui-retry-conversation-refresh'),
                      onPressed: _refreshingConversation
                          ? null
                          : _refreshPublishedConversation,
                      icon: _refreshingConversation
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.refresh_rounded),
                      label: Text(
                        _refreshingConversation
                            ? 'Refreshing Chat…'
                            : 'Retry Chat refresh',
                      ),
                    ),
                  ],
                ] else if (_publicationError != null) ...[
                  Text(
                    _publicationError!,
                    key: const ValueKey('comfyui-publication-error'),
                    style: const TextStyle(color: MyAgentTokens.warning),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: const ValueKey('comfyui-retry-publication'),
                    onPressed: _executing || _publishing
                        ? null
                        : _publishCurrentExecution,
                    icon: _publishing
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.refresh_rounded),
                    label: Text(
                      _publishing
                          ? 'Publishing…'
                          : 'Retry Chat publication',
                    ),
                  ),
                ],
                const Text(
                  'Outputs are transient and are not saved automatically.',
                  style: TextStyle(color: MyAgentTokens.textSecondary),
                ),
              ],
            ),
          ),
        ],
        if (_error != null) ...[
          const SizedBox(height: 12),
          Text(
            'Workflow error: $_error',
            style: const TextStyle(color: MyAgentTokens.warning),
          ),
        ],
      ],
    );
  }
}

class _OutputAsset extends StatefulWidget {
  const _OutputAsset({
    required this.item,
    required this.task,
    required this.requestId,
    required this.conversationId,
    required this.loadAssetBytes,
  });
  final Map<String, dynamic> item;
  final String task;
  final String requestId;
  final String conversationId;
  final ComfyUIAssetLoader loadAssetBytes;
  @override
  State<_OutputAsset> createState() => _OutputAssetState();
}

class _OutputAssetState extends State<_OutputAsset> {
  late Future<Uint8List> _bytesFuture;
  bool _saving = false;
  @override
  void initState() {
    super.initState();
    _bytesFuture = widget.loadAssetBytes(
      task: widget.task,
      assetId: (widget.item['asset'] as Map)['asset_id'] as String,
      requestId: widget.requestId,
      conversationId: widget.conversationId,
    );
  }

  Future<void> _export(Uint8List bytes, String mediaType) async {
    if (_saving) return;
    setState(() => _saving = true);
    try {
      final isImage = widget.task == 'image';
      final extension = switch (mediaType) {
        'image/png' => 'png',
        'image/jpeg' => 'jpg',
        'image/webp' => 'webp',
        'video/x-msvideo' => 'avi',
        _ => 'mp4',
      };
      final path = await FilePicker.saveFile(
        dialogTitle: isImage ? 'Save generated image' : 'Save generated video',
        fileName: 'myagent-generated-${isImage ? 'image' : 'video'}.$extension',
        type: FileType.custom,
        allowedExtensions: [extension],
        bytes: bytes,
      );
      if (!mounted || path == null) return;
      if (!isImage) await launchUrl(path, mode: LaunchMode.externalApplication);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(isImage ? 'Image exported.' : 'Video exported.'),
        ),
      );
    } catch (error) {
      if (mounted)
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Could not export ComfyUI output: $error')),
        );
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final asset = Map<String, dynamic>.from(widget.item['asset'] as Map);
    final assetId = asset['asset_id'] as String;
    final mediaType = asset['media_type'] as String;
    return Padding(
      padding: const EdgeInsets.only(top: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Output node ${widget.item['output_node_id']}'),
          SelectableText(assetId),
          Text(
            '$mediaType · ${asset['size_bytes'] ?? 'unknown'} bytes',
            style: const TextStyle(color: MyAgentTokens.textSecondary),
          ),
          const SizedBox(height: 8),
          FutureBuilder<Uint8List>(
            future: _bytesFuture,
            builder: (context, snapshot) {
              if (snapshot.hasError)
                return const Text(
                  'Preview unavailable. The transient asset may have expired.',
                  key: ValueKey('comfyui-output-preview-unavailable'),
                );
              if (!snapshot.hasData) return const LinearProgressIndicator();
              final bytes = snapshot.data!;
              return Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (widget.task == 'image')
                    ConstrainedBox(
                      constraints: const BoxConstraints(
                        maxWidth: 420,
                        maxHeight: 420,
                      ),
                      child: Image.memory(
                        bytes,
                        fit: BoxFit.contain,
                        errorBuilder: (_, _, _) =>
                            const Text('Image preview could not be decoded.'),
                      ),
                    )
                  else
                    Container(
                      width: 360,
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: MyAgentTokens.surfaceInset,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Row(
                        children: [
                          Icon(Icons.movie_rounded, size: 30),
                          SizedBox(width: 12),
                          Expanded(
                            child: Text(
                              'Video output ready to export or open in the system player.',
                            ),
                          ),
                        ],
                      ),
                    ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: ValueKey('comfyui-export-$assetId'),
                    onPressed: _saving ? null : () => _export(bytes, mediaType),
                    icon: const Icon(Icons.save_alt_rounded),
                    label: Text(
                      _saving ? 'Exporting…' : 'Export ${widget.task}',
                    ),
                  ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

class _Panel extends StatelessWidget {
  const _Panel({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: MyAgentTokens.surface,
      borderRadius: BorderRadius.circular(18),
      border: Border.all(color: MyAgentTokens.glassBorder),
    ),
    child: child,
  );
}

class _StatusRow extends StatelessWidget {
  const _StatusRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      children: [
        SizedBox(
          width: 150,
          child: Text(
            label,
            style: const TextStyle(color: MyAgentTokens.textSecondary),
          ),
        ),
        Expanded(child: Text(value)),
      ],
    ),
  );
}
)
        : RegExp(r'^vid_[0-9a-f]{32}

  @override
  Widget build(BuildContext context) => MyAgentBackdrop(
    child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        title: const Text('ComfyUI Workflows'),
        backgroundColor: Colors.transparent,
        elevation: 0,
        actions: [
          IconButton(
            key: const ValueKey('comfyui-status-refresh'),
            tooltip: 'Refresh status',
            onPressed: _loading ? null : _refresh,
            icon: const Icon(Icons.refresh_rounded),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: _loading && _status == null
                ? const Center(child: CircularProgressIndicator())
                : _content(),
          ),
        ),
      ),
    ),
  );

  Widget _content() {
    final status = _status;
    if (status == null) {
      return _Panel(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'ComfyUI status unavailable',
              style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 10),
            Text(
              _error?.toString() ?? 'The Backend did not return a status.',
              style: const TextStyle(color: MyAgentTokens.textSecondary),
            ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: _loading ? null : _refresh,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Retry'),
            ),
          ],
        ),
      );
    }

    final available = status['available'] == true;
    final tasks = (status['supported_tasks'] as List).cast<String>();
    final disclosure = status['custom_nodes_disclosure'] as String?;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Panel(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    available
                        ? Icons.check_circle_outline
                        : Icons.pause_circle_outline,
                    color: available
                        ? MyAgentTokens.success
                        : MyAgentTokens.warning,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      available
                          ? 'ComfyUI Product is available'
                          : 'ComfyUI Product is not configured',
                      style: const TextStyle(
                        fontSize: 19,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              _StatusRow(
                label: 'Execution mode',
                value: status['execution_mode'].toString(),
              ),
              _StatusRow(
                label: 'Process lifecycle',
                value: status['process_lifecycle'].toString(),
              ),
              _StatusRow(label: 'Supported tasks', value: tasks.join(', ')),
              if (available &&
                  status['execution_mode'] == 'user_owned_trusted_local') ...[
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  key: const ValueKey('comfyui-detach-process'),
                  onPressed: _detaching || _executing || _attaching
                      ? null
                      : _detachUserProcess,
                  icon: _detaching
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.link_off_rounded),
                  label: Text(
                    _detaching
                        ? 'Detaching ComfyUI…'
                        : 'Detach ComfyUI (leave process running)',
                  ),
                ),
              ],
              if (!available) ...[
                const SizedBox(height: 16),
                const Divider(),
                const Text(
                  'Attach your running ComfyUI process',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 6),
                const Text(
                  'MYAGENT will attach to the exact process ID and loopback port you provide. It will verify same-user ownership, process identity, the 127.0.0.1 listener and the ComfyUI API before enabling execution. MYAGENT will not launch, stop or manage this process.',
                  style: TextStyle(color: MyAgentTokens.textSecondary),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-process-id'),
                  controller: _processIdController,
                  enabled: !_attaching,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'ComfyUI process ID (PID)',
                    hintText: 'e.g. 12345',
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-process-port'),
                  controller: _portController,
                  enabled: !_attaching,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'ComfyUI API port',
                    hintText: '8188',
                  ),
                ),
                const SizedBox(height: 8),
                Material(
                  color: Colors.transparent,
                  child: CheckboxListTile(
                    key: const ValueKey('comfyui-trusted-local-ack'),
                    contentPadding: EdgeInsets.zero,
                    controlAffinity: ListTileControlAffinity.leading,
                    value: _trustedLocalAcknowledged,
                    onChanged: _attaching
                        ? null
                        : (value) => setState(
                            () => _trustedLocalAcknowledged = value == true,
                          ),
                    title: const Text(
                      'I understand and accept Trusted Local execution',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: const Text(
                      'Selected workflows and Custom Nodes may execute arbitrary code with my user privileges. MYAGENT provides no OS sandbox, network-egress denial or filesystem confinement.',
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                FilledButton.icon(
                  key: const ValueKey('comfyui-attach-process'),
                  onPressed: _attaching || !_trustedLocalAcknowledged
                      ? null
                      : _attachUserProcess,
                  icon: _attaching
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.link_rounded),
                  label: Text(
                    _attaching
                        ? 'Verifying process…'
                        : 'Attach ComfyUI process',
                  ),
                ),
              ],
            ],
          ),
        ),
        if (disclosure != null) ...[
          const SizedBox(height: 16),
          _Panel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(
                  children: [
                    Icon(
                      Icons.warning_amber_rounded,
                      color: MyAgentTokens.warning,
                    ),
                    SizedBox(width: 9),
                    Expanded(
                      child: Text(
                        'Trusted Local execution disclosure',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text(
                  disclosure,
                  style: const TextStyle(color: MyAgentTokens.textSecondary),
                ),
              ],
            ),
          ),
        ],
        const SizedBox(height: 16),
        _Panel(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Import and execute a native ComfyUI workflow',
                style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 8),
              const Text(
                'Choose a ComfyUI API-format prompt JSON (Save (API Format)). The ordinary UI workflow export is not the API prompt graph. Model family, weights and nodes remain user-selected; MYAGENT forwards the native graph without an application-owned model or template catalog.',
                style: TextStyle(color: MyAgentTokens.textSecondary),
              ),
              const SizedBox(height: 14),
              OutlinedButton.icon(
                key: const ValueKey('comfyui-import-workflow'),
                onPressed: _importing ? null : _importWorkflow,
                icon: const Icon(Icons.file_open_outlined),
                label: Text(_importing ? 'Importing…' : 'Import workflow JSON'),
              ),
              if (_graph != null) ...[
                const SizedBox(height: 8),
                Text(
                  '${_workflowFileName ?? 'Workflow'} · ${_graph!.length} nodes',
                  key: const ValueKey('comfyui-imported-workflow'),
                  style: const TextStyle(color: MyAgentTokens.success),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: _task,
                  decoration: const InputDecoration(labelText: 'Output task'),
                  items: const [
                    DropdownMenuItem(value: 'image', child: Text('Image')),
                    DropdownMenuItem(value: 'video', child: Text('Video')),
                  ],
                  onChanged: _executing
                      ? null
                      : (value) => setState(() => _task = value ?? 'image'),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-output-node-ids'),
                  controller: _outputNodeController,
                  enabled: !_executing,
                  decoration: const InputDecoration(
                    labelText: 'Output node IDs',
                    hintText: 'e.g. 9, 12',
                    helperText:
                        'Enter the ComfyUI output node IDs, comma-separated.',
                  ),
                ),
                const SizedBox(height: 14),
                FilledButton.icon(
                  key: const ValueKey('comfyui-execute-workflow'),
                  onPressed: !available || _executing ? null : _execute,
                  icon: _executing
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.play_arrow_rounded),
                  label: Text(
                    _executing ? 'Executing workflow…' : 'Execute workflow',
                  ),
                ),
                if (_executing) ...[
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: const ValueKey('comfyui-cancel-execution'),
                    onPressed: _cancelling ? null : _cancelExecution,
                    icon: const Icon(Icons.cancel_outlined),
                    label: Text(
                      _cancelling ? 'Cancelling workflow…' : 'Cancel workflow',
                    ),
                  ),
                ],
              ],
            ],
          ),
        ),
        if (_execution != null) ...[
          const SizedBox(height: 16),
          _Panel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Workflow execution completed',
                  style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 8),
                _StatusRow(
                  label: 'Workflow fingerprint',
                  value: (_execution!['workflow_fingerprint'] as String)
                      .substring(0, 16),
                ),
                for (final item in (_execution!['assets'] as List))
                  _OutputAsset(
                    item: Map<String, dynamic>.from(item as Map),
                    task: _execution!['task'] as String,
                    requestId: _execution!['request_id'] as String,
                    conversationId: _execution!['conversation_id'] as String,
                    loadAssetBytes: _loadAssetBytes,
                  ),
                const SizedBox(height: 8),
                if (_published)
                  const Text(
                    'Output added to the active Chat conversation. Assets remain transient until explicitly saved.',
                    key: ValueKey('comfyui-output-published'),
                  )
                else if (_publicationError != null) ...[
                  Text(
                    _publicationError!,
                    key: const ValueKey('comfyui-publication-error'),
                    style: const TextStyle(color: MyAgentTokens.warning),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: const ValueKey('comfyui-retry-publication'),
                    onPressed: _executing ? null : _publishCurrentExecution,
                    icon: const Icon(Icons.refresh_rounded),
                    label: const Text('Retry Chat publication'),
                  ),
                ],
                const Text(
                  'Outputs are transient and are not saved automatically.',
                  style: TextStyle(color: MyAgentTokens.textSecondary),
                ),
              ],
            ),
          ),
        ],
        if (_error != null) ...[
          const SizedBox(height: 12),
          Text(
            'Workflow error: $_error',
            style: const TextStyle(color: MyAgentTokens.warning),
          ),
        ],
      ],
    );
  }
}

class _OutputAsset extends StatefulWidget {
  const _OutputAsset({
    required this.item,
    required this.task,
    required this.requestId,
    required this.conversationId,
    required this.loadAssetBytes,
  });
  final Map<String, dynamic> item;
  final String task;
  final String requestId;
  final String conversationId;
  final ComfyUIAssetLoader loadAssetBytes;
  @override
  State<_OutputAsset> createState() => _OutputAssetState();
}

class _OutputAssetState extends State<_OutputAsset> {
  late Future<Uint8List> _bytesFuture;
  bool _saving = false;
  @override
  void initState() {
    super.initState();
    _bytesFuture = widget.loadAssetBytes(
      task: widget.task,
      assetId: (widget.item['asset'] as Map)['asset_id'] as String,
      requestId: widget.requestId,
      conversationId: widget.conversationId,
    );
  }

  Future<void> _export(Uint8List bytes, String mediaType) async {
    if (_saving) return;
    setState(() => _saving = true);
    try {
      final isImage = widget.task == 'image';
      final extension = switch (mediaType) {
        'image/png' => 'png',
        'image/jpeg' => 'jpg',
        'image/webp' => 'webp',
        'video/x-msvideo' => 'avi',
        _ => 'mp4',
      };
      final path = await FilePicker.saveFile(
        dialogTitle: isImage ? 'Save generated image' : 'Save generated video',
        fileName: 'myagent-generated-${isImage ? 'image' : 'video'}.$extension',
        type: FileType.custom,
        allowedExtensions: [extension],
        bytes: bytes,
      );
      if (!mounted || path == null) return;
      if (!isImage) await launchUrl(path, mode: LaunchMode.externalApplication);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(isImage ? 'Image exported.' : 'Video exported.'),
        ),
      );
    } catch (error) {
      if (mounted)
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Could not export ComfyUI output: $error')),
        );
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final asset = Map<String, dynamic>.from(widget.item['asset'] as Map);
    final assetId = asset['asset_id'] as String;
    final mediaType = asset['media_type'] as String;
    return Padding(
      padding: const EdgeInsets.only(top: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Output node ${widget.item['output_node_id']}'),
          SelectableText(assetId),
          Text(
            '$mediaType · ${asset['size_bytes'] ?? 'unknown'} bytes',
            style: const TextStyle(color: MyAgentTokens.textSecondary),
          ),
          const SizedBox(height: 8),
          FutureBuilder<Uint8List>(
            future: _bytesFuture,
            builder: (context, snapshot) {
              if (snapshot.hasError)
                return const Text(
                  'Preview unavailable. The transient asset may have expired.',
                  key: ValueKey('comfyui-output-preview-unavailable'),
                );
              if (!snapshot.hasData) return const LinearProgressIndicator();
              final bytes = snapshot.data!;
              return Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (widget.task == 'image')
                    ConstrainedBox(
                      constraints: const BoxConstraints(
                        maxWidth: 420,
                        maxHeight: 420,
                      ),
                      child: Image.memory(
                        bytes,
                        fit: BoxFit.contain,
                        errorBuilder: (_, _, _) =>
                            const Text('Image preview could not be decoded.'),
                      ),
                    )
                  else
                    Container(
                      width: 360,
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: MyAgentTokens.surfaceInset,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Row(
                        children: [
                          Icon(Icons.movie_rounded, size: 30),
                          SizedBox(width: 12),
                          Expanded(
                            child: Text(
                              'Video output ready to export or open in the system player.',
                            ),
                          ),
                        ],
                      ),
                    ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: ValueKey('comfyui-export-$assetId'),
                    onPressed: _saving ? null : () => _export(bytes, mediaType),
                    icon: const Icon(Icons.save_alt_rounded),
                    label: Text(
                      _saving ? 'Exporting…' : 'Export ${widget.task}',
                    ),
                  ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

class _Panel extends StatelessWidget {
  const _Panel({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: MyAgentTokens.surface,
      borderRadius: BorderRadius.circular(18),
      border: Border.all(color: MyAgentTokens.glassBorder),
    ),
    child: child,
  );
}

class _StatusRow extends StatelessWidget {
  const _StatusRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      children: [
        SizedBox(
          width: 150,
          child: Text(
            label,
            style: const TextStyle(color: MyAgentTokens.textSecondary),
          ),
        ),
        Expanded(child: Text(value)),
      ],
    ),
  );
}
);
    final assetIds = <String>[];
    for (final item in assets) {
      if (item is! Map || item['asset'] is! Map) {
        if (mounted)
          setState(
            () => _publicationError =
                'The execution returned malformed asset metadata.',
          );
        return;
      }
      final assetId = (item['asset'] as Map)['asset_id'];
      if (assetId is! String || !idPattern.hasMatch(assetId)) {
        if (mounted)
          setState(
            () => _publicationError =
                'The execution returned an invalid asset reference.',
          );
        return;
      }
      assetIds.add(assetId);
    }
    final marker = assetIds
        .map(
          (id) => task == 'image'
              ? '[MYAGENT_IMAGE_ASSET:$id]'
              : '[MYAGENT_VIDEO_ASSET:$id]',
        )
        .join('\n');
    setState(() {
      _publishing = true;
      _publicationError = null;
    });
    try {
      final saved = await widget.publishMessage(
        conversationId: conversationId,
        content: marker,
        requestId: requestId,
      );
      if (!mounted) return;
      if (!saved) {
        setState(
          () => _publicationError =
              'The output is ready but could not be added to this Chat transcript. Retry publication before the transient asset expires.',
        );
        return;
      }
      setState(() {
        _published = true;
        _publicationError = null;
        _conversationRefreshError = null;
      });
      await _refreshPublishedConversation();
    } catch (error) {
      if (mounted) {
        setState(
          () => _publicationError =
              'The output is ready, but Chat publication failed: $error. Retry publication before the transient asset expires.',
        );
      }
    } finally {
      if (mounted) setState(() => _publishing = false);
    }
  }

  @override
  Widget build(BuildContext context) => MyAgentBackdrop(
    child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        title: const Text('ComfyUI Workflows'),
        backgroundColor: Colors.transparent,
        elevation: 0,
        actions: [
          IconButton(
            key: const ValueKey('comfyui-status-refresh'),
            tooltip: 'Refresh status',
            onPressed: _loading ? null : _refresh,
            icon: const Icon(Icons.refresh_rounded),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: _loading && _status == null
                ? const Center(child: CircularProgressIndicator())
                : _content(),
          ),
        ),
      ),
    ),
  );

  Widget _content() {
    final status = _status;
    if (status == null) {
      return _Panel(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'ComfyUI status unavailable',
              style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 10),
            Text(
              _error?.toString() ?? 'The Backend did not return a status.',
              style: const TextStyle(color: MyAgentTokens.textSecondary),
            ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: _loading ? null : _refresh,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Retry'),
            ),
          ],
        ),
      );
    }

    final available = status['available'] == true;
    final tasks = (status['supported_tasks'] as List).cast<String>();
    final disclosure = status['custom_nodes_disclosure'] as String?;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Panel(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    available
                        ? Icons.check_circle_outline
                        : Icons.pause_circle_outline,
                    color: available
                        ? MyAgentTokens.success
                        : MyAgentTokens.warning,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      available
                          ? 'ComfyUI Product is available'
                          : 'ComfyUI Product is not configured',
                      style: const TextStyle(
                        fontSize: 19,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              _StatusRow(
                label: 'Execution mode',
                value: status['execution_mode'].toString(),
              ),
              _StatusRow(
                label: 'Process lifecycle',
                value: status['process_lifecycle'].toString(),
              ),
              _StatusRow(label: 'Supported tasks', value: tasks.join(', ')),
              if (available &&
                  status['execution_mode'] == 'user_owned_trusted_local') ...[
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  key: const ValueKey('comfyui-detach-process'),
                  onPressed: _detaching || _executing || _attaching
                      ? null
                      : _detachUserProcess,
                  icon: _detaching
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.link_off_rounded),
                  label: Text(
                    _detaching
                        ? 'Detaching ComfyUI…'
                        : 'Detach ComfyUI (leave process running)',
                  ),
                ),
              ],
              if (!available) ...[
                const SizedBox(height: 16),
                const Divider(),
                const Text(
                  'Attach your running ComfyUI process',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 6),
                const Text(
                  'MYAGENT will attach to the exact process ID and loopback port you provide. It will verify same-user ownership, process identity, the 127.0.0.1 listener and the ComfyUI API before enabling execution. MYAGENT will not launch, stop or manage this process.',
                  style: TextStyle(color: MyAgentTokens.textSecondary),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-process-id'),
                  controller: _processIdController,
                  enabled: !_attaching,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'ComfyUI process ID (PID)',
                    hintText: 'e.g. 12345',
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-process-port'),
                  controller: _portController,
                  enabled: !_attaching,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                    labelText: 'ComfyUI API port',
                    hintText: '8188',
                  ),
                ),
                const SizedBox(height: 8),
                Material(
                  color: Colors.transparent,
                  child: CheckboxListTile(
                    key: const ValueKey('comfyui-trusted-local-ack'),
                    contentPadding: EdgeInsets.zero,
                    controlAffinity: ListTileControlAffinity.leading,
                    value: _trustedLocalAcknowledged,
                    onChanged: _attaching
                        ? null
                        : (value) => setState(
                            () => _trustedLocalAcknowledged = value == true,
                          ),
                    title: const Text(
                      'I understand and accept Trusted Local execution',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    subtitle: const Text(
                      'Selected workflows and Custom Nodes may execute arbitrary code with my user privileges. MYAGENT provides no OS sandbox, network-egress denial or filesystem confinement.',
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                FilledButton.icon(
                  key: const ValueKey('comfyui-attach-process'),
                  onPressed: _attaching || !_trustedLocalAcknowledged
                      ? null
                      : _attachUserProcess,
                  icon: _attaching
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.link_rounded),
                  label: Text(
                    _attaching
                        ? 'Verifying process…'
                        : 'Attach ComfyUI process',
                  ),
                ),
              ],
            ],
          ),
        ),
        if (disclosure != null) ...[
          const SizedBox(height: 16),
          _Panel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(
                  children: [
                    Icon(
                      Icons.warning_amber_rounded,
                      color: MyAgentTokens.warning,
                    ),
                    SizedBox(width: 9),
                    Expanded(
                      child: Text(
                        'Trusted Local execution disclosure',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text(
                  disclosure,
                  style: const TextStyle(color: MyAgentTokens.textSecondary),
                ),
              ],
            ),
          ),
        ],
        const SizedBox(height: 16),
        _Panel(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Import and execute a native ComfyUI workflow',
                style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
              ),
              const SizedBox(height: 8),
              const Text(
                'Choose a ComfyUI API-format prompt JSON (Save (API Format)). The ordinary UI workflow export is not the API prompt graph. Model family, weights and nodes remain user-selected; MYAGENT forwards the native graph without an application-owned model or template catalog.',
                style: TextStyle(color: MyAgentTokens.textSecondary),
              ),
              const SizedBox(height: 14),
              OutlinedButton.icon(
                key: const ValueKey('comfyui-import-workflow'),
                onPressed: _importing ? null : _importWorkflow,
                icon: const Icon(Icons.file_open_outlined),
                label: Text(_importing ? 'Importing…' : 'Import workflow JSON'),
              ),
              if (_graph != null) ...[
                const SizedBox(height: 8),
                Text(
                  '${_workflowFileName ?? 'Workflow'} · ${_graph!.length} nodes',
                  key: const ValueKey('comfyui-imported-workflow'),
                  style: const TextStyle(color: MyAgentTokens.success),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: _task,
                  decoration: const InputDecoration(labelText: 'Output task'),
                  items: const [
                    DropdownMenuItem(value: 'image', child: Text('Image')),
                    DropdownMenuItem(value: 'video', child: Text('Video')),
                  ],
                  onChanged: _executing
                      ? null
                      : (value) => setState(() => _task = value ?? 'image'),
                ),
                const SizedBox(height: 10),
                TextField(
                  key: const ValueKey('comfyui-output-node-ids'),
                  controller: _outputNodeController,
                  enabled: !_executing,
                  decoration: const InputDecoration(
                    labelText: 'Output node IDs',
                    hintText: 'e.g. 9, 12',
                    helperText:
                        'Enter the ComfyUI output node IDs, comma-separated.',
                  ),
                ),
                const SizedBox(height: 14),
                FilledButton.icon(
                  key: const ValueKey('comfyui-execute-workflow'),
                  onPressed: !available || _executing ? null : _execute,
                  icon: _executing
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.play_arrow_rounded),
                  label: Text(
                    _executing ? 'Executing workflow…' : 'Execute workflow',
                  ),
                ),
                if (_executing) ...[
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: const ValueKey('comfyui-cancel-execution'),
                    onPressed: _cancelling ? null : _cancelExecution,
                    icon: const Icon(Icons.cancel_outlined),
                    label: Text(
                      _cancelling ? 'Cancelling workflow…' : 'Cancel workflow',
                    ),
                  ),
                ],
              ],
            ],
          ),
        ),
        if (_execution != null) ...[
          const SizedBox(height: 16),
          _Panel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Workflow execution completed',
                  style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 8),
                _StatusRow(
                  label: 'Workflow fingerprint',
                  value: (_execution!['workflow_fingerprint'] as String)
                      .substring(0, 16),
                ),
                for (final item in (_execution!['assets'] as List))
                  _OutputAsset(
                    item: Map<String, dynamic>.from(item as Map),
                    task: _execution!['task'] as String,
                    requestId: _execution!['request_id'] as String,
                    conversationId: _execution!['conversation_id'] as String,
                    loadAssetBytes: _loadAssetBytes,
                  ),
                const SizedBox(height: 8),
                if (_published)
                  const Text(
                    'Output added to the active Chat conversation. Assets remain transient until explicitly saved.',
                    key: ValueKey('comfyui-output-published'),
                  )
                else if (_publicationError != null) ...[
                  Text(
                    _publicationError!,
                    key: const ValueKey('comfyui-publication-error'),
                    style: const TextStyle(color: MyAgentTokens.warning),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: const ValueKey('comfyui-retry-publication'),
                    onPressed: _executing ? null : _publishCurrentExecution,
                    icon: const Icon(Icons.refresh_rounded),
                    label: const Text('Retry Chat publication'),
                  ),
                ],
                const Text(
                  'Outputs are transient and are not saved automatically.',
                  style: TextStyle(color: MyAgentTokens.textSecondary),
                ),
              ],
            ),
          ),
        ],
        if (_error != null) ...[
          const SizedBox(height: 12),
          Text(
            'Workflow error: $_error',
            style: const TextStyle(color: MyAgentTokens.warning),
          ),
        ],
      ],
    );
  }
}

class _OutputAsset extends StatefulWidget {
  const _OutputAsset({
    required this.item,
    required this.task,
    required this.requestId,
    required this.conversationId,
    required this.loadAssetBytes,
  });
  final Map<String, dynamic> item;
  final String task;
  final String requestId;
  final String conversationId;
  final ComfyUIAssetLoader loadAssetBytes;
  @override
  State<_OutputAsset> createState() => _OutputAssetState();
}

class _OutputAssetState extends State<_OutputAsset> {
  late Future<Uint8List> _bytesFuture;
  bool _saving = false;
  @override
  void initState() {
    super.initState();
    _bytesFuture = widget.loadAssetBytes(
      task: widget.task,
      assetId: (widget.item['asset'] as Map)['asset_id'] as String,
      requestId: widget.requestId,
      conversationId: widget.conversationId,
    );
  }

  Future<void> _export(Uint8List bytes, String mediaType) async {
    if (_saving) return;
    setState(() => _saving = true);
    try {
      final isImage = widget.task == 'image';
      final extension = switch (mediaType) {
        'image/png' => 'png',
        'image/jpeg' => 'jpg',
        'image/webp' => 'webp',
        'video/x-msvideo' => 'avi',
        _ => 'mp4',
      };
      final path = await FilePicker.saveFile(
        dialogTitle: isImage ? 'Save generated image' : 'Save generated video',
        fileName: 'myagent-generated-${isImage ? 'image' : 'video'}.$extension',
        type: FileType.custom,
        allowedExtensions: [extension],
        bytes: bytes,
      );
      if (!mounted || path == null) return;
      if (!isImage) await launchUrl(path, mode: LaunchMode.externalApplication);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(isImage ? 'Image exported.' : 'Video exported.'),
        ),
      );
    } catch (error) {
      if (mounted)
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Could not export ComfyUI output: $error')),
        );
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final asset = Map<String, dynamic>.from(widget.item['asset'] as Map);
    final assetId = asset['asset_id'] as String;
    final mediaType = asset['media_type'] as String;
    return Padding(
      padding: const EdgeInsets.only(top: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Output node ${widget.item['output_node_id']}'),
          SelectableText(assetId),
          Text(
            '$mediaType · ${asset['size_bytes'] ?? 'unknown'} bytes',
            style: const TextStyle(color: MyAgentTokens.textSecondary),
          ),
          const SizedBox(height: 8),
          FutureBuilder<Uint8List>(
            future: _bytesFuture,
            builder: (context, snapshot) {
              if (snapshot.hasError)
                return const Text(
                  'Preview unavailable. The transient asset may have expired.',
                  key: ValueKey('comfyui-output-preview-unavailable'),
                );
              if (!snapshot.hasData) return const LinearProgressIndicator();
              final bytes = snapshot.data!;
              return Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (widget.task == 'image')
                    ConstrainedBox(
                      constraints: const BoxConstraints(
                        maxWidth: 420,
                        maxHeight: 420,
                      ),
                      child: Image.memory(
                        bytes,
                        fit: BoxFit.contain,
                        errorBuilder: (_, _, _) =>
                            const Text('Image preview could not be decoded.'),
                      ),
                    )
                  else
                    Container(
                      width: 360,
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: MyAgentTokens.surfaceInset,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Row(
                        children: [
                          Icon(Icons.movie_rounded, size: 30),
                          SizedBox(width: 12),
                          Expanded(
                            child: Text(
                              'Video output ready to export or open in the system player.',
                            ),
                          ),
                        ],
                      ),
                    ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: ValueKey('comfyui-export-$assetId'),
                    onPressed: _saving ? null : () => _export(bytes, mediaType),
                    icon: const Icon(Icons.save_alt_rounded),
                    label: Text(
                      _saving ? 'Exporting…' : 'Export ${widget.task}',
                    ),
                  ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

class _Panel extends StatelessWidget {
  const _Panel({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: MyAgentTokens.surface,
      borderRadius: BorderRadius.circular(18),
      border: Border.all(color: MyAgentTokens.glassBorder),
    ),
    child: child,
  );
}

class _StatusRow extends StatelessWidget {
  const _StatusRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      children: [
        SizedBox(
          width: 150,
          child: Text(
            label,
            style: const TextStyle(color: MyAgentTokens.textSecondary),
          ),
        ),
        Expanded(child: Text(value)),
      ],
    ),
  );
}
