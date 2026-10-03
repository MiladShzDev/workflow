import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:webview_flutter/webview_flutter.dart';

class WebInteractionExtractorService {
  static const asset = 'assets/web_interaction/extractor.js';
  static String? _script;

  static Future<String> _load() async {
    _script ??= await rootBundle.loadString(asset);
    return _script!;
  }

  static dynamic _decode(Object? raw) {
    if (raw == null) return null;
    try {
      final v = jsonDecode(raw.toString());
      if (v is String) {
        try { return jsonDecode(v); } catch (_) {}
      }
      return v;
    } catch (_) { return null; }
  }

  static Future<Map<String,dynamic>?> _extract(WebViewController c) async {
    try {
      final js = await _load();
      final raw = await c.runJavaScriptReturningResult(
        'JSON.stringify(($js)({"maxElements":3000,"detectPointer":true}))',
      );
      final v = _decode(raw);
      return v is Map ? Map<String,dynamic>.from(v) : null;
    } catch (e) {
      debugPrint('WEB INTERACTION EXTRACTOR ERROR: $e');
      return null;
    }
  }

  static Future<void> start(WebViewController c, String id) async {
    final key = jsonEncode('__myagentWebInteractionExtractor_$id');
    await c.runJavaScript('''
(() => {
 const key=$key; if(window[key]?.active)return;
 const s={active:true,complete:false,phase:'waiting_for_user',input:null,submit:null,submitSelector:null,submitAction:null,baseline:{},response:null,error:null};
 window[key]=s;
 const el=v=>v&&v.nodeType===1?v:null;
 const vis=e=>{if(!e)return false;const r=e.getBoundingClientRect(),x=getComputedStyle(e);return r.width>0&&r.height>0&&x.display!=='none'&&x.visibility!=='hidden'&&parseFloat(x.opacity||'1')>.01};
 const d=e=>{if(!vis(e))return null;return {tag:e.localName||'',type:e.getAttribute('type')||'',role:e.getAttribute('role')||'',aria_label:e.getAttribute('aria-label')||'',placeholder:e.getAttribute('placeholder')||'',name:e.getAttribute('name')||'',dom_id:e.id||'',text:(e.innerText||e.textContent||e.value||'').trim().slice(0,160)}};
 const responses=()=>[...document.querySelectorAll('article,[role="log"],[aria-live],[data-message-role],[data-role]')].filter(vis).map(e=>({tag:e.localName||'',role:e.getAttribute('role')||'',aria_live:e.getAttribute('aria-live')||'',aria_label:e.getAttribute('aria-label')||'',text:(e.innerText||e.textContent||'').replace(/\\s+/g,' ').trim().slice(0,8000)})).filter(x=>x.text.length>1);
 const baseline=()=>{const o={};for(const x of responses())o[x.tag+'|'+x.role+'|'+x.aria_live+'|'+x.aria_label]=x.text;return o};
 const button=e=>e&&(e.tagName==='BUTTON'||e.getAttribute('role')==='button'||['submit','button'].includes(e.getAttribute('type')));
 const cssQuote=v=>String(v).replace(/\\/g,'\\\\').replace(/"/g,'\\"');
 const observedSelector=e=>{if(!e)return '';const tag=(e.localName||'button').toLowerCase();const attrs=['data-testid','data-test','data-qa','data-cy','aria-label','name','placeholder','title'];for(const a of attrs){const v=e.getAttribute(a);if(v&&v.length<160)return tag+'['+a+'="'+cssQuote(v)+'"]'}const id=e.id;if(id&&id.length<160&&!/[\\d]{3,}|:|^(radix|headlessui|react-aria|ember|mui|ng)-/i.test(id))return '#'+cssQuote(id);return ''};
 const parentButton=t=>{let e=el(t);for(let i=0;e&&i<6;i++,e=e.parentElement)if(button(e))return e;return null};
 const submit=(e,a)=>{const x=d(e);if(!x)return;s.submit=x;s.submitSelector=observedSelector(e);s.submitAction=a;s.baseline=baseline();s.phase='submit_observed'};
 const onInput=e=>{if(s.complete)return;const x=d(el(e.target));if(x){s.input=x;s.phase='input_observed'}};
 const onKey=e=>{if(!s.complete&&e.key==='Enter'){const x=el(e.target);if(x){s.input=s.input||d(x);submit(x,'enter')}}};
 const onClick=e=>{if(!s.complete){const x=parentButton(e.target);if(x)submit(x,'click')}};
 const onMutation=()=>{if(s.complete||!s.submit)return;for(const x of responses()){const k=x.tag+'|'+x.role+'|'+x.aria_live+'|'+x.aria_label;if(s.baseline[k]!==x.text){s.response=x;s.phase='response_observed';s.complete=true;s.active=false;break}}};
 document.addEventListener('input',onInput,true);document.addEventListener('keydown',onKey,true);document.addEventListener('click',onClick,true);
 const o=new MutationObserver(onMutation);o.observe(document.documentElement||document,{subtree:true,childList:true,characterData:true});
 s.cleanup=()=>{document.removeEventListener('input',onInput,true);document.removeEventListener('keydown',onKey,true);document.removeEventListener('click',onClick,true);o.disconnect();s.active=false};
})()
''');
  }

