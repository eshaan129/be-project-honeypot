from datetime import datetime, timezone
import uuid
from typing import Any

import numpy as np
from sklearn.ensemble import IsolationForest

from backend.models.events import EventCreate


class DetectionEngine:
    """Explainable synthetic-event rules with a reproducible Isolation Forest baseline."""

    def __init__(self) -> None:
        rng = np.random.default_rng(42)
        baseline = rng.normal(loc=0.0, scale=1.0, size=(512, 6))
        baseline[:, 0] = rng.integers(0, 5, size=512)
        baseline[:, 1] = rng.integers(0, 4, size=512)
        baseline[:, 2] = rng.uniform(15, 180, size=512)
        self.model = IsolationForest(
            n_estimators=100,
            contamination=0.08,
            random_state=42,
        ).fit(baseline)

    @staticmethod
    def _features(event: dict[str, Any]) -> np.ndarray:
        category_ids = {
            "authentication": 0,
            "identity": 1,
            "network": 2,
            "endpoint": 3,
            "application": 4,
        }
        severity_ids = {"low": 0, "medium": 1, "high": 2, "critical": 3}
        attrs = event.get("attributes", {})
        features = [
            category_ids.get(event["category"], 4),
            severity_ids.get(event["severity"], 0),
            min(len(event.get("message", "")), 500),
            min(int(attrs.get("failed_logins", 0)), 1_000),
            min(int(attrs.get("request_count", 0)), 1_000),
            min(int(attrs.get("privilege_changes", 0)), 100),
        ]
        return np.asarray([features], dtype=float)

    def evaluate(self, event: EventCreate, event_id: str) -> list[dict[str, Any]]:
        payload = event.model_dump(mode="json")
        attributes = payload.get("attributes", {})
        message = payload["message"].lower()
        rules: list[dict[str, str]] = []

        if int(attributes.get("failed_logins", 0)) >= 5 or (
            "failed sign-in" in message and "successful login" in message
        ):
            rules.append(
                {
                    "id": "AUTH-REPEATED-FAILURES",
                    "name": "Repeated authentication failures",
                    "description": "Synthetic telemetry shows repeated failed sign-ins.",
                    "evidence": "At least five failed sign-ins were observed.",
                }
            )
        if int(attributes.get("privilege_changes", 0)) > 0 or (
            "privilege" in message and ("assigned" in message or "escalat" in message)
        ):
            rules.append(
                {
                    "id": "IDENTITY-PRIVILEGE-CHANGE",
                    "name": "Unexpected privilege change",
                    "description": "Synthetic telemetry records a privilege change.",
                    "evidence": "A privilege change was reported by the synthetic event.",
                }
            )
        if int(attributes.get("request_count", 0)) >= 50:
            rules.append(
                {
                    "id": "NETWORK-REQUEST-BURST",
                    "name": "Unusual synthetic request burst",
                    "description": "A synthetic source reported an unusually large request count.",
                    "evidence": f"{attributes['request_count']} requests were reported.",
                }
            )

        anomaly_score = float(
            np.clip(0.5 - self.model.decision_function(self._features(payload))[0], 0, 1)
        )
        if not rules and anomaly_score < 0.78:
            return []

        now = datetime.now(timezone.utc).isoformat()
        detected_severity = payload["severity"]
        if any(rule["id"] == "IDENTITY-PRIVILEGE-CHANGE" for rule in rules):
            detected_severity = "critical"
        elif rules and detected_severity == "low":
            detected_severity = "medium"

        return [
            {
                "id": str(uuid.uuid4()),
                "event_id": event_id,
                "created_at": now,
                "status": "open",
                "severity": detected_severity,
                "anomaly_score": round(anomaly_score, 4),
                "matched_rules": rules,
                "explanation": (
                    "One or more explainable rules matched."
                    if rules
                    else "Isolation Forest score exceeded the anomaly threshold."
                ),
                "synthetic": True,
            }
        ]
