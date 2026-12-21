# Standard Test Cases (Shared Dataset Verification)

All groups must test their search engine against `dataset/docs/` (**30 documents**, ~2,855 total words, ~1,164 unique words). Because every group uses the same files, your top results and autocorrect suggestions should closely match the expected outputs below.

---

## 1. Search & Ranking Test Queries

| Test Query        | Expected Top #1 Document                  | Other Expected Top Matches                                                 |
| :---------------- | :---------------------------------------- | :------------------------------------------------------------------------- |
| `dijkstra`        | `doc10_dijkstra_shortest_path.txt`        | `doc24_routing_protocols.txt`, `doc06_heaps_priority_queues.txt`           |
| `binary search`   | `doc08_binary_search_algorithm.txt`       | `doc04_binary_search_trees.txt`, `doc09_graph_traversal_bfs_dfs.txt`       |
| `cache memory`    | `doc15_cache_memory_hierarchy.txt`        | `doc20_virtual_memory_paging.txt`, `doc14_cpu_architecture_pipelining.txt` |
| `inverted index`  | `doc28_search_engines_inverted_index.txt` | `doc03_hash_tables.txt`, `doc27_relational_databases_sql.txt`              |
| `microcontroller` | `doc13_microcontrollers_and_arduino.txt`  | `doc17_fpga_and_verilog.txt`                                               |

---

## 2. Autocomplete (Prefix) Test Cases

| Typed Prefix | Expected Suggestions (from dataset vocabulary) |
| :----------- | :--------------------------------------------- |
| `alg`        | `algorithms`, `algorithm`, `algebra`           |
| `bin`        | `binary`                                       |
| `net`        | `network`, `networks`, `networking`            |
| `mem`        | `memory`, `memoization`                        |

---

## 3. Autocorrect (Typo) Test Cases

| Misspelled Input | Expected Correction | Edit Distance |
| :--------------- | :------------------ | :-----------: |
| `algoritm`       | `algorithm`         |       1       |
| `dijksta`        | `dijkstra`          |       1       |
| `binaary`        | `binary`            |       1       |
| `microcontroler` | `microcontroller`   |       1       |
| `databse`        | `database`          |       1       |
| `compilor`       | `compiler`          |       1       |
| `netwrok`        | `network`           |       2       |
