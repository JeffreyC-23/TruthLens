# 🛡️ TruthLens

**AI-Powered Fake News & Misinformation Detector**

TruthLens is a sophisticated web application designed to combat the spread of misinformation. Unlike traditional "black-box" detectors, TruthLens provides transparent, explainable analysis by fanning out requests to multiple state-of-the-art LLMs simultaneously and aggregating their findings into a single consensus verdict.

---
## 👥 Team

| **Name** | **GitHub** | **Email** |
| :--- | :--- | :--- |
| Ali Halmamat | [@mr-uyghur](https://github.com/mr-uyghur) | ali.halmamat@sjsu.edu |
| Jeffrey Castro | [@JeffreyC-23](https://github.com/JeffreyC-23) | jeffrey.castro@sjsu.edu |
| Quang Bao Ngan Tran | [@quangbaongantran-sudo](https://github.com/quangbaongantran-sudo) | quangbaongan.tran@sjsu.edu |

**Advisor:** Charan Bhaskar

## 📝 Project Description

TruthLens helps users evaluate potentially misleading news articles. Users can submit article text, a page link, an article screenshot, or a short video through the web application.

The system sends the content to multiple AI providers and returns an explainable report containing a stress score, risky phrases, suspicious claims, and recommendations.

---
## 🚀 Prototype Scope

### Key Features

- **Multi-Agent Consensus:** Aggregates analysis from OpenAI GPT, Google Gemini, and Anthropic Claude for a non-biased perspective.
- **Explainable Stress Score:** A 0–100 rating of an article's credibility based on linguistic patterns and factual consistency.
- **Forensic Breakdown:** 
  - **Risky Phrases:** Highlights specific manipulative or sensationalist language.
  - **Suspicious Claims:** Extracts claims that require external verification.
- **Vision Support:** Upload images or screenshots of news articles for OCR-based analysis and manipulation detection.
- **Video Support:** Paste a video link or upload an MP4, WEBM, or MOV. Captions or a local transcript are analyzed as text. If the video has no usable text, TruthLens samples a few frames and analyzes them as photos.
- **Deep/Light Mode:** Full accessibility support with a modern, high-contrast interface.

---
### Current Prototype

The current prototype lets a user submit article text, a URL, an article screenshot, or a video. The Django API returns an explainable report with a stress score, risky phrases, and suspicious claims. Signed-in users can save conversations. Anonymous users receive a guest token with a daily limit. Set `TRUTHLENS_MOCK_MODE=1` to run the analysis path without live AI API keys.

Video analysis accepts a public link (including YouTube) or an uploaded file up to 3 minutes and 80 MB. `ffmpeg` and `ffprobe` must be on `PATH`. Captions are extracted with `yt-dlp` or `ffmpeg` and do not use model tokens. Videos without captions are transcribed locally with faster-whisper (`WHISPER_MODEL`, default `base`); the model downloads once into the local cache. Speech transcription is limited to 3 minutes. A longer video is still accepted when it already has enough captions.

### Not Included Yet

- Deeper browser-extension integration.

---

## Get the app (download and run)

TruthLens is distributed as **GitHub Release** zip files (not GitHub Packages). No cloud host is required. You run it on your computer and use **your own** OpenAI, Google Gemini, and Anthropic API keys.

1. Open the repository **[Releases](https://github.com/SJSU-CMPE-195/group-project-machine-ai/releases)** page.
2. Download the zip for your system:
   - **Apple Silicon Mac** (M1/M2/M3/M4): `TruthLens-macos-arm64.zip`
   - **Intel Mac**: `TruthLens-macos-intel.zip`
   - **Windows**: `TruthLens-windows.zip`
   - **Linux**: `TruthLens-linux.zip`
3. Unzip the folder anywhere. Open **`START_HERE.txt`** first — it has the full beginner instructions.
4. Double-click **`RUN_FIRST`** (`.command` on Mac, `.bat` on Windows, `.sh` on Linux). The first run installs Python tools in the background — you do not need to know coding.
5. Your browser opens TruthLens. Click **Settings** and follow the picture guides to create and paste your API keys.
6. Return to Analyze and try an article, link, photo, or video.

**macOS security warning:** macOS often blocks the first open with “Apple could not verify…”. That is Gatekeeper (unsigned free apps), not proof of malware. Follow **`START_HERE.txt`** section 3: click Done → Control-click `RUN_FIRST.command` → Open → Open, or use **System Settings → Privacy & Security → Open Anyway**.

**What stays on your computer:** API keys and chat history use a local SQLite file inside the app folder. Nothing is sent to the team’s cloud database.

**For graders / developers:** the full source code remains in this GitHub repository (Code tab). Releases are only the easy download path.

**Maintainers:** push a `v*` tag (or run **Actions → Build TruthLens Release Zips**) to build and attach the four zips. See [`packaging/`](packaging/) and [`.github/workflows/release.yml`](.github/workflows/release.yml).

---
## 🏗️ System Architecture

TruthLens contains a React/Vite frontend, a Django REST API, an analysis orchestration layer, and multiple AI provider services.

```text
User
  |
  v
React/Vite Frontend
  |
  | HTTP request
  v
Django REST API
  |
  v
Analysis Orchestrator
  |
  +--> OpenAI GPT
  +--> Google Gemini
  +--> Anthropic Claude
  |
  v
Aggregated Analysis Result
  |
  +--> Stress Score
  +--> Risky Phrases
  +--> Suspicious Claims
  +--> Recommendations
```

## Technical Stack

### Frontend
- **Framework:** React 18 (Vite)
- **State/API:** Axios
- **Styling:** Vanilla CSS (Modern CSS Variables)

### Backend
- **Framework:** Django 5.0 + Django REST Framework (DRF)
- **Concurrency:** Python ThreadPoolExecutor (Parallel AI Orchestration)
- **AI Integration:** OpenAI API, Google Gemini API, Anthropic API
- **Video reading:** ffmpeg, yt-dlp, faster-whisper (local transcription only)

---
## 📁 Project Structure

```text
├── backend/
│   ├── analysis/
│   │   ├── services/
│   │   ├── serializers.py
│   │   ├── views.py
│   │   └── tests/
│   └── truthlens/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── services/
│   │   └── pages/
│   └── public/
├── browser-extension/
├── docs/
├── impl.yaml
└── README.md
```

---
## Prerequisites
- Python 3.10 or newer
- Node.js 18 or newer
- npm
- ffmpeg and ffprobe (required for video upload and for videos without captions)
- OpenAI API key
- Google Gemini API key
- Anthropic API key
- Internet connection for live AI analysis
---

## ⚙️ Installation

### Backend Setup
1. Clone the repository and open the backend folder:

   ```bash
   git clone https://github.com/SJSU-CMPE-195/group-project-machine-ai.git
   cd group-project-machine-ai/backend
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure environment variables:
   - Copy `.env.example` to `.env`.
   - Add your `OPENAI_API_KEY`, `GEMINI_API_KEY`, and `ANTHROPIC_API_KEY`.

5. Run migrations and start the server:
   Add the required API keys to .env. Never commit .env to GitHub.

   ```bash
   python manage.py migrate
   python manage.py runserver
   ```
---
### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd group-project-machine-ai/frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the development server:
   ```bash
   npm run dev
   ```

---
## ▶️ Running the Prototype
Open two Terminal windows.

1.Start the Backend

In the first Terminal:

```bash
cd group-project-machine-ai/backend
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

2. Start the Frontend

In the second Terminal:

```bash
cd group-project-machine-ai/frontend
npm run dev
```
3. Open the URL printed by Vite, usually:

   http://localhost:5173

---

## Testing

Run the backend tests:

```bash
cd group-project-machine-ai/backend
source venv/bin/activate
python manage.py test -v 2
```

The backend tests cover request validation, serializers, API views, analysis aggregation, stress-score thresholds, duplicate claims, and duplicate phrases.

Build the frontend:

```bash
cd group-project-machine-ai/frontend
npm run build
```

The frontend build verifies that the React/Vite application compiles successfully for production.

---
## 🎥 Demo
Video: https://youtu.be/6KFa2UctIww

The demo will show a complete user journey:
1. Open the TruthLens frontend.
2. Submit realistic article text or an article screenshot.
3. Send the request to the Django REST API.
4. Process the content through the AI analysis services.
5. Aggregate the provider responses.
6. Display the stress score, risky phrases, suspicious claims, and recommendations.

---
## 🔮 What's Next

Before the Project Expo, the team plans to:
- Publish GitHub Release zips and polish the in-app API key guides.
- Improve browser-extension integration.
- Improve frontend accessibility and error handling.

---
## ⚖️ License

---
Distributed under the MIT License. See LICENSE for more information.

---
Part of the SJSU CMPE 195B Senior Project | Fall 2026


