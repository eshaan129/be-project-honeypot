from datetime import datetime, timezone
from typing import Any

from elasticsearch import Elasticsearch, NotFoundError, helpers
from elasticsearch.exceptions import ApiError

from backend.models.errors import StoreUnavailable

EVENT_INDEX = "synthetic-events"
DETECTION_INDEX = "synthetic-detections"


class ElasticsearchEventStore:
    """Local Elasticsearch-backed implementation of the EventStore protocol."""

    def __init__(self, url: str) -> None:
        self.client = Elasticsearch(url, request_timeout=3, max_retries=0)

    def health_check(self) -> bool:
        try:
            return bool(self.client.ping())
        except ApiError:
            return False

    def _ensure_index(self, index: str) -> None:
        try:
            if self.client.indices.exists(index=index):
                return
            mappings: dict[str, Any] = {"dynamic": True}
            if index == EVENT_INDEX:
                mappings = {
                    "properties": {
                        "timestamp": {"type": "date"},
                        "synthetic": {"type": "boolean"},
                        "category": {"type": "keyword"},
                        "severity": {"type": "keyword"},
                        "source": {"type": "keyword"},
                    }
                }
            else:
                mappings = {
                    "properties": {
                        "created_at": {"type": "date"},
                        "reviewed_at": {"type": "date"},
                        "status": {"type": "keyword"},
                        "severity": {"type": "keyword"},
                        "event_id": {"type": "keyword"},
                    }
                }
            self.client.indices.create(index=index, mappings=mappings)
        except ApiError as exc:
            if getattr(exc, "error", None) == "resource_already_exists_exception":
                return
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    @staticmethod
    def _source(hit: dict[str, Any]) -> dict[str, Any]:
        return {"id": hit["_id"], **hit["_source"]}

    def save_event(self, event: dict[str, Any]) -> dict[str, Any]:
        self._ensure_index(EVENT_INDEX)
        try:
            self.client.index(
                index=EVENT_INDEX,
                id=event["id"],
                document={key: value for key, value in event.items() if key != "id"},
                refresh="wait_for",
            )
            return event
        except ApiError as exc:
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    def save_events(self, events: list[dict[str, Any]]) -> None:
        self._ensure_index(EVENT_INDEX)
        try:
            actions = [
                {
                    "_op_type": "index",
                    "_index": EVENT_INDEX,
                    "_id": event["id"],
                    "_source": {key: value for key, value in event.items() if key != "id"},
                }
                for event in events
            ]
            helpers.bulk(self.client, actions, refresh="wait_for", raise_on_error=True)
        except ApiError as exc:
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        try:
            result = self.client.get(index=EVENT_INDEX, id=event_id)
            return self._source(result)
        except NotFoundError:
            return None
        except ApiError as exc:
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    def search_events(
        self,
        *,
        page: int,
        page_size: int,
        category: str | None = None,
        severity: str | None = None,
        query: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        filters: list[dict[str, Any]] = [{"term": {"synthetic": True}}]
        if category:
            filters.append({"term": {"category": category}})
        if severity:
            filters.append({"term": {"severity": severity}})
        must: list[dict[str, Any]] = []
        if query:
            must.append({"multi_match": {"query": query, "fields": ["message", "source"]}})
        body = {"query": {"bool": {"filter": filters, "must": must}}}
        try:
            result = self.client.search(
                index=EVENT_INDEX,
                query=body["query"],
                from_=(page - 1) * page_size,
                size=page_size,
                sort=[{"timestamp": {"order": "desc"}}],
            )
            return (
                [self._source(hit) for hit in result["hits"]["hits"]],
                int(result["hits"]["total"]["value"]),
            )
        except ApiError as exc:
            if getattr(exc, "error", None) == "index_not_found_exception":
                return [], 0
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    def save_detection(self, detection: dict[str, Any]) -> dict[str, Any]:
        self._ensure_index(DETECTION_INDEX)
        try:
            self.client.index(
                index=DETECTION_INDEX,
                id=detection["id"],
                document={key: value for key, value in detection.items() if key != "id"},
                refresh="wait_for",
            )
            return detection
        except ApiError as exc:
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    def get_detection(self, detection_id: str) -> dict[str, Any] | None:
        try:
            result = self.client.get(index=DETECTION_INDEX, id=detection_id)
            return self._source(result)
        except NotFoundError:
            return None
        except ApiError as exc:
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    def search_detections(
        self, *, page: int, page_size: int, status: str | None = None
    ) -> tuple[list[dict[str, Any]], int]:
        try:
            result = self.client.search(
                index=DETECTION_INDEX,
                query={"term": {"status": status}} if status else {"match_all": {}},
                from_=(page - 1) * page_size,
                size=page_size,
                sort=[{"created_at": {"order": "desc"}}],
            )
            return (
                [self._source(hit) for hit in result["hits"]["hits"]],
                int(result["hits"]["total"]["value"]),
            )
        except ApiError as exc:
            if getattr(exc, "error", None) == "index_not_found_exception":
                return [], 0
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    def update_detection(
        self, detection_id: str, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        try:
            self.client.update(
                index=DETECTION_INDEX,
                id=detection_id,
                doc=updates,
                refresh="wait_for",
            )
            detection = self.get_detection(detection_id)
            return detection
        except NotFoundError:
            return None
        except ApiError as exc:
            if getattr(exc, "error", None) == "index_not_found_exception":
                return None
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc

    def get_stats(self) -> dict[str, Any]:
        try:
            event_counts = self.client.search(
                index=EVENT_INDEX,
                size=0,
                query={"term": {"synthetic": True}},
                aggs={"severity_counts": {"terms": {"field": "severity"}}},
            )
            detection_counts = self.client.search(
                index=DETECTION_INDEX,
                size=0,
                aggs={"status_counts": {"terms": {"field": "status"}}},
            )
            severity_counts = {
                bucket["key"]: bucket["doc_count"]
                for bucket in event_counts["aggregations"]["severity_counts"]["buckets"]
            }
            statuses = {
                bucket["key"]: bucket["doc_count"]
                for bucket in detection_counts["aggregations"]["status_counts"]["buckets"]
            }
            return {
                "events": int(event_counts["hits"]["total"]["value"]),
                "detections": int(detection_counts["hits"]["total"]["value"]),
                "severityCounts": severity_counts,
                "statuses": statuses,
            }
        except ApiError as exc:
            if getattr(exc, "error", None) == "index_not_found_exception":
                return {
                    "events": 0,
                    "detections": 0,
                    "severityCounts": {},
                    "statuses": {},
                }
            raise StoreUnavailable("Local Elasticsearch is unavailable") from exc
