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
<title>Document Search</title>
<style>
  :root {
    --bg-app: #F4F6F9;
    --bg-search-band: #ECF2F8;
    --bg-surface: #FFFFFF;
    --bg-subtle: #F8FAFC;
    --bg-tint-strip: #F3F7FC;
    --bg-segment: #EBEEF2;
    --bg-hover: #F1F5F9;
    --bg-selected: #EFF6FF;
    --bg-warning: #FFFBEB;
    --bg-pass: #F0FDF4;
    --bg-fail: #FEF2F2;

    --border-light: #E2E8F0;
    --border-band: #DAE4F0;
    --border-input: #C7D4E4;
    --border-hover: #94A3B8;
    --border-warning: #F3D19C;
    --border-pass: #BBF7D0;
    --border-fail: #FECACA;

    --brand-navy: #0F1E46;
    --brand-indigo: #1E40AF;
    --brand-teal-dark: #0F6B75;

    --accent: #2563EB;
    --accent-hover: #1D4ED8;
    --accent-soft: #DBEAFE;
    --accent-text: #1E40AF;

    --teal: #0D9488;
    --teal-hover: #0F766E;
    --teal-soft: #F0FDFA;
    --teal-border: #B2EFE4;
    --teal-text: #0F766E;

    --amber: #D97706;

    --grad-header: linear-gradient(100deg, #0F1E46 0%, #1D4ED8 48%, #0F6B75 100%);
    --grad-stripe: linear-gradient(90deg, #2563EB 0%, #0D9488 58%, #F59E0B 100%);
    --grad-accent: linear-gradient(135deg, #2563EB 0%, #0D9488 100%);
    --grad-accent-hover: linear-gradient(135deg, #1D4ED8 0%, #0F766E 100%);

    --ink-primary: #0F172A;
    --ink-body: #334155;
    --ink-secondary: #475569;
    --ink-muted: #64748B;
    --ink-placeholder: #94A3B8;
    --ink-warning: #92400E;
    --ink-pass: #15803D;
    --ink-fail: #B91C1C;

    --hl-bg: #FEF08A;
    --hl-fg: #0F172A;

    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace;
    --radius-sm: 5px;
    --radius-md: 8px;
  }

  * {
    box-sizing: border-box;
  }

  html, body {
    margin: 0;
    padding: 0;
    height: 100%;
    background: var(--bg-app);
    color: var(--ink-primary);
    font-family: var(--sans);
    font-size: 14px;
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }

  .app-shell {
    display: grid;
    grid-template-rows: auto auto 1fr auto;
    height: 100vh;
    overflow: hidden;
  }

  /* Brand Gradient Header */
  .topbar-wrap {
    background: var(--grad-header);
  }

  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 24px;
    gap: 16px;
    flex-wrap: wrap;
  }

  .brand-stripe {
    height: 3px;
    background: var(--grad-stripe);
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .brand-mark {
    width: 32px;
    height: 32px;
    border-radius: 7px;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(147, 197, 253, 0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .brand-title {
    font-weight: 650;
    font-size: 16px;
    color: #FFFFFF;
    letter-spacing: -0.01em;
  }

  .brand-sub {
    font-size: 13px;
    color: #BFDBFE;
  }

  .toolbar {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .toolbar-label {
    font-size: 12.5px;
    color: #CBE6EA;
  }

  .segmented {
    display: inline-flex;
    background: rgba(8, 35, 58, 0.35);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 7px;
    padding: 2px;
    gap: 2px;
  }

  .seg-btn {
    border: 1px solid transparent;
    background: transparent;
    color: #E2F5F7;
    font-family: var(--sans);
    font-size: 12.5px;
    font-weight: 500;
    padding: 4px 11px;
    border-radius: 5px;
    cursor: pointer;
    transition: background 0.12s ease, color 0.12s ease;
  }

  .seg-btn:hover:not(.active) {
    color: #FFFFFF;
    background: rgba(255, 255, 255, 0.12);
  }

  .seg-btn.active {
    background: #FFFFFF;
    color: var(--brand-navy);
    font-weight: 600;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.18);
  }

  .divider-v {
    width: 1px;
    height: 20px;
    background: rgba(255, 255, 255, 0.22);
    margin: 0 4px;
  }

  .btn {
    border: 1px solid var(--border-input);
    background: var(--bg-surface);
    color: var(--ink-body);
    font-family: var(--sans);
    font-size: 13px;
    font-weight: 500;
    padding: 6px 12px;
    border-radius: var(--radius-sm);
    cursor: pointer;
    transition: background 0.12s ease, border-color 0.12s ease, color 0.12s ease, transform 0.1s ease;
  }

  .btn:hover {
    background: var(--bg-hover);
    border-color: var(--border-hover);
    color: var(--ink-primary);
  }

  .btn.ghost {
    border-color: transparent;
    background: transparent;
    color: #E6F6F8;
  }

  .btn.ghost:hover {
    background: rgba(255, 255, 255, 0.14);
    border-color: rgba(255, 255, 255, 0.22);
    color: #FFFFFF;
  }

  .btn.ghost.active {
    background: #FFFFFF;
    color: var(--brand-navy);
    border-color: #FFFFFF;
    font-weight: 600;
  }

  .btn.primary {
    background: var(--grad-accent);
    border: none;
    color: #FFFFFF;
    font-weight: 600;
    padding: 8px 18px;
    box-shadow: 0 1px 2px rgba(15, 30, 70, 0.18);
  }

  .btn.primary:hover {
    background: var(--grad-accent-hover);
    color: #FFFFFF;
  }

  /* Soft Brand-Tinted Search Band */
  .search-zone {
    padding: 16px 24px 13px 24px;
    position: relative;
    background: linear-gradient(180deg, #EBF2FA 0%, #F4F6F9 100%);
    border-bottom: 1px solid var(--border-band);
  }

  .search-inner {
    position: relative;
  }

  .query-box {
    display: flex;
    align-items: center;
    background: var(--bg-surface);
    border: 1px solid var(--border-input);
    border-radius: var(--radius-md);
    padding: 4px 5px 4px 12px;
    box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
    transition: border-color 0.12s ease, box-shadow 0.12s ease;
  }

  .query-box:focus-within {
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
  }

  .search-icon {
    width: 18px;
    height: 18px;
    color: var(--ink-muted);
    flex-shrink: 0;
    margin-right: 10px;
  }

  #searchInput {
    flex: 1;
    border: none;
    outline: none;
    background: transparent;
    color: var(--ink-primary);
    font-family: var(--sans);
    font-size: 14.5px;
    padding: 7px 4px;
  }

  #searchInput::placeholder {
    color: var(--ink-placeholder);
  }

  .clear-btn {
    display: none;
    border: none;
    background: transparent;
    color: var(--ink-muted);
    font-size: 18px;
    line-height: 1;
    padding: 4px 10px;
    cursor: pointer;
    border-radius: 4px;
  }

  .clear-btn:hover {
    color: var(--ink-primary);
    background: var(--bg-hover);
  }

  /* Autocomplete Dropdown */
  .ac-dropdown {
    display: none;
    position: absolute;
    left: 0;
    right: 0;
    top: calc(100% + 5px);
    background: var(--bg-surface);
    border: 1px solid var(--border-input);
    border-radius: var(--radius-md);
    box-shadow: 0 10px 25px rgba(15, 23, 42, 0.1);
    overflow: hidden;
    z-index: 100;
  }

  .ac-list {
    padding: 4px 0;
  }

  .ac-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 14px;
    font-size: 13.5px;
    cursor: pointer;
    border-left: 3px solid transparent;
    color: var(--ink-primary);
  }

  .ac-row.selected {
    background: var(--bg-selected);
    color: var(--accent-text);
    font-weight: 600;
    border-left-color: var(--accent);
  }

  .ac-freq {
    font-size: 12px;
    color: var(--ink-muted);
    font-weight: 400;
  }

  .ac-row.selected .ac-freq {
    color: var(--accent-text);
  }

  .ac-foot {
    display: flex;
    justify-content: space-between;
    padding: 6px 14px;
    background: var(--bg-subtle);
    border-top: 1px solid var(--border-light);
    font-size: 11.5px;
    color: var(--ink-muted);
  }

  /* Quiet Example Links */
  .examples {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
    padding-left: 2px;
    font-size: 12px;
    color: var(--ink-muted);
  }

  .ex-link {
    background: none;
    border: none;
    padding: 0;
    color: var(--ink-secondary);
    font-family: var(--sans);
    font-size: 12px;
    cursor: pointer;
  }

  .ex-link:hover {
    color: var(--accent);
    text-decoration: underline;
  }

  .ex-dot {
    color: var(--border-hover);
    user-select: none;
  }

  .ex-group-label {
    font-weight: 600;
    color: var(--accent-text);
  }

  .ex-group-sep {
    margin-left: 12px;
    font-weight: 600;
    color: var(--teal-text);
  }

  .ex-link.typo:hover {
    color: var(--teal-text);
  }

  /* Gentle Autocorrect Banner */
  .ac-banner {
    display: none;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-top: 10px;
    background: var(--bg-warning);
    border: 1px solid var(--border-warning);
    border-left: 4px solid var(--amber);
    border-radius: var(--radius-sm);
    padding: 8px 14px;
    font-size: 13px;
    color: var(--ink-warning);
  }

  .ac-link {
    color: var(--accent);
    font-weight: 600;
    text-decoration: underline;
    cursor: pointer;
    margin: 0 3px;
  }

  .ac-meta {
    color: var(--ink-muted);
    font-size: 12px;
    margin-left: 8px;
  }

  /* Main Workspace */
  .workspace {
    display: grid;
    grid-template-columns: minmax(310px, 38%) 1fr;
    gap: 14px;
    padding: 14px 24px 14px 24px;
    min-height: 0;
  }

  .pane {
    background: var(--bg-surface);
    border: 1px solid var(--border-light);
    border-radius: var(--radius-md);
    display: flex;
    flex-direction: column;
    min-height: 0;
    overflow: hidden;
  }

  .pane-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: var(--bg-subtle);
    border-bottom: 1px solid var(--border-light);
    padding: 0 16px;
    min-height: 42px;
    gap: 12px;
  }

  .pane-title {
    font-size: 13px;
    font-weight: 600;
    color: var(--ink-primary);
  }

  .pane-meta {
    font-size: 12px;
    color: var(--ink-muted);
  }

  .tabs {
    display: flex;
    align-items: stretch;
    gap: 20px;
    height: 42px;
  }

  .tab-btn {
    position: relative;
    border: none;
    background: transparent;
    color: var(--ink-muted);
    font-family: var(--sans);
    font-size: 13px;
    font-weight: 500;
    padding: 0 2px;
    cursor: pointer;
    transition: color 0.12s ease;
  }

  .tab-btn:hover {
    color: var(--ink-primary);
  }

  .tab-btn.active {
    color: var(--brand-navy);
    font-weight: 600;
  }

  .tab-btn.active::after {
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    height: 3px;
    background: var(--grad-accent);
    border-radius: 2px 2px 0 0;
  }

  .scroll-area {
    flex: 1;
    overflow-y: auto;
  }

  /* Results / Document List Items */
  .list-item {
    position: relative;
    padding: 12px 16px;
    border-bottom: 1px solid #EEF0F4;
    cursor: pointer;
    transition: background 0.1s ease;
  }

  .list-item:last-child {
    border-bottom: none;
  }

  .list-item:hover {
    background: var(--bg-hover);
  }

  .list-item.selected {
    background: var(--bg-selected);
  }

  .list-item.selected::before {
    content: "";
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    width: 4px;
    background: linear-gradient(180deg, #2563EB 0%, #0D9488 100%);
  }

  .item-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
  }

  .item-rank {
    font-size: 12.5px;
    font-weight: 600;
    color: var(--teal-text);
    min-width: 18px;
  }

  .item-rank.top1 {
    color: var(--accent);
  }

  .item-title {
    flex: 1;
    font-weight: 600;
    font-size: 13.5px;
    color: var(--ink-primary);
    line-height: 1.35;
  }

  .list-item.selected .item-title {
    color: var(--accent-text);
  }

  .score-pill {
    font-family: var(--mono);
    font-size: 11.5px;
    padding: 2px 7px;
    border-radius: 4px;
    background: var(--teal-soft);
    color: var(--teal-text);
    border: 1px solid var(--teal-border);
    flex-shrink: 0;
  }

  .score-pill.top1 {
    background: var(--accent-soft);
    color: var(--accent-text);
    border-color: #BFDBFE;
    font-weight: 600;
  }

  .item-sub {
    font-size: 12px;
    color: var(--ink-muted);
    margin-top: 3px;
  }

  .item-snip {
    font-size: 12.5px;
    color: var(--ink-secondary);
    line-height: 1.5;
    margin: 6px 0 8px 0;
  }

  .item-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
  }

  .term-tags {
    display: flex;
    gap: 5px;
    flex-wrap: wrap;
  }

  .term-tag {
    font-size: 11.5px;
    background: var(--teal-soft);
    color: var(--teal-text);
    border: 1px solid var(--teal-border);
    padding: 1px 7px;
    border-radius: 4px;
  }

  .word-count {
    font-size: 11.5px;
    color: var(--ink-muted);
  }

  /* Document Reader */
  .view-panel {
    display: none;
    flex: 1;
    flex-direction: column;
    min-height: 0;
  }

  .view-panel.active {
    display: flex;
  }

  .reader-body {
    flex: 1;
    overflow-y: auto;
    padding: 26px 32px;
  }

  .article-title {
    margin: 0 0 6px 0;
    font-size: 20px;
    font-weight: 700;
    color: var(--ink-primary);
    line-height: 1.3;
    letter-spacing: -0.015em;
  }

  .article-meta {
    font-size: 12.5px;
    color: var(--ink-muted);
    margin-bottom: 20px;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--border-light);
  }

  .article-content {
    color: var(--ink-body);
    font-size: 14.5px;
    line-height: 1.75;
    white-space: pre-wrap;
    max-width: 72ch;
  }

  mark.hl {
    background: var(--hl-bg);
    color: var(--hl-fg);
    font-weight: 600;
    padding: 1px 2px;
    border-radius: 2px;
  }

  .reader-footer {
    display: none;
    align-items: center;
    justify-content: space-between;
    padding: 10px 24px;
    background: var(--bg-tint-strip);
    border-top: 1px solid var(--border-band);
    font-size: 12.5px;
    color: var(--teal-text);
  }

  .link-btn {
    border: none;
    background: none;
    color: var(--accent);
    font-family: var(--sans);
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    padding: 0;
  }

  .link-btn:hover {
    color: var(--accent-hover);
    text-decoration: underline;
  }

  /* Score Breakdown & Tables */
  .panel-pad {
    padding: 20px 24px;
    flex: 1;
    overflow-y: auto;
  }

  .panel-heading {
    margin: 0 0 4px 0;
    font-size: 15px;
    font-weight: 650;
    color: var(--ink-primary);
  }

  .panel-sub {
    margin: 0 0 16px 0;
    font-size: 13px;
    color: var(--ink-muted);
  }

  table.clean-tbl {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
  }

  table.clean-tbl th {
    text-align: left;
    padding: 9px 10px;
    background: var(--bg-subtle);
    color: var(--ink-secondary);
    font-weight: 600;
    font-size: 11.5px;
    border-top: 1px solid var(--border-light);
    border-bottom: 1px solid var(--border-light);
  }

  table.clean-tbl td {
    padding: 9px 10px;
    border-bottom: 1px solid #EEF0F4;
    color: var(--ink-body);
  }

  table.clean-tbl tbody tr:nth-child(even) {
    background: var(--bg-subtle);
  }

  .num {
    font-family: var(--mono);
    text-align: right;
    font-size: 12px;
  }

  table.clean-tbl th.num {
    text-align: right;
  }

  .bd-footer {
    padding: 12px 24px;
    background: var(--bg-subtle);
    border-top: 1px solid var(--border-light);
    font-size: 12.5px;
  }

  .bd-total {
    font-weight: 600;
    color: var(--ink-primary);
  }

  .bd-legend {
    font-size: 11.5px;
    color: var(--ink-muted);
    margin-top: 2px;
  }

  /* Index Info View */
  .metrics-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 22px;
  }

  .metric-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-light);
    border-top: 3px solid var(--accent);
    border-radius: var(--radius-sm);
    padding: 12px 14px;
  }

  .metric-card.navy { border-top-color: var(--brand-navy); }
  .metric-card.indigo { border-top-color: var(--accent); }
  .metric-card.teal { border-top-color: var(--teal); }
  .metric-card.amber { border-top-color: var(--amber); }

  .metric-val {
    font-size: 20px;
    font-weight: 700;
    color: var(--ink-primary);
    line-height: 1.2;
  }

  .metric-lbl {
    font-size: 12px;
    color: var(--ink-muted);
    margin-top: 3px;
  }

  .kv-section {
    margin-bottom: 18px;
  }

  .kv-title {
    font-size: 13.5px;
    font-weight: 600;
    color: var(--ink-primary);
    margin: 0 0 2px 0;
  }

  .kv-desc {
    font-size: 12.5px;
    color: var(--ink-muted);
    margin: 0 0 8px 0;
  }

  .kv-box {
    border: 1px solid var(--border-light);
    border-radius: var(--radius-sm);
    overflow: hidden;
  }

  .kv-row {
    display: flex;
    justify-content: space-between;
    padding: 8px 14px;
    border-bottom: 1px solid #EEF0F4;
    font-size: 13px;
  }

  .kv-row:last-child {
    border-bottom: none;
  }

  .kv-key {
    color: var(--ink-secondary);
  }

  .kv-val {
    font-family: var(--mono);
    font-size: 12.5px;
    color: var(--ink-primary);
  }

  /* Test Suite View */
  .test-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 11px 16px;
    border-radius: var(--radius-sm);
    margin-bottom: 16px;
    border: 1px solid var(--border-pass);
    background: var(--bg-pass);
    color: var(--ink-pass);
  }

  .test-banner.fail {
    border-color: var(--border-fail);
    background: var(--bg-fail);
    color: var(--ink-fail);
  }

  .badge-pass, .badge-fail {
    display: inline-block;
    font-size: 11.5px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 999px;
  }

  .badge-pass {
    background: var(--bg-pass);
    color: var(--ink-pass);
    border: 1px solid var(--border-pass);
  }

  .badge-fail {
    background: var(--bg-fail);
    color: var(--ink-fail);
    border: 1px solid var(--border-fail);
  }

  .empty-state {
    padding: 28px 20px;
    color: var(--ink-secondary);
  }

  .empty-state h3 {
    margin: 0 0 6px 0;
    font-size: 14.5px;
    color: var(--ink-primary);
  }

  /* Status Bar */
  .statusbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: var(--bg-surface);
    border-top: 1px solid var(--border-light);
    padding: 6px 24px;
    font-size: 12px;
    color: var(--ink-muted);
  }

  .status-dot {
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--teal);
    margin-right: 8px;
    vertical-align: middle;
  }

  @media (max-width: 860px) {
    .app-shell {
      height: auto;
      min-height: 100vh;
      overflow: auto;
    }
    .workspace {
      grid-template-columns: 1fr;
    }
    .metrics-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
</style>
</head>
<body>
<div class="app-shell">
  <div class="topbar-wrap">
    <header class="topbar">
      <div class="brand">
        <div class="brand-mark" aria-hidden="true">
          <svg width="17" height="17" viewBox="0 0 20 20" fill="none">
            <circle cx="8.8" cy="8.8" r="5.5" stroke="#FFFFFF" stroke-width="2"></circle>
            <path d="M13 13L17.2 17.2" stroke="#5EEAD4" stroke-width="2.2" stroke-linecap="round"></path>
          </svg>
        </div>
        <div class="brand-title">Document Search</div>
        <div class="brand-sub" id="corpusSummary">Loading index...</div>
      </div>
      <div class="toolbar">
        <span class="toolbar-label">Ranking</span>
        <div class="segmented" role="group" aria-label="Ranking strategy">
          <button class="seg-btn active" id="mode-TF_IDF" onclick="setMode('TF_IDF')">TF-IDF</button>
          <button class="seg-btn" id="mode-BM25" onclick="setMode('BM25')">BM25</button>
          <button class="seg-btn" id="mode-HYBRID" onclick="setMode('HYBRID')">Hybrid</button>
        </div>
        <div class="divider-v"></div>
        <button class="btn ghost" id="btnIndexInfo" onclick="toggleIndexInfo()">Index Info</button>
        <button class="btn ghost" id="btnTestCases" onclick="openStandardSuite(false)">Test Cases</button>
      </div>
    </header>
    <div class="brand-stripe"></div>
  </div>

  <section class="search-zone">
    <div class="search-inner">
      <div class="query-box">
        <svg class="search-icon" viewBox="0 0 20 20" fill="none" stroke-width="1.9" aria-hidden="true">
          <circle cx="9" cy="9" r="5.8" stroke="#2563EB"></circle>
          <path d="M13.4 13.4L17.4 17.4" stroke="#0D9488" stroke-linecap="round"></path>
        </svg>
        <input id="searchInput" type="text" autocomplete="off" spellcheck="false"
               placeholder="Search documents, algorithms, or concepts..." />
        <button class="clear-btn" id="clearBtn" onclick="clearSearch()" title="Clear search" aria-label="Clear search">&times;</button>
        <button class="btn primary" onclick="executeSearch()">Search</button>
      </div>
      <div class="ac-dropdown" id="acDropdown"></div>
    </div>

    <div class="examples">
      <span class="ex-group-label">Try:</span>
      <button class="ex-link" onclick="preset('dijkstra')">dijkstra</button>
      <span class="ex-dot">&middot;</span>
      <button class="ex-link" onclick="preset('binary search')">binary search</button>
      <span class="ex-dot">&middot;</span>
      <button class="ex-link" onclick="preset('cache memory')">cache memory</button>
      <span class="ex-dot">&middot;</span>
      <button class="ex-link" onclick="preset('inverted index')">inverted index</button>
      <span class="ex-dot">&middot;</span>
      <button class="ex-link" onclick="preset('microcontroller')">microcontroller</button>

      <span class="ex-group-sep">Typo demo:</span>
      <button class="ex-link typo" onclick="preset('algoritm')">algoritm</button>
      <span class="ex-dot">&middot;</span>
      <button class="ex-link typo" onclick="preset('binaary serch')">binaary serch</button>
      <span class="ex-dot">&middot;</span>
      <button class="ex-link typo" onclick="preset('netwrok')">netwrok</button>
    </div>

    <div class="ac-banner" id="acBanner">
      <div>
        <span>Did you mean</span>
        <span class="ac-link" id="acSuggested" onclick="applyAutocorrect()"></span><span>?</span>
        <span class="ac-meta" id="acMeta"></span>
      </div>
      <button class="btn" onclick="applyAutocorrect()">Use suggestion</button>
    </div>
  </section>

  <main class="workspace">
    <section class="pane">
      <div class="pane-head">
        <span class="pane-title" id="resultsTitle">All Documents</span>
        <span class="pane-meta" id="resultsMeta"></span>
      </div>
      <div class="scroll-area" id="resultsList"></div>
    </section>

    <section class="pane">
      <div class="pane-head">
        <div class="tabs" id="readerTabs">
          <button class="tab-btn active" id="tabDocument" onclick="setRightView('document')">Document</button>
          <button class="tab-btn" id="tabBreakdown" onclick="setRightView('breakdown')">Score Breakdown</button>
        </div>
        <span class="pane-title" id="toolTitle" style="display:none;"></span>
        <span class="pane-meta" id="rightHeaderMeta"></span>
        <button class="btn" id="backToDocBtn" style="display:none; padding:4px 10px; font-size:12px;" onclick="setRightView('document')">&larr; Back to document</button>
      </div>

      <div class="view-panel active" id="viewDocument">
        <div class="reader-body" id="docViewer"></div>
        <div class="reader-footer" id="docScoreFooter">
          <span id="docScoreSummary"></span>
          <button class="link-btn" onclick="setRightView('breakdown')">View score breakdown &rarr;</button>
        </div>
      </div>

      <div class="view-panel" id="viewBreakdown">
        <div class="panel-pad" id="breakdownContent">
          <h3 class="panel-heading" id="bdTitle">Score Breakdown</h3>
          <p class="panel-sub" id="bdSubtitle">Enter a search query above to view per-term scoring details.</p>
          <div id="bdTableWrap"></div>
        </div>
        <div class="bd-footer">
          <div class="bd-total" id="bdTotal"></div>
          <div class="bd-legend">TF: term occurrences in document &middot; DF: documents containing term &middot; IDF: inverse document frequency</div>
        </div>
      </div>

      <div class="view-panel" id="viewIndexInfo">
        <div class="panel-pad" id="indexInfoContent"></div>
      </div>

      <div class="view-panel" id="viewTests">
        <div class="panel-pad" id="testSuiteContent"></div>
      </div>
    </section>
  </main>

  <footer class="statusbar">
    <span><span class="status-dot"></span><span id="statusLeft">Ready</span></span>
    <span>Ctrl+K to focus search &middot; &uarr;&darr; and Tab for suggestions</span>
  </footer>
</div>

<script>
const AC_DEBOUNCE_MS = 260;
const AC_MIN_PREFIX = 2;
const MODE_LABELS = { TF_IDF: 'TF-IDF', BM25: 'BM25', HYBRID: 'Hybrid' };
const MODE_DESCS = {
  TF_IDF: 'Normalized TF-IDF (Standard)',
  BM25: 'Okapi BM25',
  HYBRID: 'Hybrid Phrase Boost'
};

let currentMode = 'TF_IDF';
let rightView = 'document';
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
let corpusStats = null;
let corpusDocs = [];

const inputEl = document.getElementById('searchInput');
const clearBtn = document.getElementById('clearBtn');
const acDrop = document.getElementById('acDropdown');

function escHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function syncClearBtn() {
  clearBtn.style.display = inputEl.value.length ? 'inline-block' : 'none';
}

function setRightView(view) {
  rightView = view;
  ['document', 'breakdown', 'index_info', 'tests'].forEach(v => {
    const map = {
      document: 'viewDocument',
      breakdown: 'viewBreakdown',
      index_info: 'viewIndexInfo',
      tests: 'viewTests'
    };
    document.getElementById(map[v]).classList.toggle('active', v === view);
  });

  const isTool = view === 'index_info' || view === 'tests';
  document.getElementById('readerTabs').style.display = isTool ? 'none' : 'flex';
  document.getElementById('rightHeaderMeta').style.display = isTool ? 'none' : 'inline';
  document.getElementById('toolTitle').style.display = isTool ? 'inline' : 'none';
  document.getElementById('backToDocBtn').style.display = isTool ? 'inline-block' : 'none';
  document.getElementById('btnIndexInfo').classList.toggle('active', view === 'index_info');
  document.getElementById('btnTestCases').classList.toggle('active', view === 'tests');

  if (view === 'index_info') {
    document.getElementById('toolTitle').textContent = 'Index Information';
  } else if (view === 'tests') {
    document.getElementById('toolTitle').textContent = 'Standard Test Cases';
  } else {
    document.getElementById('tabDocument').classList.toggle('active', view === 'document');
    document.getElementById('tabBreakdown').classList.toggle('active', view === 'breakdown');
  }
}

function setMode(m) {
  currentMode = m;
  ['TF_IDF', 'BM25', 'HYBRID'].forEach(id => {
    document.getElementById('mode-' + id).classList.toggle('active', id === m);
  });
  if (inputEl.value.trim()) {
    executeSearch();
  } else if (selectedDocId) {
    selectDoc(selectedDocId);
  }
}

function preset(q) {
  inputEl.value = q;
  syncClearBtn();
  hideAc();
  executeSearch();
}

function clearSearch() {
  inputEl.value = '';
  syncClearBtn();
  lastQuery = '';
  suggestedCorrection = '';
  hideAc();
  document.getElementById('acBanner').style.display = 'none';
  renderCorpusList();
  if (corpusDocs.length) {
    selectDoc(corpusDocs[0].doc_id);
  }
  if (corpusStats) {
    document.getElementById('statusLeft').textContent =
      `Showing all ${corpusStats.document_count} indexed documents`;
  }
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
  syncClearBtn();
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
      if (
        suggestions.length === 1 &&
        suggestions[0].completed_query.toLowerCase() === currentRaw.toLowerCase()
      ) {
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
  let rows = acItems.map((it, idx) => {
    const cls = idx === acIndex ? 'ac-row selected' : 'ac-row';
    const suffix = it.frequency === 1 ? 'occurrence' : 'occurrences';
    return `<div class="${cls}" onmouseenter="hoverAc(${idx})" onmousedown="pickAc(${idx}, true)">
      <span>${escHtml(it.completed_query)}</span>
      <span class="ac-freq">${it.frequency} ${suffix}</span>
    </div>`;
  }).join('');
  acDrop.innerHTML = `<div class="ac-list">${rows}</div>
    <div class="ac-foot">
      <span>Suggestions for &ldquo;${escHtml(acActivePrefix)}&rdquo; (${acLatencyMs.toFixed(2)} ms)</span>
      <span>&uarr;&darr; navigate &middot; Tab complete &middot; Enter search</span>
    </div>`;
  acDrop.style.display = 'block';
}

function hoverAc(idx) {
  if (idx !== acIndex) {
    acIndex = idx;
    renderAc();
  }
}

function pickAc(idx, runNow) {
  if (!acItems[idx]) return;
  inputEl.value = acItems[idx].completed_query;
  syncClearBtn();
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

document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === 'k' || e.key.toLowerCase() === 'l')) {
    e.preventDefault();
    inputEl.focus();
    inputEl.select();
  }
});

