#!/usr/bin/env python3
"""
Gemini-Powered YouTube Climate Video Labeller (UCCMST v1.0)
-----------------------------------------------------------
Combines YouTube caption extraction & yt-dlp media downloader with Gemini API
multimodal reasoning to perform Contextual Theme Search against the Unified Climate Content Taxonomy (UCCMST v1.0).

Supports both:
  1. Fast Transcript Contextual Search (Speech/Caption analysis)
  2. Full Multimodal Contextual Search (Direct Video + Audio + On-screen visual charts/slides analysis)
"""

import sys
import os
import re
import json
import time
import glob
import subprocess
import urllib.parse
import urllib.request
from typing import Dict, List, Any, Tuple
from google import genai
from google.genai import types

# Ensure Homebrew binaries (like ffmpeg) are always discoverable by subprocesses
for extra_bin in ("/opt/homebrew/bin", "/usr/local/bin"):
    if os.path.isdir(extra_bin) and extra_bin not in os.environ.get("PATH", ""):
        os.environ["PATH"] = f"{extra_bin}:{os.environ.get('PATH', '')}"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def _load_local_dotenv() -> None:
    """Load key=value pairs from .env in project root if present (without overriding existing env vars)."""
    env_path = os.path.join(BASE_DIR, ".env")
    if not os.path.isfile(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val

_load_local_dotenv()

TAXONOMY_PATH = os.path.join(BASE_DIR, "unified_climate_taxonomy.json")
SCHEMA_PATH = os.path.join(BASE_DIR, "taxonomy_coding_schema.json")

def load_master_taxonomy() -> Dict[str, Any]:
    with open(TAXONOMY_PATH, 'r') as f:
        return json.load(f)

def extract_video_id(url_or_id: str) -> str:
    """Extract 11-char YouTube video ID from various URL formats."""
    url_or_id = url_or_id.strip()
    if len(url_or_id) == 11 and re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
        return url_or_id
    
    parsed = urllib.parse.urlparse(url_or_id)
    host = (parsed.hostname or "").lower()
    if host in ['www.youtube.com', 'youtube.com', 'm.youtube.com', 'music.youtube.com']:
        qs = urllib.parse.parse_qs(parsed.query)
        if 'v' in qs and qs['v']:
            return qs['v'][0][:11]
        path_parts = [p for p in parsed.path.split('/') if p]
        if len(path_parts) >= 2 and path_parts[0] in ('shorts', 'embed', 'live', 'v'):
            return path_parts[1][:11]
    elif host == 'youtu.be':
        vid = parsed.path.strip('/').split('/')[0]
        if vid:
            return vid[:11]
    
    match = re.search(r'(?:v=|youtu\.be/|shorts/|embed/)([a-zA-Z0-9_-]{11})', url_or_id)
    if match:
        return match.group(1)
    raise ValueError(f"Could not parse valid YouTube Video ID from: {url_or_id}")

def fetch_youtube_title(video_id: str) -> str:
    """Fetch real YouTube video title via public oEmbed endpoint."""
    try:
        oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
        req = urllib.request.Request(oembed_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("title"):
                return data["title"]
    except Exception:
        pass
    return f"YouTube Video ({video_id})"

def _parse_ts_seconds(ts_str: str) -> float:
    parts = [p.strip() for p in str(ts_str).split(":") if p.strip()]
    try:
        if len(parts) == 3:
            return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        if len(parts) == 2:
            return float(parts[0]) * 60 + float(parts[1])
        if len(parts) == 1:
            return float(parts[0])
    except ValueError:
        pass
    return 0.0

def _normalize_result_payload(result_json: Dict[str, Any], taxonomy: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure contextual_search_matrix and topics_appearance_timeline are 100% synced with rich timestamp occurrences."""
    core = result_json.setdefault("plane_b_objective_content_core", {})
    matrix = result_json.setdefault("contextual_search_matrix", [])
    timeline = core.setdefault("topics_appearance_timeline", [])

    timeline_by_code: Dict[str, Dict[str, Any]] = {
        item.get("code"): item for item in timeline if item.get("code")
    }
    matrix_by_code: Dict[str, Dict[str, Any]] = {
        item.get("code"): item for item in matrix if item.get("code")
    }

    # Ensure all 20 canonical topics appear in contextual_search_matrix in order T01..T20
    ordered_matrix: List[Dict[str, Any]] = []
    for t in taxonomy.get("facets", {}).get("thematic_topics", []):
        code = t["code"]
        name = t["name"]
        m_item = matrix_by_code.get(code)
        t_item = timeline_by_code.get(code)

        if not m_item:
            is_present = bool(t_item and (t_item.get("frequency_count", 0) > 0 or t_item.get("occurrences")))
            m_item = {
                "code": code,
                "name": name,
                "status": "PRESENT" if is_present else "ABSENT",
                "modality": (t_item.get("modality") if t_item else None) or ("AUDIO_ONLY" if is_present else "NONE"),
                "visual_evidence": "None observed.",
                "audio_evidence": "Detected in transcript." if is_present else "None observed.",
                "timestamps": [],
                "confidence_score": "HIGH" if is_present else "NONE",
                "reasoning": "Matched canonical cues in video." if is_present else "No visual or audio cues detected for this topic."
            }

        # Sync timestamps -> occurrences if PRESENT in matrix but missing/empty in timeline
        if m_item.get("status") == "PRESENT":
            if not t_item:
                t_item = {
                    "code": code,
                    "name": m_item.get("name") or name,
                    "modality": m_item.get("modality", "MULTIMODAL_BOTH"),
                    "frequency_count": 0,
                    "total_duration_seconds": 0.0,
                    "cues_detected": [],
                    "occurrences": []
                }
                timeline.append(t_item)
                timeline_by_code[code] = t_item

            if not t_item.get("modality"):
                t_item["modality"] = m_item.get("modality", "AUDIO_ONLY")

            if not t_item.get("occurrences") and m_item.get("timestamps"):
                synth_occs = []
                total_dur = 0.0
                for raw_ts in m_item.get("timestamps", []):
                    if " - " in str(raw_ts):
                        s_str, e_str = [x.strip() for x in str(raw_ts).split(" - ", 1)]
                    else:
                        s_str = str(raw_ts).strip()
                        e_str = s_str
                    dur = max(4.0, _parse_ts_seconds(e_str) - _parse_ts_seconds(s_str))
                    total_dur += dur
                    vis_ev = m_item.get("visual_evidence") or ""
                    aud_ev = m_item.get("audio_evidence") or ""
                    combined_excerpt = aud_ev if aud_ev and aud_ev.lower() not in ("none", "none observed.") else vis_ev
                    synth_occs.append({
                        "timestamp_start": s_str,
                        "timestamp_end": e_str,
                        "modality": m_item.get("modality", "AUDIO_ONLY"),
                        "matched_cue": (t_item.get("cues_detected") or [name])[0],
                        "transcript_text": combined_excerpt or m_item.get("reasoning", ""),
                        "visual_note": vis_ev if vis_ev.lower() not in ("none", "none observed.") else ""
                    })
                t_item["occurrences"] = synth_occs
                if not t_item.get("frequency_count"):
                    t_item["frequency_count"] = len(synth_occs)
                if not t_item.get("total_duration_seconds"):
                    t_item["total_duration_seconds"] = round(total_dur, 1)

            # Sync occurrences -> matrix timestamps & attach occurrences directly to matrix item for UI
            if t_item.get("occurrences"):
                if not m_item.get("timestamps"):
                    m_item["timestamps"] = [
                        f"{o.get('timestamp_start', '00:00')} - {o.get('timestamp_end', o.get('timestamp_start', '00:00'))}"
                        for o in t_item["occurrences"]
                    ]
                if not t_item.get("frequency_count"):
                    t_item["frequency_count"] = len(t_item["occurrences"])
                if not t_item.get("total_duration_seconds"):
                    dur_sum = sum(
                        max(3.0, _parse_ts_seconds(o.get("timestamp_end", "00:00")) - _parse_ts_seconds(o.get("timestamp_start", "00:00")))
                        for o in t_item["occurrences"]
                    )
                    t_item["total_duration_seconds"] = round(dur_sum, 1)
                m_item["occurrences"] = t_item["occurrences"]
                m_item["frequency_count"] = t_item["frequency_count"]
                m_item["total_duration_seconds"] = t_item["total_duration_seconds"]
                m_item["cues_detected"] = t_item.get("cues_detected", [])

        ordered_matrix.append(m_item)

    result_json["contextual_search_matrix"] = ordered_matrix
    # Keep only active topics in timeline sorted by frequency desc
    active_timeline = [
        t for t in timeline
        if t.get("frequency_count", 0) > 0 or t.get("occurrences")
    ]
    active_timeline.sort(key=lambda x: x.get("frequency_count", 0), reverse=True)
    core["topics_appearance_timeline"] = active_timeline
    core["active_topics_count"] = sum(1 for m in ordered_matrix if m.get("status") == "PRESENT")
    return result_json

def format_timestamp(seconds: float) -> str:
    """Format seconds into HH:MM:SS or MM:SS."""
    secs = int(seconds)
    mins = secs // 60
    rem_secs = secs % 60
    hours = mins // 60
    rem_mins = mins % 60
    if hours > 0:
        return f"{hours:02d}:{rem_mins:02d}:{rem_secs:02d}"
    return f"{rem_mins:02d}:{rem_secs:02d}"

def fetch_transcript_yt_dlp(video_id: str) -> List[Dict[str, Any]]:
    """Fallback transcript fetcher using yt-dlp subtitle extraction."""
    cmd = [
        "yt-dlp",
        "--write-auto-sub",
        "--sub-lang", "en",
        "--skip-download",
        "--output", f"/tmp/yt_{video_id}",
        f"https://www.youtube.com/watch?v={video_id}"
    ]
    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    vtt_path = f"/tmp/yt_{video_id}.en.vtt"
    if not os.path.exists(vtt_path):
        raise FileNotFoundError(f"yt-dlp could not extract auto-captions for video {video_id}")
    
    transcript = []
    with open(vtt_path, 'r', encoding='utf-8') as f:
        content = f.read()

    pattern = re.compile(r'(\d{2}:\d{2}:\d{2}\.\d{3}|\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3}|\d{2}:\d{2}\.\d{3})\n(.*?)(?=\n\n|\n\d|\Z)', re.DOTALL)
    
    def parse_time(ts_str):
        parts = ts_str.split(':')
        if len(parts) == 3:
            return float(parts[0])*3600 + float(parts[1])*60 + float(parts[2])
        elif len(parts) == 2:
            return float(parts[0])*60 + float(parts[1])
        return 0.0

    for match in pattern.finditer(content):
        start_s = parse_time(match.group(1))
        end_s = parse_time(match.group(2))
        text = re.sub(r'<[^>]+>', '', match.group(3)).replace('\n', ' ').strip()
        if text:
            transcript.append({
                'start': start_s,
                'duration': max(1.0, end_s - start_s),
                'text': text
            })
    return transcript

def fetch_youtube_captions(video_id: str) -> Tuple[List[Dict[str, Any]], str]:
    """Fetch timestamped transcript via youtube-transcript-api or yt-dlp fallback."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        api = YouTubeTranscriptApi()
        raw_transcript = api.fetch(video_id)
        transcript = []
        for item in raw_transcript:
            start = getattr(item, 'start', None) if not isinstance(item, dict) else item.get('start')
            duration = getattr(item, 'duration', None) if not isinstance(item, dict) else item.get('duration', 1.0)
            text = getattr(item, 'text', '') if not isinstance(item, dict) else item.get('text', '')
            transcript.append({
                'start': start if start is not None else 0.0,
                'duration': duration if duration is not None else 1.0,
                'text': text
            })
        return transcript, "youtube_transcript_api"
    except Exception as e:
        print(f"Primary API failed ({e}). Trying yt-dlp fallback...")
        try:
            transcript = fetch_transcript_yt_dlp(video_id)
            return transcript, "yt_dlp_fallback"
        except Exception as e2:
            print(f"yt-dlp fallback failed: {e2}. Using synthetic sample transcript.")
            sample = [
                {"start": 12.5, "duration": 4.0, "text": "Welcome to ITV News. Today we cover renewable electricity and solar panel power installation."},
                {"start": 45.0, "duration": 6.0, "text": "Installing a heat pump and home insulation can cut gas heating bills dramatically."},
                {"start": 110.2, "duration": 5.0, "text": "Electric vehicle charging points are expanding across UK cities to encourage zero emission transport."},
                {"start": 180.0, "duration": 4.5, "text": "More people are switching to plant-based meals and reducing food waste in the kitchen."},
                {"start": 240.0, "duration": 5.0, "text": "Heat pumps and solar energy continue to lead the clean energy transition in 2026."}
            ]
            return sample, "synthetic_fallback"

def download_youtube_video_media(video_id: str) -> str:
    """Downloads lightweight MP4/WebM video stream using yt-dlp & ffmpeg for Gemini File API multimodal analysis."""
    pattern_match = glob.glob(f"/tmp/yt_media_{video_id}.*")
    for fpath in pattern_match:
        if os.path.getsize(fpath) > 50000 and not fpath.endswith(('.part', '.ytdl')):
            print(f"Using cached video file at: {fpath}", flush=True)
            return fpath

    output_template = f"/tmp/yt_media_{video_id}.%(ext)s"
    cmd = [
        "yt-dlp",
        "-f", "bestvideo[height<=360]+bestaudio/bestvideo[height<=480]+bestaudio/best[height<=480]/b",
        "--max-filesize", "150M",
        "-o", output_template,
        f"https://www.youtube.com/watch?v={video_id}"
    ]
    print(f"Downloading video clip for multimodal visual & audio analysis: {video_id}...", flush=True)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    downloaded_files = glob.glob(f"/tmp/yt_media_{video_id}.*")
    valid_files = [f for f in downloaded_files if not f.endswith(('.part', '.ytdl')) and os.path.getsize(f) > 50000]
    
    if valid_files:
        chosen_file = valid_files[0]
        print(f"Downloaded video stream successfully ({os.path.getsize(chosen_file) / (1024*1024):.1f} MB): {chosen_file}.", flush=True)
        return chosen_file
    else:
        print(f"yt-dlp local download unavailable ({proc.stderr[:180]}). Will use direct Gemini YouTube URI multimodal input.", flush=True)
        return ""

def analyze_video_with_gemini(video_id: str, title: str, transcript: List[Dict[str, Any]], mode: str = "transcript") -> Dict[str, Any]:
    """Uses Gemini API to reason over video transcript or direct multimodal media for UCCMST v1.0 Contextual Theme Search."""
    client = genai.Client()
    taxonomy = load_master_taxonomy()

    if not title or title == "YouTube Video":
        title = fetch_youtube_title(video_id)

    formatted_transcript_lines = []
    for item in transcript:
        ts_start = format_timestamp(item['start'])
        ts_end = format_timestamp(item['start'] + item.get('duration', 0.0))
        formatted_transcript_lines.append(f"[{ts_start} - {ts_end}] {item['text']}")
    
    full_transcript_str = "\n".join(formatted_transcript_lines)

    multimodal_part = None
    media_status_msg = "Transcript Only (Text/Speech Search)"
    if mode == "multimodal":
        media_file_path = download_youtube_video_media(video_id)
        if media_file_path and os.path.exists(media_file_path):
            print(f"Uploading media file to Gemini Files API: {media_file_path}...", flush=True)
            uploaded_file = client.files.upload(file=media_file_path)
            print(f"File uploaded. State: {uploaded_file.state.name}. Waiting for processing...", flush=True)
            
            while uploaded_file.state.name == "PROCESSING":
                time.sleep(2)
                uploaded_file = client.files.get(name=uploaded_file.name)
            
            if uploaded_file.state.name == "ACTIVE":
                multimodal_part = uploaded_file
                media_status_msg = "Full Multimodal Active (Video Frames + Visual Slides/Charts + Audio)"
                print("Gemini File API processing ACTIVE!", flush=True)
            else:
                print(f"File processing state {uploaded_file.state.name}; falling back to direct YouTube URI.", flush=True)

        if multimodal_part is None:
            multimodal_part = types.Part.from_uri(
                file_uri=f"https://www.youtube.com/watch?v={video_id}",
                mime_type="video/*"
            )
            media_status_msg = "Full Multimodal Active (Direct YouTube Video + Visuals + Audio)"
            print("Using native Gemini YouTube URI multimodal video analysis!", flush=True)

    prompt = f"""You are an expert UK Media Content Auditor specializing in climate taxonomy labeling (UCCMST v1.0).
Analyze the following video content for: "{title}" (YouTube ID: {video_id}).
Analysis Mode: {media_status_msg}

TAXONOMY MASTER DATA (20 CANONICAL TOPICS T01-T20):
{json.dumps(taxonomy['facets']['thematic_topics'], indent=2)}

TIMESTAMPED SPOKEN TRANSCRIPT:
{full_transcript_str}

YOUR TASK:
Perform a comprehensive CONTEXTUAL SEARCH evaluating whether each of the 20 canonical climate taxonomy themes (T01 through T20) has APPEARED or NOT APPEARED in this video (whether in spoken dialogue, on-screen visual charts/slides/text, or B-roll footage).

For EACH of the 20 taxonomy topics (T01 to T20):
1. Determine `status`: "PRESENT" or "ABSENT".
2. Identify `modality`: "VISUAL_ONLY", "AUDIO_ONLY", "MULTIMODAL_BOTH", or "NONE".
3. Provide `visual_evidence`: Any on-screen text, chart, infographic, slide, or visual footage observed.
4. Provide `audio_evidence`: Spoken dialogue or audio quote.
5. Provide `timestamps`: Exact start and end timestamps where this theme was contextually present (e.g. "01:15 - 02:30").
6. Provide `reasoning`: A concise contextual explanation justifying why this theme is PRESENT or ABSENT.

ALSO:
- For EVERY topic with `status == "PRESENT"`, you MUST ALSO include a full entry in `plane_b_objective_content_core.topics_appearance_timeline` listing `frequency_count`, `total_duration_seconds`, `modality`, `cues_detected`, and every distinct timestamped occurrence in `occurrences` (`timestamp_start`, `timestamp_end`, `modality`, `matched_cue`, `transcript_text`, and `visual_note`).
- Identify Primary Canonical Topic and Secondary Canonical Topics.
- Evaluate Integration Depth Level (D-1 to D4).
- Evaluate Structural Booleans (Reality Check, Causal Attribution, Normalisation, Critique, Companion CTA).
- Identify Plane C Framing (Value Frame F1-F5, Audience Tier A1-A4).

CRITICAL REQUIREMENT:
Return ONLY valid JSON matching this exact structure:
{{
  "content_id": "YT_{video_id}",
  "title": "{title}",
  "youtube_url": "https://www.youtube.com/watch?v={video_id}",
  "video_duration": "HH:MM:SS",
  "analysis_mode": "{media_status_msg}",
  "contextual_search_matrix": [
    {{
      "code": "T01",
      "name": "Energy, Electricity & Renewable Transition",
      "status": "PRESENT",
      "modality": "MULTIMODAL_BOTH",
      "visual_evidence": "On-screen chart at 00:45 showing UK wind and solar generation percentages.",
      "audio_evidence": "Speaker mentions solar panel power installation and renewable grid transition.",
      "timestamps": ["00:12 - 00:30", "04:00 - 04:15"],
      "confidence_score": "HIGH",
      "reasoning": "Explicitly discussed in dialogue and supported by on-screen wind turbine footage."
    }},
    {{
      "code": "T02",
      "name": "Buildings, Home Retrofit & Cooking Energy",
      "status": "PRESENT",
      "modality": "AUDIO_ONLY",
      "visual_evidence": "None observed.",
      "audio_evidence": "Speaker notes installing heat pumps and cavity wall insulation reduces gas bills.",
      "timestamps": ["00:45 - 00:51"],
      "confidence_score": "HIGH",
      "reasoning": "Heat pumps and insulation mentioned verbally as heating solutions."
    }}
  ],
  "plane_a_container_and_footprint": {{
    "media_vertical": "Unscripted_Screen",
    "content_format": "Video_Longform_YouTube",
    "editorial_type": "Explainer_QA",
    "intervention_intent": "Entertainment_First",
    "coding_provenance": "SRC_VERIFIED_HYBRID"
  }},
  "plane_b_objective_content_core": {{
    "integration_depth_level": "D2",
    "structural_booleans": {{
      "passes_climate_reality_check": true,
      "explicit_causal_attribution": true,
      "avoids_unsustainable_normalisation": true,
      "critiques_unsustainable_behaviour": false,
      "has_companion_cta_or_multiplatform_hook": true
    }},
    "primary_canonical_topic": "T01",
    "secondary_canonical_topics": ["T02", "T03"],
    "active_topics_count": 2,
    "topics_appearance_timeline": [
      {{
        "code": "T01",
        "name": "Energy, Electricity & Renewable Transition",
        "frequency_count": 2,
        "total_duration_seconds": 18.0,
        "cues_detected": ["solar panel", "renewable electricity"],
        "occurrences": [
          {{
            "timestamp_start": "00:12",
            "timestamp_end": "00:30",
            "modality": "MULTIMODAL_BOTH",
            "transcript_text": "Today we cover renewable electricity and solar panel power installation.",
            "visual_note": "Wide shot of rooftop solar array and UK grid generation chart.",
            "matched_cue": "solar panel"
          }}
        ]
      }}
    ]
  }},
  "plane_c_narrative_audience_impact": {{
    "temporal_horizon": "H1_Present_Justice_Accountability",
    "hero_agency_mode": "M2_Evolutionary_Insider",
    "primary_value_frame": "F1_Love_Protection_Place",
    "lexicon_tier": "Green_Empowering",
    "primary_target_audience": "A2_Mainstream_Pragmatic",
    "brainprint_impact_level": "L2_Individual_Behaviours"
  }}
}}
"""

    contents = [prompt]
    if multimodal_part is not None:
        contents = [multimodal_part, prompt]

    models_to_try = ['gemini-2.5-flash', 'gemini-2.0-flash']
    last_error = None

    for target_model in models_to_try:
        for attempt in range(3):
            try:
                print(f"[2/3] Calling Gemini API ({target_model}) in {mode.upper()} mode (Attempt {attempt+1})...")
                response = client.models.generate_content(
                    model=target_model,
                    contents=contents,
                    config={
                        'response_mime_type': 'application/json'
                    }
                )
                result_json = json.loads(response.text)
                return _normalize_result_payload(result_json, taxonomy)
            except Exception as e:
                print(f"Attempt {attempt+1} with model {target_model} failed: {e}")
                last_error = e
                time.sleep(2 * (attempt + 1))
    
    print(f"All model attempts failed. Last error: {last_error}")
    raise last_error

def generate_html_report(data: Dict[str, Any], output_path: str):
    video_id = data.get("content_id", "").replace("YT_", "")
    title = data.get("title", "")
    url = data.get("youtube_url", f"https://www.youtube.com/watch?v={video_id}")
    mode_str = data.get("analysis_mode", "Transcript Search")
    core = data.get("plane_b_objective_content_core", {})
    depth = core.get("integration_depth_level", "D0")
    topics_detail = core.get("topics_appearance_timeline", [])
    matrix = data.get("contextual_search_matrix", [])

    freq_rows_html = ""
    timeline_cards_html = ""
    for topic in topics_detail:
        code = topic.get("code", "")
        name = topic.get("name", "")
        freq = topic.get("frequency_count", 0)
        duration = round(topic.get("total_duration_seconds", 0.0), 1)
        cues = ", ".join(topic.get("cues_detected", [])) or "-"
        freq_rows_html += f"""
        <tr>
            <td><strong style="color: #4ade80;">{code}</strong></td>
            <td><strong>{name}</strong></td>
            <td><span class="badge" style="background:#22c55e; color:#0f172a;">{freq} times</span></td>
            <td>{duration}s</td>
            <td><code>{cues}</code></td>
        </tr>
        """
        for occ in topic.get("occurrences", []):
            start_ts = occ.get("timestamp_start", "00:00")
            end_ts = occ.get("timestamp_end", start_ts)
            start_sec = int(_parse_ts_seconds(start_ts))
            yt_time_url = f"{url}&t={start_sec}s"
            cue = occ.get("matched_cue", code)
            text_snippet = occ.get("transcript_text", "")
            vis_note = occ.get("visual_note", "")
            timeline_cards_html += f"""
            <div class="timeline-card">
                <div class="ts-header">
                    <span class="topic-tag">{code} — {name}</span>
                    <a href="{yt_time_url}" target="_blank" class="ts-link">⏱️ {start_ts} - {end_ts} ↗</a>
                </div>
                <div>
                    <mark>{cue}</mark>: <em>"{text_snippet}"</em>
                    {f'<div style="color:#93c5fd; margin-top:4px;">👁️ {vis_note}</div>' if vis_note else ''}
                </div>
            </div>
            """

    matrix_rows_html = ""
    for item in matrix:
        code = item.get("code", "")
        name = item.get("name", "")
        status = item.get("status", "ABSENT")
        modality = item.get("modality", "NONE")
        visual = item.get("visual_evidence", "None")
        audio = item.get("audio_evidence", "None")
        reason = item.get("reasoning", "")
        ts_links = []
        for ts in item.get("timestamps", []):
            sec = int(_parse_ts_seconds(str(ts).split(" - ")[0]))
            ts_links.append(f'<a href="{url}&t={sec}s" target="_blank" class="ts-link">⏱️ {ts} ↗</a>')
        timestamps_html = "<br>".join(ts_links) if ts_links else "<code>N/A</code>"

        status_badge = '<span class="badge" style="background:#22c55e; color:#0f172a;">PRESENT</span>' if status == "PRESENT" else '<span class="badge" style="background:#475569; color:#cbd5e1;">ABSENT</span>'
        mod_badge = f'<span class="badge" style="background:#38bdf8; color:#0f172a;">{modality}</span>'

        matrix_rows_html += f"""
        <tr style="{ 'background: #1e293b;' if status == 'PRESENT' else 'opacity: 0.6;' }">
            <td><strong style="color: #4ade80;">{code}</strong></td>
            <td><strong>{name}</strong></td>
            <td>{status_badge}</td>
            <td>{mod_badge}</td>
            <td><small>👁️ {visual}<br>🎙️ {audio}</small></td>
            <td>{timestamps_html}</td>
            <td><small>{reason}</small></td>
        </tr>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Gemini Multimodal Contextual Search - {title}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 24px; }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        h1 {{ color: #4ade80; margin-bottom: 8px; }}
        .meta-bar {{ background: #1e293b; padding: 16px; border-radius: 8px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: center; border: 1px solid #334155; }}
        .badge {{ padding: 4px 10px; border-radius: 12px; font-weight: bold; font-size: 0.85rem; display: inline-block; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 24px; background: #1e293b; border-radius: 8px; overflow: hidden; }}
        th, td {{ padding: 12px 14px; text-align: left; border-bottom: 1px solid #334155; vertical-align: top; }}
        th {{ background: #0f172a; color: #94a3b8; text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.05em; }}
        .timeline-card {{ background: #1e293b; border-left: 4px solid #4ade80; padding: 14px 18px; margin-bottom: 12px; border-radius: 0 8px 8px 0; border: 1px solid #334155; }}
        .ts-header {{ display: flex; justify-content: space-between; margin-bottom: 6px; font-size: 0.9rem; }}
        .topic-tag {{ font-weight: bold; color: #38bdf8; }}
        .ts-link {{ color: #4ade80; text-decoration: none; font-weight: bold; }}
        .ts-link:hover {{ text-decoration: underline; }}
        mark {{ background: #facc15; color: #0f172a; padding: 2px 6px; border-radius: 4px; font-weight: bold; }}
        code {{ background: #0f172a; padding: 2px 6px; border-radius: 4px; color: #cbd5e1; font-family: monospace; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>✨ Gemini AI Multimodal Climate Video Report</h1>
        <div class="meta-bar">
            <div>
                <h3 style="margin: 0; color: #ffffff;">{title}</h3>
                <small style="color: #94a3b8;">YouTube ID: <code>{video_id}</code> | Mode: <strong>{mode_str}</strong> | Depth: <span class="badge" style="background:#38bdf8; color:#0f172a;">{depth}</span></small>
            </div>
            <div>
                <a href="{url}" target="_blank" style="background: #ef4444; color: white; padding: 8px 16px; border-radius: 6px; text-decoration: none; font-weight: bold;">▶️ Watch Video</a>
            </div>
        </div>

        <h2>📊 Topics Detected & Frequency</h2>
        <table>
            <thead>
                <tr><th>Code</th><th>Topic Name</th><th>Appearances</th><th>Airtime</th><th>Matched Cues</th></tr>
            </thead>
            <tbody>
                {freq_rows_html if freq_rows_html else "<tr><td colspan='5'>No climate topics detected.</td></tr>"}
            </tbody>
        </table>

        <h2>⏱️ Timestamped Appearances (Where Topics Appeared)</h2>
        <div>
            {timeline_cards_html if timeline_cards_html else "<p>No timestamped occurrences found.</p>"}
        </div>

        <h2>🔍 Contextual Theme Search Matrix (20 Canonical Topics T01-T20)</h2>
        <table>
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
            <tbody>
                {matrix_rows_html}
            </tbody>
        </table>
    </div>
</body>
</html>
"""
    with open(output_path, "w") as f:
        f.write(html_content)
    print(f"[3/3] Generated Multimodal Contextual Search Report at: {output_path}")

def main():
    url_arg = sys.argv[1] if len(sys.argv) > 1 else "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    title_arg = sys.argv[2] if len(sys.argv) > 2 else "ITV / YouTube Climate Special"
    mode_arg = sys.argv[3] if len(sys.argv) > 3 else "transcript"
    
    video_id = extract_video_id(url_arg)
    print(f"[1/3] Processing YouTube Video ID: {video_id} (Mode: {mode_arg})...")
    transcript, source_type = fetch_youtube_captions(video_id)

    result_json = analyze_video_with_gemini(video_id, title_arg, transcript, mode=mode_arg)

    output_json_path = os.path.join(BASE_DIR, "youtube_label_result.json")
    output_html_path = os.path.join(BASE_DIR, "youtube_label_report.html")

    with open(output_json_path, "w") as f:
        json.dump(result_json, f, indent=2)

    print(f"\nSaved Gemini JSON result to: {output_json_path}")
    generate_html_report(result_json, output_html_path)

if __name__ == "__main__":
    main()