  static String _norm(Object? v) => (v ?? '').toString().toLowerCase().replaceAll(RegExp(r'\s+'),' ').trim();

  static bool _input(Map e) {
    final t=_norm(e['type']), r=_norm(e['role'] ?? e['ax_role']), g=_norm(e['tag']);
    return g=='textarea'||e['editable']==true||['textbox','searchbox','combobox','spinbutton'].contains(r) ||
      (g=='input'&&!['hidden','submit','button','checkbox','radio','file'].contains(t));
  }

  static bool _button(Map e) {
    final t=_norm(e['type']), g=_norm(e['tag']), r=_norm(e['role']);
    return g=='button'||r=='button'||t=='submit'||t=='button';
  }

  static bool _match(Map a, Map e) {
    for (final k in ['tag','type','role','aria_label','placeholder','name','dom_id']) {
      final x=_norm(a[k]), y=_norm(e[k]);
      if (x.isNotEmpty && x==y) return true;
    }
    final x=_norm(a['text']), y=_norm(e['text']);
    return x.isNotEmpty && y.isNotEmpty && (x==y||x.contains(y)||y.contains(x));
  }

  static double _inputScore(Map e) {
    final b=_norm([e['placeholder'],e['aria_label'],e['label'],e['title'],e['ax_name'],e['name'],e['dom_id'],e['ctx']].join(' '));
    var s=0.0;
    if(RegExp(r'(message|question|prompt|chat|پیام|سوال|پرسش|بنویس|گفتگو|چت)').hasMatch(b))s+=.75;
    if(e['tag']=='textarea'||e['editable']==true)s+=.15;
    if(e['floating']==true)s+=.1;
    return s;
  }

  static double _sendScore(Map e) {
    final b=_norm([e['text'],e['aria_label'],e['title'],e['label'],e['ax_name'],e['icon'],e['name'],e['dom_id'],e['cls']].join(' '));
    var s=0.0;
    if(RegExp(r'(send|submit message|ارسال|فرستادن|ارسل)').hasMatch(b))s+=.85;
    if(RegExp(r'(paper.?plane|arrow.?up|send.?icon|send.?btn|send.?button)').hasMatch(b))s+=.75;
    if(e['type']=='submit')s+=.2;
    if(e['has_icon']==true&&_norm(e['text']).isEmpty)s+=.1;
    return s;
  }

  static String _locator(Map e) {
    final ls=(e['locators'] as List?)?.whereType<Map>() ?? const <Map>[];
    for(final l in ls) {
      if(l['stable']==true&&l['type']=='css'&&l['value'] is String)return l['value'].toString();
    }
    return (e['selector'] ?? '').toString();
  }

