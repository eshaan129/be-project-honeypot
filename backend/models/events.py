from datetime import datetime, timezone
from enum import Enum
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventCategory(str, Enum):
    AUTHENTICATION = "authentication"
    IDENTITY = "identity"
    NETWORK = "network"
    ENDPOINT = "endpoint"
    APPLICATION = "application"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DetectionStatus(str, Enum):
    OPEN = "open"
    REVIEWING = "reviewing"
    REVIEWED = "reviewed"
    CLOSED = "closed"


class SyntheticScenario(str, Enum):
    MIXED = "mixed"
    AUTHENTICATION = "authentication"
    NETWORK = "network"
    IDENTITY = "identity"


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    synthetic: Literal[True]
    timestamp: datetime
    category: EventCategory
    severity: Severity
    source: Annotated[str, Field(min_length=3, max_length=100)]
    message: Annotated[str, Field(min_length=1, max_length=500)]
    attributes: dict[str, int | float | bool | str] = Field(default_factory=dict)

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value.astimezone(timezone.utc)

    @field_validator("source")
    @classmethod
    def source_must_be_synthetic(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.synthetic\.local", value.lower()):
            raise ValueError("source must use the .synthetic.local namespace")
        return value.lower()

    @field_validator("attributes")
    @classmethod
    def attributes_must_be_bounded(cls, value: dict[str, int | float | bool | str]) -> dict[str, int | float | bool | str]:
        if len(value) > 20:
            raise ValueError("at most 20 synthetic attributes are allowed")
        for key, item in value.items():
            if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,39}", key):
                raise ValueError(f"invalid attribute name: {key}")
            if isinstance(item, str) and len(item) > 120:
                raise ValueError(f"attribute {key} exceeds 120 characters")
            if isinstance(item, (int, float)) and not isinstance(item, bool) and abs(item) > 1_000_000:
                raise ValueError(f"numeric attribute {key} is out of bounds")
        return value


class BulkEventsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    events: Annotated[list[EventCreate], Field(min_length=1, max_length=100)]


class GenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    scenario: SyntheticScenario = SyntheticScenario.MIXED
    event_count: Annotated[int, Field(alias="eventCount", ge=1, le=100)] = 25
    duration_minutes: Annotated[int, Field(alias="durationMinutes", ge=1, le=60)] = 15


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    status: DetectionStatus
    notes: Annotated[str, Field(default="", max_length=1000)]


class EventSearchQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: Annotated[int, Field(ge=1, le=100_000)] = 1
    page_size: Annotated[int, Field(alias="pageSize", ge=1, le=100)] = 25
    category: EventCategory | None = None
    severity: Severity | None = None
    q: Annotated[str | None, Field(max_length=100)] = None


class DetectionSearchQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: Annotated[int, Field(ge=1, le=100_000)] = 1
    page_size: Annotated[int, Field(alias="pageSize", ge=1, le=100)] = 25
    status: DetectionStatus | None = None
