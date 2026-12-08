import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';

/// Always-visible view of installed managed runtimes and their activation gate.
///
/// Inventory alone is not activation authorization. A Runtime is activatable
/// only when the Backend reports that exact (runtime_id, version) pair in its
/// trusted activation profile.
class ManagedRuntimeActivationPanel extends StatelessWidget {
  const ManagedRuntimeActivationPanel({
    super.key,
    required this.installedRuntimes,
    required this.activationStatus,
    required this.busy,
    required this.onActivate,
    required this.onRollback,
    this.error,
    this.message,
  });

  final List<Map<String, dynamic>> installedRuntimes;
  final Map<String, dynamic>? activationStatus;
  final bool busy;
  final String? error;
  final String? message;
  final ValueChanged<Map<String, dynamic>> onActivate;
  final VoidCallback onRollback;

  bool _isInActivationProfile(Map<String, dynamic> runtime) {
    final supported = activationStatus?['installed_runtimes'];
    if (supported is! List) return false;
    return supported.whereType<Map>().any(
      (item) =>
          item['runtime_id'] == runtime['runtime_id'] &&
          item['version'] == runtime['version'],
    );
  }

  bool _isActive(Map<String, dynamic> runtime) {
    final active = activationStatus?['active_runtime'];
    return active is Map &&
        active['runtime_id'] == runtime['runtime_id'] &&
        active['version'] == runtime['version'];
  }

  @override
  Widget build(BuildContext context) {
    final statusAvailable = activationStatus != null;
    final active = activationStatus?['active_runtime'];
    return Card(
      key: const ValueKey('runtime-activation-panel'),
      color: MyAgentTokens.surface,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Managed Runtime Activation',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 6),
            Text(
              !statusAvailable
                  ? 'Activation status is unavailable. Installed runtimes are shown below, but activation remains disabled until the Backend has a trusted Runtime Activation controller and successful startup recovery.'
                  : active is Map
                  ? 'Active: ${active['runtime_id']} · ${active['version']}'
                  : 'No managed runtime is active.',
              style: const TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 12,
              ),
            ),
            if (error != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(
                  error!,
                  style: const TextStyle(
                    color: MyAgentTokens.danger,
                    fontSize: 12,
                  ),
                ),
              ),
            if (message != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(
                  message!,
                  style: const TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 12,
                  ),
                ),
              ),
            if (installedRuntimes.isEmpty)
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text(
                  'No installed managed runtimes were found.',
                  style: TextStyle(
                    color: MyAgentTokens.textSecondary,
                    fontSize: 12,
                  ),
                ),
              ),
            for (final runtime in installedRuntimes)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            '${runtime['runtime_id']} · ${runtime['version']}',
                          ),
                        ),
                        OutlinedButton(
                          onPressed: !busy &&
                                  statusAvailable &&
                                  _isInActivationProfile(runtime) &&
                                  !_isActive(runtime)
                              ? () => onActivate(runtime)
                              : null,
                          child: Text(_isActive(runtime) ? 'Active' : 'Activate'),
                        ),
                      ],
                    ),
                    if (!statusAvailable)
                      const Padding(
                        padding: EdgeInsets.only(top: 2),
                        child: Text(
                          'Unavailable: trusted activation configuration or startup recovery is not ready.',
                          style: TextStyle(
                            color: MyAgentTokens.textSecondary,
                            fontSize: 11,
                          ),
                        ),
                      )
                    else if (!_isInActivationProfile(runtime) && !_isActive(runtime))
                      const Padding(
                        padding: EdgeInsets.only(top: 2),
                        child: Text(
                          'This Runtime is outside the current activation profile and cannot be activated by it.',
                          style: TextStyle(
                            color: MyAgentTokens.textSecondary,
                            fontSize: 11,
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            if (activationStatus?['rollback_available'] == true)
              Align(
                alignment: Alignment.centerRight,
                child: OutlinedButton(
                  onPressed: busy ? null : onRollback,
                  child: const Text('Roll back'),
                ),
              ),
            if (busy) const LinearProgressIndicator(),
          ],
        ),
      ),
    );
  }
}
