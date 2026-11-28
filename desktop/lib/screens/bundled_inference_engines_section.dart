import 'package:flutter/material.dart';
import '../design_system/myagent_tokens.dart';
import '../services/runtime_engine_catalog.dart';

/// Displays the app-owned, fixed catalog of official inference engine
/// identities. Installed state is derived only from exact managed Registry IDs.
class BundledInferenceEnginesSection extends StatefulWidget {
  const BundledInferenceEnginesSection({
    super.key,
    this.installedRuntimes = const [],
    this.activeRuntime,
    this.installableRuntimeIds = const {},
    this.onInstallRuntime,
    this.runtimeConsentCandidates = const [],
    this.reviewRuntimeId,
    this.reviewingRuntime = false,
    this.pendingReviewIds = const {},
    this.installOperation,
    this.installCancelling = false,
    this.installError,
    this.installMessage,
    this.onDecideRuntimeCandidate,
    this.onCancelInstall,
    this.catalogLoader = RuntimeEngineCatalog.load,
  });

  final List<Map<String, dynamic>> installedRuntimes;
  final Map<String, dynamic>? activeRuntime;
  final Set<String> installableRuntimeIds;
  final ValueChanged<String>? onInstallRuntime;
  final List<Map<String, dynamic>> runtimeConsentCandidates;
  final String? reviewRuntimeId;
  final bool reviewingRuntime;
  final Set<String> pendingReviewIds;
  final Map<String, dynamic>? installOperation;
  final bool installCancelling;
  final String? installError;
  final String? installMessage;
  final void Function(Map<String, dynamic>, String)? onDecideRuntimeCandidate;
  final VoidCallback? onCancelInstall;
  final Future<List<Map<String, dynamic>>> Function() catalogLoader;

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
      final sources = await widget.catalogLoader();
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
    final managedIds = (engine['managed_runtime_ids'] as List)
        .whereType<String>()
        .toSet();
    final installableRuntimeIds = managedIds
        .where(widget.installableRuntimeIds.contains)
        .toList(growable: false);
    final installableRuntimeId =
        installableRuntimeIds.isEmpty ? null : installableRuntimeIds.first;
    final directUpstreamRuntimeId = managedIds.contains('openvino')
        ? 'openvino'
        : managedIds.contains('mlx-lm')
            ? 'mlx-lm'
            : null;
    final directUpstreamReview = directUpstreamRuntimeId != null;
    final canInstall = !installed &&
        (installableRuntimeId != null || directUpstreamReview) &&
        widget.onInstallRuntime != null;
    final runtimeId = directUpstreamReview && installableRuntimeId == null
        ? directUpstreamRuntimeId
        : installableRuntimeId;
    final cardCandidates = widget.runtimeConsentCandidates
        .where((candidate) => candidate['runtime_id'] != null &&
            managedIds.contains(candidate['runtime_id']))
        .toList(growable: false);
    final operation = widget.installOperation != null &&
            managedIds.contains(widget.installOperation!['runtime_id'])
        ? widget.installOperation
        : null;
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
            const SizedBox(height: 12),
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
                    message: canInstall
                        ? 'Review the exact verified candidate for this engine.'
                        : 'No compatible, installable candidate is available for this engine and host.',
                    child: FilledButton(
                      key: ValueKey('runtime-engine-install-$repository'),
                      onPressed: canInstall
                          ? () => widget.onInstallRuntime!(runtimeId!)
                          : null,
                      child: widget.reviewingRuntime &&
                              widget.reviewRuntimeId == runtimeId
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Text('Install'),
                    ),
                  ),
              ],
            ),
            if (widget.reviewRuntimeId != null &&
                managedIds.contains(widget.reviewRuntimeId) &&
                widget.installMessage != null) ...[
              const SizedBox(height: 8),
              Text(
                widget.installMessage!,
                key: ValueKey('runtime-engine-message-$repository'),
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 11,
                ),
              ),
            ],
            if (widget.reviewRuntimeId != null &&
                managedIds.contains(widget.reviewRuntimeId) &&
                widget.installError != null) ...[
              const SizedBox(height: 6),
              Text(
                widget.installError!,
                key: ValueKey('runtime-engine-error-$repository'),
                style: const TextStyle(
                  color: MyAgentTokens.danger,
                  fontSize: 11,
                ),
              ),
            ],
            for (final candidate in cardCandidates) ...[
              const SizedBox(height: 8),
              Container(
                key: ValueKey('runtime-engine-candidate-$repository-${candidate['review_id']}'),
                padding: const EdgeInsets.all(9),
                decoration: BoxDecoration(
                  color: MyAgentTokens.surface,
                  borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
                  border: Border.all(color: MyAgentTokens.glassBorder),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${candidate['runtime_id']} · ${candidate['version']}',
                      style: const TextStyle(
                        color: MyAgentTokens.textPrimary,
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      candidate['source_kind'] == 'direct_upstream_pypi'
                          ? 'PyPI · ${candidate['trust_status']} · ${candidate['python_version']}'
                          : 'Signed candidate · sequence ${candidate['manifest_sequence']}',
                      style: const TextStyle(
                        color: MyAgentTokens.textSecondary,
                        fontSize: 10,
                      ),
                    ),
                    if (candidate['source_kind'] == 'direct_upstream_pypi')
                      const Text(
                        'Publisher identity is not independently verified; signed-candidate binding is absent.',
                        style: TextStyle(
                          color: MyAgentTokens.warning,
                          fontSize: 10,
                        ),
                      ),
                    if (candidate['candidate_fingerprint'] is String)
                      SelectableText(
                        'Fingerprint: ${candidate['candidate_fingerprint']}',
                        style: const TextStyle(fontSize: 9),
                      ),
                    if (candidate['target'] is List)
                      Text(
                        'Target: ${(candidate['target'] as List).join(' / ')}',
                        style: const TextStyle(
                          color: MyAgentTokens.textSecondary,
                          fontSize: 9,
                        ),
                      ),
                    if (candidate['license_id'] is String)
                      Text(
                        'License: ${candidate['license_id']}',
                        style: const TextStyle(fontSize: 9),
                      ),
                    if (candidate['manifest_sha256'] is String)
                      SelectableText(
                        'Manifest SHA-256: ${candidate['manifest_sha256']}',
                        style: const TextStyle(fontSize: 9),
                      ),
                    if (candidate['package_sha256'] is String)
                      SelectableText(
                        'Package SHA-256: ${candidate['package_sha256']}',
                        style: const TextStyle(fontSize: 9),
                      ),
                    if (candidate['dependency_ids'] is List &&
                        (candidate['dependency_ids'] as List).isNotEmpty)
                      Text(
                        'Dependencies: ${(candidate['dependency_ids'] as List).join(', ')}',
                        style: const TextStyle(
                          color: MyAgentTokens.textSecondary,
                          fontSize: 9,
                        ),
                      ),
                    if (candidate['source_url'] is String)
                      SelectableText(
                        'Source: ${candidate['source_url']}',
                        style: const TextStyle(fontSize: 9),
                      ),
                    if (candidate['wheelhouse_fingerprint'] is String)
                      SelectableText(
                        'Wheelhouse: ${candidate['wheelhouse_fingerprint']}',
                        style: const TextStyle(fontSize: 9),
                      ),
                    if (candidate['package_artifacts'] is List)
                      for (final artifact in (candidate['package_artifacts'] as List)
                          .whereType<Map>())
                        Text(
                          '${artifact['project']} ${artifact['version']} · ${artifact['size_bytes']} bytes · SHA-256 ${artifact['sha256']}',
                          style: const TextStyle(
                            color: MyAgentTokens.textSecondary,
                            fontSize: 9,
                          ),
                        ),
                    Wrap(
                      spacing: 6,
                      children: [
                        OutlinedButton(
                          onPressed: widget.pendingReviewIds.contains(candidate['review_id'])
                              ? null
                              : () => widget.onDecideRuntimeCandidate?.call(candidate, 'decline'),
                          child: const Text('Decline'),
                        ),
                        OutlinedButton(
                          onPressed: widget.pendingReviewIds.contains(candidate['review_id'])
                              ? null
                              : () => widget.onDecideRuntimeCandidate?.call(candidate, 'defer'),
                          child: const Text('Defer'),
                        ),
                        FilledButton(
                          key: ValueKey('runtime-engine-approve-${candidate['review_id']}'),
                          onPressed: widget.pendingReviewIds.contains(candidate['review_id']) ||
                                  candidate['installable'] != true
                              ? null
                              : () => widget.onDecideRuntimeCandidate?.call(candidate, 'approve'),
                          child: const Text('Install verified candidate'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
            if (operation != null) ...[
              const SizedBox(height: 8),
              Text(
                'Installation · ${operation['version']}',
                key: ValueKey('runtime-engine-operation-$repository'),
                style: const TextStyle(
                  color: MyAgentTokens.textPrimary,
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                ),
              ),
              Text(
                'Status: ${operation['status']} · Stage: ${operation['stage']}',
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 11,
                ),
              ),
              if (operation['total'] is int && (operation['total'] as int) > 0)
                LinearProgressIndicator(
                  value: ((operation['completed'] as int? ?? 0) /
                          (operation['total'] as int))
                      .clamp(0.0, 1.0)
                      .toDouble(),
                ),
              if (operation['total'] is int && (operation['total'] as int) > 0)
                Text(
                  '${operation['completed'] ?? 0} / ${operation['total']} packages',
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 10,
                  ),
                )
              else if (const {'queued', 'running'}.contains(operation['status']))
                const LinearProgressIndicator(),
              if (const {'queued', 'running'}.contains(operation['status']))
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton(
                    onPressed: widget.installCancelling ? null : widget.onCancelInstall,
                    child: Text(widget.installCancelling ? 'Cancelling…' : 'Cancel'),
                  ),
                ),
              if (operation['error_code'] is String)
                Text(
                  'Error: ${operation['error_code']}',
                  style: const TextStyle(color: MyAgentTokens.danger, fontSize: 11),
                ),
            ],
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
          LayoutBuilder(
            builder: (context, constraints) {
              final cardWidth =
                  constraints.maxWidth < 320 ? constraints.maxWidth : 320.0;
              return Wrap(
                key: const ValueKey('bundled-runtime-engine-grid'),
                spacing: 10,
                runSpacing: 10,
                children: [
                  for (final engine in engines)
                    SizedBox(
                      width: cardWidth,
                      child: _engineCard(engine),
                    ),
                ],
              );
            },
          ),
      ],
    );
  }
}
