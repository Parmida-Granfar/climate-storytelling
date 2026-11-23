#!/usr/bin/env python3
"""
YouTube Climate Labeller Web App (Port 8088)
---------------------------------------------
Interactive browser UI combining:
  1. Embedded YouTube Player with instant click-to-seek timestamp playback
  2. Detected Topics & Frequency Table (click any topic row to expand & filter its timestamps)
  3. Chronological Timestamped Appearance Cards with direct YouTube jump-links (&t=Xs)
  4. Full 20-Topic Multimodal Contextual Search Matrix (T01-T20) with click-to-expand timestamps
"""

import sys
import os
import json
import urllib.parse
import traceback
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from youtube_climate_labeller import (
    BASE_DIR,
    extract_video_id,
    fetch_youtube_captions,
    fetch_youtube_title,
    analyze_video_with_gemini,
    generate_html_report,
)

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8088"))

HTML_FRONTEND = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Gemini Multimodal YouTube Climate Search (UCCMST v1.0)</title>
    <style>
        :root {
            --bg-color: #0f172a;
            --card-bg: #1e293b;
            --card-hover: #26354d;
            --border-color: #334155;
            --accent-green: #4ade80;
            --accent-blue: #38bdf8;
            --accent-red: #ef4444;
            --accent-yellow: #facc15;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
        }
        * { box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            background: var(--bg-color);
            color: var(--text-main);
            margin: 0;
            padding: 24px;
        }
        .container {
            max-width: 1180px;
            margin: 0 auto;
        }
        header {
            margin-bottom: 24px;
            text-align: center;
        }
        h1 {
            color: var(--accent-green);
            margin: 0 0 8px 0;
            font-size: 2.1rem;
        }
        p.subtitle {
            color: var(--text-muted);
            margin: 0;
            font-size: 1.05rem;
        }
        .top-links {
            margin-top: 10px;
            font-size: 0.9rem;
        }
        .top-links a {
            color: var(--accent-blue);
            text-decoration: none;
        }
        .top-links a:hover { text-decoration: underline; }

        .input-card {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            padding: 22px;
            border-radius: 12px;
            margin-bottom: 28px;
            box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
        }
        .mode-selector {
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            margin-bottom: 14px;
            background: #0f172a;
            padding: 12px 16px;
            border-radius: 8px;
            border: 1px solid var(--border-color);
        }
        .mode-option {
            display: flex;
            align-items: center;
            gap: 8px;
            cursor: pointer;
            color: var(--text-main);
            font-size: 0.95rem;
        }
        .mode-option input {
            accent-color: var(--accent-green);
            cursor: pointer;
        }
        .form-group {
            display: flex;
            gap: 12px;
        }
        input[type="text"] {
            flex: 1;
            padding: 14px 18px;
            background: #0f172a;
            border: 1px solid var(--border-color);
            border-radius: 8px;
            color: var(--text-main);
            font-size: 1rem;
            outline: none;
        }
        input[type="text"]:focus {
            border-color: var(--accent-green);
        }
        button.btn-analyze {
            background: #22c55e;
            color: #0f172a;
            border: none;
            padding: 14px 26px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 1rem;
            cursor: pointer;
            transition: all 0.2s ease;
            white-space: nowrap;
        }
        button.btn-analyze:hover {
            background: #4ade80;
            transform: translateY(-1px);
        }

        .loading-spinner {
            display: none;
            text-align: center;
            padding: 30px;
            background: var(--card-bg);
            border-radius: 12px;
            border: 1px solid var(--border-color);
            margin-bottom: 24px;
        }
        .spinner {
            border: 4px solid rgba(255, 255, 255, 0.1);
            width: 40px;
            height: 40px;
            border-radius: 50%;
            border-left-color: var(--accent-green);
            animation: spin 1s linear infinite;
            margin: 0 auto 16px auto;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        .results-container {
            display: none;
        }
        .meta-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
            gap: 14px;
            margin-bottom: 22px;
        }
        .meta-card {
            background: var(--card-bg);
            padding: 16px;
            border-radius: 10px;
            border: 1px solid var(--border-color);
        }
        .meta-card .label {
            color: var(--text-muted);
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 6px;
        }
        .meta-card .value {
            font-size: 1.1rem;
            font-weight: bold;
            color: var(--accent-green);
            word-break: break-word;
        }

        /* Embedded Video Player Card */
        .player-section {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 18px;
            margin-bottom: 28px;
        }
        .player-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 12px;
        }
        .player-status {
            font-size: 0.95rem;
            color: var(--accent-blue);
            font-weight: 600;
        }
        .player-wrapper {
            position: relative;
            width: 100%;
            max-width: 780px;
            margin: 0 auto;
            aspect-ratio: 16 / 9;
            background: #000;
            border-radius: 8px;
            overflow: hidden;
            border: 1px solid var(--border-color);
        }
        .player-wrapper iframe {
            width: 100%;
            height: 100%;
            border: 0;
        }
        .yt-ext-btn {
            background: #ef4444;
            color: #fff;
            padding: 7px 14px;
            border-radius: 6px;
            text-decoration: none;
            font-weight: bold;
            font-size: 0.85rem;
        }
        .yt-ext-btn:hover { opacity: 0.9; }

        /* Badges & Chips */
        .badge {
            padding: 4px 10px;
            border-radius: 12px;
            font-weight: bold;
            font-size: 0.78rem;
            display: inline-block;
        }
        .badge-present { background: #22c55e; color: #0f172a; }
        .badge-absent { background: #475569; color: #cbd5e1; }
        .badge-modality { background: #38bdf8; color: #0f172a; }
        .badge-freq { background: #22c55e; color: #0f172a; }

        .ts-chip-group {
            display: inline-flex;
            align-items: center;
            gap: 4px;
            margin: 2px 4px 2px 0;
        }
        .ts-play-btn {
            background: rgba(74, 222, 128, 0.14);
            color: var(--accent-green);
            border: 1px solid rgba(74, 222, 128, 0.45);
            padding: 4px 9px;
            border-radius: 6px;
            font-weight: 700;
            font-size: 0.82rem;
            cursor: pointer;
            transition: all 0.15s ease;
        }
        .ts-play-btn:hover {
            background: var(--accent-green);
            color: #0f172a;
        }
        .ts-ext-link {
            color: var(--text-muted);
            text-decoration: none;
            font-size: 0.8rem;
            padding: 3px 6px;
            border-radius: 4px;
            background: #0f172a;
            border: 1px solid var(--border-color);
        }
        .ts-ext-link:hover {
            color: var(--accent-blue);
            border-color: var(--accent-blue);
        }

        /* Tables & Clickable Rows */
        .section-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            margin: 28px 0 12px 0;
        }
        .section-header h2 { margin: 0; font-size: 1.35rem; }
        .hint-text {
            color: var(--text-muted);
            font-size: 0.85rem;
        }
        .filter-tabs {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }
        .tab-btn {
            background: #0f172a;
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            padding: 6px 13px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.84rem;
            font-weight: 500;
        }
        .tab-btn:hover { border-color: var(--accent-blue); color: var(--text-main); }
        .tab-btn.active {
            background: var(--accent-green);
            color: #0f172a;
            border-color: var(--accent-green);
            font-weight: bold;
        }

        table.data-table {
            width: 100%;
            border-collapse: collapse;
            background: var(--card-bg);
            border-radius: 10px;
            overflow: hidden;
            border: 1px solid var(--border-color);
            margin-bottom: 24px;
        }
        table.data-table th, table.data-table td {
            padding: 13px 15px;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
            vertical-align: top;
        }
        table.data-table th {
            background: #0f172a;
            color: var(--text-muted);
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        tr.clickable-row {
            cursor: pointer;
            transition: background 0.15s ease;
        }
        tr.clickable-row:hover {
            background: var(--card-hover);
        }
        tr.clickable-row.expanded {
            background: rgba(56, 189, 248, 0.1);
        }
        tr.drawer-row {
            display: none;
            background: #0b1221;
        }
        tr.drawer-row.open {
            display: table-row;
        }
        .drawer-inner {
            padding: 12px 16px;
            border-left: 3px solid var(--accent-blue);
        }
        .drawer-occ-item {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            padding: 10px 12px;
            margin-bottom: 8px;
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 8px;
        }
        .drawer-occ-item:last-child { margin-bottom: 0; }

        /* Timeline Cards */
        .timeline-card {
            background: var(--card-bg);
            border-left: 4px solid var(--accent-green);
            padding: 15px 18px;
            margin-bottom: 12px;
            border-radius: 0 8px 8px 0;
            border-top: 1px solid var(--border-color);
            border-right: 1px solid var(--border-color);
            border-bottom: 1px solid var(--border-color);
            transition: transform 0.15s ease;
        }
        .timeline-card:hover {
            background: var(--card-hover);
        }
        .ts-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 8px;
        }
        .topic-tag {
            font-weight: bold;
            color: var(--accent-blue);
            font-size: 0.95rem;
        }
        mark {
            background: var(--accent-yellow);
            color: #0f172a;
            padding: 2px 6px;
            border-radius: 4px;
            font-weight: bold;
        }
        code {
            background: #0f172a;
            padding: 2px 6px;
            border-radius: 4px;
            color: #cbd5e1;
            font-family: monospace;
            font-size: 0.84rem;
        }
        .evidence-box {
            font-size: 0.88rem;
            line-height: 1.45;
        }
        .evidence-item { margin-bottom: 5px; }
        .evidence-item strong { color: var(--accent-blue); }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>✨ Gemini Multimodal Climate Video Labeller</h1>
            <p class="subtitle">Unified Climate Content & Media Sustainability Taxonomy (UCCMST v1.0 — 20 Canonical Topics)</p>
            <div class="top-links">
                <a href="/taxonomy" target="_blank">📚 Open Interactive Taxonomy Explorer ↗</a>
            </div>
        </header>

        <div class="input-card">
            <div class="mode-selector">
                <label class="mode-option">
                    <input type="radio" name="search_mode" value="multimodal" checked>
                    <span>🎥 <strong>Full Multimodal Search</strong> (Direct Video Frames + Visual Slides/Charts + Audio ~15-30s)</span>
                </label>
                <label class="mode-option">
                    <input type="radio" name="search_mode" value="transcript">
                    <span>⚡ <strong>Transcript Contextual Search</strong> (Fast Spoken Dialogue Analysis ~3s)</span>
                </label>
            </div>
            <div class="form-group">
                <input type="text" id="youtube_url" placeholder="Paste YouTube Video URL or ID (e.g., https://www.youtube.com/watch?v=...)" value="https://www.youtube.com/watch?v=dQw4w9WgXcQ">
                <button class="btn-analyze" onclick="runContextualSearch()">🔍 Analyze & Extract Timestamps</button>
            </div>
        </div>

        <div class="loading-spinner" id="loading_spinner">
            <div class="spinner"></div>
            <h3 style="margin: 0 0 6px 0; color: var(--accent-green);" id="loading_status_title">Reasoning with Gemini 2.5 Flash...</h3>
            <p style="color: var(--text-muted); margin: 0;" id="loading_status_desc">Scanning video stream & spoken transcript against all 20 canonical UCCMST taxonomy topics.</p>
        </div>

        <div class="results-container" id="results_container">
            <!-- Meta Summary Grid -->
            <div class="meta-grid">
                <div class="meta-card">
                    <div class="label">Video Title</div>
                    <div class="value" id="res_title" style="color: #fff; font-size: 0.98rem;">-</div>
                </div>
                <div class="meta-card">
                    <div class="label">Analysis Mode</div>
                    <div class="value" id="res_mode" style="font-size: 0.9rem; color: var(--accent-blue);">-</div>
                </div>
                <div class="meta-card">
                    <div class="label">Active Topics</div>
                    <div class="value" id="res_active_count">- / 20</div>
                </div>
                <div class="meta-card">
                    <div class="label">Integration Depth</div>
                    <div class="value" id="res_depth">-</div>
                </div>
                <div class="meta-card">
                    <div class="label">Climate Reality Check</div>
                    <div class="value" id="res_reality">-</div>
                </div>
                <div class="meta-card">
                    <div class="label">Value Frame & Audience</div>
                    <div class="value" id="res_framing" style="font-size: 0.88rem; color: #e2e8f0;">-</div>
                </div>
            </div>

            <!-- Embedded YouTube Video Player for Instant Timestamp Seeking -->
            <div class="player-section" id="player_section">
                <div class="player-header">
                    <div class="player-status" id="player_status">🎬 Video Preview — Click any topic or timestamp below to jump directly to that moment!</div>
                    <a id="watch_on_yt_btn" href="#" target="_blank" class="yt-ext-btn">▶️ Open on YouTube ↗</a>
                </div>
                <div class="player-wrapper">
                    <iframe id="yt_iframe" src="" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen></iframe>
                </div>
            </div>

            <!-- Section 1: Topics Detected & Frequency (Click Row -> Expand & Filter Timestamps!) -->
            <div class="section-header">
                <div>
                    <h2>📊 Topics Detected & Frequency</h2>
                    <div class="hint-text">💡 Click on any detected topic row to reveal its exact timestamps and filter the timeline below.</div>
                </div>
            </div>
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Code</th>
                        <th>Topic Name</th>
                        <th>Appearances</th>
                        <th>Total Airtime</th>
                        <th>Modality</th>
                        <th>Matched Cues</th>
                        <th>Timestamps</th>
                    </tr>
                </thead>
                <tbody id="topics_freq_tbody">
                </tbody>
            </table>

            <!-- Section 2: Chronological Timestamped Appearances Cards -->
            <div class="section-header" id="timeline_section_header">
                <div>
                    <h2>⏱️ Timestamped Appearances (Where Topics Appeared)</h2>
                    <div class="hint-text">Click <strong>▶️ MM:SS</strong> to jump the video player above to that exact second, or <strong>↗</strong> to open YouTube at that timestamp.</div>
                </div>
                <div class="filter-tabs" id="timeline_topic_pills">
                </div>
            </div>
            <div id="timeline_cards_container"></div>

            <!-- Section 3: Full 20-Topic Contextual Search Matrix -->
            <div class="section-header">
                <div>
                    <h2>🔍 Full 20-Topic Contextual Search Matrix (T01–T20)</h2>
                    <div class="hint-text">Evaluates presence/absence across all 20 UCCMST canonical topics. Click any <strong>PRESENT</strong> row to expand its timestamps.</div>
                </div>
                <div class="filter-tabs" id="matrix_filter_tabs">
                    <button class="tab-btn active" onclick="filterMatrix('all', this)">All (20)</button>
                    <button class="tab-btn" onclick="filterMatrix('present', this)">Present Only</button>
                    <button class="tab-btn" onclick="filterMatrix('multimodal', this)">Multimodal / Visual</button>
                </div>
            </div>

            <table class="data-table">
                <thead>
                    <tr>
                        <th>Code</th>
                        <th>Canonical Topic</th>
                        <th>Status</th>
                        <th>Modality</th>
                        <th>Visual & Audio Evidence</th>
                        <th>Jump to Timestamps</th>
                        <th>Contextual Reasoning</th>
                    </tr>
                </thead>
                <tbody id="matrix_tbody">
                </tbody>
            </table>
        </div>
    </div>

    <script>
        let currentSearchData = null;
        let currentVideoId = '';
        let activeTimelineTopicFilter = 'ALL';

        function parseTimestampToSeconds(tsStr) {
            if (!tsStr) return 0;
            const startPart = String(tsStr).split(' - ')[0].trim();
            const parts = startPart.split(':').map(Number);
            if (parts.length === 3) return (parts[0] || 0) * 3600 + (parts[1] || 0) * 60 + (parts[2] || 0);
            if (parts.length === 2) return (parts[0] || 0) * 60 + (parts[1] || 0);
            return parts[0] || 0;
        }

        function escapeHtml(str) {
            return String(str || '')
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;');
        }

        function seekVideoPlayer(seconds, labelText, event) {
            if (event) event.stopPropagation();
            if (!currentVideoId) return;
            const iframe = document.getElementById('yt_iframe');
            iframe.src = `https://www.youtube.com/embed/${currentVideoId}?start=${Math.max(0, Math.floor(seconds))}&autoplay=1&rel=0`;
            document.getElementById('player_status').innerText = `▶️ Playing at ${labelText}`;
            document.getElementById('player_section').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }

        function buildTimestampChipsHtml(occList, fallbackTsList, codeAndName) {
            const ytBase = `https://www.youtube.com/watch?v=${currentVideoId}`;
            const items = [];

            if (occList && occList.length > 0) {
                occList.forEach(occ => {
                    const startTs = occ.timestamp_start || '00:00';
                    const endTs = occ.timestamp_end || startTs;
                    const rangeLabel = endTs && endTs !== startTs ? `${startTs} - ${endTs}` : startTs;
                    const sec = parseTimestampToSeconds(startTs);
                    const safeLabel = escapeHtml(`${rangeLabel} (${codeAndName})`);
                    items.push(`
                        <span class="ts-chip-group">
                            <button type="button" class="ts-play-btn" onclick="seekVideoPlayer(${sec}, '${safeLabel}', event)" title="Play at ${escapeHtml(rangeLabel)} in embedded player">▶️ ${escapeHtml(rangeLabel)}</button>
                            <a href="${ytBase}&t=${sec}s" target="_blank" class="ts-ext-link" onclick="event.stopPropagation()" title="Open YouTube at ${escapeHtml(startTs)}">↗</a>
                        </span>
                    `);
                });
            } else if (fallbackTsList && fallbackTsList.length > 0) {
                fallbackTsList.forEach(ts => {
                    const sec = parseTimestampToSeconds(ts);
                    const safeLabel = escapeHtml(`${ts} (${codeAndName})`);
                    items.push(`
                        <span class="ts-chip-group">
                            <button type="button" class="ts-play-btn" onclick="seekVideoPlayer(${sec}, '${safeLabel}', event)">▶️ ${escapeHtml(ts)}</button>
                            <a href="${ytBase}&t=${sec}s" target="_blank" class="ts-ext-link" onclick="event.stopPropagation()">↗</a>
                        </span>
                    `);
                });
            }

            return items.length > 0 ? items.join(' ') : '<code>N/A</code>';
        }

        function buildDrawerOccurrencesHtml(occList, code, name) {
            const ytBase = `https://www.youtube.com/watch?v=${currentVideoId}`;
            if (!occList || occList.length === 0) {
                return '<div style="color: var(--text-muted); font-size: 0.88rem;">No granular timestamp segments recorded for this topic.</div>';
            }
            return occList.map((occ, idx) => {
                const startTs = occ.timestamp_start || '00:00';
                const endTs = occ.timestamp_end || startTs;
                const rangeLabel = endTs && endTs !== startTs ? `${startTs} - ${endTs}` : startTs;
                const sec = parseTimestampToSeconds(startTs);
                const cue = occ.matched_cue || code;
                const quote = occ.transcript_text || '';
                const visNote = occ.visual_note || '';
                const mod = occ.modality || '';
                const safeLabel = escapeHtml(`${rangeLabel} — ${code} ${name}`);

                return `
                    <div class="drawer-occ-item">
                        <div style="flex: 1; min-width: 240px;">
                            <div style="margin-bottom: 4px;">
                                <strong>#${idx + 1}</strong>
                                ${mod ? `<span class="badge badge-modality" style="margin-left:6px;">${escapeHtml(mod)}</span>` : ''}
                                <mark style="margin-left:6px;">${escapeHtml(cue)}</mark>
                            </div>
                            ${quote ? `<div style="font-size:0.9rem; color:#e2e8f0;">🎙️ <em>"${escapeHtml(quote)}"</em></div>` : ''}
                            ${visNote ? `<div style="font-size:0.86rem; color:#93c5fd; margin-top:3px;">👁️ ${escapeHtml(visNote)}</div>` : ''}
                        </div>
                        <div class="ts-chip-group">
                            <button type="button" class="ts-play-btn" onclick="seekVideoPlayer(${sec}, '${safeLabel}', event)">▶️ Play ${escapeHtml(rangeLabel)}</button>
                            <a href="${ytBase}&t=${sec}s" target="_blank" class="ts-ext-link" onclick="event.stopPropagation()">YouTube ↗</a>
                        </div>
                    </div>
                `;
            }).join('');
        }

        async function runContextualSearch() {
            const urlInput = document.getElementById('youtube_url').value.trim();
            const mode = document.querySelector('input[name="search_mode"]:checked').value;
            
            if (!urlInput) {
                alert('Please enter a valid YouTube URL or Video ID.');
                return;
            }

            const spinner = document.getElementById('loading_spinner');
            const results = document.getElementById('results_container');
            const statusTitle = document.getElementById('loading_status_title');
            const statusDesc = document.getElementById('loading_status_desc');

            if (mode === 'multimodal') {
                statusTitle.innerText = "Downloading & Processing Video with Gemini Multimodal...";
                statusDesc.innerText = "Inspecting visual frames, slides/charts & spoken audio across all 20 UCCMST topics (~15-30 seconds).";
            } else {
                statusTitle.innerText = "Reasoning over Timecoded Transcript...";
                statusDesc.innerText = "Analyzing timestamped spoken dialogue against 20 UCCMST taxonomy topics (~3-5 seconds).";
            }

            spinner.style.display = 'block';
            results.style.display = 'none';

            try {
                const response = await fetch('/api/analyze', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ url: urlInput, mode: mode })
                });

                const payload = await response.json();
                if (!response.ok || payload.error) {
                    throw new Error(payload.error || 'Server error processing video.');
                }

                currentSearchData = payload;
                renderResults(currentSearchData);
            } catch (err) {
                alert('Error analyzing video: ' + err.message);
            } finally {
                spinner.style.display = 'none';
            }
        }

        function renderResults(data) {
            document.getElementById('results_container').style.display = 'block';

            currentVideoId = (data.content_id || '').replace('YT_', '');
            const ytUrl = data.youtube_url || `https://www.youtube.com/watch?v=${currentVideoId}`;

            document.getElementById('res_title').innerText = data.title || `YouTube (${currentVideoId})`;
            document.getElementById('res_mode').innerText = data.analysis_mode || 'Multimodal Search';

            const core = data.plane_b_objective_content_core || {};
            const matrix = data.contextual_search_matrix || [];
            const timeline = core.topics_appearance_timeline || [];

            const presentCount = matrix.filter(m => m.status === 'PRESENT').length || timeline.length;
            document.getElementById('res_active_count').innerText = `${presentCount} / 20`;
            document.getElementById('res_depth').innerText = core.integration_depth_level || 'D0';

            const bools = core.structural_booleans || {};
            document.getElementById('res_reality').innerText = bools.passes_climate_reality_check ? 'PASSED ✅' : 'FAILED / D0 ❌';

            const planeC = data.plane_c_narrative_audience_impact || {};
            document.getElementById('res_framing').innerText = `${planeC.primary_value_frame || '-'} | ${planeC.primary_target_audience || '-'}`;

            // Initialize embedded player
            document.getElementById('watch_on_yt_btn').href = ytUrl;
            document.getElementById('yt_iframe').src = `https://www.youtube.com/embed/${currentVideoId}?rel=0`;
            document.getElementById('player_status').innerText = `🎬 Ready: ${data.title || currentVideoId} — Click any topic row or ▶️ timestamp below!`;

            renderDetectedTopicsTable(timeline);
            activeTimelineTopicFilter = 'ALL';
            renderTimelineSection(timeline, 'ALL');
            renderMatrixTable(matrix, 'all');
        }

        function toggleRowDrawer(drawerId, rowEl) {
            const drawer = document.getElementById(drawerId);
            if (!drawer) return;
            const isOpen = drawer.classList.toggle('open');
            if (rowEl) rowEl.classList.toggle('expanded', isOpen);
        }

        function handleFreqRowClick(code, drawerId, rowEl) {
            toggleRowDrawer(drawerId, rowEl);
            if (currentSearchData && currentSearchData.plane_b_objective_content_core) {
                const timeline = currentSearchData.plane_b_objective_content_core.topics_appearance_timeline || [];
                const nextFilter = (activeTimelineTopicFilter === code && !rowEl.classList.contains('expanded')) ? 'ALL' : code;
                activeTimelineTopicFilter = nextFilter;
                renderTimelineSection(timeline, nextFilter);
            }
        }

        function renderDetectedTopicsTable(timeline) {
            const tbody = document.getElementById('topics_freq_tbody');
            tbody.innerHTML = '';

            if (!timeline || timeline.length === 0) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="7" style="color: var(--text-muted); text-align: center; padding: 22px;">
                            No climate taxonomy topics detected in this video (Integration Depth: D0 — Absent / Climate Silencing).
                        </td>
                    </tr>
                `;
                return;
            }

            timeline.forEach((t, idx) => {
                const drawerId = `freq_drawer_${t.code}_${idx}`;
                const tr = document.createElement('tr');
                tr.className = 'clickable-row';
                tr.onclick = () => handleFreqRowClick(t.code, drawerId, tr);

                const occs = t.occurrences || [];
                const freq = t.frequency_count || occs.length || 1;
                const airtime = Math.round(t.total_duration_seconds || 0);
                const cues = (t.cues_detected || []).join(', ') || '-';
                const mod = t.modality || 'MULTIMODAL';

                tr.innerHTML = `
                    <td><strong style="color: var(--accent-green);">${escapeHtml(t.code)}</strong></td>
                    <td>
                        <strong>${escapeHtml(t.name)}</strong>
                        <div style="font-size: 0.78rem; color: var(--accent-blue); margin-top: 3px;">▾ Click row to view ${occs.length} timestamp(s)</div>
                    </td>
                    <td><span class="badge badge-freq">${freq} ${freq === 1 ? 'time' : 'times'}</span></td>
                    <td>${airtime}s</td>
                    <td><span class="badge badge-modality">${escapeHtml(mod)}</span></td>
                    <td><code>${escapeHtml(cues)}</code></td>
                    <td>${buildTimestampChipsHtml(occs, [], `${t.code} ${t.name}`)}</td>
                `;

                const drawerTr = document.createElement('tr');
                drawerTr.id = drawerId;
                drawerTr.className = 'drawer-row';
                drawerTr.innerHTML = `
                    <td colspan="7">
                        <div class="drawer-inner">
                            <div style="font-weight: bold; color: var(--accent-green); margin-bottom: 8px;">
                                ⏱️ Exact Appearances for ${escapeHtml(t.code)} — ${escapeHtml(t.name)}:
                            </div>
                            ${buildDrawerOccurrencesHtml(occs, t.code, t.name)}
                        </div>
                    </td>
                `;

                tbody.appendChild(tr);
                tbody.appendChild(drawerTr);
            });
        }

        function renderTimelineSection(timeline, topicFilter) {
            const pillsContainer = document.getElementById('timeline_topic_pills');
            const cardsContainer = document.getElementById('timeline_cards_container');
            pillsContainer.innerHTML = '';
            cardsContainer.innerHTML = '';

            if (!timeline || timeline.length === 0) {
                cardsContainer.innerHTML = '<p style="color: var(--text-muted);">No timestamped occurrences found in this video.</p>';
                return;
            }

            // Flatten all occurrences with topic info & sort chronologically
            const allOccurrences = [];
            timeline.forEach(t => {
                (t.occurrences || []).forEach(occ => {
                    allOccurrences.push({
                        code: t.code,
                        name: t.name,
                        topicModality: t.modality || 'MULTIMODAL',
                        occ: occ,
                        startSec: parseTimestampToSeconds(occ.timestamp_start)
                    });
                });
            });
            allOccurrences.sort((a, b) => a.startSec - b.startSec);

            // Topic Filter Pills
            const allBtn = document.createElement('button');
            allBtn.className = 'tab-btn' + (topicFilter === 'ALL' ? ' active' : '');
            allBtn.innerText = `All Timestamps (${allOccurrences.length})`;
            allBtn.onclick = () => {
                activeTimelineTopicFilter = 'ALL';
                renderTimelineSection(timeline, 'ALL');
            };
            pillsContainer.appendChild(allBtn);

            timeline.forEach(t => {
                const count = (t.occurrences || []).length;
                const btn = document.createElement('button');
                btn.className = 'tab-btn' + (topicFilter === t.code ? ' active' : '');
                btn.innerText = `${t.code} (${count})`;
                btn.title = t.name;
                btn.onclick = () => {
                    activeTimelineTopicFilter = t.code;
                    renderTimelineSection(timeline, t.code);
                };
                pillsContainer.appendChild(btn);
            });

            const filtered = topicFilter === 'ALL'
                ? allOccurrences
                : allOccurrences.filter(item => item.code === topicFilter);

            const ytBase = `https://www.youtube.com/watch?v=${currentVideoId}`;

            filtered.forEach(item => {
                const occ = item.occ;
                const startTs = occ.timestamp_start || '00:00';
                const endTs = occ.timestamp_end || startTs;
                const rangeLabel = endTs && endTs !== startTs ? `${startTs} - ${endTs}` : startTs;
                const cue = occ.matched_cue || item.code;
                const quote = occ.transcript_text || '';
                const visNote = occ.visual_note || '';
                const mod = occ.modality || item.topicModality;
                const safeLabel = escapeHtml(`${rangeLabel} — ${item.code} ${item.name}`);

                const card = document.createElement('div');
                card.className = 'timeline-card';
                card.innerHTML = `
                    <div class="ts-header">
                        <div>
                            <span class="topic-tag">${escapeHtml(item.code)} — ${escapeHtml(item.name)}</span>
                            <span class="badge badge-modality" style="margin-left: 8px;">${escapeHtml(mod)}</span>
                        </div>
                        <div class="ts-chip-group">
                            <button type="button" class="ts-play-btn" onclick="seekVideoPlayer(${item.startSec}, '${safeLabel}', event)">▶️ Play ${escapeHtml(rangeLabel)}</button>
                            <a href="${ytBase}&t=${item.startSec}s" target="_blank" class="ts-ext-link">Open YouTube ↗</a>
                        </div>
                    </div>
                    <div style="line-height: 1.5;">
                        <mark>${escapeHtml(cue)}</mark>
                        ${quote ? ` — 🎙️ <em>"${escapeHtml(quote)}"</em>` : ''}
                        ${visNote ? `<div style="margin-top: 5px; color: #93c5fd; font-size: 0.9rem;">👁️ <strong>Visual Scene:</strong> ${escapeHtml(visNote)}</div>` : ''}
                    </div>
                `;
                cardsContainer.appendChild(card);
            });
        }

        function renderMatrixTable(matrix, filter) {
            const tbody = document.getElementById('matrix_tbody');
            tbody.innerHTML = '';

            matrix.forEach((item, idx) => {
                if (filter === 'present' && item.status !== 'PRESENT') return;
                if (filter === 'multimodal' && item.modality !== 'MULTIMODAL_BOTH' && item.modality !== 'VISUAL_ONLY') return;

                const isPresent = item.status === 'PRESENT';
                const drawerId = `matrix_drawer_${item.code}_${idx}`;
                const tr = document.createElement('tr');
                if (!isPresent) {
                    tr.style.opacity = '0.52';
                } else {
                    tr.className = 'clickable-row';
                    tr.onclick = () => toggleRowDrawer(drawerId, tr);
                }

                const statusBadge = isPresent
                    ? '<span class="badge badge-present">PRESENT</span>'
                    : '<span class="badge badge-absent">ABSENT</span>';

                const modBadge = `<span class="badge badge-modality">${escapeHtml(item.modality || 'NONE')}</span>`;
                const tsHtml = isPresent
                    ? buildTimestampChipsHtml(item.occurrences || [], item.timestamps || [], `${item.code} ${item.name}`)
                    : '<code>N/A</code>';

                tr.innerHTML = `
                    <td><strong style="color: var(--accent-green);">${escapeHtml(item.code)}</strong></td>
                    <td>
                        <strong>${escapeHtml(item.name)}</strong>
                        ${isPresent ? `<div style="font-size: 0.76rem; color: var(--accent-blue); margin-top: 3px;">▾ Click to expand timestamps</div>` : ''}
                    </td>
                    <td>${statusBadge}</td>
                    <td>${modBadge}</td>
                    <td>
                        <div class="evidence-box">
                            <div class="evidence-item"><strong>👁️ Visual:</strong> ${escapeHtml(item.visual_evidence || 'None')}</div>
                            <div class="evidence-item"><strong>🎙️ Audio:</strong> ${escapeHtml(item.audio_evidence || 'None')}</div>
                        </div>
                    </td>
                    <td>${tsHtml}</td>
                    <td><small style="color: #cbd5e1;">${escapeHtml(item.reasoning || '')}</small></td>
                `;
                tbody.appendChild(tr);

                if (isPresent) {
                    const drawerTr = document.createElement('tr');
                    drawerTr.id = drawerId;
                    drawerTr.className = 'drawer-row';
                    drawerTr.innerHTML = `
                        <td colspan="7">
                            <div class="drawer-inner">
                                <div style="font-weight: bold; color: var(--accent-green); margin-bottom: 8px;">
                                    ⏱️ Timestamped Occurrences for ${escapeHtml(item.code)} — ${escapeHtml(item.name)}:
                                </div>
                                ${buildDrawerOccurrencesHtml(item.occurrences || [], item.code, item.name)}
                            </div>
                        </td>
                    `;
                    tbody.appendChild(drawerTr);
                }
            });
        }

        function filterMatrix(type, btn) {
            document.querySelectorAll('#matrix_filter_tabs .tab-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            if (currentSearchData && currentSearchData.contextual_search_matrix) {
                renderMatrixTable(currentSearchData.contextual_search_matrix, type);
            }
        }
    </script>
