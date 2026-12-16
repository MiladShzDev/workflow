from collections import Counter
from datetime import datetime, timezone
from threading import Lock
from typing import Any


class RequestMetrics:
    def __init__(self):
        self._lock = Lock()
        self._started_at: dict[str, datetime] = {}
        self._durations: dict[str, float] = {}
        self._status_counts: Counter[str] = Counter()
        self._total_requests = 0

    def request_created(self, request_id: str) -> None:
        with self._lock:
            self._total_requests += 1
            self._status_counts["created"] += 1

    def status_changed(self, request_id: str, previous: str, current: str) -> None:
        if previous == current:
            return

        with self._lock:
            if self._status_counts.get(previous, 0) > 0:
                self._status_counts[previous] -= 1
            self._status_counts[current] += 1

    def request_started(self, request_id: str) -> None:
        with self._lock:
            self._started_at[request_id] = datetime.now(timezone.utc)

    def request_finished(self, request_id: str, status: str) -> None:
        now = datetime.now(timezone.utc)

        with self._lock:
            started_at = self._started_at.pop(request_id, None)

            if started_at is not None:
                self._durations[request_id] = (
                    now - started_at
                ).total_seconds()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            durations = list(self._durations.values())

            average_duration = (
                sum(durations) / len(durations)
                if durations
                else 0.0
            )

            return {
                "total_requests": self._total_requests,
                "completed_requests": self._status_counts.get(
                    "completed",
                    0,
                ),
                "failed_requests": self._status_counts.get(
                    "failed",
                    0,
                ),
                "cancelled_requests": self._status_counts.get(
                    "cancelled",
                    0,
                ),
                "queued_requests": self._status_counts.get(
                    "queued",
                    0,
                ),
                "running_requests": self._status_counts.get(
                    "running",
                    0,
                ),
                "average_duration_seconds": average_duration,
            }

    def reset(self) -> None:
        with self._lock:
            self._started_at.clear()
            self._durations.clear()
            self._status_counts.clear()
            self._total_requests = 0


request_metrics = RequestMetrics()
