from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Generic, TypeVar

T = TypeVar("T")


class RankingMode(str, Enum):
    TF_IDF = "TF_IDF"
    BM25 = "BM25"
    HYBRID = "HYBRID"


@dataclass(frozen=True, slots=True)
class PagedResult(Generic[T]):
    items: tuple[T, ...]
    total_count: int
    page: int
    page_size: int


@dataclass(frozen=True, slots=True)
class SearchRequest:
    query: str
    mode: RankingMode = RankingMode.TF_IDF
    page: int = 1
    page_size: int = 15


@dataclass(frozen=True, slots=True)
class TermContributionDTO:
    term: str
    term_frequency: int
    title_frequency: int
    normalized_tf: float
    document_frequency: int
    idf: float
    term_score: float
    positions: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class SearchHitDTO:
    rank: int
    doc_id: str
    title: str
    score: float
    matched_terms: tuple[str, ...]
    query_term_count: int
    token_count: int
    snippet: str
    term_breakdown: tuple[TermContributionDTO, ...]


@dataclass(frozen=True, slots=True)
class TokenCorrectionDTO:
    original_token: str
    corrected_token: str
    edit_distance: int
    corpus_frequency: int
    bk_nodes_visited: int


@dataclass(frozen=True, slots=True)
class AutocorrectResponseDTO:
    original_query: str
    suggested_query: str
    has_correction: bool
    corrections: tuple[TokenCorrectionDTO, ...]
    total_nodes_visited: int
    vocabulary_size: int
    latency_ms: float


@dataclass(frozen=True, slots=True)
class AutocompleteSuggestionDTO:
    word: str
    completed_query: str
    frequency: int


@dataclass(frozen=True, slots=True)
class AutocompleteResponseDTO:
    raw_input: str
    active_prefix: str
    suggestions: tuple[AutocompleteSuggestionDTO, ...]
    latency_ms: float


@dataclass(frozen=True, slots=True)
class SearchResponseDTO:
    query: str
    normalized_tokens: tuple[str, ...]
    mode: RankingMode
    results: PagedResult[SearchHitDTO]
    autocorrect: AutocorrectResponseDTO
    latency_ms: float


@dataclass(frozen=True, slots=True)
class DocumentDetailDTO:
    doc_id: str
    title: str
    raw_content: str
    token_count: int
    unique_token_count: int
    sha256_hex: str
    highlight_spans: tuple[tuple[int, int], ...]
    term_breakdown: tuple[TermContributionDTO, ...]


@dataclass(frozen=True, slots=True)
class CorpusStatsDTO:
    document_count: int
    total_tokens: int
    vocabulary_size: int
    avg_document_length: float
    trie_node_count: int
    bk_tree_size: int
    hash_bucket_capacity: int
    hash_occupied_buckets: int
    hash_collision_chains: int
    hash_max_chain_length: int
    hash_load_factor: float
    index_build_ms: float
    corpus_fingerprint: str
    dataset_path: str


@dataclass(frozen=True, slots=True)
class StandardVerificationCaseDTO:
    category: str
    input_text: str
    expected: str
    actual: str
    passed: bool
    latency_ms: float


@dataclass(frozen=True, slots=True)
class StandardVerificationReportDTO:
    all_passed: bool
    passed_count: int
    total_count: int
    cases: tuple[StandardVerificationCaseDTO, ...]
    total_duration_ms: float
