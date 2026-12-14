from backend.models.events import EventCreate
from backend.services.detection import DetectionEngine


def test_detection_rules_explain_repeated_authentication_failures() -> None:
    event = EventCreate(
        synthetic=True,
        timestamp="2026-12-14T12:00:00Z",
        category="authentication",
        severity="high",
        source="auth.synthetic.local",
        message="Repeated failed sign-ins in synthetic data",
        attributes={"failed_logins": 7},
    )

    detections = DetectionEngine().evaluate(event, "event-1")

    assert detections[0]["matched_rules"][0]["id"] == "AUTH-REPEATED-FAILURES"
    assert detections[0]["synthetic"] is True
    assert 0 <= detections[0]["anomaly_score"] <= 1


def test_synthetic_source_and_timezone_are_mandatory() -> None:
    common = {
        "synthetic": True,
        "timestamp": "2026-12-14T12:00:00Z",
        "category": "network",
        "severity": "low",
        "message": "Synthetic lab event",
    }

    try:
        EventCreate(**common, source="production.example.com")
    except ValueError:
        pass
    else:
        raise AssertionError("non-synthetic source was accepted")

    try:
        EventCreate(**{**common, "timestamp": "2026-12-14T12:00:00"}, source="network.synthetic.local")
    except ValueError:
        pass
    else:
        raise AssertionError("timezone-naive timestamp was accepted")
