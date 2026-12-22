from __future__ import annotations

import time
from typing import Iterable

from search_engine.datas.dtos.search_dtos import (
    DocumentDetailDTO,
    PagedResult,
    RankingMode,
    SearchHitDTO,
    SearchResponseDTO,
    StandardVerificationCaseDTO,
    StandardVerificationReportDTO,
)
from search_engine.datas.models.document_models import CorpusIndexState
from search_engine.infrastructure.middleware.mediator import IRequestHandler
from search_engine.infrastructure.security.error_handling import Result
from search_engine.services.dsa.hash_table import CustomHashMap
from search_engine.services.dsa.sorting import merge_sort
from search_engine.services.event_handlers.autocorrect_handler import (
    AutocorrectAnalyzer,
)
from search_engine.services.interfaces.contracts import IRankingStrategy
from search_engine.services.system_events.events import (
    GetDocumentDetailQuery,
    RunStandardSuiteQuery,
    UnifiedSearchQuery,
)


class UnifiedSearchHandler(
    IRequestHandler[UnifiedSearchQuery, Result[SearchResponseDTO]]
):
    def __init__(
        self,
        state: CorpusIndexState,
        strategies: Iterable[IRankingStrategy],
        autocorrect: AutocorrectAnalyzer,
    ) -> None:
        self._state = state
        self._strategy_map: dict[RankingMode, IRankingStrategy] = {
            strategy.mode: strategy for strategy in strategies
        }
        self._autocorrect = autocorrect

    def handle(self, request: UnifiedSearchQuery) -> Result[SearchResponseDTO]:
        start_ns = time.perf_counter_ns()
        req = request.request

        strategy = self._strategy_map.get(req.mode)
        if strategy is None:
            return Result.failure(
                f"No ranking strategy registered for {req.mode}",
                status_code=400,
            )

        with self._state.lock:
            query_tokens = self._state.tokenizer.tokenize(req.query)
            autocorrect_dto = self._autocorrect.analyze(req.query)

            if not query_tokens:
                empty_paged: PagedResult[SearchHitDTO] = PagedResult(
                    items=(),
                    total_count=0,
                    page=req.page,
                    page_size=req.page_size,
                )
                elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
                return Result.success(
                    SearchResponseDTO(
                        query=req.query,
                        normalized_tokens=(),
                        mode=req.mode,
                        results=empty_paged,
                        autocorrect=autocorrect_dto,
                        latency_ms=round(elapsed_ms, 4),
                    )
                )

            all_hits = strategy.rank_documents(query_tokens, self._state.inverted_index)

        start_idx = (req.page - 1) * req.page_size
        end_idx = start_idx + req.page_size
        paged_items = tuple(all_hits[start_idx:end_idx])

        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
        return Result.success(
            SearchResponseDTO(
                query=req.query,
                normalized_tokens=tuple(query_tokens),
                mode=req.mode,
                results=PagedResult(
                    items=paged_items,
                    total_count=len(all_hits),
                    page=req.page,
                    page_size=req.page_size,
                ),
                autocorrect=autocorrect_dto,
                latency_ms=round(elapsed_ms, 4),
            )
        )


class GetDocumentDetailHandler(
    IRequestHandler[GetDocumentDetailQuery, Result[DocumentDetailDTO]]
):
    def __init__(
        self,
        state: CorpusIndexState,
        strategies: Iterable[IRankingStrategy],
    ) -> None:
        self._state = state
        self._strategy_map: dict[RankingMode, IRankingStrategy] = {
            s.mode: s for s in strategies
        }

    def handle(self, request: GetDocumentDetailQuery) -> Result[DocumentDetailDTO]:
        with self._state.lock:
            doc = self._state.inverted_index.get_document(request.doc_id)
            if doc is None:
                return Result.failure(
                    f"Document '{request.doc_id}' was not found.",
                    status_code=404,
                )

            query_tokens = self._state.tokenizer.tokenize(request.query)
            spans: list[tuple[int, int]] = []
            seen_terms: CustomHashMap[str, bool] = CustomHashMap(initial_capacity=17)
            for tok in query_tokens:
                if tok in seen_terms:
                    continue
                seen_terms[tok] = True
                plist = self._state.inverted_index.get_posting_list(tok)
                if plist is not None:
                    entry = plist.get_posting(doc.doc_id)
                    if entry is not None:
                        spans.extend(entry.char_spans)

            ordered_spans = tuple(merge_sort(spans, key=lambda sp: sp[0]))
            strategy = self._strategy_map.get(request.mode)
            breakdown = (
                strategy.explain_document(
                    doc.doc_id, query_tokens, self._state.inverted_index
                )
                if strategy is not None and query_tokens
                else ()
            )

            return Result.success(
                DocumentDetailDTO(
                    doc_id=doc.doc_id,
                    title=doc.title,
                    raw_content=doc.raw_content,
                    token_count=doc.token_count,
                    unique_token_count=doc.unique_token_count,
                    sha256_hex=doc.sha256_hex,
                    highlight_spans=ordered_spans,
                    term_breakdown=breakdown,
                )
            )


