from typing import Optional, Dict, Any

import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl

from analysis import analyze_text

app = FastAPI(
    title="Fake News Detection API",
    description="Simple demo fake news detector with ML + heuristics + debate mode",
    version="1.0.0",
)

# Allow browser frontend (even from file://)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for demo; in real apps, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    text: Optional[str] = None
    url: Optional[HttpUrl] = None


class AnalyzeResponse(BaseModel):
    label: str
    confidence: float
    prob_fake: float
    prob_real: float
    scores: Dict[str, float]
    highlights: list
    debate: Dict[str, list]
    meta: Dict[str, Any]


def _extract_text_from_url(url: str) -> str:
    try:
        resp = requests.get(url, timeout=8)
        resp.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not fetch URL: {e}")

    soup = BeautifulSoup(resp.text, "html.parser")
    # Very simple extraction: join all <p> tags
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    text = "\n".join(paragraphs)
    if not text.strip():
        raise HTTPException(status_code=400, detail="No readable text found at the URL.")
    return text


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(req: AnalyzeRequest):
    if not req.text and not req.url:
        raise HTTPException(status_code=400, detail="Provide either 'text' or 'url'")

    text_to_analyze = req.text or ""
    if req.url and not req.text:
        text_to_analyze = _extract_text_from_url(str(req.url))

    if not text_to_analyze or not text_to_analyze.strip():
        raise HTTPException(status_code=400, detail="No text to analyze after processing.")

    try:
        result = analyze_text(text_to_analyze)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Add source_url to meta (even if None)
    result["meta"]["source_url"] = str(req.url) if req.url else None

    return result


@app.get("/")
async def root():
    return {"message": "Fake News Detection API is running. POST /analyze with text or url."}
