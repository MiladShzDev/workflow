import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Reads only the build-time inventory shipped as an app asset. This widget
/// must never query an upstream engine catalog or download runtime binaries.
class BundledInferenceEnginesSection extends StatefulWidget {
  const BundledInferenceEnginesSection({super.key});

  @override
  State<BundledInferenceEnginesSection> createState() =>
      _BundledInferenceEnginesSectionState();
}

class _BundledInferenceEnginesSectionState
    extends State<BundledInferenceEnginesSection> {
  Map<String, dynamic>? _manifest;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadManifest();
  }

  Future<void> _loadManifest() async {
    try {
      final raw = await rootBundle.loadString(
        'assets/inference_engines/bundled_engines_manifest.json',
      );
      final decoded = jsonDecode(raw);
      if (decoded is! Map<String, dynamic> ||
          decoded['runtime_engine_catalog_enabled'] == true) {
        throw const FormatException('Bundled engine inventory has an invalid contract.');
      }
      final policy = decoded['policy'];
      final engines = decoded['engines'];
      if (policy is! Map ||
          policy['runtime_engine_catalog_enabled'] != false ||
          policy['runtime_engine_download_enabled'] != false ||
          engines is! List) {
        throw const FormatException('Engine inventory must disable remote catalog and engine downloads.');
      }
      for (final rawEngine in engines) {
        if (rawEngine is! Map ||
            rawEngine['ready'] != false ||
            rawEngine['signature_verified'] != false ||
            rawEngine['digest_verified'] != false ||
            rawEngine['smoke_test_passed'] != false) {
          throw const FormatException('Unverified engine cannot be reported ready.');
        }
      }
      if (!mounted) return;
      setState(() => _manifest = decoded);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _error = exception.toString());
    }
  }

  @override
  Widget build(BuildContext context) {
    final engines = _manifest?['engines'] is List
        ? (_manifest!['engines'] as List).whereType<Map>().toList()
        : const <Map>[];
    return Card(
      color: const Color(0xA94DE0CE),
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Bundled inference engines',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: Color(0xFF031C1D)),
            ),
            const SizedBox(height: 6),
            const Text(
              'Target: macOS Apple Silicon (arm64). Engine discovery is local-only: this screen does not query an online engine catalog or download engine binaries. '
              'Models and model weights remain separate from engine runtimes.',
            ),
            const SizedBox(height: 12),
            if (_manifest == null && _error == null)
              const LinearProgressIndicator(),
            if (_error != null)
              Text(_error!, style: const TextStyle(color: Colors.red)),
            for (final engine in engines) ...[
              const Divider(height: 20),
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const CircleAvatar(
                  backgroundColor: Color(0xFF007D75),
                  foregroundColor: Color(0xFFE0FFFA),
                  child: Icon(Icons.memory_outlined),
                ),
                title: Text('${engine['id'] ?? 'Unknown engine'}'),
                subtitle: Text(
                  '${engine['purpose'] ?? ''}\n'
                  'Package: ${engine['package_status'] ?? 'unknown'} · '
                  'Signature: ${engine['signature_verified'] == true ? 'verified' : 'not verified'} · '
                  'SHA-256: ${engine['digest_verified'] == true ? 'verified' : 'not verified'} · '
                  'Smoke test: ${engine['smoke_test_passed'] == true ? 'passed' : 'not passed'}',
                ),
                isThreeLine: true,
                trailing: Icon(
                  engine['ready'] == true ? Icons.check_circle : Icons.pending_outlined,
                  color: engine['ready'] == true ? const Color(0xFF087A4B) : const Color(0xFF8B6411),
                ),
              ),
              if (engine['note'] is String)
                Text(engine['note'] as String),
            ],
            if (_manifest != null &&
                engines.every((engine) => engine['package_status'] == 'not_packaged'))
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text(
                  'Packaging is not complete in this source revision. No engine is marked ready, and this screen will not fetch a substitute at runtime.',
                  style: TextStyle(color: Colors.orange),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
