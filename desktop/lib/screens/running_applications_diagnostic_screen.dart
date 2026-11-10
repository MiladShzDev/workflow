import 'package:flutter/material.dart';
import '../design_system/myagent_tokens.dart';
import '../services/computer_use_running_application_diagnostic_service.dart';

class RunningApplicationsDiagnosticScreen extends StatefulWidget {
  const RunningApplicationsDiagnosticScreen({super.key});
  @override
  State<RunningApplicationsDiagnosticScreen> createState() => _RunningApplicationsDiagnosticScreenState();
}
class _RunningApplicationsDiagnosticScreenState extends State<RunningApplicationsDiagnosticScreen> {
  Map<String,dynamic>? _diagnostic;
  bool _loading=false;
  String? _error;
  String _status(String value)=>switch(value){
    'available'=>'اطلاعات پنجره از Accessibility خوانده شد',
    'no_windows'=>'پنجرهٔ قابل گزارشی وجود ندارد',
    'hidden'=>'برنامه مخفی است؛ پنجره بررسی نشد',
    'windows_unavailable'=>'خواندن اطلاعات پنجره ناموفق بود',
    'identity_unavailable'=>'هویت برنامه کامل نیست',
    _=>'وضعیت نامشخص',
  };
  String _reason(String value)=>switch(value){
    'time_budget_exhausted'=>'مهلت اسکن برنامه‌های اصلی تمام شد.',
    'application_limit_reached'=>'سقف ۱۰۰ برنامهٔ اصلی رسید.',
    'window_limit_reached'=>'سقف ۱۰۰ عنوان پنجره رسید.',
    'application_identity_unavailable'=>'شناسهٔ یک یا چند برنامهٔ اصلی قابل دریافت نبود.',
    'accessibility_windows_unavailable'=>'اطلاعات پنجرهٔ یک یا چند برنامهٔ اصلی قابل خواندن نبود.',
    'response_size_limit'=>'حجم خروجی به سقف ۶۰ KiB رسید.',
    'process_category_limit_reached'=>'سقف نمایش پردازه‌های پس‌زمینه یا کمکی رسید.',
    _=>'علت محدودشدن نتیجه نامشخص است.',
  };
  Future<void> _run() async {
    if(_loading)return;
    setState(() { _loading=true; _error=null; _diagnostic=null; });
    try {
      final value=await ComputerUseRunningApplicationDiagnosticService.discover();
      if(mounted)setState(()=>_diagnostic=value);
    } catch(error) {
      if(mounted)setState(()=>_error=error.toString());
    } finally {
      if(mounted)setState(()=>_loading=false);
    }
  }
  Widget _section(String title,List items)=>Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
    const SizedBox(height:16),Text(title,style:const TextStyle(fontWeight:FontWeight.w700)),
    if(items.isEmpty)const Padding(padding:EdgeInsets.only(top:6),child:Text('موردی شناسایی نشد.',style:TextStyle(color:MyAgentTokens.textSecondary))),
    for(final item in items)Card(color:MyAgentTokens.surface,child:ListTile(
      title:Text(item['name']?.toString()??'Unknown'),
      subtitle:Text(item['bundle_id']?.toString()??'Bundle ID unavailable'),
    )),
  ]);
  @override
  void dispose(){_diagnostic=null;super.dispose();}
  @override
  Widget build(BuildContext context)=>Scaffold(
    backgroundColor:MyAgentTokens.background,
    appBar:AppBar(title:const Text('Running Applications Diagnostic'),backgroundColor:Colors.transparent,elevation:0),
    body:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:760),child:ListView(padding:const EdgeInsets.all(24),children:[
      Container(padding:const EdgeInsets.all(18),decoration:BoxDecoration(color:MyAgentTokens.surface,borderRadius:BorderRadius.circular(16),border:Border.all(color:MyAgentTokens.glassBorder)),child:const Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Icon(Icons.visibility_outlined,color:Color(0xFFB39DDB),size:30),SizedBox(height:12),
        Text('Read-only Inventory Diagnostic',style:TextStyle(fontSize:18,fontWeight:FontWeight.w700)),SizedBox(height:8),
        Text('برنامه‌های اصلی، برنامه‌های پس‌زمینه و پردازه‌های کمکی جداگانه نمایش داده می‌شوند. این بررسی فقط‌خواندنی است و هیچ برنامه‌ای را فعال یا کنترل نمی‌کند و داده‌ای به Provider نمی‌فرستد.',style:TextStyle(color:MyAgentTokens.textSecondary,height:1.45)),
        SizedBox(height:12),Text('Diagnostic only — not Product Computer Use evidence.',style:TextStyle(color:MyAgentTokens.textSecondary,fontWeight:FontWeight.w700)),
      ])),
      const SizedBox(height:16),
      Align(alignment:Alignment.centerLeft,child:FilledButton.icon(key:const ValueKey('run-running-applications-diagnostic'),onPressed:_loading?null:_run,
        icon:_loading?const SizedBox(width:16,height:16,child:CircularProgressIndicator(strokeWidth:2)):const Icon(Icons.play_arrow_rounded),
        label:Text(_loading?'Inspecting…':'Run diagnostic'))),
      if(_error!=null)Padding(padding:const EdgeInsets.only(top:14),child:Text(_error!,style:const TextStyle(color:MyAgentTokens.danger))),
      if(_diagnostic case final d?)...[
        const SizedBox(height:18),
        Text('${d['counts']['applications']} برنامهٔ اصلی · ${d['counts']['background_applications']} پس‌زمینه · ${d['counts']['helper_processes']} پردازهٔ کمکی · ${d['counts']['window_titles']} عنوان پنجره',style:const TextStyle(fontWeight:FontWeight.w700)),
        Text('Status: ${d['status']} · Observed: ${d['observed_at']}',style:const TextStyle(color:MyAgentTokens.textSecondary,fontSize:12)),
        if(d['status']=='truncated')...[
          const SizedBox(height:8),const Text('علت‌های ناقص‌بودن نتیجه:',style:TextStyle(fontWeight:FontWeight.w700)),
          for(final r in d['truncation_reasons'] as List)Padding(padding:const EdgeInsets.only(top:4),child:Text('• ${_reason(r.toString())}',style:const TextStyle(color:MyAgentTokens.textSecondary))),
        ],
        for(final app in d['applications'] as List)Card(color:MyAgentTokens.surface,child:Padding(padding:const EdgeInsets.all(14),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
          Text(app['name']?.toString()??'Application',style:const TextStyle(fontWeight:FontWeight.w700)),
          SelectableText(app['bundle_id']?.toString()??'Bundle ID unavailable',style:const TextStyle(color:MyAgentTokens.textSecondary,fontSize:11)),
          Padding(padding:const EdgeInsets.only(top:5),child:Text(_status(app['accessibility_status']?.toString()??''),style:const TextStyle(color:MyAgentTokens.textSecondary,fontSize:12))),
          for(final title in app['window_titles'] as List)Padding(padding:const EdgeInsets.only(top:6),child:Text('• ${title.toString()}')),
        ]))),
        _section('برنامه‌های پس‌زمینه',d['background_applications'] as List),
        _section('پردازه‌های کمکی',d['helper_processes'] as List),
      ],
    ]))),
  );
}