class RunStandardSuiteHandler(
    IRequestHandler[RunStandardSuiteQuery, Result[StandardVerificationReportDTO]]
):
    SEARCH_CASES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
        (
            "dijkstra",
            "doc10_dijkstra_shortest_path.txt",
            ("doc24_routing_protocols.txt", "doc06_heaps_priority_queues.txt"),
        ),
        (
            "binary search",
            "doc08_binary_search_algorithm.txt",
            ("doc04_binary_search_trees.txt", "doc09_graph_traversal_bfs_dfs.txt"),
        ),
        (
            "cache memory",
            "doc15_cache_memory_hierarchy.txt",
            ("doc20_virtual_memory_paging.txt", "doc14_cpu_architecture_pipelining.txt"),
        ),
        (
            "inverted index",
            "doc28_search_engines_inverted_index.txt",
            ("doc03_hash_tables.txt", "doc27_relational_databases_sql.txt"),
        ),
        (
            "microcontroller",
            "doc13_microcontrollers_and_arduino.txt",
            ("doc17_fpga_and_verilog.txt",),
        ),
    )

    AUTOCOMPLETE_CASES: tuple[tuple[str, tuple[str, ...]], ...] = (
        ("alg", ("algorithms", "algorithm", "algebra")),
        ("bin", ("binary",)),
        ("net", ("network", "networks", "networking")),
        ("mem", ("memory", "memoization")),
    )

    AUTOCORRECT_CASES: tuple[tuple[str, str, int], ...] = (
        ("algoritm", "algorithm", 1),
        ("dijksta", "dijkstra", 1),
        ("binaary", "binary", 1),
        ("microcontroler", "microcontroller", 1),
        ("databse", "database", 1),
        ("compilor", "compiler", 1),
        ("netwrok", "network", 2),
    )

    def __init__(
        self,
        state: CorpusIndexState,
        tfidf_strategy: IRankingStrategy,
        autocorrect: AutocorrectAnalyzer,
    ) -> None:
        self._state = state
        self._tfidf = tfidf_strategy
        self._autocorrect = autocorrect

    def handle(
        self, request: RunStandardSuiteQuery
    ) -> Result[StandardVerificationReportDTO]:
        suite_start = time.perf_counter_ns()
        results: list[StandardVerificationCaseDTO] = []

        with self._state.lock:
            for query_str, expected_top1, expected_others in self.SEARCH_CASES:
                t0 = time.perf_counter_ns()
                tokens = self._state.tokenizer.tokenize(query_str)
                hits = self._tfidf.rank_documents(tokens, self._state.inverted_index)
                dt = (time.perf_counter_ns() - t0) / 1_000_000.0

                top_docs = [h.doc_id for h in hits[: 1 + len(expected_others)]]
                top1_ok = bool(top_docs) and top_docs[0] == expected_top1
                others_ok = all(exp in top_docs[1:] for exp in expected_others)
                passed = top1_ok and others_ok

                expected_desc = f"#1 {expected_top1}; Top: {', '.join(expected_others)}"
                actual_desc = (
                    f"#1 {top_docs[0]}; Top: {', '.join(top_docs[1:])}"
                    if top_docs
                    else "No results"
                )
                results.append(
                    StandardVerificationCaseDTO(
                        category="SEARCH & RANKING",
                        input_text=query_str,
                        expected=expected_desc,
                        actual=actual_desc,
                        passed=passed,
                        latency_ms=round(dt, 4),
                    )
                )

            for prefix, expected_words in self.AUTOCOMPLETE_CASES:
                t0 = time.perf_counter_ns()
                suggestions = self._state.prefix_trie.suggest(prefix, limit=5)
                dt = (time.perf_counter_ns() - t0) / 1_000_000.0

                actual_words = tuple(w for w, _ in suggestions)
                passed = actual_words == expected_words
                results.append(
                    StandardVerificationCaseDTO(
                        category="AUTOCOMPLETE (TRIE)",
                        input_text=prefix,
                        expected=", ".join(expected_words),
                        actual=", ".join(actual_words),
                        passed=passed,
                        latency_ms=round(dt, 4),
                    )
                )

            for typo, expected_word, expected_ed in self.AUTOCORRECT_CASES:
                t0 = time.perf_counter_ns()
                corr = self._autocorrect.analyze(typo)
                dt = (time.perf_counter_ns() - t0) / 1_000_000.0

                if corr.corrections:
                    first = corr.corrections[0]
                    actual_word = first.corrected_token
                    actual_ed = first.edit_distance
                else:
                    actual_word = corr.suggested_query
                    actual_ed = 0

                passed = (actual_word == expected_word) and (actual_ed == expected_ed)
                results.append(
                    StandardVerificationCaseDTO(
                        category="AUTOCORRECT (BK-TREE + DP)",
                        input_text=typo,
                        expected=f"{expected_word} (ED:{expected_ed})",
                        actual=f"{actual_word} (ED:{actual_ed})",
                        passed=passed,
                        latency_ms=round(dt, 4),
                    )
                )

        passed_count = sum(1 for c in results if c.passed)
        total_ms = (time.perf_counter_ns() - suite_start) / 1_000_000.0
        return Result.success(
            StandardVerificationReportDTO(
                all_passed=(passed_count == len(results)),
                passed_count=passed_count,
                total_count=len(results),
                cases=tuple(results),
                total_duration_ms=round(total_ms, 4),
            )
        )
