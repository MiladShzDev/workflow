from agent.execution.provider_bridge import ProviderBridge
from agent.router.ai_router import AIRouter
from agent.context.project_context import ProjectContext


class ExecutionEngine:


    def __init__(self):

        self.router = AIRouter()

        self.bridge = ProviderBridge()



    async def execute(
        self,
        project_id: str,
        capability: str,
        task: str,
    ):


        route = self.router.select_provider(
            capability,
            task,
        )


        provider = route["provider"]


        if provider is None:

            return {
                "project": project_id,
                "task": task,
                "status": "no_provider_available",
                "route": route,
            }



        context = ProjectContext(
            project_id
        )


        context.add_task(
            task
        )


        context.add_provider_event(
            provider,
            f"execution started: {task}",
        )



        return {

            "project": project_id,

            "task": task,

            "provider": provider,

            "status": "execution_ready",

            "route": route,

            "context": context.get_context(),

        }
