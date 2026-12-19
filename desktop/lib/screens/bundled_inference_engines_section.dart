import 'package:flutter/material.dart';
import '../design_system/myagent_tokens.dart';
import '../services/runtime_engine_catalog.dart';

/// Displays the app-owned, fixed catalog of official inference engine
/// identities. Installed state is derived only from exact managed Registry IDs.
class BundledInferenceEnginesSection extends StatefulWidget {
  const BundledInferenceEnginesSection({
    super.key,
    this.installedRuntimes = const [],
    this.installedInventoryAvailable = true,
    this.activeRuntime,
    this.installableRuntimeIds = const {},
    this.standaloneReviewRuntimeIds = const {},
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
    this.focusRuntimeId,
    this.catalogLoader = RuntimeEngineCatalog.load,
  });

  final List<Map<String, dynamic>> installedRuntimes;
  final bool installedInventoryAvailable;
  final Map<String, dynamic>? activeRuntime;
  final Set<String> installableRuntimeIds;
  final Set<String> standaloneReviewRuntimeIds;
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
  final String? focusRuntimeId;
  final Future<List<Map<String, dynamic>>> Function() catalogLoader;

  @override
  State<BundledInferenceEnginesSection> createState() =>
      _BundledInferenceEnginesSectionState();
}

class _BundledInferenceEnginesSectionState
    extends State<BundledInferenceEnginesSection> {
  List<Map<String, dynamic>>? _engines;
  String? _error;
  final Map<String, GlobalKey> _engineCardKeys = <String, GlobalKey>{};

  String _humanBytes(int bytes) {
    const units = ['B', 'KB', 'MB', 'GB'];
    var value = bytes.toDouble();
    var unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit++;
    }
    return '${value.toStringAsFixed(unit == 0 ? 0 : 1)} ${units[unit]}';
  }

  @override
  void initState() {
    super.initState();
    _loadCatalog();
  }

  @override
  void didUpdateWidget(covariant BundledInferenceEnginesSection oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.focusRuntimeId != widget.focusRuntimeId &&
        widget.focusRuntimeId != null) {
      _scrollToFocusedEngine();
    }
  }

  Future<void> _scrollToFocusedEngine() async {
    await WidgetsBinding.instance.endOfFrame;
    if (!mounted) return;
    final key = _engineCardKeys[widget.focusRuntimeId];
    final targetContext = key?.currentContext;
    if (targetContext == null || !targetContext.mounted) return;
    await Scrollable.ensureVisible(
      targetContext,
      alignment: 0.18,
      duration: const Duration(milliseconds: 650),
      curve: Curves.easeInOutCubic,
    );
  }

  GlobalKey _cardKeyForEngine(Map<String, dynamic> engine) {
    final runtimeIds = (engine['managed_runtime_ids'] as List)
        .whereType<String>()
        .toList(growable: false);
    final identity = runtimeIds.isEmpty
        ? engine['repository'] as String
        : runtimeIds.first;
    return _engineCardKeys.putIfAbsent(
      identity,
      () => GlobalKey(debugLabel: 'runtime-engine-card-$identity'),
    );
  }

  Future<void> _loadCatalog() async {
    try {
      final sources = await widget.catalogLoader();
      if (!mounted) return;
      setState(() => _engines = sources);
      if (widget.focusRuntimeId != null) _scrollToFocusedEngine();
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
    final managedIds = (engine['managed_runtime_ids'] as List)
        .whereType<String>()
        .toSet();
    final registryActive = widget.installedRuntimes.any(
      (runtime) =>
          managedIds.contains(runtime['runtime_id']) &&
          runtime['active'] == true,
    );
    if (registryActive) return true;

    final activeId = widget.activeRuntime?['runtime_id'];
    final activeVersion = widget.activeRuntime?['version'];
    if (activeId is! String || activeVersion is! String) return false;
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
    final focused = widget.focusRuntimeId != null &&
        (engine['managed_runtime_ids'] as List)
            .whereType<String>()
            .contains(widget.focusRuntimeId);
    final managedIds = (engine['managed_runtime_ids'] as List)
        .whereType<String>()
        .toSet();
    final installableRuntimeIds = managedIds
        .where(widget.installableRuntimeIds.contains)
        .toList(growable: false);
    final installableRuntimeId =
        installableRuntimeIds.isEmpty ? null : installableRuntimeIds.first;
    final directUpstreamRuntimeId = managedIds.contains('llama.cpp-cli')
        ? 'llama.cpp-cli'
        : managedIds.contains('stable-diffusion.cpp') &&
                widget.standaloneReviewRuntimeIds.contains('stable-diffusion.cpp')
            ? 'stable-diffusion.cpp'
            : managedIds.contains('openvino')
            ? 'openvino'
            : managedIds.contains('mlx-lm')
                ? 'mlx-lm'
                : managedIds.contains('diffusers') &&
                        widget.standaloneReviewRuntimeIds.contains('diffusers')
                    ? 'diffusers'
                    : managedIds.contains('comfyui') &&
                            widget.standaloneReviewRuntimeIds.contains('comfyui')
                        ? 'comfyui'
                        : null;
    final directUpstreamReview = directUpstreamRuntimeId != null;
    final canInstall = widget.installedInventoryAvailable &&
        !installed &&
        (installableRuntimeId != null || directUpstreamReview) &&
        widget.onInstallRuntime != null;
    final runtimeId = directUpstreamReview && installableRuntimeId == null
        ? directUpstreamRuntimeId
        : installableRuntimeId;
    final cardCandidates = widget.runtimeConsentCandidates
        .where((candidate) =>
            candidate['runtime_id'] != null &&
            managedIds.contains(candidate['runtime_id']))
        .toList(growable: false);
    final candidate = cardCandidates.isEmpty ? null : cardCandidates.first;
    final expandedDiffusersReview = candidate != null &&
        candidate['runtime_id'] == 'diffusers' &&
        (candidate['source_kind'] == 'direct_upstream_pypi' ||
            candidate['source_kind'] == 'offline_bundle');
    final expandedComfyUIReview =
        candidate != null &&
        candidate['runtime_id'] == 'comfyui' &&
        (candidate['source_kind'] == 'signed_manifest_v2' ||
            candidate['source_kind'] == 'comfyui_offline_bundle');
    final operation = widget.installOperation != null &&
            managedIds.contains(widget.installOperation!['runtime_id'])
        ? widget.installOperation
        : null;
    final expandedComfyUIOperation =
        operation != null && operation['runtime_id'] == 'comfyui';
    final status = !widget.installedInventoryAvailable
        ? 'Inventory unavailable'
        : active
            ? 'Installed · Active'
            : installed
                ? 'Installed'
                : 'Not installed';

    Widget activity;
    if (operation != null) {
      final total = operation['total'];
      final completed = operation['completed'] is int
          ? operation['completed'] as int
          : 0;
      final hasPackageTotal = total is int && total > 0;
      final isComfyUIAcquisition = operation['runtime_id'] == 'comfyui';
      final progressPercent = hasPackageTotal
          ? (completed / (total as int) * 100).clamp(0.0, 100.0)
          : null;
      final operationRunning =
          const {'queued', 'running'}.contains(operation['status']);
      activity = Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            '${isComfyUIAcquisition ? 'ComfyUI acquisition' : 'Installation'} · ${operation['version']}',
            key: ValueKey('runtime-engine-operation-$repository'),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(
              color: MyAgentTokens.textPrimary,
              fontSize: 11,
              fontWeight: FontWeight.w700,
            ),
          ),
          Text(
            'Status: ${operation['status']} · Stage: ${operation['stage']}',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(
              color: MyAgentTokens.textSecondary,
              fontSize: 10,
            ),
          ),
          if (hasPackageTotal)
            LinearProgressIndicator(
              minHeight: 4,
              value: (progressPercent! / 100).clamp(0.0, 1.0).toDouble(),
            )
          else if (operationRunning)
            const LinearProgressIndicator(minHeight: 4),
          Row(
            children: [
              Expanded(
                child: Tooltip(
                  message: operation['error_code'] is String
                      ? 'Error: ${operation['error_code']}'
                      : '',
                  child: Text(
                    // A recorded failure code must stay visible even when the
                    // package total is known; the counter alone hides why a
                    // failed operation stopped.
                    operation['error_code'] is String
                        ? 'Error: ${operation['error_code']}'
                        : isComfyUIAcquisition && hasPackageTotal
                            ? '${progressPercent!.toStringAsFixed(0)}% · ${_humanBytes(completed)} / ${_humanBytes(total as int)}'
                            : isComfyUIAcquisition &&
                                  operation['stage'] == 'downloading_dependencies'
                            ? 'Dependency transfer active · $completed output updates'
                            : hasPackageTotal
                            ? '$completed / $total packages'
                            : ' ',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      color: operation['error_code'] is String
                          ? MyAgentTokens.danger
                          : MyAgentTokens.textSecondary,
                      fontSize: 10,
                    ),
                  ),
                ),
              ),
              if (operationRunning)
                TextButton(
                  onPressed: widget.installCancelling ? null : widget.onCancelInstall,
                  child: Text(
                    widget.installCancelling ? 'Cancelling…' : 'Cancel',
                  ),
                ),
            ],
          ),
        ],
      );
    } else if (candidate != null) {
      final isMlxLmDirectUpstream =
          candidate['runtime_id'] == 'mlx-lm' &&
          candidate['source_kind'] == 'direct_upstream_pypi';
      final isDirectRelease =
          candidate['source_kind'] == 'direct_upstream_release';
      final isDiffusersPyPi =
          candidate['runtime_id'] == 'diffusers' &&
          candidate['source_kind'] == 'direct_upstream_pypi';
      final isDiffusersOfflineBundle =
          candidate['runtime_id'] == 'diffusers' &&
          candidate['source_kind'] == 'offline_bundle';
      final isComfyUISignedCandidate =
          candidate['runtime_id'] == 'comfyui' &&
          candidate['source_kind'] == 'signed_manifest_v2';
      final isComfyUIUnsignedBundle =
          candidate['runtime_id'] == 'comfyui' &&
          candidate['source_kind'] == 'comfyui_offline_bundle';
      final packageArtifacts = candidate['package_artifacts'];
      final packageCount =
          packageArtifacts is List ? packageArtifacts.length : 0;
      final packageBytes = packageArtifacts is List
          ? packageArtifacts.fold<int>(
              0,
              (total, item) => total +
                  (item is Map && item['size_bytes'] is int
                      ? item['size_bytes'] as int
                      : 0),
            )
          : 0;
      final rootPackageSummary = packageArtifacts is List
          ? packageArtifacts
              .whereType<Map>()
              .where((item) => const {
                    'torch',
                    'diffusers',
                    'transformers',
                    'accelerate',
                  }.contains(item['project']))
              .map((item) => '${item['project']} ${item['version']}')
              .join(' · ')
          : '';
      final trustSummary = candidate['source_kind'] == 'direct_upstream_pypi'
          ? 'PyPI release metadata only. Publisher identity is not independently verified; no signed-candidate binding exists.'
          : candidate['source_kind'] == 'offline_bundle'
              ? 'Bundle integrity and SHA-256 are verified. Publisher identity, signed-candidate binding and human wheel security approval are not established.'
              : candidate['source_kind'] == 'direct_upstream_release'
                  ? 'Official GitHub Release metadata only. A matching publisher SHA-256 is checked when supplied; otherwise the local digest is integrity evidence, not publisher authentication.'
                  : 'Candidate identity and trust metadata are bound to the server-issued review.';
      activity = Container(
        key: ValueKey(
          'runtime-engine-candidate-$repository-${candidate['review_id']}',
        ),
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 7),
        decoration: BoxDecoration(
          color: MyAgentTokens.surface,
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          border: Border.all(color: MyAgentTokens.glassBorder),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    '$name · ${candidate['version']}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: MyAgentTokens.textPrimary,
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                if (candidate['is_prerelease'] == true)
                  const Padding(
                    padding: EdgeInsets.only(right: 6),
                    child: Text(
                      'PRE-RELEASE',
                      style: TextStyle(
                        color: MyAgentTokens.warning,
                        fontSize: 9,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ),
                Tooltip(
                  message: trustSummary,
                  child: const Icon(
                    Icons.info_outline,
                    size: 15,
                    color: MyAgentTokens.textMuted,
                  ),
                ),
              ],
            ),
            if (isDirectRelease)
              Text(
                "${candidate['asset_name']} · ${((candidate['asset_size_bytes'] as int? ?? 0) / (1024 * 1024)).toStringAsFixed(1)} MiB · CPU fallback target; Metal not verified · ${candidate['publisher_sha256'] is String ? 'Publisher SHA-256 supplied' : 'No publisher digest supplied'}",
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 10,
                ),
              ),
            if (isDiffusersPyPi)
              Text(
                'Downloads $packageCount wheels from official PyPI · ${(packageBytes / (1024 * 1024)).toStringAsFixed(1)} MiB · SHA-256 checked; publisher provenance not verified',
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 10,
                ),
              ),
            if (isDiffusersPyPi && rootPackageSummary.isNotEmpty)
              Text(
                rootPackageSummary,
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 10,
                ),
              ),
            if (isDiffusersOfflineBundle)
              Text(
                'Local offline bundle · ${((candidate['archive_size_bytes'] as int? ?? 0) / (1024 * 1024)).toStringAsFixed(1)} MiB · SHA-256 verified',
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 10,
                ),
              ),
            if (isDiffusersOfflineBundle)
              const Text(
                'Install is locked: wheel security review is not approved and macOS deny-network isolation preflight is still required.',
                style: TextStyle(
                  color: MyAgentTokens.warning,
                  fontSize: 10,
                ),
              )
            else if (isComfyUIUnsignedBundle)
              const Text(
                'Unsigned bundle · publisher not verified · install locked pending dependency, license/SBOM and offline-isolation validation',
                style: TextStyle(
                  color: MyAgentTokens.warning,
                  fontSize: 10,
                ),
              )
            else if (isComfyUISignedCandidate &&
                candidate['package_size_bytes'] is int)
              Text(
                'Signed candidate · ${((candidate['package_size_bytes'] as int) / (1024 * 1024)).toStringAsFixed(1)} MiB · files download after approval; installation uses verified local artifacts',
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 10,
                ),
              )
            else if (isDiffusersPyPi && candidate['installable'] != true)
              const Text(
                'Install is locked until macOS Worker sandbox and network-denial acceptance passes.',
                style: TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 10,
                ),
              ),
            if (!isMlxLmDirectUpstream)
              Wrap(
                spacing: 6,
                children: [
                  OutlinedButton(
                    onPressed: widget.pendingReviewIds
                            .contains(candidate['review_id'])
                        ? null
                        : () => widget.onDecideRuntimeCandidate
                            ?.call(candidate, 'decline'),
                    style: OutlinedButton.styleFrom(
                      minimumSize: const Size(0, 24),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 0,
                      ),
                      tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      visualDensity: VisualDensity.compact,
                      textStyle: const TextStyle(fontSize: 10),
                    ),
                    child: const Text('Decline'),
                  ),
                  OutlinedButton(
                    onPressed: widget.pendingReviewIds
                            .contains(candidate['review_id'])
                        ? null
                        : () => widget.onDecideRuntimeCandidate
                            ?.call(candidate, 'defer'),
                    style: OutlinedButton.styleFrom(
                      minimumSize: const Size(0, 24),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 0,
                      ),
                      tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      visualDensity: VisualDensity.compact,
                      textStyle: const TextStyle(fontSize: 10),
                    ),
                    child: const Text('Defer'),
                  ),
                  FilledButton(
                    key: ValueKey(
                      'runtime-engine-approve-${candidate['review_id']}',
                    ),
                    onPressed: widget.pendingReviewIds
                                .contains(candidate['review_id']) ||
                            candidate['installable'] != true
                        ? null
                        : () => widget.onDecideRuntimeCandidate
                            ?.call(candidate, 'approve'),
                    style: FilledButton.styleFrom(
                      minimumSize: const Size(0, 24),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 6,
                        vertical: 0,
                      ),
                      tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      visualDensity: VisualDensity.compact,
                      textStyle: const TextStyle(fontSize: 10),
                    ),
                    child: Text(
                      isDiffusersOfflineBundle || isComfyUIUnsignedBundle
                          ? 'Install locked'
                          : isDiffusersPyPi
                              ? 'Install Diffusers'
                              : isComfyUISignedCandidate
                                  ? 'Install ComfyUI'
                                  : isDirectRelease
                                      ? 'Install release'
                                      : 'Install verified candidate',
                    ),
                  ),
                ],
              ),
          ],
        ),
      );
    } else if (widget.reviewRuntimeId != null &&
        managedIds.contains(widget.reviewRuntimeId) &&
        widget.installError != null) {
      activity = Text(
        widget.installError!,
        key: ValueKey('runtime-engine-error-$repository'),
        maxLines: 3,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(
          color: MyAgentTokens.danger,
          fontSize: 10,
        ),
      );
    } else if (widget.reviewRuntimeId != null &&
        managedIds.contains(widget.reviewRuntimeId) &&
        widget.installMessage != null) {
      activity = Text(
        widget.installMessage!,
        key: ValueKey('runtime-engine-message-$repository'),
        maxLines: 3,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(
          color: MyAgentTokens.textSecondary,
          fontSize: 10,
        ),
      );
    } else {
      activity = const SizedBox.shrink();
    }

    return SizedBox(
      height: expandedDiffusersReview ||
              expandedComfyUIReview ||
              expandedComfyUIOperation
          ? 456
          : 300,
      child: Card(
        key: ValueKey('runtime-engine-card-$repository'),
        color: MyAgentTokens.surfaceRaised,
        elevation: focused ? 14 : 0,
        shadowColor: const Color(0xFFFF8A00).withValues(alpha: 0.82),
        clipBehavior: Clip.antiAlias,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          side: BorderSide(
            color: focused
                ? const Color(0xFFFF8A00)
                : MyAgentTokens.glassBorder,
            width: focused ? 2 : 1,
          ),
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
                      maxLines: 1,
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
                maxLines: 2,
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
              Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    repository,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: MyAgentTokens.textMuted,
                      fontSize: 10,
                    ),
                  ),
                  if (!installed)
                    Align(
                      alignment: Alignment.centerRight,
                      child: Tooltip(
                        message: canInstall
                            ? runtimeId == 'diffusers'
                                ? 'Review the official PyPI wheelhouse for this Mac before installation. Nothing is downloaded until you approve the reviewed candidate.'
                                : runtimeId == 'comfyui'
                                    ? 'Review the signed ComfyUI candidate for this Mac. Artifact downloads start only after you approve it.'
                                    : directUpstreamRuntimeId == 'llama.cpp-cli'
                                        ? 'Review the official llama.cpp GitHub Release for this Mac before installation.'
                                        : 'Install this engine and its reviewed dependencies.'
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
                    ),
                ],
              ),
              const Spacer(),
              SizedBox(
                height: expandedDiffusersReview || expandedComfyUIReview
                    ? 258
                    : 100,
                width: double.infinity,
                child: Align(
                  alignment: Alignment.topLeft,
                  child: activity,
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
          'The 31 official inference engine projects are listed here permanently. Installed status is based on the managed Runtime Registry; discovery or a downloaded archive does not count as installation.',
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
                      key: _cardKeyForEngine(engine),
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
