from agent.context.project_context import ProjectContext
from agent.router.ai_router import AIRouter


class ContextRouter:


    def __init__(self):
        self.context = ProjectContext()
        self.router = AIRouter()


    def route(
        self,
        capability: str,
        task: str,
    ):

        project_context = (
            self.context.get_context()
        )


        provider = (
            self.router.select_provider(
                capability
            )
        )


        return {
            "task": task,
            "capability": capability,
            "provider": provider,
            "context": project_context,
        }


    def add_task(
        self,
        task: str,
    ):
        self.context.add_task(task)


    def add_provider_event(
        self,
        provider: str,
        event: str,
    ):
        self.context.add_provider_event(
            provider,
            event,
        )
