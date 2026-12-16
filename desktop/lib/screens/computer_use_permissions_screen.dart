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
  bool _automationRequesting = false;
  bool _screenRecordingRequesting = false;
  bool? _screenRecordingTrusted;
  String? _automationStatus;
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
      final screenRecordingTrusted =
          await MacOSAccessibilityPermissionService.isScreenRecordingTrusted();
      if (!mounted) return;
      setState(() {
        _trusted = trusted;
        _screenRecordingTrusted = screenRecordingTrusted;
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

  Future<void> _requestScreenRecordingAccess() async {
    if (_screenRecordingRequesting) return;
    setState(() {
      _screenRecordingRequesting = true;
      _error = null;
    });
    try {
      final trusted =
          await MacOSAccessibilityPermissionService.requestScreenRecordingAccess();
      if (!mounted) return;
      setState(() {
        _screenRecordingTrusted = trusted;
        _message = trusted
            ? 'Screen Recording access is granted to the MyAgent Runner process. Per-Operation visual consent is still required.'
            : 'macOS was asked to show its Screen Recording permission flow. Complete the system step, then select Refresh status.';
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _screenRecordingRequesting = false);
    }
  }

  Future<void> _requestAutomationAccess() async {
    if (_automationRequesting) return;
    setState(() {
      _automationRequesting = true;
      _error = null;
      _automationStatus = null;
    });
    try {
      final status =
          await MacOSAccessibilityPermissionService.requestAutomationAccess();
      if (!mounted) return;
      setState(() => _automationStatus = status);
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _automationRequesting = false);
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
        body: SingleChildScrollView(
          child: Center(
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
                      const Divider(height: 30),
                      const Text(
                        'macOS Screen Recording',
                        style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'This OS permission is checked in the MyAgent Runner process. It does not authorize a screenshot by itself: explicit consent for the exact ComputerUseOperation is also required. Visual evidence remains local and is not sent to Providers.',
                        style: TextStyle(color: MyAgentTokens.textSecondary, height: 1.45),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Icon(
                            _screenRecordingTrusted == true
                                ? Icons.check_circle
                                : Icons.info_outline,
                            color: _screenRecordingTrusted == true
                                ? Colors.green
                                : MyAgentTokens.textSecondary,
                          ),
                          const SizedBox(width: 9),
                          Expanded(
                            child: Text(
                              _screenRecordingTrusted == true
                                  ? 'Granted to MyAgent Runner'
                                  : 'Not granted',
                              style: const TextStyle(fontWeight: FontWeight.w600),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 14),
                      FilledButton.icon(
                        onPressed: _screenRecordingRequesting || _loading
                            ? null
                            : _requestScreenRecordingAccess,
                        icon: _screenRecordingRequesting
                            ? const SizedBox(
                                width: 16,
                                height: 16,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Icon(Icons.screen_share_rounded),
                        label: Text(
                          _screenRecordingRequesting
                              ? 'Requesting…'
                              : 'Request Screen Recording access',
                        ),
                      ),
                      const Divider(height: 30),
                      const Text(
                        'macOS Automation',
                        style: TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'When you select the button, MyAgent sends one read-only Apple Event to System Events to read its application name. macOS may show its native Automation consent prompt. No click, keystroke, or other application change is performed.',
                        style: TextStyle(
                          color: MyAgentTokens.textSecondary,
                          height: 1.45,
                        ),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        switch (_automationStatus) {
                          'authorized' => 'Automation access confirmed: System Events responded.',
                          'denied' => 'Automation access was denied by macOS. Review Privacy & Security → Automation.',
                          'unavailable' => 'System Events is unavailable. No permission result was established.',
                          'error' => 'The read-only Automation check failed. No permission result was established.',
                          _ => 'Automation status has not been checked.',
                        },
                        style: const TextStyle(
                          color: MyAgentTokens.textSecondary,
                          height: 1.4,
                        ),
                      ),
                      const SizedBox(height: 14),
                      FilledButton.icon(
                        onPressed: _automationRequesting || _loading
                            ? null
                            : _requestAutomationAccess,
                        icon: _automationRequesting
                            ? const SizedBox(
                                width: 16,
                                height: 16,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Icon(Icons.security_rounded),
                        label: Text(
                          _automationRequesting
                              ? 'Checking…'
                              : 'Request Automation access',
                        ),
                      ),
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
        ),
      );
}
