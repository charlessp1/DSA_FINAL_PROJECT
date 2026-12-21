# DSA Final Project Documentation Paper: Document Search Engine

**Course:** Data Structures and Algorithms  
**Dataset:** `dataset/docs/` (30 documents, 2,855 total words, 1,164 unique words)

---

## 1. Overview

This project implements an interactive document search engine with a graphical user interface in Python. All core data structures and algorithms for tokenization, indexing, ranking, prefix autocomplete, and typo autocorrect were written from scratch without external search, spellcheck, sorting, or heap libraries.

The application loads the 30 shared `.txt` files in `dataset/docs/` without modifying them, indexes every token with its document frequency and word positions, suggests words live as the user types, detects misspelled words using edit distance, and ranks single-word and multi-word queries.

---

## 2. Architecture

```mermaid
flowchart LR
    UI[Desktop GUI & Web UI] --> Med[Mediator]
    Med --> Pipe[Telemetry -> Validation -> CorpusReady]
    Pipe --> Handlers[Command & Query Handlers]
    Handlers --> Idx[PositionalInvertedIndex]
    Handlers --> Trie[PrefixTrie + BinaryHeap]
    Handlers --> BK[BKTree + Levenshtein DP]
    Repo[FileSystemCorpusRepository] --> Idx
```

- **`datas/`:** immutable request/response DTOs and `CorpusIndexState`.
- **`infrastructure/`:** `Result[T]` error handling, `EngineSettings` configuration validation, `Mediator` request dispatching, pipeline behaviors, and read-only file/archive loading (`FileSystemCorpusRepository`).
- **`services/dsa/`:** all custom data structures and algorithms.
- **`services/event_handlers/`:** ranking strategies (`TF-IDF`, `Okapi BM25`, `Hybrid Phrase`) and handlers for indexing, search, autocomplete, autocorrect, and standard test verification.
- **`endpoints/`:** Tkinter desktop GUI (`desktop_gui.py`), HTTP server and web UI (`web_host.py`), and terminal test runner (`cli_runner.py`).

---

## 3. Data Structures and Algorithms

### 3.1 Character-Scanner Tokenizer (`AlphaNumericTokenizer`)

- **How it works:** scans document text character by character in a single pass. Contiguous alphanumeric characters (`ch.isalnum()`) are converted to lowercase and stored with their word index and character start/end offsets (`TokenSpan`).
- **Why it was chosen:** runs in linear time without regular-expression backtracking, preserves exact character offsets for highlighting matched words in the GUI, and produces the exact 2,855 total words and 1,164 unique words in `dataset/docs/`.
- **Complexity:** $O(|D|)$ time per document of length $|D|$, $O(T_d)$ space for $T_d$ extracted tokens.

### 3.2 Separate-Chaining Hash Table (`CustomHashMap`)

- **How it works:** uses a prime-sized bucket array (`17, 37, 79, ..., 2729, ...`) and hashes strings with 64-bit FNV-1a:
  $$h_0 = \text{0xcbf29ce484222325}, \qquad h_i = ((h_{i-1} \oplus b_i) \times \text{0x100000001b3}) \bmod 2^{64}$$
  Collisions in bucket `h % M` are stored in singly-linked `_HashNode` chains. When the load factor exceeds $0.75$, the bucket array resizes to the next prime capacity and relinks nodes using cached hashes.
- **Why it was chosen:** inverted indexes and trie transitions need $O(1)$ average key lookup. Prime bucket capacities with separate chaining avoid open-addressing tombstone buildup and keep the maximum chain length on the 1,164-word vocabulary to `3` (`load_factor = 0.4265` across `2,729` buckets). Where misses are common (such as checking unknown user input), `get()` uses LBYL without raising exceptions; `__getitem__()` raises `KeyError` for direct keyed access.
- **Complexity:** $O(1)$ average insert, lookup, and delete; $O(n)$ worst-case; $O(n + M)$ space.

### 3.3 Positional Inverted Index (`PositionalInvertedIndex`)

- **How it works:** maps each unique word in a `CustomHashMap[str, PostingList]` to a `PostingList` containing document frequency $\text{df}(t)$, total corpus count, and per-document `PostingEntry(doc_id, term_frequency, title_frequency, positions, char_spans)`. For consecutive phrase checks $(t_a, t_b)$, `count_adjacent_bigram` advances two pointers over the sorted position tuples $P_a$ and $P_b$ to count positions where $P_b[j] == P_a[i] + 1$.
- **Why it was chosen:** scanning every text file on every query costs $O(\sum |D|)$ per search. An inverted index evaluates only the documents that actually contain at least one query term in $O(\sum_{t \in q} \text{df}(t))$ time, while stored positions support phrase matching and instant highlight offsets.
- **Complexity:** $O(T)$ build time across $T$ total corpus tokens; $O(1)$ average term lookup; $O(|P_a| + |P_b|)$ time and $O(1)$ extra space for bigram adjacency.

