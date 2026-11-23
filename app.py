#!/usr/bin/env python3
"""
YouTube Climate Labeller Web App (Port 8088)
---------------------------------------------
Lightweight local HTTP web server providing an interactive browser UI
for Multimodal & Transcript Contextual Search against the UCCMST v1.0 taxonomy.
"""

import sys
import os
import json
import urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import traceback
from youtube_climate_labeller import BASE_DIR, extract_video_id, fetch_youtube_captions, fetch_youtube_title, analyze_video_with_gemini, generate_html_report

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
            --border-color: #334155;
            --accent-green: #4ade80;
            --accent-blue: #38bdf8;
            --accent-red: #ef4444;
            --accent-yellow: #facc15;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            background: var(--bg-color);
            color: var(--text-main);
            margin: 0;
            padding: 24px;
        }
        .container {
            max-width: 1150px;
            margin: 0 auto;
        }
        header {
            margin-bottom: 28px;
            text-align: center;
        }
        h1 {
            color: var(--accent-green);
            margin: 0 0 8px 0;
            font-size: 2.2rem;
        }
        p.subtitle {
            color: var(--text-muted);
            margin: 0;
            font-size: 1.1rem;
        }
        .input-card {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            padding: 24px;
            border-radius: 12px;
            margin-bottom: 32px;
            box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3);
        }
        .mode-selector {
            display: flex;
            gap: 20px;
            margin-bottom: 16px;
            background: #0f172a;
            padding: 12px;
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
            padding: 14px 28px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 1rem;
            cursor: pointer;
            transition: all 0.2s ease;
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
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 16px;
            margin-bottom: 28px;
        }
        .meta-card {
            background: var(--card-bg);
            padding: 18px;
            border-radius: 10px;
            border: 1px solid var(--border-color);
        }
        .meta-card .label {
            color: var(--text-muted);
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 6px;
        }
        .meta-card .value {
            font-size: 1.2rem;
            font-weight: bold;
            color: var(--accent-green);
        }
        .badge {
            padding: 4px 10px;
            border-radius: 12px;
            font-weight: bold;
            font-size: 0.8rem;
            display: inline-block;
        }
        .badge-present { background: #22c55e; color: #0f172a; }
        .badge-absent { background: #475569; color: #cbd5e1; }
        .badge-modality { background: #38bdf8; color: #0f172a; }

        .section-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
        }
        .filter-tabs {
            display: flex;
            gap: 8px;
        }
        .tab-btn {
            background: #0f172a;
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            padding: 6px 14px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.85rem;
            font-weight: 500;
        }
        .tab-btn.active {
            background: var(--accent-green);
            color: #0f172a;
            border-color: var(--accent-green);
            font-weight: bold;
        }

        table.matrix-table {
            width: 100%;
            border-collapse: collapse;
            background: var(--card-bg);
            border-radius: 10px;
            overflow: hidden;
            border: 1px solid var(--border-color);
            margin-bottom: 32px;
        }
        table.matrix-table th, table.matrix-table td {
            padding: 14px 16px;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
            vertical-align: top;
        }
        table.matrix-table th {
            background: #0f172a;
            color: var(--text-muted);
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .evidence-box {
            font-size: 0.88rem;
            line-height: 1.4;
        }
        .evidence-item {
            margin-bottom: 6px;
        }
        .evidence-item strong {
            color: var(--accent-blue);
        }
        code {
            background: #0f172a;
            padding: 2px 6px;
            border-radius: 4px;
            color: #cbd5e1;
            font-family: monospace;
            font-size: 0.85rem;
        }
        .ts-link {
            color: var(--accent-green);
            text-decoration: none;
            font-weight: bold;
        }
        .ts-link:hover {
            text-decoration: underline;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>✨ Gemini Multimodal Climate Search</h1>
            <p class="subtitle">Contextual Theme Detection Engine (UCCMST v1.0 Taxonomy - 20 Canonical Topics)</p>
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
                <button class="btn-analyze" onclick="runContextualSearch()">🔍 Run Contextual Search</button>
            </div>
        </div>

        <div class="loading-spinner" id="loading_spinner">
            <div class="spinner"></div>
            <h3 style="margin: 0 0 6px 0; color: var(--accent-green);" id="loading_status_title">Reasoning with Gemini 2.5 Flash...</h3>
            <p style="color: var(--text-muted); margin: 0;" id="loading_status_desc">Scanning video stream & spoken transcript against all 20 canonical UCCMST taxonomy topics.</p>
        </div>

        <div class="results-container" id="results_container">
            <div class="meta-grid">
                <div class="meta-card">
                    <div class="label">Video Title</div>
                    <div class="value" id="res_title" style="color: #fff; font-size: 1rem;">-</div>
                </div>
                <div class="meta-card">
                    <div class="label">Analysis Mode</div>
                    <div class="value" id="res_mode" style="font-size: 0.95rem; color: var(--accent-blue);">-</div>
                </div>
                <div class="meta-card">
                    <div class="label">Themes Detected</div>
                    <div class="value" id="res_active_count">- / 20</div>
                </div>
                <div class="meta-card">
                    <div class="label">Integration Depth</div>
                    <div class="value" id="res_depth">-</div>
                </div>
            </div>

            <div class="section-header">
                <h2>🔍 Contextual Search Matrix (Taxonomy Topics T01-T20)</h2>
                <div class="filter-tabs">
                    <button class="tab-btn active" onclick="filterMatrix('all', this)">All (20)</button>
                    <button class="tab-btn" onclick="filterMatrix('present', this)">Present Only</button>
                    <button class="tab-btn" onclick="filterMatrix('multimodal', this)">Multimodal / Visual</button>
                </div>
            </div>

            <table class="matrix-table">
                <thead>
                    <tr>
                        <th>Code</th>
                        <th>Canonical Topic</th>
                        <th>Status</th>
                        <th>Modality</th>
                        <th>Visual & Audio Evidence</th>
                        <th>Timestamps</th>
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
                statusDesc.innerText = "yt-dlp is downloading video stream & Gemini Files API is inspecting visual frames + charts + audio (~20 seconds).";
            } else {
                statusTitle.innerText = "Reasoning over Timecoded Transcript...";
                statusDesc.innerText = "Gemini 2.5 Flash is analyzing timestamped spoken dialogue against 20 UCCMST taxonomy topics (~3 seconds).";
            }

            spinner.style.display = 'block';
            results.style.display = 'none';

            try {
                const response = await fetch('/api/analyze', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ url: urlInput, mode: mode })
                });

                if (!response.ok) {
                    const err = await response.json();
                    throw new Error(err.error || 'Server error processing video.');
                }

                currentSearchData = await response.json();
                renderResults(currentSearchData);
            } catch (err) {
                alert('Error analyzing video: ' + err.message);
            } finally {
                spinner.style.display = 'none';
            }
        }

        function renderResults(data) {
            document.getElementById('results_container').style.display = 'block';
            document.getElementById('res_title').innerText = data.title || 'YouTube Video';
            document.getElementById('res_mode').innerText = data.analysis_mode || 'Transcript Search';
            
            const matrix = data.contextual_search_matrix || [];
            const presentCount = matrix.filter(m => m.status === 'PRESENT').length;
            document.getElementById('res_active_count').innerText = `${presentCount} / 20`;
            
            const core = data.plane_b_objective_content_core || {};
            document.getElementById('res_depth').innerText = core.integration_depth_level || 'D0';

            renderMatrixTable(matrix, 'all');
        }

        function renderMatrixTable(matrix, filter) {
            const tbody = document.getElementById('matrix_tbody');
            tbody.innerHTML = '';

            const videoUrl = currentSearchData.youtube_url || 'https://www.youtube.com';

            matrix.forEach(item => {
                if (filter === 'present' && item.status !== 'PRESENT') return;
                if (filter === 'multimodal' && (item.modality !== 'MULTIMODAL_BOTH' && item.modality !== 'VISUAL_ONLY')) return;

                const tr = document.createElement('tr');
                if (item.status !== 'PRESENT') tr.style.opacity = '0.5';

                const statusBadge = item.status === 'PRESENT' 
                    ? '<span class="badge badge-present">PRESENT</span>' 
                    : '<span class="badge badge-absent">ABSENT</span>';

                const modBadge = `<span class="badge badge-modality">${item.modality || 'NONE'}</span>`;

                let tsHtml = '<code>N/A</code>';
                if (item.timestamps && item.timestamps.length > 0) {
                    tsHtml = item.timestamps.map(ts => {
                        const parts = ts.split(' - ')[0].trim().split(':').map(Number);
                        let startSec = 0;
                        if (parts.length === 3) startSec = (parts[0] || 0)*3600 + (parts[1] || 0)*60 + (parts[2] || 0);
                        else if (parts.length === 2) startSec = (parts[0] || 0)*60 + (parts[1] || 0);
                        return `<a href="${videoUrl}&t=${startSec}s" target="_blank" class="ts-link">⏱️ ${ts} ↗</a>`;
                    }).join('<br>');
                }

                tr.innerHTML = `
                    <td><strong style="color: var(--accent-green);">${item.code}</strong></td>
                    <td><strong>${item.name}</strong></td>
                    <td>${statusBadge}</td>
                    <td>${modBadge}</td>
                    <td>
                        <div class="evidence-box">
                            <div class="evidence-item"><strong>👁️ Visual:</strong> ${item.visual_evidence || 'None'}</div>
                            <div class="evidence-item"><strong>🎙️ Audio:</strong> ${item.audio_evidence || 'None'}</div>
                        </div>
                    </td>
                    <td>${tsHtml}</td>
                    <td><small style="color: #cbd5e1;">${item.reasoning || ''}</small></td>
                `;
                tbody.appendChild(tr);
            });
        }

        function filterMatrix(type, btn) {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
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
                mode = payload.get('mode', 'transcript')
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
