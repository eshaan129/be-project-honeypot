from dataclasses import dataclass
import os


@dataclass(frozen=True)
class AppConfig:
    elasticsearch_url: str = "http://localhost:9200"
    max_bulk_events: int = 100
    max_page_size: int = 100
    allowed_origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            elasticsearch_url=os.getenv("ELASTICSEARCH_URL", "http://localhost:9200"),
            max_bulk_events=int(os.getenv("MAX_BULK_EVENTS", "100")),
            max_page_size=int(os.getenv("MAX_PAGE_SIZE", "100")),
        )