### 3.4 TF-IDF Ranking and Bottom-Up Merge Sort (`NormalizedTfIdfRankingStrategy`, `merge_sort`)

- **How it works:** for $N = 30$ documents and query $q$, the default `TF-IDF` strategy computes:
  $$\text{TF}(t, d) = \frac{\text{count}(t, d)}{|d|}, \qquad \text{IDF}(t) = \ln\left(\frac{N}{\text{df}(t)}\right), \qquad \text{Score}(q, d) = \sum_{t \in q} \text{TF}(t, d) \cdot \text{IDF}(t)$$
  Candidate documents are sorted deterministically by `(-score, -matched_unique_terms, doc_id)` using an iterative bottom-up `merge_sort`. `Okapi BM25` ($k_1 = 1.5, b = 0.75$) and `Hybrid Phrase` strategies are also available in the UI.
- **Why it was chosen:** dividing term count by document length prevents longer documents from outranking focused ones solely by word count, while $\ln(N / \text{df}(t))$ downweights common words (`the`, `and`, `of`) automatically. Bottom-up merge sort guarantees $O(K \log K)$ worst-case time and stability on tied scores.

### 3.5 Prefix Trie and Binary Heap (`PrefixTrie`, `BinaryHeap`) for Autocomplete

- **How it works:** all 1,164 unique vocabulary words are inserted into `PrefixTrie` with their corpus frequencies. When the user types a prefix $P$ (or the active last word of a multi-word query), the trie walks down $P$ in $O(|P|)$ character steps, gathers terminal words in that subtree, and uses `BinaryHeap.top_k_smallest` (a bounded size-$K$ max-heap built from scratch) to return the top-$K$ suggestions ordered by `(-frequency, alphabetical)`.
- **Why it was chosen:** checking `.startswith(prefix)` across every word in a list takes $O(V \cdot |P|)$ on each keystroke. A trie reaches the prefix node in $O(|P|)$ regardless of vocabulary size, and a bounded heap selects the top $K$ items in $O(M \log K)$ time and $O(K)$ space instead of sorting all $M$ matches.

### 3.6 BK-Tree and Rolling-Row Wagner-Fischer DP (`BKTree`, `edit_distance.py`) for Autocorrect

- **How edit distance works:** `levenshtein_distance(source, target, max_distance)` trims matching prefixes and suffixes first, keeps only two rolling DP rows (`prev_row` and `curr_row`) sized to the shorter string for $O(\min(M, N))$ auxiliary space, and exits early if `|M - N| > max_distance` or if every cell in the current row exceeds `max_distance`.
- **How BK-tree pruning works:** Levenshtein distance satisfies the triangle inequality:
  $$|d(q, \text{pivot}) - d(\text{pivot}, \text{child})| \le d(q, \text{child})$$
  At a node with distance $d_0 = d(q, \text{pivot})$, only child edges in $[\max(1, d_0 - k),\, d_0 + k]$ are visited for radius $k$. `AutocorrectAnalyzer` first checks if a token is already in `PositionalInvertedIndex` in $O(1)$. If not, it searches `BKTree` at radius $k = 1$ first, and only searches radius $k = 2$ when no 1-edit match exists and the word length is at least 5. Ties at equal Levenshtein distance are broken by Damerau-Levenshtein transposition distance, matching first letter, higher corpus frequency, smaller length difference, and alphabetical order.
- **Why it was chosen:** brute-force DP against every dictionary word computes $1,164$ full DP tables per misspelled token. Two-stage BK-tree pruning skips 86%–99% of vocabulary nodes on 1-edit typos while still catching 2-edit transpositions like `netwrok` -> `network`.

---

## 4. Complexity Comparison

| Component | Chosen Structure / Algorithm | Time Complexity | Auxiliary Space | Why Chosen Over Naive Approach |
| :--- | :--- | :--- | :--- | :--- |
| **Dictionary Lookup** | `CustomHashMap` (FNV-1a) | $O(1)$ average | $O(V + B)$ | Faster than $O(\log V \cdot L)$ binary search over sorted strings. |
| **Search Retrieval** | `PositionalInvertedIndex` | $O(\sum_{t \in q} \text{df}(t))$ | $O(D + V + T)$ | Avoids $O(\sum |D|)$ full-text scanning on every query. |
| **Ranking Order** | Bottom-up `merge_sort` | $O(H \log H)$ worst-case | $O(H)$ | Stable and avoids quicksort's $O(n^2)$ worst case. |
| **Autocomplete** | `PrefixTrie` + `BinaryHeap` | $O(|P| + S + M \log K)$ | $O(\text{total chars})$ | Avoids $O(V \cdot |P|)$ linear vocabulary scan per keystroke. |
| **Autocorrect** | `BKTree` + 2-row DP | Pruned subtree $\times O(L_1 L_2)$ | $O(V + \min(L_1, L_2))$ | Prunes most of the vocabulary instead of running DP on all $V$ words. |

