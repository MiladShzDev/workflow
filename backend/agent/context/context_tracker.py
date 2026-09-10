from typing import Any


class ContextTracker:

    def __init__(
        self,
        context,
    ):
        self.context = context


    def task_started(
        self,
        task: str,
    ):
        self.context.add_task(
            task
        )


    def provider_used(
        self,
        provider: str,
        event: str,
    ):
        self.context.add_provider_event(
            provider,
            event,
        )


    def file_changed(
        self,
        file: str,
        action: str,
    ):
        self.context.add_file_change(
            file,
            action,
        )


    def decision(
        self,
        value: str,
    ):
        self.context.add_decision(
            value
        )


    def snapshot(self) -> dict[str, Any]:
        return self.context.get_context()