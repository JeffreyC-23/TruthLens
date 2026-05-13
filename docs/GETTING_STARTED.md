# TruthLens – Getting Started

## Architecture

```
Frontend (React)  →  Backend API (Django + DRF)  →  AI Agents (OpenAI / Gemini / Claude)
```

## 1. Run the backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows

pip install -r requirements.txt

# Copy the example env file and fill in your API keys
cp .env.example .env

python manage.py runserver
```

API will be at **http://localhost:8000**.

### Environment variables

All required keys are listed in `backend/.env.example`. At minimum you need:

| Variable | Where to get it |
|---|---|
| `DJANGO_SECRET_KEY` | Generate: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `OPENAI_API_KEY` | https://platform.openai.com/api-keys |
| `GEMINI_API_KEY` | https://aistudio.google.com/app/apikey |
| `ANTHROPIC_API_KEY` | https://console.anthropic.com/settings/keys |

## 2. Run the React frontend

```bash
cd frontend
npm install
npm run dev
```

Open the URL shown (e.g. **http://localhost:5173**). The app calls the backend at `http://localhost:8000`.

## 3. API endpoints

| Method | Path | Body | Purpose |
|---|---|---|---|
| POST | `/api/analyze/` | `{ "text": "..." }` | Analyze article text |
| POST | `/api/analyze-url/` | `{ "url": "..." }` | Fetch a URL and analyze it |
| POST | `/api/analyze-image/` | multipart `image` field | Analyze an image |

All endpoints return the same response shape:

```json
{
  "consensus": { "label": "...", "stress_score": 0, "confidence": 0, "explanation": "...", ... },
  "individual": [ { "agent": "gpt", ... }, { "agent": "gemini", ... }, { "agent": "claude", ... } ]
}
```

## Optional: Change API URL

If the backend runs on a different host/port, edit `API_BASE` in `frontend/src/App.jsx`:

```javascript
const API_BASE = 'http://localhost:8000';
```
