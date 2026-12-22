from __future__ import annotations

import pytest

from search_engine.services.dsa import (
    AlphaNumericTokenizer,
    BKTree,
    BinaryHeap,
    CustomHashMap,
    PositionalInvertedIndex,
    PrefixTrie,
    damerau_levenshtein_distance,
    fnv1a_hash64,
    levenshtein_distance,
    merge_sort,
)


def test_custom_hashmap_crud_and_dynamic_prime_resizing() -> None:
    table: CustomHashMap[str, int] = CustomHashMap(initial_capacity=17)
    for i in range(600):
        table[f"term_{i}"] = i * 3

    assert len(table) == 600
    assert "term_0" in table
    assert "term_599" in table
    assert "missing_key" not in table
    assert table["term_250"] == 750
    assert table.get("missing_key", -1) == -1

    table["term_250"] = 9999
    assert len(table) == 600
    assert table["term_250"] == 9999

    del table["term_250"]
    assert len(table) == 599
    assert "term_250" not in table

    with pytest.raises(KeyError):
        _ = table["term_250"]

    diag = table.diagnostics()
    assert diag.load_factor <= CustomHashMap.MAX_LOAD_FACTOR
    assert fnv1a_hash64("dijkstra") == fnv1a_hash64("dijkstra")
    assert fnv1a_hash64("dijkstra") != fnv1a_hash64("dijksta")


def test_binary_heap_min_max_and_top_k() -> None:
    min_heap = BinaryHeap([42, 7, 19, 3, 88, 12])
    popped = [min_heap.pop() for _ in range(len(min_heap))]
    assert popped == [3, 7, 12, 19, 42, 88]

    with pytest.raises(IndexError):
        min_heap.pop()

    max_heap = BinaryHeap([42, 7, 19, 3, 88, 12], max_heap=True)
    assert max_heap.peek() == 88
    assert max_heap.pop() == 88

    words = [("algebra", 1), ("algorithms", 10), ("algorithm", 7), ("alpha", 2)]
    top2 = BinaryHeap.top_k_smallest(words, k=2, key=lambda x: (-x[1], x[0]))
    assert top2 == [("algorithms", 10), ("algorithm", 7)]


def test_merge_sort_stability_and_ordering() -> None:
    records = [
        ("docB", 10),
        ("docA", 20),
        ("docC", 10),
        ("docD", 20),
    ]
    ordered = merge_sort(records, key=lambda r: -r[1])
    assert ordered == [("docA", 20), ("docD", 20), ("docB", 10), ("docC", 10)]


def test_dfa_tokenizer_character_offsets() -> None:
    raw = "TF-IDF Ranking, and B+ Trees!"
    tokenizer = AlphaNumericTokenizer()
    spans = tokenizer.tokenize_with_spans(raw)
    terms = [s.term for s in spans]
    assert terms == ["tf", "idf", "ranking", "and", "b", "trees"]
    for sp in spans:
        assert raw[sp.start_char : sp.end_char].lower() == sp.term


def test_prefix_trie_insert_and_autocomplete() -> None:
    trie = PrefixTrie()
    trie.insert("network", 7)
    trie.insert("networks", 7)
    trie.insert("networking", 1)
    trie.insert("net", 2)

    assert len(trie) == 4
    assert "network" in trie
    assert trie.exact_frequency("network") == 7
    assert trie.exact_frequency("unknown") == 0

    suggestions = trie.suggest("netw", limit=5)
    assert suggestions == [("network", 7), ("networks", 7), ("networking", 1)]

    # Verify best-first pruning respects frequency descending and alphabetical tie-breaks.
    top2 = trie.suggest("net", limit=2)
    assert top2 == [("network", 7), ("networks", 7)]
    assert trie.suggest("net", limit=1) == [("network", 7)]
    assert trie.suggest("missing", limit=5) == []


def test_levenshtein_and_damerau_edit_distance() -> None:
    assert levenshtein_distance("algoritm", "algorithm") == 1
    assert levenshtein_distance("netwrok", "network") == 2
    assert damerau_levenshtein_distance("netwrok", "network") == 1
    assert damerau_levenshtein_distance("ab", "abcdef") == 4
    assert damerau_levenshtein_distance("abcdef", "ab") == 4
    assert levenshtein_distance("microcontroller", "stack", max_distance=2) > 2


def test_bk_tree_triangle_inequality_pruning() -> None:
    vocab = [
        ("algorithm", 7),
        ("algorithms", 10),
        ("algebra", 1),
        ("binary", 15),
        ("network", 7),
        ("database", 3),
        ("compiler", 3),
        ("dijkstra", 5),
        ("memory", 17),
        ("microcontroller", 4),
    ]
    tree = BKTree()
    for w, f in vocab:
        tree.insert(w, f)

    res = tree.search("microcontroler", max_distance=1)
    assert res.matches[0].word == "microcontroller"
    assert res.matches[0].edit_distance == 1
    assert res.nodes_visited < res.total_nodes


def test_positional_inverted_index_two_pointer_bigram_adjacency() -> None:
    index = PositionalInvertedIndex()
    index.add_document(
        doc_id="doc_test.txt",
        title="Binary Search Test",
        raw_content="Binary Search Test\nBinary search divides a sorted array. Search binary order differs.",
    )
    assert index.count_adjacent_bigram("doc_test.txt", "binary", "search") == 2
    assert index.count_adjacent_bigram("doc_test.txt", "search", "binary") == 1
    assert index.count_adjacent_bigram("doc_test.txt", "sorted", "tree") == 0

    index.add_document(
        doc_id="doc_a.txt",
        title="Binary",
        raw_content="Binary search note",
    )
    plist = index.get_posting_list("binary")
    assert plist is not None
    assert len(plist.iter_entries()) == 2
    assert [e.doc_id for e in plist.entries()] == ["doc_a.txt", "doc_test.txt"]
