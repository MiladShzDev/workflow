import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:provider/provider.dart';

import 'screens/workspace_explorer.dart';
import 'screens/task_execution_viewer.dart';
import 'screens/agent_shell_navigation.dart';
import 'services/bridge_server.dart';
import 'services/task_service.dart';
import 'services/workspace_service.dart';
import 'webviews/ai_webview_manager.dart';
import 'webviews/provider_runtime.dart';

const background = Color(0xFF0D0D0F);
const sidebar = Color(0xFF121214);
const surface = Color(0xFF18181B);
const surfaceLight = Color(0xFF202023);
const border = Color(0xFF2A2A2E);
const primary = Color(0xFFB9A0FF);

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await BridgeServer.start();
  runApp(ChangeNotifierProvider(create: (_) => AIWebViewManager(), child: const MyAgentApp()));
}

class MyAgentApp extends StatelessWidget {
  const MyAgentApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'MyAgent',
    theme: ThemeData(
      brightness: Brightness.dark,
      scaffoldBackgroundColor: background,
      fontFamily: 'SF Pro Display',
      colorScheme: ColorScheme.fromSeed(seedColor: primary, brightness: Brightness.dark),
      useMaterial3: true,
