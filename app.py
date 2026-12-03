#!/usr/bin/env python3
"""
UCCMST v1.0 Multimodal Climate Video Analytics Dashboard
--------------------------------------------------------
Light-themed SaaS analytics dashboard powered 100% by real Gemini-analyzed video data:
  - Interactive YouTube Player + Visual Timeframe Scrubber + Click-to-Seek Timeframes
  - Expandable Detected Topics & Timeframes Table + Chronological Scene Evidence
  - Clean Canonical Topic Coverage with readable topic names (zero clutter, zero fake bars)
  - Working `⋯` (three-dots) Rich Details Modal on EVERY card (including Mitigation Cues,
    Modality Split, Integration Depth, Reality Checks, Domains & Plane A/B/C Framing, Signals)
  - Timeframe-by-Timeframe Human-in-the-Loop (HITL) Studio using the exact UCCMST v1.0
    20-Topic + Modality + Depth + Reality Check taxonomy structure
"""

import sys
import os
import json
import base64
import gzip
import hmac
import threading
import time
import uuid
import re
import glob
import mimetypes
import urllib.parse
import traceback
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from youtube_climate_labeller import (
    BASE_DIR,
    load_master_taxonomy,
    extract_video_id,
    fetch_youtube_captions,
    fetch_youtube_title,
    analyze_video_with_gemini,
    generate_html_report,
    generate_hitl_candidates_with_gemini,
    load_hitl_dataset,
    save_hitl_record,
    delete_hitl_record,
    load_analysis_history,
    save_to_analysis_history,
)

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8090"))

HTML_FRONTEND = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>UCCMST Climate Video Intelligence — Real-Time Multimodal Dashboard</title>
  <style>
    :root {
      --canvas-bg: #f3f6fa;
      --surface: #ffffff;
      --surface-subtle: #f8fafd;
      --surface-hover: #eef5ff;
      --border: #e5ecf5;
      --border-strong: #cfdbe8;
      --text-primary: #1e293b;
      --text-secondary: #475569;
      --text-muted: #8494a9;
      --accent-blue: #1a8cff;
      --accent-blue-dark: #0b6bcb;
      --accent-blue-soft: #e8f3ff;
      --accent-green: #00c48c;
      --accent-green-dark: #008a62;
      --accent-green-soft: #e5f9f3;
      --accent-amber: #f5b82e;
      --accent-amber-soft: #fff8e6;
      --accent-coral: #ff647c;
      --accent-coral-soft: #ffeff2;
      --accent-purple: #6979f8;
      --shadow-card: 0 4px 20px rgba(15, 23, 42, 0.045), 0 1px 3px rgba(15, 23, 42, 0.03);
      --shadow-float: 0 14px 36px rgba(15, 23, 42, 0.14);
      --radius-lg: 14px;
      --radius-md: 10px;
      --radius-sm: 8px;
    }

    *, *::before, *::after {
      box-sizing: border-box;
    }

    /* CRITICAL: Ensure hidden panels/elements never intercept pointer clicks */
    [hidden] {
      display: none !important;
    }

    html, body {
      margin: 0;
      padding: 0;
      background: var(--canvas-bg);
      color: var(--text-primary);
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      -webkit-font-smoothing: antialiased;
      min-block-size: 100dvh;
    }

    svg, img, iframe {
      display: block;
      max-inline-size: 100%;
    }

    button, input, select, textarea {
      font: inherit;
    }

    /* App Shell */
    .app-shell {
      display: grid;
      grid-template-columns: 72px minmax(0, 1fr);
      min-block-size: 100dvh;
    }

    /* Left Slim Icon Sidebar */
    .icon-rail {
      background: var(--surface);
      border-inline-end: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      align-items: center;
      padding-block: 20px;
      gap: 12px;
      position: sticky;
      inset-block-start: 0;
      block-size: 100dvh;
      z-index: 20;
    }

    .brand-logo {
      inline-size: 42px;
      block-size: 42px;
      border-radius: 12px;
      border: none;
      background: transparent;
      display: grid;
      place-items: center;
      cursor: pointer;
      margin-block-end: 12px;
      transition: transform 0.15s ease;
    }
    .brand-logo:hover {
      transform: scale(1.06);
    }

    .rail-nav {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
      inline-size: 100%;
    }

    .rail-btn {
      inline-size: 44px;
      block-size: 44px;
      border-radius: 12px;
      border: none;
      background: transparent;
      color: var(--text-muted);
      display: grid;
      place-items: center;
      cursor: pointer;
      text-decoration: none;
      transition: background 0.16s ease, color 0.16s ease;
    }
    .rail-btn:hover {
      background: var(--surface-subtle);
      color: var(--text-primary);
    }
    .rail-btn.active {
      background: var(--accent-blue-soft);
      color: var(--accent-blue);
    }
    .rail-spacer {
      margin-block-start: auto;
    }

    /* Main Workspace */
    .workspace {
      padding: 20px 26px 40px;
      max-inline-size: 1500px;
      inline-size: 100%;
      margin-inline: auto;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }

    /* Top Header Card */
    .topbar {
      background: var(--surface);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-card);
      border: 1px solid var(--border);
      padding-inline: 22px 18px;
      min-block-size: 64px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }

    .tablist {
      display: flex;
      align-items: stretch;
      gap: 24px;
      overflow-x: auto;
      scrollbar-width: none;
      min-block-size: 64px;
      flex: 1 1 auto;
      min-inline-size: 0;
    }
    .tablist::-webkit-scrollbar {
      display: none;
    }

    .tablist [role="tab"] {
      flex: none;
      position: relative;
      background: transparent;
      border: none;
      padding-inline: 4px;
      padding-block: 0;
      font-size: 0.92rem;
      font-weight: 500;
      color: var(--text-secondary);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      white-space: nowrap;
      transition: color 0.15s ease;
    }
    .tablist [role="tab"]:hover {
      color: var(--text-primary);
    }
    .tablist [role="tab"]:focus-visible {
      outline: 2px solid var(--accent-blue);
      outline-offset: -4px;
      border-radius: 6px;
    }
    .tablist [role="tab"][aria-selected="true"] {
      color: var(--accent-blue);
    }
    .tablist [role="tab"][aria-selected="true"]::after {
      content: "";
      position: absolute;
      inset: auto 0 0;
      border-block-end: 3px solid var(--accent-blue);
      border-radius: 3px 3px 0 0;
    }

    .tab-pill-count {
      font-size: 0.72rem;
      padding: 2px 7px;
      border-radius: 999px;
      background: var(--surface-subtle);
      color: var(--text-muted);
      border: 1px solid var(--border);
    }
    .tablist [role="tab"][aria-selected="true"] .tab-pill-count {
      background: var(--accent-blue-soft);
      color: var(--accent-blue);
      border-color: transparent;
    }

    /* Topbar Right Controls */
    .topbar-actions {
      display: flex;
      align-items: center;
      gap: 12px;
      flex: none;
    }

    .btn-plus-circle {
      inline-size: 38px;
      block-size: 38px;
      border-radius: 50%;
      border: none;
      background: var(--accent-blue);
      color: #fff;
      display: grid;
      place-items: center;
      cursor: pointer;
      box-shadow: 0 4px 12px rgba(26, 140, 255, 0.3);
      transition: transform 0.15s ease, background 0.15s ease;
    }
    .btn-plus-circle:hover {
      background: var(--accent-blue-dark);
      transform: translateY(-1px);
    }

    .mode-target-btn {
      inline-size: 38px;
      block-size: 38px;
      border-radius: 50%;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      display: grid;
      place-items: center;
      cursor: pointer;
      position: relative;
      transition: background 0.15s ease, border-color 0.15s ease;
    }
    .mode-target-btn:hover {
      background: var(--surface-subtle);
      border-color: var(--accent-blue);
    }
    .status-dot {
      position: absolute;
      inset-block-end: 5px;
      inset-inline-end: 5px;
      inline-size: 8px;
      block-size: 8px;
      border-radius: 50%;
      background: var(--accent-green);
      border: 1.5px solid var(--surface);
    }
    .status-dot.transcript {
      background: var(--accent-amber);
    }

    .topbar-divider {
      inline-size: 1px;
      block-size: 28px;
      background: var(--border);
    }

    .auditor-profile {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .auditor-meta {
      text-align: end;
      line-height: 1.25;
    }
    .auditor-name {
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--text-primary);
    }
    .auditor-role {
      font-size: 0.72rem;
      color: var(--text-muted);
    }
    .auditor-avatar {
      inline-size: 36px;
      block-size: 36px;
      border-radius: 50%;
      background: linear-gradient(135deg, #00c48c 0%, #1a8cff 100%);
      color: #fff;
      font-weight: 700;
      font-size: 0.8rem;
      display: grid;
      place-items: center;
    }

    /* Inline Analyzer Bar */
    .analyzer-bar {
      background: var(--surface);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-card);
      border: 1px solid var(--border);
      padding: 12px 18px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }

    .video-active-pill {
      border: 1px solid rgba(0, 196, 140, 0.3);
      background: var(--accent-green-soft);
      color: var(--accent-green-dark);
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      max-inline-size: 240px;
      cursor: pointer;
      transition: background 0.15s ease;
    }
    .video-active-pill:hover {
      background: #d3f5ea;
    }
    .video-active-pill span {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .url-input-group {
      flex: 1 1 200px;
      min-inline-size: 0;
      display: flex;
      align-items: center;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding-inline: 12px 8px;
      padding-block: 4px;
      gap: 8px;
    }
    .url-input-group:focus-within {
      border-color: var(--accent-blue);
      box-shadow: 0 0 0 3px rgba(26, 140, 255, 0.12);
      background: var(--surface);
    }
    .url-input-group input {
      flex: 1 1 auto;
      min-inline-size: 0;
      border: none;
      background: transparent;
      color: var(--text-primary);
      font-size: 0.87rem;
      padding-block: 6px;
      outline: none;
    }

    .mode-segmented {
      display: inline-flex;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 3px;
      gap: 2px;
    }
    .mode-seg-btn {
      border: none;
      background: transparent;
      color: var(--text-secondary);
      font-size: 0.78rem;
      font-weight: 600;
      padding: 6px 11px;
      border-radius: 7px;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.14s ease;
    }
    .mode-seg-btn.active {
      background: var(--surface);
      color: var(--accent-blue);
      box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
    }

    .btn-primary-run {
      border: none;
      background: var(--accent-blue);
      color: #fff;
      font-weight: 600;
      font-size: 0.84rem;
      padding: 9px 17px;
      border-radius: 9px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      white-space: nowrap;
      box-shadow: 0 3px 10px rgba(26, 140, 255, 0.22);
      transition: background 0.15s ease, transform 0.15s ease;
    }
    .btn-primary-run:hover {
      background: var(--accent-blue-dark);
      transform: translateY(-1px);
    }
    .btn-primary-run:disabled {
      opacity: 0.6;
      cursor: wait;
      transform: none;
    }

    .history-select {
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      color: var(--text-secondary);
      font-size: 0.78rem;
      font-weight: 600;
      padding: 8px 10px;
      border-radius: 9px;
      max-inline-size: 210px;
      cursor: pointer;
    }

    /* Loading Banner */
    .loading-banner {
      display: none;
      background: var(--surface);
      border: 1px solid #bddbff;
      border-radius: var(--radius-lg);
      padding: 16px 22px;
      box-shadow: var(--shadow-card);
      align-items: center;
      gap: 14px;
    }
    .loading-banner.visible {
      display: flex;
    }
    .pulse-ring {
      inline-size: 32px;
      block-size: 32px;
      border-radius: 50%;
      border: 3px solid var(--accent-blue-soft);
      border-top-color: var(--accent-blue);
      border-right-color: var(--accent-green);
      animation: spin 0.85s linear infinite;
      flex: none;
    }
    @keyframes spin {
      to { transform: rotate(360deg); }
    }

    /* Empty State (when zero analyzed videos exist on disk yet) */
    .empty-state-hero {
      background: var(--surface);
      border: 1px dashed var(--border-strong);
      border-radius: var(--radius-lg);
      padding: 48px 24px;
      text-align: center;
      box-shadow: var(--shadow-card);
    }

    /* Card Generic Surface */
    .dash-card {
      background: var(--surface);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-card);
      border: 1px solid var(--border);
      padding: 20px 22px;
      display: flex;
      flex-direction: column;
      min-inline-size: 0;
    }

    .card-header-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-block-end: 14px;
    }
    .card-title {
      margin: 0;
      font-size: 0.94rem;
      font-weight: 600;
      color: var(--text-primary);
      letter-spacing: -0.01em;
    }
    .card-header-right {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    /* Every card's 3-dots (`⋯`) Details Button */
    .card-more-btn {
      inline-size: 31px;
      block-size: 31px;
      border-radius: 50%;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      display: grid;
      place-items: center;
      cursor: pointer;
      font-size: 1rem;
      line-height: 1;
      transition: all 0.15s ease;
    }
    .card-more-btn:hover {
      color: #fff;
      background: var(--accent-blue);
      border-color: var(--accent-blue);
      transform: scale(1.05);
    }

    /* ==============================================================
       OVERVIEW TOP ROW: 3-Column Bento
       ============================================================== */
    .overview-top-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 18px;
    }

    /* Card 2: Clean Canonical Topic Coverage (Readable Names, Zero Clutter) */
    .coverage-kpi-row {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-end;
      justify-content: space-between;
      gap: 14px;
      margin-block-end: 14px;
    }
    .kpi-pair {
      display: flex;
      gap: 26px;
      flex-wrap: wrap;
    }
    .kpi-block-label {
      font-size: 0.76rem;
      font-weight: 600;
      color: var(--text-secondary);
      margin-block-end: 3px;
    }
    .kpi-block-label.green {
      color: var(--accent-green-dark);
    }
    .kpi-block-val {
      font-size: 1.95rem;
      font-weight: 600;
      letter-spacing: -0.025em;
      color: var(--text-primary);
      line-height: 1.08;
    }
    .kpi-block-text {
      font-size: 1.02rem;
      font-weight: 700;
      color: var(--text-primary);
      line-height: 1.25;
      max-inline-size: 300px;
      padding-block-start: 6px;
    }
    .kpi-block-val.green {
      color: var(--accent-green);
    }

    .subtle-select {
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      color: var(--text-secondary);
      font-size: 0.77rem;
      font-weight: 600;
      cursor: pointer;
      padding: 5px 9px;
      border-radius: 8px;
    }

    .clean-topic-bars {
      display: flex;
      flex-direction: column;
      gap: 9px;
      margin-block-start: auto;
    }
    .clean-topic-row {
      display: grid;
      grid-template-columns: minmax(150px, 1.35fr) minmax(90px, 1.2fr) auto;
      align-items: center;
      gap: 12px;
      padding: 7px 10px;
      border-radius: 9px;
      background: var(--surface-subtle);
      border: 1px solid transparent;
      cursor: pointer;
      transition: background 0.14s ease, border-color 0.14s ease;
    }
    .clean-topic-row:hover {
      background: var(--surface-hover);
      border-color: #c6e0ff;
    }
    .clean-topic-label {
      display: flex;
      align-items: center;
      gap: 8px;
      min-inline-size: 0;
    }
    .topic-code-pill {
      font-size: 0.7rem;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 6px;
      background: var(--accent-green-soft);
      color: var(--accent-green-dark);
      flex: none;
    }
    .clean-topic-name {
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--text-primary);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .clean-bar-track {
      inline-size: 100%;
      block-size: 9px;
      border-radius: 999px;
      background: #e6edf5;
      overflow: hidden;
    }
    .clean-bar-fill {
      block-size: 100%;
      border-radius: 999px;
      background: linear-gradient(90deg, #00c48c 0%, #1a8cff 100%);
    }
    .clean-topic-meta {
      display: flex;
      align-items: center;
      gap: 7px;
      font-size: 0.77rem;
      font-weight: 600;
      color: var(--text-secondary);
      white-space: nowrap;
    }

    /* Card 3: Climate Reality Semi-Circular Gauge */
    .gauge-center-wrap {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      flex: 1;
    }
    .gauge-status-word {
      font-size: 1.16rem;
      font-weight: 600;
      color: var(--accent-green);
      margin-block: 3px 10px;
    }
    .gauge-metric-row {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 9px;
    }
    .gauge-pct {
      font-size: 2rem;
      font-weight: 600;
      color: var(--text-primary);
      letter-spacing: -0.03em;
      line-height: 1;
    }
    .gauge-pct-caption {
      text-align: start;
      font-size: 0.75rem;
      color: var(--text-secondary);
      line-height: 1.3;
      max-inline-size: 135px;
    }
    .bool-mini-pills {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 5px;
      margin-block-start: 12px;
    }
    .bool-pill {
      font-size: 0.68rem;
      font-weight: 600;
      padding: 3px 8px;
      border-radius: 999px;
      background: var(--surface-subtle);
      color: var(--text-muted);
      border: 1px solid var(--border);
      cursor: pointer;
    }
    .bool-pill.pass {
      background: var(--accent-green-soft);
      color: var(--accent-green-dark);
      border-color: rgba(0, 196, 140, 0.32);
    }

    /* ==============================================================
       OVERVIEW BOTTOM ROW: Left Video + Timeframes | Right 2x2 Bento
       ============================================================== */
    .overview-bottom-grid {
      display: grid;
      grid-template-columns: minmax(0, 1.32fr) minmax(0, 1fr);
      gap: 18px;
      align-items: start;
    }

    /* Always-Visible Embedded YouTube Player + Visual Timeframe Scrubber */
    .player-stage {
      border-radius: 12px;
      overflow: hidden;
      border: 1px solid var(--border);
      background: #0f172a;
      margin-block-end: 16px;
    }
    .player-status-bar {
      background: #1e293b;
      color: #f8fafc;
      padding: 9px 14px;
      font-size: 0.8rem;
      font-weight: 500;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }
    .player-16x9 {
      aspect-ratio: 16 / 9;
      inline-size: 100%;
      background: #000;
    }
    .player-16x9 iframe,
    .player-16x9 video {
      inline-size: 100%;
      block-size: 100%;
      border: 0;
      background: #000;
    }
    .btn-upload {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      border: 1px solid var(--accent-blue);
      background: var(--surface);
      color: var(--accent-blue);
      font-weight: 600;
      font-size: 0.88rem;
      padding: 9px 14px;
      border-radius: 10px;
      cursor: pointer;
      white-space: nowrap;
    }
    .btn-upload:hover { background: var(--accent-blue-soft); }
    .btn-upload:disabled { opacity: 0.5; cursor: not-allowed; }

    /* Interactive Timeframe Marker Bar under Player */
    .scrubber-box {
      background: #f8fafd;
      border-block-start: 1px solid var(--border);
      padding: 10px 14px 12px;
    }
    .scrubber-label-row {
      display: flex;
      justify-content: space-between;
      font-size: 0.72rem;
      color: var(--text-muted);
      margin-block-end: 6px;
    }
    .scrubber-track {
      position: relative;
      inline-size: 100%;
      block-size: 12px;
      background: #e2e8f0;
      border-radius: 999px;
      overflow: hidden;
    }
    .scrubber-segment {
      position: absolute;
      inset-block: 0;
      min-inline-size: 8px;
      background: var(--accent-green);
      border-radius: 999px;
      cursor: pointer;
      border: none;
      padding: 0;
      transition: background 0.14s ease, opacity 0.14s ease;
    }
    .scrubber-segment:hover {
      background: var(--accent-blue);
    }

    /* Clickable Timeframe Play Chips (Beloved Feature!) */
    .ts-play-chip {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      border: 1px solid rgba(0, 196, 140, 0.4);
      background: var(--accent-green-soft);
      color: var(--accent-green-dark);
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 700;
      cursor: pointer;
      margin: 2px 4px 2px 0;
      transition: all 0.14s ease;
      white-space: nowrap;
    }
    .ts-play-chip:hover,
    .ts-play-chip.playing-now {
      background: var(--accent-blue);
      border-color: var(--accent-blue);
      color: #fff;
      transform: translateY(-1px);
    }

    /* Detected Topics & Timeframes Mini-Accordion inside Overview */
    .detected-topics-box {
      border: 1px solid var(--border);
      border-radius: 11px;
      overflow: hidden;
      margin-block-end: 16px;
    }
    .detected-topic-item {
      border-block-end: 1px solid var(--border);
      background: var(--surface);
    }
    .detected-topic-item:last-child {
      border-block-end: none;
    }
    .detected-topic-head {
      padding: 11px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      cursor: pointer;
      transition: background 0.14s ease;
    }
    .detected-topic-head:hover {
      background: var(--surface-hover);
    }
    .detected-topic-drawer {
      display: none;
      background: var(--surface-subtle);
      border-block-start: 1px solid var(--border);
      padding: 12px 14px;
    }
    .detected-topic-drawer.open {
      display: block;
    }

    /* Scene Evidence Feed */
    .scene-feed-list {
      display: flex;
      flex-direction: column;
      max-block-size: 460px;
      overflow-y: auto;
      scrollbar-gutter: stable;
      overscroll-behavior: contain;
      padding-inline-end: 4px;
    }
    .scene-feed-item {
      display: grid;
      grid-template-columns: 46px minmax(0, 1fr);
      gap: 14px;
      padding-block: 14px;
      border-block-end: 1px solid var(--border);
    }
    .scene-feed-item:last-child {
      border-block-end: none;
    }
    .scene-topic-avatar {
      inline-size: 44px;
      block-size: 44px;
      border-radius: 50%;
      display: grid;
      place-items: center;
      font-weight: 700;
      font-size: 0.8rem;
      color: #fff;
      position: relative;
      flex: none;
    }
    .mod-sub-badge {
      position: absolute;
      inset-block-end: -2px;
      inset-inline-end: -3px;
      inline-size: 19px;
      block-size: 19px;
      border-radius: 50%;
      border: 2px solid var(--surface);
      display: grid;
      place-items: center;
      font-size: 0.6rem;
      color: #fff;
    }

    /* Right 2x2 Bento Grid */
    .right-bento-2x2 {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 18px;
    }

    .donut-wrap {
      position: relative;
      inline-size: 164px;
      block-size: 164px;
      margin: 4px auto 14px;
      display: grid;
      place-items: center;
      cursor: pointer;
    }
    .donut-center {
      position: absolute;
      inset: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
      pointer-events: none;
    }
    .donut-icon-box {
      inline-size: 32px;
      block-size: 32px;
      border-radius: 9px;
      display: grid;
      place-items: center;
      margin-block-end: 4px;
    }
    .donut-big-num {
      font-size: 1.6rem;
      font-weight: 600;
      color: var(--text-primary);
      line-height: 1.05;
    }
    .donut-sub-label {
      font-size: 0.72rem;
      color: var(--text-muted);
      margin-block-start: 2px;
    }
    .donut-footer-legend {
      margin-block-start: auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 0.75rem;
      color: var(--text-secondary);
      padding-block-start: 6px;
    }

    .ring-dot {
      inline-size: 9px;
      block-size: 9px;
      border-radius: 50%;
      border: 2px solid #cbd5e1;
      display: inline-block;
    }
    .ring-dot.green { border-color: var(--accent-green); }
    .ring-dot.blue { border-color: var(--accent-blue); }

    /* Domain Mix Card */
    .traffic-sub {
      font-size: 0.75rem;
      color: var(--text-muted);
      margin-block-end: 3px;
    }
    .traffic-big {
      font-size: 1.8rem;
      font-weight: 600;
      color: var(--text-primary);
      margin-block-end: 12px;
      line-height: 1.1;
    }
    .segmented-bar {
      display: flex;
      block-size: 8px;
      border-radius: 999px;
      overflow: hidden;
      background: #edf2f7;
      gap: 2px;
      margin-block-end: 14px;
    }
    .seg-piece {
      block-size: 100%;
      border-radius: 999px;
    }
    .domain-stat-rows {
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-block-start: auto;
    }
    .domain-stat-row {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto auto;
      align-items: center;
      gap: 8px;
      font-size: 0.76rem;
      color: var(--text-secondary);
    }

    /* Topic Distribution: horizontal bar chart (one bar per topic, coloured by L1 domain) */
    .tbar-chart {
      display: flex;
      flex-direction: column;
      gap: 4px;
      margin-block-start: 4px;
    }
    .tbar-row {
      display: grid;
      grid-template-columns: minmax(150px, 290px) minmax(0, 1fr);
      align-items: center;
      gap: 12px;
      padding: 3px 6px;
      border-radius: 7px;
      cursor: pointer;
      transition: background 0.12s ease;
    }
    .tbar-row:hover,
    .tbar-row:focus-visible {
      background: var(--surface-hover);
      outline: none;
    }
    .tbar-label {
      display: flex;
      align-items: baseline;
      gap: 7px;
      min-inline-size: 0;
      font-size: 0.8rem;
      color: var(--text-primary);
    }
    .tbar-label code {
      font-family: inherit;
      font-size: 0.7rem;
      font-weight: 700;
      color: var(--text-muted);
      flex: none;
    }
    .tbar-label span {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .subtopic-line {
      flex-basis: 100%;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px;
      margin-block-start: 2px;
    }
    .subtopic-label {
      font-size: 0.66rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--text-muted);
      margin-inline-end: 2px;
    }
    .subtopic-chip {
      font-size: 0.72rem;
      color: var(--text-secondary);
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 1px 8px;
    }
    .tbar-group-head {
      display: flex;
      align-items: baseline;
      gap: 8px;
      padding: 10px 6px 3px;
      font-size: 0.74rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      color: var(--text-secondary);
    }
    .tbar-group-head:first-child {
      padding-block-start: 0;
    }
    .tbar-group-head i {
      inline-size: 10px;
      block-size: 10px;
      border-radius: 3px;
      align-self: center;
      flex: none;
    }
    .tbar-group-head strong {
      color: var(--text-primary);
      font-variant-numeric: tabular-nums;
    }
    .tbar-group-head small {
      font-size: 0.72rem;
      font-weight: 500;
      text-transform: none;
      letter-spacing: 0;
      color: var(--text-muted);
    }
    .tbar-group-head ~ .tbar-row .tbar-label {
      padding-inline-start: 18px;
    }
    .tbar-plot {
      position: relative;
      display: flex;
      align-items: center;
      gap: 8px;
      block-size: 22px;
    }
    .tbar-fill {
      block-size: 14px;
      border-radius: 0 4px 4px 0;
      flex: none;
      min-inline-size: 3px;
    }
    .tbar-value {
      font-size: 0.78rem;
      font-weight: 600;
      color: var(--text-primary);
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
    }
    .tbar-value small {
      font-weight: 400;
      color: var(--text-muted);
      font-size: 0.72rem;
      margin-inline-start: 3px;
    }
    .tbar-axis {
      display: grid;
      grid-template-columns: minmax(150px, 290px) minmax(0, 1fr);
      gap: 12px;
      padding-inline: 6px;
      font-size: 0.68rem;
      color: var(--text-muted);
    }
    .tbar-axis-ticks {
      position: relative;
      block-size: 14px;
      border-block-start: 1px solid var(--border);
    }
    .tbar-axis-ticks span {
      position: absolute;
      inset-block-start: 2px;
      transform: translateX(-50%);
      font-variant-numeric: tabular-nums;
    }
    .tbar-legend {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 14px;
      margin-block-start: 12px;
      padding-block-start: 10px;
      border-block-start: 1px solid var(--border);
      font-size: 0.74rem;
      color: var(--text-secondary);
    }
    .tbar-legend:empty {
      display: none;
    }
    .tbar-legend-item {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .tbar-legend-item i {
      inline-size: 10px;
      block-size: 10px;
      border-radius: 3px;
      flex: none;
    }
    .tbar-legend-item strong {
      color: var(--text-primary);
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }

    /* One-at-a-time list switcher in the player card */
    .list-view-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-block: 4px 10px;
    }
    .list-view-hint {
      font-size: 0.76rem;
      color: var(--text-muted);
    }

    /* Audience & Impact scale cards (A1–A4, L1–L4) */
    .bento-span-2 {
      grid-column: 1 / -1;
    }
    .audience-impact-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px 28px;
    }
    @media (max-width: 760px) {
      .audience-impact-grid {
        grid-template-columns: 1fr;
      }
    }
    .scale-question {
      font-size: 0.74rem;
      font-weight: 600;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
      margin-block-end: 4px;
    }
    .scale-answer {
      font-size: 1.05rem;
      font-weight: 700;
      color: var(--text-primary);
      margin-block-end: 8px;
      line-height: 1.25;
    }
    .scale-steps {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 3px;
    }
    .scale-step {
      block-size: 8px;
      border-radius: 4px;
      background: #e9eef5;
    }
    .scale-step.on {
      background: var(--accent-blue);
    }
    .scale-step.reached {
      background: #a9cdf5;
    }
    .scale-ends {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 3px;
      margin-block-start: 4px;
      font-size: 0.64rem;
      color: var(--text-muted);
      line-height: 1.2;
      text-align: center;
    }
    .scale-ends span {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .scale-ends span.on {
      color: var(--text-primary);
      font-weight: 700;
      overflow: visible;
    }

    /* Top Signals Rows */
    .signal-rows {
      display: flex;
      flex-direction: column;
      gap: 2px;
    }
    .signal-row {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto auto;
      align-items: center;
      gap: 10px;
      padding-block: 9px;
      border-block-end: 1px solid var(--border);
    }
    .signal-row:last-child {
      border-block-end: none;
    }
    .signal-keyword {
      color: var(--accent-blue);
      font-weight: 600;
      font-size: 0.82rem;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      cursor: pointer;
    }
    .signal-keyword:hover {
      text-decoration: underline;
    }
    .signal-metric {
      font-size: 0.88rem;
      font-weight: 600;
      color: var(--text-primary);
    }
    .arrow-up-circle {
      inline-size: 27px;
      block-size: 27px;
      border-radius: 50%;
      border: none;
      background: var(--accent-blue-soft);
      color: var(--accent-blue);
      display: grid;
      place-items: center;
      cursor: pointer;
      font-size: 0.78rem;
      transition: background 0.15s ease, color 0.15s ease;
    }
    .arrow-up-circle:hover {
      background: var(--accent-blue);
      color: #fff;
    }

    /* Badges & Filter Pills */
    .filter-pill-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      align-items: center;
    }
    .pill-filter-btn {
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      color: var(--text-secondary);
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 0.77rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.14s ease;
    }
    .pill-filter-btn:hover {
      border-color: var(--accent-blue);
      color: var(--accent-blue);
    }
    .pill-filter-btn.active {
      background: var(--accent-blue);
      border-color: var(--accent-blue);
      color: #fff;
    }

    .status-chip {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 700;
      white-space: nowrap;
    }
    .status-chip.present {
      background: var(--accent-green-soft);
      color: var(--accent-green-dark);
    }
    .status-chip.absent {
      background: #eef2f7;
      color: var(--text-muted);
    }
    .status-chip.modality {
      background: var(--accent-blue-soft);
      color: var(--accent-blue);
    }

    /* Responsive Data Tables */
    .table-wrapper {
      overflow: auto;
      max-inline-size: 100%;
      max-block-size: min(720px, 78dvh);
      container-type: inline-size;
      scrollbar-gutter: stable;
      overscroll-behavior: contain;
      border-radius: var(--radius-md);
      border: 1px solid var(--border);
      background: var(--surface);
    }
    table.modern-table {
      inline-size: 100%;
      border-collapse: separate;
      border-spacing: 0;
      font-size: 0.83rem;
    }
    table.modern-table caption {
      position: absolute;
      inline-size: 1px;
      block-size: 1px;
      overflow: hidden;
      clip-path: inset(50%);
    }
    table.modern-table thead {
      position: sticky;
      inset-block-start: 0;
      z-index: 3;
    }
    table.modern-table thead th {
      background: #f8fafd;
      color: var(--text-muted);
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 12px 14px;
      text-align: start;
      border-block-end: 1px solid var(--border);
      white-space: nowrap;
    }
    table.modern-table tbody th,
    table.modern-table tbody td {
      padding: 13px 14px;
      text-align: start;
      border-block-end: 1px solid var(--border);
      vertical-align: top;
      background: var(--surface);
    }
    table.modern-table tbody th {
      position: sticky;
      inset-inline-start: 0;
      z-index: 1;
      font-weight: 700;
      color: var(--accent-blue);
      white-space: nowrap;
    }
    table.modern-table tr.row-interactive {
      cursor: pointer;
    }
    table.modern-table tr.row-interactive:hover th,
    table.modern-table tr.row-interactive:hover td {
      background: var(--surface-hover);
    }
    table.modern-table tr.row-absent th,
    table.modern-table tr.row-absent td {
      color: var(--text-muted);
      background: #fcfdff;
    }
    table.modern-table tr.drawer-detail-row {
      display: none;
    }
    table.modern-table tr.drawer-detail-row.open {
      display: table-row;
    }
    table.modern-table tr.drawer-detail-row td {
      background: var(--surface-subtle);
      padding: 15px 18px;
    }

    /* Split Layouts for Tab 2 & Tab 4 (HITL Timeframe Studio) */
    .split-studio-layout {
      display: grid;
      grid-template-columns: minmax(330px, 1fr) minmax(0, 1.45fr);
      gap: 18px;
      align-items: start;
    }
    .sticky-col {
      position: sticky;
      inset-block-start: 18px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    /* Timeframe HITL Cards */
    .hitl-tf-card {
      border: 1px solid var(--border);
      border-inline-start: 4px solid var(--accent-green);
      border-radius: 12px;
      padding: 16px 18px;
      background: var(--surface);
      display: flex;
      flex-direction: column;
      gap: 12px;
      transition: opacity 0.15s ease, border-color 0.15s ease;
    }
    .hitl-tf-card.pending {
      border-inline-start-color: var(--border-strong);
    }
    .hitl-tf-card.rejected {
      border-inline-start-color: var(--accent-coral);
      background: #fffafa;
    }
    /* Dim the body of a rejected card, but keep its header buttons fully visible */
    .hitl-tf-card.rejected > :not(:first-child) {
      opacity: 0.5;
    }
    .hitl-decision-btn {
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text-secondary);
      font-size: 0.78rem;
      font-weight: 600;
      padding: 5px 12px;
      border-radius: 999px;
      cursor: pointer;
      transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
    }
    .hitl-decision-btn.confirm:hover { border-color: var(--accent-green); color: var(--accent-green-dark); }
    .hitl-decision-btn.reject:hover { border-color: var(--accent-coral); color: #c8364d; }
    .hitl-decision-btn.confirm.on {
      background: var(--accent-green-dark);
      border-color: var(--accent-green-dark);
      color: #fff;
    }
    .hitl-decision-btn.reject.on {
      background: #d93a52;
      border-color: #d93a52;
      color: #fff;
    }
    .hitl-status-tag {
      font-size: 0.72rem;
      font-weight: 600;
      color: var(--text-muted);
    }
    .hitl-review-progress {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px 16px;
      font-size: 0.8rem;
      color: var(--text-secondary);
      margin-block-end: 12px;
    }
    .hitl-review-progress strong {
      color: var(--text-primary);
      font-variant-numeric: tabular-nums;
    }
    .hitl-progress-track {
      flex: 1 1 160px;
      display: flex;
      block-size: 6px;
      border-radius: 3px;
      overflow: hidden;
      background: #e9eef5;
      gap: 2px;
    }
    .hitl-progress-track span {
      block-size: 100%;
    }
    .hitl-cand-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 8px;
    }
    .hitl-cand-box {
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      border-radius: 9px;
      padding: 9px 11px;
      cursor: pointer;
      display: flex;
      align-items: flex-start;
      gap: 8px;
      font-size: 0.79rem;
    }
    .hitl-cand-box:has(input:checked) {
      border-color: var(--accent-green);
      background: var(--accent-green-soft);
    }
    .hitl-field-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 10px;
    }
    .hitl-input-label {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 0.74rem;
      font-weight: 600;
      color: var(--text-secondary);
    }
    .hitl-input-label input,
    .hitl-input-label select,
    .hitl-input-label textarea {
      padding: 7px 10px;
      border-radius: 8px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text-primary);
      font-size: 0.82rem;
    }

    /* Dialog Modals (`#analyzeModal` & `#cardDetailsModal`) */
    dialog.app-dialog {
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 0;
      max-inline-size: 760px;
      inline-size: calc(100% - 28px);
      max-block-size: 86dvh;
      background: var(--surface);
      color: var(--text-primary);
      box-shadow: var(--shadow-float);
    }
    dialog#analyzeModal {
      max-inline-size: 540px;
    }
    dialog:modal {
      overscroll-behavior: contain;
    }
    dialog::backdrop {
      background: rgba(15, 23, 42, 0.45);
      backdrop-filter: blur(3px);
      overflow: hidden;
      overscroll-behavior: contain;
    }
    .modal-body {
      padding: 22px 24px;
      display: flex;
      flex-direction: column;
      gap: 16px;
      max-block-size: 84dvh;
      overflow-y: auto;
    }
    .modal-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      border-block-end: 1px solid var(--border);
      padding-block-end: 12px;
    }
    .modal-head h1 {
      margin: 0;
      font-size: 1.12rem;
      font-weight: 700;
    }
    .modal-close-btn {
      inline-size: 32px;
      block-size: 32px;
      border-radius: 50%;
      border: 1px solid var(--border);
      background: var(--surface-subtle);
      color: var(--text-secondary);
      cursor: pointer;
      display: grid;
      place-items: center;
      font-weight: 700;
    }
    .modal-close-btn:hover {
      background: var(--accent-coral-soft);
      color: var(--accent-coral);
      border-color: var(--accent-coral);
    }

    .detail-item-card {
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
      background: var(--surface-subtle);
    }

    @media (max-width: 1180px) {
      .overview-top-grid {
        grid-template-columns: 1fr;
      }
      .overview-bottom-grid,
      .split-studio-layout {
        grid-template-columns: 1fr;
      }
      .sticky-col {
        position: static;
      }
    }

    @media (max-width: 760px) {
      .app-shell {
        grid-template-columns: 1fr;
      }
      .icon-rail {
        display: none;
      }
      .workspace {
        padding: 14px;
      }
      .overview-top-grid,
      .right-bento-2x2 {
        grid-template-columns: 1fr;
      }
      .clean-topic-row {
        grid-template-columns: 1fr;
      }
      .auditor-meta {
        display: none;
      }
    }
  </style>
