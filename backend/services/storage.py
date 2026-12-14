from typing import Any, Protocol


class EventStore(Protocol):
    def health_check(self) -> bool: ...

    def save_event(self, event: dict[str, Any]) -> dict[str, Any]: ...

    def save_events(self, events: list[dict[str, Any]]) -> None: ...

    def get_event(self, event_id: str) -> dict[str, Any] | None: ...

    def search_events(
        self,
        *,
        page: int,
        page_size: int,
        category: str | None = None,
        severity: str | None = None,
        query: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]: ...

    def save_detection(self, detection: dict[str, Any]) -> dict[str, Any]: ...

    def get_detection(self, detection_id: str) -> dict[str, Any] | None: ...

    def search_detections(
        self,
        *,
        page: int,
        page_size: int,
        status: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]: ...

    def update_detection(
        self, detection_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None: ...

    def get_stats(self) -> dict[str, Any]: ...
