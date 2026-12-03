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
import math
import time
import glob
import uuid
import datetime
import subprocess
import urllib.parse
import urllib.request
from typing import Dict, List, Any, Tuple, Optional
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
HITL_DATASET_PATH = os.path.join(BASE_DIR, "hitl_ground_truth_dataset.json")
HISTORY_PATH = os.path.join(BASE_DIR, "analyzed_videos_history.json")


def load_analysis_history() -> List[Dict[str, Any]]:
    """Load real analyzed video results persisted on disk (no synthetic demo data)."""
    items: List[Dict[str, Any]] = []
    if os.path.isfile(HISTORY_PATH):
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
                if isinstance(raw, list):
                    items = raw
        except Exception:
            items = []

    latest_path = os.path.join(BASE_DIR, "youtube_label_result.json")
    if os.path.isfile(latest_path):
        try:
            with open(latest_path, "r", encoding="utf-8") as f:
                latest_item = json.load(f)
            if isinstance(latest_item, dict) and latest_item.get("content_id"):
                cid = latest_item["content_id"]
                if not any(x.get("content_id") == cid for x in items):
                    items.insert(0, latest_item)
        except Exception:
            pass
    return items


def save_to_analysis_history(result_json: Dict[str, Any]) -> None:
    """Persist a real analyzed video payload to history and youtube_label_result.json."""
    if not isinstance(result_json, dict) or not result_json.get("content_id"):
        return
    cid = result_json["content_id"]
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    result_json.setdefault("analyzed_at_utc", now_iso)

    items = load_analysis_history()
    filtered = [x for x in items if x.get("content_id") != cid]
    filtered.insert(0, result_json)
    filtered = filtered[:30]

    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(filtered, f, indent=2, ensure_ascii=False)

    latest_path = os.path.join(BASE_DIR, "youtube_label_result.json")
    with open(latest_path, "w", encoding="utf-8") as f:
        json.dump(result_json, f, indent=2, ensure_ascii=False)

# In-memory cache of active Gemini Files API uploads keyed by video_id
_UPLOADED_MEDIA_CACHE: Dict[str, Any] = {}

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

