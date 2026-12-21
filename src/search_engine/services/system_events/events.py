from __future__ import annotations

from dataclasses import dataclass

from search_engine.datas.dtos.search_dtos import (
    AutocompleteResponseDTO,
    AutocorrectResponseDTO,
    CorpusStatsDTO,
    DocumentDetailDTO,
    RankingMode,
    SearchRequest,
    SearchResponseDTO,
    StandardVerificationReportDTO,
)
from search_engine.infrastructure.middleware.mediator import IRequest
from search_engine.infrastructure.security.error_handling import Result


@dataclass(frozen=True, slots=True)
class IndexCorpusCommand(IRequest[Result[CorpusStatsDTO]]):
    force_rebuild: bool = False


@dataclass(frozen=True, slots=True)
class GetCorpusStatsQuery(IRequest[Result[CorpusStatsDTO]]):
    @property
    def requires_indexed_corpus(self) -> bool:
        return True


@dataclass(frozen=True, slots=True)
class UnifiedSearchQuery(IRequest[Result[SearchResponseDTO]]):
    request: SearchRequest

    @property
    def requires_indexed_corpus(self) -> bool:
        return True

    def validate(self, max_query_length: int) -> str | None:
        if len(self.request.query) > max_query_length:
            return f"Query exceeds maximum length of {max_query_length} characters."
        if self.request.page < 1:
            return "Page number must be >= 1."
        if not (1 <= self.request.page_size <= 100):
            return "Page size must be between 1 and 100."
        return None


@dataclass(frozen=True, slots=True)
class AutocompleteQuery(IRequest[Result[AutocompleteResponseDTO]]):
    raw_input: str
    limit: int = 8

    @property
    def requires_indexed_corpus(self) -> bool:
        return True

    def validate(self, max_query_length: int) -> str | None:
        if len(self.raw_input) > max_query_length:
            return f"Input exceeds maximum length of {max_query_length} characters."
        if not (1 <= self.limit <= 30):
            return "Suggestion limit must be between 1 and 30."
        return None


@dataclass(frozen=True, slots=True)
class AutocorrectQuery(IRequest[Result[AutocorrectResponseDTO]]):
    query: str

    @property
    def requires_indexed_corpus(self) -> bool:
        return True

    def validate(self, max_query_length: int) -> str | None:
        if len(self.query) > max_query_length:
            return f"Query exceeds maximum length of {max_query_length} characters."
        return None


@dataclass(frozen=True, slots=True)
class GetDocumentDetailQuery(IRequest[Result[DocumentDetailDTO]]):
    doc_id: str
    query: str = ""
    mode: RankingMode = RankingMode.TF_IDF

    @property
    def requires_indexed_corpus(self) -> bool:
        return True

    def validate(self, max_query_length: int) -> str | None:
        if not self.doc_id.strip():
            return "doc_id is required."
        if len(self.query) > max_query_length:
            return f"Query exceeds maximum length of {max_query_length} characters."
        return None


@dataclass(frozen=True, slots=True)
class RunStandardSuiteQuery(IRequest[Result[StandardVerificationReportDTO]]):
    @property
    def requires_indexed_corpus(self) -> bool:
        return True
