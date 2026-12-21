from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock

from search_engine.services.dsa import (
    AlphaNumericTokenizer,
    BKTree,
    PositionalInvertedIndex,
    PrefixTrie,
)


@dataclass(frozen=True, slots=True)
class RawCorpusDocument:
    doc_id: str
    title: str
    raw_content: str
    file_path: str
    sha256_hex: str


@dataclass(slots=True)
class CorpusIndexState:
    tokenizer: AlphaNumericTokenizer = field(default_factory=AlphaNumericTokenizer)
    inverted_index: PositionalInvertedIndex = field(
        default_factory=PositionalInvertedIndex
    )
    prefix_trie: PrefixTrie = field(default_factory=PrefixTrie)
    bk_tree: BKTree = field(default_factory=BKTree)
    is_initialized: bool = False
    corpus_fingerprint: str = ""
    dataset_path: str = ""
    last_build_ms: float = 0.0
    lock: RLock = field(default_factory=RLock)
