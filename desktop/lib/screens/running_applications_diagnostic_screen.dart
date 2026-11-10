import 'package:flutter/material.dart';
import '../design_system/myagent_tokens.dart';
import '../services/computer_use_running_application_diagnostic_service.dart';

class RunningApplicationsDiagnosticScreen extends StatefulWidget {
  const RunningApplicationsDiagnosticScreen({super.key});
  @override
  State<RunningApplicationsDiagnosticScreen> createState() => _RunningApplicationsDiagnosticScreenState();
}

class _RunningApplicationsDiagnosticScreenState extends State<RunningApplicationsDiagnosticScreen> {
  Map<String, dynamic>? _diagnostic;
  bool _loading = false;
  String? _error;

  String _accessibilityStatusLabel(String status) => switch (status) {
    'available' => 'Accessibility: اطلاعات پنجره قابل خواندن بود',
    'no_windows' => 'Accessibility: ویژگی AXWindows ارائه نشده است',
    'hidden' => 'برنامه مخفی است؛ بررسی پنجره انجام نشد',
    'windows_unavailable' => 'Accessibility: خواندن اطلاعات پنجره ناموفق بود',
    'identity_unavailable' => 'هویت برنامه به‌طور کامل قابل تشخیص نبود',
    _ => 'وضعیت Accessibility نامشخص است',
  };

  String _truncationReasonLabel(String reason) => switch (reason) {
    'time_budget_exhausted' => 'مهلت زمانی اسکن تمام شد؛ بخشی از برنامه‌ها بررسی نشدند.',
    'application_limit_reached' => 'سقف ۱۰۰ برنامه قابل گزارش رسید.',
    'window_limit_reached' => 'سقف ۱۰۰ عنوان پنجره قابل گزارش رسید.',
    'application_identity_unavailable' => 'شناسه برخی برنامه‌ها هنگام اسکن قابل دریافت نبود.',
    'accessibility_windows_unavailable' => 'اطلاعات پنجره برخی برنامه‌ها از Accessibility قابل خواندن نبود.',
    'response_size_limit' => 'حجم خروجی به سقف ایمن ۶۰ KiB رسید.',
    _ => 'علت محدودشدن نتیجه نامشخص است.',
  };

  Future<void> _runDiagnostic() async {
    if (_loading) return;
    setState(() { _loading = true; _error = null; _diagnostic = null; });
    try {
      final result = await ComputerUseRunningApplicationDiagnosticService.discover();
      if (mounted) setState(() => _diagnostic = result);
    } catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  void dispose() {
    _diagnostic = null;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: MyAgentTokens.background,
    appBar: AppBar(title: const Text('Running Applications Diagnostic'), backgroundColor: Colors.transparent, elevation: 0),
    body: Center(child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 760),
      child: ListView(padding: const EdgeInsets.all(24), children: [
        Container(
          padding: const EdgeInsets.all(18),
          decoration: BoxDecoration(color: MyAgentTokens.surface, borderRadius: BorderRadius.circular(16), border: Border.all(color: MyAgentTokens.glassBorder)),
          child: const Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Icon(Icons.visibility_outlined, color: Color(0xFFB39DDB), size: 30),
            SizedBox(height: 12),
            Text('Read-only Inventory Diagnostic', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
            SizedBox(height: 8),
            Text('Reads running application names and bounded window titles through macOS Accessibility. It does not activate, focus, launch, click, type, capture screenshots, or send results to a Provider.', style: TextStyle(color: MyAgentTokens.textSecondary, height: 1.45)),
            SizedBox(height: 12),
            Text('Diagnostic only — not Product Computer Use evidence.', style: TextStyle(color: MyAgentTokens.textSecondary, fontWeight: FontWeight.w700)),
          ]),
        ),
        const SizedBox(height: 16),
        Align(alignment: Alignment.centerLeft, child: FilledButton.icon(
          key: const ValueKey('run-running-applications-diagnostic'),
          onPressed: _loading ? null : _runDiagnostic,
          icon: _loading ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.play_arrow_rounded),
          label: Text(_loading ? 'Inspecting…' : 'Run diagnostic'),
        )),
        if (_error != null) ...[const SizedBox(height: 14), Text(_error!, style: const TextStyle(color: MyAgentTokens.danger))],
        if (_diagnostic case final diagnostic?) ...[
          const SizedBox(height: 18),
          Text('${diagnostic['counts']['applications']} applications · ${diagnostic['counts']['window_titles']} window titles', style: const TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 8),
          Text('Status: ${diagnostic['status']} · Observed: ${diagnostic['observed_at']}', style: const TextStyle(color: MyAgentTokens.textSecondary, fontSize: 12)),
          if (diagnostic['status'] == 'truncated') ...[
            const SizedBox(height: 8),
            const Text('علت‌های ناقص‌بودن نتیجه:', style: TextStyle(fontWeight: FontWeight.w700)),
            for (final reason in diagnostic['truncation_reasons'] as List)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text('• ${_truncationReasonLabel(reason.toString())}',
                    style: const TextStyle(color: MyAgentTokens.textSecondary)),
              ),
          ],
          const SizedBox(height: 12),
          for (final app in diagnostic['applications'] as List)
            if (app is Map<String, dynamic>)
              Card(color: MyAgentTokens.surface, child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(app['name']?.toString() ?? 'Application', style: const TextStyle(fontWeight: FontWeight.w700)),
                  const SizedBox(height: 4),
                  SelectableText(
                    app['bundle_id']?.toString() ?? 'Bundle ID unavailable',
                    style: const TextStyle(color: MyAgentTokens.textSecondary, fontSize: 11),
                  ),
                  Padding(
                    padding: const EdgeInsets.only(top: 5),
                    child: Text(
                      _accessibilityStatusLabel(app['accessibility_status']?.toString() ?? ''),
                      style: TextStyle(
                        color: app['accessibility_status'] == 'windows_unavailable' ||
                                app['accessibility_status'] == 'identity_unavailable'
                            ? MyAgentTokens.danger
                            : MyAgentTokens.textSecondary,
                        fontSize: 12,
                      ),
                    ),
                  ),
                  for (final title in (app['window_titles'] as List? ?? const []))
                    Padding(padding: const EdgeInsets.only(top: 6), child: Text('• ${title.toString()}')),
                ]),
              )),
        ],
      ]),
    )),
  );
}