document.addEventListener('click', (e) => {
  if (e.target !== inputEl && !acDrop.contains(e.target)) hideAc();
});

function applyAutocorrect() {
  if (!suggestedCorrection) return;
  inputEl.value = suggestedCorrection;
  syncClearBtn();
  executeSearch();
}

function renderCorpusList() {
  document.getElementById('resultsTitle').textContent = `All Documents (${corpusDocs.length})`;
  const resMetaEl = document.getElementById('resultsMeta');
  resMetaEl.textContent = 'Click a document to read';
  resMetaEl.style.color = '';
  const listEl = document.getElementById('resultsList');
  listEl.innerHTML = corpusDocs.map(d => `
    <div class="list-item ${d.doc_id === selectedDocId ? 'selected' : ''}" id="card-${escHtml(d.doc_id)}" onclick="selectDoc('${escHtml(d.doc_id)}')">
      <div class="item-title">${escHtml(d.title)}</div>
      <div class="item-sub">${escHtml(d.doc_id)} &middot; ${d.token_count} words</div>
    </div>
  `).join('');
}

async function executeSearch() {
  hideAc();
  const q = inputEl.value.trim();
  lastQuery = q;
  if (!q) {
    clearSearch();
    return;
  }

  const res = await fetch(`/api/search?q=${encodeURIComponent(q)}&mode=${currentMode}&page=1&pageSize=30`);
  const payload = await res.json();
  if (!payload.is_success) {
    document.getElementById('acBanner').style.display = 'none';
    document.getElementById('resultsTitle').textContent = 'Search Error';
    document.getElementById('resultsMeta').textContent = `HTTP ${payload.status_code || 400}`;
    document.getElementById('resultsList').innerHTML =
      `<div class="empty-state"><h3>Could not run search</h3><p>${escHtml(payload.error || 'Search request failed.')}</p></div>`;
    return;
  }

  const d = payload.value;
  const banner = document.getElementById('acBanner');
  if (d.autocorrect.has_correction) {
    suggestedCorrection = d.autocorrect.suggested_query;
    document.getElementById('acSuggested').textContent = d.autocorrect.suggested_query;
    const details = d.autocorrect.corrections
      .map(c => `${c.original_token} \u2192 ${c.corrected_token}`)
      .join(', ');
    document.getElementById('acMeta').textContent = `(${details})`;
    banner.style.display = 'flex';
  } else {
    suggestedCorrection = '';
    banner.style.display = 'none';
  }

  const count = d.results.total_count;
  const noun = count === 1 ? 'Result' : 'Results';
  document.getElementById('resultsTitle').textContent = `${count} ${noun}`;
  const resMetaEl = document.getElementById('resultsMeta');
  resMetaEl.textContent = `${d.latency_ms.toFixed(2)} ms \u00b7 ${MODE_LABELS[d.mode] || d.mode}`;
  resMetaEl.style.color = 'var(--teal-text)';
  document.getElementById('statusLeft').textContent =
    `${count} ${noun.toLowerCase()} for "${q}" using ${MODE_DESCS[d.mode] || d.mode} (${d.latency_ms.toFixed(2)} ms)`;

  const listEl = document.getElementById('resultsList');
  const hits = d.results.items;
  if (!hits.length) {
    listEl.innerHTML = `<div class="empty-state">
      <h3>No matching documents</h3>
      <p>${d.autocorrect.has_correction
        ? `Try searching for &ldquo;${escHtml(d.autocorrect.suggested_query)}&rdquo; using the suggestion above.`
        : 'Try different keywords or check your spelling.'}</p>
    </div>`;
    renderNoHits(q, d.autocorrect);
    return;
  }

  listEl.innerHTML = hits.map(h => {
    const topCls = h.rank === 1 ? 'top1' : '';
    const tags = h.matched_terms.slice(0, 4)
      .map(t => `<span class="term-tag">${escHtml(t)}</span>`).join('');
    return `<div class="list-item" id="card-${escHtml(h.doc_id)}" onclick="selectDoc('${escHtml(h.doc_id)}')">
      <div class="item-top">
        <span class="item-rank ${topCls}">${h.rank}.</span>
        <span class="item-title">${escHtml(h.title)}</span>
        <span class="score-pill ${topCls}">${h.score.toFixed(4)}</span>
      </div>
      <div class="item-snip">${escHtml(h.snippet)}</div>
      <div class="item-foot">
        <div class="term-tags">${tags}</div>
        <span class="word-count">${h.token_count} words</span>
      </div>
    </div>`;
  }).join('');

  if (rightView === 'index_info' || rightView === 'tests') {
    setRightView('document');
  }
  selectDoc(hits[0].doc_id);
}

