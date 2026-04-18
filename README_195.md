# TruthLens — AI-Powered Fake News & Misinformation Detector

> A web app that analyzes article text for credibility and misinformation risk, returning an explainable stress score with risky phrases, suspicious claims, and a plain-language explanation.

## Team

| Name | GitHub | Email |
|------|--------|-------|
| Jeffrey Castro | [JeffreyC-23](https://github.com/JeffreyC-23) | jeffrey.castro@sjsu.edu |
| Ali Halmamat | [mr-uyghur](https://github.com/mr-uyghur) | ali.halmamat@sjsu.edu|
| Brian Tran | [meachadue](https://github.com/meachadue) | brian.tran02@sjsu.edu |
| Quang Bao Ngan Tran | [@username](https://github.com/username) | quangbaongan.tran@sjsu.edu |

**Advisor:** [Charan Bhaskar]

---

## Problem Statement

Misinformation spreads quickly online, and many “fake news detectors” behave like black boxes that output a label without context. Readers need **clear, interpretable signals** about why a piece of content may be misleading and what to verify.

TruthLens helps users assess an article’s credibility by producing an explainable “stress score,” surfacing suspicious claims and risky phrases, and providing a plain-language explanation and recommendation.

## Solution

TruthLens is a React + Django web application. Users paste article text into the frontend, which sends it to a Django REST API. The backend runs AI analysis (via one or more LLM providers) and returns a structured result that the UI renders as a “credibility analysis” report.

### Key Features

- Stress score (0–100) and credibility label
- Suspicious claims extracted from the article
- Risky phrases highlighted to show what triggered concern
- Plain-language explanation and reader recommendation

---

## Demo

- Demo video: [Add link]

**Live Demo:** [Add URL if deployed]

---

## Screenshots

| Feature | Screenshot |
|---------|------------|
| Home / Input | (add screenshot) |
| Results | (add screenshot) |

---

## Tech Stack

| Category | Technology |
|----------|------------|
| Frontend | React (Vite), Axios |
| Backend | Django, Django REST Framework, django-cors-headers |
| AI Providers | OpenAI, Google Gemini, Anthropic Claude (configurable) |
| Database | SQLite (dev) |
| Deployment | TBD |

---

## Getting Started

### Prerequisites

- Node.js 18+ and npm
- Python 3.10+ (recommended)

### Installation

```bash
# Clone the repository
git clone https://github.com/SJSU-CMPE-195/group-project-machine-ai.git
cd group-project-machine-ai

# Backend (Django)
cd backend
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit backend/.env with your values (do not commit secrets)

# Run database migrations (if applicable)
python manage.py migrate

# Frontend (React)
cd ../frontend
npm install
```

### Running Locally

```bash
# Terminal 1: backend API
cd backend
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000

# Terminal 2: frontend
cd frontend
npm run dev

# Frontend runs at http://localhost:5173 (or whatever Vite prints)
# Backend runs at http://localhost:8000
```

### Running Tests

```bash
# (Add tests here)
# Backend: python manage.py test
# Frontend: npm test (if configured)
```

---

## API Reference

<details>
<summary>Click to expand API endpoints</summary>

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/analyze/` | Analyze pasted article text and return a structured credibility result |

</details>

---

## Project Structure

```
.
├── backend/            # Django API + analysis services (OpenAI/Gemini/Claude)
├── frontend/           # React app (Vite)
├── docs/               # Project docs
├── src/                # (Template / misc)
├── tests/              # (Template / misc)
└── README_195.md
```

---

## Contributing

1. Create a feature branch (`git checkout -b feature/amazing-feature`)
2. Commit your changes (`git commit -m 'Add amazing feature'`)
3. Push to the branch (`git push origin feature/amazing-feature`)
4. Open a Pull Request

### Branch Naming

- `feature/` - New features
- `fix/` - Bug fixes
- `docs/` - Documentation updates
- `refactor/` - Code refactoring

### Commit Messages

Use clear, descriptive commit messages:
- `Add user authentication endpoint`
- `Fix database connection timeout issue`
- `Update README with setup instructions`

---

## Acknowledgments

- [Resource/Library/Person]
- [Resource/Library/Person]

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

*CMPE 195A/B - Senior Design Project | San Jose State University | Spring 2026*
