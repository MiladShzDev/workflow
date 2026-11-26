import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';

/// Model-scoped Universal Runtime Discovery and trusted candidate review UI.
///
/// Official upstream results can be downloaded after explicit consent. Managed
/// installation and activation remain separate lifecycle operations.
class DiscoveryRuntimeSection extends StatefulWidget {
  const DiscoveryRuntimeSection({
    super.key,
    required this.modelId,
    required this.task,
    required this.compatibility,
    required this.discoveredRuntimes,
    required this.modelContext,
    required this.sourceStatus,
    required this.searchingDiscovery,
    required this.checkingCompatibility,
    required this.reviewingCandidates,
    required this.onCheckCompatibility,
    required this.onSearch,
    required this.onInstall,
    this.onAcquireOfficialRuntime,
    this.acquiringOfficialRuntime = false,
    this.error,
    this.message,
    this.onBrowseDownloadedModels,
  });

  final String? modelId;
  final String? task;
  final Map<String, dynamic>? compatibility;
  final List<Map<String, dynamic>> discoveredRuntimes;
  final Map<String, dynamic>? modelContext;
  final Map<String, dynamic> sourceStatus;
  final bool searchingDiscovery;
  final bool checkingCompatibility;
  final bool reviewingCandidates;
  final VoidCallback? onCheckCompatibility;
  final ValueChanged<String>? onSearch;
  final VoidCallback? onInstall;
  final ValueChanged<String>? onAcquireOfficialRuntime;
  final bool acquiringOfficialRuntime;
  final String? error;
  final String? message;
  final VoidCallback? onBrowseDownloadedModels;

  @override
  State<DiscoveryRuntimeSection> createState() =>
      _DiscoveryRuntimeSectionState();
}

