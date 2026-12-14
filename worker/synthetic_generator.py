from datetime import datetime, timedelta, timezone
import logging
import os
import random
import signal
import time
from typing import Any

import requests
import structlog

from backend.models.events import EventCreate, GenerationRequest, SyntheticScenario

logging.basicConfig(level=logging.INFO, format="%(message)s")
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
)
logger = structlog.get_logger(__name__)
_running = True


def generate_events(
    count: int,
    scenario: str = "mixed",
    duration_minutes: int = 15,
    *,
    now: datetime | None = None,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    request_model = GenerationRequest(
        scenario=scenario,
        eventCount=count,
        durationMinutes=duration_minutes,
    )
    event_count = request_model.event_count
    rng = random.Random(seed)
    end = now or datetime.now(timezone.utc)
    start = end - timedelta(minutes=request_model.duration_minutes)
    selected_scenario = request_model.scenario
    sources = {
        "authentication": ["auth.synthetic.local", "vpn.synthetic.local"],
        "identity": ["iam.synthetic.local"],
        "network": ["network.synthetic.local"],
        "endpoint": ["endpoint.synthetic.local"],
        "application": ["app.synthetic.local"],
    }
    categories = {
        SyntheticScenario.AUTHENTICATION: ["authentication"],
        SyntheticScenario.NETWORK: ["network"],
        SyntheticScenario.IDENTITY: ["identity"],
        SyntheticScenario.MIXED: list(sources),
    }[selected_scenario]
    events: list[dict[str, Any]] = []

    for index in range(event_count):
        category = rng.choice(categories)
        severity = rng.choices(
            ["low", "medium", "high", "critical"],
            weights=[55, 27, 14, 4],
            k=1,
        )[0]
        timestamp = start + timedelta(
            seconds=rng.randint(0, request_model.duration_minutes * 60)
        )
        attributes: dict[str, int | float | bool | str] = {
            "sequence": index + 1,
            "request_count": rng.randint(1, 12),
            "failed_logins": 0,
            "privilege_changes": 0,
        }
        message = f"Synthetic {category} activity observed in isolated lab telemetry."
        if category == "authentication" and index % 12 == 0:
            attributes["failed_logins"] = rng.randint(5, 9)
            message = (
                "7 failed sign-ins followed by a successful login from a synthetic location."
            )
        elif category == "identity" and index % 15 == 0:
            attributes["privilege_changes"] = 1
            message = "Synthetic privilege role assigned outside the test sequence."
        elif category == "network" and index % 20 == 0:
            attributes["request_count"] = 60
            message = "Synthetic network request burst in an isolated lab segment."

        event = EventCreate(
            synthetic=True,
            timestamp=timestamp,
            category=category,
            severity=severity,
            source=rng.choice(sources[category]),
            message=message,
            attributes=attributes,
        )
        events.append(event.model_dump(mode="json"))
    return events


def submit_batch(api_url: str, events: list[dict[str, Any]]) -> dict[str, Any]:
    if not 1 <= len(events) <= 100:
        raise ValueError("worker batches must contain between 1 and 100 events")
    validated = [EventCreate.model_validate(event).model_dump(mode="json") for event in events]
    response = requests.post(
        f"{api_url.rstrip('/')}/api/events/bulk",
        json={"events": validated},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def _stop(_signum: int, _frame: Any) -> None:
    global _running
    _running = False


def main() -> None:
    global _running
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    api_url = os.getenv("API_URL", "http://localhost:5000")
    count = int(os.getenv("SYNTHETIC_BATCH_COUNT", "25"))
    duration = int(os.getenv("SYNTHETIC_DURATION_MINUTES", "15"))
    interval = int(os.getenv("SYNTHETIC_INTERVAL_SECONDS", "60"))
    once = os.getenv("SYNTHETIC_ONCE", "false").lower() in {"1", "true", "yes"}
    limits = GenerationRequest(
        eventCount=count,
        durationMinutes=duration,
    )
    if not 5 <= interval <= 3600:
        raise ValueError("SYNTHETIC_INTERVAL_SECONDS must be between 5 and 3600")

    while _running:
        batch = generate_events(
            limits.event_count,
            limits.scenario.value,
            limits.duration_minutes,
        )
        try:
            result = submit_batch(api_url, batch)
            logger.info("synthetic.batch_submitted", **result)
        except requests.RequestException as exc:
            logger.warning("synthetic.batch_failed", error=str(exc))
        if once:
            break
        for _ in range(interval):
            if not _running:
                break
            time.sleep(1)


if __name__ == "__main__":
    main()
