from __future__ import annotations

import pytest

from search_engine.datas.dtos.search_dtos import RankingMode, SearchRequest
from search_engine.services.system_events.events import (
    AutocompleteQuery,
    AutocorrectQuery,
    GetCorpusStatsQuery,
    RunStandardSuiteQuery,
    UnifiedSearchQuery,
)
from tests.test_factory import SearchEngineTestFactory


@pytest.fixture(scope="module")
def container():
    c = SearchEngineTestFactory.create_container(initialize=True)
    yield c
    c.shutdown()


def test_corpus_dataset_invariants(container) -> None:
    res = container.mediator.send(GetCorpusStatsQuery())
    assert res.is_success and res.value is not None
    assert res.value.document_count == 30
    assert res.value.total_tokens == 2855
    assert res.value.vocabulary_size == 1164


@pytest.mark.parametrize(
    ("query", "expected_top1", "expected_other_top"),
    [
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
    ],
)
def test_standard_search_and_ranking_queries(
    container,
    query: str,
    expected_top1: str,
    expected_other_top: tuple[str, ...],
) -> None:
    res = container.mediator.send(
        UnifiedSearchQuery(SearchRequest(query=query, mode=RankingMode.TF_IDF))
    )
    assert res.is_success and res.value is not None
    ranked_ids = [hit.doc_id for hit in res.value.results.items]
    assert ranked_ids[0] == expected_top1
    top_window = ranked_ids[1 : 1 + len(expected_other_top)]
    assert tuple(top_window) == expected_other_top


@pytest.mark.parametrize(
    ("prefix", "expected_suggestions"),
    [
        ("alg", ("algorithms", "algorithm", "algebra")),
        ("bin", ("binary",)),
        ("net", ("network", "networks", "networking")),
        ("mem", ("memory", "memoization")),
    ],
)
def test_standard_autocomplete_prefixes(
    container,
    prefix: str,
    expected_suggestions: tuple[str, ...],
) -> None:
    res = container.mediator.send(AutocompleteQuery(raw_input=prefix, limit=5))
    assert res.is_success and res.value is not None
    words = tuple(item.word for item in res.value.suggestions)
    assert words == expected_suggestions


@pytest.mark.parametrize(
    ("misspelled", "expected_correction", "expected_edit_distance"),
    [
        ("algoritm", "algorithm", 1),
        ("dijksta", "dijkstra", 1),
        ("binaary", "binary", 1),
        ("microcontroler", "microcontroller", 1),
        ("databse", "database", 1),
        ("compilor", "compiler", 1),
        ("netwrok", "network", 2),
    ],
)
def test_standard_autocorrect_typos(
    container,
    misspelled: str,
    expected_correction: str,
    expected_edit_distance: int,
) -> None:
    res = container.mediator.send(AutocorrectQuery(query=misspelled))
    assert res.is_success and res.value is not None
    assert res.value.has_correction is True
    assert res.value.suggested_query == expected_correction
    assert len(res.value.corrections) == 1
    assert res.value.corrections[0].corrected_token == expected_correction
    assert res.value.corrections[0].edit_distance == expected_edit_distance


def test_full_standard_suite_command_passes_16_of_16(container) -> None:
    res = container.mediator.send(RunStandardSuiteQuery())
    assert res.is_success and res.value is not None
    assert res.value.all_passed is True
    assert res.value.passed_count == 16
    assert res.value.total_count == 16
