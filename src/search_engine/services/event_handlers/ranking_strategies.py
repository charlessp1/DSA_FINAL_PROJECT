from __future__ import annotations

import math

from search_engine.datas.dtos.search_dtos import (
    RankingMode,
    SearchHitDTO,
    TermContributionDTO,
)
from search_engine.services.dsa.hash_table import CustomHashMap
from search_engine.services.dsa.inverted_index import PositionalInvertedIndex
from search_engine.services.dsa.sorting import merge_sort
from search_engine.services.interfaces.contracts import (
    IRankingStrategy,
    ISnippetGenerator,
)


class WindowSnippetGenerator(ISnippetGenerator):
    def build_snippet(
        self,
        raw_content: str,
        highlight_spans: list[tuple[int, int]],
        max_chars: int = 190,
    ) -> str:
        first_nl = raw_content.find("\n")
        body_offset = (first_nl + 1) if first_nl >= 0 else 0
        body_raw = raw_content[body_offset:].lstrip()
        shift = len(raw_content) - len(body_raw)

        body_clean = body_raw.replace("\n", " ")
        if not body_clean.strip():
            body_clean = raw_content.replace("\n", " ").strip()
            shift = 0

        if len(body_clean) <= max_chars:
            return " ".join(body_clean.split())

        body_spans = [
            (s - shift, e - shift) for s, e in highlight_spans if (s - shift) >= 0
        ]
        if not body_spans:
            clipped = " ".join(body_clean[:max_chars].split()).rsplit(" ", 1)[0]
            return f"{clipped}..."

        first_start = body_spans[0][0]
        center = min(first_start, len(body_clean) - 1)
        half = max_chars // 2
        start = max(0, center - half)
        end = min(len(body_clean), start + max_chars)

        if start > 0:
            space_idx = body_clean.find(" ", start)
            if 0 <= space_idx < start + 24:
                start = space_idx + 1
        if end < len(body_clean):
            rspace = body_clean.rfind(" ", start, end)
            if rspace > start + 40:
                end = rspace

        excerpt = " ".join(body_clean[start:end].split())
        prefix = "..." if start > 0 else ""
        suffix = "..." if end < len(body_clean) else ""
        return f"{prefix}{excerpt}{suffix}"


def _dedupe_preserve_order(tokens: list[str]) -> tuple[list[str], CustomHashMap[str, int]]:
    unique: list[str] = []
    counts: CustomHashMap[str, int] = CustomHashMap(initial_capacity=17)
    for tok in tokens:
        prev = counts.get(tok)
        if prev is None:
            unique.append(tok)
            counts[tok] = 1
        else:
            counts[tok] = prev + 1
    return unique, counts