class _DiscoveryRuntimeSectionState extends State<DiscoveryRuntimeSection> {
  final TextEditingController _searchController = TextEditingController();
  String _appliedQuery = '';

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  void didUpdateWidget(covariant DiscoveryRuntimeSection oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.modelId != widget.modelId) {
      _searchController.clear();
      _appliedQuery = '';
    }
  }


  String _candidateLabel(Map candidate) {
    final id = candidate['runtime_id']?.toString();
    final version = candidate['version']?.toString();
    if (id == null || id.isEmpty) return 'Runtime identity unavailable';
    return version == null || version.isEmpty ? id : '$id · $version';
  }

  List<Map> get _candidates {
    final raw = widget.compatibility?['candidates'];
    if (raw is! List) return const [];
    final candidates = raw.whereType<Map>().toList(growable: false);
    if (_appliedQuery.isEmpty) return candidates;
    return candidates.where((candidate) {
      final searchable = [
        candidate['runtime_id'],
        candidate['version'],
        candidate['target'] is List
            ? (candidate['target'] as List).join(' ')
            : candidate['target'],
      ].whereType<Object>().join(' ').toLowerCase();
      return searchable.contains(_appliedQuery);
    }).toList(growable: false);
  }

  Widget _officialRuntimeCard(Map<String, dynamic> runtime) {
    final runtimeId = runtime['runtime_id']?.toString() ?? 'unknown-runtime';
    final name = runtime['name']?.toString() ?? 'Unknown Runtime';
    final repository = runtime['repository']?.toString();
    final acquisitionSupported = runtime['acquisition_supported'] == true &&
        repository != null &&
        repository.isNotEmpty &&
        widget.onAcquireOfficialRuntime != null;

    return Card(
      key: ValueKey('discovery-runtime-official-card-$runtimeId'),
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
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: MyAgentTokens.success.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: const Text(
                    'OFFICIAL SOURCE',
                    style: TextStyle(
                      color: MyAgentTokens.success,
                      fontSize: 9,
                      fontWeight: FontWeight.w900,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              runtime['vendor']?.toString() ?? 'Official upstream project',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: MyAgentTokens.textSecondary, fontSize: 11),
            ),
            const SizedBox(height: 8),
            Expanded(
              child: Text(
                runtime['description']?.toString() ?? 'Description unavailable',
                maxLines: 3,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 11,
                  height: 1.3,
                ),
              ),
            ),
            if (runtime['formats'] is List && (runtime['formats'] as List).isNotEmpty)
              Text(
                'Formats: ${(runtime['formats'] as List).join(', ')}',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 10),
              ),
            if (runtime['tasks'] is List && (runtime['tasks'] as List).isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 3),
                child: Text(
                  'Tasks: ${(runtime['tasks'] as List).join(', ')}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 10),
                ),
              ),
            const SizedBox(height: 6),
            Text(
              acquisitionSupported
                  ? 'Official source verified. Download requires your explicit consent; installation and activation are separate.'
                  : 'Official project identity verified. A direct distribution adapter is not registered yet.',
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: MyAgentTokens.textSecondary, fontSize: 10),
            ),
            if (acquisitionSupported)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    key: ValueKey('discovery-runtime-acquire-$runtimeId'),
                    onPressed: widget.acquiringOfficialRuntime
                        ? null
                        : () => widget.onAcquireOfficialRuntime!(repository!),
                    icon: widget.acquiringOfficialRuntime
                        ? const SizedBox(
                            width: 14,
                            height: 14,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.download_rounded, size: 16),
                    label: const Text('Download official runtime'),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
  bool _candidateInstallable(Map candidate) =>
      candidate['compatible'] != false &&
      candidate['installable'] == true &&
      candidate['inference_adapter_available'] == true;

  Widget _candidateCard(Map candidate, int index) {
    final installable = _candidateInstallable(candidate);
    final runtimeId = candidate['runtime_id']?.toString() ?? 'Unknown runtime';
    final target = candidate['target'] is List
        ? (candidate['target'] as List).whereType<String>().join(' · ')
        : candidate['target']?.toString() ?? 'Host target not reported';
    final rawReasons = candidate['installability_reason_codes'];
    final reason = rawReasons is List && rawReasons.isNotEmpty
        ? rawReasons.map((value) => value.toString()).join(' · ')
        : candidate['reason_code']?.toString() ??
            widget.compatibility?['reason_code']?.toString() ??
            'Candidate is compatible; installation prerequisites are unavailable.';

    return Card(
      key: ValueKey('discovery-runtime-candidate-$runtimeId-$index'),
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
                    _candidateLabel(candidate),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: MyAgentTokens.textPrimary,
                      fontSize: 14,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: (installable
                            ? MyAgentTokens.success
                            : MyAgentTokens.warning)
                        .withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    candidate['ready'] == true
                        ? 'READY'
                        : candidate['active'] == true
                            ? 'ACTIVE'
                            : candidate['installed'] == true
                                ? 'INSTALLED'
                                : installable
                                    ? 'INSTALLABLE'
                                    : 'COMPATIBLE',
                    style: TextStyle(
                      color: installable
                          ? MyAgentTokens.success
                          : MyAgentTokens.warning,
                      fontSize: 9,
                      fontWeight: FontWeight.w900,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Model compatibility candidate',
              style: const TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              target,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: MyAgentTokens.textMuted,
                fontSize: 10,
              ),
            ),
            const SizedBox(height: 5),
            Text(
              installable
                  ? 'Signed candidate review and explicit consent are still required before installation.'
                  : reason,
              maxLines: 3,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 10,
              ),
            ),
            const Spacer(),
            SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                key: ValueKey('discovery-runtime-install-$runtimeId'),
                onPressed: installable &&
                        !widget.reviewingCandidates
                    ? widget.onInstall
                    : null,
                icon: widget.reviewingCandidates
                    ? const SizedBox(
                        width: 14,
                        height: 14,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.download_rounded, size: 16),
                label: Text(
                  widget.reviewingCandidates ? 'Reviewing…' : 'Install',
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final compatibility = widget.compatibility;
    final candidates = _candidates;
    final officialRuntimes = widget.discoveredRuntimes
        .where((runtime) =>
            runtime['source_verified'] == true &&
            runtime['discovery_origin'] != 'runtime_extension')
        .toList(growable: false);
    final otherRuntimes = widget.discoveredRuntimes
        .where((runtime) =>
            runtime['source_verified'] != true ||
            runtime['discovery_origin'] == 'runtime_extension')
        .toList(growable: false);
    final hasModel = widget.modelId != null && widget.modelId!.isNotEmpty;
    final taskLabel = widget.task ?? "Not identified";
    final modelFormat = widget.modelContext?['format']?.toString() ?? 'unknown';
    final modelArchitecture =
        widget.modelContext?['architecture']?.toString() ?? 'unknown';

    if (!hasModel) {
      return Padding(
        padding: const EdgeInsets.only(bottom: 24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Discovery Runtime',
              style: TextStyle(
                color: MyAgentTokens.textPrimary,
                fontSize: 20,
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 6),
            const Text(
              'Find and install the inference engine for a downloaded model.',
              style: TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 12,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 12),
            Card(
              color: MyAgentTokens.surface,
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'No model selected',
                      style: TextStyle(
                        color: MyAgentTokens.textPrimary,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 5),
                    const Text(
                      'Open Downloaded Models and choose Install inference engine on the model you want to use. MYAGENT will bring that model here automatically.',
                      style: TextStyle(
                        color: MyAgentTokens.textSecondary,
                        fontSize: 12,
                        height: 1.4,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Align(
                      alignment: Alignment.centerLeft,
                      child: FilledButton.icon(
                        key: const ValueKey('discovery-runtime-open-downloaded-models'),
                        onPressed: widget.onBrowseDownloadedModels,
                        icon: const Icon(Icons.folder_open_rounded, size: 16),
                        label: const Text('Open Downloaded Models'),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      );
    }

    return Padding(
      padding: const EdgeInsets.only(bottom: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'Discovery Runtime',
            style: TextStyle(
              color: MyAgentTokens.textPrimary,
              fontSize: 20,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 6),
          const Text(
            'Find a compatible inference engine for this downloaded model. Official upstream assets can be downloaded after explicit consent; installation and activation remain separate managed lifecycle steps.',
            style: TextStyle(
              color: MyAgentTokens.textSecondary,
              fontSize: 12,
              height: 1.4,
            ),
          ),
          const SizedBox(height: 12),
          Card(
            color: MyAgentTokens.surface,
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    hasModel ? widget.modelId! : 'No model selected',
                    style: const TextStyle(
                      color: MyAgentTokens.textPrimary,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Task: $taskLabel',
                    style: const TextStyle(
                      color: MyAgentTokens.textSecondary,
                      fontSize: 11,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          key: const ValueKey('discovery-runtime-search-field'),
                          controller: _searchController,
                          enabled: hasModel && !widget.searchingDiscovery,
                          decoration: const InputDecoration(
                            labelText: 'Search runtime engines',
                            hintText: 'Runtime name, framework or format',
                            prefixIcon: Icon(Icons.search_rounded),
                            border: OutlineInputBorder(),
                            isDense: true,
                          ),
                          onSubmitted: (value) {
                            setState(() => _appliedQuery = value.trim().toLowerCase());
                            widget.onSearch?.call(value.trim());
                          },
                        ),
                      ),
                      const SizedBox(width: 8),
                      OutlinedButton(
                        key: const ValueKey('discovery-runtime-search'),
                        onPressed: hasModel && !widget.searchingDiscovery
                            ? () {
                                setState(() => _appliedQuery = _searchController.text.trim().toLowerCase());
                                widget.onSearch?.call(_searchController.text.trim());
                              }
                            : null,
                        child: widget.searchingDiscovery
                            ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                            : const Text('Search'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 7),
                  const Text(
                    'Searches exact official Runtime projects and compatible sources. Official release downloads require your explicit consent; downloading does not install or activate an engine.',
                    style: TextStyle(
                      color: MyAgentTokens.textMuted,
                      fontSize: 10,
                    ),
                  ),
                  if (widget.error != null) ...[
                    const SizedBox(height: 10),
                    Text(
                      widget.error!,
                      style: const TextStyle(
                        color: MyAgentTokens.danger,
                        fontSize: 12,
                      ),
                    ),
                  ],
                  if (widget.message != null) ...[
                    const SizedBox(height: 8),
                    Text(
                      widget.message!,
                      style: const TextStyle(
                        color: MyAgentTokens.textSecondary,
                        fontSize: 11,
                      ),
                    ),
                  ],
                  if (widget.task == null)
                    const Padding(
                      padding: EdgeInsets.only(top: 8),
                      child: Text(
                        "Task is not identified. You can still check the model; the result will remain requirements-incomplete and MYAGENT will not infer a task.",
                        style: TextStyle(color: MyAgentTokens.warning, fontSize: 11),
                      ),
                    ),
                  const SizedBox(height: 10),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: OutlinedButton.icon(
                      key: const ValueKey(
                        'discovery-runtime-check-compatibility',
                      ),
                      onPressed: hasModel && !widget.checkingCompatibility
                          ? widget.onCheckCompatibility
                          : null,
                      icon: widget.checkingCompatibility
                          ? const SizedBox(
                              width: 14,
                              height: 14,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Icon(Icons.rule_folder_outlined, size: 16),
                      label: Text(
                        widget.checkingCompatibility
                            ? 'Checking…'
                            : 'Find compatible engines',
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          if (widget.modelContext != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(
                'Managed model metadata: $modelFormat · $modelArchitecture. Unknown task does not block upstream discovery.',
                style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 10),
              ),
            ),
          if (widget.sourceStatus.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Wrap(
                spacing: 10,
                runSpacing: 4,
                children: widget.sourceStatus.entries
                    .map(
                      (entry) => Text(
                        entry.key + ': ' + entry.value.toString(),
                        style: const TextStyle(
                          color: MyAgentTokens.textMuted,
                          fontSize: 9,
                        ),
                      ),
                    )
                    .toList(growable: false),
              ),
            ),
          if (officialRuntimes.isNotEmpty) ...[
            Text(
              'Official upstream Runtime engines · ${officialRuntimes.length}',
              style: const TextStyle(
                color: MyAgentTokens.textPrimary,
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 8),
            GridView.builder(
              key: const ValueKey('discovery-runtime-official-grid'),
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                maxCrossAxisExtent: 320,
                mainAxisExtent: 250,
                crossAxisSpacing: 10,
                mainAxisSpacing: 10,
              ),
              itemCount: officialRuntimes.length,
              itemBuilder: (context, index) =>
                  _officialRuntimeCard(officialRuntimes[index]),
            ),
          ],
          if (otherRuntimes.isNotEmpty) ...[
            Text(
              otherRuntimes.any(
                (runtime) => runtime['discovery_origin'] == 'runtime_extension',
              )
                  ? 'Unified Runtime results'
                  : 'Upstream Runtime results',
              style: const TextStyle(
                color: MyAgentTokens.textPrimary,
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 8),
            for (final runtime in otherRuntimes)
              Card(
                color: MyAgentTokens.surfaceRaised,
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              runtime['name']?.toString() ?? 'Unknown Runtime',
                              style: const TextStyle(
                                color: MyAgentTokens.textPrimary,
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                          ),
                          Builder(
                            builder: (context) {
                              final officialSource =
                                  runtime['source_verified'] == true &&
                                  runtime['discovery_origin'] !=
                                      'runtime_extension';
                              final sourceColor = officialSource
                                  ? MyAgentTokens.success
                                  : MyAgentTokens.sourceInformal;
                              return Container(
                                key: ValueKey(
                                  'discovery-runtime-source-badge-${runtime['runtime_id']}',
                                ),
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 8,
                                  vertical: 4,
                                ),
                                decoration: BoxDecoration(
                                  color: sourceColor.withValues(alpha: 0.12),
                                  borderRadius: BorderRadius.circular(20),
                                ),
                                child: Text(
                                  officialSource
                                      ? 'official source'
                                      : 'informal source',
                                  style: TextStyle(
                                    color: sourceColor,
                                    fontSize: 9,
                                    fontWeight: FontWeight.w900,
                                  ),
                                ),
                              );
                            },
                          ),
                        ],
                      ),
                      Text(
                        runtime['vendor']?.toString() ?? 'Unknown publisher',
                        style: const TextStyle(
                          color: MyAgentTokens.textSecondary,
                          fontSize: 11,
                        ),
                      ),
                      if (runtime['discovery_origin'] == 'runtime_extension') ...[
                        Text(
                          'Trust: ${runtime['trust_state']?.toString() ?? 'unknown'}'
                          ' · Host compatibility: '
                          '${runtime['compatibility_state']?.toString() ?? 'unknown'}',
                          style: const TextStyle(
                            color: MyAgentTokens.warning,
                            fontSize: 10,
                          ),
                        ),
                        if (runtime['plan'] is Map)
                          Text(
                            'Plan: ${(runtime['plan'] as Map)['blocking_reasons'] is List ? ((runtime['plan'] as Map)['blocking_reasons'] as List).join(' · ') : 'No blocking reason reported'}',
                            style: const TextStyle(
                              color: MyAgentTokens.textMuted,
                              fontSize: 10,
                            ),
                          ),
                      ],
                      if (runtime['version'] is String)
                        Text(
                          'Version: ${runtime['version']}',
                          style: const TextStyle(
                            color: MyAgentTokens.textMuted,
                            fontSize: 10,
                          ),
                        ),
                      if (runtime['formats'] is List &&
                          (runtime['formats'] as List).isNotEmpty)
                        Text(
                          'Formats: ${(runtime['formats'] as List).join(', ')}',
                          style: const TextStyle(
                            color: MyAgentTokens.textMuted,
                            fontSize: 10,
                          ),
                        ),
                      if (runtime['tasks'] is List &&
                          (runtime['tasks'] as List).isNotEmpty)
                        Text(
                          'Tasks: ${(runtime['tasks'] as List).join(', ')}',
                          style: const TextStyle(
                            color: MyAgentTokens.textMuted,
                            fontSize: 10,
                          ),
                        ),
                      if ((runtime['description']?.toString() ?? '').isNotEmpty)
                        Text(
                          runtime['description'].toString(),
                          style: const TextStyle(
                            color: MyAgentTokens.textSecondary,
                            fontSize: 11,
                          ),
                        ),
                      SelectableText(
                        runtime['source_url']?.toString() ?? '',
                        style: const TextStyle(
                          color: MyAgentTokens.textMuted,
                          fontSize: 10,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        runtime['discovery_origin'] == 'runtime_extension'
                            ? 'Extension descriptor discovery only. Publisher trust and managed Runtime candidate admission are separate; this record cannot authorize installation.'
                            : runtime['source_verified'] == true &&
                                      runtime['acquisition_supported'] == true
                                ? 'Official upstream source. Download requires your consent. A completed download is not installed or active; managed installation is a separate step.'
                                : runtime['source_verified'] == true
                                    ? 'Official source identified. Its direct distribution adapter is not registered yet.'
                                    : 'Discovery only. This community source is not eligible for direct managed acquisition.',
                        style: const TextStyle(
                          color: MyAgentTokens.textSecondary,
                          fontSize: 10,
                        ),
                      ),
                      if (runtime['source_verified'] == true &&
                          runtime['acquisition_supported'] == true &&
                          runtime['discovery_origin'] != 'runtime_extension' &&
                          runtime['repository'] is String &&
                          widget.onAcquireOfficialRuntime != null)
                        Align(
                          alignment: Alignment.centerRight,
                          child: FilledButton.icon(
                            key: ValueKey(
                              'discovery-runtime-acquire-${runtime['runtime_id']}',
                            ),
                            onPressed: widget.acquiringOfficialRuntime
                                ? null
                                : () => widget.onAcquireOfficialRuntime!(
                                      runtime['repository'] as String,
                                    ),
                            icon: widget.acquiringOfficialRuntime
                                ? const SizedBox(
                                    width: 14,
                                    height: 14,
                                    child: CircularProgressIndicator(strokeWidth: 2),
                                  )
                                : const Icon(Icons.download, size: 16),
                            label: const Text('Download official runtime'),
                          ),
                        ),

                    ],
                  ),
                ),
              ),
            const SizedBox(height: 8),
          ] else if (!widget.searchingDiscovery && widget.error == null)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: Text(
                'No Runtime discovery results loaded. Search to query the configured discovery sources.',
                style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 11),
              ),
            ),
          const SizedBox(height: 12),
          if (compatibility != null)
            Padding(
              key: const ValueKey('discovery-runtime-compatibility-status'),
              padding: const EdgeInsets.only(bottom: 6),
              child: Text(
                'Compatibility recommendation: ' +
                    (compatibility['recommendation_status']?.toString() ??
                        compatibility['compatibility']?.toString() ??
                        'unknown').replaceAll('_', ' ').toUpperCase() +
                    ' · ' +
                    (compatibility['reason_code']?.toString() ?? 'REASON_NOT_REPORTED'),
                style: TextStyle(
                  color: compatibility['recommendation_status'] == 'compatible'
                      ? MyAgentTokens.success
                      : compatibility['recommendation_status'] == 'incompatible'
                          ? MyAgentTokens.danger
                          : MyAgentTokens.warning,
                  fontSize: 11,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          if (compatibility == null)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 12),
              child: Text(
                widget.task == null
                    ? 'Compatibility cannot be assessed because the model task is unknown. Upstream Runtime discovery is still available above.'
                    : 'Compatibility has not been checked yet. Choose Find compatible engines to inspect candidates for this model.',
                style: const TextStyle(color: MyAgentTokens.textSecondary),
              ),
            )
          else if (candidates.isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 12),
              child: Text(
                _appliedQuery.isNotEmpty
                    ? 'No compatibility candidate matches “${_searchController.text.trim()}”.'
                    : 'No compatible runtime candidate was returned for this model. Reason: ${compatibility['reason_code'] ?? 'Not reported'}.',
                style: const TextStyle(color: MyAgentTokens.warning),
              ),
            )
          else
            LayoutBuilder(
              builder: (context, constraints) {
                return GridView.builder(
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  gridDelegate:
                      const SliverGridDelegateWithMaxCrossAxisExtent(
                    maxCrossAxisExtent: 340,
                    mainAxisExtent: 260,
                    crossAxisSpacing: 10,
                    mainAxisSpacing: 10,
                  ),
                  itemCount: candidates.length,
                  itemBuilder: (context, index) =>
                      _candidateCard(candidates[index], index),
                );
              },
            ),
        ],
      ),
    );
  }
}
