from agent.router.context_router import ContextRouter


class TaskExecutor:


    def __init__(
        self,
    ):
        self.router = ContextRouter()


    def execute(
        self,
        project_id: str,
        capability: str,
        task: str,
    ):

        route = self.router.route(
            capability,
            task,
        )


        provider = route["provider"]["provider"]


        self.router.add_task(
            task
        )


        self.router.add_provider_event(
            provider,
            f"started: {task}",
        )


        return {
            "project": project_id,
            "task": task,
            "provider": provider,
            "route": route,
            "status": "ready_for_execution",
        }