</body>
</html>
"""

class RequestHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()

    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_FRONTEND.encode('utf-8'))
        elif self.path in ('/taxonomy', '/taxonomy_explorer.html'):
            explorer_path = os.path.join(BASE_DIR, 'taxonomy_explorer.html')
            if os.path.isfile(explorer_path):
                with open(explorer_path, 'rb') as f:
                    body = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_error(404, "taxonomy_explorer.html not found")
        else:
            self.send_error(404, "File Not Found")

    def do_POST(self):
        if self.path == '/api/analyze':
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            try:
                payload = json.loads(post_data.decode('utf-8'))
                url = payload.get('url', '')
                mode = payload.get('mode', 'multimodal')
                title = payload.get('title', 'YouTube Video')

                video_id = extract_video_id(url)
                if not title or title == 'YouTube Video':
                    title = fetch_youtube_title(video_id)
                transcript, source_type = fetch_youtube_captions(video_id)
                result_json = analyze_video_with_gemini(video_id, title, transcript, mode=mode)

                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result_json).encode('utf-8'))
            except Exception as e:
                traceback.print_exc()
                sys.stderr.flush()
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                err_resp = {"error": str(e)}
                self.wfile.write(json.dumps(err_resp).encode('utf-8'))
        else:
            self.send_error(404, "API Endpoint Not Found")

class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True

def run_server():
    server_address = (HOST, PORT)
    httpd = ReusableThreadingHTTPServer(server_address, RequestHandler)
    print(f"🚀 Gemini Multimodal YouTube Search Server running at http://{HOST}:{PORT}", flush=True)
    httpd.serve_forever()

if __name__ == "__main__":
    run_server()
