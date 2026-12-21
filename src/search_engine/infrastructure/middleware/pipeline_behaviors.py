from __future__ import annotations

import logging
import time
from typing import Any, Callable, Protocol, runtime_checkable

from search_engine.datas.models.document_models import CorpusIndexState
from search_engine.infrastructure.middleware.configuration import EngineSettings
from search_engine.infrastructure.middleware.mediator import (
    IPipelineBehavior,
    IRequest,
)
from search_engine.infrastructure.security.error_handling import Result


@runtime_checkable
class IRequiresIndexedCorpus(Protocol):
    @property
    def requires_indexed_corpus(self) -> bool: ...


@runtime_checkable
class IValidatableRequest(Protocol):
    def validate(self, max_query_length: int) -> str | None: ...


class ValidationPipelineBehavior(IPipelineBehavior):
    def __init__(self, settings: EngineSettings) -> None:
        self._settings = settings

    def handle(
        self,
        request: IRequest[Any],
        next_delegate: Callable[[], Any],
    ) -> Any:
        if isinstance(request, IValidatableRequest):
            validation_error = request.validate(self._settings.max_query_length)
            if validation_error is not None:
                return Result.failure(validation_error, status_code=400)
        return next_delegate()


class CorpusReadyPipelineBehavior(IPipelineBehavior):
    def __init__(self, state: CorpusIndexState) -> None:
        self._state = state

    def handle(
        self,
        request: IRequest[Any],
        next_delegate: Callable[[], Any],
    ) -> Any:
        if (
            isinstance(request, IRequiresIndexedCorpus)
            and request.requires_indexed_corpus
            and not self._state.is_initialized
        ):
            return Result.failure(
                "Corpus index is not initialized yet.",
                status_code=503,
            )
        return next_delegate()


class TelemetryPipelineBehavior(IPipelineBehavior):
    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger

    def handle(
        self,
        request: IRequest[Any],
        next_delegate: Callable[[], Any],
    ) -> Any:
        start_ns = time.perf_counter_ns()
        req_name = type(request).__name__
        try:
            response = next_delegate()
            elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            self._logger.debug("Handled %s in %.3f ms", req_name, elapsed_ms)
            return response
        except Exception as exc:
            elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            self._logger.error(
                "Unhandled exception in %s after %.3f ms: %s",
                req_name,
                elapsed_ms,
                exc,
                exc_info=True,
            )
            return Result.failure(
                "An unexpected error occurred during request processing.",
                status_code=500,
            )