function renderNoHits(query, autocorrect) {
  selectedDocId = null;
  setRightView('document');
  document.getElementById('rightHeaderMeta').textContent = '0 matches';
  document.getElementById('tabBreakdown').textContent = 'Score Breakdown';
  document.getElementById('docScoreFooter').style.display = 'none';
  document.getElementById('docViewer').innerHTML = `<div class="empty-state" style="padding:0;">
    <h3>No matching documents found</h3>
    <p>Your search for &ldquo;${escHtml(query)}&rdquo; did not match any document in the index.</p>
    ${autocorrect && autocorrect.has_correction
      ? `<p>Suggested correction: <a class="ac-link" onclick="applyAutocorrect()">${escHtml(autocorrect.suggested_query)}</a></p>`
      : ''}
  </div>`;
  document.getElementById('bdTitle').textContent = 'Score Breakdown';
  document.getElementById('bdSubtitle').textContent = `No matches found for "${query}".`;
  document.getElementById('bdTableWrap').innerHTML = '';
  document.getElementById('bdTotal').textContent = '';
}

function highlightSlice(raw, spans, startOffset, endOffset) {
  let out = '';
  let cursor = startOffset;
  for (const [s, e] of spans) {
    if (e <= startOffset || s >= endOffset) continue;
    const cs = Math.max(s, startOffset);
    const ce = Math.min(e, endOffset);
    if (cs < cursor) continue;
    out += escHtml(raw.slice(cursor, cs));
    out += `<mark class="hl">${escHtml(raw.slice(cs, ce))}</mark>`;
    cursor = ce;
  }
  out += escHtml(raw.slice(cursor, endOffset));
  return out;
}

