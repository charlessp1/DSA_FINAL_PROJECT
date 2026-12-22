from __future__ import annotations

import dataclasses
import json
from enum import Enum
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from search_engine.datas.dtos.search_dtos import RankingMode, SearchRequest
from search_engine.infrastructure.middleware.dependency_injection import (
    ApplicationContainer,
)
from search_engine.services.system_events.events import (
    AutocompleteQuery,
    AutocorrectQuery,
    GetCorpusStatsQuery,
    GetDocumentDetailQuery,
    RunStandardSuiteQuery,
    UnifiedSearchQuery,
)


def _to_jsonable(obj: Any) -> Any:
    if isinstance(obj, Enum):
        return obj.value
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {k: _to_jsonable(v) for k, v in dataclasses.asdict(obj).items()}
    if isinstance(obj, (list, tuple)):
        return [_to_jsonable(item) for item in obj]
    if isinstance(obj, dict):
        return {str(k): _to_jsonable(v) for k, v in obj.items()}
    return obj


_WEB_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>DSA Document Search Engine</title>
<style>
  :root {
    --bg-base: #0A0C10;
    --bg-panel: #0F1319;
    --bg-elev: #141A22;
    --bg-hover: #1B2330;
    --bg-sel: #18202C;
    --bg-alert: #1A120E;
    --border-hair: #252D3A;
    --border-strong: #364152;
    --accent: #FF5A1F;
    --cyan: #22D3EE;
    --emerald: #10B981;
    --red: #EF4444;
    --ink: #E6EDF3;
    --ink-sec: #94A0B0;
    --ink-mut: #637082;
    --hl-bg: #3D2010;
    --hl-fg: #FFB38A;
    --mono: "JetBrains Mono", "DejaVu Sans Mono", "Consolas", monospace;
    --sans: "Inter", "DejaVu Sans", "Segoe UI", system-ui, sans-serif;
  }
  * {
    box-sizing: border-box;
    border-radius: 0 !important;
    box-shadow: none !important;
  }
  html, body {
    margin: 0;
    padding: 0;
    height: 100%;
    background: var(--bg-base);
    color: var(--ink);
    font-family: var(--sans);
    font-size: 13px;
    overflow: hidden;
  }
  .app-shell {
    display: grid;
    grid-template-rows: auto auto 1fr auto;
    height: 100vh;
  }
  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--bg-panel);
    border-bottom: 1px solid var(--border-hair);
    border-left: 5px solid var(--accent);
    padding: 10px 18px;
    gap: 12px;
    flex-wrap: wrap;
  }
  .brand-title {
    font-weight: 700;
    font-size: 15px;
    letter-spacing: 0.04em;
  }
  .brand-sub {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--ink-sec);
    margin-top: 3px;
  }
  .toolbar {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-wrap: wrap;
  }
  .btn {
    background: var(--bg-elev);
    color: var(--ink-sec);
    border: 1px solid var(--border-strong);
    padding: 6px 11px;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    text-transform: uppercase;
    letter-spacing: 0.03em;
  }
  .btn:hover {
    background: var(--bg-hover);
    color: var(--ink);
    border-color: var(--accent);
  }
  .btn.active {
    background: #231915;
    color: var(--accent);
    border-color: var(--accent);
  }
  .btn.primary {
    background: var(--accent);
    color: #090B0E;
    border-color: var(--accent);
  }
  .btn.primary:hover {
    background: #FF713E;
  }
  .search-zone {
    padding: 14px 18px 10px 18px;
    position: relative;
  }
  .query-box {
    display: flex;
    border: 1px solid var(--border-strong);
    background: var(--bg-elev);
  }
  .query-box:focus-within {
    border-color: var(--accent);
  }
  .query-prompt {
    background: #181F2A;
    color: var(--accent);
    font-family: var(--mono);
    font-weight: 700;
    font-size: 12px;
    padding: 11px 14px;
    border-right: 1px solid var(--border-hair);
    user-select: none;
    display: flex;
    align-items: center;
  }
  #searchInput {
    flex: 1;
    background: transparent;
    border: none;
    outline: none;
    color: var(--ink);
    font-family: var(--mono);
    font-size: 15px;
    padding: 10px 14px;
  }
  .ac-dropdown {
    display: none;
    position: absolute;
    left: 18px;
    right: 18px;
    top: 56px;
    background: #0D1117;
    border: 1px solid var(--accent);
    z-index: 100;
  }
  .ac-head {
    display: flex;
    justify-content: space-between;
    padding: 5px 12px;
    background: #131923;
    font-family: var(--mono);
    font-size: 11px;
    color: var(--ink-mut);
    border-bottom: 1px solid var(--border-hair);
  }
  .ac-row {
    display: flex;
    justify-content: space-between;
    padding: 7px 12px;
    font-family: var(--mono);
    font-size: 12px;
    cursor: pointer;
    border-left: 3px solid transparent;
  }
  .ac-row:hover, .ac-row.selected {
    background: var(--bg-hover);
    color: var(--accent);
    border-left-color: var(--accent);
  }
  .presets {
    display: flex;
    align-items: center;
    gap: 5px;
    margin-top: 8px;
    flex-wrap: wrap;
  }
  .preset-lbl {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--ink-mut);
    margin-right: 4px;
  }
  .chip {
    background: var(--bg-elev);
    border: 1px solid var(--border-hair);
    color: var(--ink-sec);
    font-family: var(--mono);
    font-size: 11px;
    padding: 3px 8px;
    cursor: pointer;
  }
  .chip:hover {
    border-color: var(--accent);
    color: var(--ink);
  }
  .ac-banner {
    display: none;
    align-items: center;
    justify-content: space-between;
    margin-top: 8px;
    background: var(--bg-alert);
    border: 1px solid var(--accent);
    border-left: 4px solid var(--accent);
    padding: 8px 12px;
    font-family: var(--mono);
    font-size: 12px;
  }
  .ac-link {
    color: var(--accent);
    font-weight: 700;
    text-decoration: underline;
    cursor: pointer;
    margin: 0 8px;
  }
  .workspace {
    display: grid;
    grid-template-columns: 46% 54%;
    gap: 12px;
    padding: 0 18px 12px 18px;
    min-height: 0;
  }
  .pane {
    background: var(--bg-panel);
    border: 1px solid var(--border-hair);
    display: flex;
    flex-direction: column;
    min-height: 0;
  }
  .pane-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: var(--bg-elev);
    border-bottom: 1px solid var(--border-hair);
    padding: 8px 12px;
    font-family: var(--mono);
    font-size: 11px;
    font-weight: 700;
  }
  .scroll-area {
    flex: 1;
    overflow-y: auto;
    padding: 8px;
  }
  .hit-card {
    border: 1px solid var(--border-hair);
    border-left: 4px solid var(--border-strong);
    background: var(--bg-panel);
    padding: 10px 12px;
    margin-bottom: 6px;
    cursor: pointer;
  }
  .hit-card:hover {
    background: var(--bg-hover);
  }
  .hit-card.selected {
    background: var(--bg-sel);
    border-color: var(--accent);
    border-left-color: var(--accent);
  }
  .hit-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .rank-badge {
    font-family: var(--mono);
    font-weight: 700;
    font-size: 11px;
    padding: 2px 6px;
    background: #1B2330;
    color: var(--ink);
  }
  .rank-badge.top1 {
    background: var(--accent);
    color: #090B0E;
  }
  .hit-title {
    flex: 1;
    font-weight: 700;
    font-size: 13px;
  }
  .hit-score {
    font-family: var(--mono);
    font-weight: 700;
    font-size: 11px;
    color: var(--cyan);
  }
  .hit-meta {
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--ink-mut);
    margin: 5px 0;
  }
  .score-track {
    height: 3px;
    background: #1B222D;
    margin-bottom: 7px;
  }
  .score-fill {
    height: 100%;
    background: var(--cyan);
  }
  .score-fill.top1 {
    background: var(--accent);
  }
  .hit-snip {
    color: var(--ink-sec);
    font-size: 12px;
    line-height: 1.45;
  }
  .inspector-body {
    flex: 58;
    overflow-y: auto;
    padding: 14px 16px;
    line-height: 1.6;
    white-space: pre-wrap;
    font-size: 13px;
  }
  .hl {
    background: var(--hl-bg);
    color: var(--hl-fg);
    font-weight: 700;
    padding: 0 2px;
  }
  .math-zone {
    flex: 42;
    border-top: 1px solid var(--border-hair);
    background: #0C1016;
    display: flex;
    flex-direction: column;
    min-height: 0;
  }
  .math-scroll {
    flex: 1;
    overflow: auto;
    padding: 10px 12px;
    font-family: var(--mono);
    font-size: 11px;
  }
  table.math-tbl {
    width: 100%;
    border-collapse: collapse;
    font-family: var(--mono);
    font-size: 11px;
  }
  table.math-tbl th, table.math-tbl td {
    text-align: left;
    padding: 5px 8px;
    border-bottom: 1px solid #1C232F;
  }
  table.math-tbl th {
    color: var(--cyan);
  }
  .statusbar {
    display: flex;
    justify-content: space-between;
    background: var(--bg-panel);
    border-top: 1px solid var(--border-hair);
    padding: 5px 18px;
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--ink-mut);
  }
  .pass { color: var(--emerald); font-weight: 700; }
  .fail { color: var(--red); font-weight: 700; }
