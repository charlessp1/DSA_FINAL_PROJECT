from __future__ import annotations

from abc import ABC, abstractmethod

from search_engine.datas.dtos.search_dtos import (
    RankingMode,
    SearchHitDTO,
    TermContributionDTO,
)
from search_engine.services.dsa.inverted_index import PositionalInvertedIndex


class IRankingStrategy(ABC):
    @property
    @abstractmethod
    def mode(self) -> RankingMode:
        raise NotImplementedError

    @abstractmethod
    def rank_documents(
        self,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> list[SearchHitDTO]:
        raise NotImplementedError

    @abstractmethod
    def explain_document(
        self,
        doc_id: str,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> tuple[TermContributionDTO, ...]:
        raise NotImplementedError


class ISnippetGenerator(ABC):
    @abstractmethod
    def build_snippet(
        self,
        raw_content: str,
        highlight_spans: list[tuple[int, int]],
        max_chars: int = 190,
    ) -> str:
        raise NotImplementedError