async function selectDoc(docId) {
  selectedDocId = docId;
  document.querySelectorAll('.list-item').forEach(el => {
    el.classList.toggle('selected', el.id === 'card-' + docId);
  });

  const res = await fetch(
    `/api/document?id=${encodeURIComponent(docId)}&q=${encodeURIComponent(lastQuery)}&mode=${currentMode}`
  );
  const payload = await res.json();
  if (!payload.is_success) return;
  const doc = payload.value;

  document.getElementById('rightHeaderMeta').textContent =
    `${doc.token_count} words \u00b7 ${doc.unique_token_count} unique`;

  const termCount = doc.term_breakdown.length;
  document.getElementById('tabBreakdown').textContent =
    termCount ? `Score Breakdown (${termCount})` : 'Score Breakdown';

  const raw = doc.raw_content;
  const spans = doc.highlight_spans || [];
  const firstNl = raw.indexOf('\\n');
  let articleHtml = '';
  if (firstNl > 0) {
    let bodyStart = firstNl + 1;
    while (bodyStart < raw.length && (raw[bodyStart] === '\\r' || raw[bodyStart] === '\\n')) {
      bodyStart += 1;
    }
    const titleHtml = highlightSlice(raw, spans, 0, firstNl);
    const bodyHtml = highlightSlice(raw, spans, bodyStart, raw.length);
    articleHtml = `
      <h1 class="article-title">${titleHtml}</h1>
      <div class="article-meta">${escHtml(doc.doc_id)} &middot; ${doc.token_count} words &middot; ${doc.unique_token_count} unique terms</div>
      <div class="article-content">${bodyHtml}</div>
    `;
  } else {
    articleHtml = `<div class="article-content">${highlightSlice(raw, spans, 0, raw.length)}</div>`;
  }
  document.getElementById('docViewer').innerHTML = articleHtml;

  const footer = document.getElementById('docScoreFooter');
  if (termCount) {
    const total = doc.term_breakdown.reduce((acc, r) => acc + r.term_score, 0);
    const termWord = termCount === 1 ? 'term' : 'terms';
    document.getElementById('docScoreSummary').textContent =
      `Matched ${termCount} ${termWord} \u00b7 ${MODE_LABELS[currentMode]} base score: ${total.toFixed(6)}`;
    footer.style.display = 'flex';
  } else {
    footer.style.display = 'none';
  }

  renderBreakdown(doc);
  if (rightView === 'index_info' || rightView === 'tests') {
    setRightView('document');
  }
}

