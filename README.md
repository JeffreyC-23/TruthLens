# 🛡️ TruthLens

**AI-Powered Fake News & Misinformation Detector**

TruthLens is a sophisticated web application designed to combat the spread of misinformation. Unlike traditional "black-box" detectors, TruthLens provides transparent, explainable analysis by fanning out requests to multiple state-of-the-art LLMs simultaneously and aggregating their findings into a single consensus verdict.

---

## 🚀 Key Features

- **Multi-Agent Consensus:** Aggregates analysis from OpenAI GPT, Google Gemini, and Anthropic Claude for a non-biased perspective.
- **Explainable Stress Score:** A 0–100 rating of an article's credibility based on linguistic patterns and factual consistency.
- **Forensic Breakdown:** 
  - **Risky Phrases:** Highlights specific manipulative or sensationalist language.
  - **Suspicious Claims:** Extracts claims that require external verification.
- **Vision Support:** Upload images or screenshots of news articles for OCR-based analysis and manipulation detection.
- **Deep/Light Mode:** Full accessibility support with a modern, high-contrast interface.

---

## 🛠️ Tech Stack

### Frontend
- **Framework:** React 18 (Vite)
- **State/API:** Axios
- **Styling:** Vanilla CSS (Modern CSS Variables)

### Backend
- **Framework:** Django 5.0 + Django REST Framework (DRF)
- **Concurrency:** Python ThreadPoolExecutor (Parallel AI Orchestration)
- **AI Integration:** OpenAI API, Google Gemini API, Anthropic API

---

## 📁 Project Structure

```text
├── backend/
│   ├── analysis/             # Core logic: Views, Serializers, Throttles
│   │   └── services/         # AI Agents (GPT, Gemini, Claude) & Orchestrator
│   └── truthlens/            # Project settings & configuration
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI (StressScore, ResultCard, etc.)
│   │   ├── services/         # Centralized API service (Axios)
│   │   └── pages/            # View components (Home)
│   └── public/               # Static assets
└── docs/                     # Technical documentation
```

---

## ⚙️ Setup & Installation

### Backend Setup
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure environment variables:
   - Copy `.env.example` to `.env`.
   - Add your `OPENAI_API_KEY`, `GEMINI_API_KEY`, and `ANTHROPIC_API_KEY`.
5. Run migrations and start the server:
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd frontend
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

## ⚖️ License

Distributed under the MIT License. See `LICENSE` for more information.

---

*Part of the SJSU CMPE 195 Senior Design Project | Spring 2026*
