from typing import Any


class FakeEventStore:
    def __init__(self, *, ready: bool = True) -> None:
        self.ready = ready
        self.events: dict[str, dict[str, Any]] = {}
        self.detections: dict[str, dict[str, Any]] = {}

    def health_check(self) -> bool:
        return self.ready

    def save_event(self, event: dict[str, Any]) -> dict[str, Any]:
        self.events[event["id"]] = event
        return event

    def save_events(self, events: list[dict[str, Any]]) -> None:
        for event in events:
            self.events[event["id"]] = event

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        return self.events.get(event_id)

    def search_events(
        self,
        *,
        page: int,
        page_size: int,
        category: str | None = None,
        severity: str | None = None,
        query: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        results = list(self.events.values())
        if category:
            results = [item for item in results if item["category"] == category]
        if severity:
            results = [item for item in results if item["severity"] == severity]
        if query:
            results = [
                item
                for item in results
                if query.lower() in item["message"].lower()
                or query.lower() in item["source"].lower()
            ]
        total = len(results)
        start = (page - 1) * page_size
        return results[start : start + page_size], total

    def save_detection(self, detection: dict[str, Any]) -> dict[str, Any]:
        self.detections[detection["id"]] = detection
        return detection

    def get_detection(self, detection_id: str) -> dict[str, Any] | None:
        return self.detections.get(detection_id)

    def search_detections(
        self, *, page: int, page_size: int, status: str | None = None
    ) -> tuple[list[dict[str, Any]], int]:
        results = list(self.detections.values())
        if status:
            results = [item for item in results if item["status"] == status]
        total = len(results)
        start = (page - 1) * page_size
        return results[start : start + page_size], total

    def update_detection(
        self, detection_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        detection = self.detections.get(detection_id)
        if detection is None:
            return None
        detection.update(updates)
        return detection

    def get_stats(self) -> dict[str, Any]:
        severity_counts: dict[str, int] = {}
        for event in self.events.values():
            severity_counts[event["severity"]] = severity_counts.get(event["severity"], 0) + 1
        statuses: dict[str, int] = {}
        for detection in self.detections.values():
            statuses[detection["status"]] = statuses.get(detection["status"], 0) + 1
        return {
            "events": len(self.events),
            "detections": len(self.detections),
            "severityCounts": severity_counts,
            "statuses": statuses,
        }