function renderBreakdown(doc) {
  document.getElementById('bdTitle').textContent = doc.title;
  const wrap = document.getElementById('bdTableWrap');
  if (!doc.term_breakdown.length) {
    document.getElementById('bdSubtitle').textContent =
      'Enter a search query above to view per-term TF, DF, IDF, score, and token positions.';
    wrap.innerHTML = '';
    document.getElementById('bdTotal').textContent = 'No active query terms for this document.';
    return;
  }

  document.getElementById('bdSubtitle').textContent =
    `${doc.doc_id} \u00b7 Query "${lastQuery}" \u00b7 ${MODE_DESCS[currentMode]}`;

  let total = 0;
  const rows = doc.term_breakdown.map(r => {
    total += r.term_score;
    const pos = r.positions.slice(0, 10).join(', ') + (r.positions.length > 10 ? ` (+${r.positions.length - 10})` : '');
    return `<tr>
      <td style="font-weight:600; color:var(--ink-primary);">${escHtml(r.term)}</td>
      <td class="num">${r.term_frequency}</td>
      <td class="num">${r.title_frequency}</td>
      <td class="num">${r.normalized_tf.toFixed(6)}</td>
      <td class="num">${r.document_frequency}</td>
      <td class="num">${r.idf.toFixed(6)}</td>
      <td class="num" style="color:var(--accent-text); font-weight:600;">${r.term_score.toFixed(6)}</td>
      <td style="font-family:var(--mono); font-size:11.5px; color:var(--ink-secondary);">${escHtml(pos)}</td>
    </tr>`;
  }).join('');

  wrap.innerHTML = `<table class="clean-tbl">
    <thead>
      <tr>
        <th>Term</th>
        <th class="num">TF</th>
        <th class="num">Title</th>
        <th class="num">Norm TF</th>
        <th class="num">DF</th>
        <th class="num">IDF</th>
        <th class="num">Score</th>
        <th>Positions</th>
      </tr>
    </thead>
    <tbody>${rows}</tbody>
  </table>`;

  const nDocs = corpusStats ? corpusStats.document_count : 30;
  document.getElementById('bdTotal').textContent =
    `Base Term Score: ${total.toFixed(6)}   (Corpus N = ${nDocs} documents)`;
}