---

## 5. Test Results (`dataset/STANDARD_TEST_CASES.md`)

All 16 standard test cases pass (`./main.py --verify` and `pytest -v`):

### 5.1 Search and Ranking (Normalized TF-IDF)

| Query | Expected Top #1 | Actual Top #1 (Score) | Other Top Matches Returned | Result |
| :--- | :--- | :--- | :--- | :---: |
| `dijkstra` | `doc10_dijkstra_shortest_path.txt` | `doc10_dijkstra_shortest_path.txt` (`0.130495`) | `doc24_routing_protocols.txt`, `doc06_heaps_priority_queues.txt` | PASS |
| `binary search` | `doc08_binary_search_algorithm.txt` | `doc08_binary_search_algorithm.txt` (`0.184996`) | `doc04_binary_search_trees.txt`, `doc09_graph_traversal_bfs_dfs.txt` | PASS |
| `cache memory` | `doc15_cache_memory_hierarchy.txt` | `doc15_cache_memory_hierarchy.txt` (`0.228660`) | `doc20_virtual_memory_paging.txt`, `doc14_cpu_architecture_pipelining.txt` | PASS |
| `inverted index` | `doc28_search_engines_inverted_index.txt` | `doc28_search_engines_inverted_index.txt` (`0.140455`) | `doc03_hash_tables.txt`, `doc27_relational_databases_sql.txt` | PASS |
| `microcontroller` | `doc13_microcontrollers_and_arduino.txt` | `doc13_microcontrollers_and_arduino.txt` (`0.126045`) | `doc17_fpga_and_verilog.txt` | PASS |

### 5.2 Autocomplete (`PrefixTrie`)

| Prefix | Expected Suggestions | Actual Suggestions (`word: count`) | Result |
| :--- | :--- | :--- | :---: |
| `alg` | `algorithms`, `algorithm`, `algebra` | `algorithms (10)`, `algorithm (7)`, `algebra (1)` | PASS |
| `bin` | `binary` | `binary (15)` | PASS |
| `net` | `network`, `networks`, `networking` | `network (7)`, `networks (7)`, `networking (1)` | PASS |
| `mem` | `memory`, `memoization` | `memory (17)`, `memoization (1)` | PASS |

### 5.3 Autocorrect (`BKTree` + Levenshtein DP)

| Input | Expected | Actual | Edit Distance | BK-Tree Nodes Visited | Result |
| :--- | :--- | :--- | :---: | :---: | :---: |
| `algoritm` | `algorithm` | `algorithm` | `1` | `149 / 1,164` | PASS |
| `dijksta` | `dijkstra` | `dijkstra` | `1` | `124 / 1,164` | PASS |
| `binaary` | `binary` | `binary` | `1` | `143 / 1,164` | PASS |
| `microcontroler` | `microcontroller` | `microcontroller` | `1` | `11 / 1,164` | PASS |
| `databse` | `database` | `database` | `1` | `159 / 1,164` | PASS |
| `compilor` | `compiler` | `compiler` | `1` | `132 / 1,164` | PASS |
| `netwrok` | `network` | `network` | `2` | `362 / 1,164` | PASS |

---

## 6. Group Roles and Contributions

| Role | Member | Contributions |
| :--- | :--- | :--- |
| **Indexing & Ranking Lead** | **Lenard Magat** | Built `CustomHashMap`, `PositionalInvertedIndex`, `merge_sort`, TF-IDF / BM25 / Hybrid ranking strategies, request pipeline architecture, Docker setup, and GitHub Actions executable builds. |
| **Autocomplete & Autocorrect Lead** | *[Member 2]* | Implemented `PrefixTrie`, `BinaryHeap` top-$K$ selection, rolling-row Levenshtein / Damerau-Levenshtein DP, and `BKTree` typo lookup. |
| **GUI Developer** | *[Member 3]* | Built the Tkinter desktop interface and web UI (search bar, live suggestion dropdown, *"Did you mean?"* prompt, highlighted document viewer, and score breakdown table). |
| **Documentation & Testing Lead** | *[Member 4 & Member 5]* | Verified all test cases against `dataset/STANDARD_TEST_CASES.md`, wrote unit and integration tests, and prepared the documentation paper. |
