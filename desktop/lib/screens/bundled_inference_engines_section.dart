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
    final signatureVerified = engine['signature_verified'] == true;
    final digestVerified = engine['digest_verified'] == true;
    final smokeTestPassed = engine['smoke_test_passed'] == true;
    final packageStatus = (engine['package_status'] ?? 'unknown').toString();
    final version = (engine['version'] ?? 'Version not pinned').toString();
    final acceleration = engine['acceleration'] is List
        ? (engine['acceleration'] as List).join(' · ')
        : 'Acceleration details unavailable';
    final title = switch (id.toLowerCase()) {
      final value when value.contains('llama') => 'LLaMA.cpp',
      final value when value.contains('onnx') => 'ONNX Runtime',
      final value when value.contains('mlc') => 'MLC LLM',
      final value when value.contains('whisper') => 'whisper.cpp',
      _ => id,
    };
    final purpose = (engine['purpose'] ?? 'Local inference engine').toString();
    final note = engine['note'] is String ? engine['note'] as String : null;
    final statusLabel = ready
        ? 'READY'
        : packageStatus == 'not_packaged'
            ? 'NOT PACKAGED'
            : !signatureVerified || !digestVerified
                ? 'INTEGRITY CHECK PENDING'
                : !smokeTestPassed
                    ? 'SMOKE TEST PENDING'
                    : 'NOT READY';
    final statusColor = ready
        ? MyAgentTokens.success
        : MyAgentTokens.warning;
    final integrityLabel = signatureVerified && digestVerified
        ? 'Signature & digest verified'
        : 'Signature and digest checks pending';

    return Card(
      color: MyAgentTokens.surfaceRaised,
      elevation: 0,
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
        side: BorderSide(color: MyAgentTokens.glassBorder),
      ),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: MyAgentTokens.textPrimary,
                      fontSize: 15,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 9,
                    vertical: 5,
                  ),
                  decoration: BoxDecoration(
                    color: statusColor.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    statusLabel,
                    style: TextStyle(
                      color: statusColor,
                      fontSize: 9,
                      fontWeight: FontWeight.w900,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 7),
            Text(
              purpose,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 12,
                height: 1.3,
                color: MyAgentTokens.textSecondary,
              ),
            ),
            const SizedBox(height: 9),
            Wrap(
              spacing: 12,
              runSpacing: 5,
              children: [
                Text(
                  version,
                  style: const TextStyle(
                    fontSize: 10,
                    color: MyAgentTokens.textMuted,
                  ),
                ),
                Text(
                  acceleration,
                  style: const TextStyle(
                    fontSize: 10,
                    color: MyAgentTokens.textMuted,
                  ),
                ),
              ],
            ),
            const Spacer(),
            Text(
              integrityLabel,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 10,
                color: MyAgentTokens.textSecondary,
              ),
            ),
            const SizedBox(height: 3),
            Text(
              smokeTestPassed ? 'Runtime smoke test passed' : 'Runtime smoke test pending',
              style: const TextStyle(
                fontSize: 10,
                color: MyAgentTokens.textSecondary,
              ),
            ),
            if (note != null) ...[
              const SizedBox(height: 6),
              Text(
                note,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 10,
                  height: 1.25,
                  color: MyAgentTokens.textMuted,
                ),
              ),
            ],
          ],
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
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
              maxCrossAxisExtent: 320,
              mainAxisExtent: 190,
              crossAxisSpacing: 10,
              mainAxisSpacing: 10,
            ),
            itemCount: engines.length,
            itemBuilder: (context, index) => _engineCard(engines[index]),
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