</style>
</head>
<body>
<div class="app-shell">
  <header class="topbar">
    <div>
      <div class="brand-title">DSA DOCUMENT SEARCH ENGINE</div>
      <div class="brand-sub" id="corpusSummary">LOADING...</div>
    </div>
    <div class="toolbar">
      <button class="btn active" id="mode-TF_IDF" onclick="setMode('TF_IDF')">TF-IDF [STD]</button>
      <button class="btn" id="mode-BM25" onclick="setMode('BM25')">OKAPI BM25</button>
      <button class="btn" id="mode-HYBRID" onclick="setMode('HYBRID')">HYBRID PHRASE</button>
      <button class="btn" onclick="loadTelemetry()">INDEX STATS</button>
      <button class="btn primary" onclick="runStandardSuite()">RUN TEST CASES</button>
    </div>
  </header>

  <section class="search-zone">
    <div class="query-box">
      <div class="query-prompt">QUERY &gt;</div>
      <input id="searchInput" type="text" autocomplete="off" spellcheck="false"
             placeholder="Search documents..." />
      <button class="btn" onclick="clearSearch()">CLEAR</button>
      <button class="btn primary" onclick="executeSearch()">SEARCH</button>
    </div>
    <div class="ac-dropdown" id="acDropdown"></div>

    <div class="presets">
      <span class="preset-lbl">QUERIES:</span>
      <button class="chip" onclick="preset('dijkstra')">dijkstra</button>
      <button class="chip" onclick="preset('binary search')">binary search</button>
      <button class="chip" onclick="preset('cache memory')">cache memory</button>
      <button class="chip" onclick="preset('inverted index')">inverted index</button>
      <button class="chip" onclick="preset('microcontroller')">microcontroller</button>
      <span class="preset-lbl" style="margin-left:10px;">| TYPOS:</span>
      <button class="chip" onclick="preset('algoritm')">algoritm</button>
      <button class="chip" onclick="preset('dijksta')">dijksta</button>
      <button class="chip" onclick="preset('microcontroler')">microcontroler</button>
      <button class="chip" onclick="preset('netwrok')">netwrok</button>
      <button class="chip" onclick="preset('binaary serch')">binaary serch</button>
    </div>

    <div class="ac-banner" id="acBanner">
      <div>
        <span>DID YOU MEAN:</span>
        <span class="ac-link" id="acSuggested" onclick="applyAutocorrect()"></span>
        <span id="acMeta" style="color:var(--ink-mut);"></span>
      </div>
      <button class="btn primary" onclick="applyAutocorrect()">APPLY</button>
    </div>
  </section>

  <main class="workspace">
    <section class="pane">
      <div class="pane-head">
        <span>RANKED DOCUMENTS</span>
        <span id="resultsMeta" style="color:var(--cyan);">READY</span>
      </div>
      <div class="scroll-area" id="resultsList"></div>
    </section>

    <section class="pane">
      <div class="pane-head">
        <span id="docHeadTitle">DOCUMENT VIEW</span>
        <span id="docHeadMeta" style="color:var(--ink-sec);">DATASET/DOCS</span>
      </div>
      <div class="inspector-body" id="docViewer"></div>
      <div class="math-zone">
        <div class="pane-head" style="color:var(--accent);" id="mathHead">
          TERM SCORE BREAKDOWN
        </div>
        <div class="math-scroll" id="mathViewer"></div>
      </div>
    </section>
  </main>

  <footer class="statusbar">
    <span>InvertedIndex · PrefixTrie · BinaryHeap · BKTree · Levenshtein DP · MergeSort</span>
    <span>[UP/DOWN/TAB] AUTOCOMPLETE · [ENTER] SEARCH</span>
  </footer>
