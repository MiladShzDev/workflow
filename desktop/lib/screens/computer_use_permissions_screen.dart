import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';
import '../services/macos_accessibility_permission_service.dart';

class ComputerUsePermissionsScreen extends StatefulWidget {
  const ComputerUsePermissionsScreen({super.key});

  @override
  State<ComputerUsePermissionsScreen> createState() =>
      _ComputerUsePermissionsScreenState();
}

class _ComputerUsePermissionsScreenState
    extends State<ComputerUsePermissionsScreen> {
  bool _loading = true;
  bool _requesting = false;
  bool? _trusted;
  String? _message;
  String? _error;

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  Future<void> _refresh() async {
    if (_loading == false && _requesting) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final trusted =
          await MacOSAccessibilityPermissionService.isTrusted();
      if (!mounted) return;
      setState(() {
        _trusted = trusted;
        _loading = false;
        _message = trusted
            ? 'Accessibility access is currently granted to MyAgent.'
            : 'Accessibility access is not currently granted to MyAgent.';
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.toString();
      });
    }
  }

  Future<void> _requestAccess() async {
    if (_requesting) return;
    setState(() {
      _requesting = true;
      _error = null;
      _message = null;
    });
    try {
      final trusted =
          await MacOSAccessibilityPermissionService.requestAccess();
      if (!mounted) return;
      setState(() {
        _trusted = trusted;
        _message = trusted
            ? 'Accessibility access is granted.'
            : 'macOS was asked to show its Accessibility permission prompt. Complete the system step, then select Refresh status.';
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _requesting = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        backgroundColor: MyAgentTokens.background,
        appBar: AppBar(
          title: const Text('Computer Use Permissions'),
          backgroundColor: Colors.transparent,
          elevation: 0,
        ),
        body: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 620),
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Container(
                width: double.infinity,
                padding: const EdgeInsets.all(22),
                decoration: BoxDecoration(
                  color: MyAgentTokens.surface,
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(color: MyAgentTokens.glassBorder),
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(
                      Icons.accessibility_new_rounded,
                      size: 34,
                      color: Color(0xFFB39DDB),
                    ),
                    const SizedBox(height: 14),
                    const Text(
                      'macOS Accessibility',
                      style: TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'MyAgent can ask macOS to display its native Accessibility permission prompt. macOS controls the final decision; this action does not grant permission automatically.',
                      style: TextStyle(
                        color: MyAgentTokens.textSecondary,
                        height: 1.45,
                      ),
                    ),
                    const SizedBox(height: 18),
                    if (_loading)
                      const LinearProgressIndicator()
                    else
                      Row(
                        children: [
                          Icon(
                            _trusted == true
                                ? Icons.check_circle
                                : Icons.info_outline,
                            color: _trusted == true
                                ? Colors.green
                                : MyAgentTokens.textSecondary,
                          ),
                          const SizedBox(width: 9),
                          Expanded(
                            child: Text(
                              _trusted == true
                                  ? 'Granted'
                                  : 'Not granted',
                              style: const TextStyle(
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ],
                      ),
                    if (_message != null) ...[
                      const SizedBox(height: 12),
                      Text(
                        _message!,
                        style: const TextStyle(
                          color: MyAgentTokens.textSecondary,
                          height: 1.4,
                        ),
                      ),
                    ],
                    if (_error != null) ...[
                      const SizedBox(height: 12),
                      Text(
                        _error!,
                        style: const TextStyle(color: MyAgentTokens.danger),
                      ),
                    ],
                    const SizedBox(height: 20),
                    Wrap(
                      spacing: 10,
                      runSpacing: 10,
                      children: [
                        FilledButton.icon(
                          onPressed:
                              _requesting || _loading ? null : _requestAccess,
                          icon: _requesting
                              ? const SizedBox(
                                  width: 16,
                                  height: 16,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                  ),
                                )
                              : const Icon(Icons.lock_open_rounded),
                          label: Text(
                            _requesting ? 'Requesting…' : 'Request access',
                          ),
                        ),
                        OutlinedButton.icon(
                          onPressed: _loading || _requesting ? null : _refresh,
                          icon: const Icon(Icons.refresh_rounded),
                          label: const Text('Refresh status'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      );
}
