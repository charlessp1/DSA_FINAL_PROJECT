from __future__ import annotations

from search_engine.datas.dtos.search_dtos import RankingMode, SearchRequest
from search_engine.infrastructure.middleware.dependency_injection import (
    ApplicationContainer,
)
from search_engine.services.system_events.events import (
    GetCorpusStatsQuery,
    RunStandardSuiteQuery,
    UnifiedSearchQuery,
)


def run_cli_verification(container: ApplicationContainer) -> int:
    stats_res = container.mediator.send(GetCorpusStatsQuery())
    suite_res = container.mediator.send(RunStandardSuiteQuery())

    if not stats_res.is_success or stats_res.value is None:
        print(f"[ERR] Failed to retrieve corpus stats: {stats_res.error}")
        return 1
    if not suite_res.is_success or suite_res.value is None:
        print(f"[ERR] Failed to execute standard test suite: {suite_res.error}")
        return 1

    st = stats_res.value
    rep = suite_res.value

    print("=" * 88)
    print("DSA DOCUMENT SEARCH ENGINE - STANDARD TEST CASES VERIFICATION")
    print("=" * 88)
    print(
        f"Corpus: {st.document_count} docs | {st.total_tokens:,} tokens | "
        f"{st.vocabulary_size:,} unique vocab | Trie nodes: {st.trie_node_count:,} | "
        f"BK-Tree size: {st.bk_tree_size:,}"
    )
    print(
        f"HashMap: {st.hash_occupied_buckets}/{st.hash_bucket_capacity} buckets "
        f"(load={st.hash_load_factor:.4f}, max_chain={st.hash_max_chain_length}) | "
        f"Build time: {st.index_build_ms:.2f} ms"
    )
    print("-" * 88)

    for case in rep.cases:
        badge = "PASS" if case.passed else "FAIL"
        print(
            f"[{badge}] {case.category:<26} | {case.input_text:<16} -> {case.actual} "
            f"({case.latency_ms:.3f} ms)"
        )

    print("-" * 88)
    print(
        f"SUMMARY: {rep.passed_count}/{rep.total_count} PASSED in {rep.total_duration_ms:.2f} ms"
    )
    print("=" * 88)
    return 0 if rep.all_passed else 1


def run_cli_query(
    container: ApplicationContainer,
    query: str,
    mode_name: str = "TF_IDF",
) -> int:
    mode = RankingMode(mode_name.upper())
    res = container.mediator.send(
        UnifiedSearchQuery(SearchRequest(query=query, mode=mode, page=1, page_size=10))
    )
    if not res.is_success or res.value is None:
        print(f"[ERR] {res.error}")
        return 1

    val = res.value
    print(f"QUERY: {val.query!r} | MODE: {val.mode.value} | LATENCY: {val.latency_ms:.3f} ms")
    if val.autocorrect.has_correction:
        print(f"DID YOU MEAN: {val.autocorrect.suggested_query!r}")
    print("-" * 78)
    for hit in val.results.items:
        print(f"#{hit.rank:02d} [{hit.score:.6f}] {hit.doc_id} - {hit.title}")
        print(f"    {hit.snippet}")
    if not val.results.items:
        print("No exact document matches.")
    return 0
