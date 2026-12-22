from __future__ import annotations

import time

from search_engine.datas.dtos.search_dtos import (
    AutocorrectResponseDTO,
    TokenCorrectionDTO,
)
from search_engine.datas.models.document_models import CorpusIndexState
from search_engine.infrastructure.middleware.mediator import IRequestHandler
from search_engine.infrastructure.security.error_handling import Result
from search_engine.services.system_events.events import AutocorrectQuery


class AutocorrectAnalyzer:
    def __init__(self, state: CorpusIndexState) -> None:
        self._state = state

    def analyze(self, raw_query: str) -> AutocorrectResponseDTO:
        start_ns = time.perf_counter_ns()

        with self._state.lock:
            spans = self._state.tokenizer.tokenize_with_spans(raw_query)
            vocab_size = self._state.inverted_index.vocabulary_size

            if not spans:
                elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
                return AutocorrectResponseDTO(
                    original_query=raw_query,
                    suggested_query=raw_query,
                    has_correction=False,
                    corrections=(),
                    total_nodes_visited=0,
                    vocabulary_size=vocab_size,
                    latency_ms=round(elapsed_ms, 4),
                )

            rebuilt_tokens: list[str] = []
            corrections: list[TokenCorrectionDTO] = []
            total_visited = 0

            for span in spans:
                token = span.term
                if len(token) < 3 or token in self._state.inverted_index:
                    rebuilt_tokens.append(token)
                    continue

                res_r1 = self._state.bk_tree.search(token, max_distance=1, limit=3)
                visited_for_token = res_r1.nodes_visited
                best_match = res_r1.matches[0] if res_r1.matches else None

                if best_match is None and len(token) >= 5:
                    res_r2 = self._state.bk_tree.search(token, max_distance=2, limit=3)
                    visited_for_token += res_r2.nodes_visited
                    best_match = res_r2.matches[0] if res_r2.matches else None

                total_visited += visited_for_token

                if best_match is not None and best_match.word != token:
                    rebuilt_tokens.append(best_match.word)
                    corrections.append(
                        TokenCorrectionDTO(
                            original_token=token,
                            corrected_token=best_match.word,
                            edit_distance=best_match.edit_distance,
                            corpus_frequency=best_match.frequency,
                            bk_nodes_visited=visited_for_token,
                        )
                    )
                else:
                    rebuilt_tokens.append(token)

        suggested = " ".join(rebuilt_tokens)
        has_corr = len(corrections) > 0
        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0

        return AutocorrectResponseDTO(
            original_query=raw_query,
            suggested_query=suggested if has_corr else raw_query.strip(),
            has_correction=has_corr,
            corrections=tuple(corrections),
            total_nodes_visited=total_visited,
            vocabulary_size=vocab_size,
            latency_ms=round(elapsed_ms, 4),
        )


class AutocorrectHandler(
    IRequestHandler[AutocorrectQuery, Result[AutocorrectResponseDTO]]
):
    def __init__(self, analyzer: AutocorrectAnalyzer) -> None:
        self._analyzer = analyzer

    def handle(self, request: AutocorrectQuery) -> Result[AutocorrectResponseDTO]:
        return Result.success(self._analyzer.analyze(request.query))
