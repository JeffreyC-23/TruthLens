# TruthLens

**Local multi-LLM credibility checker for text, URLs, screenshots, and short videos.**

TruthLens is a **BYOK (Bring Your Own Key)** desktop app: you paste your own OpenAI, Google Gemini, and Anthropic API keys, and analysis runs on your machine. It fans requests out to multiple models plus a keyless Evidence agent, then returns one explainable consensus report — stress score, risky phrases, suspicious claims, and sources — instead of a black-box label.

---

## Team

| Name | GitHub | Email |
| :--- | :--- | :--- |
| Ali Halmamat | [@mr-uyghur](https://github.com/mr-uyghur) | ali.halmamat@sjsu.edu |
| Jeffrey Castro | [@JeffreyC-23](https://github.com/JeffreyC-23) | jeffrey.castro@sjsu.edu |
| Quang Bao Ngan Tran | [@quangbaongantran-sudo](https://github.com/quangbaongantran-sudo) | quangbaongan.tran@sjsu.edu |

**Advisor:** Charan Bhaskar  
**Course:** SJSU CMPE 195 · Project U28

---

## Features

- **Multi-model consensus** — OpenAI GPT, Google Gemini, Anthropic Claude in parallel
- **Keyless Evidence agent** — fact-check and Wikipedia lookups without an extra API key
- **Explainable stress score** — 0–100 risk rating with model confidence
- **Forensic breakdown** — risky phrases, suspicious claims, and sources
- **Multimodal input** — paste text, a URL, a screenshot, or a short video
- **Local BYOK desktop** — keys and history stay on-device (SQLite); no team cloud required
- **GitHub Release zips** — download, unzip, run; Settings includes picture guides for API keys

---

## Get the app (download and run)

TruthLens ships as **GitHub Release** zip files. No cloud host is required.

1. Open **[Releases](https://github.com/JeffreyC-23/TruthLens/releases)** (or the class fork releases if you use that remote).
2. Download the zip for your system:
   - **Apple Silicon Mac** (M1/M2/M3/M4): `TruthLens-macos-arm64.zip`
   - **Intel Mac**: `TruthLens-macos-intel.zip`
   - **Windows**: `TruthLens-windows.zip`
   - **Linux**: `TruthLens-linux.zip`
3. Unzip anywhere and open **`START_HERE.txt`** first.
4. Double-click **`RUN_FIRST`** (`.command` on Mac, `.bat` on Windows, `.sh` on Linux). The first run installs Python tools in the background.
5. Your browser opens TruthLens. Click **Settings**, add your API keys, then Analyze text, a link, a photo, or a video.

**macOS Gatekeeper:** if macOS blocks the first open (“Apple could not verify…”), follow **`START_HERE.txt`** — Control-click `RUN_FIRST.command` → Open, or **System Settings → Privacy & Security → Open Anyway**.

**What stays on your computer:** API keys and chat history use a local SQLite file in the app folder.

**Maintainers:** push a `v*` tag (or run **Actions → Build TruthLens Release Zips**) to attach the four zips. See [`packaging/`](packaging/) and [`.github/workflows/release.yml`](.github/workflows/release.yml).

---

## How it works

```text
User Input (Text · URL · Image · Video)
        │
        ▼
React / Vite UI  (+ Settings: BYOK keys → local .env)
        │
        ▼
Django REST (local orchestrator · SQLite · 127.0.0.1)
        │
        ├──► OpenAI GPT
        ├──► Google Gemini
        ├──► Anthropic Claude
        └──► Evidence Agent (keyless)
        │
        ▼
Consensus Result — Stress · Claims · Phrases · Sources
```

**Video path:** captions via `yt-dlp` / `ffmpeg`, or local Whisper transcription; if there is no usable text, sampled frames are analyzed as images. `ffmpeg` / `ffprobe` must be on `PATH`.

Set `TRUTHLENS_MOCK_MODE=1` to exercise the analysis path without live AI keys.

---

## Tech stack

| Layer | Stack |
| :--- | :--- |
| Frontend | React 18, Vite, Axios, CSS variables |
| Backend | Django 5 + Django REST Framework |
| Orchestration | ThreadPoolExecutor fan-out to GPT / Gemini / Claude + Evidence |
| Storage | Local SQLite (keys + history on desktop) |
| Video | ffmpeg, yt-dlp, faster-whisper |

---

## Project structure

```text
├── backend/           # Django API + analysis services + tests
├── frontend/          # React / Vite UI
├── packaging/         # Release zips, RUN_FIRST, START_HERE
├── browser-extension/ # Experimental / not the primary distribution path
├── docs/
├── impl.yaml
└── README.md
```

---

## Develop from source

### Prerequisites

- Python 3.10+
- Node.js 18+ and npm
- ffmpeg and ffprobe (video)
- OpenAI, Gemini, and Anthropic API keys (for live analysis)

### Backend

```bash
git clone https://github.com/JeffreyC-23/TruthLens.git
cd TruthLens/backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # add OPENAI_API_KEY, GEMINI_API_KEY, ANTHROPIC_API_KEY
python manage.py migrate
python manage.py runserver
```

Never commit `.env` or API keys.

### Frontend

```bash
cd TruthLens/frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). For a typical local API, run Django on `http://127.0.0.1:8000`.

### Tests

```bash
cd TruthLens/backend
source venv/bin/activate
python manage.py test -v 2
```

```bash
cd TruthLens/frontend
npm run build
```

---

## Demo

Video: https://youtu.be/sfO04nkhzhI

Typical walkthrough: open the desktop app → add keys in Settings → submit text, a URL, a screenshot, or a short video → review consensus stress score, claims, phrases, and sources.

---

## License

Distributed under the MIT License. See [LICENSE](LICENSE).

Part of the SJSU CMPE 195B Senior Project | Fall 2026