  static String _responseSelector(Map r) {
    final tag = _norm(r['tag']);
    final role = _norm(r['role']);
    final live = _norm(r['aria_live']);
    final label = _norm(r['aria_label']);

    if (tag.isEmpty) return '';
    if (role.isNotEmpty) return '$tag[role=${jsonEncode(role)}]';
    if (live.isNotEmpty) return '$tag[aria-live=${jsonEncode(live)}]';
    if (label.isNotEmpty) return '$tag[aria-label=${jsonEncode(label)}]';

    // A bare tag selector (for example `article`) is too broad to persist as
    // a response profile. Calibration must remain bounded and fail-closed.
    return '';
  }

  static Map<String,dynamic>? _profile(Map s, List<Map<String,dynamic>> es) {
    if(s['complete']!=true||s['input'] is! Map||s['submit'] is! Map||s['response'] is! Map)return null;
    final i0=Map<String,dynamic>.from(s['input'] as Map);
    final b0=Map<String,dynamic>.from(s['submit'] as Map);
    final ins=es.where((e)=>_input(e)&&_match(i0,e)).toList()..sort((a,b)=>_inputScore(b).compareTo(_inputScore(a)));
    final bs=es.where((e)=>_button(e)&&_match(b0,e)).toList()..sort((a,b)=>_sendScore(b).compareTo(_sendScore(a)));
    if(ins.isEmpty)return null;
    final i=ins.first, b=bs.isEmpty?null:bs.first, action=(s['submitAction']??'').toString();
    if(action!='click'&&action!='enter')return null;
    final r=Map<String,dynamic>.from(s['response'] as Map);
    final selector=_responseSelector(r);
    if(selector.isEmpty)return null;
    final score=((_inputScore(i)+(b==null ? .65 : _sendScore(b))+.9)/3).clamp(.0,.99);
    return {
      'version':2,'discovery':'extractor_behavioral',
      'input_selectors':[_locator(i)],
      'submit_selectors':action=='click' ? <String>[if ((s['submitSelector'] ?? '').toString().isNotEmpty) (s['submitSelector'] as String) else if (b != null) _locator(b)].where((v)=>v.isNotEmpty).toList() : <String>[],
      'submit_action':action,'response_selectors':[selector],
      'response_mode':'last_visible_text','confidence':score,
      'evidence':{'user_action_observed':true,'response_transition_observed':true,'extractor_snapshot':true,'input_fingerprint':i0,'submit_fingerprint':b0,'response_fingerprint':r}
    };
  }

  static Future<Map<String,dynamic>?> read(WebViewController c,String id) async {
    try {
      final key=jsonEncode('__myagentWebInteractionExtractor_$id');
      final raw=await c.runJavaScriptReturningResult('JSON.stringify(window[$key]||{active:false,complete:false,phase:"not_started"})');
      final v=_decode(raw);
      if(v is! Map)return null;
      final s=Map<String,dynamic>.from(v);
      final snap=await _extract(c);
      if(snap==null)return null;
      final es=(snap['elements'] as List?)?.whereType<Map>().map((e)=>Map<String,dynamic>.from(e)).toList()??<Map<String,dynamic>>[];
      final p=_profile(s,es);
      if(p!=null)s['profile']=p;
      return s;
    } catch(e) {
      debugPrint('WEB INTERACTION CALIBRATION READ ERROR: $e');
      return null;
    }
  }

  static Future<Map<String,dynamic>?> readState(WebViewController c,String id) async {
    try {
      final key=jsonEncode('__myagentWebInteractionExtractor_$id');
      final raw=await c.runJavaScriptReturningResult('JSON.stringify(window[$key]||{active:false,complete:false,phase:"not_started"})');
      final v=_decode(raw);
      return v is Map?Map<String,dynamic>.from(v):null;
    } catch(e) { return null; }
  }

  static Future<void> stop(WebViewController c,String id) async {
    try {
      final key=jsonEncode('__myagentWebInteractionExtractor_$id');
      await c.runJavaScript('(()=>{const s=window[$key];if(s?.cleanup)s.cleanup();delete window[$key]})()');
    } catch(e) { debugPrint('WEB INTERACTION CALIBRATION STOP ERROR: $e'); }
  }
}