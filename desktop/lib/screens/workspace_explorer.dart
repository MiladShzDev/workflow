import 'package:flutter/material.dart';

import '../services/filesystem_service.dart';


class WorkspaceExplorer extends StatefulWidget {

  final String? filePath;
  final String? content;

  final Function(String path, String content)? onFileOpen;


  const WorkspaceExplorer({
    super.key,
    this.filePath,
    this.content,
    this.onFileOpen,
  });


  @override
  State<WorkspaceExplorer> createState() =>
      _WorkspaceExplorerState();

}



class _WorkspaceExplorerState
    extends State<WorkspaceExplorer> {


  List<Map<String,dynamic>> files = [];


  @override
  void initState() {
    super.initState();
    loadFiles();
  }



  Future<void> loadFiles() async {

    final result =
    await FileSystemService.scan();


    if(!mounted){
      return;
    }


    setState(() {

      files = result;

    });

  }



  @override
  Widget build(BuildContext context) {

    return Container(

      color: const Color(0xff121214),


      child: Row(

        children: [


          Expanded(


            child: Column(

              children: [


                Container(

                  height: 50,

                  padding:
                  const EdgeInsets.symmetric(
                    horizontal:12,
                  ),


                  child: Row(

                    children: [

                      const Expanded(

                        child: Text(
                          "FILES",
                          style: TextStyle(
                            color: Colors.white54,
                            fontSize:12,
                            fontWeight:
                            FontWeight.bold,
                          ),
                        ),

                      ),


                      IconButton(

                        onPressed: loadFiles,

                        icon:
                        const Icon(
                          Icons.refresh,
                          size:18,
                        ),

                      )

                    ],

                  ),

                ),


                Expanded(

                  child: ListView.builder(

                    itemCount: files.length,


                    itemBuilder:
                        (context,index){


                      final file =
                      files[index];


                      final path =
                          file['path'] ?? '';


                      final type =
                          file['type'] ?? 'file';



                      return Material(

                        color: Colors.transparent,

                        child: ListTile(

                          dense:true,


                          leading:
                          Icon(

                            type == 'directory'

                                ? Icons.folder_outlined

                                : Icons.description_outlined,

                            size:18,

                          ),


                          title:
                          Text(

                            path,

                            overflow:
                            TextOverflow.ellipsis,

                            style:
                            const TextStyle(
                              fontSize:13,
                            ),

                          ),


                          onTap:
                              () async {


                            if(type != 'file'){
                              return;
                            }


                            final content =
                            await FileSystemService.readFile(path);



                            if(content != null){

                              widget.onFileOpen?.call(
                                path,
                                content,
                              );

                            }


                          },

                        ),

                      );


                    },

                  ),

                )

              ],

            ),

          ),



          const VerticalDivider(
            width:1,
            color: Color(0xff2A2A2E),
          ),



          Expanded(

            child: Container(

              padding:
              const EdgeInsets.all(20),


              child:

              widget.content == null


                  ?

              const Center(

                child: Text(
                  "Select a file",
                  style:
                  TextStyle(
                    color: Colors.white38,
                  ),
                ),

              )


                  :

              Column(

                crossAxisAlignment:
                CrossAxisAlignment.start,


                children: [


                  Text(

                    widget.filePath ?? '',

                    style:
                    const TextStyle(
                      color: Colors.white54,
                      fontSize:13,
                    ),

                  ),


                  const SizedBox(
                    height:15,
                  ),



                  Expanded(

                    child: Container(

                      width:
                      double.infinity,


                      padding:
                      const EdgeInsets.all(16),


                      decoration:
                      BoxDecoration(

                        color:
                        const Color(0xff18181B),

                        borderRadius:
                        BorderRadius.circular(12),

                      ),


                      child: SingleChildScrollView(

                        child: Text(

                          widget.content!,

                          style:
                          const TextStyle(
                            fontFamily:
                            'monospace',

                            fontSize:13,

                          ),

                        ),

                      ),

                    ),

                  )

                ],

              ),

            ),

          )

        ],

      ),

    );

  }

}