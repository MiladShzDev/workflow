import 'package:flutter/material.dart';


class TaskExecutionViewer extends StatelessWidget {

  final Map<String,dynamic>? task;
  final Map<String,dynamic>? execution;


  const TaskExecutionViewer({
    super.key,
    this.task,
    this.execution,
  });


  @override
  Widget build(BuildContext context) {


    if(task == null && execution == null){

      return const Center(
        child: Text(
          'No task selected',
          style: TextStyle(
            color: Colors.white54,
          ),
        ),
      );

    }


    final source =
        task ?? execution ?? {};

    final actions =
        source['actions'] ?? [];



    return Container(

      padding:
      const EdgeInsets.all(18),


      color:
      const Color(0xff121214),



      child: Column(

        crossAxisAlignment:
        CrossAxisAlignment.start,


        children: [


          const Text(
            'TASK EXECUTION',
            style: TextStyle(
              color: Colors.white54,
              fontSize:12,
              fontWeight:
              FontWeight.bold,
            ),
          ),



          const SizedBox(
            height:16,
          ),



          Text(

            task!['task']
                ?.toString()
                ?? 'Untitled task',

            style:
            const TextStyle(
              fontSize:18,
              fontWeight:
              FontWeight.w600,
            ),

          ),



          const SizedBox(
            height:12,
          ),



          Row(

            children: [

              const Text(
                'Status:',
                style:
                TextStyle(
                  color:
                  Colors.white54,
                ),
              ),


              const SizedBox(
                width:8,
              ),


              Text(

                task!['status']
                    ?.toString()
                    ?? 'unknown',

              ),

            ],
          ),



          const SizedBox(
            height:20,
          ),



          const Text(
            'Actions',
            style:
            TextStyle(
              fontWeight:
              FontWeight.bold,
            ),
          ),



          const SizedBox(
            height:10,
          ),



          Expanded(

            child:

            actions is List

                ? ListView.builder(

              itemCount:
              actions.length,


              itemBuilder:
                  (context,index){


                final action =
                actions[index];


                return Card(

                  color:
                  const Color(0xff18181B),


                  child:
                  ListTile(

                    leading:
                    const Icon(
                      Icons
                          .play_circle_outline,
                    ),


                    title:
                    Text(
                      action.toString(),
                      style:
                      const TextStyle(
                        fontSize:13,
                      ),
                    ),

                  ),

                );


              },

            )

                : const Center(
              child:
              Text(
                'No actions',
              ),
            ),

          )

        ],

      ),

    );

  }

}