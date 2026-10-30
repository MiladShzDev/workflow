import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../design_system/myagent_tokens.dart';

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

  Widget _engineCard(Map engine) {
    final id = (engine['id'] ?? 'Unknown engine').toString();
    final ready = engine['ready'] == true;
    final verified = engine['signature_verified'] == true &&
        engine['digest_verified'] == true;
    final title = switch (id.toLowerCase()) {
      final value when value.contains('llama') => 'LLaMA.cpp',
      final value when value.contains('onnx') => 'ONNX Runtime',
      final value when value.contains('mlc') => 'MLC LLM',
      final value when value.contains('whisper') => 'whisper.cpp',
      _ => id,
    };
    final purpose = (engine['purpose'] ?? 'Local inference engine').toString();

    return Card(
        color: MyAgentTokens.surfaceRaised,
        elevation: 0,
        clipBehavior: Clip.antiAlias,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          side: BorderSide(color: MyAgentTokens.glassBorder),
        ),
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                height: 32,
                width: double.infinity,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: MyAgentTokens.surfaceInset,
                  borderRadius: BorderRadius.circular(MyAgentTokens.radiusSmall),
                ),
                child: Text(
                  title,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    color: MyAgentTokens.textPrimary,
                    fontSize: 14,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
              const SizedBox(height: 5),
              Text(
                purpose,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 11,
                  color: MyAgentTokens.textSecondary,
                ),
              ),
              const Spacer(),
              Text(
                ready
                    ? 'READY'
                    : verified
                        ? 'VERIFIED · SMOKE TEST PENDING'
                        : 'NOT VERIFIED',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  color: ready
                      ? MyAgentTokens.success
                      : verified
                          ? MyAgentTokens.warning
                          : MyAgentTokens.danger,
                  fontWeight: FontWeight.w900,
                  fontSize: 9,
                ),
              ),
              if (engine['note'] is String)
                Text(
                  engine['note'] as String,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 9,
                    color: MyAgentTokens.textMuted,
                  ),
                ),
            ],
          ),
        ),
      ),
    );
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
          padding: EdgeInsets.only(bottom: 10),
          child: Text(
            'Bundled inference engines',
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w800,
              color: MyAgentTokens.textPrimary,
            ),
          ),
        ),
        const Text(
          'Local engines are shown separately from model files. Availability and smoke-test status reflect the bundled inventory; this screen never downloads engine binaries.',
          style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
        ),
        const SizedBox(height: 12),
        if (_manifest == null && _error == null)
          const LinearProgressIndicator(),
        if (_error != null)
          Text(_error!, style: const TextStyle(color: MyAgentTokens.danger)),
        if (engines.isNotEmpty)
          LayoutBuilder(
            builder: (context, constraints) {
              return GridView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                  maxCrossAxisExtent: 260,
                  mainAxisExtent: 116,
                  crossAxisSpacing: 10,
                  mainAxisSpacing: 10,
                ),
                itemCount: engines.length,
                itemBuilder: (context, index) => _engineCard(engines[index]),
              );
            },
          ),
        if (_manifest != null &&
            engines.every((engine) => engine['package_status'] == 'not_packaged'))
          const Padding(
            padding: EdgeInsets.only(top: 10),
            child: Text(
              'Packaging is not complete in this source revision. No engine is marked ready, and this screen will not fetch a substitute at runtime.',
              style: TextStyle(color: MyAgentTokens.warning),
            ),
          ),
      ],
    );
  }
}