async function toggleIndexInfo() {
  if (rightView === 'index_info') {
    setRightView('document');
    return;
  }
  const res = await fetch('/api/stats');
  const payload = await res.json();
  if (!payload.is_success) return;
  const st = payload.value;
  corpusStats = st;

  document.getElementById('indexInfoContent').innerHTML = `
    <div class="metrics-grid">
      <div class="metric-card navy"><div class="metric-val">${st.document_count}</div><div class="metric-lbl">Documents</div></div>
      <div class="metric-card indigo"><div class="metric-val">${st.total_tokens.toLocaleString()}</div><div class="metric-lbl">Total Words</div></div>
      <div class="metric-card teal"><div class="metric-val">${st.vocabulary_size.toLocaleString()}</div><div class="metric-lbl">Unique Terms</div></div>
      <div class="metric-card amber"><div class="metric-val">${st.index_build_ms.toFixed(1)} ms</div><div class="metric-lbl">Index Build</div></div>
    </div>

    <div class="kv-section">
      <h4 class="kv-title">Positional Inverted Index</h4>
      <p class="kv-desc">Separate-chaining hash table with 64-bit FNV-1a hashing</p>
      <div class="kv-box">
        <div class="kv-row"><span class="kv-key">Average Document Length</span><span class="kv-val">${st.avg_document_length.toFixed(1)} words</span></div>
        <div class="kv-row"><span class="kv-key">Hash Bucket Capacity</span><span class="kv-val">${st.hash_bucket_capacity.toLocaleString()}</span></div>
        <div class="kv-row"><span class="kv-key">Occupied Buckets</span><span class="kv-val">${st.hash_occupied_buckets.toLocaleString()}</span></div>
        <div class="kv-row"><span class="kv-key">Load Factor</span><span class="kv-val">${st.hash_load_factor.toFixed(4)}</span></div>
        <div class="kv-row"><span class="kv-key">Collision Chains</span><span class="kv-val">${st.hash_collision_chains} (max length ${st.hash_max_chain_length})</span></div>
      </div>
    </div>

    <div class="kv-section">
      <h4 class="kv-title">Autocomplete Engine</h4>
      <p class="kv-desc">Prefix Trie paired with a Binary Heap for frequency-ranked completions</p>
      <div class="kv-box">
        <div class="kv-row"><span class="kv-key">Trie Nodes</span><span class="kv-val">${st.trie_node_count.toLocaleString()}</span></div>
        <div class="kv-row"><span class="kv-key">Indexed Vocabulary</span><span class="kv-val">${st.vocabulary_size.toLocaleString()} terms</span></div>
      </div>
    </div>

    <div class="kv-section">
      <h4 class="kv-title">Autocorrect Engine</h4>
      <p class="kv-desc">Burkhard-Keller metric tree with Wagner-Fischer Levenshtein edit distance</p>
      <div class="kv-box">
        <div class="kv-row"><span class="kv-key">BK-Tree Nodes</span><span class="kv-val">${st.bk_tree_size.toLocaleString()}</span></div>
        <div class="kv-row"><span class="kv-key">Corpus Checksum (SHA-256)</span><span class="kv-val">${escHtml(st.corpus_fingerprint.slice(0, 16))}</span></div>
      </div>
    </div>
  `;
  setRightView('index_info');
}

