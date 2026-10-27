import 'package:flutter/material.dart';

import '../services/runtime_setup_service.dart';

/// Displays upstream discovery and the explicitly-consented source-build path.
/// Upstream assets and locally built archives are never installation-authorized.
class RuntimeSetupFallbackSection extends StatefulWidget {
  const RuntimeSetupFallbackSection({super.key});

  @override
  State<RuntimeSetupFallbackSection> createState() => _RuntimeSetupFallbackSectionState();
}

class _RuntimeSetupFallbackSectionState extends State<RuntimeSetupFallbackSection> {
  Map<String, dynamic>? _diagnostics;
  Map<String, dynamic>? _official;
  bool _loading = false;
  bool _installingTools = false;
  bool _building = false;
  String? _error;
  String? _message;
  String? _candidatePath;
  String _backend = 'cpu';
  final TextEditingController _revision = TextEditingController();

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  @override
  void dispose() {
    _revision.dispose();
    super.dispose();
  }

  Future<void> _refresh() async {
    if (_loading) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final values = await Future.wait([
        RuntimeSetupService.diagnostics(),
        RuntimeSetupService.discoverOfficial(),
      ]);
      if (!mounted) return;
      setState(() {
        _diagnostics = values[0];
        _official = values[1];
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _error = exception.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _installTools() async {
    final approved = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Install build tools?'),
        content: const Text(
          'On macOS, MYAGENT will use an already-installed Homebrew at a known path to install CMake and Ninja. '
          'This modifies the Homebrew environment. It does not install Homebrew or Apple Command Line Tools, '
          'and does not install or trust a runtime.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Install tools')),
        ],
      ),
    );
    if (approved != true || !mounted) return;
    setState(() {
      _installingTools = true;
      _error = null;
      _message = null;
    });
    try {
      final result = await RuntimeSetupService.installBuildTools(consentGranted: true);
      if (!mounted) return;
      setState(() => _message =
          'Build-tools operation returned. Runtime installed: ${result['runtime_installed']}; '
          'trusted: ${result['runtime_trusted']}; ready: ${result['runtime_ready']}.');
      await _refresh();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _error = exception.toString());
      await _refresh();
    } finally {
      if (mounted) setState(() => _installingTools = false);
    }
  }

  Future<void> _buildSource() async {
    final revision = _revision.text.trim().toLowerCase();
    if (!RegExp(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$').hasMatch(revision)) {
      setState(() => _error = 'Enter the immutable 40- or 64-character source commit SHA.');
      return;
    }
    final approved = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Build an untrusted candidate?'),
        content: Text(
          'MYAGENT will clone the official llama.cpp repository if needed and build commit $revision '
          'for backend $_backend. This may use substantial CPU, memory, disk and time. The result will not be '
          'installed, activated, trusted or marked ready; a signed release and real generation check remain required.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Build candidate')),
        ],
      ),
    );
    if (approved != true || !mounted) return;
    setState(() {
      _building = true;
      _error = null;
      _message = null;
      _candidatePath = null;
    });
    try {
      final result = await RuntimeSetupService.buildSource(
        revision: revision,
        backend: _backend,
        consentGranted: true,
      );
      if (!mounted) return;
      setState(() {
        _candidatePath = result['artifact_path'] as String?;
        _message = 'Built an untrusted candidate (${_humanBytes(result['artifact_size_bytes'])}). '
            'It remains non-installable and not ready.';
      });
      await _refresh();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _error = exception.toString());
      await _refresh();
    } finally {
      if (mounted) setState(() => _building = false);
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

  @override
  Widget build(BuildContext context) {
    final diagnostics = _diagnostics ?? const <String, dynamic>{};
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
    final missing = diagnostics['missing_build_tools'] is List
        ? (diagnostics['missing_build_tools'] as List).whereType<String>().toList()
        : const <String>[];
    final canInstallTools = target['os'] == 'darwin' &&
        missing.any((name) => name == 'cmake' || name == 'ninja');
    final assets = _official?['candidates'] is List
        ? (_official!['candidates'] as List).whereType<Map>().toList()
        : const <Map>[];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Runtime setup fallback', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
            const SizedBox(height: 6),
            const Text(
              'MYAGENT discovers upstream releases but installs only packages accepted by its signed Runtime Manifest. '
              'A source build is a review candidate, never an automatic trust bypass.',
            ),
            const SizedBox(height: 12),
            _row('Detected target', '${target['os'] ?? 'Unknown'} · ${target['architecture'] ?? 'Unknown'}'),
            _row('Signed catalog', '${(diagnostics['signed_runtime_catalog'] is Map ? (diagnostics['signed_runtime_catalog'] as Map)['status'] : null) ?? 'Not checked'}'),
            _row('Source-build fallback', '${fallback['status'] ?? 'Not checked'}'),
            for (final name in ['git', 'cmake', 'ninja', 'clang'])
              _row('Build tool: $name', tools[name] is Map && (tools[name] as Map)['available'] == true ? 'Available' : 'Missing'),
            _row('Signature verified', trust['signature_verified'] == true ? 'Yes' : 'No'),
            _row('Artifact SHA-256 verified', trust['artifact_digest_verified'] == true ? 'Yes' : 'No'),
            _row('Real inference verified', trust['real_inference_verified'] == true ? 'Yes' : 'No'),
            _row('Runtime ready', trust['runtime_ready'] == true ? 'Yes' : 'No'),
            const Divider(height: 24),
            const Text('Official release discovery', style: TextStyle(fontWeight: FontWeight.w700)),
            const Text('These upstream assets are not installable until accepted by the signed runtime release flow.'),
            if (_official == null && _error == null) const LinearProgressIndicator(),
            if (_official != null) ...[
              _row('Release tag', '${_official!['release_tag'] ?? 'Unavailable'}'),
              _row('Discovery status', '${_official!['status'] ?? 'Unknown'}'),
              _row('Install authorized', 'No'),
              if (assets.isEmpty) const Text('No matching assets for this device target.'),
              for (final raw in assets)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text('${raw['asset_name'] ?? 'Unknown asset'}'),
                  subtitle: Text(
                    '${_humanBytes(raw['size_bytes'])} · SHA-256 ${raw['sha256'] is String ? 'reported' : 'missing'} · not installable: ${(raw['installability_reason_codes'] is List ? (raw['installability_reason_codes'] as List).join(', ') : 'signed manifest required')}',
                  ),
                ),
            ],
            Align(
              alignment: Alignment.centerLeft,
              child: OutlinedButton.icon(
                onPressed: _loading ? null : _refresh,
                icon: _loading ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.refresh),
                label: const Text('Refresh setup and official release'),
              ),
            ),
            if (canInstallTools)
              Align(
                alignment: Alignment.centerLeft,
                child: FilledButton.icon(
                  onPressed: _installingTools || _building ? null : _installTools,
                  icon: _installingTools ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.build_outlined),
                  label: Text(_installingTools ? 'Installing CMake/Ninja…' : 'Install macOS build tools'),
                ),
              ),
            if (missing.isNotEmpty)
              Text(
                'Missing: ${missing.join(', ')}. CMake/Ninja auto-install requires macOS and preinstalled Homebrew. Missing Apple Clang/Command Line Tools requires a separate Apple-supported setup.',
                style: const TextStyle(color: Colors.orange),
              ),
            const SizedBox(height: 12),
            TextField(
              key: const ValueKey<String>('runtime-source-build-revision'),
              controller: _revision,
              enabled: !_building,
              autocorrect: false,
              decoration: const InputDecoration(labelText: 'Immutable llama.cpp commit SHA', hintText: '40- or 64-character commit hash'),
            ),
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              key: const ValueKey<String>('runtime-source-build-backend'),
              initialValue: _backend,
              decoration: const InputDecoration(labelText: 'Build backend'),
              items: const [
                DropdownMenuItem(value: 'cpu', child: Text('CPU')),
                DropdownMenuItem(value: 'metal', child: Text('Metal (macOS)')),
                DropdownMenuItem(value: 'cuda', child: Text('CUDA (Windows)')),
                DropdownMenuItem(value: 'vulkan', child: Text('Vulkan')),
              ],
              onChanged: _building ? null : (value) {
                if (value != null) setState(() => _backend = value);
              },
            ),
            Align(
              alignment: Alignment.centerLeft,
              child: FilledButton.icon(
                onPressed: _building || _revision.text.trim().isEmpty ? null : _buildSource,
                icon: _building ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.construction_outlined),
                label: Text(_building ? 'Building from source…' : 'Build untrusted candidate'),
              ),
            ),
            if (_candidatePath != null) SelectableText('Untrusted candidate path: $_candidatePath'),
            if (_message != null) Text(_message!),
            if (_error != null) Text(_error!, style: const TextStyle(color: Colors.red)),
            const SizedBox(height: 6),
            const Text(
              'Readiness stays false until signature trust, exact artifact digest, and real GGUF generation are independently verified.',
              style: TextStyle(color: Colors.orange),
            ),
          ],
        ),
      ),
    );
  }

  Widget _row(String label, String value) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 3),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(width: 190, child: Text(label, style: const TextStyle(fontWeight: FontWeight.w600))),
            Expanded(child: Text(value)),
          ],
        ),
      );
}
