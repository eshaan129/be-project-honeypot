from datetime import datetime, timezone
import logging
import os
import uuid
from typing import Any

from flask import Flask, Response, jsonify, request
from pydantic import ValidationError
import structlog
from werkzeug.exceptions import HTTPException

from backend.config import AppConfig
from backend.models.errors import ApiError, ErrorCode, StoreUnavailable
from backend.models.events import (
    BulkEventsRequest,
    DetectionSearchQuery,
    EventCreate,
    EventSearchQuery,
    GenerationRequest,
    ReviewRequest,
)
from backend.services.detection import DetectionEngine
from backend.services.elasticsearch import ElasticsearchEventStore
from backend.services.storage import EventStore
from worker.synthetic_generator import generate_events


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


_configure_logging()
logger = structlog.get_logger(__name__)


def _validation_details(error: ValidationError) -> list[dict[str, str]]:
    return [
        {
            "field": ".".join(str(part) for part in item["loc"]),
            "message": item["msg"],
        }
        for item in error.errors()
    ]


def _parse_model(model: type[Any], payload: Any) -> Any:
    if payload is None:
        raise ApiError(
            ErrorCode.BAD_REQUEST,
            "Request body must contain valid JSON.",
            400,
        )
    try:
        return model.model_validate(payload)
    except ValidationError as exc:
        raise ApiError(
            ErrorCode.VALIDATION_ERROR,
            "Request validation failed.",
            422,
            _validation_details(exc),
        ) from exc


