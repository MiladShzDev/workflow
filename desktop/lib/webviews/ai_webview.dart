import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../services/webview_bridge_service.dart';


class AIWebView extends StatefulWidget {


  final String provider;

  final String url;

  final bool hidden;

  final void Function(WebViewController controller)? onControllerReady;



  const AIWebView({

    super.key,

    required this.provider,

    required this.url,

    this.hidden = false,

    this.onControllerReady,

  });



  @override
  State<AIWebView> createState() =>
      _AIWebViewState();

}



class _AIWebViewState extends State<AIWebView> {


  late final WebViewController controller;



  @override
  void initState() {

    super.initState();



    debugPrint(
      'AIWebView initState: ${widget.url}',
    );



    controller =
    WebViewController()

      ..setJavaScriptMode(
        JavaScriptMode.unrestricted,
      )


      ..setNavigationDelegate(

        NavigationDelegate(

          onPageStarted: (url) {

            debugPrint(
              'AIWebView page started: $url',
            );

          },


          onPageFinished: (url) async {


            debugPrint(
              'AIWebView page finished: $url',
            );



            WebViewBridgeService.register(
              widget.provider,
              controller,
            );



            widget.onControllerReady?.call(
              controller,
            );


          },



          onWebResourceError: (error) {


            debugPrint(
              'AIWebView error: '
                  '${error.errorCode} '
                  '${error.description}',
            );


          },

        ),

      )


      ..loadRequest(
        Uri.parse(
          widget.url,
        ),
      );

  }




  @override
  void dispose() {


    debugPrint(
      'AIWebView dispose: ${widget.url}',
    );


    super.dispose();

  }




  @override
  Widget build(
      BuildContext context,
      ) {


    if (widget.hidden) {


      return const SizedBox(

        width: 1,

        height: 1,

      );


    }



    return WebViewWidget(

      controller: controller,

    );


  }


}