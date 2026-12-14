from backend.app import create_app
from backend.services.detection import DetectionEngine
from backend.tests.fakes import FakeEventStore


def client_for(store: FakeEventStore):
    app = create_app(store=store, detector=DetectionEngine())
    app.config.update(TESTING=True)
    return app.test_client()


def test_health_reports_elasticsearch_readiness() -> None:
    healthy = client_for(FakeEventStore()).get("/api/health")
    unavailable = client_for(FakeEventStore(ready=False)).get("/api/health")

    assert healthy.status_code == 200
    assert healthy.json == {"status": "ok", "elasticsearch": "ok"}
    assert unavailable.status_code == 503
    assert unavailable.json["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert set(unavailable.json["error"]) == {"code", "message", "details"}


def test_event_ingestion_rejects_non_synthetic_sources() -> None:
    client = client_for(FakeEventStore())
    response = client.post(
        "/api/events",
        json={
            "synthetic": True,
            "timestamp": "2026-12-14T12:00:00Z",
            "category": "network",
            "severity": "low",
            "source": "host.example.com",
            "message": "test",
        },
    )

    assert response.status_code == 422
    assert response.json["error"]["code"] == "VALIDATION_ERROR"
    assert response.json["error"]["details"]


def test_routes_ingest_search_review_stats_and_generation() -> None:
    store = FakeEventStore()
    client = client_for(store)
    event = {
        "synthetic": True,
        "timestamp": "2026-12-14T12:00:00Z",
        "category": "identity",
        "severity": "high",
        "source": "iam.synthetic.local",
        "message": "Synthetic privilege role assigned.",
        "attributes": {"privilege_changes": 1},
    }

    response = client.post("/api/events", json=event)
    event_id = response.json["id"]
    detection = response.json["detections"][0]
    detection_id = detection["id"]
    assert response.status_code == 201
    bulk = client.post(
        "/api/events/bulk",
        json={
            "events": [
                {
                    "synthetic": True,
                    "timestamp": "2026-12-14T12:05:00Z",
                    "category": "network",
                    "severity": "low",
                    "source": "network.synthetic.local",
                    "message": "Synthetic network event",
                }
            ]
        },
    )
    assert bulk.status_code == 201
    assert bulk.json["accepted"] == 1
    assert client.get("/api/events").json["total"] == 2
    assert client.get(f"/api/events/{event_id}").status_code == 200
    assert client.get("/api/detections").json["total"] == 1

    reviewed = client.post(
        f"/api/detections/{detection_id}/review",
        json={"status": "reviewed", "notes": "Synthetic test reviewed"},
    )
    assert reviewed.status_code == 200
    assert reviewed.json["detection"]["status"] == "reviewed"
    assert client.get("/api/detections?status=reviewed").json["total"] == 1
    assert client.get("/api/stats").json["events"] == 2
    assert client.post("/api/synthetic/generate", json={
        "scenario": "network",
        "eventCount": 3,
        "durationMinutes": 5,
    }).json["accepted"] == 3


def test_missing_records_and_invalid_generation_are_standardized() -> None:
    client = client_for(FakeEventStore())
    missing = client.get("/api/events/missing-id")
    invalid = client.post(
        "/api/synthetic/generate",
        json={"scenario": "network", "eventCount": 101, "durationMinutes": 5},
    )
    assert missing.status_code == 404
    assert missing.json["error"]["code"] == "NOT_FOUND"
    assert invalid.status_code == 422
    assert invalid.json["error"]["code"] == "VALIDATION_ERROR"
