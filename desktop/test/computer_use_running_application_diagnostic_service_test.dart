import 'dart:convert';
import 'package:desktop/services/computer_use_running_application_diagnostic_service.dart';
import 'package:desktop/services/local_backend_auth.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

Map<String,dynamic> fixture({List apps=const[],List background=const[],List helpers=const[]})=>{
 'schema_version':'myagent.running-application-diagnostic.v3','diagnostic_id':'d'*32,'observed_at':'2026-11-10T10:00:00+00:00',
 'status':'complete','truncation_reasons':[],'applications':apps,'background_applications':background,'helper_processes':helpers,
 'counts':{'applications':apps.length,'background_applications':background.length,'helper_processes':helpers.length,
 'window_titles':apps.fold<int>(0,(sum,app)=>sum+(app['window_titles'] as List).length)},
 'diagnostic_digest':{'algorithm':'sha256','value':'a'*64},
};
void main(){
 TestWidgetsFlutterBinding.ensureInitialized();
 const channel=MethodChannel('com.myagent/backend-supervisor');
 setUp(()async{
  TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel,(call)async=>call.method=='getLocalClientToken'?'a'*64:null);
  expect(await LocalBackendAuth.initialize(),isTrue);
 });
 tearDown(()=>TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel,null));
 test('schedules authenticated installed-app catalog refresh',()async{
  final client=MockClient((request)async{
   expect(request.method,'POST');
   expect(request.url.path,'/api/v1/computer-use/diagnostics/installed-applications/refresh');
   expect(request.headers['authorization'],'Bearer ${'a'*64}');
   expect(request.body,'{}');
   return http.Response(jsonEncode({'success':true,'status':'scheduled'}),202);
  });
  await ComputerUseRunningApplicationDiagnosticService.refreshInstalledApplicationCatalog(client:client);
 });
 test('accepts an already-running catalog refresh',()async{
  final client=MockClient((_)async=>http.Response(jsonEncode({'success':true,'status':'already_running'}),202));
  await ComputerUseRunningApplicationDiagnosticService.refreshInstalledApplicationCatalog(client:client);
 });
 test('rejects invalid catalog refresh responses',()async{
  final client=MockClient((_)async=>http.Response(jsonEncode({'success':false,'detail':{'code':'invalid'}}),503));
  await expectLater(
   ComputerUseRunningApplicationDiagnosticService.refreshInstalledApplicationCatalog(client:client),
   throwsFormatException,
  );
 });
 test('authenticated request returns separate app categories',()async{
  final client=MockClient((request)async{
   expect(request.method,'POST');expect(request.url.path,'/api/v1/computer-use/diagnostics/running-applications');
   expect(request.headers['authorization'],'Bearer ${'a'*64}');expect(request.body,'{}');
   return http.Response(jsonEncode({'success':true,'diagnostic':fixture(
    apps:[{'bundle_id':'com.example.App','name':'Example','window_titles':['Main'],'accessibility_status':'available'}],
    background:[{'bundle_id':'com.example.Agent','name':'Menu Agent'}],
    helpers:[{'bundle_id':'com.apple.WebKit.GPU','name':'WebKit GPU'}],
   )}),200);
  });
  final result=await ComputerUseRunningApplicationDiagnosticService.discover(client:client);
  expect(result['status'],'complete');expect((result['applications'] as List).length,1);
  expect((result['background_applications'] as List).length,1);expect((result['helper_processes'] as List).single['bundle_id'],'com.apple.WebKit.GPU');
 });
 test('rejects unknown application status',()async{
  final bad=fixture(apps:[{'bundle_id':'com.example.App','name':'Example','window_titles':[],'accessibility_status':'unknown'}]);
  final client=MockClient((_)async=>http.Response(jsonEncode({'success':true,'diagnostic':bad}),200));
  await expectLater(ComputerUseRunningApplicationDiagnosticService.discover(client:client),throwsFormatException);
 });
 test('rejects category count mismatch',()async{
  final bad=fixture(helpers:[{'bundle_id':null,'name':'Helper'}]);bad['counts']['helper_processes']=0;
  final client=MockClient((_)async=>http.Response(jsonEncode({'success':true,'diagnostic':bad}),200));
  await expectLater(ComputerUseRunningApplicationDiagnosticService.discover(client:client),throwsFormatException);
 });
 test('rejects failed response',()async{
  final client=MockClient((_)async=>http.Response(jsonEncode({'detail':{'code':'observer_unavailable_or_invalid'}}),503));
  await expectLater(ComputerUseRunningApplicationDiagnosticService.discover(client:client),throwsFormatException);
 });
}
