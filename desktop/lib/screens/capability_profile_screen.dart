import 'package:flutter/material.dart';

import '../design_system/myagent_components.dart';
import '../services/capability_profile_service.dart';

class CapabilityProfileScreen extends StatefulWidget {
  final String providerId;
  final String providerName;

  const CapabilityProfileScreen({
    super.key,
    required this.providerId,
    required this.providerName,
  });

  @override
  State<CapabilityProfileScreen> createState() => _CapabilityProfileScreenState();
}

class _CapabilityProfileScreenState extends State<CapabilityProfileScreen> {
  Map<String, dynamic>? profile;
  String? error;
  bool loading = true;
  bool saving = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final loaded = await CapabilityProfileService.get(widget.providerId);
      if (!mounted) return;
      setState(() {
        profile = loaded;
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

  List<String> _capabilities() {
    final values = profile?['capabilities'];
    if (values is! List) return const [];
    return values.whereType<String>().toList();
  }

  bool get _automaticUpdates => profile?['automatic_updates'] == true;
  bool get _hasManualOverride => profile?['manual_capabilities'] != null;
  bool get _codeOwned => profile?['code_owned'] == true;

  Map<String, Set<String>> _evidenceSources() {
    final raw = profile?['evidence'];
    if (raw is! List) return const {};
    final result = <String, Set<String>>{};
    for (final item in raw) {
      if (item is! Map) continue;
      final capability = item['capability'];
      final source = item['source'];
      if (capability is! String || source is! String) continue;
      result.putIfAbsent(capability, () => <String>{}).add(source);
    }
    return result;
  }

  String _capabilitySource(String capability) {
    if (_codeOwned) return 'code-owned';
    final sources = _evidenceSources()[capability] ?? const <String>{};
    final declared = sources.contains('metadata');
    final verified = sources.any((source) => source != 'metadata');
    if (declared && verified) return 'declared + verified';
    if (verified) return 'verified';
    if (declared) return 'declared';
    return 'manual';
  }

  Future<void> _probeCapability(String capability) async {
    setState(() {
      saving = true;
      error = null;
    });
    final requestId = 'capability-probe-${DateTime.now().microsecondsSinceEpoch}';
    try {
      final updated = await CapabilityProfileService.probe(
        widget.providerId,
        capability: capability,
        requestId: requestId,
      );
      if (!mounted) return;
      setState(() {
        profile = updated;
        saving = false;
      });
      final probe = updated['probe'];
      if (probe is Map && probe['verified'] == true) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('$capability verified by runtime probe.')),
        );
      }
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        saving = false;
        error = exception.toString();
      });
    }
  }

  Future<void> _editCapabilities() async {
    final controller = TextEditingController(text: _capabilities().join(', '));
    final result = await showDialog<List<String>>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Edit capabilities'),
        content: SizedBox(
          width: 520,
          child: TextField(
            controller: controller,
            autofocus: true,
            maxLines: 4,
            decoration: const InputDecoration(
              labelText: 'Capabilities',
              hintText: 'text-generation, reasoning, coding',
              helperText: 'Comma-separated. This is a manual override, not evidence.',
              border: OutlineInputBorder(),
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              final values = controller.text
                  .split(',')
                  .map((value) => value.trim())
                  .where((value) => value.isNotEmpty)
                  .toSet()
                  .toList();
              Navigator.pop(dialogContext, values);
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (!mounted || result == null) return;
    await _save(capabilities: result);
  }

  Future<void> _save({
    List<String>? capabilities,
    bool? automaticUpdates,
  }) async {
    setState(() => saving = true);
    try {
      final updated = await CapabilityProfileService.update(
        widget.providerId,
        capabilities: capabilities,
        automaticUpdates: automaticUpdates,
      );
      if (!mounted) return;
      setState(() {
        profile = updated;
        saving = false;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        saving = false;
        error = exception.toString();
      });
    }
  }

  Future<void> _refreshMetadata() async {
    setState(() => saving = true);
    try {
      final updated = await CapabilityProfileService.refresh(widget.providerId);
      if (!mounted) return;
      setState(() {
        profile = updated;
        saving = false;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        saving = false;
        error = exception.toString();
      });
    }
  }

  Future<void> _resetManual() async {
    setState(() => saving = true);
    try {
      final updated =
          await CapabilityProfileService.resetManual(widget.providerId);
      if (!mounted) return;
      setState(() {
        profile = updated;
        saving = false;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        saving = false;
        error = exception.toString();
      });
    }
  }

  Widget _metric(String label, String value) {
    return Expanded(
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label, style: const TextStyle(color: Colors.white54)),
              const SizedBox(height: 6),
              Text(
                value,
                style: const TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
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
    return MyAgentBackdrop(child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        title: Text('${widget.providerName} — Capability Profile'),
        leading: IconButton(
          tooltip: 'Back',
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.maybePop(context),
        ),
        actions: [
          IconButton(
            tooltip: 'Refresh metadata',
            onPressed: loading || saving || _codeOwned ? null : _refreshMetadata,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : error != null && profile == null
              ? Center(child: Text(error!))
              : _buildProfile(),
    ));
  }

  Widget _buildProfile() {
    final profileData = profile ?? const <String, dynamic>{};
    final evidenceCount = profileData['evidence_count']?.toString() ?? '0';
    final reliability = profileData['reliability'] is num
        ? (profileData['reliability'] as num).toStringAsFixed(2)
        : '—';
    final latency = profileData['latency_p50_ms'] is num
        ? '${(profileData['latency_p50_ms'] as num).toStringAsFixed(0)} ms'
        : '—';
    final context = profileData['context_capacity']?.toString() ?? '—';
    final modalities = profileData['modalities'];
    final confidence = profileData['specialization_confidence'];

    return ListView(
      padding: const EdgeInsets.all(24),
      children: [
        if (error != null)
          Card(
            child: ListTile(
              leading: const Icon(Icons.error_outline),
              title: const Text('Profile update error'),
              subtitle: Text(error!),
            ),
          ),
        Row(
          children: [
            _metric('Evidence', evidenceCount),
            const SizedBox(width: 12),
            _metric('Reliability', reliability),
            const SizedBox(width: 12),
            _metric('P50 latency', latency),
            const SizedBox(width: 12),
            _metric('Context', context),
          ],
        ),
        const SizedBox(height: 20),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Expanded(
                      child: Text(
                        'Capabilities',
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                    if (_codeOwned)
                      const Chip(
                        avatar: Icon(Icons.lock_outline, size: 16),
                        label: Text('Code-owned profile'),
                      )
                    else if (_hasManualOverride)
                      const Chip(
                        avatar: Icon(Icons.edit, size: 16),
                        label: Text('Manual override'),
                      ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  _codeOwned
                      ? 'This cloud Provider profile is fixed in MYAGENT source. Runtime evidence is shown separately and cannot change its declared specialities.'
                      : 'Service declarations are metadata; runtime evidence is shown separately in each capability chip.',
                  style: const TextStyle(color: Colors.white54),
                ),
                const SizedBox(height: 12),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final capability in _capabilities())
                      Chip(
                        label: Text(
                          '$capability • ${confidence is Map && confidence[capability] is num ? (confidence[capability] as num).toStringAsFixed(2) : '—'} • ${_capabilitySource(capability)}',
                        ),
                      ),
                    if (_capabilities().isEmpty)
                      const Text(
                        'No capabilities are currently established.',
                        style: TextStyle(color: Colors.white54),
                      ),
                  ],
                ),
                if (_capabilities().contains('text-generation')) ...[
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: saving
                        ? null
                        : () => _probeCapability('text-generation'),
                    icon: const Icon(Icons.science_outlined),
                    label: const Text('Run text-generation probe'),
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    'The probe sends a deterministic verification prompt through the real provider runtime.',
                    style: TextStyle(color: Colors.white54),
                  ),
                ],
                const SizedBox(height: 16),
                Row(
                  children: [
                    FilledButton.icon(
                      onPressed: saving || _codeOwned ? null : _editCapabilities,
                      icon: const Icon(Icons.edit),
                      label: const Text('Edit manually'),
                    ),
                    const SizedBox(width: 10),
                    OutlinedButton.icon(
                      onPressed: saving || _codeOwned || !_hasManualOverride
                          ? null
                          : _resetManual,
                      icon: const Icon(Icons.restore),
                      label: const Text('Use automatic profile'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        Card(
          child: SwitchListTile(
            title: const Text('Automatic updates'),
            subtitle: Text(
              _codeOwned
                  ? 'Disabled: this cloud Provider profile is maintained in MYAGENT source.'
                  : 'Keep metadata-derived capabilities synchronized when the provider definition changes.',
            ),
            value: _automaticUpdates,
            onChanged: saving || _codeOwned
                ? null
                : (value) => _save(automaticUpdates: value),
          ),
        ),
        const SizedBox(height: 16),
        Card(
          child: ListTile(
            title: const Text('Modalities'),
            subtitle: Text(
              modalities is List && modalities.isNotEmpty
                  ? modalities.join(', ')
                  : 'None observed',
            ),
          ),
        ),
      ],
    );
  }
}