</div>

<script>
const AC_DEBOUNCE_MS = 260;
const AC_MIN_PREFIX = 2;
let currentMode = 'TF_IDF';
let acItems = [];
let acIndex = -1;
let acActivePrefix = '';
let acLatencyMs = 0;
let acSeq = 0;
let acTimer = null;
let acAbort = null;
let lastQuery = '';
let suggestedCorrection = '';
let selectedDocId = null;

const inputEl = document.getElementById('searchInput');
const acDrop = document.getElementById('acDropdown');

function escHtml(s) {
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function setMode(m) {
  currentMode = m;
  ['TF_IDF','BM25','HYBRID'].forEach(id => {
    document.getElementById('mode-' + id).classList.toggle('active', id === m);
  });
  if (inputEl.value.trim()) executeSearch();
}

function preset(q) {
  inputEl.value = q;
  hideAc();
  executeSearch();
}

function clearSearch() {
  inputEl.value = '';
  lastQuery = '';
  hideAc();
  document.getElementById('acBanner').style.display = 'none';
  loadTelemetry();
  inputEl.focus();
}

function cancelAcPending() {
  if (acTimer !== null) {
    clearTimeout(acTimer);
    acTimer = null;
  }
  if (acAbort !== null) {
    acAbort.abort();
    acAbort = null;
  }
}

function hideAc() {
  cancelAcPending();
  acSeq += 1;
  acItems = [];
  acIndex = -1;
  acActivePrefix = '';
  acLatencyMs = 0;
  acDrop.style.display = 'none';
}

inputEl.addEventListener('input', () => {
  hideAc();
  const raw = inputEl.value;
  const tailMatch = raw.match(/[a-zA-Z0-9]+$/);
  if (!tailMatch || tailMatch[0].length < AC_MIN_PREFIX) {
    return;
  }

  const seq = acSeq;
  acTimer = setTimeout(async () => {
    acTimer = null;
    const currentRaw = inputEl.value;
    const currentTail = currentRaw.match(/[a-zA-Z0-9]+$/);
    if (!currentTail || currentTail[0].length < AC_MIN_PREFIX) {
      hideAc();
      return;
    }

    const controller = new AbortController();
    acAbort = controller;
    try {
      const res = await fetch(
        '/api/autocomplete?q=' + encodeURIComponent(currentRaw) + '&limit=8',
        { signal: controller.signal }
      );
      const data = await res.json();
      if (seq !== acSeq) return;
      acAbort = null;
      if (!data.is_success || !data.value.suggestions.length) {
        hideAc();
        return;
      }
      const suggestions = data.value.suggestions;
      if (suggestions.length === 1 && suggestions[0].completed_query.toLowerCase() === currentRaw.toLowerCase()) {
        hideAc();
        return;
      }
      acItems = suggestions;
      acIndex = 0;
      acActivePrefix = data.value.active_prefix;
      acLatencyMs = data.value.latency_ms;
      renderAc();
    } catch (err) {
      if (err && err.name === 'AbortError') return;
      hideAc();
    }
  }, AC_DEBOUNCE_MS);
});

function renderAc() {
  let html = `<div class="ac-head"><span>SUGGESTIONS FOR '${escHtml(acActivePrefix)}'</span><span style="color:var(--cyan)">${acLatencyMs.toFixed(3)} ms · [TAB] COMPLETE</span></div>`;
  acItems.forEach((it, idx) => {
    const cls = idx === acIndex ? 'ac-row selected' : 'ac-row';
    html += `<div class="${cls}" onmousedown="pickAc(${idx}, true)"><span>${escHtml(it.completed_query)}</span><span style="color:var(--ink-sec)">FREQ: ${it.frequency}</span></div>`;
  });
  acDrop.innerHTML = html;
  acDrop.style.display = 'block';
}

function pickAc(idx, runNow) {
  if (!acItems[idx]) return;
  inputEl.value = acItems[idx].completed_query;
  hideAc();
  if (runNow) executeSearch();
}

inputEl.addEventListener('keydown', (e) => {
  if (acItems.length) {
    if (e.key === 'ArrowDown') { e.preventDefault(); acIndex = (acIndex + 1) % acItems.length; renderAc(); return; }
    if (e.key === 'ArrowUp') { e.preventDefault(); acIndex = (acIndex - 1 + acItems.length) % acItems.length; renderAc(); return; }
    if (e.key === 'Tab') { e.preventDefault(); pickAc(Math.max(0, acIndex), false); return; }
    if (e.key === 'Escape') { hideAc(); return; }
  }
  if (e.key === 'Enter') { e.preventDefault(); hideAc(); executeSearch(); }
});

document.addEventListener('click', (e) => {
  if (e.target !== inputEl && !acDrop.contains(e.target)) hideAc();
});

function applyAutocorrect() {
  if (!suggestedCorrection) return;
  inputEl.value = suggestedCorrection;
  executeSearch();
}

async function executeSearch() {
  hideAc();
  const q = inputEl.value.trim();
  lastQuery = q;
  if (!q) { loadTelemetry(); return; }

  const res = await fetch(`/api/search?q=${encodeURIComponent(q)}&mode=${currentMode}&page=1&pageSize=30`);
  const payload = await res.json();
  if (!payload.is_success) {
    document.getElementById('acBanner').style.display = 'none';
    document.getElementById('resultsMeta').textContent = `ERROR ${payload.status_code || 400}`;
    document.getElementById('resultsList').innerHTML = `<div style="padding:24px;font-family:var(--mono);color:var(--red);">${escHtml(payload.error || 'Search request failed.')}</div>`;
    return;
  }
  const d = payload.value;

  const banner = document.getElementById('acBanner');
  if (d.autocorrect.has_correction) {
    suggestedCorrection = d.autocorrect.suggested_query;
    document.getElementById('acSuggested').textContent = d.autocorrect.suggested_query;
    const details = d.autocorrect.corrections.map(c => `'${c.original_token}' -> '${c.corrected_token}' [ED:${c.edit_distance}]`).join(', ');
    document.getElementById('acMeta').textContent = `(${details} | VISITED: ${d.autocorrect.total_nodes_visited}/${d.autocorrect.vocabulary_size})`;
    banner.style.display = 'flex';
  } else {
    suggestedCorrection = '';
    banner.style.display = 'none';
  }

  document.getElementById('resultsMeta').textContent = `${d.results.total_count} MATCHES | ${d.latency_ms.toFixed(2)} ms | ${d.mode}`;
  const listEl = document.getElementById('resultsList');
  const hits = d.results.items;
  if (!hits.length) {
    listEl.innerHTML = `<div style="padding:24px;font-family:var(--mono);color:var(--accent);">NO MATCHING DOCUMENTS</div>`;
    document.getElementById('docViewer').textContent = `Query '${q}' returned 0 matches.`;
    document.getElementById('mathViewer').innerHTML = '';
    return;
  }

  const maxScore = hits[0].score || 1;
  listEl.innerHTML = hits.map(h => {
    const pct = Math.max(4, Math.min(100, (h.score / maxScore) * 100));
    const topCls = h.rank === 1 ? 'top1' : '';
    return `<div class="hit-card" id="card-${h.doc_id}" onclick="selectDoc('${h.doc_id}')">
      <div class="hit-top">
        <span class="rank-badge ${topCls}">#${String(h.rank).padStart(2,'0')}</span>
        <span class="hit-title">${escHtml(h.title)}</span>
        <span class="hit-score">SCORE ${h.score.toFixed(6)}</span>
      </div>
      <div class="hit-meta">${escHtml(h.doc_id)} | MATCHED ${h.matched_terms.length}/${h.query_term_count} [${escHtml(h.matched_terms.join(', '))}] | ${h.token_count} WORDS</div>
      <div class="score-track"><div class="score-fill ${topCls}" style="width:${pct}%"></div></div>
      <div class="hit-snip">${escHtml(h.snippet)}</div>
    </div>`;
  }).join('');

  selectDoc(hits[0].doc_id);
}

async function selectDoc(docId) {
  selectedDocId = docId;
  document.querySelectorAll('.hit-card').forEach(el => {
    el.classList.toggle('selected', el.id === 'card-' + docId);
  });
  const res = await fetch(`/api/document?id=${encodeURIComponent(docId)}&q=${encodeURIComponent(lastQuery)}&mode=${currentMode}`);
  const payload = await res.json();
  if (!payload.is_success) return;
  const doc = payload.value;

  document.getElementById('docHeadTitle').textContent = `DOCUMENT // ${doc.doc_id}`;
  document.getElementById('docHeadMeta').textContent = `${doc.token_count} WORDS | ${doc.unique_token_count} UNIQUE | SHA256:${doc.sha256_hex.slice(0,12)}`;

  const raw = doc.raw_content;
  const spans = doc.highlight_spans;
  let out = '';
  let cursor = 0;
  for (const [s, e] of spans) {
    if (s < cursor) continue;
    out += escHtml(raw.slice(cursor, s));
    out += `<span class="hl">${escHtml(raw.slice(s, e))}</span>`;
    cursor = e;
  }
  out += escHtml(raw.slice(cursor));
  document.getElementById('docViewer').innerHTML = out;

  document.getElementById('mathHead').textContent = `TERM SCORE BREAKDOWN // ${currentMode} (${doc.doc_id})`;
  if (!doc.term_breakdown.length) {
    document.getElementById('mathViewer').innerHTML = `<span style="color:var(--ink-mut)">Run a search query to view per-term TF-IDF / BM25 scoring math and token positions.</span>`;
    return;
  }
  let rows = doc.term_breakdown.map(r => `<tr>
    <td style="color:var(--accent);font-weight:700">${escHtml(r.term)}</td>
    <td>${r.term_frequency}</td>
    <td>${r.title_frequency}</td>
    <td>${r.normalized_tf.toFixed(6)}</td>
    <td>${r.document_frequency}</td>
    <td>${r.idf.toFixed(6)}</td>
    <td style="color:var(--cyan);font-weight:700">${r.term_score.toFixed(6)}</td>
    <td style="color:var(--ink-sec)">[${r.positions.slice(0,12).join(', ')}${r.positions.length>12?', ...':''}]</td>
  </tr>`).join('');
  document.getElementById('mathViewer').innerHTML = `<table class="math-tbl">
    <thead><tr><th>TERM</th><th>RAW_TF</th><th>TITLE</th><th>NORM_TF</th><th>DF</th><th>IDF</th><th>SCORE</th><th>POSITIONS</th></tr></thead>
    <tbody>${rows}</tbody>
  </table>`;
}

async function loadTelemetry() {
  const res = await fetch('/api/stats');
  const payload = await res.json();
  if (!payload.is_success) return;
  const st = payload.value;
  document.getElementById('corpusSummary').textContent =
    `CORPUS: ${st.document_count} DOCS | ${st.total_tokens.toLocaleString()} TOKENS | ${st.vocabulary_size.toLocaleString()} UNIQUE VOCAB | INDEXED IN ${st.index_build_ms.toFixed(2)} ms`;
  document.getElementById('docHeadTitle').textContent = 'INDEX DIAGNOSTICS';
  document.getElementById('docHeadMeta').textContent = 'SHA256:' + st.corpus_fingerprint.slice(0,14);
  document.getElementById('docViewer').innerHTML = `<div style="font-family:var(--mono);font-size:12px;">` +
    `<div style="color:var(--accent);font-weight:700;margin-bottom:8px;">DATA STRUCTURES &amp; INDEX SUMMARY</div>` +
    `1. POSITIONAL INVERTED INDEX (CustomHashMap + FNV-1a 64-bit)\n` +
    `   - Documents Indexed       : ${st.document_count}\n` +
    `   - Total Corpus Tokens     : ${st.total_tokens}\n` +
    `   - Unique Vocabulary Terms : ${st.vocabulary_size}\n` +
    `   - Bucket Capacity         : ${st.hash_bucket_capacity} (Load Factor: ${st.hash_load_factor})\n` +
    `   - Collision Chains        : ${st.hash_collision_chains} (Max Chain: ${st.hash_max_chain_length})\n\n` +
    `2. PREFIX TRIE + BINARY HEAP (Autocomplete)\n` +
    `   - Trie Nodes              : ${st.trie_node_count}\n\n` +
    `3. BK-TREE + LEVENSHTEIN DP (Autocorrect)\n` +
    `   - BK-Tree Vocabulary Nodes: ${st.bk_tree_size}\n` +
    `</div>`;
  document.getElementById('mathViewer').innerHTML = `<span style="color:var(--ink-mut)">Select a query or click RUN TEST CASES.</span>`;
}

async function runStandardSuite() {
  const res = await fetch('/api/verify-standard');
  const payload = await res.json();
  if (!payload.is_success) return;
  const rep = payload.value;
  document.getElementById('docHeadTitle').textContent = 'STANDARD_TEST_CASES.MD VERIFICATION';
  document.getElementById('docHeadMeta').textContent = `${rep.passed_count}/${rep.total_count} PASSED IN ${rep.total_duration_ms.toFixed(2)} ms`;
  let html = `<div style="font-family:var(--mono);font-size:12px;">`;
  html += `<div class="${rep.all_passed?'pass':'fail'}" style="margin-bottom:10px;">[${rep.all_passed?'ALL 16/16 TEST CASES PASSED':'FAILURE DETECTED'}] (${rep.total_duration_ms.toFixed(2)} ms)</div>`;
  rep.cases.forEach(c => {
    html += `<div style="margin-bottom:6px;"><span class="${c.passed?'pass':'fail'}">[${c.passed?'PASS':'FAIL'}]</span> <b>${escHtml(c.category)}</b> :: '${escHtml(c.input_text)}' -> <span style="color:var(--ink-sec)">${escHtml(c.actual)}</span> (${c.latency_ms.toFixed(3)} ms)</div>`;
  });
  html += `</div>`;
  document.getElementById('docViewer').innerHTML = html;
}

loadTelemetry();
</script>
</body>
</html>
"""


def create_http_handler(container: ApplicationContainer) -> type[BaseHTTPRequestHandler]:
    class SearchEngineHTTPHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            container.logger.debug("HTTP %s - " + fmt, self.address_string(), *args)

        def _send_json(self, payload: Any, status: int = 200) -> None:
            body = json.dumps(_to_jsonable(payload), ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, html: str, status: int = 200) -> None:
            body = html.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            params = parse_qs(parsed.query)

            if path == "/":
                self._send_html(_WEB_HTML)
                return

            if path == "/api/health":
                self._send_json(
                    {
                        "status": "healthy",
                        "indexed": container.state.is_initialized,
                        "documents": container.state.inverted_index.document_count,
                        "vocabulary": container.state.inverted_index.vocabulary_size,
                    }
                )
                return

            if path == "/api/stats":
                res = container.mediator.send(GetCorpusStatsQuery())
                self._send_json(res, status=res.status_code)
                return

            if path == "/api/search":
                q = params.get("q", [""])[0]
                mode_raw = params.get("mode", ["TF_IDF"])[0].upper()
                try:
                    mode = RankingMode(mode_raw)
                except ValueError:
                    self._send_json(
                        {"is_success": False, "status_code": 400, "error": f"Unknown mode {mode_raw}"},
                        status=400,
                    )
                    return
                try:
                    page = int(params.get("page", ["1"])[0])
                    page_size = int(params.get("pageSize", ["20"])[0])
                except ValueError:
                    self._send_json(
                        {
                            "is_success": False,
                            "status_code": 400,
                            "error": "Query parameters 'page' and 'pageSize' must be integers.",
                        },
                        status=400,
                    )
                    return
                res = container.mediator.send(
                    UnifiedSearchQuery(
                        SearchRequest(query=q, mode=mode, page=page, page_size=page_size)
                    )
                )
                self._send_json(res, status=res.status_code)
                return

            if path == "/api/autocomplete":
                q = params.get("q", [""])[0]
                try:
                    limit = int(params.get("limit", ["8"])[0])
                except ValueError:
                    self._send_json(
                        {
                            "is_success": False,
                            "status_code": 400,
                            "error": "Query parameter 'limit' must be an integer.",
                        },
                        status=400,
                    )
                    return
                res = container.mediator.send(AutocompleteQuery(raw_input=q, limit=limit))
                self._send_json(res, status=res.status_code)
                return

            if path == "/api/autocorrect":
                q = params.get("q", [""])[0]
                res = container.mediator.send(AutocorrectQuery(query=q))
                self._send_json(res, status=res.status_code)
                return

            if path == "/api/document":
                doc_id = params.get("id", [""])[0]
                q = params.get("q", [""])[0]
                mode_raw = params.get("mode", ["TF_IDF"])[0].upper()
                try:
                    mode = RankingMode(mode_raw)
                except ValueError:
                    self._send_json(
                        {
                            "is_success": False,
                            "status_code": 400,
                            "error": f"Unknown mode {mode_raw}",
                        },
                        status=400,
                    )
                    return
                res = container.mediator.send(
                    GetDocumentDetailQuery(doc_id=doc_id, query=q, mode=mode)
                )
                self._send_json(res, status=res.status_code)
                return

            if path == "/api/verify-standard":
                res = container.mediator.send(RunStandardSuiteQuery())
                self._send_json(res, status=res.status_code)
                return

            self._send_json(
                {"is_success": False, "status_code": 404, "error": "Endpoint not found."},
                status=HTTPStatus.NOT_FOUND,
            )

    return SearchEngineHTTPHandler


def create_web_server(
    container: ApplicationContainer,
    host: str | None = None,
    port: int | None = None,
) -> ThreadingHTTPServer:
    bind_host = host if host is not None else container.settings.host
    bind_port = port if port is not None else container.settings.port
    handler_cls = create_http_handler(container)
    return ThreadingHTTPServer((bind_host, bind_port), handler_cls)


def launch_web_host(
    container: ApplicationContainer,
    host: str | None = None,
    port: int | None = None,
) -> None:
    server = create_web_server(container, host=host, port=port)
    actual_host, actual_port = server.server_address[:2]
    container.logger.info(
        "Web UI and API listening on http://%s:%s",
        actual_host,
        actual_port,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        container.logger.info("Shutting down web server...")
    finally:
        server.server_close()
        container.shutdown()
