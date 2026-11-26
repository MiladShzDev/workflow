import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../design_system/myagent_tokens.dart';

/// Displays the app-owned, fixed catalog of official inference engine
/// identities. Installed state is derived only from exact managed Registry IDs.
class BundledInferenceEnginesSection extends StatefulWidget {
  const BundledInferenceEnginesSection({
    super.key,
    this.installedRuntimes = const [],
    this.activeRuntime,
  });

  final List<Map<String, dynamic>> installedRuntimes;
  final Map<String, dynamic>? activeRuntime;

  @override
  State<BundledInferenceEnginesSection> createState() =>
      _BundledInferenceEnginesSectionState();
}

class _BundledInferenceEnginesSectionState
    extends State<BundledInferenceEnginesSection> {
  List<Map<String, dynamic>>? _engines;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadCatalog();
  }

  Future<void> _loadCatalog() async {
    try {
      final raw = await rootBundle.loadString(
        'assets/inference_engines/runtime_engine_catalog.json',
      );
      final decoded = jsonDecode(raw);
      if (decoded is! Map<String, dynamic> ||
          decoded['schema_version'] != 1 ||
          decoded['catalog_id'] != 'myagent.bundled-inference-engines' ||
          decoded['sources'] is! List) {
        throw const FormatException('Bundled Runtime catalog contract is invalid.');
      }
      final sources = (decoded['sources'] as List).map((rawSource) {
        if (rawSource is! Map ||
            rawSource['repository'] is! String ||
            rawSource['name'] is! String ||
            rawSource['description'] is! String ||
            rawSource['vendor'] is! String ||
            rawSource['managed_runtime_ids'] is! List ||
            rawSource['install_supported'] != false) {
          throw const FormatException('Bundled Runtime catalog entry is invalid.');
        }
        return Map<String, dynamic>.from(rawSource);
      }).toList(growable: false);
      if (sources.length != 30 ||
          sources.map((source) => source['repository']).toSet().length != 30) {
        throw const FormatException('Bundled Runtime catalog must contain 30 unique engines.');
      }
      if (!mounted) return;
      setState(() => _engines = sources);
    } catch (exception) {
      if (!mounted) return;
      setState(() => _error = exception.toString());
    }
  }

  bool _isInstalled(Map<String, dynamic> engine) {
    final managedIds = (engine['managed_runtime_ids'] as List)
        .whereType<String>()
        .toSet();
    if (managedIds.isEmpty) return false;
    return widget.installedRuntimes.any((runtime) {
      final runtimeId = runtime['runtime_id'];
      final version = runtime['version'];
      return runtimeId is String &&
          runtimeId.isNotEmpty &&
          version is String &&
          version.isNotEmpty &&
          managedIds.contains(runtimeId);
    });
  }

  bool _isActive(Map<String, dynamic> engine) {
    final activeId = widget.activeRuntime?['runtime_id'];
    final activeVersion = widget.activeRuntime?['version'];
    if (activeId is! String || activeVersion is! String) return false;
    final managedIds = (engine['managed_runtime_ids'] as List)
        .whereType<String>()
        .toSet();
    return managedIds.contains(activeId) &&
        widget.installedRuntimes.any(
          (runtime) =>
              runtime['runtime_id'] == activeId &&
              runtime['version'] == activeVersion,
        );
  }

  Widget _engineCard(Map<String, dynamic> engine) {
    final repository = engine['repository'] as String;
    final name = engine['name'] as String;
    final vendor = engine['vendor'] as String;
    final description = engine['description'] as String;
    final installed = _isInstalled(engine);
    final active = installed && _isActive(engine);
    final status = active
        ? 'Installed · Active'
        : installed
            ? 'Installed'
            : 'Not installed';

    return Card(
      key: ValueKey('runtime-engine-card-$repository'),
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
                    name,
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
                  key: ValueKey('runtime-engine-status-$repository'),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 5,
                  ),
                  decoration: BoxDecoration(
                    color: (installed
                            ? MyAgentTokens.success
                            : MyAgentTokens.warning)
                        .withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    status,
                    style: TextStyle(
                      color: installed
                          ? MyAgentTokens.success
                          : MyAgentTokens.warning,
                      fontSize: 9,
                      fontWeight: FontWeight.w900,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 7),
            Text(
              description,
              maxLines: 3,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 12,
                height: 1.3,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              vendor,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: MyAgentTokens.textMuted,
                fontSize: 10,
              ),
            ),
            const Spacer(),
            Row(
              children: [
                Expanded(
                  child: Text(
                    repository,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: MyAgentTokens.textMuted,
                      fontSize: 10,
                    ),
                  ),
                ),
                if (!installed)
                  Tooltip(
                    message: 'A verified managed installer is not available yet.',
                    child: FilledButton(
                      key: ValueKey('runtime-engine-install-$repository'),
                      onPressed: null,
                      child: const Text('Install'),
                    ),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final engines = _engines ?? const <Map<String, dynamic>>[];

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
          'The 30 official inference engine projects are listed here permanently. Installed status is based on the managed Runtime Registry; discovery or a downloaded archive does not count as installation.',
          style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 13),
        ),
        const SizedBox(height: 12),
        if (_engines == null && _error == null)
          const LinearProgressIndicator(),
        if (_error != null)
          Text(_error!, style: const TextStyle(color: MyAgentTokens.danger)),
        if (engines.isNotEmpty)
          GridView.builder(
            key: const ValueKey('bundled-runtime-engine-grid'),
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
      ],
    );
  }
}
