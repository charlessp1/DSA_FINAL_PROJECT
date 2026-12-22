from __future__ import annotations

from dataclasses import dataclass

from search_engine.services.dsa.hash_table import CustomHashMap, HashDiagnostics
from search_engine.services.dsa.sorting import merge_sort
from search_engine.services.dsa.tokenizer import AlphaNumericTokenizer, TokenSpan


@dataclass(frozen=True, slots=True)
class IndexedDocumentMeta:
    doc_id: str
    title: str
    raw_content: str
    token_count: int
    unique_token_count: int
    sha256_hex: str


@dataclass(frozen=True, slots=True)
class PostingEntry:
    doc_id: str
    term_frequency: int
    title_frequency: int
    positions: tuple[int, ...]
    char_spans: tuple[tuple[int, int], ...]


class PostingList:
    __slots__ = ("term", "corpus_frequency", "_postings_by_doc")

    def __init__(self, term: str) -> None:
        self.term = term
        self.corpus_frequency: int = 0
        self._postings_by_doc: CustomHashMap[str, PostingEntry] = CustomHashMap(
            initial_capacity=17
        )

    @property
    def document_frequency(self) -> int:
        return len(self._postings_by_doc)

    def add_posting(self, entry: PostingEntry) -> None:
        existing = self._postings_by_doc.get(entry.doc_id)
        if existing is not None:
            self.corpus_frequency -= existing.term_frequency
        self._postings_by_doc[entry.doc_id] = entry
        self.corpus_frequency += entry.term_frequency

    def get_posting(self, doc_id: str) -> PostingEntry | None:
        return self._postings_by_doc.get(doc_id)

    def iter_entries(self) -> list[PostingEntry]:
        return [entry for _, entry in self._postings_by_doc.items()]

    def entries(self) -> list[PostingEntry]:
        return merge_sort(
            self.iter_entries(),
            key=lambda e: e.doc_id,
        )


class PositionalInvertedIndex:
    def __init__(self, tokenizer: AlphaNumericTokenizer | None = None) -> None:
        self._tokenizer = tokenizer or AlphaNumericTokenizer()
        self._index: CustomHashMap[str, PostingList] = CustomHashMap(initial_capacity=1361)
        self._documents: CustomHashMap[str, IndexedDocumentMeta] = CustomHashMap(
            initial_capacity=79
        )
        self._total_tokens: int = 0

    @property
    def document_count(self) -> int:
        return len(self._documents)

    @property
    def vocabulary_size(self) -> int:
        return len(self._index)

    @property
    def total_tokens(self) -> int:
        return self._total_tokens

    @property
    def average_document_length(self) -> float:
        doc_count = len(self._documents)
        return (self._total_tokens / doc_count) if doc_count > 0 else 0.0

    def __contains__(self, term: str) -> bool:
        return term.lower() in self._index

    def clear(self) -> None:
        self._index.clear()
        self._documents.clear()
        self._total_tokens = 0

    def add_document(
        self,
        doc_id: str,
        title: str,
        raw_content: str,
        sha256_hex: str = "",
    ) -> IndexedDocumentMeta:
        all_spans: list[TokenSpan] = self._tokenizer.tokenize_with_spans(raw_content)
        title_tokens = self._tokenizer.tokenize(title)

        title_counts: CustomHashMap[str, int] = CustomHashMap(initial_capacity=37)
        for t_tok in title_tokens:
            prev = title_counts.get(t_tok)
            title_counts[t_tok] = (prev + 1) if prev is not None else 1

        grouped_positions: CustomHashMap[str, list[int]] = CustomHashMap(
            initial_capacity=163
        )
        grouped_spans: CustomHashMap[str, list[tuple[int, int]]] = CustomHashMap(
            initial_capacity=163
        )

        for span in all_spans:
            pos_list = grouped_positions.get(span.term)
            if pos_list is None:
                grouped_positions[span.term] = [span.position]
                grouped_spans[span.term] = [(span.start_char, span.end_char)]
            else:
                pos_list.append(span.position)
                grouped_spans[span.term].append((span.start_char, span.end_char))

        for term, positions in grouped_positions.items():
            spans = grouped_spans[term]
            t_freq = title_counts.get(term) or 0
            posting_entry = PostingEntry(
                doc_id=doc_id,
                term_frequency=len(positions),
                title_frequency=t_freq,
                positions=tuple(positions),
                char_spans=tuple(spans),
            )
            posting_list = self._index.get(term)
            if posting_list is None:
                posting_list = PostingList(term)
                self._index[term] = posting_list
            posting_list.add_posting(posting_entry)

        meta = IndexedDocumentMeta(
            doc_id=doc_id,
            title=title,
            raw_content=raw_content,
            token_count=len(all_spans),
            unique_token_count=len(grouped_positions),
            sha256_hex=sha256_hex,
        )
        self._documents[doc_id] = meta
        self._total_tokens += len(all_spans)
        return meta

    def get_posting_list(self, term: str) -> PostingList | None:
        return self._index.get(term.lower())

    def get_document(self, doc_id: str) -> IndexedDocumentMeta | None:
        return self._documents.get(doc_id)

    def all_documents(self) -> list[IndexedDocumentMeta]:
        return merge_sort(
            (doc for _, doc in self._documents.items()),
            key=lambda d: d.doc_id,
        )

    def vocabulary_frequencies(self) -> list[tuple[str, int]]:
        return [
            (term, plist.corpus_frequency) for term, plist in self._index.items()
        ]

    def count_adjacent_bigram(self, doc_id: str, term_a: str, term_b: str) -> int:
        plist_a = self._index.get(term_a.lower())
        plist_b = self._index.get(term_b.lower())
        if plist_a is None or plist_b is None:
            return 0

        entry_a = plist_a.get_posting(doc_id)
        entry_b = plist_b.get_posting(doc_id)
        if entry_a is None or entry_b is None:
            return 0

        pos_a = entry_a.positions
        pos_b = entry_b.positions
        i = 0
        j = 0
        matches = 0
        len_a = len(pos_a)
        len_b = len(pos_b)

        while i < len_a and j < len_b:
            target = pos_a[i] + 1
            curr_b = pos_b[j]
            if curr_b == target:
                matches += 1
                i += 1
                j += 1
            elif curr_b < target:
                j += 1
            else:
                i += 1

        return matches

    def hash_diagnostics(self) -> HashDiagnostics:
        return self._index.diagnostics()