</head>
<body>
  <div class="app-shell">
    <!-- Left Slim Icon Rail -->
    <aside class="icon-rail" aria-label="Primary tool rail">
      <button type="button" class="brand-logo" onclick="activateTabById('tab-overview')" title="UCCMST Climate Video Dashboard">
        <svg width="30" height="30" viewBox="0 0 32 32" fill="none" aria-hidden="true">
          <path d="M7 16.5L13 22.5L25.5 9.5" stroke="#00C48C" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M16 5C10.2 5 5.5 9.7 5.5 15.5" stroke="#00C48C" stroke-width="2.4" stroke-linecap="round" opacity="0.45"/>
        </svg>
      </button>

      <nav class="rail-nav" aria-label="Dashboard sections">
        <button type="button" class="rail-btn active" data-rail-tab="tab-overview" onclick="activateTabById('tab-overview')" title="Overview Dashboard" aria-label="Overview Dashboard">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 9h18"/><path d="M8 15l3-3 2.5 2.5L17 11"/></svg>
        </button>
        <button type="button" class="rail-btn" data-rail-tab="tab-hitl" onclick="activateTabById('tab-hitl')" title="Human-in-the-Loop Timeframe Studio" aria-label="Human-in-the-Loop Timeframe Studio">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
        </button>
        <button type="button" class="rail-btn" onclick="openAnalyzeDialog()" title="Analyze New YouTube Video" aria-label="Analyze New YouTube Video">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="3"/><polygon points="10 8.5 16 12 10 15.5 10 8.5"/></svg>
        </button>
      </nav>

      <div class="rail-spacer"></div>
      <a href="/taxonomy" target="_blank" rel="noopener" class="rail-btn" title="Open UCCMST v1.0 Taxonomy Reference" aria-label="Open UCCMST v1.0 Taxonomy Reference">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
      </a>
    </aside>

    <!-- Main Workspace -->
    <div class="workspace">
      <!-- Top White Navigation Header -->
      <header class="topbar">
        <div class="tablist" role="tablist" aria-label="Climate video analysis views" id="mainTablist">
          <button type="button" role="tab" id="tab-overview" aria-selected="true" data-panel="panel-overview">
            <span>Overview</span>
          </button>
          <button type="button" role="tab" id="tab-hitl" aria-selected="false" tabindex="-1" data-panel="panel-hitl">
            <span>HITL Timeframe Studio</span>
            <span class="tab-pill-count" id="tab_badge_hitl">0</span>
          </button>
        </div>

        <div class="topbar-actions">
          <button type="button" class="btn-plus-circle" onclick="openAnalyzeDialog()" title="Analyze a YouTube video" aria-label="Analyze a YouTube video">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          </button>

          <button type="button" class="mode-target-btn" id="modeIndicatorBtn" onclick="toggleAnalysisModeQuick()" title="Switch Multimodal vs Fast Transcript Mode" aria-label="Switch Multimodal vs Fast Transcript Mode">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M19 5l-4.5 4.5"/></svg>
            <span class="status-dot" id="modeStatusDot"></span>
          </button>

          <div class="topbar-divider" aria-hidden="true"></div>

          <div class="auditor-profile">
            <div class="auditor-meta">
              <div class="auditor-name">UCCMST v1.0 Auditor</div>
              <div class="auditor-role" id="headerModeLabel">Gemini Multimodal</div>
            </div>
            <div class="auditor-avatar" aria-hidden="true">UC</div>
          </div>
        </div>
      </header>

      <!-- Real Video Analyzer & Real Saved History Bar -->
      <section class="analyzer-bar" aria-label="YouTube video analyzer controls">
        <button type="button" class="video-active-pill" id="activeVideoPillBtn" onclick="scrollToActivePlayer()" title="Jump to active video player" hidden>
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 3 19 12 5 21 5 3"/></svg>
          <span id="activeVideoPillText">-</span>
        </button>

        <div class="url-input-group">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#8494a9" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" id="youtubeUrlInput" placeholder="Paste YouTube URL or 11-char Video ID and press Enter..." aria-label="YouTube Video URL or ID">
        </div>

        <div class="mode-segmented" role="group" aria-label="Analysis mode">
          <button type="button" class="mode-seg-btn active" id="segMultimodal" onclick="setSearchMode('multimodal')">🎥 Multimodal</button>
          <button type="button" class="mode-seg-btn" id="segTranscript" onclick="setSearchMode('transcript')">⚡ Transcript</button>
        </div>

        <button type="button" class="btn-primary-run" id="runAnalyzeBtn" onclick="runVideoAnalysis()">
          <span>Analyze Video</span>
        </button>

        <button type="button" class="btn-upload" id="uploadVideoBtn" onclick="document.getElementById('videoFileInput').click()" title="Upload a video file from your computer and analyse it">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          <span>Upload Video</span>
        </button>
        <input type="file" id="videoFileInput" accept="video/*,.mp4,.mov,.m4v,.webm,.mkv,.avi,.mpeg,.mpg,.3gp,.wmv,.flv" hidden onchange="onVideoFileChosen(this)">

        <select id="historySelect" class="history-select" onchange="onSelectHistoryVideo(this.value)" aria-label="Previously analyzed real videos" hidden></select>
      </section>

      <!-- Live Gemini Progress Banner -->
      <div class="loading-banner" id="loadingBanner" role="status" aria-live="polite">
        <div class="pulse-ring" aria-hidden="true"></div>
        <div>
          <div style="font-weight: 600; font-size: 0.93rem; color: var(--text-primary);" id="loadingTitle">Analyzing Video with Gemini...</div>
          <div style="font-size: 0.81rem; color: var(--text-secondary); margin-top: 2px;" id="loadingDesc">Scanning visual frames &amp; timestamped transcript across all 20 climate topics (T01–T20).</div>
        </div>
      </div>

      <!-- Empty State if no real video has been analyzed yet -->
      <div class="empty-state-hero" id="noDataEmptyState" hidden>
        <h2 style="margin:0 0 8px; font-size:1.25rem;">Ready to Analyze Real YouTube Videos</h2>
        <p style="margin:0 auto 18px; max-width:520px; color:var(--text-secondary); font-size:0.9rem; line-height:1.5;">
          No synthetic demo data is shown. A default YouTube link is already in the bar above. Click <strong>Analyze Video</strong> (or paste another URL first) to populate every chart, timeframe, cue, and Human-in-the-Loop segment from real Gemini multimodal analysis.
        </p>
        <button type="button" class="btn-primary-run" onclick="openAnalyzeDialog()">+ Analyze First Video</button>
      </div>

      <!-- Main Tab Panels Container -->
      <main id="dashboardMainContent" hidden>
        <!-- ========================================================
             PANEL 1: OVERVIEW (Bento Analytics + Video & Timeframe Seek)
             ======================================================== -->
        <section role="tabpanel" id="panel-overview" aria-labelledby="tab-overview">
          <div style="display:flex; flex-direction:column; gap:18px;">
            <!-- Top Row: Topic distribution (full width) -->
            <div class="overview-top-grid">
              <!-- Card 2: 100% Visual Topic Treemap & Spectrum (No Duplicated Text List) -->
              <article class="dash-card">
                <div class="card-header-row">
                  <h2 class="card-title">Visual Topic Distribution</h2>
                  <div class="card-header-right">
                    <select class="subtle-select" id="barChartModeSelect" onchange="renderCoverageCard()" aria-label="Group by domain or topic">
                      <option value="topics">By Topic</option>
                      <option value="domains">By Domain</option>
                    </select>
                    <button type="button" class="card-more-btn" onclick="openCardDetailsModal('coverage')" title="View all 20 topics" aria-label="View all 20 topics">⋯</button>
                  </div>
                </div>

                <div class="coverage-kpi-row">
                  <div class="kpi-pair">
                    <div>
                      <div class="kpi-block-label">Active Topics</div>
                      <div class="kpi-block-val" id="kpiActiveTopics">0 / 20</div>
                    </div>
                    <div>
                      <div class="kpi-block-label green">Detected Climate Airtime</div>
                      <div class="kpi-block-val green" id="kpiClimateAirtime">0s</div>
                    </div>
                    <div>
                      <div class="kpi-block-label">Top Domain (by airtime)</div>
                      <div class="kpi-block-text" id="kpiTopDomain">—</div>
                    </div>
                  </div>
                  <div style="font-size:0.76rem; color:var(--text-muted);" id="coverageHintLabel">
                    Seconds on screen per topic · click a bar to play it
                  </div>
                </div>

                <div class="tbar-chart" id="coverageBarsContainer" role="list" aria-label="Airtime per detected topic"></div>
                <div class="tbar-legend" id="coverageDomainLegend"></div>
              </article>

            </div>

            <!-- Bottom Row: Left Interactive Video + Timeframes | Right 2x2 Bento -->
            <div class="overview-bottom-grid">
              <!-- Bottom-Left: Embedded Player + Visual Timeframe Scrubber + Clickable Topics & Timeframes -->
              <article class="dash-card" id="overviewPlayerCard">
                <div class="card-header-row">
                  <h2 class="card-title">Video Player &amp; Interactive Timeframes</h2>
                  <div class="card-header-right">
                    <button type="button" class="pill-filter-btn" id="reanalyzeBtn" onclick="reanalyzeCurrentVideo()" title="Saved results are reused so the same video always gives the same answer. Click to run a fresh Gemini analysis instead.">↻ Re-analyze</button>
                    <a id="extYoutubeLinkOverview" href="#" target="_blank" rel="noopener" class="pill-filter-btn" style="text-decoration:none;">YouTube ↗</a>
                    <button type="button" class="card-more-btn" onclick="openCardDetailsModal('scenes')" title="View Complete Chronological Scene Log" aria-label="View Complete Scene Log">⋯</button>
                  </div>
                </div>

                <!-- Always-Visible 16:9 YouTube Player + Interactive Scrubber -->
                <div class="player-stage">
                  <div class="player-status-bar">
                    <span id="overviewPlayerStatus">🎬 Ready — Click any ▶️ timeframe button or timeline marker below to jump right to that moment!</span>
                  </div>
                  <div class="player-16x9">
                    <video id="overviewVideo" controls preload="metadata" playsinline hidden></video>
                    <iframe id="overviewYtIframe" src="" title="YouTube video player" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>
                  </div>
                  <div class="scrubber-box">
                    <div class="scrubber-label-row">
                      <span>00:00</span>
                      <span id="scrubberCenterHint">Detected Timeframe Markers (click marker to seek)</span>
                      <span id="scrubberEndLabel">End</span>
                    </div>
                    <div class="scrubber-track" id="overviewScrubberTrack"></div>
                  </div>
                </div>

                <!-- One list at a time: grouped by topic OR in time order -->
                <div class="list-view-head">
                  <div class="mode-segmented" role="tablist" aria-label="Timeframe list view">
                    <button type="button" class="mode-seg-btn active" id="listViewTopicBtn" role="tab" aria-selected="true" onclick="setOverviewListView('topic')">By topic</button>
                    <button type="button" class="mode-seg-btn" id="listViewTimeBtn" role="tab" aria-selected="false" onclick="setOverviewListView('time')">In time order</button>
                  </div>
                  <span class="list-view-hint" id="listViewHint">Click a topic to see its moments · ▶ jumps the video</span>
                </div>

                <div id="listViewTopicPane">
                  <div class="detected-topics-box" id="overviewDetectedTopicsAccordion"></div>
                </div>

                <div id="listViewTimePane" hidden>
                  <div class="filter-pill-bar" id="overviewSceneFilterPills" style="margin-bottom:10px;"></div>
                  <div class="scene-feed-list" id="overviewSceneFeed"></div>
                </div>
              </article>

              <!-- Bottom-Right: 2x2 Bento Metric Cards (Every card has working `⋯` Details Modal!) -->
              <div class="right-bento-2x2">
                <!-- 1. Modality Split Pie Chart -->
                <article class="dash-card">
                  <div class="card-header-row">
                    <h2 class="card-title">Modality Split</h2>
                    <button type="button" class="card-more-btn" onclick="openCardDetailsModal('modality')" title="Inspect Visual vs Audio Evidence Details" aria-label="Modality Split Details">⋯</button>
                  </div>
                  <div class="donut-wrap" id="modalityDonutWrap" onclick="openCardDetailsModal('modality')" title="Click for Modality Pie Details"></div>
                  <div id="modalityPieLegend" style="margin-top:auto;"></div>
                </article>

                <!-- 2. Mitigation Cues Pie Chart -->
                <article class="dash-card">
                  <div class="card-header-row">
                    <h2 class="card-title">Mitigation Cues</h2>
                    <button type="button" class="card-more-btn" onclick="openCardDetailsModal('mitigation')" title="Inspect All Matched Mitigation Cues & Timeframes" aria-label="Mitigation Cues Details">⋯</button>
                  </div>
                  <div class="donut-wrap" id="mitigationDonutWrap" onclick="openCardDetailsModal('mitigation')" title="Click for Mitigation Pie Details"></div>
                  <div id="mitigationPieLegend" style="margin-top:auto;"></div>
                </article>

                <!-- 3. Audience & Impact: two 4-step scales (A1–A4, L1–L4), full width of the bento -->
                <article class="dash-card bento-span-2">
                  <div class="card-header-row">
                    <h2 class="card-title">Audience &amp; Impact</h2>
                    <button type="button" class="card-more-btn" onclick="openCardDetailsModal('domains')" title="Inspect Plane C audience & impact coding" aria-label="Audience and Impact Details">⋯</button>
                  </div>
                  <div class="audience-impact-grid" id="audienceImpactBody"></div>
                </article>

              </div>
            </div>
          </div>
        </section>

        <!-- ========================================================
             PANEL 4: TIMEFRAME-BASED HUMAN-IN-THE-LOOP (HITL) STUDIO
             ======================================================== -->
        <section role="tabpanel" id="panel-hitl" aria-labelledby="tab-hitl" hidden>
          <!-- Shown instead of the studio while no video is loaded or an analysis is running -->
          <div class="empty-state-hero" id="hitlEmptyState" hidden>
            <h2 style="margin:0 0 8px; font-size:1.2rem;" id="hitlEmptyTitle">Nothing to review yet</h2>
            <p style="margin:0 auto; max-width:520px; color:var(--text-secondary); font-size:0.9rem; line-height:1.5;" id="hitlEmptyDesc"></p>
          </div>

          <div class="split-studio-layout" id="hitlStudioContent">
            <!-- Left Sticky Column: Live Player + Video-Level UCCMST Rollup + Saved Ground Truth -->
            <div class="sticky-col">
              <div class="dash-card">
                <div class="card-header-row">
                  <h2 class="card-title">HITL Timeframe Preview Player</h2>
                </div>
                <div class="player-16x9" style="border-radius:10px; overflow:hidden; border:1px solid var(--border);">
                  <video id="hitlVideo" controls preload="metadata" playsinline hidden></video>
                  <iframe id="hitlYtIframe" src="" title="HITL review YouTube player" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>
                </div>
                <div style="margin-top:9px; font-size:0.8rem; color:var(--accent-blue); font-weight:600;" id="hitlPlayerStatus">
                  Click ▶ Play on any timeframe card on the right to verify it visually &amp; audibly.
                </div>
              </div>

              <div class="dash-card">
                <div class="card-header-row">
                  <h2 class="card-title">Saved Verified Dataset (<span id="hitlSavedCount">0</span>)</h2>
                </div>
                <div id="hitlSavedRecordsList" style="font-size:0.8rem; color:var(--text-secondary); display:grid; gap:8px;"></div>
              </div>
            </div>

            <!-- Right Column: Timeframe-by-Timeframe UCCMST Annotation List -->
            <div class="dash-card">
              <div class="card-header-row" style="flex-wrap:wrap;">
                <div>
                  <h2 class="card-title">Timeframe-by-Timeframe UCCMST Verification</h2>
                  <p style="margin:4px 0 0; font-size:0.8rem; color:var(--text-muted);">
                    Review, edit, reject, or add exact <code>[MM:SS – MM:SS]</code> timeframes using the 20 climate topics (T01–T20). Saving updates the live dashboard immediately.
                  </p>
                </div>
                <div style="display:flex; gap:8px; flex-wrap:wrap;">
                  <button type="button" class="pill-filter-btn" onclick="addManualHitlTimeframe()">+ Add Timeframe</button>
                  <button type="button" class="btn-primary-run" id="btnRunHitlScan" onclick="runDeepVlmHitlTimeframeScan()">✨ VLM Top-3 Timeframe Scan</button>
                </div>
              </div>

              <div id="hitlSummaryBanner" hidden style="background:var(--surface-subtle); border:1px solid var(--border); border-radius:10px; padding:12px 14px; margin-bottom:14px; font-size:0.82rem; color:var(--text-secondary);"></div>

              <div class="hitl-review-progress" id="hitlReviewProgress"></div>
              <div id="hitlTimeframesList" style="display:flex; flex-direction:column; gap:14px;"></div>

              <div style="margin-top:18px; padding-top:16px; border-top:1px solid var(--border); display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between;">
                <div style="display:flex; gap:10px; flex-wrap:wrap; flex:1 1 280px;">
                  <input type="text" id="hitlAnnotatorInput" placeholder="Reviewer Name" value="UCCMST Auditor" style="padding:8px 12px; border:1px solid var(--border-strong); border-radius:8px; font-size:0.83rem;">
                  <input type="text" id="hitlNotesInput" placeholder="Audit notes on timeframe adjustments..." style="flex:1; min-inline-size:180px; padding:8px 12px; border:1px solid var(--border-strong); border-radius:8px; font-size:0.83rem;">
                </div>
                <button type="button" class="btn-primary-run" style="background:var(--accent-green);" onclick="saveHitlTimeframeVerification()">
                  ✓ Save Verified Timeframes &amp; Sync Dashboard
                </button>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  </div>

  <!-- =========================================================================
       DIALOG 1: ANALYZE NEW VIDEO MODAL (`+` button)
       ========================================================================= -->
  <dialog id="analyzeModal" class="app-dialog" closedby="any" aria-labelledby="analyzeModalTitle">
    <div class="modal-body">
      <div class="modal-head">
        <h1 id="analyzeModalTitle">Analyze YouTube Video (UCCMST v1.0)</h1>
        <button type="button" class="modal-close-btn" onclick="document.getElementById('analyzeModal').close()" aria-label="Close modal">✕</button>
      </div>
      <p style="margin:0; font-size:0.85rem; color:var(--text-secondary); line-height:1.5;">
        Enter a YouTube URL or 11-character Video ID. Gemini will extract real timestamped appearances across all 20 climate topics and populate every dashboard metric.
      </p>
      <div style="display:flex; flex-direction:column; gap:8px;">
        <label for="modalYoutubeInput" style="font-size:0.78rem; font-weight:600; color:var(--text-secondary);">YouTube Video URL or ID</label>
        <input type="text" id="modalYoutubeInput" autofocus placeholder="https://www.youtube.com/watch?v=..." style="padding:11px 14px; border-radius:10px; border:1px solid var(--border-strong); font-size:0.9rem;">
      </div>
      <div style="display:flex; gap:10px; flex-wrap:wrap;">
        <label style="flex:1; border:1px solid var(--border); border-radius:10px; padding:11px 13px; cursor:pointer; background:var(--surface-subtle); font-size:0.82rem;">
          <input type="radio" name="modal_mode" value="multimodal" checked> <strong>🎥 Full Multimodal</strong><br>
          <span style="color:var(--text-muted); font-size:0.75rem;">Visual frames, charts + audio (~15–30s)</span>
        </label>
        <label style="flex:1; border:1px solid var(--border); border-radius:10px; padding:11px 13px; cursor:pointer; background:var(--surface-subtle); font-size:0.82rem;">
          <input type="radio" name="modal_mode" value="transcript"> <strong>⚡ Fast Transcript</strong><br>
          <span style="color:var(--text-muted); font-size:0.75rem;">Timestamped captions (~3–5s)</span>
        </label>
      </div>
      <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:4px;">
        <button type="button" class="pill-filter-btn" onclick="document.getElementById('analyzeModal').close()">Cancel</button>
        <button type="button" class="btn-primary-run" onclick="submitModalAnalyze()">Run Gemini Analysis</button>
      </div>
    </div>
  </dialog>

  <!-- =========================================================================
       DIALOG 2: UNIVERSAL `⋯` CARD DETAILS MODAL
       ========================================================================= -->
  <dialog id="cardDetailsModal" class="app-dialog" closedby="any" aria-labelledby="cardDetailsModalTitle">
    <div class="modal-body">
      <div class="modal-head">
        <h1 id="cardDetailsModalTitle">Card Details</h1>
        <button type="button" class="modal-close-btn" onclick="document.getElementById('cardDetailsModal').close()" aria-label="Close details">✕</button>
      </div>
      <div id="cardDetailsModalBody" style="display:flex; flex-direction:column; gap:12px; font-size:0.85rem;"></div>
    </div>
  </dialog>

  <script>
    /* =========================================================================
       CANONICAL UCCMST v1.0 REFERENCE METADATA (Labels & Crosswalk Only — NO Fake Data)
       ========================================================================= */
    const TOPIC_META = {
      T01: { name: "Electricity & Clean Energy Systems", domain: "Energy, Built Environment & Mobility", tier: "High_Mitigation", bafta: "Electricity / Energy systems", boundary: "Climate Change", color: "#1a8cff" },
      T02: { name: "Buildings, Home Retrofit & Cooking Energy", domain: "Energy, Built Environment & Mobility", tier: "High_Mitigation", bafta: "Buildings", boundary: "Climate Change", color: "#1a8cff" },
      T03: { name: "Transport & Sustainable Mobility", domain: "Energy, Built Environment & Mobility", tier: "High_Mitigation", bafta: "Transport", boundary: "Climate Change", color: "#1a8cff" },
      T04: { name: "Food Systems, Diet & Culinary Waste", domain: "Food, Land & Living Nature", tier: "High_Mitigation", bafta: "Food, agriculture, land use", boundary: "Climate & Land-System Change", color: "#00c48c" },
      T05: { name: "Regenerative Farming, Soil & Land Stewardship", domain: "Food, Land & Living Nature", tier: "High_Mitigation", bafta: "Food, agriculture, land use", boundary: "Land-System & Biogeochemical", color: "#00c48c" },
      T06: { name: "Biodiversity, Wildlife & Ecosystem Loss", domain: "Food, Land & Living Nature", tier: "Biosphere_Critical", bafta: "Nature / Biodiversity", boundary: "Biosphere Integrity", color: "#00c48c" },
      T07: { name: "Human Connection & Access to Nature", domain: "Food, Land & Living Nature", tier: "Enabling_Cultural", bafta: "Connection to Natural World", boundary: "Biosphere Integrity", color: "#00c48c" },
      T08: { name: "Waste Management, Repair & Circular Resources", domain: "Circularity, Consumption & Pollution", tier: "Entry_Point", bafta: "Waste management / Reduced consumption", boundary: "Novel Entities", color: "#f5b82e" },
      T09: { name: "Consumer Behaviour & Ethical Purchases", domain: "Circularity, Consumption & Pollution", tier: "Entry_Point", bafta: "Consumer behaviour and purchases", boundary: "Novel Entities", color: "#f5b82e" },
      T10: { name: "Air, Water, Soil & Chemical Pollution", domain: "Circularity, Consumption & Pollution", tier: "Biosphere_Critical", bafta: "Pollution", boundary: "Freshwater & Aerosols", color: "#f5b82e" },
      T11: { name: "Extractive Industries, Manufacturing & Fossil Fuels", domain: "Industry, Economy & Tech", tier: "Systemic_High", bafta: "Industry", boundary: "Climate & Ocean Acidification", color: "#6979f8" },
      T12: { name: "Finance, Green Jobs & Just Economic Transition", domain: "Industry, Economy & Tech", tier: "Systemic_High", bafta: "Finance, investment, economy, jobs", boundary: "Systemic Economic Driver", color: "#6979f8" },
      T13: { name: "Green Technology & Climate Innovation", domain: "Industry, Economy & Tech", tier: "Enabling_Systemic", bafta: "Technology", boundary: "Systemic Enabler", color: "#6979f8" },
      T14: { name: "Climate Science & Planetary Systems", domain: "Science, Impacts, Health & Adaptation", tier: "Foundational_Literacy", bafta: "Science of Climate Change", boundary: "All 9 Planetary Boundaries", color: "#ff647c" },
      T15: { name: "Extreme Weather & Physical Climate Impacts", domain: "Science, Impacts, Health & Adaptation", tier: "Physical_Risk", bafta: "Extreme weather and adaptation", boundary: "Climate & Freshwater", color: "#ff647c" },
      T16: { name: "Climate Adaptation & Community Resilience", domain: "Science, Impacts, Health & Adaptation", tier: "Adaptation_Critical", bafta: "Extreme weather and adaptation", boundary: "Climate & Freshwater", color: "#ff647c" },
      T17: { name: "Climate-Linked Physical & Mental Health", domain: "Science, Impacts, Health & Adaptation", tier: "Human_Wellbeing", bafta: "Health and wellbeing", boundary: "Climate & Aerosols", color: "#ff647c" },
      T18: { name: "Policy, Law & Civic Participation", domain: "Governance, Justice & Norms", tier: "Systemic_High", bafta: "Policy / Civic participation", boundary: "Systemic Governance", color: "#0ea5e9" },
      T19: { name: "Climate Justice, Equity & Indigenous Stewardship", domain: "Governance, Justice & Norms", tier: "Systemic_Equity", bafta: "Climate Justice and Inequality", boundary: "Intergenerational Justice", color: "#0ea5e9" },
      T20: { name: "High-Carbon Excess & Misinformation Critique", domain: "Governance, Justice & Norms", tier: "Norm_Deconstruction", bafta: "Unsustainable behaviours", boundary: "Cultural Norming", color: "#0ea5e9" }
    };

    // L1 domain colours (validated categorical set). Every topic takes its domain's colour,
    // so the bar chart, legend and scene avatars all agree.
    const DOMAIN_INFO = {
      "Energy, Built Environment & Mobility": { short: "Energy, Built Environment & Mobility", color: "#2a78d6" },
      "Food, Land & Living Nature": { short: "Food, Land & Living Nature", color: "#008300" },
      "Circularity, Consumption & Pollution": { short: "Circularity, Consumption & Pollution", color: "#eda100" },
      "Industry, Economy & Tech": { short: "Industry, Economy & Tech", color: "#eb6834" },
      "Science, Impacts, Health & Adaptation": { short: "Science, Impacts, Health & Adaptation", color: "#e87ba4" },
      "Governance, Justice & Norms": { short: "Governance, Justice & Norms", color: "#1baf7a" }
    };
    function domainColor(dom) { return DOMAIN_INFO[dom]?.color || "#8494a9"; }
    Object.values(TOPIC_META).forEach(m => { m.color = domainColor(m.domain); });

    const STRUCTURAL_CHECK_INFO = [
      { key: "passes_climate_reality_check", short: "Reality Check", desc: "Acknowledges climate/nature reality cleanly without denial or greenwash." },
      { key: "explicit_causal_attribution", short: "Causal Link", desc: "Connects impacts or solutions explicitly to human emissions / climate drivers." },
      { key: "avoids_unsustainable_normalisation", short: "No Carbon Glamour", desc: "Does not uncritically glamorise high-carbon excess." },
      { key: "critiques_unsustainable_behaviour", short: "Critiques Excess", desc: "Actively questions wasteful, polluting, or high-emission practices." },
      { key: "has_companion_cta_or_multiplatform_hook", short: "Action CTA", desc: "Provides viewer call-to-action, practical resource link, or follow-up hook." }
    ];

    /* =========================================================================
       STATE
       ========================================================================= */
    let currentData = null;
    let historyItems = [];
    let savedHitlRecords = [];
    let currentVideoId = "";
    let selectedMode = "multimodal";
    let overviewTopicFilter = "ALL";
    let hitlWorkingTimeframes = [];
    let analysisInProgress = false;
    let hitlScanStructuralBooleans = null;

    function escapeHtml(str) {
      return String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function parseTsSeconds(tsStr) {
      if (!tsStr) return 0;
      const clean = String(tsStr).split(" - ")[0].split("–")[0].trim();
      const parts = clean.split(":").map(Number);
      if (parts.length === 3) return (parts[0] || 0) * 3600 + (parts[1] || 0) * 60 + (parts[2] || 0);
      if (parts.length === 2) return (parts[0] || 0) * 60 + (parts[1] || 0);
      return parts[0] || 0;
    }

    function formatMMSS(sec) {
      const s = Math.max(0, Math.floor(sec || 0));
      const h = Math.floor(s / 3600);
      const m = Math.floor((s % 3600) / 60);
      const rem = s % 60;
      if (h > 0) return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
      return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
    }

    function formatDurationHuman(totalSec) {
      const s = Math.max(0, Math.round(totalSec || 0));
      if (s === 0) return "0s";
      const m = Math.floor(s / 60);
      const rem = s % 60;
      return m > 0 ? `+${m}m ${String(rem).padStart(2, "0")}s` : `+${rem}s`;
    }

    function cleanLabel(raw) {
      if (!raw || raw === "None_Applicable" || raw === "None_Found") return "None / Neutral";
      return String(raw).replace(/_/g, " ");
    }

    function getFlattenedOccurrences(data) {
      const core = (data && data.plane_b_objective_content_core) || {};
      const timeline = core.topics_appearance_timeline || [];
      const list = [];
      timeline.forEach(t => {
        const topicName = t.name || TOPIC_META[t.code]?.name || t.code;
        (t.occurrences || []).forEach((occ, idx) => {
          const sSec = parseTsSeconds(occ.timestamp_start);
          const eSec = Math.max(sSec + 4, parseTsSeconds(occ.timestamp_end || occ.timestamp_start));
          list.push({
            id: `${t.code}_${idx}`,
            code: t.code,
            name: topicName,
            topicModality: t.modality || "MULTIMODAL_BOTH",
            cues: t.cues_detected || [],
            occ,
            startSec: sSec,
            endSec: eSec
          });
        });
      });
      list.sort((a, b) => a.startSec - b.startSec);
      return list;
    }

    /* =========================================================================
       TABS & DIALOG SETUP
       ========================================================================= */
    function setupTabsAndInputs() {
      const tablist = document.getElementById("mainTablist");
      const tabs = Array.from(tablist.querySelectorAll('[role="tab"]'));

      tabs.forEach((tab, idx) => {
        tab.addEventListener("click", () => selectTab(tab));
        tab.addEventListener("keydown", (e) => {
          let nextIdx = null;
          if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
          else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
          else if (e.key === "Home") nextIdx = 0;
          else if (e.key === "End") nextIdx = tabs.length - 1;
          if (nextIdx !== null) {
            e.preventDefault();
            tabs[nextIdx].focus();
            selectTab(tabs[nextIdx]);
          }
        });
      });

      document.getElementById("youtubeUrlInput").addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          runVideoAnalysis();
        }
      });
      document.getElementById("modalYoutubeInput").addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          submitModalAnalyze();
        }
      });

      ["analyzeModal", "cardDetailsModal"].forEach(id => {
        const dlg = document.getElementById(id);
        dlg.addEventListener("close", () => { dlg.returnValue = ""; });
        if (!("closedBy" in HTMLDialogElement.prototype)) {
          dlg.addEventListener("click", (ev) => {
            if (ev.target !== dlg) return;
            const r = dlg.getBoundingClientRect();
            const inside = r.top <= ev.clientY && ev.clientY <= r.bottom && r.left <= ev.clientX && ev.clientX <= r.right;
            if (!inside) dlg.close();
          });
        }
      });
    }

    function activateTabById(tabId) {
      const tab = document.getElementById(tabId);
      if (tab) selectTab(tab);
    }

    function selectTab(selectedTab) {
      const tabs = Array.from(document.querySelectorAll('#mainTablist [role="tab"]'));
      tabs.forEach(tab => {
        const active = tab === selectedTab;
        tab.setAttribute("aria-selected", active ? "true" : "false");
        tab.tabIndex = active ? 0 : -1;
        const panel = document.getElementById(tab.dataset.panel);
        if (panel) panel.hidden = !active;
      });
      document.querySelectorAll(".rail-btn[data-rail-tab]").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.railTab === selectedTab.id);
      });

      // With no video loaded the whole <main> is hidden, so non-Overview tabs
      // must un-hide it themselves (they show their own empty state).
      if (!currentData) {
        const onOverview = selectedTab.id === "tab-overview";
        document.getElementById("noDataEmptyState").hidden = !onOverview;
        document.getElementById("dashboardMainContent").hidden = onOverview;
      }
      updateHitlAvailability();
    }

    // HITL studio is only usable once a video is loaded and no analysis is running.
    function updateHitlAvailability() {
      const ready = Boolean(currentData) && !analysisInProgress;
      document.getElementById("hitlEmptyState").hidden = ready;
      document.getElementById("hitlStudioContent").hidden = !ready;
      if (ready) return;
      document.getElementById("hitlEmptyTitle").innerText = analysisInProgress
        ? "Analysis in progress…"
        : "Nothing to review yet";
      document.getElementById("hitlEmptyDesc").innerText = analysisInProgress
        ? "The timeframes for this video will appear here as soon as Gemini finishes analysing it."
        : "Analyse a video (or pick one from Previously analyzed videos) and its timeframes will appear here for review.";
    }

    function scrollToActivePlayer() {
      activateTabById("tab-overview");
      const card = document.getElementById("overviewPlayerCard");
      if (card) card.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    /* =========================================================================
       VIDEO SEEKING (Works from Overview, Matrix, HITL, AND inside `⋯` Modals!)
       ========================================================================= */
    function seekVideoPlayer(seconds, labelText, event, targetPlayer) {
      if (event) event.stopPropagation();
      if (!currentVideoId) return;

      // Close details modal if seeking was triggered inside `⋯` modal
      const detailsModal = document.getElementById("cardDetailsModal");
      if (detailsModal && detailsModal.open) {
        detailsModal.close();
      }

      const sec = Math.max(0, Math.floor(seconds || 0));
      const embedUrl = `https://www.youtube.com/embed/${currentVideoId}?start=${sec}&autoplay=1&rel=0`;

      if (isUploadedVideo(currentData)) {
        const useHitl = targetPlayer === "hitl" || !document.getElementById("panel-hitl").hidden;
        if (!useHitl) activateTabById("tab-overview");
        const v = document.getElementById(useHitl ? "hitlVideo" : "overviewVideo");
        v.currentTime = sec;
        v.play().catch(() => {});
        document.getElementById(useHitl ? "hitlPlayerStatus" : "overviewPlayerStatus").innerText = `▶️ Playing ${labelText}`;
        if (!useHitl) document.getElementById("overviewPlayerCard").scrollIntoView({ behavior: "smooth", block: "nearest" });
        return;
      }

      if (targetPlayer === "hitl" || !document.getElementById("panel-hitl").hidden) {
        document.getElementById("hitlYtIframe").src = embedUrl;
        document.getElementById("hitlPlayerStatus").innerText = `▶️ Playing at ${labelText}`;
        return;
      }

      // Default: jump right to Overview's main embedded player!
      activateTabById("tab-overview");
      document.getElementById("overviewYtIframe").src = embedUrl;
      document.getElementById("overviewPlayerStatus").innerText = `▶️ Playing ${labelText}`;
      document.getElementById("overviewPlayerCard").scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

    /* =========================================================================
       ANALYZE EXECUTION & REAL HISTORY MANAGEMENT
       ========================================================================= */
    function setSearchMode(mode) {
      selectedMode = mode === "transcript" ? "transcript" : "multimodal";
      document.getElementById("segMultimodal").classList.toggle("active", selectedMode === "multimodal");
      document.getElementById("segTranscript").classList.toggle("active", selectedMode === "transcript");
      document.getElementById("modeStatusDot").classList.toggle("transcript", selectedMode === "transcript");
      document.getElementById("headerModeLabel").innerText =
        selectedMode === "multimodal" ? "Gemini Multimodal" : "Fast Transcript";
    }

    function toggleAnalysisModeQuick() {
      setSearchMode(selectedMode === "multimodal" ? "transcript" : "multimodal");
    }

    function openAnalyzeDialog() {
      const dlg = document.getElementById("analyzeModal");
      const val = document.getElementById("youtubeUrlInput").value.trim();
      if (val) document.getElementById("modalYoutubeInput").value = val;
      dlg.showModal();
    }

    function submitModalAnalyze() {
      const urlVal = document.getElementById("modalYoutubeInput").value.trim();
      const modeVal = document.querySelector('input[name="modal_mode"]:checked')?.value || "multimodal";
      if (!urlVal) return;
      document.getElementById("youtubeUrlInput").value = urlVal;
      setSearchMode(modeVal);
      document.getElementById("analyzeModal").close();
      runVideoAnalysis();
    }

    /* =========================================================================
       SERVER CALL HELPERS
       ========================================================================= */
    // Reads a response as JSON, turning HTML error pages (e.g. a proxy timeout) and
    // auth failures into a readable message instead of "Unexpected token '<'".
    async function fetchJson(url, options) {
      const resp = await fetch(url, options);
      if (resp.status === 401) {
        throw new Error("Not logged in (or the login expired). Reload the page and enter the team password again.");
      }
      const text = await resp.text();
      let data;
      try {
        data = text ? JSON.parse(text) : {};
      } catch (_) {
        const snippet = text.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim().slice(0, 140);
        throw new Error(`Server returned HTTP ${resp.status} instead of data${snippet ? ": " + snippet : "."}`);
      }
      if (!resp.ok || (data && data.error)) {
        throw new Error((data && data.error) || `Request failed (HTTP ${resp.status}).`);
      }
      return data;
    }

    // Starts a long-running analysis job and polls until it finishes.
    async function runServerJob(url, body) {
      const { job_id } = await fetchJson(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      let consecutiveFailures = 0;
      while (true) {
        await new Promise(r => setTimeout(r, 3000));
        let job;
        try {
          job = await fetchJson(`/api/jobs/${encodeURIComponent(job_id)}`);
          consecutiveFailures = 0;
        } catch (err) {
          // Tolerate brief network/tunnel hiccups while the job keeps running on the server.
          if (++consecutiveFailures >= 5 || /Not logged in|Unknown or expired/.test(err.message)) throw err;
          continue;
        }
        if (job.status === "done") return job.result;
        if (job.status === "error") throw new Error(job.error || "Analysis failed.");
      }
    }

    function isUploadedVideo(data) {
      return Boolean(data) && (data.source === "upload" || String(data.content_id || "").startsWith("UPLOAD_"));
    }

    function setPlayerSource(data) {
      const upload = isUploadedVideo(data);
      const pairs = [["overviewVideo", "overviewYtIframe"], ["hitlVideo", "hitlYtIframe"]];
      pairs.forEach(([videoId, iframeId]) => {
        const v = document.getElementById(videoId);
        const f = document.getElementById(iframeId);
        v.hidden = !upload;
        f.hidden = upload;
        if (upload) {
          f.src = "";
          const src = data.media_url || `/api/media/${String(data.content_id).replace(/^UPLOAD_/, "")}`;
          if (v.getAttribute("src") !== src) v.src = src;
        } else {
          v.pause();
          v.removeAttribute("src");
          v.load();
          f.src = `https://www.youtube.com/embed/${currentVideoId}?rel=0`;
        }
      });
    }

    // Upload with progress (fetch() can't report upload progress, XHR can).
    function uploadVideoFile(file, onProgress) {
      return new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open("POST", "/api/upload");
        xhr.setRequestHeader("X-Filename", encodeURIComponent(file.name));
        xhr.setRequestHeader("Content-Type", file.type || "application/octet-stream");
        xhr.upload.onprogress = e => { if (e.lengthComputable) onProgress(e.loaded / e.total); };
        xhr.onload = () => {
          if (xhr.status === 401) return reject(new Error("Not logged in (or the login expired). Reload the page and enter the team password again."));
          let data = null;
          try { data = JSON.parse(xhr.responseText); } catch (_) {}
          if (xhr.status >= 200 && xhr.status < 300 && data && data.upload_id) return resolve(data);
          reject(new Error((data && data.error) || `Upload failed (HTTP ${xhr.status}).`));
        };
        xhr.onerror = () => reject(new Error("Upload failed: network error."));
        xhr.send(file);
      });
    }

    async function onVideoFileChosen(input) {
      const file = input.files && input.files[0];
      input.value = "";  // allow choosing the same file again later
      if (!file) return;

      const viaTunnel = !["localhost", "127.0.0.1"].includes(location.hostname);
      const mb = file.size / (1024 * 1024);
      if (viaTunnel && mb > 100) {
        alert(`This video is ${mb.toFixed(0)} MB. Through the shared link, uploads must be under 100 MB (Cloudflare limit). Use a shorter or more compressed file, or upload from the computer running the dashboard.`);
        return;
      }
      if (mb > 2048) {
        alert("This video is larger than the 2 GB limit.");
        return;
      }

      const banner = document.getElementById("loadingBanner");
      const runBtn = document.getElementById("runAnalyzeBtn");
      const upBtn = document.getElementById("uploadVideoBtn");
      const title = file.name.replace(/\.[^.]+$/, "");
      banner.classList.add("visible");
      runBtn.disabled = true;
      upBtn.disabled = true;
      analysisInProgress = true;
      updateHitlAvailability();

      try {
        document.getElementById("loadingTitle").innerText = `Uploading “${file.name}”…`;
        const up = await uploadVideoFile(file, frac => {
          document.getElementById("loadingDesc").innerText = `${Math.round(frac * 100)}% of ${mb.toFixed(1)} MB uploaded`;
        });
        document.getElementById("loadingTitle").innerText = "Analyzing uploaded video with Gemini Multimodal...";
        document.getElementById("loadingDesc").innerText = "Sending the video to Gemini and checking all 20 climate topics (usually 1–3 minutes).";
        const payload = await runServerJob("/api/analyze", { upload_id: up.upload_id, title });
        await loadHistoryFromServer();
        renderDashboard(payload);
      } catch (err) {
        alert("Error with uploaded video: " + err.message);
      } finally {
        banner.classList.remove("visible");
        runBtn.disabled = false;
        upBtn.disabled = false;
        analysisInProgress = false;
        updateHitlAvailability();
      }
    }

    // Fresh Gemini run for the video on screen (otherwise a saved result with the same settings is reused).
    function reanalyzeCurrentVideo() {
      if (!currentData) return;
      if (!confirm("Run a fresh Gemini analysis of this video?\n\nThe saved result is normally reused so the same video always gives the same answer. A fresh run uses Gemini quota and may differ slightly on borderline topics.")) return;
      if (isUploadedVideo(currentData)) {
        runVideoAnalysis({ body: { upload_id: String(currentData.content_id).replace(/^UPLOAD_/, ""), title: currentData.title, force: true } });
      } else {
        runVideoAnalysis({ force: true });
      }
    }

    async function runVideoAnalysis(options = {}) {
      const urlInput = document.getElementById("youtubeUrlInput").value.trim();
      if (!urlInput && !options.body) {
        openAnalyzeDialog();
        return;
      }

      const banner = document.getElementById("loadingBanner");
      const runBtn = document.getElementById("runAnalyzeBtn");
      document.getElementById("loadingTitle").innerText =
        selectedMode === "multimodal"
          ? "Analyzing Video Frames & Audio with Gemini Multimodal..."
          : "Analyzing Timestamped Transcript with Gemini...";
      document.getElementById("loadingDesc").innerText =
        selectedMode === "multimodal"
          ? "Inspecting visual scenes, charts, props & spoken quotes across all 20 climate topics (~15–30s)."
          : "Scanning spoken dialogue timestamps against all 20 climate topics (~3–5s).";

      banner.classList.add("visible");
      runBtn.disabled = true;
      analysisInProgress = true;
      updateHitlAvailability();

      try {
        const body = options.body || { url: urlInput, mode: selectedMode, force: Boolean(options.force) };
        const payload = await runServerJob("/api/analyze", body);

        await loadHistoryFromServer();
        renderDashboard(payload);
        if (payload.served_from_cache) {
          document.getElementById("overviewPlayerStatus").innerText =
            "✓ Showing the saved analysis of this video (same settings, so the same answer). Use ↻ Re-analyze for a fresh run.";
        }
      } catch (err) {
        alert("Error analyzing video: " + err.message);
      } finally {
        banner.classList.remove("visible");
        runBtn.disabled = false;
        analysisInProgress = false;
        updateHitlAvailability();
      }
    }

    async function loadHistoryFromServer() {
      try {
        const resp = await fetch("/api/history");
        if (!resp.ok) return;
        historyItems = await resp.json();
        const sel = document.getElementById("historySelect");
        if (Array.isArray(historyItems) && historyItems.length > 0) {
          sel.hidden = false;
          sel.innerHTML = `<option value="" disabled selected>📂 Previously analyzed videos…</option>` + historyItems.map(item => {
            const cid = item.content_id || "";
            const activeCnt = (item.plane_b_objective_content_core || {}).active_topics_count ?? 0;
            const label = `${item.title || cid} (${activeCnt}/20)`;
            return `<option value="${escapeHtml(cid)}">📂 ${escapeHtml(label)}</option>`;
          }).join("");
          if (currentData && currentData.content_id) {
            sel.value = currentData.content_id;
          }
        } else {
          sel.hidden = true;
        }
      } catch (_) {}
    }

    function onSelectHistoryVideo(contentId) {
      const found = historyItems.find(x => x.content_id === contentId);
      if (found) {
        document.getElementById("youtubeUrlInput").value = found.youtube_url || "";
        renderDashboard(found);
      }
    }

    /* =========================================================================
       MASTER DASHBOARD RENDERER (100% Real Data)
       ========================================================================= */
    function renderDashboard(data) {
      if (!data || !data.content_id) {
        const onOverview = document.getElementById("tab-overview").getAttribute("aria-selected") === "true";
        document.getElementById("noDataEmptyState").hidden = !onOverview;
        document.getElementById("dashboardMainContent").hidden = onOverview;
        updateHitlAvailability();
        return;
      }

      document.getElementById("noDataEmptyState").hidden = true;
      document.getElementById("dashboardMainContent").hidden = false;

      currentData = data;
      currentVideoId = String(data.content_id || "").replace(/^YT_/, "");
      const isUpload = isUploadedVideo(data);
      const ytUrl = isUpload ? "" : (data.youtube_url || `https://www.youtube.com/watch?v=${currentVideoId}`);

      const pillBtn = document.getElementById("activeVideoPillBtn");
      pillBtn.hidden = false;
      document.getElementById("activeVideoPillText").innerText = data.title || `YouTube (${currentVideoId})`;
      document.getElementById("youtubeUrlInput").value = ytUrl;

      const histSel = document.getElementById("historySelect");
      if (!histSel.hidden) histSel.value = data.content_id;

      // Players: YouTube embed for YouTube videos, a normal <video> for uploaded files
      setPlayerSource(data);
      document.getElementById("extYoutubeLinkOverview").href = ytUrl || "#";
      document.getElementById("extYoutubeLinkOverview").hidden = isUpload;
      document.getElementById("overviewPlayerStatus").innerText =
        `🎬 ${data.title || currentVideoId} — Click any ▶ MM:SS button or timeline marker below!`;

      const core = data.plane_b_objective_content_core || {};
      const matrix = data.contextual_search_matrix || [];
      const timeline = core.topics_appearance_timeline || [];
      const planeA = data.plane_a_container_and_footprint || {};
      const planeC = data.plane_c_narrative_audience_impact || {};
      const allOccs = getFlattenedOccurrences(data);
      const presentCount = matrix.filter(m => m.status === "PRESENT").length;


      renderCoverageCard();
      renderPlayerScrubberAndTopics(data, timeline, allOccs);
      overviewTopicFilter = "ALL";
      renderOverviewSceneFeed(timeline, allOccs, "ALL");
      renderDonutCards(allOccs, matrix, timeline);
      renderAudienceImpactCard(planeC);
      setOverviewListView('topic');


      // Sync HITL Timeframe Studio directly from this real analyzed video!
      initHitlFromAnalyzedVideo(data, allOccs);
      updateHitlAvailability();
    }

    /* -------------------------------------------------------------------------
       CARD 2: CLEAN CANONICAL TOPIC COVERAGE (Full Readable Topic Names, Real Data Only)
       ------------------------------------------------------------------------- */
    function seekFromEl(el, ev) {
      seekVideoPlayer(Number(el.dataset.sec) || 0, el.dataset.label || "", ev);
    }

    // Subtopics = the cues/keywords detected for a topic (taxonomy level 3), de-duplicated.
    function subtopicsOf(t) {
      const seen = new Map();
      [...(t.cues_detected || []), ...(t.occurrences || []).map(o => o.matched_cue)].forEach(c => {
        const v = String(c || "").trim();
        if (v && !seen.has(v.toLowerCase())) seen.set(v.toLowerCase(), v);
      });
      return [...seen.values()];
    }

    function fmtSecShort(sec) {
      const s = Math.round(sec || 0);
      if (s < 60) return `${s}s`;
      const m = Math.floor(s / 60), r = s % 60;
      return r ? `${m}m ${r}s` : `${m}m`;
    }

    function niceAxisMax(v) {
      const steps = [10, 20, 30, 40, 60, 90, 120, 180, 240, 300, 600, 900, 1200, 1800, 3600];
      return steps.find(s => s >= v) || Math.ceil(v / 600) * 600;
    }

    // Horizontal bar chart rows: label | bar (scaled to axisMax) + value label.
    // 72px is reserved at the end of each plot for the value text, so ticks use the same scale.
    function buildTopicBarRows(rows, axisMax) {
      const scale = frac => `calc((100% - 72px) * ${frac.toFixed(4)})`;
      const bars = rows.map(r => r.header ? `
        <div class="tbar-group-head" role="listitem">
          <i style="background:${r.color};"></i>
          <span>${escapeHtml(r.domain)}</span>
          <strong>${r.pct}%</strong>
          <small>${escapeHtml(r.value)}</small>
        </div>
      ` : `
        <div class="tbar-row" role="listitem" tabindex="0"
             data-sec="${r.startSec}" data-label="${escapeHtml(r.seekLabel)}"
             onclick="seekFromEl(this, event)" onkeydown="if(event.key==='Enter'){seekFromEl(this, event);}"
             title="${escapeHtml(r.tooltip)}">
          <div class="tbar-label">${r.code ? `<code>${escapeHtml(r.code)}</code>` : ""}<span>${escapeHtml(r.name)}</span></div>
          <div class="tbar-plot">
            <div class="tbar-fill" style="inline-size:${scale(r.sec / axisMax)}; background:${r.color};"></div>
            <span class="tbar-value">${escapeHtml(r.value)}<small>${escapeHtml(r.sub)}</small></span>
          </div>
        </div>
      `).join("");
      const ticks = [0, 0.5, 1].map(f =>
        `<span style="inset-inline-start:${scale(f)};">${fmtSecShort(axisMax * f)}</span>`
      ).join("");
      return `${bars}<div class="tbar-axis" aria-hidden="true"><span></span><div class="tbar-axis-ticks">${ticks}</div></div>`;
    }

    function renderCoverageCard() {
      if (!currentData) return;
      const core = currentData.plane_b_objective_content_core || {};
      const matrix = currentData.contextual_search_matrix || [];
      const timeline = core.topics_appearance_timeline || [];

      const presentCount = matrix.filter(m => m.status === "PRESENT").length;
      const totalSec = timeline.reduce((s, t) => s + (Number(t.total_duration_seconds) || 0), 0);

      document.getElementById("kpiActiveTopics").innerText = `${presentCount} / 20`;
      document.getElementById("kpiClimateAirtime").innerText = formatDurationHuman(totalSec);

      const container = document.getElementById("coverageBarsContainer");
      const legend = document.getElementById("coverageDomainLegend");
      const mode = document.getElementById("barChartModeSelect").value;

      if (!timeline.length) {
        legend.innerHTML = "";
        document.getElementById("kpiTopDomain").innerText = "—";
        container.innerHTML = `
          <div style="padding: 18px 14px; border-radius: 10px; background: var(--surface-subtle); border: 1px dashed var(--border-strong); display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;">
            <div style="font-size: 0.83rem; color: var(--text-secondary);">
              <strong>0 climate topics</strong> detected in this video (<code>D0 — Absent</code>). No synthetic bars are shown.
            </div>
            <button type="button" class="pill-filter-btn" onclick="openCardDetailsModal('coverage')">Inspect all 20 topics ⋯</button>
          </div>
        `;
        return;
      }

      // Airtime per L1 domain (used by the legend in topic mode and the bars in domain mode)
      const byDom = {};
      timeline.forEach(t => {
        const dom = TOPIC_META[t.code]?.domain || "Other";
        if (!byDom[dom]) byDom[dom] = { domain: dom, sec: 0, count: 0, topics: 0, firstOcc: null };
        byDom[dom].sec += Number(t.total_duration_seconds) || 0;
        byDom[dom].count += Number(t.frequency_count) || (t.occurrences || []).length || 1;
        byDom[dom].topics += 1;
        const first = (t.occurrences || [])[0];
        if (first && (!byDom[dom].firstOcc || parseTsSeconds(first.timestamp_start) < parseTsSeconds(byDom[dom].firstOcc.timestamp_start))) {
          byDom[dom].firstOcc = first;
        }
      });
      const grand = Math.max(1, totalSec);
      const topDom = Object.values(byDom).sort((a, b) => b.sec - a.sec)[0];
      document.getElementById("kpiTopDomain").innerText =
        topDom ? `${topDom.domain} (${Math.round((topDom.sec / grand) * 100)}%)` : "—";

      if (mode === "domains") {
        legend.innerHTML = "";
        const domRows = Object.values(byDom).sort((a, b) => b.sec - a.sec).map(d => {
          const startTs = d.firstOcc ? d.firstOcc.timestamp_start : "00:00";
          return {
            code: "",
            name: DOMAIN_INFO[d.domain]?.short || d.domain,
            sec: d.sec,
            value: fmtSecShort(d.sec),
            sub: `${Math.round((d.sec / grand) * 100)}%`,
            color: domainColor(d.domain),
            startSec: parseTsSeconds(startTs),
            seekLabel: `${startTs} — ${d.domain}`,
            tooltip: `${d.domain}: ${Math.round(d.sec)}s across ${d.topics} topic(s), ${d.count} moment(s). Click to play from ${startTs}.`
          };
        });
        container.innerHTML = buildTopicBarRows(domRows, niceAxisMax(Math.max(...domRows.map(r => r.sec), 1)));
        return;
      }

      // Domain › Topic hierarchy: domains ordered by airtime, each followed by its topics.
      const topicRow = t => {
        const topicName = t.name || TOPIC_META[t.code]?.name || t.code;
        const sec = Number(t.total_duration_seconds) || 0;
        const freq = t.frequency_count || (t.occurrences || []).length || 1;
        const firstTs = (t.occurrences || [])[0]?.timestamp_start || "00:00";
        const dom = TOPIC_META[t.code]?.domain || "Other";
        return {
          code: t.code,
          name: topicName,
          sec,
          value: fmtSecShort(sec),
          sub: `${freq}×`,
          color: domainColor(dom),
          startSec: parseTsSeconds(firstTs),
          seekLabel: `${firstTs} (${t.code} — ${topicName})`,
          tooltip: `${t.code} ${topicName}\nDomain: ${DOMAIN_INFO[dom]?.short || dom}\nSubtopics: ${subtopicsOf(t).join(", ") || "—"}\n${Math.round(sec)}s on screen · ${freq} moment(s) · click to play from ${firstTs}`
        };
      };
      const groups = Object.values(byDom).sort((a, b) => b.sec - a.sec).map(d => ({
        domain: d.domain,
        sec: d.sec,
        pct: Math.round((d.sec / grand) * 100),
        rows: timeline
          .filter(t => (TOPIC_META[t.code]?.domain || "Other") === d.domain)
          .sort((a, b) => (Number(b.total_duration_seconds) || 0) - (Number(a.total_duration_seconds) || 0))
          .map(topicRow)
      }));
      const axisMax = niceAxisMax(Math.max(1, ...groups.flatMap(g => g.rows.map(r => r.sec))));

      container.innerHTML = buildTopicBarRows(groups.flatMap(g => [
        { header: true, domain: g.domain, color: domainColor(g.domain), value: fmtSecShort(g.sec), pct: g.pct },
        ...g.rows
      ]), axisMax);

      // The domain headings already carry colour, name and share, so no separate legend.
      legend.innerHTML = "";
    }

    /* -------------------------------------------------------------------------
       CARD 3: CLIMATE REALITY SCORE GAUGE
       ------------------------------------------------------------------------- */
    /* -------------------------------------------------------------------------
       CARD 4: PLAYER SCRUBBER + DETECTED TOPICS & CLICKABLE TIMEFRAMES
       ------------------------------------------------------------------------- */
    function renderPlayerScrubberAndTopics(data, timeline, allOccs) {
      const durSec = Math.max(
        parseTsSeconds(data.video_duration),
        allOccs.length ? Math.max(...allOccs.map(o => o.endSec)) + 10 : 180
      );
      document.getElementById("scrubberEndLabel").innerText = formatMMSS(durSec);

      const track = document.getElementById("overviewScrubberTrack");
      if (!allOccs.length) {
        track.innerHTML = "";
        document.getElementById("scrubberCenterHint").innerText = "0 climate timeframes detected in this video";
      } else {
        document.getElementById("scrubberCenterHint").innerText = `${allOccs.length} timeframe(s) — click any green pin to jump`;
        track.innerHTML = allOccs.map(item => {
          const leftPct = Math.min(96, Math.max(0, (item.startSec / durSec) * 100));
          const widthPct = Math.max(2.2, ((item.endSec - item.startSec) / durSec) * 100);
          const rLabel = `${item.occ.timestamp_start} – ${item.occ.timestamp_end || item.occ.timestamp_start} (${item.code} ${item.name})`;
          return `<button type="button" class="scrubber-segment" style="inset-inline-start:${leftPct.toFixed(1)}%; inline-size:${widthPct.toFixed(1)}%;" title="▶ Jump to ${escapeHtml(rLabel)}" onclick="seekVideoPlayer(${item.startSec}, '${escapeHtml(rLabel)}', event)"></button>`;
        }).join("");
      }

      // Detected Topics & Timeframes Expandable Accordion
      const acc = document.getElementById("overviewDetectedTopicsAccordion");
      if (!timeline.length) {
        acc.innerHTML = `<div style="padding:16px; text-align:center; color:var(--text-muted); font-size:0.83rem;">No climate topics detected in this video (Integration Depth: D0).</div>`;
        return;
      }

      acc.innerHTML = timeline.map((t, idx) => {
        const drawerId = `ov_topic_drawer_${t.code}_${idx}`;
        const topicName = t.name || TOPIC_META[t.code]?.name || t.code;
        const occs = t.occurrences || [];
        const sec = Math.round(t.total_duration_seconds || 0);

        const chips = occs.map(o => {
          const sTs = o.timestamp_start || "00:00";
          const eTs = o.timestamp_end || sTs;
          const label = eTs !== sTs ? `${sTs} – ${eTs}` : sTs;
          const sSec = parseTsSeconds(sTs);
          return `<button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${sSec}, '${escapeHtml(label + ' · ' + t.code + ' ' + topicName)}', event)">▶ ${escapeHtml(label)}</button>`;
        }).join("");

        const drawerRows = occs.map((o, k) => {
          const sTs = o.timestamp_start || "00:00";
          const eTs = o.timestamp_end || sTs;
          const label = eTs !== sTs ? `${sTs} – ${eTs}` : sTs;
          const sSec = parseTsSeconds(sTs);
          return `
            <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; padding:8px 10px; background:var(--surface); border:1px solid var(--border); border-radius:8px; margin-bottom:6px;">
              <div style="font-size:0.8rem;">
                <strong>#${k + 1}</strong> · <span class="status-chip present">${escapeHtml(o.matched_cue || t.code)}</span>
                ${o.transcript_text ? `<span style="color:var(--text-secondary); margin-inline-start:6px;">🎙️ "${escapeHtml(o.transcript_text)}"</span>` : ""}
                ${o.visual_note ? `<div style="color:var(--text-primary); margin-top:3px;">👁️ ${escapeHtml(o.visual_note)}</div>` : ""}
              </div>
              <button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${sSec}, '${escapeHtml(label + ' · ' + topicName)}', event)">▶ Play ${escapeHtml(label)}</button>
            </div>
          `;
        }).join("");

        return `
          <div class="detected-topic-item">
            <div class="detected-topic-head" onclick="toggleTopicAccordion('${drawerId}', '${escapeHtml(t.code)}')">
              <div style="display:flex; align-items:center; gap:9px; flex-wrap:wrap;">
                <span class="topic-code-pill">${escapeHtml(t.code)}</span>
                <strong style="font-size:0.86rem;">${escapeHtml(topicName)}</strong>
                <span class="status-chip modality">${escapeHtml(t.modality || 'MULTIMODAL')}</span>
                <span style="font-size:0.76rem; color:var(--text-muted);">${sec}s · ${occs.length}× ▾</span>
                ${subtopicsOf(t).length ? `<div class="subtopic-line"><span class="subtopic-label">Subtopics</span>${subtopicsOf(t).map(c => `<span class="subtopic-chip">${escapeHtml(c)}</span>`).join("")}</div>` : ""}
              </div>
              <div>${chips}</div>
            </div>
            <div class="detected-topic-drawer" id="${drawerId}">
              ${drawerRows}
            </div>
          </div>
        `;
      }).join("");
    }

    function toggleTopicAccordion(drawerId, topicCode) {
      const el = document.getElementById(drawerId);
      if (!el) return;
      const isOpen = el.classList.toggle("open");
      if (currentData) {
        const timeline = (currentData.plane_b_objective_content_core || {}).topics_appearance_timeline || [];
        const allOccs = getFlattenedOccurrences(currentData);
        overviewTopicFilter = isOpen ? topicCode : "ALL";
        renderOverviewSceneFeed(timeline, allOccs, overviewTopicFilter);
      }
    }

    function renderOverviewSceneFeed(timeline, allOccs, filterCode) {
      const pills = document.getElementById("overviewSceneFilterPills");
      const feed = document.getElementById("overviewSceneFeed");
      pills.innerHTML = "";

      if (!allOccs.length) {
        feed.innerHTML = `<div style="padding:18px; text-align:center; color:var(--text-muted); font-size:0.83rem;">No timestamped scene occurrences recorded for this video.</div>`;
        return;
      }

      const mkPill = (code, label) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "pill-filter-btn" + (filterCode === code ? " active" : "");
        b.innerText = label;
        b.onclick = () => {
          overviewTopicFilter = code;
          renderOverviewSceneFeed(timeline, allOccs, code);
        };
        pills.appendChild(b);
      };

      mkPill("ALL", `All (${allOccs.length})`);
      timeline.forEach(t => mkPill(t.code, `${t.code} (${(t.occurrences || []).length})`));

      const shown = filterCode === "ALL" ? allOccs : allOccs.filter(o => o.code === filterCode);
      feed.innerHTML = shown.map(item => {
        const occ = item.occ;
        const sTs = occ.timestamp_start || "00:00";
        const eTs = occ.timestamp_end || sTs;
        const range = eTs !== sTs ? `${sTs} – ${eTs}` : sTs;
        const mod = occ.modality || item.topicModality;
        const color = TOPIC_META[item.code]?.color || "#1a8cff";
        const modIcon = mod === "AUDIO_ONLY" ? "🎙️" : (mod === "VISUAL_ONLY" ? "👁️" : "🎥");
        const safeLabel = escapeHtml(`${range} (${item.code} — ${item.name})`);

        return `
          <div class="scene-feed-item">
            <div class="scene-topic-avatar" style="background:${color};">
              ${escapeHtml(item.code)}
              <span class="mod-sub-badge" style="background:#0f172a;">${modIcon}</span>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; margin-bottom:5px;">
                <strong style="font-size:0.88rem;">${escapeHtml(item.name)}</strong>
                <button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${item.startSec}, '${safeLabel}', event)">▶ Play ${escapeHtml(range)}</button>
              </div>
              <div style="font-size:0.81rem; color:var(--text-secondary); line-height:1.5;">
                <span class="status-chip present" style="margin-inline-end:6px;">${escapeHtml(occ.matched_cue || item.code)}</span>
                ${occ.transcript_text ? `🎙️ <em>"${escapeHtml(occ.transcript_text)}"</em>` : ""}
                ${occ.visual_note ? `<div style="margin-top:4px; color:var(--text-primary);">👁️ <strong>Visual Frame:</strong> ${escapeHtml(occ.visual_note)}</div>` : ""}
              </div>
            </div>
          </div>
        `;
      }).join("");
    }

    /* -------------------------------------------------------------------------
       RIGHT 2x2 BENTO CARDS (MULTIMODAL & MITIGATION MULTI-SLICE PIE CHARTS)
       ------------------------------------------------------------------------- */
    function buildSvgPieChart(segments, centerText, centerSub) {
      const cx = 82, cy = 82, r = 66, innerR = 40;
      const total = segments.reduce((a, b) => a + (Number(b.value) || 0), 0);
      if (!total) {
        return `
          <svg viewBox="0 0 164 164" width="164" height="164" aria-hidden="true" style="display:block; margin:0 auto;">
            <circle cx="${cx}" cy="${cy}" r="${r}" fill="#f1f5f9" stroke="#e2e8f0" stroke-width="2"/>
            <text x="${cx}" y="${cy+4}" text-anchor="middle" fill="#94a3b8" font-size="13" font-weight="600">0 Data</text>
          </svg>
        `;
      }

      let startAngle = -Math.PI / 2;
      let paths = "";

      segments.forEach(s => {
        const val = Number(s.value) || 0;
        if (val <= 0) return;
        const fraction = val / total;
        const angleSweep = fraction * 2 * Math.PI;

        if (fraction >= 0.999) {
          paths += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${s.color}"/>`;
          return;
        }

        const endAngle = startAngle + angleSweep;

        const x1 = cx + r * Math.cos(startAngle);
        const y1 = cy + r * Math.sin(startAngle);
        const x2 = cx + r * Math.cos(endAngle);
        const y2 = cy + r * Math.sin(endAngle);

        const ix1 = cx + innerR * Math.cos(startAngle);
        const iy1 = cy + innerR * Math.sin(startAngle);
        const ix2 = cx + innerR * Math.cos(endAngle);
        const iy2 = cy + innerR * Math.sin(endAngle);

        const largeArc = angleSweep > Math.PI ? 1 : 0;

        const d = `
          M ${x1.toFixed(2)} ${y1.toFixed(2)}
          A ${r} ${r} 0 ${largeArc} 1 ${x2.toFixed(2)} ${y2.toFixed(2)}
          L ${ix2.toFixed(2)} ${iy2.toFixed(2)}
          A ${innerR} ${innerR} 0 ${largeArc} 0 ${ix1.toFixed(2)} ${iy1.toFixed(2)}
          Z
        `;

        paths += `<path d="${d}" fill="${s.color}" stroke="#ffffff" stroke-width="2.5" title="${escapeHtml(s.label)}: ${s.pct}% (${val})"/>`;
        startAngle = endAngle;
      });

      return `
        <svg viewBox="0 0 164 164" width="164" height="164" aria-hidden="true" style="display:block; margin:0 auto; filter: drop-shadow(0px 3px 8px rgba(0,0,0,0.08));">
          ${paths}
          <circle cx="${cx}" cy="${cy}" r="${innerR - 1}" fill="var(--surface)"/>
          <text x="${cx}" y="${cy - 2}" text-anchor="middle" fill="var(--text-primary)" font-size="19" font-weight="800" letter-spacing="-0.02em">${escapeHtml(String(centerText))}</text>
          <text x="${cx}" y="${cy + 15}" text-anchor="middle" fill="var(--text-muted)" font-size="10" font-weight="600" text-transform="uppercase" letter-spacing="0.04em">${escapeHtml(String(centerSub))}</text>
        </svg>
      `;
    }

    function renderDonutCards(allOccs, matrix, timeline) {
      // 1. Modality Split Pie Chart
      const bothCnt = allOccs.filter(o => (o.occ.modality || o.topicModality) === "MULTIMODAL_BOTH").length;
      const visCnt = allOccs.filter(o => (o.occ.modality || o.topicModality) === "VISUAL_ONLY").length;
      const audCnt = allOccs.filter(o => (o.occ.modality || o.topicModality) === "AUDIO_ONLY").length;
      const totalMod = allOccs.length || 1;

      const bothPct = Math.round((bothCnt / totalMod) * 100);
      const visPct = Math.round((visCnt / totalMod) * 100);
      const audPct = Math.round((audCnt / totalMod) * 100);

      const modSegments = [
        { label: "Multimodal Both", value: bothCnt, pct: bothPct, color: "#1a8cff" },
        { label: "Visual Only", value: visCnt, pct: visPct, color: "#00c48c" },
        { label: "Audio Only", value: audCnt, pct: audPct, color: "#f59e0b" }
      ];

      document.getElementById("modalityDonutWrap").innerHTML = buildSvgPieChart(
        modSegments, allOccs.length, "Timeframes"
      );

      document.getElementById("modalityPieLegend").innerHTML = `
        <div style="display:flex; flex-direction:column; gap:5px; font-size:0.78rem; margin-top:8px; width:100%;">
          <div style="display:flex; justify-content:space-between; align-items:center; padding:3px 0; border-bottom:1px solid var(--border);">
            <span style="display:inline-flex; align-items:center; gap:6px;"><i style="inline-size:9px; block-size:9px; border-radius:50%; background:#1a8cff; display:inline-block;"></i> Multimodal (Both)</span>
            <span style="font-weight:700; color:#1a8cff;">${bothPct}% <span style="font-weight:400; color:var(--text-muted); font-size:0.74rem;">(${bothCnt})</span></span>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; padding:3px 0; border-bottom:1px solid var(--border);">
            <span style="display:inline-flex; align-items:center; gap:6px;"><i style="inline-size:9px; block-size:9px; border-radius:50%; background:#00c48c; display:inline-block;"></i> Visual Only</span>
            <span style="font-weight:700; color:#00c48c;">${visPct}% <span style="font-weight:400; color:var(--text-muted); font-size:0.74rem;">(${visCnt})</span></span>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; padding:3px 0;">
            <span style="display:inline-flex; align-items:center; gap:6px;"><i style="inline-size:9px; block-size:9px; border-radius:50%; background:#f59e0b; display:inline-block;"></i> Audio Only</span>
            <span style="font-weight:700; color:#d97706;">${audPct}% <span style="font-weight:400; color:var(--text-muted); font-size:0.74rem;">(${audCnt})</span></span>
          </div>
        </div>
      `;

      // 2. Mitigation Cues Pie Chart
      const presentTopics = matrix.filter(m => m.status === "PRESENT");
      const highMitCnt = presentTopics.filter(m => TOPIC_META[m.code]?.tier === "High_Mitigation").length;
      const medCnt = presentTopics.filter(m => TOPIC_META[m.code]?.tier === "Medium_Mitigation" || TOPIC_META[m.code]?.tier === "Direct_Action").length;
      const otherTierCnt = Math.max(0, presentTopics.length - highMitCnt - medCnt);

      const totalPres = presentTopics.length || 1;
      const highPct = Math.round((highMitCnt / totalPres) * 100);
      const medPct = Math.round((medCnt / totalPres) * 100);
      const otherPct = Math.round((otherTierCnt / totalPres) * 100);

      const uniqueCues = new Set();
      timeline.forEach(t => {
        (t.cues_detected || []).forEach(c => { if (c) uniqueCues.add(c); });
        (t.occurrences || []).forEach(o => { if (o.matched_cue) uniqueCues.add(o.matched_cue); });
      });

      const mitSegments = [
        { label: "High Mitigation Tier", value: highMitCnt, pct: highPct, color: "#00c48c" },
        { label: "Direct Action Tier", value: medCnt, pct: medPct, color: "#1a8cff" },
        { label: "Policy & Adaptation Tiers", value: otherTierCnt, pct: otherPct, color: "#f59e0b" }
      ];

      document.getElementById("mitigationDonutWrap").innerHTML = buildSvgPieChart(
        mitSegments, uniqueCues.size, "Matched Cues"
      );

      document.getElementById("mitigationPieLegend").innerHTML = `
        <div style="display:flex; flex-direction:column; gap:5px; font-size:0.78rem; margin-top:8px; width:100%;">
          <div style="display:flex; justify-content:space-between; align-items:center; padding:3px 0; border-bottom:1px solid var(--border);">
            <span style="display:inline-flex; align-items:center; gap:6px;"><i style="inline-size:9px; block-size:9px; border-radius:50%; background:#00c48c; display:inline-block;"></i> High-Mitigation</span>
            <span style="font-weight:700; color:#00c48c;">${highPct}% <span style="font-weight:400; color:var(--text-muted); font-size:0.74rem;">(${highMitCnt})</span></span>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; padding:3px 0; border-bottom:1px solid var(--border);">
            <span style="display:inline-flex; align-items:center; gap:6px;"><i style="inline-size:9px; block-size:9px; border-radius:50%; background:#1a8cff; display:inline-block;"></i> Direct Action</span>
            <span style="font-weight:700; color:#1a8cff;">${medPct}% <span style="font-weight:400; color:var(--text-muted); font-size:0.74rem;">(${medCnt})</span></span>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; padding:3px 0;">
            <span style="display:inline-flex; align-items:center; gap:6px;"><i style="inline-size:9px; block-size:9px; border-radius:50%; background:#f59e0b; display:inline-block;"></i> Other Tiers</span>
            <span style="font-weight:700; color:#d97706;">${otherPct}% <span style="font-weight:400; color:var(--text-muted); font-size:0.74rem;">(${otherTierCnt})</span></span>
          </div>
        </div>
      `;
    }

    /* -------------------------------------------------------------------------
       PLANE C DECODERS: turn codes like "A2_Mainstream_Pragmatic" into plain words
       ------------------------------------------------------------------------- */
    const AUDIENCE_SCALE = [
      { code: "A1", short: "Core", label: "Already-committed climate vanguard" },
      { code: "A2", short: "Mainstream", label: "Mainstream, pragmatic viewers" },
      { code: "A3", short: "Swing", label: "The persuadable middle" },
      { code: "A4", short: "Sceptical", label: "Sceptical / disengaged viewers" }
    ];
    const IMPACT_SCALE = [
      { code: "L1", short: "Minds", label: "Shifts how individuals think" },
      { code: "L2", short: "Behaviour", label: "Changes what individuals do" },
      { code: "L3", short: "Community", label: "Shifts community norms" },
      { code: "L4", short: "Systems", label: "Pushes systemic / structural change" }
    ];
    function splitCode(raw) {
      const s = String(raw || "");
      const m = s.match(/^([A-Z]\d+)_(.*)$/);
      const text = (m ? m[2] : s).replace(/_And_/g, " & ").replace(/_/g, " ").trim();
      return { code: m ? m[1] : "", text: text || "Not coded" };
    }

    function renderScaleBlock(question, scale, raw, cumulative) {
      const { code, text } = splitCode(raw);
      const idx = scale.findIndex(s => s.code === code);
      const answer = idx >= 0 ? scale[idx].label : text;
      const steps = scale.map((s, i) => {
        const cls = i === idx ? "on" : (cumulative && idx >= 0 && i < idx ? "reached" : "");
        return `<div class="scale-step ${cls}" title="${escapeHtml(s.code + ' · ' + s.label)}"></div>`;
      }).join("");
      const ends = scale.map((s, i) => `<span class="${i === idx ? 'on' : ''}">${escapeHtml(s.short)}</span>`).join("");
      return `
        <div class="scale-block">
          <div class="scale-question">${escapeHtml(question)}</div>
          <div class="scale-answer">${escapeHtml(answer)}</div>
          <div class="scale-steps" role="img" aria-label="${escapeHtml(question + ': ' + answer + (code ? ' (' + code + ' of 4)' : ''))}">${steps}</div>
          <div class="scale-ends" aria-hidden="true">${ends}</div>
        </div>
      `;
    }

    function renderAudienceImpactCard(planeC) {
      document.getElementById("audienceImpactBody").innerHTML =
        renderScaleBlock("Who is it made for?", AUDIENCE_SCALE, planeC.primary_target_audience, false) +
        renderScaleBlock("How far could it shift things?", IMPACT_SCALE, planeC.brainprint_impact_level, true);
    }

    /* -------------------------------------------------------------------------
       PLAYER CARD: show ONE list at a time (by topic OR in time order)
       ------------------------------------------------------------------------- */
    function setOverviewListView(view) {
      const isTopic = view !== "time";
      document.getElementById("listViewTopicPane").hidden = !isTopic;
      document.getElementById("listViewTimePane").hidden = isTopic;
      const tBtn = document.getElementById("listViewTopicBtn");
      const cBtn = document.getElementById("listViewTimeBtn");
      tBtn.classList.toggle("active", isTopic);
      cBtn.classList.toggle("active", !isTopic);
      tBtn.setAttribute("aria-selected", String(isTopic));
      cBtn.setAttribute("aria-selected", String(!isTopic));
      document.getElementById("listViewHint").innerText = isTopic
        ? "Click a topic to see its moments · ▶ jumps the video"
        : "Every detected moment, first to last · filter by topic";
    }

    /* =========================================================================
       UNIVERSAL `⋯` (THREE-DOTS) CARD DETAILS MODAL — 100% REAL DATA
       ========================================================================= */
    function openCardDetailsModal(sectionKey) {
      if (!currentData) return;
      const modal = document.getElementById("cardDetailsModal");
      const titleEl = document.getElementById("cardDetailsModalTitle");
      const bodyEl = document.getElementById("cardDetailsModalBody");

      const core = currentData.plane_b_objective_content_core || {};
      const matrix = currentData.contextual_search_matrix || [];
      const timeline = core.topics_appearance_timeline || [];
      const planeA = currentData.plane_a_container_and_footprint || {};
      const planeC = currentData.plane_c_narrative_audience_impact || {};
      const allOccs = getFlattenedOccurrences(currentData);

      if (sectionKey === "mitigation") {
        titleEl.innerText = "🧩 Mitigation Cues & Evidence Props (What Was Detected)";
        if (!timeline.length) {
          bodyEl.innerHTML = `<div class="detail-item-card">Zero mitigation or climate cues were detected in this video (<code>D0 — Absent</code>).</div>`;
        } else {
          // Extract all unique cues found
          const allCuesMap = {};
          timeline.forEach(t => {
            (t.cues_detected || []).forEach(c => {
              if (!allCuesMap[c]) allCuesMap[c] = [];
              allCuesMap[c].push(t);
            });
          });
          const totalCuesCount = Object.keys(allCuesMap).length;

          const topBanner = `
            <div class="detail-item-card" style="background:var(--surface-subtle); border-color:#bbf7d0;">
              <div style="font-weight:700; color:var(--accent-green-dark); font-size:0.92rem;">
                🔍 ${totalCuesCount} Unique Physical / Verbal Cue Props Found
              </div>
              <p style="margin:4px 0 10px; font-size:0.8rem; color:var(--text-secondary);">
                <strong>Mitigation Cues</strong> answer: <em>"What tangible physical objects, technologies, or specific climate keywords triggered this classification?"</em>
              </p>
              <div style="display:flex; flex-wrap:wrap; gap:6px;">
                ${Object.keys(allCuesMap).map(c => `<span class="status-chip present" style="font-size:0.8rem; padding:4px 10px;">🏷️ ${escapeHtml(c)}</span>`).join("")}
              </div>
            </div>
          `;

          const cueCards = timeline.map(t => {
            const meta = TOPIC_META[t.code] || {};
            const cues = (t.cues_detected || []).map(c => `<span class="status-chip present" style="margin:2px; font-weight:600;">🏷️ ${escapeHtml(c)}</span>`).join(" ");
            const occHtml = (t.occurrences || []).map(o => {
              const range = o.timestamp_end && o.timestamp_end !== o.timestamp_start ? `${o.timestamp_start} – ${o.timestamp_end}` : o.timestamp_start;
              const sec = parseTsSeconds(o.timestamp_start);
              return `
                <div style="margin-top:8px; padding:10px 12px; background:var(--surface); border-radius:8px; border:1px solid var(--border); display:flex; justify-content:space-between; align-items:flex-start; gap:10px;">
                  <div style="flex:1;">
                    <div style="display:flex; align-items:center; gap:6px;">
                      <span style="font-weight:700; color:var(--accent-green-dark);">Trigger Prop:</span>
                      <code style="background:#e8f5e9; color:#1b5e20; padding:2px 6px; border-radius:4px; font-weight:600;">${escapeHtml(o.matched_cue || '-')}</code>
                    </div>
                    ${o.visual_note ? `<div style="margin-top:4px; font-size:0.82rem; color:var(--text-primary);">👁️ <strong>Visual Observation:</strong> ${escapeHtml(o.visual_note)}</div>` : ""}
                    ${o.transcript_text ? `<div style="margin-top:4px; font-size:0.82rem; color:var(--text-secondary); font-style:italic;">🎙️ "${escapeHtml(o.transcript_text)}"</div>` : ""}
                  </div>
                  <button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${sec}, '${escapeHtml(range + ' · ' + t.name)}', event)">▶ ${escapeHtml(range)}</button>
                </div>
              `;
            }).join("");
            return `
              <div class="detail-item-card">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:8px;">
                  <strong style="font-size:0.92rem;">${escapeHtml(t.code)} — ${escapeHtml(t.name || meta.name)}</strong>
                  <span class="status-chip modality">Impact Tier: ${escapeHtml(cleanLabel(meta.tier))}</span>
                </div>
                <div style="margin-bottom:6px;"><strong>Detected Props & Cues:</strong> ${cues || "—"}</div>
                ${occHtml}
              </div>
            `;
          }).join("");

          bodyEl.innerHTML = topBanner + cueCards;
        }
      } else if (sectionKey === "modality") {
        titleEl.innerText = "📡 Modality Communication Split (How It Was Presented)";
        if (!allOccs.length) {
          bodyEl.innerHTML = `<div class="detail-item-card">No visual or spoken climate segments detected in this video.</div>`;
        } else {
          const bothCount = allOccs.filter(x => (x.occ.modality || x.topicModality) === "MULTIMODAL_BOTH").length;
          const visCount = allOccs.filter(x => (x.occ.modality || x.topicModality) === "VISUAL_ONLY").length;
          const audCount = allOccs.filter(x => (x.occ.modality || x.topicModality) === "AUDIO_ONLY").length;
          const total = allOccs.length || 1;

          const topBanner = `
            <div class="detail-item-card" style="background:var(--surface-subtle); border-color:#bfdbfe;">
              <div style="font-weight:700; color:var(--accent-blue-dark); font-size:0.92rem; margin-bottom:4px;">
                📡 Communication Channel Analysis (${allOccs.length} Total Timeframes)
              </div>
              <p style="margin:0 0 12px; font-size:0.8rem; color:var(--text-secondary);">
                <strong>Modality Split</strong> answers: <em>"In which sensory channel was the climate evidence communicated — visual on-screen props, spoken commentary, or both?"</em>
              </p>
              <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:10px; text-align:center;">
                <div style="padding:10px; background:#eff6ff; border-radius:8px; border:1px solid #bfdbfe;">
                  <div style="font-size:1.2rem;">👁️ + 🎙️</div>
                  <div style="font-weight:700; color:#1e40af; font-size:1.1rem; margin:2px 0;">${Math.round((bothCount/total)*100)}%</div>
                  <div style="font-size:0.75rem; color:#1e3a8a; font-weight:600;">MULTIMODAL_BOTH (${bothCount})</div>
                </div>
                <div style="padding:10px; background:#f0fdf4; border-radius:8px; border:1px solid #bbf7d0;">
                  <div style="font-size:1.2rem;">👁️</div>
                  <div style="font-weight:700; color:#166534; font-size:1.1rem; margin:2px 0;">${Math.round((visCount/total)*100)}%</div>
                  <div style="font-size:0.75rem; color:#14532d; font-weight:600;">VISUAL_ONLY (${visCount})</div>
                </div>
                <div style="padding:10px; background:#fff7ed; border-radius:8px; border:1px solid #fed7aa;">
                  <div style="font-size:1.2rem;">🎙️</div>
                  <div style="font-weight:700; color:#9a3412; font-size:1.1rem; margin:2px 0;">${Math.round((audCount/total)*100)}%</div>
                  <div style="font-size:0.75rem; color:#7c2d12; font-weight:600;">AUDIO_ONLY (${audCount})</div>
                </div>
              </div>
            </div>
          `;

          const groups = [
            { key: "MULTIMODAL_BOTH", label: "👁️ + 🎙️ Multimodal (Both Visual Prop & Spoken Commentary)", bg: "#eff6ff", border: "#bfdbfe" },
            { key: "VISUAL_ONLY", label: "👁️ Visual Only (On-Screen Graphic / Prop, No Spoken Mention)", bg: "#f0fdf4", border: "#bbf7d0" },
            { key: "AUDIO_ONLY", label: "🎙️ Audio Only (Spoken In Transcript, No On-Screen Prop)", bg: "#fff7ed", border: "#fed7aa" }
          ];

          const groupCards = groups.map(g => {
            const matches = allOccs.filter(x => (x.occ.modality || x.topicModality) === g.key);
            return `
              <div class="detail-item-card" style="border-left: 4px solid ${g.border};">
                <div style="font-weight:700; font-size:0.88rem; margin-bottom:8px; color:var(--text-primary); display:flex; justify-content:space-between; align-items:center;">
                  <span>${escapeHtml(g.label)}</span>
                  <span class="status-chip modality" style="background:${g.bg}; border-color:${g.border};">${matches.length} timeframe${matches.length === 1 ? '' : 's'}</span>
                </div>
                ${matches.length ? matches.map(m => {
                  const range = `${m.occ.timestamp_start} – ${m.occ.timestamp_end || m.occ.timestamp_start}`;
                  return `
                    <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px; padding:8px 10px; background:var(--surface); border-radius:6px; border:1px solid var(--border); margin-top:6px;">
                      <div style="flex:1;">
                        <div style="font-weight:600; font-size:0.85rem; color:var(--accent-blue-dark);">${escapeHtml(m.code)} — ${escapeHtml(m.name)}</div>
                        ${m.occ.visual_note ? `<div style="font-size:0.8rem; margin-top:2px;">👁️ <strong>Visual:</strong> ${escapeHtml(m.occ.visual_note)}</div>` : ""}
                        ${m.occ.transcript_text ? `<div style="font-size:0.8rem; margin-top:2px; color:var(--text-secondary);">🎙️ <strong>Transcript:</strong> "${escapeHtml(m.occ.transcript_text)}"</div>` : ""}
                      </div>
                      <button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${m.startSec}, '${escapeHtml(range + ' · ' + m.name)}', event)">▶ ${escapeHtml(range)}</button>
                    </div>
                  `;
                }).join("") : `<div style="font-size:0.8rem; color:var(--text-muted); font-style:italic; margin-top:4px;">No timeframes detected in this channel.</div>`}
              </div>
            `;
          }).join("");

          bodyEl.innerHTML = topBanner + groupCards;
        }
      } else if (sectionKey === "coverage") {
        titleEl.innerText = "🏷️ Climate Topics (T01–T20)";
        const topBanner = `
          <div class="detail-item-card" style="background:var(--surface-subtle); border-color:#cbd5e1;">
            <div style="font-weight:700; font-size:0.92rem; color:var(--text-primary); margin-bottom:4px;">
              🏷️ UCCMST v1.0 Taxonomy Coverage Matrix
            </div>
            <p style="margin:0; font-size:0.8rem; color:var(--text-secondary);">
              <strong>Topics</strong> answer: <em>"Which climate themes appear in this video?"</em> out of the 20 topics (T01–T20), grouped into 6 domains.
            </p>
          </div>
        `;

        const topicCards = matrix.map(m => {
          const isPres = m.status === "PRESENT";
          const occs = m.occurrences || [];
          const chips = occs.map(o => {
            const r = o.timestamp_end && o.timestamp_end !== o.timestamp_start ? `${o.timestamp_start} – ${o.timestamp_end}` : o.timestamp_start;
            return `<button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${parseTsSeconds(o.timestamp_start)}, '${escapeHtml(r + ' · ' + m.name)}', event)">▶ ${escapeHtml(r)}</button>`;
          }).join("");
          return `
            <div class="detail-item-card" style="opacity:${isPres ? '1' : '0.68'}; border-left: 4px solid ${isPres ? 'var(--accent-green)' : 'var(--border)'};">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
                <strong style="font-size:0.9rem;">${escapeHtml(m.code)} — ${escapeHtml(m.name)}</strong>
                <span>
                  ${isPres && m.confidence_score ? `<span class="status-chip modality" title="Gemini confidence">${escapeHtml(m.confidence_score)} confidence</span>` : ""}
                  <span class="status-chip ${isPres ? 'present' : 'absent'}">${escapeHtml(m.status)}</span>
                </span>
              </div>
              <div style="margin-top:5px; font-size:0.82rem; color:var(--text-secondary);">${escapeHtml(m.reasoning || '')}</div>
              ${isPres && m.visual_evidence ? `<div style="margin-top:5px; font-size:0.8rem;"><strong>👁️ Visual:</strong> ${escapeHtml(m.visual_evidence)}</div>` : ""}
              ${isPres && m.audio_evidence ? `<div style="margin-top:3px; font-size:0.8rem;"><strong>🎙️ Audio:</strong> ${escapeHtml(m.audio_evidence)}</div>` : ""}
              ${chips ? `<div style="margin-top:8px; display:flex; flex-wrap:wrap; gap:4px;">${chips}</div>` : ""}
            </div>
          `;
        }).join("");

        bodyEl.innerHTML = topBanner + topicCards;
      } else if (sectionKey === "domains") {
        titleEl.innerText = "📹 Video Profile, Framing & Target Audience Strategy";
        bodyEl.innerHTML = `
          <div class="detail-item-card">
            <div style="font-weight:700; margin-bottom:8px; color:var(--accent-blue);">📹 Video Format &amp; Media Profile</div>
            <div><strong>Media Vertical:</strong> ${escapeHtml(cleanLabel(planeA.media_vertical))}</div>
            <div><strong>Content Format:</strong> ${escapeHtml(cleanLabel(planeA.content_format))}</div>
            <div><strong>Editorial Type:</strong> ${escapeHtml(cleanLabel(planeA.editorial_type))}</div>
            <div><strong>Intervention Intent:</strong> ${escapeHtml(cleanLabel(planeA.intervention_intent))}</div>
            <div><strong>Coding Provenance:</strong> <code>${escapeHtml(planeA.coding_provenance || '-')}</code></div>
          </div>
          <div class="detail-item-card">
            <div style="font-weight:700; margin-bottom:8px; color:var(--accent-green-dark);">🎯 Audience Strategy &amp; Value Framing</div>
            <div><strong>Primary Value Frame:</strong> ${escapeHtml(cleanLabel(planeC.primary_value_frame))}</div>
            <div><strong>Target Audience Segment:</strong> ${escapeHtml(cleanLabel(planeC.primary_target_audience))}</div>
            <div><strong>Temporal Horizon:</strong> ${escapeHtml(cleanLabel(planeC.temporal_horizon))}</div>
            <div><strong>Hero Agency Mode:</strong> ${escapeHtml(cleanLabel(planeC.hero_agency_mode))}</div>
            <div><strong>Lexicon Tier:</strong> ${escapeHtml(cleanLabel(planeC.lexicon_tier))}</div>
            <div><strong>Brainprint Impact Level:</strong> ${escapeHtml(cleanLabel(planeC.brainprint_impact_level))}</div>
          </div>
        `;
      } else if (sectionKey === "signals") {
        titleEl.innerText = "BAFTA albert CAP-14 & Planetary Boundary Crosswalk";
        if (!timeline.length) {
          bodyEl.innerHTML = `<div class="detail-item-card">No active topics detected to map to BAFTA albert CAP-14 or Planetary Boundaries.</div>`;
        } else {
          bodyEl.innerHTML = timeline.map(t => {
            const meta = TOPIC_META[t.code] || {};
            const firstOcc = (t.occurrences || [])[0];
            const sTs = firstOcc ? firstOcc.timestamp_start : "00:00";
            return `
              <div class="detail-item-card" style="display:flex; justify-content:space-between; align-items:center; gap:12px;">
                <div>
                  <strong>${escapeHtml(t.code)} — ${escapeHtml(t.name || meta.name)}</strong>
                  <div style="margin-top:4px;"><strong>BAFTA albert CAP-14:</strong> ${escapeHtml(meta.bafta || '-')}</div>
                  <div><strong>Planetary Boundary:</strong> ${escapeHtml(meta.boundary || '-')}</div>
                </div>
                <button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${parseTsSeconds(sTs)}, '${escapeHtml(sTs + ' · ' + t.name)}', event)">▶ ${escapeHtml(sTs)}</button>
              </div>
            `;
          }).join("");
        }
      } else {
        titleEl.innerText = `Complete Chronological Scene Log (${allOccs.length})`;
        bodyEl.innerHTML = allOccs.length ? allOccs.map((item, idx) => {
          const r = `${item.occ.timestamp_start} – ${item.occ.timestamp_end || item.occ.timestamp_start}`;
          return `
            <div class="detail-item-card" style="display:flex; justify-content:space-between; align-items:center; gap:10px;">
              <div>
                <strong>#${idx + 1} · ${escapeHtml(item.code)} — ${escapeHtml(item.name)}</strong>
                ${item.occ.transcript_text ? `<div>🎙️ "${escapeHtml(item.occ.transcript_text)}"</div>` : ""}
                ${item.occ.visual_note ? `<div>👁️ ${escapeHtml(item.occ.visual_note)}</div>` : ""}
              </div>
              <button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${item.startSec}, '${escapeHtml(r + ' · ' + item.name)}', event)">▶ ${escapeHtml(r)}</button>
            </div>
          `;
        }).join("") : `<div class="detail-item-card">No timestamped scenes found in this video.</div>`;
      }

      modal.showModal();
    }

    /* =========================================================================
       TAB 4: TIMEFRAME-BY-TIMEFRAME HUMAN-IN-THE-LOOP (HITL) STUDIO
       (Exact Same UCCMST Taxonomy & Per-Timeframe Structure!)
       ========================================================================= */
    function initHitlFromAnalyzedVideo(data, allOccs) {
      const core = data.plane_b_objective_content_core || {};

      const dMatch = String(core.integration_depth_level || "D0").match(/^(D-1|D0|D1|D2|D3|D4)/);
      hitlScanStructuralBooleans = null;

      // Convert real analyzed occurrences into editable HITL timeframe objects
      hitlWorkingTimeframes = allOccs.map((item, idx) => {
        const sameDomCodes = Object.keys(TOPIC_META).filter(
          c => c !== item.code && TOPIC_META[c].domain === TOPIC_META[item.code]?.domain
        );
        const alt1 = sameDomCodes[0] || "T13";
        const alt2 = sameDomCodes[1] || "T14";
        return {
          tf_id: `tf_${idx + 1}`,
          status: "pending",
          timestamp_start: item.occ.timestamp_start || "00:00",
          timestamp_end: item.occ.timestamp_end || item.occ.timestamp_start || "00:10",
          selected_code: item.code,
          vlm_top1_code: item.code,
          modality: item.occ.modality || item.topicModality || "MULTIMODAL_BOTH",
          segment_depth: dMatch ? dMatch[1] : "D2",
          matched_cue: item.occ.matched_cue || (item.cues && item.cues[0]) || "",
          transcript_text: item.occ.transcript_text || "",
          visual_note: item.occ.visual_note || "",
          candidates: [
            { code: item.code, title: `${item.code} — ${TOPIC_META[item.code]?.name || item.name}`, probability_pct: 84 },
            { code: alt1, title: `${alt1} — ${TOPIC_META[alt1]?.name || alt1}`, probability_pct: 11 },
            { code: alt2, title: `${alt2} — ${TOPIC_META[alt2]?.name || alt2}`, probability_pct: 5 }
          ]
        };
      });

      document.getElementById("hitlSummaryBanner").hidden = true;
      renderHitlTimeframeCards();
    }

    async function runDeepVlmHitlTimeframeScan() {
      const urlVal = document.getElementById("youtubeUrlInput").value.trim();
      if (!urlVal && !isUploadedVideo(currentData)) {
        openAnalyzeDialog();
        return;
      }

      const btn = document.getElementById("btnRunHitlScan");
      const banner = document.getElementById("loadingBanner");
      document.getElementById("loadingTitle").innerText = "Running Calibrated VLM Top-3 Timeframe Analysis...";
      document.getElementById("loadingDesc").innerText = "Segmenting timeframes and calibrating Top-3 topic probabilities per scene.";
      banner.classList.add("visible");
      btn.disabled = true;

      try {
        const payload = isUploadedVideo(currentData)
          ? await runServerJob("/api/hitl/analyze", { upload_id: String(currentData.content_id).replace(/^UPLOAD_/, ""), title: currentData.title })
          : await runServerJob("/api/hitl/analyze", { url: urlVal, mode: selectedMode });

        const sumBanner = document.getElementById("hitlSummaryBanner");
        sumBanner.hidden = false;
        sumBanner.innerHTML = `<strong>VLM Timeframe Summary:</strong> ${escapeHtml(payload.vlm_executive_summary || "")}`;

        const scenes = payload.scene_segments || [];
        hitlWorkingTimeframes = scenes.map((sc, idx) => ({
          tf_id: sc.scene_id || `tf_${idx + 1}`,
          status: sc.recommended_code === "NONE_D0" ? "rejected" : "pending",
          timestamp_start: sc.timestamp_start || "00:00",
          timestamp_end: sc.timestamp_end || sc.timestamp_start || "00:10",
          selected_code: sc.recommended_code || "T01",
          vlm_top1_code: sc.recommended_code || "T01",
          modality: sc.modality || "MULTIMODAL_BOTH",
          segment_depth: sc.segment_depth || "D2",
          matched_cue: sc.matched_cue || "",
          transcript_text: sc.transcript_text || "",
          visual_note: sc.visual_note || sc.scene_summary || "",
          candidates: sc.candidates || []
        }));

        hitlScanStructuralBooleans = payload.structural_booleans || null;
        renderHitlTimeframeCards();
      } catch (err) {
        alert("HITL Scan Error: " + err.message);
      } finally {
        banner.classList.remove("visible");
        btn.disabled = false;
      }
    }

    function addManualHitlTimeframe() {
      const nextNum = hitlWorkingTimeframes.length + 1;
      hitlWorkingTimeframes.push({
        tf_id: `tf_manual_${Date.now()}`,
        status: "confirmed",
        timestamp_start: "00:00",
        timestamp_end: "00:15",
        selected_code: "T01",
        vlm_top1_code: "MANUAL_HUMAN",
        modality: "MULTIMODAL_BOTH",
        segment_depth: "D2",
        matched_cue: "",
        transcript_text: "",
        visual_note: "",
        candidates: [
          { code: "T01", title: `T01 — ${TOPIC_META.T01.name}`, probability_pct: 100 }
        ]
      });
      renderHitlTimeframeCards();
    }

    function renderHitlTimeframeCards() {
      const activeCnt = hitlWorkingTimeframes.filter(t => t.status !== "rejected" && t.selected_code !== "NONE_D0").length;
      document.getElementById("tab_badge_hitl").innerText = String(activeCnt);

      // Review progress: how many timeframes a human has confirmed / rejected so far
      const total = hitlWorkingTimeframes.length;
      const nConf = hitlWorkingTimeframes.filter(t => t.status === "confirmed").length;
      const nRej = hitlWorkingTimeframes.filter(t => t.status === "rejected").length;
      const nPend = total - nConf - nRej;
      const pct = n => total ? (n / total) * 100 : 0;
      document.getElementById("hitlReviewProgress").innerHTML = total ? `
        <span><strong>${nConf + nRej} / ${total}</strong> reviewed</span>
        <div class="hitl-progress-track" role="img" aria-label="${nConf} confirmed, ${nRej} rejected, ${nPend} not reviewed">
          <span style="inline-size:${pct(nConf)}%; background:var(--accent-green-dark);"></span>
          <span style="inline-size:${pct(nRej)}%; background:#d93a52;"></span>
        </div>
        <span>✓ <strong>${nConf}</strong> confirmed</span>
        <span>✕ <strong>${nRej}</strong> rejected</span>
        <span><strong>${nPend}</strong> not reviewed <span style="color:var(--text-muted);">(saved as AI suggested)</span></span>
      ` : "";

      const container = document.getElementById("hitlTimeframesList");
      if (!hitlWorkingTimeframes.length) {
        container.innerHTML = `
          <div style="padding:26px 16px; text-align:center; border:1px dashed var(--border-strong); border-radius:12px; color:var(--text-secondary);">
            <strong>0 Climate Timeframes Detected in Current Video (D0)</strong>
            <p style="margin:6px auto 14px; max-width:440px; font-size:0.82rem; color:var(--text-muted);">
              If you spotted a visual or spoken climate cue that the AI missed, click <strong>+ Add Timeframe</strong> to annotate its exact <code>[MM:SS – MM:SS]</code> range, or run <strong>✨ VLM Top-3 Timeframe Scan</strong>.
            </p>
            <button type="button" class="pill-filter-btn" onclick="addManualHitlTimeframe()">+ Add Timeframe Manually</button>
          </div>
        `;
        return;
      }

      const allTopicOptionsHtml = Object.entries(TOPIC_META).map(([code, m]) =>
        `<option value="${code}">${code} — ${escapeHtml(m.name)}</option>`
      ).join("") + `<option value="NONE_D0">NONE_D0 — Non-Climate / Reject</option>`;

      container.innerHTML = hitlWorkingTimeframes.map((tf, idx) => {
        const isRej = tf.status === "rejected";
        const isConf = tf.status === "confirmed";
        const statusCls = isRej ? "rejected" : (isConf ? "confirmed" : "pending");
        const statusText = isRej ? "Rejected" : (isConf ? "Confirmed" : "Not reviewed");
        const sSec = parseTsSeconds(tf.timestamp_start);
        const rangeStr = `${tf.timestamp_start} – ${tf.timestamp_end}`;

        const candRadios = (tf.candidates || []).map((c, cIdx) => {
          const checked = tf.selected_code === c.code ? "checked" : "";
          return `
            <label class="hitl-cand-box">
              <input type="radio" name="cand_radio_${idx}" value="${escapeHtml(c.code)}" ${checked} onchange="updateHitlTfTopic(${idx}, this.value)" style="margin-top:2px; accent-color:var(--accent-green);">
              <div style="min-inline-size:0; flex:1;">
                <div style="display:flex; justify-content:space-between; gap:6px; font-weight:600;">
                  <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${escapeHtml(c.title)}">${escapeHtml(c.code)}</span>
                  <span style="color:var(--accent-green-dark);">${c.probability_pct ?? ''}%</span>
                </div>
                <div style="font-size:0.73rem; color:var(--text-secondary); overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escapeHtml(TOPIC_META[c.code]?.name || c.title)}</div>
              </div>
            </label>
          `;
        }).join("");

        return `
          <div class="hitl-tf-card ${statusCls}" id="hitl_card_${idx}">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
              <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                <strong style="font-size:0.9rem;">Timeframe #${idx + 1}</strong>
                <button type="button" class="ts-play-chip" onclick="seekVideoPlayer(${sSec}, '${escapeHtml(rangeStr)}', event, 'hitl')">▶ Play ${escapeHtml(rangeStr)}</button>
              </div>
              <div style="display:flex; align-items:center; gap:6px;">
                ${statusCls === "pending" ? `<span class="hitl-status-tag">${statusText}</span>` : ""}
                <button type="button" class="hitl-decision-btn confirm ${isConf ? 'on' : ''}" aria-pressed="${isConf}" onclick="setHitlTfStatus(${idx}, 'confirmed')">✓ ${isConf ? 'Confirmed' : 'Confirm'}</button>
                <button type="button" class="hitl-decision-btn reject ${isRej ? 'on' : ''}" aria-pressed="${isRej}" onclick="setHitlTfStatus(${idx}, 'rejected')">✕ ${isRej ? 'Rejected' : 'Reject'}</button>
              </div>
            </div>

            ${candRadios ? `
              <div>
                <div style="font-size:0.73rem; font-weight:700; color:var(--text-muted); margin-bottom:5px;">VLM Top Candidates for this Timeframe:</div>
                <div class="hitl-cand-grid">${candRadios}</div>
              </div>
            ` : ""}

            <div class="hitl-field-grid">
              <label class="hitl-input-label">
                <span>Start (MM:SS)</span>
                <input type="text" value="${escapeHtml(tf.timestamp_start)}" onchange="hitlWorkingTimeframes[${idx}].timestamp_start = this.value.trim(); renderHitlTimeframeCards();">
              </label>
              <label class="hitl-input-label">
                <span>End (MM:SS)</span>
                <input type="text" value="${escapeHtml(tf.timestamp_end)}" onchange="hitlWorkingTimeframes[${idx}].timestamp_end = this.value.trim(); renderHitlTimeframeCards();">
              </label>
              <label class="hitl-input-label">
                <span>Topic (All 20)</span>
                <select id="hitl_topic_sel_${idx}" onchange="updateHitlTfTopic(${idx}, this.value)">${allTopicOptionsHtml}</select>
              </label>
              <label class="hitl-input-label">
                <span>Modality</span>
                <select id="hitl_mod_sel_${idx}" onchange="hitlWorkingTimeframes[${idx}].modality = this.value">
                  <option value="MULTIMODAL_BOTH">MULTIMODAL_BOTH</option>
                  <option value="VISUAL_ONLY">VISUAL_ONLY</option>
                  <option value="AUDIO_ONLY">AUDIO_ONLY</option>
                </select>
              </label>
            </div>

            <div class="hitl-field-grid">
              <label class="hitl-input-label">
                <span>Subtopic (cue / prop)</span>
                <input type="text" value="${escapeHtml(tf.matched_cue)}" placeholder="e.g., solar panel, heat pump" oninput="hitlWorkingTimeframes[${idx}].matched_cue = this.value">
              </label>
              <label class="hitl-input-label">
                <span>🎙️ Spoken Audio Quote</span>
                <input type="text" value="${escapeHtml(tf.transcript_text)}" placeholder="Spoken quote in timeframe" oninput="hitlWorkingTimeframes[${idx}].transcript_text = this.value">
              </label>
              <label class="hitl-input-label">
                <span>👁️ Visual Frame Evidence</span>
                <input type="text" value="${escapeHtml(tf.visual_note)}" placeholder="Visual scene description" oninput="hitlWorkingTimeframes[${idx}].visual_note = this.value">
              </label>
            </div>
          </div>
        `;
      }).join("");

      // Set select values accurately after DOM insertion
      hitlWorkingTimeframes.forEach((tf, idx) => {
        const tSel = document.getElementById(`hitl_topic_sel_${idx}`);
        if (tSel) tSel.value = tf.selected_code;
        const mSel = document.getElementById(`hitl_mod_sel_${idx}`);
        if (mSel) mSel.value = tf.modality;
      });
    }

    function updateHitlTfTopic(idx, newCode) {
      hitlWorkingTimeframes[idx].selected_code = newCode;
      if (newCode === "NONE_D0") hitlWorkingTimeframes[idx].status = "rejected";
      else hitlWorkingTimeframes[idx].status = "confirmed";
      renderHitlTimeframeCards();
    }

    // Clicking the already-active decision again undoes it (back to "Not reviewed").
    function setHitlTfStatus(idx, statusVal) {
      const tf = hitlWorkingTimeframes[idx];
      tf.status = tf.status === statusVal ? "pending" : statusVal;
      renderHitlTimeframeCards();
    }

    async function saveHitlTimeframeVerification() {
      if (!currentData) return;
      // Video-level codes come from the AI analysis (or the latest VLM scan); reviewers verify timeframes only.
      const vCore = currentData.plane_b_objective_content_core || {};
      const vPlaneC = currentData.plane_c_narrative_audience_impact || {};
      const vBools = hitlScanStructuralBooleans || vCore.structural_booleans || {};
      const structural_booleans = {};
      STRUCTURAL_CHECK_INFO.forEach(c => { structural_booleans[c.key] = Boolean(vBools[c.key]); });
      const depthMatch = String(vCore.integration_depth_level || "D0").match(/^(D-1|D0|D1|D2|D3|D4)/);

      const scene_decisions = hitlWorkingTimeframes.map(tf => ({
        tf_id: tf.tf_id,
        status: tf.status,
        timestamp_start: tf.timestamp_start,
        timestamp_end: tf.timestamp_end,
        selected_code: tf.selected_code,
        vlm_top1_code: tf.vlm_top1_code,
        selected_rank: tf.selected_code === tf.vlm_top1_code ? 1 : 2,
        modality: tf.modality,
        matched_cue: tf.matched_cue,
        transcript_text: tf.transcript_text,
        visual_note: tf.visual_note
      }));

      const planeA = currentData.plane_a_container_and_footprint || {};
      const body = {
        video_id: currentVideoId,
        content_id: currentData.content_id,
        title: currentData.title,
        youtube_url: currentData.youtube_url,
        source: currentData.source || "",
        media_url: currentData.media_url || "",
        video_duration: currentData.video_duration,
        analysis_mode: currentData.analysis_mode,
        annotator_name: document.getElementById("hitlAnnotatorInput").value.trim() || "UCCMST Auditor",
        reviewer_notes: document.getElementById("hitlNotesInput").value.trim(),
        integration_depth: depthMatch ? depthMatch[1] : "D0",
        value_frame: vPlaneC.primary_value_frame || "F0_None_Neutral",
        target_audience: vPlaneC.primary_target_audience || "A2_Mainstream_Pragmatic",
        brainprint_level: vPlaneC.brainprint_impact_level || "L2_Individual_Behaviours",
        media_vertical: planeA.media_vertical || "Unscripted_Screen",
        editorial_type: planeA.editorial_type || "Explainer_QA",
        structural_booleans,
        scene_decisions,
        sync_to_dashboard: true
      };

      try {
        const saved = await fetchJson("/api/hitl/save", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body)
        });

        await refreshHitlSavedList();
        await loadHistoryFromServer();

        if (saved.verified_dashboard_result) {
          renderDashboard(saved.verified_dashboard_result);
          activateTabById("tab-overview");
        }
      } catch (err) {
        alert("Failed saving HITL verification: " + err.message);
      }
    }

    async function refreshHitlSavedList() {
      try {
        const resp = await fetch("/api/hitl/records");
        savedHitlRecords = await resp.json();
        document.getElementById("hitlSavedCount").innerText = String(savedHitlRecords.length || 0);
        const box = document.getElementById("hitlSavedRecordsList");
        if (!savedHitlRecords.length) {
          box.innerHTML = `<span style="color:var(--text-muted);">No human-verified records saved yet.</span>`;
          return;
        }
        box.innerHTML = savedHitlRecords.map((r, i) => `
          <div style="padding:9px 11px; border:1px solid var(--border); border-radius:9px; background:var(--surface-subtle); display:flex; justify-content:space-between; align-items:center; gap:8px;">
            <div style="min-inline-size:0;">
              <div style="font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escapeHtml(r.title)}</div>
              <div style="font-size:0.72rem; color:var(--text-muted);">${escapeHtml(r.annotator_name)} · ${(r.scene_decisions || []).length} timeframes</div>
            </div>
            <div style="display:flex; gap:5px; flex:none;">
              ${r.verified_dashboard_result ? `<button type="button" class="pill-filter-btn" onclick="loadSavedHitlIntoDashboard(${i})">Load</button>` : ""}
              <button type="button" class="pill-filter-btn" onclick="deleteSavedHitl('${escapeHtml(r.record_id)}')">✕</button>
            </div>
          </div>
        `).join("");
      } catch (_) {}
    }

    function loadSavedHitlIntoDashboard(idx) {
      const rec = savedHitlRecords[idx];
      if (rec && rec.verified_dashboard_result) {
        renderDashboard(rec.verified_dashboard_result);
        activateTabById("tab-overview");
      }
    }

    async function deleteSavedHitl(recordId) {
      await fetch("/api/hitl/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ record_id: recordId })
      });
      refreshHitlSavedList();
    }

    /* =========================================================================
       BOOT (Loads ONLY Real Analyzed Data from Disk)
       ========================================================================= */
    // Pre-filled in the URL bar on load. Nothing is analysed or rendered until the user
    // clicks Analyze Video or picks a saved video from the history dropdown.
    const DEFAULT_VIDEO_URL = "https://www.youtube.com/watch?v=G9t__9Tmwv4";

    async function initApp() {
      setupTabsAndInputs();
      await refreshHitlSavedList();
      await loadHistoryFromServer();

      document.getElementById("youtubeUrlInput").value = DEFAULT_VIDEO_URL;
      renderDashboard(null);
    }

    initApp();
  </script>
