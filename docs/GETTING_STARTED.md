# TruthLens – Getting Started

## Architecture

```
Frontend (React)  →  Backend API (FastAPI)  →  ML / Analysis (Python)
                            ↓
                    DB (optional, later)
```

## 1. Run the backend

```bash
cd backend
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0
```

API will be at **http://localhost:8000**. Docs: http://localhost:8000/docs

## 2. Run the React frontend

```bash
cd frontend
npm install
npm run dev
```

Open the URL shown (e.g. **http://localhost:5173**). The app will call the backend at `http://localhost:8000`.

## 3. Use the app

- In the bottom bar, type **article text** or **paste a URL**, then press **Enter**.
- The frontend calls `POST http://localhost:8000/api/analyze` with `{ "text": "..." }` or `{ "url": "..." }`.
- Results (confidence, source credibility, risky phrases, claims) appear in the results panel.

## Optional: Plain HTML frontend

The original static page is still at **`chat-upload.html`**. Open it in a browser (or serve it) to use it without React. It uses the same API.

## Optional: Change API URL

If the backend runs on a different host/port, edit `API_BASE` in `frontend/src/App.jsx`:

```javascript
const API_BASE = 'http://localhost:8000';
```