class NormalizedTfIdfRankingStrategy(IRankingStrategy):
    def __init__(self, snippet_generator: ISnippetGenerator | None = None) -> None:
        self._snippets = snippet_generator or WindowSnippetGenerator()

    @property
    def mode(self) -> RankingMode:
        return RankingMode.TF_IDF

    def explain_document(
        self,
        doc_id: str,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> tuple[TermContributionDTO, ...]:
        doc_meta = index.get_document(doc_id)
        if doc_meta is None or doc_meta.token_count == 0 or not query_tokens:
            return ()

        unique_terms, q_counts = _dedupe_preserve_order(query_tokens)
        total_docs = index.document_count
        contributions: list[TermContributionDTO] = []

        for term in unique_terms:
            plist = index.get_posting_list(term)
            if plist is None:
                continue
            entry = plist.get_posting(doc_id)
            if entry is None:
                continue

            df = plist.document_frequency
            idf = math.log(total_docs / df) if df > 0 else 0.0
            norm_tf = entry.term_frequency / doc_meta.token_count
            q_mult = q_counts.get(term) or 1
            term_score = q_mult * norm_tf * idf

            contributions.append(
                TermContributionDTO(
                    term=term,
                    term_frequency=entry.term_frequency,
                    title_frequency=entry.title_frequency,
                    normalized_tf=round(norm_tf, 6),
                    document_frequency=df,
                    idf=round(idf, 6),
                    term_score=round(term_score, 6),
                    positions=entry.positions,
                )
            )
        return tuple(contributions)

    def _score_documents(
        self,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> tuple[
        list[tuple[str, float, list[str], list[tuple[int, int]], list[TermContributionDTO]]],
        int,
    ]:
        if not query_tokens or index.document_count == 0:
            return [], 0

        unique_terms, q_counts = _dedupe_preserve_order(query_tokens)
        total_docs = index.document_count

        doc_scores: CustomHashMap[str, float] = CustomHashMap(initial_capacity=79)
        doc_matched_terms: CustomHashMap[str, list[str]] = CustomHashMap(
            initial_capacity=79
        )
        doc_spans: CustomHashMap[str, list[tuple[int, int]]] = CustomHashMap(
            initial_capacity=79
        )
        doc_breakdowns: CustomHashMap[str, list[TermContributionDTO]] = CustomHashMap(
            initial_capacity=79
        )

        for term in unique_terms:
            plist = index.get_posting_list(term)
            if plist is None or plist.document_frequency == 0:
                continue

            df = plist.document_frequency
            idf = math.log(total_docs / df)
            q_mult = q_counts.get(term) or 1

            for entry in plist.iter_entries():
                doc_meta = index.get_document(entry.doc_id)
                if doc_meta is None or doc_meta.token_count == 0:
                    continue

                norm_tf = entry.term_frequency / doc_meta.token_count
                delta = q_mult * norm_tf * idf

                contrib = TermContributionDTO(
                    term=term,
                    term_frequency=entry.term_frequency,
                    title_frequency=entry.title_frequency,
                    normalized_tf=round(norm_tf, 6),
                    document_frequency=df,
                    idf=round(idf, 6),
                    term_score=round(delta, 6),
                    positions=entry.positions,
                )

                prev_score = doc_scores.get(entry.doc_id)
                doc_scores[entry.doc_id] = (prev_score + delta) if prev_score is not None else delta

                matched = doc_matched_terms.get(entry.doc_id)
                if matched is None:
                    doc_matched_terms[entry.doc_id] = [term]
                    doc_spans[entry.doc_id] = list(entry.char_spans)
                    doc_breakdowns[entry.doc_id] = [contrib]
                else:
                    matched.append(term)
                    doc_spans[entry.doc_id].extend(entry.char_spans)
                    doc_breakdowns[entry.doc_id].append(contrib)

        raw_candidates = [
            (
                doc_id,
                score,
                doc_matched_terms[doc_id],
                doc_spans[doc_id],
                doc_breakdowns[doc_id],
            )
            for doc_id, score in doc_scores.items()
            if score > 0.0
        ]
        return raw_candidates, len(unique_terms)

    def rank_documents(
        self,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> list[SearchHitDTO]:
        raw_candidates, query_term_count = self._score_documents(query_tokens, index)
        if not raw_candidates:
            return []

        ordered = merge_sort(
            raw_candidates,
            key=lambda item: (-round(item[1], 12), -len(item[2]), item[0]),
        )

        hits: list[SearchHitDTO] = []
        for rank_idx, (doc_id, score, matched_terms, raw_spans, breakdown) in enumerate(
            ordered, start=1
        ):
            doc_meta = index.get_document(doc_id)
            if doc_meta is None:
                continue
            spans = merge_sort(raw_spans, key=lambda sp: sp[0])
            snippet = self._snippets.build_snippet(doc_meta.raw_content, spans)

            hits.append(
                SearchHitDTO(
                    rank=rank_idx,
                    doc_id=doc_id,
                    title=doc_meta.title,
                    score=round(score, 6),
                    matched_terms=tuple(matched_terms),
                    query_term_count=query_term_count,
                    token_count=doc_meta.token_count,
                    snippet=snippet,
                    term_breakdown=tuple(breakdown),
                )
            )

        return hits


class OkapiBm25RankingStrategy(IRankingStrategy):
    def __init__(
        self,
        k1: float = 1.5,
        b: float = 0.75,
        snippet_generator: ISnippetGenerator | None = None,
    ) -> None:
        self._k1 = k1
        self._b = b
        self._snippets = snippet_generator or WindowSnippetGenerator()

    @property
    def mode(self) -> RankingMode:
        return RankingMode.BM25

    def _bm25_idf(self, total_docs: int, df: int) -> float:
        return math.log(1.0 + (total_docs - df + 0.5) / (df + 0.5))

    def explain_document(
        self,
        doc_id: str,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> tuple[TermContributionDTO, ...]:
        doc_meta = index.get_document(doc_id)
        if doc_meta is None or doc_meta.token_count == 0 or not query_tokens:
            return ()

        unique_terms, _ = _dedupe_preserve_order(query_tokens)
        total_docs = index.document_count
        avgdl = index.average_document_length or 1.0
        dl = doc_meta.token_count
        contributions: list[TermContributionDTO] = []

        for term in unique_terms:
            plist = index.get_posting_list(term)
            if plist is None:
                continue
            entry = plist.get_posting(doc_id)
            if entry is None:
                continue

            df = plist.document_frequency
            idf = self._bm25_idf(total_docs, df)
            tf = entry.term_frequency
            denom = tf + self._k1 * (1.0 - self._b + self._b * (dl / avgdl))
            term_score = idf * ((tf * (self._k1 + 1.0)) / denom)

            contributions.append(
                TermContributionDTO(
                    term=term,
                    term_frequency=tf,
                    title_frequency=entry.title_frequency,
                    normalized_tf=round(tf / dl, 6),
                    document_frequency=df,
                    idf=round(idf, 6),
                    term_score=round(term_score, 6),
                    positions=entry.positions,
                )
            )
        return tuple(contributions)

    def rank_documents(
        self,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> list[SearchHitDTO]:
        if not query_tokens or index.document_count == 0:
            return []

        unique_terms, _ = _dedupe_preserve_order(query_tokens)
        total_docs = index.document_count
        avgdl = index.average_document_length or 1.0

        doc_scores: CustomHashMap[str, float] = CustomHashMap(initial_capacity=79)
        doc_matched: CustomHashMap[str, list[str]] = CustomHashMap(initial_capacity=79)
        doc_spans: CustomHashMap[str, list[tuple[int, int]]] = CustomHashMap(
            initial_capacity=79
        )
        doc_breakdowns: CustomHashMap[str, list[TermContributionDTO]] = CustomHashMap(
            initial_capacity=79
        )

        for term in unique_terms:
            plist = index.get_posting_list(term)
            if plist is None or plist.document_frequency == 0:
                continue
            df = plist.document_frequency
            idf = self._bm25_idf(total_docs, df)

            for entry in plist.iter_entries():
                doc_meta = index.get_document(entry.doc_id)
                if doc_meta is None or doc_meta.token_count == 0:
                    continue
                dl = doc_meta.token_count
                tf = entry.term_frequency
                denom = tf + self._k1 * (1.0 - self._b + self._b * (dl / avgdl))
                delta = idf * ((tf * (self._k1 + 1.0)) / denom)

                contrib = TermContributionDTO(
                    term=term,
                    term_frequency=tf,
                    title_frequency=entry.title_frequency,
                    normalized_tf=round(tf / dl, 6),
                    document_frequency=df,
                    idf=round(idf, 6),
                    term_score=round(delta, 6),
                    positions=entry.positions,
                )

                prev = doc_scores.get(entry.doc_id)
                doc_scores[entry.doc_id] = (prev + delta) if prev is not None else delta

                matched = doc_matched.get(entry.doc_id)
                if matched is None:
                    doc_matched[entry.doc_id] = [term]
                    doc_spans[entry.doc_id] = list(entry.char_spans)
                    doc_breakdowns[entry.doc_id] = [contrib]
                else:
                    matched.append(term)
                    doc_spans[entry.doc_id].extend(entry.char_spans)
                    doc_breakdowns[entry.doc_id].append(contrib)

        candidates = [
            (doc_id, score, len(doc_matched[doc_id]))
            for doc_id, score in doc_scores.items()
            if score > 0.0
        ]
        ordered = merge_sort(
            candidates,
            key=lambda item: (-round(item[1], 12), -item[2], item[0]),
        )

        hits: list[SearchHitDTO] = []
        for rank_idx, (doc_id, score, _) in enumerate(ordered, start=1):
            doc_meta = index.get_document(doc_id)
            if doc_meta is None:
                continue
            spans = merge_sort(doc_spans[doc_id], key=lambda sp: sp[0])
            hits.append(
                SearchHitDTO(
                    rank=rank_idx,
                    doc_id=doc_id,
                    title=doc_meta.title,
                    score=round(score, 6),
                    matched_terms=tuple(doc_matched[doc_id]),
                    query_term_count=len(unique_terms),
                    token_count=doc_meta.token_count,
                    snippet=self._snippets.build_snippet(doc_meta.raw_content, spans),
                    term_breakdown=tuple(doc_breakdowns[doc_id]),
                )
            )
        return hits


class HybridPhraseRankingStrategy(IRankingStrategy):
    def __init__(self, snippet_generator: ISnippetGenerator | None = None) -> None:
        self._snippets = snippet_generator or WindowSnippetGenerator()
        self._base = NormalizedTfIdfRankingStrategy(self._snippets)

    @property
    def mode(self) -> RankingMode:
        return RankingMode.HYBRID

    def explain_document(
        self,
        doc_id: str,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> tuple[TermContributionDTO, ...]:
        return self._base.explain_document(doc_id, query_tokens, index)

    def rank_documents(
        self,
        query_tokens: list[str],
        index: PositionalInvertedIndex,
    ) -> list[SearchHitDTO]:
        raw_candidates, query_term_count = self._base._score_documents(
            query_tokens, index
        )
        if not raw_candidates:
            return []

        boosted: list[
            tuple[
                str,
                float,
                list[str],
                list[tuple[int, int]],
                list[TermContributionDTO],
            ]
        ] = []
        for doc_id, raw_score, matched_terms, raw_spans, breakdown in raw_candidates:
            phrase_hits = 0
            for idx in range(len(query_tokens) - 1):
                phrase_hits += index.count_adjacent_bigram(
                    doc_id, query_tokens[idx], query_tokens[idx + 1]
                )
            title_hits = sum(t.title_frequency for t in breakdown)
            multiplier = 1.0 + (0.18 * phrase_hits) + (0.08 * title_hits)
            boosted.append(
                (doc_id, raw_score * multiplier, matched_terms, raw_spans, breakdown)
            )

        ordered = merge_sort(
            boosted,
            key=lambda item: (-round(item[1], 12), -len(item[2]), item[0]),
        )

        final_hits: list[SearchHitDTO] = []
        for rank_idx, (doc_id, new_score, matched_terms, raw_spans, breakdown) in enumerate(
            ordered, start=1
        ):
            doc_meta = index.get_document(doc_id)
            if doc_meta is None:
                continue
            spans = merge_sort(raw_spans, key=lambda sp: sp[0])
            snippet = self._snippets.build_snippet(doc_meta.raw_content, spans)
            final_hits.append(
                SearchHitDTO(
                    rank=rank_idx,
                    doc_id=doc_id,
                    title=doc_meta.title,
                    score=round(new_score, 6),
                    matched_terms=tuple(matched_terms),
                    query_term_count=query_term_count,
                    token_count=doc_meta.token_count,
                    snippet=snippet,
                    term_breakdown=tuple(breakdown),
                )
            )
        return final_hits