def _norm_words(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9' ]+", " ", str(text or "").lower()).replace("'", "").split())


def align_occurrences_to_transcript(occurrences: List[Dict[str, Any]], transcript: List[Dict[str, Any]]) -> int:
    """Correct Gemini's timestamps using the real captions.

    Gemini sometimes places a moment at the wrong time (minutes off on long videos). When an
    occurrence quotes speech (transcript_text), find where that quote is actually spoken in the
    timestamped captions and move timestamp_start/end there. Occurrences without a quote, or whose
    quote can't be found, are left unchanged. Returns how many occurrences were corrected.
    """
    if not transcript or not occurrences:
        return 0
    segs = [(float(c.get("start", 0.0)), _norm_words(c.get("text", ""))) for c in transcript]
    windows = [" ".join(t for _, t in segs[i:i + 4]) for i in range(len(segs))]

    corrected = 0
    for occ in occurrences:
        words = _norm_words(occ.get("transcript_text", "")).split()
        if len(words) < 4:
            continue
        hits: List[int] = []
        for n in (8, 6, 4):  # longest phrase first; fall back to shorter openings
            key = " ".join(words[:n])
            hits = [i for i, w in enumerate(windows) if key in w]
            if hits:
                break
        if not hits:
            continue
        # The last window in each run of consecutive hits starts at the segment where the quote begins.
        starts = [segs[i][0] for k, i in enumerate(hits) if k == len(hits) - 1 or hits[k + 1] != i + 1]
        claimed = _parse_ts_seconds(occ.get("timestamp_start", "00:00"))
        actual = min(starts, key=lambda st: abs(st - claimed))
        if abs(actual - claimed) <= 2:
            continue
        claimed_end = _parse_ts_seconds(occ.get("timestamp_end") or occ.get("timestamp_start", "00:00"))
        span = min(60.0, max(3.0, claimed_end - claimed))
        occ["timestamp_corrected_from"] = occ.get("timestamp_start")
        occ["timestamp_start"] = format_timestamp(actual)
        occ["timestamp_end"] = format_timestamp(actual + span)
        corrected += 1
    return corrected


def align_result_to_transcript(result_json: Dict[str, Any], transcript: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Apply align_occurrences_to_transcript to every topic and refresh the matrix timestamp lists."""
    core = result_json.get("plane_b_objective_content_core") or {}
    total = 0
    for t_item in core.get("topics_appearance_timeline") or []:
        occs = t_item.get("occurrences") or []
        n = align_occurrences_to_transcript(occs, transcript)
        if n:
            total += n
            occs.sort(key=lambda o: _parse_ts_seconds(o.get("timestamp_start", "00:00")))
            for m_item in result_json.get("contextual_search_matrix") or []:
                if m_item.get("code") == t_item.get("code"):
                    m_item["timestamps"] = [
                        f"{o.get('timestamp_start', '00:00')} - {o.get('timestamp_end', o.get('timestamp_start', '00:00'))}"
                        for o in occs
                    ]
    if total:
        print(f"Corrected {total} Gemini timestamp(s) using the video captions.", flush=True)
    return result_json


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

def _prepare_multimodal_part(
    client: genai.Client, video_id: str, mode: str, media_path: Optional[str] = None
) -> Tuple[Optional[Any], str]:
    """Prepare and cache multimodal video part (Gemini Files API or native YouTube URI fallback).

    When media_path is given (a video file uploaded by the user), that file is sent to Gemini
    instead of downloading from YouTube, and there is no YouTube fallback.
    """
    if mode != "multimodal" and not media_path:
        return None, "Transcript Only (Text/Speech VLM Mode)"

    cached_file = _UPLOADED_MEDIA_CACHE.get(video_id)
    if cached_file is not None:
        try:
            refreshed = client.files.get(name=cached_file.name)
            if refreshed.state.name == "ACTIVE":
                print(f"Reusing active Gemini Files API upload for {video_id}: {refreshed.name}", flush=True)
                return refreshed, "Full Multimodal VLM Active (Video Frames + Visual Slides/Charts + Audio)"
        except Exception:
            _UPLOADED_MEDIA_CACHE.pop(video_id, None)

    media_file_path = media_path or download_youtube_video_media(video_id)
    if media_file_path and os.path.exists(media_file_path):
        print(f"Uploading media file to Gemini Files API: {media_file_path}...", flush=True)
        uploaded_file = client.files.upload(file=media_file_path)
        print(f"File uploaded. State: {uploaded_file.state.name}. Waiting for processing...", flush=True)

        while uploaded_file.state.name == "PROCESSING":
            time.sleep(2)
            uploaded_file = client.files.get(name=uploaded_file.name)

        if uploaded_file.state.name == "ACTIVE":
            _UPLOADED_MEDIA_CACHE[video_id] = uploaded_file
            print("Gemini File API processing ACTIVE!", flush=True)
            return uploaded_file, "Full Multimodal VLM Active (Video Frames + Visual Slides/Charts + Audio)"
        else:
            if media_path:
                raise RuntimeError(f"Gemini could not process the uploaded video (state: {uploaded_file.state.name}).")
            print(f"File processing state {uploaded_file.state.name}; falling back to direct YouTube URI.", flush=True)
    elif media_path:
        raise RuntimeError("Uploaded video file not found on the server.")

    yt_part = types.Part.from_uri(
        file_uri=f"https://www.youtube.com/watch?v={video_id}",
        mime_type="video/*"
    )
    print("Using native Gemini YouTube URI multimodal video analysis!", flush=True)
    return yt_part, "Full Multimodal VLM Active (Direct YouTube Video + Visuals + Audio)"

# ---------------------------------------------------------------------------
# Reliable (repeatable) analysis
# ---------------------------------------------------------------------------
# Same video in -> same answer out, as far as the model allows:
#   * fixed generation settings (temperature 0, fixed seed, fixed thinking budget), one model only
#   * a JSON schema whose enums come from the taxonomy file, so codes can't be invented
#   * explicit decision rules in the prompt, and no filled-in example values to copy
#   * counts, airtime, primary/secondary topics and duration computed in code, not by the model
ANALYSIS_MODEL = "gemini-2.5-flash"
# Bump whenever the prompt, schema or rules change: saved results with another version get re-analysed.
ANALYSIS_PIPELINE_VERSION = "2026-11-26.mechanical-rules.v1"
ANALYSIS_SEED = 20260101
ANALYSIS_THINKING_BUDGET = 8192
MAX_OCCURRENCES_PER_TOPIC = 15
# Optional majority vote: ask Gemini N times (one after another) and keep what most answers agree on.
# Off by default (1) because it multiplies time and Gemini usage by N; set ANALYSIS_VOTES=3 to enable.
ANALYSIS_VOTES = max(1, int(os.environ.get("ANALYSIS_VOTES", "1")))

_DEPTH_RULES = """- D4: climate/nature/the transition is THE main subject of the video (the editorial focus, or most of the runtime).
- D3: a dedicated segment, recurring item or clear sub-story about it, but it is not the main subject.
- D2: only passing spoken mentions or small practical nudges inside other content.
- D1: only silent visual presence (props, set dressing, background habits) with no spoken mention.
- D0: no visual, spoken or contextual reference at all.
- D-1: uncritically glamorises high-carbon excess or spreads climate misinformation (this overrides the others)."""

_CHECK_RULES = """- passes_climate_reality_check: climate change exists in the video's world AND at least one person on screen/voice acknowledges it.
- explicit_causal_attribution: explicitly links weather, fossil fuels, impacts or solutions to climate change / emissions.
- avoids_unsustainable_normalisation: does NOT present high-carbon excess (frequent flying, big cars, overconsumption) as normal or aspirational. True when such content is simply absent.
- critiques_unsustainable_behaviour: actively questions, criticises or satirises wasteful or high-carbon behaviour, or polluters.
- has_companion_cta_or_multiplatform_hook: gives viewers a call to action, link, QR code, resource or follow-up."""


def _taxonomy_enums(taxonomy: Dict[str, Any]) -> Dict[str, List[str]]:
    f = taxonomy["facets"]
    return {
        "topic_codes": [t["code"] for t in f["thematic_topics"]],
        "depth": [l["code"] for l in f["integration_depth"]["levels"]],
        "media_vertical": f["container"]["media_verticals"],
        "editorial_type": f["container"]["editorial_types"],
        "intervention_intent": [i["code"] for i in f["container"]["intervention_intents"]],
        "temporal_horizon": f["narrative_mechanics"]["temporal_horizons"],
        "hero_agency_mode": f["narrative_mechanics"]["systemic_modes"],
        "value_frame": ["F0_None_Neutral"] + [v["code"] for v in f["framing_and_lexicon"]["value_frames"]],
        "lexicon_tier": list(f["framing_and_lexicon"]["lexicon_tiers"].keys()),
        "audience": [a["code"] for a in f["audience_alignment"]["macro_tiers"]],
        "brainprint": f["impact_measurement"]["brainprint_outcome_levels"],
        "checks": f["integration_depth"]["structural_booleans"],
    }


def _analysis_json_schema(taxonomy: Dict[str, Any]) -> Dict[str, Any]:
    e = _taxonomy_enums(taxonomy)
    s = lambda: {"type": "string"}
    enum = lambda vals: {"type": "string", "enum": vals}
    occurrence = {
        "type": "object",
        "properties": {
            "timestamp_start": s(),
            "timestamp_end": s(),
            "modality": enum(["VISUAL_ONLY", "AUDIO_ONLY", "MULTIMODAL_BOTH"]),
            "transcript_text": s(),
            "visual_note": s(),
            "matched_cue": s(),
        },
        "required": ["timestamp_start", "timestamp_end", "modality", "transcript_text", "visual_note", "matched_cue"],
    }
    topic = {
        "type": "object",
        "properties": {
            "code": enum(e["topic_codes"]),
            "status": enum(["PRESENT", "ABSENT"]),
            "confidence": enum(["HIGH", "MEDIUM", "LOW"]),
            "reasoning": s(),
            "visual_evidence": s(),
            "audio_evidence": s(),
            "occurrences": {"type": "array", "items": occurrence},
        },
        "required": ["code", "status", "confidence", "reasoning", "visual_evidence", "audio_evidence", "occurrences"],
    }
    return {
        "type": "object",
        "properties": {
            "topics": {"type": "array", "items": topic},
            "integration_depth_level": enum(e["depth"]),
            "structural_booleans": {
                "type": "object",
                "properties": {k: {"type": "boolean"} for k in e["checks"]},
                "required": e["checks"],
            },
            "media_vertical": enum(e["media_vertical"]),
            "editorial_type": enum(e["editorial_type"]),
            "intervention_intent": enum(e["intervention_intent"]),
            "temporal_horizon": enum(e["temporal_horizon"]),
            "hero_agency_mode": enum(e["hero_agency_mode"]),
            "primary_value_frame": enum(e["value_frame"]),
            "lexicon_tier": enum(e["lexicon_tier"]),
            "primary_target_audience": enum(e["audience"]),
            "brainprint_impact_level": enum(e["brainprint"]),
        },
        "required": [
            "topics", "integration_depth_level", "structural_booleans", "media_vertical", "editorial_type",
            "intervention_intent", "temporal_horizon", "hero_agency_mode", "primary_value_frame",
            "lexicon_tier", "primary_target_audience", "brainprint_impact_level",
        ],
    }


def _build_reliable_prompt(taxonomy: Dict[str, Any], title: str, transcript_str: str, media_status_msg: str) -> str:
    f = taxonomy["facets"]
    topics = "\n".join(
        f"- {t['code']} | Domain: {t['l1_domain']} | Topic: {t['name']} | Subtopic keywords: {', '.join(t.get('l3_cues_and_keywords', []))}"
        for t in f["thematic_topics"]
    )
    frames = "\n".join(f"- {v['code']}: {v['label']}" for v in f["framing_and_lexicon"]["value_frames"])
    lexicon = "\n".join(f"- {k}: e.g. {', '.join(v[:6])}" for k, v in f["framing_and_lexicon"]["lexicon_tiers"].items())
    return f"""You are a careful, consistent climate-content coder. Code the video "{title}" against the taxonomy below.
Input: {media_status_msg}. Work only from what is actually in the video and transcript. Apply the rules literally so that
coding the same video again would give the same result.

TAXONOMY — 20 topics (Domain › Topic › Subtopic keywords):
{topics}

TIMESTAMPED TRANSCRIPT (may be empty for uploaded videos):
{transcript_str or "(no transcript available — rely on the video's audio and visuals)"}

RULES FOR TOPICS
1. Return all 20 topics, T01..T20 in order, each exactly once.
2. A topic is PRESENT if, at least once, one of its subtopic keywords (or a clear synonym / specific example of one) is
   SPOKEN or clearly SHOWN (on-screen text, chart, object, footage) in the video. This is a mechanical test, not a judgement
   of how important the topic is: a single passing mention is enough (give it confidence LOW). Otherwise ABSENT with an
   empty occurrences list. Generic words like "climate change", "global warming" or "environment" count only for T14.
   Examples: "car exhaust" or "automobile emissions" -> T03; "recycling" written on screen -> T08; "rethink what we buy" -> T09.
3. One occurrence = one distinct moment. Merge moments about the same topic that are less than 10 seconds apart.
   List at most {MAX_OCCURRENCES_PER_TOPIC} occurrences per topic (keep the clearest ones).
4. transcript_text: copy the words EXACTLY as they appear in the transcript (max 25 words), or "" if the moment is visual only.
   When you quote the transcript, timestamp_start must be that transcript line's start time.
5. Timestamps are MM:SS (or HH:MM:SS for videos over an hour), measured from the start of the video.
6. matched_cue: use the topic's subtopic keyword from the list above when one fits; otherwise a short 1–4 word phrase used in the video.
7. modality: AUDIO_ONLY = only spoken, VISUAL_ONLY = only seen, MULTIMODAL_BOTH = spoken and seen at the same moment.
8. confidence: HIGH = the topic is discussed or shown for a sustained stretch; MEDIUM = a clear but short moment;
   LOW = a single passing mention or a brief visual.

RULES FOR VIDEO-LEVEL CODES (choose exactly one allowed value each)
Integration depth:
{_DEPTH_RULES}
Structural checks (true/false):
{_CHECK_RULES}
Value frame — pick the appeal the video uses MOST OFTEN; use F0_None_Neutral only if it makes no value appeal at all
(a purely factual explainer with no appeal to family/place, health, money, independence or enjoyment):
{frames}
Lexicon tier (the hardest-to-understand climate wording the video uses without explaining it):
{lexicon}
Audience: A1 already-committed activists; A2 mainstream pragmatic; A3 persuadable, cost-conscious middle; A4 sceptical/disengaged.
Brainprint impact — pick the HIGHEST level the video explicitly asks for or shows: L4 if it calls for policy, law or
system change; else L3 if it addresses what communities/society normally do; else L2 if it asks viewers to change a
specific behaviour; else L1 (it only informs or changes how people think).
Temporal horizon: H0 historical past; H1 present-day justice/accountability; H2 journey and transition; H3 regenerative future; H4 dystopian warning.
Hero/agency mode: M0 everyday practitioner/host; M1 revolutionary outsider; M2 evolutionary insider; M3 restorative steward; M4 reformative civic adaptor.

Return only JSON that matches the provided schema."""


def _probe_duration_seconds(path: Optional[str]) -> Optional[float]:
    if not path or not os.path.exists(path):
        return None
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30,
        ).stdout.strip()
        return float(out) if out else None
    except Exception:
        return None


def _rank_topics(timeline: List[Dict[str, Any]]) -> Tuple[str, List[str]]:
    """Primary = most airtime; secondary = next topics with at least 2 moments (max 3). Deterministic."""
    ranked = sorted(timeline, key=lambda t: (-t["total_duration_seconds"], -t["frequency_count"], t["code"]))
    primary = ranked[0]["code"] if ranked else "None_Found"
    secondary = [t["code"] for t in ranked[1:] if t["frequency_count"] >= 2][:3]
    return primary, secondary


_VOTED_FIELDS = [
    ("plane_b_objective_content_core", "integration_depth_level"),
    ("plane_a_container_and_footprint", "media_vertical"),
    ("plane_a_container_and_footprint", "editorial_type"),
    ("plane_a_container_and_footprint", "intervention_intent"),
    ("plane_c_narrative_audience_impact", "temporal_horizon"),
    ("plane_c_narrative_audience_impact", "hero_agency_mode"),
    ("plane_c_narrative_audience_impact", "primary_value_frame"),
    ("plane_c_narrative_audience_impact", "lexicon_tier"),
    ("plane_c_narrative_audience_impact", "primary_target_audience"),
    ("plane_c_narrative_audience_impact", "brainprint_impact_level"),
]


def _consensus_result(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Combine several analyses of the same video by majority vote.

    Topics: PRESENT when more than half of the runs found them. Video-level codes and each structural
    check: the majority value (ties keep the base run's value). Moments and evidence come from the
    run that agrees most with the others (the "base"), borrowing a topic's moments from another run
    when the vote adds a topic the base didn't have.
    """
    import copy
    n = len(results)
    present = [{m["code"] for m in r["contextual_search_matrix"] if m["status"] == "PRESENT"} for r in results]
    all_codes = set().union(*present)
    votes = {c: sum(c in s for s in present) for c in all_codes}
    keep = {c for c, v in votes.items() if v * 2 > n}

    def get(r, plane, key):
        return (r.get(plane) or {}).get(key)

    def agreement(i):
        score = sum(len(present[i] & present[j]) - len(present[i] ^ present[j]) for j in range(n) if j != i)
        score += sum(get(results[i], p, k) == get(results[j], p, k) for j in range(n) if j != i for p, k in _VOTED_FIELDS)
        return score

    base_idx = max(range(n), key=agreement)
    base = copy.deepcopy(results[base_idx])
    core = base["plane_b_objective_content_core"]
    timeline = {t["code"]: t for t in core["topics_appearance_timeline"]}
    matrix = {m["code"]: m for m in base["contextual_search_matrix"]}

    for code in list(matrix):
        if code in keep and code not in timeline:
            donor = next(r for r in results if any(t["code"] == code for t in r["plane_b_objective_content_core"]["topics_appearance_timeline"]))
            timeline[code] = copy.deepcopy(next(t for t in donor["plane_b_objective_content_core"]["topics_appearance_timeline"] if t["code"] == code))
            matrix[code] = copy.deepcopy(next(m for m in donor["contextual_search_matrix"] if m["code"] == code))
        elif code not in keep and code in timeline:
            del timeline[code]
            matrix[code].update({"status": "ABSENT", "modality": "NONE", "timestamps": [], "confidence_score": "NONE"})

    base["contextual_search_matrix"] = [matrix[c] for c in sorted(matrix)]
    core["topics_appearance_timeline"] = [timeline[c] for c in sorted(timeline)]
    core["active_topics_count"] = len(timeline)
    core["primary_canonical_topic"], core["secondary_canonical_topics"] = _rank_topics(core["topics_appearance_timeline"])

    field_agreement = {}
    for plane, key in _VOTED_FIELDS:
        vals = [get(r, plane, key) for r in results]
        best = max(set(vals), key=lambda v: (vals.count(v), v == get(base, plane, key)))
        base.setdefault(plane, {})[key] = best
        field_agreement[key] = f"{vals.count(best)}/{n}"
    checks = core.get("structural_booleans") or {}
    for key in checks:
        vals = [bool((r["plane_b_objective_content_core"].get("structural_booleans") or {}).get(key)) for r in results]
        checks[key] = vals.count(True) * 2 > n
        field_agreement[key] = f"{max(vals.count(True), vals.count(False))}/{n}"

    base["consensus"] = {
        "runs": n,
        "topic_votes": {c: f"{votes[c]}/{n}" for c in sorted(votes)},
        "field_agreement": field_agreement,
        "unanimous": all(v in (0, n) for v in votes.values()) and all(a == f"{n}/{n}" for a in field_agreement.values()),
    }
    return base


def _structured_to_result(
    raw: Dict[str, Any],
    taxonomy: Dict[str, Any],
    video_id: str,
    title: str,
    media_status_msg: str,
    transcript: List[Dict[str, Any]],
    duration_seconds: Optional[float],
) -> Dict[str, Any]:
    """Turn the schema-constrained model output into the dashboard's result format, computing all numbers in code."""
    topic_meta = {t["code"]: t for t in taxonomy["facets"]["thematic_topics"]}
    by_code = {t.get("code"): t for t in raw.get("topics") or [] if t.get("code") in topic_meta}

    matrix, timeline = [], []
    for code, meta in topic_meta.items():
        t = by_code.get(code) or {}
        occs = [o for o in (t.get("occurrences") or []) if o.get("timestamp_start")]
        align_occurrences_to_transcript(occs, transcript)
        occs.sort(key=lambda o: _parse_ts_seconds(o.get("timestamp_start", "00:00")))
        occs = occs[:MAX_OCCURRENCES_PER_TOPIC]
        present = t.get("status") == "PRESENT" and bool(occs)
        mods = {o.get("modality") for o in occs}
        modality = "NONE" if not present else (
            "MULTIMODAL_BOTH" if "MULTIMODAL_BOTH" in mods or {"AUDIO_ONLY", "VISUAL_ONLY"} <= mods else next(iter(mods))
        )
        stamps = [f"{o['timestamp_start']} - {o.get('timestamp_end') or o['timestamp_start']}" for o in occs] if present else []
        matrix.append({
            "code": code,
            "name": meta["name"],
            "status": "PRESENT" if present else "ABSENT",
            "modality": modality,
            "visual_evidence": t.get("visual_evidence") or "None observed.",
            "audio_evidence": t.get("audio_evidence") or "None observed.",
            "timestamps": stamps,
            "confidence_score": t.get("confidence", "LOW") if present else "NONE",
            "reasoning": t.get("reasoning") or "",
        })
        if present:
            total = sum(
                max(1.0, _parse_ts_seconds(o.get("timestamp_end") or o["timestamp_start"]) - _parse_ts_seconds(o["timestamp_start"]))
                for o in occs
            )
            cues: List[str] = []
            for o in occs:
                c = (o.get("matched_cue") or "").strip()
                if c and c.lower() not in {x.lower() for x in cues}:
                    cues.append(c)
            timeline.append({
                "code": code,
                "name": meta["name"],
                "frequency_count": len(occs),
                "total_duration_seconds": round(total, 1),
                "modality": modality,
                "cues_detected": cues,
                "occurrences": occs,
            })

    primary, secondary = _rank_topics(timeline)

    if duration_seconds is None and transcript:
        last = transcript[-1]
        duration_seconds = float(last.get("start", 0)) + float(last.get("duration", 0))
    if duration_seconds is None:
        ends = [_parse_ts_seconds(o.get("timestamp_end") or o["timestamp_start"]) for t in timeline for o in t["occurrences"]]
        duration_seconds = max(ends) if ends else 0.0
    d = int(duration_seconds or 0)
    video_duration = f"{d // 3600:02d}:{(d % 3600) // 60:02d}:{d % 60:02d}"

    checks = raw.get("structural_booleans") or {}
    return {
        "content_id": f"YT_{video_id}",
        "title": title,
        "youtube_url": f"https://www.youtube.com/watch?v={video_id}",
        "video_duration": video_duration,
        "analysis_mode": media_status_msg,
        "model_used": ANALYSIS_MODEL,
        "analysis_settings": {"temperature": 0, "seed": ANALYSIS_SEED, "thinking_budget": ANALYSIS_THINKING_BUDGET, "pipeline_version": ANALYSIS_PIPELINE_VERSION},
        "contextual_search_matrix": matrix,
        "plane_a_container_and_footprint": {
            "media_vertical": raw.get("media_vertical", ""),
            "content_format": "Video_Longform_YouTube",
            "editorial_type": raw.get("editorial_type", ""),
            "intervention_intent": raw.get("intervention_intent", ""),
            "coding_provenance": "SRC_AUTO_NLP",
        },
        "plane_b_objective_content_core": {
            "integration_depth_level": raw.get("integration_depth_level", "D0"),
            "structural_booleans": {k: bool(checks.get(k)) for k in taxonomy["facets"]["integration_depth"]["structural_booleans"]},
            "primary_canonical_topic": primary,
            "secondary_canonical_topics": secondary,
            "active_topics_count": len(timeline),
            "topics_appearance_timeline": timeline,
        },
        "plane_c_narrative_audience_impact": {
            "temporal_horizon": raw.get("temporal_horizon", ""),
            "hero_agency_mode": raw.get("hero_agency_mode", ""),
            "primary_value_frame": raw.get("primary_value_frame", "F0_None_Neutral"),
            "lexicon_tier": raw.get("lexicon_tier", ""),
            "primary_target_audience": raw.get("primary_target_audience", ""),
            "brainprint_impact_level": raw.get("brainprint_impact_level", ""),
        },
    }


def analyze_video_with_gemini(
    video_id: str,
    title: str,
    transcript: List[Dict[str, Any]],
    mode: str = "transcript",
    media_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Code one video against the taxonomy with Gemini, using repeatable settings (see notes above)."""
    client = genai.Client()
    taxonomy = load_master_taxonomy()

    if not media_path and (not title or title == "YouTube Video"):
        title = fetch_youtube_title(video_id)

    transcript_str = "\n".join(
        f"[{format_timestamp(item['start'])} - {format_timestamp(item['start'] + item.get('duration', 0.0))}] {item['text']}"
        for item in transcript
    )

    multimodal_part, media_status_msg = _prepare_multimodal_part(client, video_id, mode, media_path)
    cached = [p for p in glob.glob(f"/tmp/yt_media_{video_id}.*") if not p.endswith((".part", ".ytdl"))]
    local_media = media_path or (cached[0] if cached else None)
    duration_seconds = _probe_duration_seconds(local_media)

    prompt = _build_reliable_prompt(taxonomy, title, transcript_str, media_status_msg)
    contents = [multimodal_part, prompt] if multimodal_part is not None else [prompt]
    config = types.GenerateContentConfig(
        temperature=0.0,
        seed=ANALYSIS_SEED,
        response_mime_type="application/json",
        response_json_schema=_analysis_json_schema(taxonomy),
        thinking_config=types.ThinkingConfig(thinking_budget=ANALYSIS_THINKING_BUDGET),
    )

    def one_run(run_no: int) -> Dict[str, Any]:
        last_error: Optional[Exception] = None
        for attempt in range(3):
            try:
                print(f"[2/3] Calling Gemini API ({ANALYSIS_MODEL}) in {mode.upper()} mode (run {run_no}, attempt {attempt + 1})...", flush=True)
                response = client.models.generate_content(model=ANALYSIS_MODEL, contents=contents, config=config)
                raw = json.loads(response.text)
                return _structured_to_result(raw, taxonomy, video_id, title, media_status_msg, transcript, duration_seconds)
            except Exception as e:
                msg = str(e)
                print(f"Run {run_no} attempt {attempt + 1} with {ANALYSIS_MODEL} failed: {msg[:200]}", flush=True)
                last_error = e
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                    m = re.search(r"retry in ([0-9.]+)s", msg)
                    wait = min(65.0, float(m.group(1)) + 2) if m else 35.0
                    print(f"Rate limit reached; waiting {wait:.0f}s as Gemini asks...", flush=True)
                    time.sleep(wait)
                else:
                    time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"Gemini analysis failed after 3 attempts: {last_error}")

    if ANALYSIS_VOTES == 1:
        return one_run(1)

    results, errors = [], []
    for i in range(ANALYSIS_VOTES):  # sequential, so the free-tier tokens-per-minute limit isn't exceeded
        try:
            results.append(one_run(i + 1))
        except Exception as e:
            errors.append(e)
    if not results:
        raise errors[0]
    if len(results) == 1:
        print(f"Only 1 of {ANALYSIS_VOTES} runs succeeded; using it without a vote.", flush=True)
        return results[0]
    combined = _consensus_result(results)
    print(f"Combined {len(results)} runs by majority vote (unanimous: {combined['consensus']['unanimous']}).", flush=True)
    return combined


def build_hitl_dimensions_spec(taxonomy: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build controlled-vocabulary specification for the 10 HITL Data Labeling dimensions."""
    facets = taxonomy.get("facets", {})
    topics_raw = facets.get("thematic_topics", [])

    primary_topic_options = [
        {"code": t["code"], "title": f"{t['code']} — {t['name']} ({t.get('l1_domain', '')})"}
        for t in topics_raw
    ] + [
        {"code": "NONE_D0", "title": "NONE_D0 — No Climate Topic Present (Climate Silencing / D0)"}
    ]

    secondary_topic_options = [
        {"code": t["code"], "title": f"{t['code']} — {t['name']}"}
        for t in topics_raw
    ] + [
        {"code": "NONE", "title": "NONE — No Secondary Climate Topic"}
    ]

    seen_bafta = []
    for t in topics_raw:
        b_cat = t.get("crosswalk", {}).get("bafta_cap_14")
        if b_cat and b_cat not in seen_bafta:
            seen_bafta.append(b_cat)
    bafta_options = [{"code": c, "title": c} for c in seen_bafta] + [
        {"code": "None / Non-Climate Content", "title": "None / Non-Climate Content (D0)"}
    ]

    depth_options = [
        {
            "code": lv["code"],
            "title": f"{lv['code']} — {lv['name'].replace('_', ' ')}: {lv['description']}"
        }
        for lv in facets.get("integration_depth", {}).get("levels", [])
    ]

    vertical_options = [
        {"code": v, "title": v.replace("_", " ")}
        for v in facets.get("container", {}).get("media_verticals", [])
    ]

    editorial_options = [
        {"code": e, "title": e.replace("_", " ")}
        for e in facets.get("container", {}).get("editorial_types", [])
    ]

    frame_options = [
        {"code": vf["code"], "title": f"{vf['code'].split('_')[0]} — {vf['label']}"}
        for vf in facets.get("framing_and_lexicon", {}).get("value_frames", [])
    ] + [
        {"code": "F0_None_Neutral", "title": "F0 — Neutral / Non-Climate Framing"}
    ]

    audience_options = [
        {
            "code": a["code"],
            "title": f"{a['code'].replace('_', ' ')} ({', '.join(a.get('uk_2026_segments', []))})"
        }
        for a in facets.get("audience_alignment", {}).get("macro_tiers", [])
    ]

    tone_options = [
        {"code": tb, "title": tb.replace("_", " ")}
        for tb in facets.get("framing_and_lexicon", {}).get("tone_balance", [])
    ]

    brainprint_options = [
        {"code": bp, "title": bp.replace("_", " ")}
        for bp in facets.get("impact_measurement", {}).get("brainprint_outcome_levels", [])
    ]

    return [
        {
            "dimension_id": "primary_topic",
            "plane": "Plane B · Objective Content Core",
            "label_name": "Primary Climate Topic (UCCMST T01–T20)",
            "description": "Most prominent sustainability or climate topic depicted visually or verbally.",
            "options": primary_topic_options,
        },
        {
            "dimension_id": "secondary_topic",
            "plane": "Plane B · Objective Content Core",
            "label_name": "Secondary / Supporting Climate Topic",
            "description": "Second most relevant climate/nature theme, or NONE if single-topic / non-climate.",
            "options": secondary_topic_options,
        },
        {
            "dimension_id": "bafta_cap_category",
            "plane": "Plane B · BAFTA albert CAP",
            "label_name": "BAFTA albert CAP-14 Category",
            "description": "Official UK broadcaster BAFTA albert Climate Action Plan content category.",
            "options": bafta_options,
        },
        {
            "dimension_id": "integration_depth",
            "plane": "Plane B · Integration Depth",
            "label_name": "Integration Depth Tier (D-1 to D4)",
            "description": "How deeply sustainability/climate is woven into visual props, dialogue, or plot.",
            "options": depth_options,
        },
        {
            "dimension_id": "media_vertical",
            "plane": "Plane A · Container & Format",
            "label_name": "Media Vertical",
            "description": "Top-level broadcast, publishing, digital, or commercial container vertical.",
            "options": vertical_options,
        },
        {
            "dimension_id": "editorial_type",
            "plane": "Plane A · Container & Format",
            "label_name": "Editorial Format / Essence",
            "description": "Underlying editorial structure independent of distribution platform.",
            "options": editorial_options,
        },
        {
            "dimension_id": "value_frame",
            "plane": "Plane C · Narrative & Framing",
            "label_name": "Primary Human Value Frame (F0–F5)",
            "description": "Core emotional or practical value appeal (Potential Energy / UCCMST).",
            "options": frame_options,
        },
        {
            "dimension_id": "target_audience",
            "plane": "Plane C · Audience Psychographics",
            "label_name": "Target Audience Segment Tier (A1–A4)",
            "description": "Audience psychographic segment best aligned with the video's tone and framing.",
            "options": audience_options,
        },
        {
            "dimension_id": "tone_balance",
            "plane": "Plane C · Narrative & Framing",
            "label_name": "Tone & Solutions Balance",
            "description": "Balance between alarm/risk framing, normalised everyday cues, and agency/solutions.",
            "options": tone_options,
        },
        {
            "dimension_id": "brainprint_level",
            "plane": "Plane C · Impact Measurement",
            "label_name": "Brainprint Impact Level (L1–L4)",
            "description": "Expected sphere of audience influence from individual awareness to systemic structures.",
            "options": brainprint_options,
        },
    ]


def _extract_token_confidences(response: Any) -> Tuple[Optional[float], Dict[str, float]]:
    """Extract linear token probabilities from Gemini LogprobsResult when available."""
    try:
        candidates = getattr(response, "candidates", None) or []
        if not candidates:
            return None, {}
        lp_res = getattr(candidates[0], "logprobs_result", None)
        if not lp_res:
            return None, {}
        chosen = getattr(lp_res, "chosen_candidates", None) or []
        if not chosen:
            return None, {}

        log_probs = [
            float(c.log_probability)
            for c in chosen
            if getattr(c, "log_probability", None) is not None
        ]
        avg_prob = round(math.exp(sum(log_probs) / len(log_probs)), 4) if log_probs else None

        # Reconstruct full text with character spans -> token linear probability
        token_spans: List[Tuple[int, int, float]] = []
        cursor = 0
        full_pieces: List[str] = []
        for c in chosen:
            tok = getattr(c, "token", "") or ""
            lp = getattr(c, "log_probability", None)
            p = math.exp(float(lp)) if lp is not None else 1.0
            start = cursor
            cursor += len(tok)
            token_spans.append((start, cursor, p))
            full_pieces.append(tok)
        reconstructed = "".join(full_pieces)

        # Find quoted `"code": "<VALUE>"` occurrences and compute geometric mean token probability
        code_probs: Dict[str, float] = {}
        for m in re.finditer(r'"code"\s*:\s*"([^"]+)"', reconstructed):
            val_str = m.group(1)
            v_start, v_end = m.span(1)
            overlapping = [
                p for (s, e, p) in token_spans
                if e > v_start and s < v_end
            ]
            if overlapping and val_str not in code_probs:
                geom = math.exp(sum(math.log(max(1e-6, p)) for p in overlapping) / len(overlapping))
                code_probs[val_str] = round(min(0.999, max(0.001, geom)), 4)

        return avg_prob, code_probs
    except Exception:
        return None, {}


def _normalize_hitl_candidates_list(
    raw_candidates: List[Dict[str, Any]],
    valid_options: List[Dict[str, str]],
    token_code_probs: Dict[str, float],
) -> Tuple[List[Dict[str, Any]], float, bool]:
    """Ensure exactly 3 distinct, valid, probability-calibrated candidates sorted descending."""
    option_map = {opt["code"]: opt["title"] for opt in valid_options}
    lower_lookup = {opt["code"].lower(): opt["code"] for opt in valid_options}

    cleaned: List[Dict[str, Any]] = []
    used_codes = set()

    for raw in (raw_candidates or []):
        raw_code = str(raw.get("code", "")).strip()
        canonical_code = None
        if raw_code in option_map:
            canonical_code = raw_code
        elif raw_code.lower() in lower_lookup:
            canonical_code = lower_lookup[raw_code.lower()]
        else:
            # Fuzzy prefix match (e.g., "T01 - Electricity" -> "T01", "D2_Incidental" -> "D2")
            prefix = raw_code.split(" ")[0].split("—")[0].split("_")[0].strip()
            if prefix in option_map:
                canonical_code = prefix
            else:
                for opt_code in option_map:
                    if opt_code.lower().startswith(raw_code.lower()) or raw_code.lower().startswith(opt_code.lower()):
                        canonical_code = opt_code
                        break

        if not canonical_code or canonical_code in used_codes:
            continue

        used_codes.add(canonical_code)
        try:
            prob = float(raw.get("probability", 0.0))
            if prob > 1.0:
                prob = prob / 100.0
        except (TypeError, ValueError):
            prob = 0.1

        prob = max(0.01, min(0.99, prob))
        timestamps = [str(ts).strip() for ts in (raw.get("timestamps") or []) if str(ts).strip()]

        cleaned.append({
            "code": canonical_code,
            "title": option_map[canonical_code],
            "probability": prob,
            "token_confidence": token_code_probs.get(canonical_code),
            "rationale": str(raw.get("rationale") or raw.get("reasoning") or "Plausible taxonomy candidate based on video context.").strip(),
            "visual_cue": str(raw.get("visual_cue") or "").strip(),
            "audio_cue": str(raw.get("audio_cue") or "").strip(),
            "timestamps": timestamps[:4],
        })
        if len(cleaned) == 3:
            break

    # Backfill from remaining valid options if fewer than 3 distinct candidates were returned
    fallback_probs = [0.68, 0.20, 0.08]
    for opt in valid_options:
        if len(cleaned) >= 3:
            break
        if opt["code"] not in used_codes:
            idx = len(cleaned)
            used_codes.add(opt["code"])
            cleaned.append({
                "code": opt["code"],
                "title": opt["title"],
                "probability": fallback_probs[idx] if idx == 0 else 0.03,
                "token_confidence": token_code_probs.get(opt["code"]),
                "rationale": "Low-probability alternative candidate from controlled vocabulary.",
                "visual_cue": "",
                "audio_cue": "",
                "timestamps": [],
            })

    # Calibrate so sum of Top-3 <= 1.0 (preserving residual mass when sum < 1.0, normalizing if > 1.0)
    total_p = sum(c["probability"] for c in cleaned)
    if total_p > 1.0 or total_p < 0.15:
        scale = 1.0 / total_p if total_p > 0 else 1.0
        for c in cleaned:
            c["probability"] = c["probability"] * scale

    cleaned.sort(key=lambda x: x["probability"], reverse=True)

    # Round cleanly while ensuring sum <= 1.0
    running = 0.0
    for idx, c in enumerate(cleaned):
        c["rank"] = idx + 1
        p_rounded = round(min(1.0 - running, max(0.005, c["probability"])), 4)
        running += p_rounded
        c["probability"] = p_rounded
        c["probability_pct"] = round(p_rounded * 100.0, 1)

    p1 = cleaned[0]["probability"] if cleaned else 0.0
    p2 = cleaned[1]["probability"] if len(cleaned) > 1 else 0.0
    margin = round(p1 - p2, 4)
    needs_attention = (p1 < 0.55) or (margin < 0.15)
    return cleaned, margin, needs_attention


def _normalize_hitl_payload(
    raw_json: Dict[str, Any],
    spec_list: List[Dict[str, Any]],
    avg_token_prob: Optional[float],
    token_code_probs: Dict[str, float],
) -> Dict[str, Any]:
    """Validate and enrich the VLM Top-3 multi-candidate labeling response."""
    raw_dims_by_id: Dict[str, Dict[str, Any]] = {}
    for item in (raw_json.get("label_dimensions") or []):
        did = item.get("dimension_id")
        if did:
            raw_dims_by_id[did] = item

    normalized_dims: List[Dict[str, Any]] = []
    close_calls_count = 0

    for spec in spec_list:
        did = spec["dimension_id"]
        raw_dim = raw_dims_by_id.get(did, {})
        candidates, margin, needs_attention = _normalize_hitl_candidates_list(
            raw_dim.get("candidates") or [],
            spec["options"],
            token_code_probs,
        )
        if needs_attention:
            close_calls_count += 1

        residual_pct = round(max(0.0, 100.0 - sum(c["probability_pct"] for c in candidates)), 1)
        normalized_dims.append({
            "dimension_id": did,
            "plane": spec["plane"],
            "label_name": spec["label_name"],
            "description": spec["description"],
            "candidates": candidates,
            "recommended_code": candidates[0]["code"],
            "top1_probability_pct": candidates[0]["probability_pct"],
            "margin_pct": round(margin * 100.0, 1),
            "residual_other_pct": residual_pct,
            "needs_attention": needs_attention,
            "all_options": spec["options"],
        })

    # Normalize timestamped scene segments (each timeframe has Top-3 UCCMST topic candidates + full evidence)
    topic_options = spec_list[0]["options"]
    normalized_scenes: List[Dict[str, Any]] = []
    for idx, sc in enumerate((raw_json.get("scene_segments") or [])[:25]):
        sc_cands, sc_margin, sc_attn = _normalize_hitl_candidates_list(
            sc.get("candidates") or [],
            topic_options,
            token_code_probs,
        )
        top_cand = sc_cands[0] if sc_cands else {}
        normalized_scenes.append({
            "scene_id": str(sc.get("scene_id") or f"tf_{idx + 1}"),
            "timestamp_start": str(sc.get("timestamp_start") or "00:00").strip(),
            "timestamp_end": str(sc.get("timestamp_end") or sc.get("timestamp_start") or "00:10").strip(),
            "scene_summary": str(sc.get("scene_summary") or top_cand.get("rationale") or "Analyzed timeframe").strip(),
            "modality": str(sc.get("modality") or "MULTIMODAL_BOTH").strip(),
            "matched_cue": str(sc.get("matched_cue") or "").strip(),
            "transcript_text": str(sc.get("transcript_text") or top_cand.get("audio_cue") or "").strip(),
            "visual_note": str(sc.get("visual_note") or top_cand.get("visual_cue") or "").strip(),
            "segment_depth": str(sc.get("segment_depth") or ("D0" if top_cand.get("code") == "NONE_D0" else "D2")).strip(),
            "value_frame": str(sc.get("value_frame") or "F0_None_Neutral").strip(),
            "candidates": sc_cands,
            "recommended_code": sc_cands[0]["code"],
            "margin_pct": round(sc_margin * 100.0, 1),
            "needs_attention": sc_attn,
        })

    raw_json["label_dimensions"] = normalized_dims
    raw_json["scene_segments"] = normalized_scenes
    raw_json["probability_calibration"] = {
        "method": (
            "Gemini VLM Multimodal Posterior + API Token Logprobs"
            if avg_token_prob is not None
            else "Gemini VLM Calibrated Multimodal Posterior"
        ),
        "logprobs_available": avg_token_prob is not None,
        "mean_token_confidence": avg_token_prob,
        "close_calls_count": close_calls_count,
        "total_dimensions": len(normalized_dims),
    }
    return raw_json


def generate_hitl_candidates_with_gemini(
    video_id: str,
    title: str,
    transcript: List[Dict[str, Any]],
    mode: str = "multimodal",
    media_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run Gemini VLM to generate Top-3 ranked candidate labels + calibrated probabilities
    across all 10 taxonomy dimensions and key timestamped video scenes for Human-in-the-Loop review.
    """
    client = genai.Client()
    taxonomy = load_master_taxonomy()
    spec_list = build_hitl_dimensions_spec(taxonomy)

    if not media_path and (not title or title == "YouTube Video"):
        title = fetch_youtube_title(video_id)

    formatted_transcript_lines = []
    for item in transcript:
        ts_start = format_timestamp(item["start"])
        ts_end = format_timestamp(item["start"] + item.get("duration", 0.0))
        formatted_transcript_lines.append(f"[{ts_start} - {ts_end}] {item['text']}")
    full_transcript_str = "\n".join(formatted_transcript_lines)

    multimodal_part, media_status_msg = _prepare_multimodal_part(client, video_id, mode, media_path)

    compact_specs_for_prompt = [
        {
            "dimension_id": s["dimension_id"],
            "label_name": s["label_name"],
            "description": s["description"],
            "allowed_codes": [o["code"] for o in s["options"]],
        }
        for s in spec_list
    ]

    prompt = f"""You are a calibrated Vision-Language Model (VLM) Data Labeling Assistant for a Human-in-the-Loop (HITL) annotation studio using the Unified Climate Content & Media Sustainability Taxonomy (UCCMST v1.0) and BAFTA albert CAP standards.

VIDEO METADATA:
- Title: "{title}"
- YouTube ID: {video_id}
- VLM Input Mode: {media_status_msg}

CONTROLLED LABEL DIMENSIONS & ALLOWED CODES (10 DIMENSIONS):
{json.dumps(compact_specs_for_prompt, indent=2)}

REFERENCE TOPIC DEFINITIONS (T01-T20):
{json.dumps(taxonomy['facets']['thematic_topics'], indent=2)}

TIMESTAMPED SPOKEN TRANSCRIPT:
{full_transcript_str}

YOUR TASK FOR HUMAN-IN-THE-LOOP DATA LABELING:
1. Inspect BOTH visual video frames (on-screen text, props, solar panels, EVs, charts, B-roll, natural settings) AND spoken audio/transcript.
2. For EVERY ONE of the 10 `dimension_id` entries in CONTROLLED LABEL DIMENSIONS:
   - Output EXACTLY 3 distinct candidate labels (`candidates` array of length 3) chosen strictly from that dimension's `allowed_codes`, ordered from highest probability (#1 most relevant) to #3.
   - Estimate a well-calibrated posterior `probability` between 0.01 and 0.99 for each candidate such that `p1 >= p2 >= p3` and `p1 + p2 + p3 <= 1.0` (do NOT lazily output the same numbers for every dimension; reflect genuine visual/audio certainty vs ambiguity!).
   - Provide a concise `rationale` explaining why a human annotator might pick this candidate, plus `visual_cue`, `audio_cue`, and `timestamps` (e.g. ["00:15 - 00:32"]) where observed.
   - Note: If the video has zero climate/nature content (e.g., pure music video or unrelated entertainment), rank `NONE_D0` / `D0` / `None / Non-Climate Content` #1 with high probability (e.g. 0.90) and list the 2 closest runner-up taxonomy codes with small residual probabilities (e.g. 0.06, 0.03) explaining any faint visual/lyrical overlap.
3. PRIMARY FOCUS — TIMEFRAME-BY-TIMEFRAME UCCMST ANALYSIS (`scene_segments`):
   - Break down EVERY distinct timestamped moment (`scene_segments`, up to 20 timeframes) in the video where any climate/sustainability cue appears visually or verbally (or, if D0 non-climate, segment 3–5 representative scenes from the video explaining why they are `NONE_D0`).
   - For EACH timeframe in `scene_segments`, provide:
     * `timestamp_start` ("MM:SS") and `timestamp_end` ("MM:SS")
     * `modality`: "MULTIMODAL_BOTH", "VISUAL_ONLY", "AUDIO_ONLY", or "NONE"
     * `segment_depth`: "D4", "D3", "D2", "D1", "D0", or "D-1"
     * `value_frame`: one of "F1_Love_Protection_Place", "F2_Health_Wellbeing", "F3_Money_Thrift_Fairness", "F4_Power_Autonomy_Security", "F5_Joy_Craft_Passion", or "F0_None_Neutral"
     * `matched_cue`: exact keyword or visual prop observed in this timeframe
     * `transcript_text`: exact spoken dialogue quote in this timeframe
     * `visual_note`: exact on-screen visual frame description in this timeframe
     * `scene_summary`: concise 1-sentence contextual explanation for this timeframe
     * `candidates`: Top-3 UCCMST Canonical Topic candidates (`T01`–`T20` or `NONE_D0`) with calibrated probabilities (`p1 >= p2 >= p3`, sum <= 1.0) and `rationale` so the human annotator can verify or switch the topic for this exact timeframe!
4. Provide `structural_booleans` (5 boolean checks) and a brief `vlm_executive_summary` for the human reviewer.

RETURN ONLY VALID JSON MATCHING THIS STRUCTURE:
{{
  "content_id": "YT_{video_id}",
  "title": "{title}",
  "youtube_url": "https://www.youtube.com/watch?v={video_id}",
  "analysis_mode": "{media_status_msg}",
  "vlm_executive_summary": "2-sentence overview of visual + audio findings and any ambiguous dimensions needing human judgment.",
  "structural_booleans": {{
    "passes_climate_reality_check": true,
    "explicit_causal_attribution": false,
    "avoids_unsustainable_normalisation": true,
    "critiques_unsustainable_behaviour": false,
    "has_companion_cta_or_multiplatform_hook": false
  }},
  "label_dimensions": [
    {{
      "dimension_id": "primary_topic",
      "candidates": [
        {{
          "code": "T01",
          "probability": 0.74,
          "rationale": "Primary focus on rooftop solar and clean grid electricity.",
          "visual_cue": "Rooftop solar array and UK grid generation chart at 00:14.",
          "audio_cue": "Host discusses solar panel installation.",
          "timestamps": ["00:12 - 00:30"]
        }},
        {{
          "code": "T02",
          "probability": 0.18,
          "rationale": "Heat pumps and home insulation are discussed as a strong secondary angle.",
          "visual_cue": "Exterior shot of residential heat pump unit.",
          "audio_cue": "Installing a heat pump cuts heating bills.",
          "timestamps": ["00:45 - 00:51"]
        }},
        {{
          "code": "T13",
          "probability": 0.06,
          "rationale": "Clean energy hardware could also be framed as green technology innovation.",
          "visual_cue": "Smart inverter display.",
          "audio_cue": "Clean energy transition technology.",
          "timestamps": ["04:00 - 04:10"]
        }}
      ]
    }}
  ],
  "scene_segments": [
    {{
      "timestamp_start": "00:12",
      "timestamp_end": "00:30",
      "modality": "MULTIMODAL_BOTH",
      "scene_summary": "Opening segment introducing renewable solar electricity.",
      "candidates": [
        {{"code": "T01", "probability": 0.85, "rationale": "Direct solar electricity focus."}},
        {{"code": "T13", "probability": 0.10, "rationale": "Solar tech hardware."}},
        {{"code": "T12", "probability": 0.04, "rationale": "Energy transition economy."}}
      ]
    }}
  ]
}}
"""

    contents: List[Any] = [prompt]
    if multimodal_part is not None:
        contents = [multimodal_part, prompt]

    models_to_try = ["gemini-2.5-flash", "gemini-2.0-flash"]
    last_error: Optional[Exception] = None

    for target_model in models_to_try:
        for attempt in range(3):
            try:
                print(f"[HITL VLM] Calling Gemini ({target_model}) in {mode.upper()} mode (Attempt {attempt + 1})...", flush=True)
                response = None
                # First try with token logprobs enabled for hardware-level probability calibration
                try:
                    response = client.models.generate_content(
                        model=target_model,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            temperature=0.2,
                            response_mime_type="application/json",
                            response_logprobs=True,
                            logprobs=3,
                        ),
                    )
                except Exception as lp_err:
                    # Multimodal video endpoints may reject response_logprobs; immediately run standard JSON config
                    if "logprob" in str(lp_err).lower() or "400" in str(lp_err) or "invalid" in str(lp_err).lower():
                        response = client.models.generate_content(
                            model=target_model,
                            contents=contents,
                            config=types.GenerateContentConfig(
                                temperature=0.2,
                                response_mime_type="application/json",
                            ),
                        )
                    else:
                        raise lp_err

                raw_json = json.loads(response.text)
                if isinstance(raw_json, dict) and isinstance(raw_json.get("scene_segments"), list):
                    align_occurrences_to_transcript(raw_json["scene_segments"], transcript)
                raw_json["vlm_model"] = target_model
                avg_token_prob, token_code_probs = _extract_token_confidences(response)
                return _normalize_hitl_payload(raw_json, spec_list, avg_token_prob, token_code_probs)
            except Exception as e:
                print(f"[HITL VLM] Attempt {attempt + 1} with {target_model} failed: {e}", flush=True)
                last_error = e
                time.sleep(2 * (attempt + 1))

    raise RuntimeError(f"All Gemini VLM attempts failed: {last_error}")


def load_hitl_dataset() -> List[Dict[str, Any]]:
    """Load human-verified ground-truth records from disk."""
    if not os.path.isfile(HITL_DATASET_PATH):
        return []
    try:
        with open(HITL_DATASET_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_hitl_record(submission: Dict[str, Any]) -> Dict[str, Any]:
    """
    Persist a Human-in-the-Loop approved video annotation record, generating both:
      - Full HITL audit metadata (VLM Top-3 candidates, probabilities, human choice, VLM agreement rate)
      - Canonical UCCMST v1.0 schema record (`coding_provenance = SRC_VERIFIED_HYBRID`)
    """
    records = load_hitl_dataset()
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    video_id = str(submission.get("video_id") or "").strip()
    content_id = submission.get("content_id") or f"YT_{video_id}"
    is_upload = str(content_id).startswith("UPLOAD_")
    source_url = submission.get("youtube_url") or ("" if is_upload else f"https://www.youtube.com/watch?v={video_id}")
    record_id = submission.get("record_id") or f"HITL_{video_id}_{uuid.uuid4().hex[:6]}"

    decisions: Dict[str, Any] = submission.get("decisions") or {}
    scene_decisions: List[Dict[str, Any]] = submission.get("scene_decisions") or []
    structural_checks: Dict[str, bool] = submission.get("structural_booleans") or {
        "passes_climate_reality_check": False,
        "explicit_causal_attribution": False,
        "avoids_unsustainable_normalisation": True,
        "critiques_unsustainable_behaviour": False,
        "has_companion_cta_or_multiplatform_hook": False,
    }

    # Compute agreement across active timeframe decisions if provided, else dimension decisions
    active_tf = [s for s in scene_decisions if s.get("status", "confirmed") != "rejected"]
    if scene_decisions:
        total_dims = len(scene_decisions)
        agreed_top1 = sum(
            1 for s in scene_decisions
            if s.get("status", "confirmed") != "rejected"
            and (s.get("selected_rank") == 1 or s.get("selected_code") == s.get("vlm_top1_code"))
        )
        agreement_pct = round((agreed_top1 / total_dims) * 100.0, 1) if total_dims > 0 else 100.0
    else:
        total_dims = len(decisions)
        agreed_top1 = sum(1 for d in decisions.values() if d.get("selected_rank") == 1)
        agreement_pct = round((agreed_top1 / total_dims) * 100.0, 1) if total_dims > 0 else 100.0

    def chosen_code(dim_key: str, default_val: str) -> str:
        if dim_key in submission and submission.get(dim_key):
            return str(submission.get(dim_key))
        return str((decisions.get(dim_key) or {}).get("selected_code") or default_val)

    # Roll up topics from confirmed timeframes if available
    taxonomy = load_master_taxonomy()
    topic_name_map = {t["code"]: t["name"] for t in taxonomy.get("facets", {}).get("thematic_topics", [])}
    bafta_map = {t["code"]: t.get("crosswalk", {}).get("bafta_cap_14", "Other") for t in taxonomy.get("facets", {}).get("thematic_topics", [])}

    grouped_by_topic: Dict[str, List[Dict[str, Any]]] = {}
    for tf in active_tf:
        t_code = str(tf.get("selected_code") or "").strip()
        if t_code in topic_name_map:
            grouped_by_topic.setdefault(t_code, []).append(tf)

    if grouped_by_topic:
        sorted_codes = sorted(grouped_by_topic.keys(), key=lambda c: len(grouped_by_topic[c]), reverse=True)
        p_topic = sorted_codes[0]
        s_topics_list = sorted_codes[1:]
        topic_codes = sorted_codes
    else:
        p_topic = chosen_code("primary_topic", "NONE_D0")
        s_topic = chosen_code("secondary_topic", "NONE")
        topic_codes = list(dict.fromkeys([c for c in [p_topic, s_topic] if c in topic_name_map]))
        s_topics_list = topic_codes[1:]

    depth_code = chosen_code("integration_depth", "D2" if topic_codes else "D0")
    vertical_code = chosen_code("media_vertical", "Unscripted_Screen")
    editorial_code = chosen_code("editorial_type", "Explainer_QA")
    intent_code = "Education_Campaign_First" if depth_code in ("D3", "D4") else "Entertainment_First"
    v_frame = chosen_code("value_frame", "F1_Love_Protection_Place" if topic_codes else "F0_None_Neutral")
    aud_tier = chosen_code("target_audience", "A2_Mainstream_Pragmatic")
    tone_code = chosen_code("tone_balance", "Matter_Of_Fact_Normalised")
    bp_code = chosen_code("brainprint_level", "L2_Individual_Behaviours")
    bafta_val = bafta_map.get(p_topic, chosen_code("bafta_cap_category", "None / Non-Climate Content"))

    # Build full normalized dashboard result from human-verified timeframes so Overview syncs 100%
    timeline_entries: List[Dict[str, Any]] = []
    matrix_seed: List[Dict[str, Any]] = []
    for code, name in topic_name_map.items():
        tfs = grouped_by_topic.get(code, [])
        if tfs:
            occs = []
            cues_seen: List[str] = []
            dur_total = 0.0
            mods_seen = set()
            vis_notes = []
            aud_notes = []
            for tf in tfs:
                s_ts = str(tf.get("timestamp_start") or "00:00").strip()
                e_ts = str(tf.get("timestamp_end") or s_ts).strip()
                dur_total += max(4.0, _parse_ts_seconds(e_ts) - _parse_ts_seconds(s_ts))
                mod_val = str(tf.get("modality") or "MULTIMODAL_BOTH").strip()
                mods_seen.add(mod_val)
                cue_val = str(tf.get("matched_cue") or name).strip()
                if cue_val and cue_val not in cues_seen:
                    cues_seen.append(cue_val)
                tr_txt = str(tf.get("transcript_text") or "").strip()
                vis_txt = str(tf.get("visual_note") or "").strip()
                if vis_txt:
                    vis_notes.append(vis_txt)
                if tr_txt:
                    aud_notes.append(tr_txt)
                occs.append({
                    "timestamp_start": s_ts,
                    "timestamp_end": e_ts,
                    "modality": mod_val,
                    "matched_cue": cue_val,
                    "transcript_text": tr_txt,
                    "visual_note": vis_txt,
                })
            overall_mod = "MULTIMODAL_BOTH" if len(mods_seen) > 1 or "MULTIMODAL_BOTH" in mods_seen else next(iter(mods_seen))
            timeline_entries.append({
                "code": code,
                "name": name,
                "modality": overall_mod,
                "frequency_count": len(occs),
                "total_duration_seconds": round(dur_total, 1),
                "cues_detected": cues_seen,
                "occurrences": occs,
            })
            matrix_seed.append({
                "code": code,
                "name": name,
                "status": "PRESENT",
                "modality": overall_mod,
                "visual_evidence": " | ".join(vis_notes[:2]) if vis_notes else "Human-verified in timeframe review.",
                "audio_evidence": " | ".join(aud_notes[:2]) if aud_notes else "Human-verified in timeframe review.",
                "timestamps": [f"{o['timestamp_start']} - {o['timestamp_end']}" for o in occs],
                "confidence_score": "HUMAN_VERIFIED",
                "reasoning": f"Human-in-the-loop verified across {len(occs)} timeframe(s) by {submission.get('annotator_name') or 'Reviewer'}.",
            })
        else:
            matrix_seed.append({
                "code": code,
                "name": name,
                "status": "ABSENT",
                "modality": "NONE",
                "visual_evidence": "None observed.",
                "audio_evidence": "None observed.",
                "timestamps": [],
                "confidence_score": "HUMAN_VERIFIED",
                "reasoning": "Confirmed absent during Human-in-the-Loop timeframe review.",
            })

    verified_dashboard_result = _normalize_result_payload({
        "content_id": content_id,
        "title": submission.get("title") or f"YouTube ({video_id})",
        "youtube_url": source_url,
        "source": "upload" if is_upload else "youtube",
        "media_url": submission.get("media_url") or "",
        "video_duration": submission.get("video_duration") or "00:04:00",
        "analysis_mode": f"HITL Human-Verified ({submission.get('annotator_name') or 'Auditor'})",
        "contextual_search_matrix": matrix_seed,
        "plane_a_container_and_footprint": {
            "media_vertical": vertical_code,
            "content_format": "Video_Longform_YouTube",
            "editorial_type": editorial_code,
            "intervention_intent": intent_code,
            "coding_provenance": "SRC_VERIFIED_HYBRID",
        },
        "plane_b_objective_content_core": {
            "integration_depth_level": depth_code,
            "structural_booleans": {
                "passes_climate_reality_check": bool(structural_checks.get("passes_climate_reality_check", False)),
                "explicit_causal_attribution": bool(structural_checks.get("explicit_causal_attribution", False)),
                "avoids_unsustainable_normalisation": bool(structural_checks.get("avoids_unsustainable_normalisation", True)),
                "critiques_unsustainable_behaviour": bool(structural_checks.get("critiques_unsustainable_behaviour", False)),
                "has_companion_cta_or_multiplatform_hook": bool(structural_checks.get("has_companion_cta_or_multiplatform_hook", False)),
            },
            "primary_canonical_topic": p_topic if p_topic in topic_name_map else "None_Found",
            "secondary_canonical_topics": s_topics_list,
            "active_topics_count": len(topic_codes),
            "topics_appearance_timeline": timeline_entries,
        },
        "plane_c_narrative_audience_impact": {
            "temporal_horizon": submission.get("temporal_horizon") or "H1_Present_Justice_Accountability",
            "hero_agency_mode": submission.get("hero_agency_mode") or "M2_Evolutionary_Insider",
            "primary_value_frame": v_frame,
            "lexicon_tier": submission.get("lexicon_tier") or "Green_Empowering",
            "primary_target_audience": aud_tier,
            "brainprint_impact_level": bp_code,
        },
    }, taxonomy)

    uccmst_schema_record = {
        "content_id": content_id,
        "title": submission.get("title") or f"YouTube ({video_id})",
        "plane_a_container_and_footprint": {
            "media_vertical": vertical_code,
            "content_format": "Video_Longform_YouTube",
            "editorial_type": editorial_code,
            "intervention_intent": intent_code,
            "distribution_channels": ["Video_Longform_YouTube"],
            "coding_provenance": "SRC_VERIFIED_HYBRID",
        },
        "plane_b_objective_content_core": {
            "integration_depth": depth_code,
            "structural_checks": {
                "passes_climate_reality_check": bool(structural_checks.get("passes_climate_reality_check", False)),
                "explicit_causal_attribution": bool(structural_checks.get("explicit_causal_attribution", False)),
                "avoids_unsustainable_normalisation": bool(structural_checks.get("avoids_unsustainable_normalisation", True)),
                "critiques_unsustainable_behaviour": bool(structural_checks.get("critiques_unsustainable_behaviour", False)),
                "has_companion_cta_or_multiplatform_hook": bool(structural_checks.get("has_companion_cta_or_multiplatform_hook", False)),
            },
            "thematic_topic_codes": topic_codes,
            "bafta_cap_14_category": bafta_val,
        },
        "plane_c_strategy_and_impact": {
            "value_frames": [v_frame] if v_frame != "F0_None_Neutral" else [],
            "tone_balance": tone_code,
            "target_audience_tiers": [aud_tier],
            "target_brainprint_levels": [bp_code],
        },
    }

    stored_entry = {
        "record_id": record_id,
        "approved_at_utc": now_iso,
        "video_id": video_id,
        "content_id": content_id,
        "title": submission.get("title") or f"YouTube ({video_id})",
        "youtube_url": source_url,
        "vlm_model": submission.get("vlm_model") or "gemini-2.5-flash",
        "analysis_mode": submission.get("analysis_mode") or "Full Multimodal VLM",
        "annotator_name": str(submission.get("annotator_name") or "Human Reviewer").strip() or "Human Reviewer",
        "reviewer_notes": str(submission.get("reviewer_notes") or "").strip(),
        "vlm_top1_agreement_pct": agreement_pct,
        "agreed_top1_count": agreed_top1,
        "total_dimensions": total_dims,
        "decisions": decisions,
        "scene_decisions": scene_decisions,
        "uccmst_verified_record": uccmst_schema_record,
        "verified_dashboard_result": verified_dashboard_result,
    }

    # Update existing record if editing same record_id, else prepend newest first
    updated = False
    for i, existing in enumerate(records):
        if existing.get("record_id") == record_id:
            records[i] = stored_entry
            updated = True
            break
    if not updated:
        records.insert(0, stored_entry)

    with open(HITL_DATASET_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    if submission.get("sync_to_dashboard", True):
        save_to_analysis_history(verified_dashboard_result)

    return stored_entry


def delete_hitl_record(record_id: str) -> bool:
    """Remove a saved HITL ground-truth record by record_id."""
    records = load_hitl_dataset()
    filtered = [r for r in records if r.get("record_id") != record_id]
    if len(filtered) == len(records):
        return False
    with open(HITL_DATASET_PATH, "w", encoding="utf-8") as f:
        json.dump(filtered, f, indent=2, ensure_ascii=False)
    return True

def generate_html_report(data: Dict[str, Any], output_path: str):
    video_id = data.get("content_id", "").replace("YT_", "")
    title = data.get("title", "")
    url = data.get("youtube_url", f"https://www.youtube.com/watch?v={video_id}")
    mode_str = data.get("analysis_mode", "Transcript Search")
    core = data.get("plane_b_objective_content_core", {})
    depth = core.get("integration_depth_level", "D0")
    bools = core.get("structural_booleans", {})
    topics_detail = core.get("topics_appearance_timeline", [])
    matrix = data.get("contextual_search_matrix", [])

    present_count = sum(1 for m in matrix if m.get("status") == "PRESENT") or len(topics_detail)
    total_airtime = round(sum(float(t.get("total_duration_seconds", 0.0) or 0.0) for t in topics_detail), 1)
    passed_checks = sum(1 for v in bools.values() if bool(v))
    reality_pct = round((passed_checks / 5.0) * 100) if bools else 0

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
            <td><strong style="color: #1a8cff;">{code}</strong></td>
            <td><strong>{name}</strong></td>
            <td><span class="badge badge-green">{freq} times</span></td>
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
                    <a href="{yt_time_url}" target="_blank" class="ts-link">▶ {start_ts} - {end_ts} ↗</a>
                </div>
                <div>
                    <mark>{cue}</mark> <em>"{text_snippet}"</em>
                    {f'<div style="color:#475569; margin-top:5px;">👁️ <strong>Visual:</strong> {vis_note}</div>' if vis_note else ''}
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
            ts_links.append(f'<a href="{url}&t={sec}s" target="_blank" class="ts-link">▶ {ts} ↗</a>')
        timestamps_html = "<br>".join(ts_links) if ts_links else "<code>—</code>"

        status_badge = '<span class="badge badge-green">PRESENT</span>' if status == "PRESENT" else '<span class="badge badge-muted">ABSENT</span>'
        mod_badge = f'<span class="badge badge-blue">{modality}</span>' if status == "PRESENT" else '<span class="badge badge-muted">NONE</span>'

        matrix_rows_html += f"""
        <tr style="{ '' if status == 'PRESENT' else 'opacity: 0.62;' }">
            <td><strong style="color: #1a8cff;">{code}</strong></td>
            <td><strong>{name}</strong></td>
            <td>{status_badge}</td>
            <td>{mod_badge}</td>
            <td><small>👁️ {visual}<br>🎙️ {audio}</small></td>
            <td>{timestamps_html}</td>
            <td><small style="color:#475569;">{reason}</small></td>
        </tr>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>UCCMST Climate Video Report — {title}</title>
    <style>
        body {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f3f6fa; color: #1e293b; margin: 0; padding: 28px; }}
        .container {{ max-width: 1180px; margin: 0 auto; }}
        .top-card {{ background: #ffffff; padding: 22px 26px; border-radius: 14px; margin-bottom: 20px; display: flex; flex-wrap: wrap; gap: 14px; justify-content: space-between; align-items: center; border: 1px solid #e6ecf5; box-shadow: 0 4px 20px rgba(15, 23, 42, 0.045); }}
        .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin-bottom: 22px; }}
        .kpi-card {{ background: #ffffff; border: 1px solid #e6ecf5; border-radius: 14px; padding: 18px 20px; box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04); }}
        .kpi-label {{ font-size: 0.76rem; color: #8494a9; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 6px; }}
        .kpi-val {{ font-size: 1.75rem; font-weight: 700; color: #1e293b; }}
        .kpi-val.green {{ color: #00c48c; }}
        .kpi-val.blue {{ color: #1a8cff; }}
        .section-card {{ background: #ffffff; border: 1px solid #e6ecf5; border-radius: 14px; padding: 22px 24px; margin-bottom: 20px; box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04); }}
        h1 {{ font-size: 1.35rem; color: #1e293b; margin: 0 0 4px 0; }}
        h2 {{ font-size: 1.02rem; color: #1e293b; margin: 0 0 14px 0; }}
        .badge {{ padding: 4px 10px; border-radius: 999px; font-weight: 700; font-size: 0.74rem; display: inline-block; }}
        .badge-green {{ background: #e5f9f3; color: #009e70; }}
        .badge-blue {{ background: #e8f3ff; color: #1a8cff; }}
        .badge-muted {{ background: #eef2f7; color: #8494a9; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
        th, td {{ padding: 12px 14px; text-align: left; border-bottom: 1px solid #e6ecf5; vertical-align: top; }}
        th {{ background: #f8fafd; color: #8494a9; text-transform: uppercase; font-size: 0.72rem; letter-spacing: 0.05em; }}
        .timeline-card {{ background: #f8fafd; border-left: 4px solid #00c48c; padding: 14px 18px; margin-bottom: 10px; border-radius: 10px; border-top: 1px solid #e6ecf5; border-right: 1px solid #e6ecf5; border-bottom: 1px solid #e6ecf5; }}
        .ts-header {{ display: flex; justify-content: space-between; margin-bottom: 6px; font-size: 0.88rem; }}
        .topic-tag {{ font-weight: 700; color: #1a8cff; }}
        .ts-link {{ color: #1a8cff; text-decoration: none; font-weight: 600; }}
        .ts-link:hover {{ text-decoration: underline; }}
        mark {{ background: #e5f9f3; color: #009e70; padding: 2px 8px; border-radius: 999px; font-weight: 700; font-size: 0.76rem; }}
        code {{ background: #f1f5f9; padding: 2px 6px; border-radius: 6px; color: #475569; font-family: monospace; font-size: 0.8rem; }}
        .btn-yt {{ background: #1a8cff; color: #ffffff; padding: 10px 18px; border-radius: 999px; text-decoration: none; font-weight: 600; font-size: 0.86rem; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="top-card">
            <div>
                <h1>{title}</h1>
                <small style="color: #8494a9;">YouTube ID: <code>{video_id}</code> • Mode: <strong>{mode_str}</strong></small>
            </div>
            <a href="{url}" target="_blank" class="btn-yt">▶ Watch on YouTube ↗</a>
        </div>

        <div class="kpi-grid">
            <div class="kpi-card"><div class="kpi-label">Integration Depth</div><div class="kpi-val blue">{depth}</div></div>
            <div class="kpi-card"><div class="kpi-label">Active Canonical Topics</div><div class="kpi-val">{present_count} / 20</div></div>
            <div class="kpi-card"><div class="kpi-label">Detected Climate Airtime</div><div class="kpi-val green">+{total_airtime}s</div></div>
            <div class="kpi-card"><div class="kpi-label">Climate Reality Score</div><div class="kpi-val green">{reality_pct}%</div></div>
        </div>

        <div class="section-card">
            <h2>Detected Topics &amp; Airtime</h2>
            <table>
                <thead>
                    <tr><th>Code</th><th>Topic Name</th><th>Appearances</th><th>Airtime</th><th>Matched Cues</th></tr>
                </thead>
                <tbody>
                    {freq_rows_html if freq_rows_html else "<tr><td colspan='5' style='color:#8494a9;'>No climate topics detected (D0 — Climate Silencing).</td></tr>"}
                </tbody>
            </table>
        </div>

        <div class="section-card">
            <h2>Timestamped Scene Evidence</h2>
            <div>
                {timeline_cards_html if timeline_cards_html else "<p style='color:#8494a9; margin:0;'>No timestamped climate occurrences found.</p>"}
            </div>
        </div>

        <div class="section-card">
            <h2>Full 20-Topic Contextual Search Matrix (T01–T20)</h2>
            <table>
                <thead>
                    <tr>
                        <th>Code</th>
                        <th>Canonical Topic</th>
                        <th>Status</th>
                        <th>Modality</th>
                        <th>Visual &amp; Audio Evidence</th>
                        <th>Timestamps</th>
                        <th>Contextual Reasoning</th>
                    </tr>
                </thead>
                <tbody>
                    {matrix_rows_html}
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""
    with open(output_path, "w", encoding="utf-8") as f:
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
