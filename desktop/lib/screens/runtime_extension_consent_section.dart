import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

import '../services/native_inference_service.dart';

class RuntimeExtensionConsentSection extends StatefulWidget {
  const RuntimeExtensionConsentSection({super.key});

  @override
  State<RuntimeExtensionConsentSection> createState() =>
      _RuntimeExtensionConsentSectionState();
}

class _RuntimeExtensionConsentSectionState
    extends State<RuntimeExtensionConsentSection> {
  static const int _maxArchiveBytes = 65 * 1024 * 1024;

  Map<String, dynamic>? _status;
  Map<String, dynamic>? _review;
  List<Map<String, dynamic>> _grants = const [];
  final Set<String> _selectedCapabilities = <String>{};
  bool _acknowledgedIdentity = false;
  bool _loadingStatus = true;
  bool _reviewing = false;
  bool _deciding = false;
  String? _error;
  String? _message;

  @override
  void initState() {
    super.initState();
    _refreshStatus();
  }

  Future<void> _refreshStatus() async {
    try {
      final status = await NativeInferenceService.getRuntimeExtensionConsentStatus();
      final grants = status['state_store_available'] == true
          ? await NativeInferenceService.getRuntimeExtensionGrants()
          : const <Map<String, dynamic>>[];
      if (!mounted) return;
      setState(() {
        _status = status;
        _grants = grants;
        _loadingStatus = false;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _loadingStatus = false;
        _error = exception.toString();
      });
    }
  }

  Future<void> _choosePackage() async {
    final selected = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: const ['zip'],
    );
    if (!mounted || selected == null) return;
    final path = selected.path;
    if (path == null || path.isEmpty) {
      setState(() => _error = 'The selected package path is unavailable.');
      return;
    }
    setState(() {
      _reviewing = true;
      _review = null;
      _selectedCapabilities.clear();
      _acknowledgedIdentity = false;
      _error = null;
      _message = null;
    });
    try {
      final file = File(path);
      final length = await file.length();
      if (length < 1 || length > _maxArchiveBytes) {
        throw const FormatException('The signed Extension package exceeds the size limit.');
      }
      final bytes = await file.readAsBytes();
      final review = await NativeInferenceService.reviewRuntimeExtensionPackage(
        archiveBytes: bytes,
      );
      if (!mounted) return;
      setState(() => _review = review);
    } catch (exception) {
      if (mounted) setState(() => _error = exception.toString());
    } finally {
      if (mounted) setState(() => _reviewing = false);
    }
  }

  Future<void> _decide(String action) async {
    final review = _review;
    final reviewId = review?['review_id'];
    if (reviewId is! String || _deciding || !_acknowledgedIdentity) return;
    if (action == 'approve' && _selectedCapabilities.isEmpty) return;
    setState(() {
      _deciding = true;
      _error = null;
      _message = null;
    });
    try {
      final result = await NativeInferenceService.decideRuntimeExtensionConsent(
        reviewId: reviewId,
        action: action,
        capabilities: action == 'approve'
            ? (_selectedCapabilities.toList()..sort())
            : const <String>[],
        acknowledgedIdentity: _acknowledgedIdentity,
      );
      if (!mounted) return;
      setState(() {
        _review = null;
        _selectedCapabilities.clear();
        _acknowledgedIdentity = false;
        _message = result['status'] == 'approved'
            ? 'The selected capability grant was durably recorded. No Extension was installed, activated, or executed.'
            : 'The Extension was declined. No capability was granted.';
      });
      if (action == 'approve') {
        try {
          final grants = await NativeInferenceService.getRuntimeExtensionGrants();
          if (mounted) setState(() => _grants = grants);
        } catch (exception) {
          if (mounted) setState(() => _error = exception.toString());
        }
      }
    } catch (exception) {
      if (mounted) setState(() => _error = exception.toString());
    } finally {
      if (mounted) setState(() => _deciding = false);
    }
  }

  Future<void> _revokeCapability(
    Map<String, dynamic> grant,
    String capability,
  ) async {
    if (_deciding) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Revoke Extension capability?'),
        content: Text(
          'Permanently revoke $capability for ${grant['extension_id']} version ${grant['version']} and this exact module digest? A new package identity will require a new review; an already-running guest invocation is not forcibly terminated.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Revoke capability'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() {
      _deciding = true;
      _error = null;
      _message = null;
    });
    try {
      await NativeInferenceService.revokeRuntimeExtensionCapability(
        grant: grant,
        capability: capability,
      );
      final grants = await NativeInferenceService.getRuntimeExtensionGrants();
      if (!mounted) return;
      setState(() {
        _grants = grants;
        _message = 'The capability revocation was durably recorded. An already-running guest invocation is not forcibly terminated.';
      });
    } catch (exception) {
      if (mounted) setState(() => _error = exception.toString());
    } finally {
      if (mounted) setState(() => _deciding = false);
    }
  }

  String _capabilityDescription(String capability) => switch (capability) {
    'inference.custom_protocol' =>
      'Allow this signed Extension to provide a custom inference protocol after a separate Runtime binding is established.',
    'inference.model_adapter' =>
      'Allow this signed Extension to declare model formats and tasks for a future managed model-adapter binding. This grant does not run the model or activate the Runtime.',
    'source.metadata_read' =>
      'Not grantable by this release: the corresponding host capability API is not implemented.',
    'installer.plan_contribute' =>
      'Not grantable by this release: the corresponding host capability API is not implemented.',
    _ => 'Not grantable by this release.',
  };

  @override
  Widget build(BuildContext context) {
    final configured = _status?['consent_enabled'] == true;
    final review = _review;
    final requested = review?['requested_capabilities'] is List
        ? (review!['requested_capabilities'] as List).whereType<String>().toList()
        : const <String>[];
    final grantable = review?['grantable_capabilities'] is List
        ? (review!['grantable_capabilities'] as List).whereType<String>().toSet()
        : const <String>{};

    return Card(
      key: const ValueKey('runtime-extension-consent-section'),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Signed Runtime Extensions',
              style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
            ),
            const SizedBox(height: 6),
            const Text(
              'Review a signed Extension package and grant only explicitly selected capabilities. Trust roots come from the signed application release; package approval never installs, binds, activates, or executes the Extension.',
              style: TextStyle(fontSize: 12),
            ),
            const SizedBox(height: 8),
            if (_loadingStatus)
              const LinearProgressIndicator()
            else if (configured)
              Text(
                'Release trust configured · ${_status?['trust_domain'] ?? 'verified'}',
                style: const TextStyle(fontSize: 12, color: Colors.green),
              )
            else
              const Text(
                'Release Extension trust is unavailable. Approval is disabled until a reviewed trust configuration is included in the application release.',
                style: TextStyle(fontSize: 12, color: Colors.orange),
              ),
            const SizedBox(height: 10),
            OutlinedButton.icon(
              onPressed: configured && !_reviewing && !_deciding ? _choosePackage : null,
              icon: _reviewing
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.folder_open),
              label: Text(_reviewing ? 'Verifying package…' : 'Review signed Extension ZIP'),
            ),
            if (_grants.isNotEmpty) ...[
              const Divider(height: 24),
              const Text(
                'Current capability grants',
                style: TextStyle(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 6),
              for (final grant in _grants) ...[
                ListTile(
                  dense: true,
                  contentPadding: EdgeInsets.zero,
                  title: Text('${grant['extension_id']} · ${grant['version']}'),
                  subtitle: Text(
                    'Publisher: ${grant['publisher_id']} · Key: ${grant['signing_key_id']}',
                  ),
                ),
                SelectableText(
                  'Module SHA-256: ${grant['module_sha256']}',
                  style: const TextStyle(fontSize: 10),
                ),
                for (final capability in (grant['capabilities'] as List).whereType<String>())
                  Align(
                    alignment: Alignment.centerLeft,
                    child: OutlinedButton(
                      onPressed: _deciding
                          ? null
                          : () => _revokeCapability(grant, capability),
                      child: Text('Revoke $capability'),
                    ),
                  ),
              ],
            ],
            if (review != null) ...[
              const Divider(height: 24),
              Text(
                '${review['extension_id']} · ${review['version']}',
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              Text('Publisher: ${review['publisher_id']}'),
              Text('Signing key: ${review['signing_key_id']}'),
              Text('ABI: ${review['abi']} · Module: ${review['module_size_bytes']} bytes'),
              if (review['model_adapter'] is Map) ...[
                const SizedBox(height: 6),
                Text(
                  'Model adapter: ${(review['model_adapter'] as Map)['abi']}',
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
                Text(
                  'Formats: ${((review['model_adapter'] as Map)['supported_formats'] as List).join(', ')}',
                ),
                Text(
                  'Tasks: ${((review['model_adapter'] as Map)['supported_tasks'] as List).join(', ')}',
                ),
              ],
              const SizedBox(height: 4),
              SelectableText(
                'Module SHA-256: ${review['module_sha256']}',
                style: const TextStyle(fontSize: 11),
              ),
              const SizedBox(height: 12),
              const Text(
                'Requested capabilities',
                style: TextStyle(fontWeight: FontWeight.w600),
              ),
              for (final capability in requested)
                if (grantable.contains(capability))
                  CheckboxListTile(
                    dense: true,
                    contentPadding: EdgeInsets.zero,
                    value: _selectedCapabilities.contains(capability),
                    onChanged: _deciding
                        ? null
                        : (selected) => setState(() {
                            if (selected == true) {
                              _selectedCapabilities.add(capability);
                            } else {
                              _selectedCapabilities.remove(capability);
                            }
                          }),
                    title: Text(capability),
                    subtitle: Text(_capabilityDescription(capability)),
                  )
                else
                  ListTile(
                    dense: true,
                    contentPadding: EdgeInsets.zero,
                    leading: const Icon(Icons.block, color: Colors.orange),
                    title: Text(capability),
                    subtitle: Text(_capabilityDescription(capability)),
                  ),
              CheckboxListTile(
                dense: true,
                contentPadding: EdgeInsets.zero,
                value: _acknowledgedIdentity,
                onChanged: _deciding
                    ? null
                    : (value) => setState(
                        () => _acknowledgedIdentity = value == true,
                      ),
                title: const Text(
                  'I reviewed the publisher, signing key, module digest, and requested permissions.',
                ),
              ),
              Wrap(
                spacing: 8,
                children: [
                  OutlinedButton(
                    onPressed: _deciding || !_acknowledgedIdentity
                        ? null
                        : () => _decide('decline'),
                    child: const Text('Decline'),
                  ),
                  FilledButton(
                    onPressed: _deciding ||
                            !_acknowledgedIdentity ||
                            _selectedCapabilities.isEmpty
                        ? null
                        : () => _decide('approve'),
                    child: Text(_deciding ? 'Saving…' : 'Grant selected capabilities'),
                  ),
                ],
              ),
            ],
            if (_message != null) ...[
              const SizedBox(height: 8),
              Text(_message!, style: const TextStyle(color: Colors.green, fontSize: 12)),
            ],
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(_error!, style: const TextStyle(color: Colors.red, fontSize: 12)),
            ],
          ],
        ),
      ),
    );
  }
}
