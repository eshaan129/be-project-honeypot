from datetime import datetime, timezone

from worker.synthetic_generator import generate_events


def test_worker_generates_bounded_synthetic_telemetry() -> None:
    generated = generate_events(
        5,
        scenario="authentication",
        duration_minutes=3,
        now=datetime(2026, 12, 14, tzinfo=timezone.utc),
        seed=7,
    )

    assert len(generated) == 5
    assert all(event["synthetic"] is True for event in generated)
    assert all(event["source"].endswith(".synthetic.local") for event in generated)
    assert all(event["category"] == "authentication" for event in generated)
