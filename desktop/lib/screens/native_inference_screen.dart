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

  @override
  void initState() {
    super.initState();
    _refresh();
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


  Future<void> _checkCatalog() async {
    setState(() {
      checkingCatalog = true;
      catalogError = null;
      catalogMessage = null;
    });
    try {
      final result = await NativeInferenceService.checkRuntimeCatalog();
      if (!mounted) return;
      final candidates = result['candidates'];
      setState(() {
        catalogMessage = 'Verified manifest sequence: ' +
            (result['manifest_sequence']?.toString() ?? 'unknown') +
            '. Compatible runtime candidates: ' +
            (candidates is List ? candidates.length : 0).toString() +
            '. No package was downloaded or installed.';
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
              child: Text(value, style: TextStyle(color: color ?? MyAgentTokens.textPrimary)),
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
    final generationEnabled = status?['generation_enabled'] == true;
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
                      _statusRow('Text generation', generationEnabled ? 'Enabled' : 'Disabled',
                          color: generationEnabled ? MyAgentTokens.success : MyAgentTokens.warning),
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
                    _section('Setup status', [
                      const Text(
                        'The status check is read-only. MyAgent does not download or install a runtime or model during startup.',
                        style: TextStyle(color: MyAgentTokens.textSecondary),
                      ),
                      const SizedBox(height: 12),
                      const Text(
                        'Automatic setup is not available yet because a trusted, signed runtime release catalog and its production trust root have not been configured. Model catalog/download and activation are also not connected to this screen. These controls stay disabled rather than selecting an unverified binary or model.',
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
