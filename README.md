# Climate Content Taxonomy & Gemini Multimodal YouTube Labeller

An automated **Multimodal Contextual Search & Video Labelling System** powered by **Google Gemini (`gemini-2.5-flash`)**, built on the **Unified Climate Content & Media Sustainability Taxonomy (UCCMST v1.0)**.

Given any YouTube URL or Video ID, the system evaluates all **20 Canonical Climate Topics (`T01`–`T20`)** across both **visual frames** (slides, charts, infographics, B-roll) and **audio/spoken transcripts**, reporting:
- **`PRESENT` / `ABSENT` status** across all 20 canonical taxonomy themes
- **Modality attribution** (`VISUAL_ONLY`, `AUDIO_ONLY`, `MULTIMODAL_BOTH`)
- **Exact start/end timestamps** with clickable YouTube jump-links (`&t=Xs`)
- **Integration Depth (`D-1` to `D4`)**, **Climate Reality Check booleans**, **Value Frames (`F1`–`F5`)**, and **Audience Tiers (`A1`–`A4`)**

---

## Repository Structure

| File | Description |
| :--- | :--- |
| `app.py` | Interactive local web application (`http://127.0.0.1:8088`) for running Multimodal or Fast Transcript contextual searches |
| `youtube_climate_labeller.py` | Core Gemini AI labelling engine (`yt-dlp` + `youtube-transcript-api` + Gemini Files API / direct YouTube URI multimodal reasoning) |
| `unified_climate_taxonomy.json` | Master **UCCMST v1.0** taxonomy specification (Planes A, B, C; 6 Domains; 20 Canonical Topics `T01`–`T20`) |
| `taxonomy_coding_schema.json` | JSON Schema for validating coded content records against UCCMST v1.0 |
| `taxonomy_crosswalk_topics.csv` | Crosswalk matrix mapping canonical topics across source frameworks |
| `UNIFIED_CLIMATE_CONTENT_TAXONOMY.md` | Full human-readable specification of UCCMST v1.0 |
| `taxonomy_explorer.html` | Interactive browser-based explorer for browsing the taxonomy (`http://127.0.0.1:8088/taxonomy`) |
| `pure_9_taxonomies_unified.json` | Strict 9-Taxonomy unified specification with coding rules & subject provenance |
| `pure_9_taxonomies_schema.json` | Validation JSON Schema for the 9-Taxonomy standard |
| `pure_9_taxonomies_crosswalk.csv` | Side-by-side CSV crosswalk for the 9 source taxonomies |
| `unified_climate_taxonomy.xlsx` | Excel workbook version of the unified taxonomy |

---

## Prerequisites

1. **Python 3.10+**
2. **`ffmpeg`** (required by `yt-dlp` to merge separate YouTube video & audio streams for multimodal upload):
   - **macOS (Homebrew):**
     ```bash
     brew install ffmpeg
     ```
   - **Ubuntu / Debian:**
     ```bash
     sudo apt update && sudo apt install -y ffmpeg
     ```
   - **Windows (Winget):**
     ```powershell
     winget install Gyan.FFmpeg
     ```
3. **Google Gemini API Key** — obtain one from [Google AI Studio](https://aistudio.google.com/apikey).

---

## Quickstart & Setup

### 1. Clone the Repository
```bash
git clone https://gitlab.surrey.ac.uk/pg00806/climate-storytelling.git
cd climate-storytelling
```

### 2. Create & Activate a Python Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
```

### 3. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and add your `GEMINI_API_KEY`:
```bash
cp .env.example .env
```
Edit `.env`:
```env
GEMINI_API_KEY=your_gemini_api_key_here
HOST=127.0.0.1
PORT=8088
```
*(Alternatively, export it directly in your shell: `export GEMINI_API_KEY="your_api_key"`).*

---

## Running the Web Application

Start the local web server:
```bash
python3 app.py
```

Then open your browser to:
- **Multimodal YouTube Climate Search UI:** [http://127.0.0.1:8088](http://127.0.0.1:8088)
- **VLM + Human-in-the-Loop (HITL) Data Labeling Studio (Separate Tab):** [http://127.0.0.1:8088/labeling](http://127.0.0.1:8088/labeling)
- **Interactive Taxonomy Explorer:** [http://127.0.0.1:8088/taxonomy](http://127.0.0.1:8088/taxonomy)

### Search & HITL Labeling Modes in the Web UI
- **Full Multimodal Search (Default, ~15–30s):** Downloads lightweight video + audio via `yt-dlp` (or falls back to Gemini's direct YouTube video URI for large videos) and inspects visual frames, charts, slides, on-screen text, and spoken audio simultaneously.
- **Transcript Contextual Search (~3s):** Rapid contextual search over timestamped captions only.
- **VLM + Human-in-the-Loop Data Labeling (`/labeling`):** Gemini VLM generates **Top-3 candidate labels + calibrated probabilities** across 10 UCCMST & BAFTA albert CAP dimensions (plus timestamped video scenes), allowing a human reviewer to select the most accurate candidate and save `SRC_VERIFIED_HYBRID` ground-truth records (exportable as JSON or CSV).

---

## Command-Line (CLI) Usage

You can also run the labeller directly from the terminal to generate `youtube_label_result.json` and a standalone `youtube_label_report.html`:

```bash
# Fast transcript mode
python3 youtube_climate_labeller.py "https://www.youtube.com/watch?v=VIDEO_ID" "Optional Title" transcript

# Full multimodal video + audio mode
python3 youtube_climate_labeller.py "https://www.youtube.com/watch?v=VIDEO_ID" "Optional Title" multimodal
```

---

## Key Taxonomy Metrics

### Integration Depth (`D-1` to `D4`)
**Integration Depth** measures how deeply climate and sustainability themes are embedded into a video or storyline—ranging from passive visual props to the primary narrative core.

| Level | Classification | Short Description |
| :--- | :--- | :--- |
| **`D-1`** | **Negative / High-Carbon** | Promotes carbon-intensive behavior or climate misinformation. |
| **`D0`** | **Absent** | No visual or spoken reference to climate/environment. |
| **`D1`** | **Visual Background** | Purely visual props with no speech (e.g., solar panels, EV in background). |
| **`D2`** | **Brief Mention** | A short, passing verbal comment or single line of dialogue. |
| **`D3`** | **Secondary Subplot** | A dedicated scene, segment, or secondary story arc about climate. |
| **`D4`** | **Central Theme** | The main story/video is entirely focused on climate & sustainability. |

