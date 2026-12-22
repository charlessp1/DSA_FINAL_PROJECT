# DSA Document Search Engine

[![CI](https://github.com/lenardmagat/DSA-Final-Project/actions/workflows/ci.yml/badge.svg)](https://github.com/lenardmagat/DSA-Final-Project/actions/workflows/ci.yml)
[![Executables](https://github.com/lenardmagat/DSA-Final-Project/actions/workflows/release.yml/badge.svg)](https://github.com/lenardmagat/DSA-Final-Project/actions/workflows/release.yml)

An interactive document search engine built in **Python** using custom data structures and algorithms with no external runtime dependencies. It indexes the shared 30-document dataset in `dataset/docs/` (`2,855` words, `1,164` unique terms), supports live prefix **Autocomplete** and typo **Autocorrect** (*"Did you mean?"*), and ranks single-word and multi-word queries through a desktop Tkinter GUI, a web UI and HTTP API, and standalone executables built in GitHub Actions.

Algorithm descriptions, complexity analysis, and test results are documented in [docs/DOCUMENTATION_PAPER.md](docs/DOCUMENTATION_PAPER.md).

## Features

- **Custom data structures (`src/search_engine/services/dsa/`):** separate-chaining hash table with 64-bit FNV-1a hashing (`CustomHashMap`), positional inverted index (`PositionalInvertedIndex`) with two-pointer bigram phrase matching, prefix trie (`PrefixTrie`), binary heap (`BinaryHeap`), bottom-up merge sort (`merge_sort`), rolling-row Wagner-Fischer Levenshtein and Damerau-Levenshtein dynamic programming, and a Burkhard-Keller metric tree (`BKTree`).
- **Request pipeline:** commands and queries run through an internal `Mediator` with `TelemetryPipelineBehavior`, `ValidationPipelineBehavior`, and `CorpusReadyPipelineBehavior`, returning `Result[T]` objects.
- **Ranking strategies:** normalized `TF-IDF` (default, matching `dataset/STANDARD_TEST_CASES.md`), `Okapi BM25`, and `Hybrid Phrase`.
- **Desktop and web interfaces:** Tkinter desktop GUI (`desktop_gui.py`) and standard-library HTTP server (`web_host.py`) with live autocomplete suggestions, autocorrect banner, highlighted document viewer, per-term score table, and a test-case runner.
- **Background integrity worker:** `CorpusIntegritySyncWorker` checks SHA-256 checksums of `dataset/docs/` and is disabled in the `Testing` environment so background threads do not mutate state during tests.

## Technology

| Area | Tools |
| --- | --- |
| Runtime | Python 3.10+ (standard library only at runtime) |
| Data structures | `CustomHashMap`, `PositionalInvertedIndex`, `PrefixTrie`, `BinaryHeap`, `BKTree` |
| Algorithms | Normalized TF-IDF, Okapi BM25, two-pointer phrase intersection, rolling-row Wagner-Fischer DP, bottom-up `merge_sort`, character-scanner tokenizer |
| Application layer | Commands/queries, `Mediator`, `IPipelineBehavior`, `IRankingStrategy`, `Result[T]` |
| Interfaces | Tkinter (`desktop_gui.py`), `ThreadingHTTPServer` (`web_host.py`), CLI (`cli_runner.py`) |
| Packaging & CI | Docker Compose, PyInstaller, Python `zipapp` (`.pyz`), `pytest`, GitHub Actions |

## How it fits together

```mermaid
flowchart LR
    Desktop[Desktop GUI] --> Med[Mediator]
    Web[Web UI / HTTP Client] --> HTTP[ThreadingHTTPServer]
    CLI[CLI Runner] --> Med
    HTTP --> Med
    Med --> Pipe[Pipeline behaviors]
    Pipe --> Handlers[Command and query handlers]
    Handlers --> Strategies[Ranking strategies]
    Strategies --> Index[(PositionalInvertedIndex)]
    Handlers --> Trie[(PrefixTrie + BinaryHeap)]
    Handlers --> BK[(BKTree + Levenshtein DP)]
    Repo[FileSystemCorpusRepository] --> Index
    Worker[CorpusIntegritySyncWorker] --> Repo
```

Three design choices shape the project:

1. **No external search or spellcheck libraries.** Hashing, indexing, sorting, heap selection, prefix search, metric-tree pruning, and edit distance are implemented directly under `src/search_engine/services/dsa/`.
2. **Two-stage BK-tree autocorrect.** Each query token is checked in $O(1)$ against `PositionalInvertedIndex` first. Missing tokens query `BKTree` at Levenshtein distance `1`, and only expand to distance `2` when no 1-edit candidate exists and the token length is at least 5.
3. **Read-only dataset loading across environments.** `FileSystemCorpusRepository` resolves `dataset/docs/` from a local checkout, `/app/dataset/docs` in Docker, `sys._MEIPASS/dataset/docs` in PyInstaller binaries, or an embedded `.pyz` archive without modifying the source files.

## Run locally

### Standalone executable (GitHub Releases)

Pushing to `main` runs [`.github/workflows/release.yml`](.github/workflows/release.yml), which compiles single-file executables containing `dataset/docs/` and publishes them to **GitHub Releases**:

- **Windows:** download and run `dsa-search-engine-windows-x64.exe`
- **Linux:**
  ```bash
  chmod +x dsa-search-engine-linux-x64
  ./dsa-search-engine-linux-x64
  ```
- **macOS:**
  ```bash
  chmod +x dsa-search-engine-macos-arm64
  ./dsa-search-engine-macos-arm64
  ```

### Run from source

Prerequisites: Python 3.10+ (and `python3-tk` on Linux for the desktop window).

```bash
git clone https://github.com/lenardmagat/DSA-Final-Project.git
cd DSA-Final-Project

# Linux / macOS
./run.sh

# Windows
run.bat
```

Verify all 16 test cases from `dataset/STANDARD_TEST_CASES.md` in the terminal:

```bash
./main.py --verify
```

Build the self-contained `.pyz` bundle (and native binary if `pyinstaller` is installed):

```bash
python3 scripts/build_executable.py --target auto
./dist/dsa-search-engine.pyz --verify
```

## Run with Docker

```bash
docker compose up -d --build search-web
docker compose logs -f search-web
```

| Endpoint | Local address |
| --- | --- |
| Web UI | `http://localhost:8080` |
| Healthcheck | `http://localhost:8080/api/health` |
| Standard test suite | `http://localhost:8080/api/verify-standard` |

On Linux with X11, the desktop Tkinter window can also run from Docker:

```bash
xhost +local:docker
docker compose --profile desktop up search-desktop
```

Stop the container with `docker compose down`.

## HTTP API examples

```bash
curl 'http://localhost:8080/api/search?q=binary+search&mode=TF_IDF'
curl 'http://localhost:8080/api/autocomplete?q=alg&limit=5'
curl 'http://localhost:8080/api/autocorrect?q=microcontroler'
curl 'http://localhost:8080/api/document?id=doc10_dijkstra_shortest_path.txt&q=dijkstra'
curl 'http://localhost:8080/api/verify-standard'
```

## Tests

```bash
pytest -v
```

## Project layout

```text
DSA-Final-Project/
├── .github/workflows/          # CI tests, Docker check, and multi-OS executable builds
├── dataset/
│   ├── docs/                   # Shared 30-document dataset (unmodified)
│   └── STANDARD_TEST_CASES.md
├── docs/
│   └── DOCUMENTATION_PAPER.md
├── scripts/
│   └── build_executable.py
├── src/search_engine/
│   ├── background_workers/     # Dataset checksum watcher
│   ├── datas/                  # DTOs and index state models
│   ├── endpoints/              # Desktop GUI, web server, and CLI runner
│   ├── infrastructure/         # Settings, logging, mediator, pipelines, repository, Result[T]
│   └── services/
│       ├── dsa/                # HashMap, InvertedIndex, PrefixTrie, BinaryHeap, BKTree, DP, MergeSort
│       ├── event_handlers/     # Ranking strategies and request handlers
│       ├── interfaces/         # Strategy and snippet contracts
│       └── system_events/      # Commands and queries
├── tests/                      # Unit, benchmark, pipeline, and HTTP integration tests
├── Dockerfile
├── docker-compose.yml
├── main.py
├── pyproject.toml
├── run.bat
└── run.sh
```

## Team & Contributions

| Member | Contributions |
| :--- | :--- |
| **Magat, Lenard** | Project lead; core data structures, ranking strategies, request pipeline, Docker setup, and GitHub Actions executable builds. |
| **Calderon, Josiah D.** | Best-first `PrefixTrie` autocomplete using `subtree_max_freq` + `BinaryHeap`; lazy child-map allocation and smaller prime capacities (`CustomHashMap`, `PrefixTrie`, `BKTree`); `O(min(m, n))` Damerau-Levenshtein DP optimization; unsorted `PostingList.iter_entries()` and single-pass scoring breakdowns with unrounded `HybridPhraseRankingStrategy` boosts; BK-tree radius-2 `nodes_visited` fix; `CustomHashMap` deduplication and shared standard test-case definitions; web API input validation (`HTTP 400`), autocomplete race-condition/state fixes, safer default `127.0.0.1` bind host, and regression tests. |
| **Malaya, Josther** | Group member *(see [docs/DOCUMENTATION_PAPER.md](docs/DOCUMENTATION_PAPER.md) for final role assignment)*. |
| **Hernandez, Richter Ice** | Group member *(see [docs/DOCUMENTATION_PAPER.md](docs/DOCUMENTATION_PAPER.md) for final role assignment)*. |
| **Esperanza, Charles Gian** | Full GUI redesign and visual branding across the Tkinter desktop app (`desktop_gui.py`) and web interface (`web_host.py`); replaced the dark terminal layout with a clean light-mode workspace and Indigo-to-Teal + Warm Amber brand identity (`GradientBar`, `GradientButton`, `SegmentedControl`, custom gradient window icon, and Windows High-DPI scaling); added tabbed `Document` and `Score Breakdown` views with responsive `ttk.Treeview` tables, structured `Index Info` metric cards and `Test Cases` views, draggable split pane, mouse-hover autocomplete sync, `GET /api/documents` endpoint for browsing the corpus on startup, UI state/highlighting fixes, and updated web integration tests (`test_pipeline_and_endpoints.py`). |
