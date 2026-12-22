from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

from search_engine.datas.dtos.search_dtos import RankingMode, SearchRequest
from search_engine.endpoints.web_host import create_web_server
from search_engine.services.system_events.events import (
    AutocompleteQuery,
    GetDocumentDetailQuery,
    UnifiedSearchQuery,
)
from tests.test_factory import SearchEngineTestFactory


def test_corpus_ready_pipeline_blocks_uninitialized_queries() -> None:
    uninit = SearchEngineTestFactory.create_container(initialize=False)
    res = uninit.mediator.send(
        UnifiedSearchQuery(SearchRequest(query="dijkstra"))
    )
    assert res.is_success is False
    assert res.status_code == 503
    assert "not initialized" in (res.error or "")


def test_validation_pipeline_rejects_invalid_pagination_and_oversized_queries() -> None:
    container = SearchEngineTestFactory.create_container(initialize=True)

    bad_page = container.mediator.send(
        UnifiedSearchQuery(SearchRequest(query="binary", page=0))
    )
    assert bad_page.is_success is False
    assert bad_page.status_code == 400

    too_long = container.mediator.send(
        UnifiedSearchQuery(SearchRequest(query="a" * 300))
    )
    assert too_long.is_success is False
    assert too_long.status_code == 400


def test_multi_word_autocomplete_and_autocorrect() -> None:
    container = SearchEngineTestFactory.create_container(initialize=True)

    ac_res = container.mediator.send(AutocompleteQuery(raw_input="cache mem", limit=5))
    assert ac_res.is_success and ac_res.value is not None
    assert ac_res.value.active_prefix == "mem"
    assert ac_res.value.suggestions[0].completed_query == "cache memory"

    search_res = container.mediator.send(
        UnifiedSearchQuery(SearchRequest(query="binaary serch"))
    )
    assert search_res.is_success and search_res.value is not None
    assert search_res.value.autocorrect.has_correction is True
    assert search_res.value.autocorrect.suggested_query == "binary search"

    # Radius-2 fallback must accumulate nodes visited from both r=1 and r=2 passes.
    r1_only = container.state.bk_tree.search("netwrok", max_distance=1, limit=3).nodes_visited
    r2_only = container.state.bk_tree.search("netwrok", max_distance=2, limit=3).nodes_visited
    two_edit = container.mediator.send(
        UnifiedSearchQuery(SearchRequest(query="netwrok"))
    )
    assert two_edit.is_success and two_edit.value is not None
    assert two_edit.value.autocorrect.suggested_query == "network"
    assert two_edit.value.autocorrect.total_nodes_visited == r1_only + r2_only


def test_all_registered_ranking_strategies_and_document_detail() -> None:
    container = SearchEngineTestFactory.create_container(initialize=True)
    for mode in (RankingMode.TF_IDF, RankingMode.BM25, RankingMode.HYBRID):
        res = container.mediator.send(
            UnifiedSearchQuery(SearchRequest(query="binary search", mode=mode))
        )
        assert res.is_success and res.value is not None
        assert res.value.results.items[0].doc_id == "doc08_binary_search_algorithm.txt"

    detail = container.mediator.send(
        GetDocumentDetailQuery(
            doc_id="doc10_dijkstra_shortest_path.txt",
            query="dijkstra",
        )
    )
    assert detail.is_success and detail.value is not None
    for start, end in detail.value.highlight_spans:
        assert detail.value.raw_content[start:end].lower() == "dijkstra"

    missing = container.mediator.send(GetDocumentDetailQuery(doc_id="nonexistent.txt"))
    assert missing.is_success is False
    assert missing.status_code == 404


def test_web_host_rest_api_and_html_integration() -> None:
    container = SearchEngineTestFactory.create_container(initialize=True)
    server = create_web_server(container, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        base = f"http://127.0.0.1:{port}"

        html = urllib.request.urlopen(f"{base}/", timeout=3).read().decode("utf-8")
        assert "<title>Document Search</title>" in html
        assert 'id="searchInput"' in html

        docs_resp = json.loads(
            urllib.request.urlopen(f"{base}/api/documents", timeout=3).read()
        )
        assert docs_resp["is_success"] is True
        assert len(docs_resp["value"]) == 30

        health = json.loads(
            urllib.request.urlopen(f"{base}/api/health", timeout=3).read()
        )
        assert health["status"] == "healthy"
        assert health["documents"] == 30
        assert health["vocabulary"] == 1164

        search = json.loads(
            urllib.request.urlopen(
                f"{base}/api/search?q=inverted+index&mode=TF_IDF", timeout=3
            ).read()
        )
        assert search["is_success"] is True
        assert (
            search["value"]["results"]["items"][0]["doc_id"]
            == "doc28_search_engines_inverted_index.txt"
        )

        suite = json.loads(
            urllib.request.urlopen(f"{base}/api/verify-standard", timeout=5).read()
        )
        assert suite["is_success"] is True
        assert suite["value"]["all_passed"] is True
        assert suite["value"]["passed_count"] == 16

        for bad_path in (
            "/api/search?q=binary&page=abc",
            "/api/search?q=binary&pageSize=xyz",
            "/api/autocomplete?q=alg&limit=notanint",
            "/api/document?id=doc10_dijkstra_shortest_path.txt&mode=INVALID",
        ):
            try:
                urllib.request.urlopen(f"{base}{bad_path}", timeout=3)
                raise AssertionError(f"Expected HTTP 400 for {bad_path}")
            except urllib.error.HTTPError as exc:
                assert exc.code == 400
    finally:
        server.shutdown()
        server.server_close()
        container.shutdown()
