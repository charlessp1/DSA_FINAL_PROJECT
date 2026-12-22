from __future__ import annotations

import os
from dataclasses import dataclass

from search_engine.infrastructure.security.error_handling import (
    InvalidConfigurationError,
)


@dataclass(frozen=True, slots=True)
class EngineSettings:
    environment: str = "Production"
    dataset_path: str | None = None
    host: str = "127.0.0.1"
    port: int = 8080
    log_level: str = "INFO"
    enable_background_worker: bool = True
    worker_poll_seconds: float = 10.0
    max_query_length: int = 256

    @classmethod
    def from_env(cls) -> EngineSettings:
        env = os.environ.get("SEARCH_ENVIRONMENT", "Production")
        dataset_path = os.environ.get("SEARCH_DATASET_PATH") or None
        host = os.environ.get("SEARCH_HOST", "127.0.0.1")
        port_raw = os.environ.get("SEARCH_PORT", "8080")
        log_level = os.environ.get("SEARCH_LOG_LEVEL", "INFO").upper()
        enable_worker_raw = os.environ.get("SEARCH_ENABLE_WORKERS", "true").lower()

        try:
            port = int(port_raw)
        except ValueError as exc:
            raise InvalidConfigurationError(
                f"SEARCH_PORT must be an integer, got {port_raw!r}"
            ) from exc

        enable_worker = (
            enable_worker_raw in ("1", "true", "yes", "on") and env != "Testing"
        )

        settings = cls(
            environment=env,
            dataset_path=dataset_path,
            host=host,
            port=port,
            log_level=log_level,
            enable_background_worker=enable_worker,
        )
        settings.validate_on_start()
        return settings

    def validate_on_start(self) -> None:
        if not (1 <= self.port <= 65535):
            raise InvalidConfigurationError(
                f"Port must be between 1 and 65535, got {self.port}"
            )
        if self.worker_poll_seconds <= 0:
            raise InvalidConfigurationError("worker_poll_seconds must be positive.")
        if self.max_query_length < 8:
            raise InvalidConfigurationError("max_query_length must be >= 8.")
