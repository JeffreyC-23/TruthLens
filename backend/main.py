"""
TruthLens Backend API
FastAPI app: /api/analyze, /api/source
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from analysis.pipeline import run_analysis, get_source_credibility

app = FastAPI(title="TruthLens API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    text: Optional[str] = None
    url: Optional[str] = None


@app.get("/")
def root():
    return {"service": "TruthLens API", "docs": "/docs"}


@app.post("/api/analyze")
def analyze(request: AnalyzeRequest):
    """Run full analysis: credibility, highlights, claims/fallacies, source score."""
    if not request.text and not request.url:
        raise HTTPException(status_code=400, detail="Provide 'text' or 'url'")
    try:
        result = run_analysis(text=request.text, url=request.url)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/source")
def source(url: str):
    """Get source credibility score for a URL."""
    try:
        return get_source_credibility(url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