def _parse_query(model: type[Any], values: dict[str, Any]) -> Any:
    normalized = {
        "pageSize" if key == "page_size" else key: value
        for key, value in values.items()
    }
    try:
        return model.model_validate(normalized)
    except ValidationError as exc:
        raise ApiError(
            ErrorCode.VALIDATION_ERROR,
            "Query parameter validation failed.",
            422,
            _validation_details(exc),
        ) from exc


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_app(
    store: EventStore | None = None,
    detector: DetectionEngine | None = None,
    config: AppConfig | None = None,
) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 1_000_000
    settings = config or AppConfig.from_env()
    event_store = store or ElasticsearchEventStore(settings.elasticsearch_url)
    detection_engine = detector or DetectionEngine()

    @app.after_request
    def add_local_cors_headers(response: Response) -> Response:
        origin = request.headers.get("Origin")
        if origin in settings.allowed_origins:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        return response

    @app.before_request
    def log_request() -> None:
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            method=request.method,
            path=request.path,
            request_id=request.headers.get("X-Request-ID", str(uuid.uuid4())),
        )

    @app.after_request
    def log_response(response: Response) -> Response:
        logger.info("request.completed", status_code=response.status_code)
        return response

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError) -> tuple[Response, int]:
        logger.warning(
            "request.failed",
            error_code=error.code.value,
            status_code=error.status_code,
        )
        return jsonify(
            {
                "error": {
                    "code": error.code.value,
                    "message": error.message,
                    "details": error.details,
                }
            }
        ), error.status_code

    @app.errorhandler(StoreUnavailable)
    def handle_store_error(error: StoreUnavailable) -> tuple[Response, int]:
        return handle_api_error(
            ApiError(
                ErrorCode.SERVICE_UNAVAILABLE,
                str(error),
                503,
                {"service": "elasticsearch"},
            )
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException) -> tuple[Response, int]:
        code = ErrorCode.NOT_FOUND if error.code == 404 else ErrorCode.BAD_REQUEST
        status = error.code or 500
        return handle_api_error(ApiError(code, error.description, status))

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception) -> tuple[Response, int]:
        logger.exception("request.unhandled_error", error_type=type(error).__name__)
        return handle_api_error(
            ApiError(ErrorCode.INTERNAL_ERROR, "An internal error occurred.", 500)
        )

    @app.get("/api/health")
    def health() -> tuple[Response, int] | Response:
        if not event_store.health_check():
            raise ApiError(
                ErrorCode.SERVICE_UNAVAILABLE,
                "Local Elasticsearch is unavailable.",
                503,
                {"service": "elasticsearch"},
            )
        return jsonify({"status": "ok", "elasticsearch": "ok"})

    @app.post("/api/events")
    def ingest_event() -> tuple[Response, int]:
        event_model = _parse_model(EventCreate, request.get_json(silent=True))
        event = {
            "id": str(uuid.uuid4()),
            **event_model.model_dump(mode="json"),
        }
        event_store.save_event(event)
        detections = detection_engine.evaluate(event_model, event["id"])
        for detection in detections:
            event_store.save_detection(detection)
        return jsonify({"id": event["id"], "event": event, "detections": detections}), 201

    @app.post("/api/events/bulk")
    def ingest_events() -> tuple[Response, int]:
        batch = _parse_model(BulkEventsRequest, request.get_json(silent=True))
        if len(batch.events) > settings.max_bulk_events:
            raise ApiError(
                ErrorCode.VALIDATION_ERROR,
                f"At most {settings.max_bulk_events} events may be submitted per batch.",
                422,
            )
        event_documents = [
            {"id": str(uuid.uuid4()), **event.model_dump(mode="json")}
            for event in batch.events
        ]
        event_store.save_events(event_documents)
        all_detections: list[dict[str, Any]] = []
        for event_model, document in zip(batch.events, event_documents):
            detections = detection_engine.evaluate(event_model, document["id"])
            for detection in detections:
                event_store.save_detection(detection)
            all_detections.extend(detections)
        return jsonify(
            {
                "accepted": len(event_documents),
                "rejected": 0,
                "detections": all_detections,
            }
        ), 201

    @app.get("/api/events")
    def list_events() -> Response:
        query = _parse_query(EventSearchQuery, request.args.to_dict())
        page_size = min(query.page_size, settings.max_page_size)
        events, total = event_store.search_events(
            page=query.page,
            page_size=page_size,
            category=query.category.value if query.category else None,
            severity=query.severity.value if query.severity else None,
            query=query.q,
        )
        return jsonify({"events": events, "total": total, "page": query.page})

    @app.get("/api/events/<event_id>")
    def get_event(event_id: str) -> Response:
        event = event_store.get_event(event_id)
        if event is None:
            raise ApiError(ErrorCode.NOT_FOUND, "Synthetic event was not found.", 404)
        return jsonify({"event": event})

    @app.get("/api/detections")
    def list_detections() -> Response:
        query = _parse_query(DetectionSearchQuery, request.args.to_dict())
        detections, total = event_store.search_detections(
            page=query.page,
            page_size=min(query.page_size, settings.max_page_size),
            status=query.status.value if query.status else None,
        )
        return jsonify({"detections": detections, "total": total})

    @app.post("/api/detections/<detection_id>/review")
    def review_detection(detection_id: str) -> Response:
        review = _parse_model(ReviewRequest, request.get_json(silent=True))
        detection = event_store.update_detection(
            detection_id,
            {
                "status": review.status.value,
                "notes": review.notes,
                "reviewed_at": _iso_now(),
            },
        )
        if detection is None:
            raise ApiError(ErrorCode.NOT_FOUND, "Detection was not found.", 404)
        return jsonify({"detection": detection})

    @app.post("/api/synthetic/generate")
    def generate_synthetic_events() -> tuple[Response, int]:
        generation = _parse_model(GenerationRequest, request.get_json(silent=True))
        generated = generate_events(
            generation.event_count,
            generation.scenario.value,
            generation.duration_minutes,
        )
        event_models = [_parse_model(EventCreate, event) for event in generated]
        documents = [
            {"id": str(uuid.uuid4()), **event.model_dump(mode="json")}
            for event in event_models
        ]
        event_store.save_events(documents)
        rejected = 0
        for event_model, document in zip(event_models, documents):
            detections = detection_engine.evaluate(event_model, document["id"])
            for detection in detections:
                event_store.save_detection(detection)
        return jsonify(
            {"generated": len(generated), "accepted": len(documents), "rejected": rejected}
        ), 201

    @app.get("/api/stats")
    def stats() -> Response:
        result = event_store.get_stats()
        result["readiness"] = "ok" if event_store.health_check() else "unavailable"
        return jsonify(result)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=os.getenv("FLASK_HOST", "127.0.0.1"), port=5000, debug=False)
