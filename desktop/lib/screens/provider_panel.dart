import 'package:flutter/material.dart';

import '../webviews/ai_webview_manager.dart';


class ProviderPanel extends StatefulWidget {

  const ProviderPanel({
    super.key,
  });

  @override
  State<ProviderPanel> createState() =>
      _ProviderPanelState();
}


class _ProviderPanelState extends State<ProviderPanel> {

  final AIWebViewManager manager =
  AIWebViewManager();


  final Map<String, String> providers = {

    "chatgpt_web":
    "https://chat.openai.com",

    "claude_web":
    "https://claude.ai",

    "gemini_web":
    "https://gemini.google.com",

    "copilot_web":
    "https://copilot.microsoft.com",

    "perplexity_web":
    "https://www.perplexity.ai",

  };


  String? selected;


  Widget? currentView;


  String? currentProvider;



  @override
  Widget build(
      BuildContext context,
      ) {


    return Scaffold(

      backgroundColor:
      Colors.black,


      body: Row(

        children: [


          SizedBox(

            width: 220,


            child: Column(

              children: [


                const SizedBox(
                  height: 20,
                ),


                ...providers.keys.map(

                      (provider) {


                    final active =
                        selected == provider;


                    return Padding(

                      padding:
                      const EdgeInsets.all(8),


                      child:
                      SizedBox(

                        width:
                        double.infinity,


                        child:
                        ElevatedButton(

                          onPressed: () {


                            setState(() {


                              selected =
                                  provider;


                              currentView =
                                  manager.buildView(

                                    provider,

                                    providers[provider]!,

                                  );


                            });


                          },


                          style:
                          ElevatedButton.styleFrom(

                            backgroundColor:
                            active
                                ? Colors.deepPurple
                                : null,

                          ),


                          child:
                          Text(provider),

                        ),

                      ),

                    );


                  },

                ),

              ],

            ),

          ),



          const VerticalDivider(
            width: 1,
          ),



          Expanded(

            child:

            currentView == null

                ?

            const Center(

              child:
              Text(

                'Select an AI provider',

                style:
                TextStyle(

                  color:
                  Colors.white54,

                ),

              ),

            )


                :

            currentView!,

          ),


        ],

      ),

    );

  }

}