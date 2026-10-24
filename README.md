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

TruthLens helps users evaluate potentially misleading news articles. Users can submit article text or upload an article screenshot through the web application.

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
- **Deep/Light Mode:** Full accessibility support with a modern, high-contrast interface.

---
### Current Prototype

The current prototype supports submitting article text and article images through the React frontend. The Django REST API validates the request, sends the content to the analysis services, aggregates the AI responses, and displays the final report to the user.

### Not Included Yet

- User authentication and accounts.
- Persistent user analysis history.
- User dashboard.
- Guest tokens.
- Mock mode without external AI API keys.
- Cloud deployment.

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

├── backend/
│   ├── analysis/
│   │   ├── services/         # AI Agents and Analysis Orchestrator
│   │   ├── serializers.py    # Request Validation
│   │   ├── views.py          # API Endpoints
│   │   └── tests/            # Backend Tests
│   └── truthlens/            # Project Settings and Configuration
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI Components
│   │   ├── services/         # Centralized API Service
│   │   └── pages/            # View Components
│   └── public/               # Static Assets
├── browser-extension/        # Browser Extension Files
├── docs/                     # Technical Documentation
├── impl.yaml                 # Implementation Instructions
└── README.md

---

## Prerequisites
- Python 3.10 or newer
- Node.js 18 or newer
- npm
- OpenAI API key
- Google Gemini API key
- Anthropic API key
- Internet connection for live AI analysis

## ⚙️ Installation

### Backend Setup
1. 
   ```bash
   git clone https://github.com/SJSU-CMPE-195/group-project-machine-ai.git
   cd group-project-machine-ai/backend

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
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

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

2. Start the Frontend

In the second Terminal:

 ```bash
 cd group-project-machine-ai/frontend
 npm run dev

3. Open the URL printed by Vite, usually:

   http://localhost:5173

---

##🧪 Testing
Run the backend tests:
cd group-project-machine-ai/backend
source venv/bin/activate
python manage.py test -v 2
The backend tests cover request validation, serializers, API views, analysis aggregation, stress-score thresholds, duplicate claims, and duplicate phrases.

Build the frontend:
cd group-project-machine-ai/frontend
npm run build
The frontend build verifies that the React/Vite application compiles successfully for production.

---

## 🎥 Demo
Video: ADD_VIDEO_LINK_HERE

The demo will show a complete user journey:
1. Open the TruthLens frontend.
2. Submit realistic article text or an article screenshot.
3. Send the request to the Django REST API.
4. Process the content through the AI analysis services.
5. Aggregate the provider responses.
6. Display the stress score, risky phrases, suspicious claims, and recommendations.
Screenshots will be added to the docs/ directory before final submission.

---

## 🔮 What's Next
Before the Project Expo, the team plans to:
- Add user authentication and user accounts.
- Add persistent analysis history.
- Add a user dashboard.
- Implement guest tokens and daily usage limits.
- Add mock mode without external AI API keys.
- Improve frontend accessibility and error handling.
- Improve browser-extension integration.
- Deploy the frontend and backend to the cloud.

---

## ⚖️ License
---

Distributed under the MIT License. See LICENSE for more information.

---

Part of the SJSU CMPE 195B Senior Project | Fall 2026


