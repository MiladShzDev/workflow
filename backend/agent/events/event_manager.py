import asyncio


class EventManager:

    def __init__(self):
        self.listeners = {}
        self.global_listeners = []

    async def publish(
        self,
        event: dict,
    ):
        self._validate_event(event)

        for listener in list(
            self.global_listeners
        ):
            try:
                await listener.handle(
                    event
                )
            except Exception:
                continue

        request_id = event.get(
            "request_id"
        )

        queues = self.listeners.get(request_id)
        if not queues:
            return

        # A request normally has one consumer.  Avoid copying the queue list
        # on this hot path; delivery remains synchronous and ordered because
        # put_nowait() cannot suspend.
        if len(queues) == 1:
            queues[0].put_nowait(event)
            return

        # Subscribed queues are created unbounded by subscribe(), so delivery
        # never needs an await.  Keeping queue delivery synchronous here also
        # preserves per-publish ordering while removing an event-loop context
        # switch from every subscriber notification.
        for queue in list(queues):
            queue.put_nowait(event)

    def subscribe(
        self,
        request_id: str,
    ):
        self._validate_request_id(request_id)

        queue = asyncio.Queue()

        if request_id not in self.listeners:
            self.listeners[request_id] = []

        self.listeners[request_id].append(queue)

        return queue

    def subscribe_global(
        self,
        listener,
    ):
        if listener is None:
            raise ValueError(
                "listener must not be None"
            )

        self.global_listeners.append(listener)

    def unsubscribe_global(
        self,
        listener,
    ):
        if listener is None:
            raise ValueError(
                "listener must not be None"
            )

        if listener in self.global_listeners:
            self.global_listeners.remove(listener)

    def unsubscribe(
        self,
        request_id: str,
        queue=None,
    ):
        self._validate_request_id(request_id)

        if request_id not in self.listeners:
            return

        if queue is None:
            del self.listeners[request_id]
            return

        queues = self.listeners[request_id]

        if queue in queues:
            queues.remove(queue)

        if not queues:
            del self.listeners[request_id]

    @staticmethod
    def _validate_request_id(
        request_id: str,
    ):
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError(
                "request_id must be a non-empty string"
            )

    @staticmethod
    def _validate_event(event: dict):
        if not isinstance(event, dict):
            raise ValueError("event must be a dict")

        for key in ("type", "request_id"):
            value = event.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"event {key} must be a non-empty string"
                )

        if "provider" in event:
            provider = event["provider"]
            if provider is not None and (
                not isinstance(provider, str)
                or not provider.strip()
            ):
                raise ValueError(
                    "event provider must be a non-empty string or None"
                )


event_manager = EventManager()
