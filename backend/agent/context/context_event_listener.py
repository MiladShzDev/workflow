from agent.context.context_tracker import ContextTracker

class ContextEventListener:

    def __init__(
            self,
            tracker: ContextTracker,
    ):
        self.tracker = tracker

    async def handle(
            self,
            event: dict,
    ):
        event_type = event.get(
            "type"
        )

        if event_type == "execution_started":

            provider = event.get(
                "provider"
            )

            if provider:
                self.tracker.provider_used(
                    provider,
                    "execution_started",
                )

        elif event_type in {
            "action_executed",
            "response_action_executed",
        }:

            if event.get(
                    "success"
            ):

                action = event.get(
                    "action"
                )

                if action:
                    self.tracker.decision(
                        f"action executed: {action}"
                    )

        elif event_type == "execution_result_ready":

            provider = event.get(
                "provider"
            )

            if provider:
                self.tracker.provider_used(
                    provider,
                    "completed",
                )