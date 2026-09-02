import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../services/provider_service.dart';
import '../services/webview_bridge_service.dart';
import 'ai_webview.dart';



class AIWebViewManager extends ChangeNotifier {


  final Map<String, WebViewController> _controllers = {};

  final Map<String, bool> _registered = {};

  final Set<String> _createdProviders = {};




  bool exists(
      String provider,
      ) {

    return _createdProviders.contains(
      provider,
    );

  }




  void create(
      String provider,
      String url,
      ) {

    _createdProviders.add(
      provider,
    );

  }




  Widget buildView(
      String provider,
      String url,
      ) {


    return AIWebView(

      key: ValueKey(
        'ai-webview-$provider',
      ),


      provider: provider,


      url: url,


      hidden: false,


      onControllerReady: (controller) async {


        _controllers[provider] = controller;



        WebViewBridgeService.register(
          provider,
          controller,
        );



        final connected =
        await ProviderService.updateController(
          provider,
        );



        if (connected) {

          await _registerProvider(
            provider,
          );

        }


      },

    );

  }





  Future<void> _registerProvider(
      String provider,
      ) async {


    if (_registered[provider] == true) {

      return;

    }



    final success =
    await ProviderService.registerProvider(
      provider,
    );



    if (!success) {

      return;

    }



    _registered[provider] = true;


    notifyListeners();

  }





  WebViewController? getController(
      String provider,
      ) {

    return _controllers[provider];

  }





  List<String> providers() {

    return _createdProviders.toList();

  }





  bool isConnected(
      String provider,
      ) {

    return _registered[provider] == true;

  }





  Future<void> sendPrompt(
      String provider,
      String prompt,
      ) async {


    final result =
    await ProviderService.sendPrompt(
      provider,
      prompt,
    );


    debugPrint(
      result.toString(),
    );


  }





  Future<void> disconnect(
      String provider,
      ) async {


    final success =
    await ProviderService.disconnectProvider(
      provider,
    );


    if (!success) {

      return;

    }



    _registered.remove(
      provider,
    );


    _controllers.remove(
      provider,
    );


    notifyListeners();

  }





  @override
  void dispose() {


    _controllers.clear();

    _registered.clear();

    _createdProviders.clear();


    super.dispose();

  }

}