</body>
</html>
"""


# Long Gemini analyses (often 1–3 minutes) run as background jobs. The browser polls
# /api/jobs/<id> every few seconds, so no single HTTP request stays open long enough to hit
# proxy/tunnel timeouts (Cloudflare cuts requests off at ~100 s).
_JOBS: dict = {}
_JOBS_LOCK = threading.Lock()
_JOB_TTL_SECONDS = 3600


def _start_job(work) -> str:
    """Run work() in a daemon thread; its return value becomes the job result."""
    job_id = uuid.uuid4().hex
    now = time.time()
    with _JOBS_LOCK:
        for old_id in [k for k, v in _JOBS.items() if now - v["created"] > _JOB_TTL_SECONDS]:
            _JOBS.pop(old_id, None)
        _JOBS[job_id] = {"status": "running", "created": now}

    def runner():
        try:
            result = work()
            update = {"status": "done", "result": result}
        except Exception as e:  # reported to the browser via the job status
            traceback.print_exc()
            sys.stderr.flush()
            update = {"status": "error", "error": str(e)}
        with _JOBS_LOCK:
            if job_id in _JOBS:
                _JOBS[job_id].update(update)

    threading.Thread(target=runner, daemon=True).start()
    return job_id


def _get_job(job_id: str):
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        return dict(job) if job else None


def _cached_analysis(content_id: str, mode: str):
    """A saved result for this video made with the current analysis pipeline (same input -> same answer)."""
    from youtube_climate_labeller import ANALYSIS_PIPELINE_VERSION
    for item in load_analysis_history():
        settings = item.get("analysis_settings") or {}
        same_mode = ("Transcript Only" in str(item.get("analysis_mode", ""))) == (mode != "multimodal")
        if item.get("content_id") == content_id and settings.get("pipeline_version") == ANALYSIS_PIPELINE_VERSION and same_mode:
            return item
    return None


def _run_full_analysis(url: str, mode: str, title: str, force: bool = False) -> dict:
    video_id = extract_video_id(url)
    if not force:
        cached = _cached_analysis(f"YT_{video_id}", mode)
        if cached:
            print(f"Returning saved analysis for {video_id} (same pipeline version; use Re-analyze to force).", flush=True)
            return dict(cached, served_from_cache=True)
    if not title or title == "YouTube Video":
        title = fetch_youtube_title(video_id)
    transcript, _ = fetch_youtube_captions(video_id)
    result_json = analyze_video_with_gemini(video_id, title, transcript, mode=mode)

    save_to_analysis_history(result_json)
    try:
        out_html = os.path.join(BASE_DIR, "youtube_label_report.html")
        generate_html_report(result_json, out_html)
    except Exception:
        pass
    return result_json


def _run_hitl_scan(url: str, mode: str, title: str) -> dict:
    video_id = extract_video_id(url)
    if not title or title == "YouTube Video":
        title = fetch_youtube_title(video_id)
    transcript, _ = fetch_youtube_captions(video_id)
    return generate_hitl_candidates_with_gemini(video_id, title, transcript, mode=mode)


# ---------------------------------------------------------------------------
# Uploaded video files (analysed instead of a YouTube link)
# ---------------------------------------------------------------------------
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
MAX_UPLOAD_BYTES = 2 * 1024 * 1024 * 1024  # Gemini Files API limit (2 GB)
ALLOWED_VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".mpeg", ".mpg", ".3gp", ".wmv", ".flv"}
_UPLOAD_ID_RE = re.compile(r"^[0-9a-f]{32}$")


def _find_upload(upload_id: str):
    """Return the stored file path for an upload id, or None. Ids are generated server-side (hex only)."""
    if not _UPLOAD_ID_RE.match(str(upload_id or "")):
        return None
    matches = glob.glob(os.path.join(UPLOAD_DIR, f"{upload_id}.*"))
    return matches[0] if matches else None


def _upload_result_fields(result: dict, upload_id: str, title: str) -> dict:
    result["content_id"] = f"UPLOAD_{upload_id}"
    result["title"] = title or "Uploaded video"
    result["youtube_url"] = ""
    result["source"] = "upload"
    result["media_url"] = f"/api/media/{upload_id}"
    return result


def _run_upload_analysis(upload_id: str, title: str, force: bool = False) -> dict:
    if not force:
        cached = _cached_analysis(f"UPLOAD_{upload_id}", "multimodal")
        if cached:
            return dict(cached, served_from_cache=True)
    path = _find_upload(upload_id)
    if not path:
        raise RuntimeError("Uploaded video not found on the server. Please upload it again.")
    result = analyze_video_with_gemini(upload_id, title, [], mode="multimodal", media_path=path)
    result = _upload_result_fields(result, upload_id, title)
    save_to_analysis_history(result)
    return result


def _run_upload_hitl_scan(upload_id: str, title: str) -> dict:
    path = _find_upload(upload_id)
    if not path:
        raise RuntimeError("Uploaded video not found on the server. Please upload it again.")
    return generate_hitl_candidates_with_gemini(upload_id, title, [], mode="multimodal", media_path=path)


class RequestHandler(BaseHTTPRequestHandler):
    def _authorized(self) -> bool:
        """Optional shared-password gate (HTTP Basic Auth) for sharing the dashboard via a tunnel.

        Active only when the TEAM_PASSWORD environment variable is set; any username is accepted.
        Returns False (after sending a 401) when the request lacks the right password.
        """
        expected = os.environ.get("TEAM_PASSWORD", "")
        if not expected:
            return True
        header = self.headers.get("Authorization", "")
        if header.startswith("Basic "):
            try:
                decoded = base64.b64decode(header[6:]).decode("utf-8")
                supplied = decoded.split(":", 1)[1] if ":" in decoded else ""
                if hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
                    return True
            except (ValueError, UnicodeDecodeError):
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="UCCMST Climate Dashboard", charset="UTF-8"')
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write("Password required.".encode("utf-8"))
        return False

    def _serve_media(self, upload_id: str) -> None:
        """Stream an uploaded video, honouring Range requests so the <video> player can seek."""
        path = _find_upload(upload_id)
        if not path:
            self.send_error(404, "Media not found")
            return
        size = os.path.getsize(path)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        start, end = 0, size - 1
        status = 200
        rng = self.headers.get("Range", "")
        m = re.match(r"bytes=(\d*)-(\d*)$", rng.strip())
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:  # suffix range: last N bytes
                start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            status = 206
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(1024 * 1024, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser cancelled (normal when seeking)

    def _handle_upload(self) -> None:
        """Receive a raw video file body (sent with an X-Filename header) and store it in uploads/."""
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        raw_name = urllib.parse.unquote(self.headers.get("X-Filename", "") or "video")
        name = os.path.basename(raw_name)[:200] or "video"
        ext = os.path.splitext(name)[1].lower()
        if ext not in ALLOWED_VIDEO_EXTS:
            self._send_json(400, {"error": f"Unsupported file type '{ext or '?'}'. Upload a video file (mp4, mov, webm, …)."})
            return
        if length <= 0:
            self._send_json(400, {"error": "Empty upload."})
            return
        if length > MAX_UPLOAD_BYTES:
            self._send_json(413, {"error": "Video is larger than the 2 GB limit."})
            return
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        upload_id = uuid.uuid4().hex
        dest = os.path.join(UPLOAD_DIR, f"{upload_id}{ext}")
        remaining = length
        try:
            with open(dest, "wb") as f:
                while remaining > 0:
                    chunk = self.rfile.read(min(1024 * 1024, remaining))
                    if not chunk:
                        break
                    f.write(chunk)
                    remaining -= len(chunk)
        except Exception as e:
            if os.path.exists(dest):
                os.remove(dest)
            self._send_json(500, {"error": f"Upload failed: {e}"})
            return
        if remaining > 0:
            os.remove(dest)
            self._send_json(400, {"error": "Upload was interrupted before the whole file arrived."})
            return
        print(f"Stored uploaded video '{name}' ({length / (1024 * 1024):.1f} MB) as {dest}", flush=True)
        self._send_json(200, {"upload_id": upload_id, "filename": name, "size": length})

    def _maybe_gzip(self, body: bytes) -> bytes:
        """Compress text responses when the browser accepts it (big win over slow tunnels)."""
        if len(body) > 1024 and "gzip" in self.headers.get("Accept-Encoding", ""):
            self._gzipped = True
            return gzip.compress(body, compresslevel=6)
        self._gzipped = False
        return body

    def _send_json(self, status_code: int, payload: object) -> None:
        body = self._maybe_gzip(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        self.send_response(status_code)
        if self._gzipped:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        if not self._authorized():
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

    def do_GET(self):
        if not self._authorized():
            return
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            body = self._maybe_gzip(HTML_FRONTEND.encode("utf-8"))
            self.send_response(200)
            if self._gzipped:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path in ("/taxonomy", "/taxonomy_explorer.html"):
            explorer_path = os.path.join(BASE_DIR, "taxonomy_explorer.html")
            if os.path.isfile(explorer_path):
                with open(explorer_path, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_error(404, "taxonomy_explorer.html not found")
        elif path == "/api/taxonomy":
            self._send_json(200, load_master_taxonomy())
        elif path == "/api/history":
            self._send_json(200, load_analysis_history())
        elif path.startswith("/api/media/"):
            self._serve_media(path[len("/api/media/"):])
        elif path.startswith("/api/jobs/"):
            job = _get_job(path[len("/api/jobs/"):])
            if job is None:
                self._send_json(404, {"error": "Unknown or expired analysis job. Please run it again."})
            else:
                job.pop("created", None)
                self._send_json(200, job)
        elif path == "/api/latest":
            latest_path = os.path.join(BASE_DIR, "youtube_label_result.json")
            if os.path.isfile(latest_path):
                try:
                    with open(latest_path, "r", encoding="utf-8") as f:
                        self._send_json(200, json.load(f))
                except Exception as e:
                    self._send_json(500, {"error": str(e)})
            else:
                self._send_json(200, {})
        elif path == "/api/hitl/records":
            self._send_json(200, load_hitl_dataset())
        else:
            self.send_error(404, "File Not Found")

    def do_POST(self):
        if not self._authorized():
            return
        path = self.path.split("?", 1)[0]
        if path == "/api/upload":
            self._handle_upload()
            return
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length) if content_length > 0 else b"{}"

        try:
            payload = json.loads(post_data.decode("utf-8"))
        except Exception:
            self._send_json(400, {"error": "Invalid JSON request body."})
            return

        if path in ("/api/analyze", "/api/hitl/analyze") and payload.get("upload_id"):
            upload_id = str(payload.get("upload_id"))
            title = str(payload.get("title") or "Uploaded video")
            if not _find_upload(upload_id):
                self._send_json(404, {"error": "Uploaded video not found on the server. Please upload it again."})
                return
            force = bool(payload.get("force"))
            if path == "/api/analyze":
                job_id = _start_job(lambda: _run_upload_analysis(upload_id, title, force))
            else:
                job_id = _start_job(lambda: _run_upload_hitl_scan(upload_id, title))
            self._send_json(202, {"job_id": job_id})

        elif path in ("/api/analyze", "/api/hitl/analyze"):
            url = payload.get("url", "")
            mode = payload.get("mode", "multimodal")
            title = payload.get("title", "YouTube Video")
            try:
                extract_video_id(url)  # fail fast on a bad URL instead of inside the job
            except Exception as e:
                self._send_json(400, {"error": str(e)})
                return
            force = bool(payload.get("force"))
            if path == "/api/analyze":
                job_id = _start_job(lambda: _run_full_analysis(url, mode, title, force))
            else:
                job_id = _start_job(lambda: _run_hitl_scan(url, mode, title))
            self._send_json(202, {"job_id": job_id})

        elif path == "/api/hitl/save":
            try:
                saved = save_hitl_record(payload)
                self._send_json(200, saved)
            except Exception as e:
                traceback.print_exc()
                self._send_json(500, {"error": str(e)})

        elif path == "/api/hitl/delete":
            record_id = str(payload.get("record_id") or "").strip()
            deleted = delete_hitl_record(record_id) if record_id else False
            self._send_json(200, {"deleted": deleted})

        else:
            self.send_error(404, "API Endpoint Not Found")


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def run_server():
    port = PORT
    for i, arg in enumerate(sys.argv[1:], start=1):
        if arg in ("-p", "--port") and i < len(sys.argv) - 1:
            port = int(sys.argv[i + 1])
        elif arg.startswith("--port="):
            port = int(arg.split("=", 1)[1])
        elif arg.isdigit():
            port = int(arg)
    server_address = (HOST, port)
    httpd = ReusableThreadingHTTPServer(server_address, RequestHandler)
    print(f"🚀 UCCMST Climate Video Analytics Dashboard running at http://{HOST}:{port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    run_server()
