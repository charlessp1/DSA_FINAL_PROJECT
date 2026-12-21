from __future__ import annotations

import time

from search_engine.datas.dtos.search_dtos import (
    AutocompleteResponseDTO,
    AutocompleteSuggestionDTO,
)
from search_engine.datas.models.document_models import CorpusIndexState
from search_engine.infrastructure.middleware.mediator import IRequestHandler
from search_engine.infrastructure.security.error_handling import Result
from search_engine.services.system_events.events import AutocompleteQuery


class AutocompleteHandler(
    IRequestHandler[AutocompleteQuery, Result[AutocompleteResponseDTO]]
):
    def __init__(self, state: CorpusIndexState) -> None:
        self._state = state

    def handle(self, request: AutocompleteQuery) -> Result[AutocompleteResponseDTO]:
        start_ns = time.perf_counter_ns()
        raw = request.raw_input

        if not raw or not raw[-1].isalnum():
            elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            return Result.success(
                AutocompleteResponseDTO(
                    raw_input=raw,
                    active_prefix="",
                    suggestions=(),
                    latency_ms=round(elapsed_ms, 4),
                )
            )

        with self._state.lock:
            spans = self._state.tokenizer.tokenize_with_spans(raw)
            if not spans:
                elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
                return Result.success(
                    AutocompleteResponseDTO(
                        raw_input=raw,
                        active_prefix="",
                        suggestions=(),
                        latency_ms=round(elapsed_ms, 4),
                    )
                )

            last_span = spans[-1]
            active_prefix = last_span.term
            leading_context = raw[: last_span.start_char]

            matches = self._state.prefix_trie.suggest(
                active_prefix,
                limit=request.limit,
            )

        suggestions = tuple(
            AutocompleteSuggestionDTO(
                word=word,
                completed_query=f"{leading_context}{word}",
                frequency=freq,
            )
            for word, freq in matches
        )
        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0

        return Result.success(
            AutocompleteResponseDTO(
                raw_input=raw,
                active_prefix=active_prefix,
                suggestions=suggestions,
                latency_ms=round(elapsed_ms, 4),
            )
        )