async function openStandardSuite(forceRerun) {
  if (rightView === 'tests' && !forceRerun) {
    setRightView('document');
    return;
  }
  const res = await fetch('/api/verify-standard');
  const payload = await res.json();
  if (!payload.is_success) return;
  const rep = payload.value;

  const statusText = rep.all_passed
    ? `All ${rep.passed_count} of ${rep.total_count} standard test cases passed`
    : `${rep.passed_count} of ${rep.total_count} test cases passed`;

  const rows = rep.cases.map(c => `<tr>
    <td><span class="${c.passed ? 'badge-pass' : 'badge-fail'}">${c.passed ? 'Pass' : 'Fail'}</span></td>
    <td>${escHtml(c.category)}</td>
    <td style="font-family:var(--mono); font-size:12px;">${escHtml(c.input_text)}</td>
    <td style="color:var(--ink-secondary);">${escHtml(c.actual)}</td>
    <td class="num">${c.latency_ms.toFixed(2)} ms</td>
  </tr>`).join('');

  document.getElementById('testSuiteContent').innerHTML = `
    <div class="test-banner ${rep.all_passed ? '' : 'fail'}">
      <div style="font-weight:600;">${escHtml(statusText)}</div>
      <div style="display:flex; align-items:center; gap:12px;">
        <span style="font-size:12.5px; color:var(--ink-secondary);">${rep.total_duration_ms.toFixed(2)} ms</span>
        <button class="btn" style="padding:4px 10px; font-size:12px;" onclick="openStandardSuite(true)">Run again</button>
      </div>
    </div>
    <table class="clean-tbl">
      <thead>
        <tr>
          <th>Status</th>
          <th>Category</th>
          <th>Input</th>
          <th>Result</th>
          <th class="num">Time</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;

  document.getElementById('statusLeft').textContent =
    `Verification complete: ${rep.passed_count}/${rep.total_count} passed in ${rep.total_duration_ms.toFixed(2)} ms`;
  setRightView('tests');
}

async function initializeApp() {
  const [statsRes, docsRes] = await Promise.all([
    fetch('/api/stats').then(r => r.json()),
    fetch('/api/documents').then(r => r.json())
  ]);
  if (statsRes.is_success) {
    corpusStats = statsRes.value;
    document.getElementById('corpusSummary').textContent =
      `${corpusStats.document_count} documents \u00b7 ${corpusStats.vocabulary_size.toLocaleString()} terms`;
    document.getElementById('statusLeft').textContent =
      `Ready \u00b7 ${corpusStats.document_count} documents indexed in ${corpusStats.index_build_ms.toFixed(1)} ms`;
  }
  if (docsRes.is_success) {
    corpusDocs = docsRes.value;
    renderCorpusList();
    if (corpusDocs.length) {
      selectDoc(corpusDocs[0].doc_id);
    }
  }
}

initializeApp();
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

            if path == "/api/documents":
                docs = [
                    {
                        "doc_id": d.doc_id,
                        "title": d.title,
                        "token_count": d.token_count,
                        "unique_token_count": d.unique_token_count,
                    }
                    for d in container.state.inverted_index.all_documents()
                ]
                self._send_json({"is_success": True, "status_code": 200, "value": docs})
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
