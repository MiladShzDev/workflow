import 'package:flutter/material.dart';

import '../design_system/myagent_components.dart';
import '../design_system/myagent_tokens.dart';
import '../models/computer_use_tool_route_policy.dart';
import '../services/provider_definition_service.dart';

typedef ComputerUseProviderLoader =
    Future<List<Map<String, dynamic>>> Function();
typedef ComputerUseProviderUpdater = Future<Map<String, dynamic>> Function(
  String providerId,
  Map<String, dynamic> configuration,
);

class ComputerUseToolRouteScreen extends StatefulWidget {
  const ComputerUseToolRouteScreen({
    super.key,
    this.loadProviders,
    this.updateProvider,
  });

  /// Optional seams keep widget tests independent from the global HTTP client.
  /// Production defaults continue to use ProviderDefinitionService.
  final ComputerUseProviderLoader? loadProviders;
  final ComputerUseProviderUpdater? updateProvider;

  @override
  State<ComputerUseToolRouteScreen> createState() =>
      _ComputerUseToolRouteScreenState();
}

class _ComputerUseToolRouteScreenState
    extends State<ComputerUseToolRouteScreen> {
  List<Map<String, dynamic>> _providers = const [];
  String? _primaryId;
  String? _mediatorId;
  bool _mediatorEnabled = false;
  bool _loading = true;
  bool _saving = false;
  String? _error;

  List<Map<String, dynamic>> get _eligiblePrimaries => _providers
      .where(ComputerUseToolRoutePolicy.isEligiblePrimary)
      .toList(growable: false);

  List<Map<String, dynamic>> get _eligibleMediators => _providers
      .where(ComputerUseToolRoutePolicy.isEligibleMediator)
      .where((provider) => provider['id'] != _primaryId)
      .toList(growable: false);

  Map<String, dynamic>? get _primary {
    for (final provider in _providers) {
      if (provider['id'] == _primaryId) return provider;
    }
    return null;
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final providers = await (widget.loadProviders?.call() ??
          ProviderDefinitionService.list(includeDisabled: false));
      final enabled = providers
          .where((provider) => provider['enabled'] == true)
          .toList(growable: false);
      final eligiblePrimaries = enabled
          .where(ComputerUseToolRoutePolicy.isEligiblePrimary)
          .toList(growable: false);
      if (!mounted) return;
      setState(() {
        _providers = enabled;
        if (!eligiblePrimaries.any((item) => item['id'] == _primaryId)) {
          _primaryId = eligiblePrimaries.isEmpty
              ? null
              : eligiblePrimaries.first['id']?.toString();
        }
        _readPrimaryConfiguration();
        _loading = false;
        _error = null;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _providers = const [];
        _loading = false;
        _error = 'Provider configuration could not be loaded.';
      });
    }
  }

  void _readPrimaryConfiguration() {
    final rawConfiguration = _primary?['configuration'];
    final configuration = rawConfiguration is Map
        ? Map<String, dynamic>.from(rawConfiguration)
        : <String, dynamic>{};
    final raw = configuration['computer_use_mediator'];
    final selection = raw is Map ? raw : const <String, dynamic>{};
    _mediatorEnabled = selection['enabled'] == true;
    final configuredId = selection['provider_id']?.toString();
    _mediatorId = _eligibleMediators.any(
      (provider) => provider['id'] == configuredId,
    )
        ? configuredId
        : null;
  }

  void _selectPrimary(String? providerId) {
    if (providerId == null || _saving) return;
    setState(() {
      _primaryId = providerId;
      _readPrimaryConfiguration();
      _error = null;
    });
  }

  Future<void> _save() async {
    final primary = _primary;
    if (primary == null || _saving) return;
    final primaryId = primary['id']?.toString();
    if (primaryId == null || primaryId.isEmpty) return;

    Map<String, dynamic> mediatorConfiguration;
    if (_mediatorEnabled) {
      final matches = _eligibleMediators.where(
        (provider) => provider['id'] == _mediatorId,
      );
      if (matches.length != 1 || _mediatorId == primaryId) {
        setState(() {
          _error = 'Select one compatible, separate mediator Provider.';
        });
        return;
      }
      final modelId = ComputerUseToolRoutePolicy.exactModelId(matches.single);
      if (modelId == null) {
        setState(() {
          _error = 'The selected mediator has no unambiguous configured model.';
        });
        return;
      }
      mediatorConfiguration = {
        'enabled': true,
        'provider_id': _mediatorId,
        'model_id': modelId,
        'config_revision':
            'cu-i7-${DateTime.now().toUtc().microsecondsSinceEpoch}',
      };
    } else {
      final rawConfiguration = primary['configuration'];
      final configuration = rawConfiguration is Map
          ? Map<String, dynamic>.from(rawConfiguration)
          : <String, dynamic>{};
      final previous = configuration['computer_use_mediator'];
      final previousSelection = previous is Map
          ? Map<String, dynamic>.from(previous)
          : <String, dynamic>{};
      mediatorConfiguration = {
        'enabled': false,
        'provider_id': previousSelection['provider_id'],
        'model_id': previousSelection['model_id'],
        'config_revision':
            'cu-i7-${DateTime.now().toUtc().microsecondsSinceEpoch}',
      };
    }

    final rawConfiguration = primary['configuration'];
    final configuration = rawConfiguration is Map
        ? Map<String, dynamic>.from(rawConfiguration)
        : <String, dynamic>{};
    configuration['computer_use_mediator'] = mediatorConfiguration;

    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final updater = widget.updateProvider;
      if (updater == null) {
        await ProviderDefinitionService.update(
          primaryId,
          configuration: configuration,
        );
      } else {
        await updater(primaryId, configuration);
      }
      if (!mounted) return;
      await _load();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Computer Use route settings saved.')),
      );
    } catch (_) {
      if (mounted) {
        setState(() {
          _error = 'Settings could not be saved. The previous configuration remains in place.';
        });
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) => MyAgentBackdrop(
        child: Scaffold(
          backgroundColor: Colors.transparent,
          appBar: AppBar(
            title: const Text('Computer Use Tool Calling'),
            backgroundColor: Colors.transparent,
            elevation: 0,
          ),
          body: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: _loading
                  ? const Center(child: CircularProgressIndicator())
                  : ListView(
                      padding: const EdgeInsets.all(24),
                      children: [
                        _panel(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Icon(
                                Icons.route_rounded,
                                color: MyAgentTokens.primary,
                                size: 30,
                              ),
                              const SizedBox(height: 12),
                              const Text(
                                'Explicit compatibility routing',
                                style: TextStyle(
                                  fontSize: 18,
                                  fontWeight: FontWeight.w800,
                                ),
                              ),
                              const SizedBox(height: 8),
                              const Text(
                                'The selected primary model remains the conversation owner. A mediator is a separate, optional support model and can propose only one registered Tool intent; it cannot approve or execute Actions.',
                                style: TextStyle(
                                  color: MyAgentTokens.textSecondary,
                                  height: 1.45,
                                ),
                              ),
                              const SizedBox(height: 14),
                              const _RoutePolicyDisclosure(),
                            ],
                          ),
                        ),
                        const SizedBox(height: 16),
                        _panel(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text(
                                'Primary Provider',
                                style: TextStyle(fontWeight: FontWeight.w700),
                              ),
                              const SizedBox(height: 8),
                              if (_eligiblePrimaries.isEmpty)
                                const Text(
                                  'Computer Use is unavailable: no enabled API or Ollama Provider has a reviewed Tool protocol, text capability and one exact configured model.',
                                  style: TextStyle(
                                    color: MyAgentTokens.danger,
                                    height: 1.4,
                                  ),
                                )
                              else
                                DropdownButtonFormField<String>(
                                  key: const ValueKey<String>('computer-use-primary-provider'),
                                  initialValue: _primaryId,
                                  isExpanded: true,
                                  decoration: const InputDecoration(
                                    border: OutlineInputBorder(),
                                  ),
                                  items: [
                                    for (final provider in _eligiblePrimaries)
                                      DropdownMenuItem(
                                        value: provider['id'].toString(),
                                        child: Text(
                                          ComputerUseToolRoutePolicy.displayName(
                                            provider,
                                          ),
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                      ),
                                  ],
                                  onChanged: _saving ? null : _selectPrimary,
                                ),
                              if (_primary != null) ...[
                                const SizedBox(height: 6),
                                Text(
                                  'Model: ${ComputerUseToolRoutePolicy.exactModelId(_primary!) ?? 'Unavailable'}',
                                  style: const TextStyle(
                                    color: MyAgentTokens.textSecondary,
                                    fontSize: 12,
                                  ),
                                ),
                              ],
                            ],
                          ),
                        ),
                        const SizedBox(height: 16),
                        _panel(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Material(
                                type: MaterialType.transparency,
                                child: SwitchListTile(
                                  key: const ValueKey<String>(
                                    'computer-use-mediator-opt-in',
                                  ),
                                  contentPadding: EdgeInsets.zero,
                                  title: const Text(
                                    'Enable optional Mediator',
                                    style: TextStyle(fontWeight: FontWeight.w700),
                                  ),
                                  subtitle: const Text(
                                    'Off by default. Enabled only for the exact primary Provider selected above.',
                                  ),
                                  value: _mediatorEnabled,
                                  onChanged: _saving ||
                                          _primary == null ||
                                          (!_mediatorEnabled && _eligibleMediators.isEmpty)
                                      ? null
                                      : (value) => setState(() {
                                            _mediatorEnabled = value;
                                            _error = null;
                                          }),
                                ),
                              ),
                              if (_mediatorEnabled) ...[
                                const SizedBox(height: 10),
                                const Text(
                                  'Mediator Provider / Model',
                                  style: TextStyle(fontWeight: FontWeight.w700),
                                ),
                                const SizedBox(height: 8),
                                if (_eligibleMediators.isEmpty)
                                  const Text(
                                    'No compatible separate mediator is available. Enable an API Provider using OpenAI Chat Completions, Anthropic Messages or Gemini GenerateContent, or a Local Ollama Provider with one configured model.',
                                    style: TextStyle(
                                      color: MyAgentTokens.danger,
                                      height: 1.4,
                                    ),
                                  )
                                else
                                  DropdownButtonFormField<String>(
                                    key: const ValueKey<String>('computer-use-mediator-provider'),
                                    initialValue: _mediatorId,
                                    isExpanded: true,
                                    decoration: const InputDecoration(
                                      border: OutlineInputBorder(),
                                    ),
                                    items: [
                                      for (final provider in _eligibleMediators)
                                        DropdownMenuItem(
                                          value: provider['id'].toString(),
                                          child: Text(
                                            '${ComputerUseToolRoutePolicy.displayName(provider)} · ${ComputerUseToolRoutePolicy.exactModelId(provider)}',
                                            overflow: TextOverflow.ellipsis,
                                          ),
                                        ),
                                    ],
                                    onChanged: _saving
                                        ? null
                                        : (value) => setState(() {
                                              _mediatorId = value;
                                              _error = null;
                                            }),
                                  ),
                              ],
                              const SizedBox(height: 10),
                              const Text(
                                'Backend revalidates Provider identity, exact model, protocol, credentials and Session fingerprint at use time. A configuration shown here is not proof that the current Session can invoke it.',
                                style: TextStyle(
                                  color: MyAgentTokens.textSecondary,
                                  fontSize: 12,
                                  height: 1.4,
                                ),
                              ),
                            ],
                          ),
                        ),
                        if (_error != null) ...[
                          const SizedBox(height: 12),
                          Text(
                            _error!,
                            style: const TextStyle(color: MyAgentTokens.danger),
                          ),
                        ],
                        const SizedBox(height: 18),
                        Align(
                          alignment: Alignment.centerRight,
                          child: FilledButton.icon(
                            key: const ValueKey<String>(
                              'computer-use-mediator-save',
                            ),
                            onPressed: _saving || _primary == null
                                ? null
                                : _save,
                            icon: _saving
                                ? const SizedBox(
                                    width: 16,
                                    height: 16,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                    ),
                                  )
                                : const Icon(Icons.save_rounded),
                            label: Text(_saving ? 'Saving…' : 'Save settings'),
                          ),
                        ),
                      ],
                    ),
            ),
          ),
        ),
      );

  Widget _panel({required Widget child}) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: MyAgentTokens.surface,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: MyAgentTokens.glassBorder),
        ),
        child: child,
      );
}

class _RoutePolicyDisclosure extends StatelessWidget {
  const _RoutePolicyDisclosure();

  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(13),
        decoration: BoxDecoration(
          color: MyAgentTokens.surfaceRaised,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: MyAgentTokens.glassBorder),
        ),
        child: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Backend route precedence', style: TextStyle(fontWeight: FontWeight.w700)),
            SizedBox(height: 6),
            Text('Native Tool Calling → explicitly configured Structured Output → explicitly enabled Mediator → fail closed.'),
            SizedBox(height: 8),
            Text(
              'The active route is not inferred from these settings. Desktop needs a Backend-confirmed, Request-bound route diagnostic before it can label an individual interaction as Native, Structured Output or Mediator.',
              style: TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 12,
                height: 1.4,
              ),
            ),
          ],
        ),
      );
}
