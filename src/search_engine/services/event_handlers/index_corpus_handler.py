from __future__ import annotations

import logging
import time

from search_engine.datas.dtos.search_dtos import CorpusStatsDTO
from search_engine.datas.models.document_models import CorpusIndexState
from search_engine.infrastructure.middleware.mediator import IRequestHandler
from search_engine.infrastructure.security.error_handling import Result
from search_engine.infrastructure.storage.corpus_repository import (
    FileSystemCorpusRepository,
)
from search_engine.services.dsa import BKTree, PositionalInvertedIndex, PrefixTrie
from search_engine.services.system_events.events import (
    GetCorpusStatsQuery,
    IndexCorpusCommand,
)


def build_corpus_stats_dto(state: CorpusIndexState) -> CorpusStatsDTO:
    idx = state.inverted_index
    diag = idx.hash_diagnostics()
    return CorpusStatsDTO(
        document_count=idx.document_count,
        total_tokens=idx.total_tokens,
        vocabulary_size=idx.vocabulary_size,
        avg_document_length=round(idx.average_document_length, 2),
        trie_node_count=state.prefix_trie.node_count,
        bk_tree_size=len(state.bk_tree),
        hash_bucket_capacity=diag.bucket_capacity,
        hash_occupied_buckets=diag.occupied_buckets,
        hash_collision_chains=diag.collision_chains,
        hash_max_chain_length=diag.max_chain_length,
        hash_load_factor=diag.load_factor,
        index_build_ms=round(state.last_build_ms, 3),
        corpus_fingerprint=state.corpus_fingerprint,
        dataset_path=state.dataset_path,
    )


class IndexCorpusHandler(IRequestHandler[IndexCorpusCommand, Result[CorpusStatsDTO]]):
    def __init__(
        self,
        state: CorpusIndexState,
        repository: FileSystemCorpusRepository,
        logger: logging.Logger,
    ) -> None:
        self._state = state
        self._repository = repository
        self._logger = logger

    def handle(self, request: IndexCorpusCommand) -> Result[CorpusStatsDTO]:
        with self._state.lock:
            if self._state.is_initialized and not request.force_rebuild:
                return Result.success(build_corpus_stats_dto(self._state))

            start_ns = time.perf_counter_ns()
            documents, fingerprint = self._repository.load_all_documents()

            new_index = PositionalInvertedIndex(tokenizer=self._state.tokenizer)
            new_trie = PrefixTrie()
            new_bk = BKTree()

            for doc in documents:
                new_index.add_document(
                    doc_id=doc.doc_id,
                    title=doc.title,
                    raw_content=doc.raw_content,
                    sha256_hex=doc.sha256_hex,
                )

            for word, corpus_freq in new_index.vocabulary_frequencies():
                new_trie.insert(word, corpus_freq)
                new_bk.insert(word, corpus_freq)

            build_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0

            self._state.inverted_index = new_index
            self._state.prefix_trie = new_trie
            self._state.bk_tree = new_bk
            self._state.corpus_fingerprint = fingerprint
            self._state.dataset_path = str(self._repository.dataset_dir)
            self._state.last_build_ms = build_ms
            self._state.is_initialized = True

            stats = build_corpus_stats_dto(self._state)
            self._logger.info(
                "Indexed %d documents (%d tokens, %d unique vocab) in %.2f ms",
                stats.document_count,
                stats.total_tokens,
                stats.vocabulary_size,
                stats.index_build_ms,
            )
            return Result.success(stats)


class GetCorpusStatsHandler(IRequestHandler[GetCorpusStatsQuery, Result[CorpusStatsDTO]]):
    def __init__(self, state: CorpusIndexState) -> None:
        self._state = state

    def handle(self, request: GetCorpusStatsQuery) -> Result[CorpusStatsDTO]:
        with self._state.lock:
            return Result.success(build_corpus_stats_dto(self._state))
