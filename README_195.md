# TruthLens

## Team

| Name | GitHub | Email |
|------|--------|-------|
| Ali Halmamat | [@mr-uyghur](https://github.com/mr-uyghur) | ali.halmamat@sjsu.edu |
| Jeffrey Castro | [@JeffreyC-23](https://github.com/JeffreyC-23) | jeffrey.castro@sjsu.edu |
| Quang Bao Ngan Tran | https://github.com/quangbaongantran-sudo | quangbaongan.tran@sjsu.edu|
| [Name 4] | [@username](https://github.com/username) | name@sjsu.edu |

**Advisor:** Charan Bhaskar

## Project Description

TruthLens is an AI-powered fake news and misinformation detector. Users submit article text or a screenshot through a React frontend; a Django REST API orchestrates parallel calls to multiple LLMs (OpenAI GPT, Google Gemini, Anthropic Claude) and returns a single explainable report with a stress score, risky phrases, and suspicious claims so readers can see *why* content looks problematic, not just a black-box label.

## Proof of Concept Scope

**What this PoC demonstrates**

- End-to-end flow: upload or paste text (or an image) in the React app → `POST /api/analyze/` or `POST /api/analyze-image/` → backend parses input, fans out to the three providers in parallel (`ThreadPoolExecutor` in `backend/analysis/services/orchestrator.py`), aggregates outputs (including conflict handling via a custom severity index), and returns a stress score plus structured claims and phrases for the UI.
- Core API/backend behavior: DRF views act as a thin controller layer; orchestration and per-provider logic live under `backend/analysis/services/` (one module per agent) for modularity and future model swaps.
- Operational basics: API keys via `.env` (not hardcoded), DRF throttling for rate limiting, and multi-part image handling for screenshots of articles.

**What is not included yet (intentionally)**

- Polished, production-grade UI/UX.
- Full automated test coverage and production-hardening.
- User authentication, accounts, and persistent history (database-backed features planned for CMPE 195B).

## Prerequisites

- **Node.js** 18+ and **npm**
- **Python** 3.10+ (recommended)
- API keys for the providers you enable: **OpenAI**, **Google Gemini**, and **Anthropic** (see `backend/.env.example`)

## Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/SJSU-CMPE-195/group-project-machine-ai.git
   cd group-project-machine-ai
   ```

2. **Backend (Django)**

   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate    # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env
   # Edit .env: set OPENAI_API_KEY, GEMINI_API_KEY, ANTHROPIC_API_KEY (and any other vars listed in .env.example)
   python manage.py migrate
   ```

3. **Frontend (React / Vite)**

   ```bash
   cd ../frontend
   npm install
   ```

## Running the PoC

1. **Start the API** (from `backend` with the virtualenv active):

   ```bash
   cd backend
   source venv/bin/activate
   python manage.py runserver 0.0.0.0:8000
   ```

2. **Start the frontend** (separate terminal):

   ```bash
   cd frontend
   npm run dev
   ```

3. **Try it:** open the URL Vite prints (typically `http://localhost:5173`). Paste article text or use the image flow; confirm the UI shows the stress score, highlights, and claims after the backend responds.

> Optional: the backend also exposes `POST /api/analyze-url/` for URL-based flows when that feature is enabled in the app.

## Demo

- Add **screenshots** or a **GIF** here (home/input screen and results view).
- **Video:** [Add demo video link when available]

## Technical Stack

| Layer | Technologies |
|--------|----------------|
| Frontend | React 18, Vite, Axios, CSS (design tokens / variables) |
| Backend | Django 5, Django REST Framework, django-cors-headers |
| AI | OpenAI API, Google Gemini API, Anthropic API; parallel orchestration via `ThreadPoolExecutor` |
| Data (PoC) | SQLite for local Django defaults (no auth/history persistence in this milestone) |
| Tooling | Git feature branches, `.env` for secrets, DRF throttling |

## What's Next (195B)

- Cloud deployment toward a production-ready release.
- UI/UX polish and accessibility refinements.
- Browser extension parity for guest tokens / page analysis.

## Guest quotas and admin usage

- Anonymous users receive a **server-signed guest token** (`POST /api/guest/session/`), stored in the browser and sent as `X-Guest-Token`. Guests are limited to **2 analyses per UTC day** (configurable via `GUEST_DAILY_ANALYZE_LIMIT`). Signed-in users default to **50/day**; there is also an IP safety net (`IP_DAILY_ANALYZE_LIMIT`).
- Every billable analyze call writes a `UsageEvent` (success / error / limited) with optional token and estimated cost fields.
- **Admins** can open `/admin/usage` or call `GET /api/admin/usage/summary/`. Grant access by setting Supabase Auth `app_metadata.role` to `admin`, or by listing emails/ids in `ADMIN_EMAILS` / `ADMIN_USER_IDS` in `backend/.env`.

---

*CMPE 195A — Proof of Concept | San Jose State University | Spring 2026*
