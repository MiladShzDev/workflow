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
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Padding(
          padding: EdgeInsets.only(bottom: 14),
          child: Text(
            'Bundled inference engines',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: Color(0xFF031C1D)),
          ),
        ),
        const Text(
          'Local engines are shown separately from model files. Availability and smoke-test status reflect the bundled inventory; this screen never downloads engine binaries.',
          style: TextStyle(color: Color(0xFF103F3C), fontSize: 14),
        ),
        const SizedBox(height: 16),
        if (_manifest == null && _error == null)
          const LinearProgressIndicator(),
        if (_error != null)
          Text(_error!, style: const TextStyle(color: Color(0xFFB42332))),
        LayoutBuilder(builder: (context, constraints) {
          final columns = constraints.maxWidth >= 1050 ? 4 : constraints.maxWidth >= 700 ? 2 : 1;
          return GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            itemCount: engines.length,
            gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: columns,
              crossAxisSpacing: 18,
              mainAxisSpacing: 18,
              mainAxisExtent: 166,
            ),
            itemBuilder: (context, index) {
              final engine = engines[index];
              final id = (engine['id'] ?? 'Unknown engine').toString();
              final ready = engine['ready'] == true;
              final verified = engine['signature_verified'] == true && engine['digest_verified'] == true;
              final title = switch (id.toLowerCase()) {
                final value when value.contains('llama') => 'LLaMA.cpp',
                final value when value.contains('onnx') => 'ONNX Runtime',
                final value when value.contains('mlc') => 'MLC LLM',
                final value when value.contains('whisper') => 'whisper.cpp',
                _ => id,
              };
              final purpose = (engine['purpose'] ?? 'Local inference engine').toString();
              return Card(
                color: const Color(0xA94DE0CE),
                elevation: 0,
                clipBehavior: Clip.antiAlias,
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        height: 52,
                        width: double.infinity,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          color: const Color(0xFFE8FFF9),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(
                          title,
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: Color(0xFF063B37), fontSize: 18, fontWeight: FontWeight.w800),
                        ),
                      ),
                      const SizedBox(height: 10),
                      Text(title, style: const TextStyle(fontWeight: FontWeight.w800, color: Color(0xFF031C1D))),
                      const SizedBox(height: 4),
                      Expanded(child: Text(purpose, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: Color(0xFF103F3C)))),
                      Text(
                        ready ? 'READY' : verified ? 'VERIFIED · SMOKE TEST PENDING' : 'NOT VERIFIED',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          color: ready ? const Color(0xFF087A4B) : verified ? const Color(0xFF8B6411) : const Color(0xFF9A343D),
                          fontWeight: FontWeight.w900,
                          fontSize: 11,
                        ),
                      ),
                      if (engine['note'] is String)
                        Text(engine['note'] as String, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: Color(0xFF174A47))),
                    ],
                  ),
                ),
              );
            },
          );
        }),
        if (_manifest != null && engines.every((engine) => engine['package_status'] == 'not_packaged'))
          const Padding(
            padding: EdgeInsets.only(top: 12),
            child: Text(
              'Packaging is not complete in this source revision. No engine is marked ready, and this screen will not fetch a substitute at runtime.',
              style: TextStyle(color: Color(0xFF8B6411)),
            ),
          ),
      ],
    );
  }
}
