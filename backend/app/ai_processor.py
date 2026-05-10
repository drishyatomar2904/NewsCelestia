"""
AI Processor — uses Google Gemini to generate real summaries,
sentiment analysis, and key insights for news articles.
"""

import os
import re
import json
import time
import logging
from typing import Dict, Any, Optional

from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# ─── Configure Gemini ──────────────────────────────────────────────────────────
_client = None
_RATE_LIMIT_DELAY = 13  # seconds between calls (5 req/min free tier)
_last_call_time = 0.0


def _get_client():
    """Return (or lazily create) the Gemini client."""
    global _client
    key = os.getenv("GEMINI_API_KEY", "")
    if not key or "YOUR_" in key.upper():
        return None
    if _client is None:
        _client = genai.Client(api_key=key)
    return _client


# ─── Main entry point ──────────────────────────────────────────────────────────

def process_article(article_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process a single article with Gemini AI.
    Returns summary, sentiment, sentiment_score, insights, keywords.
    Falls back to rule-based logic if Gemini is unavailable.
    """
    title = (article_data.get("title") or "").strip()
    description = (article_data.get("description") or "").strip()
    content = (article_data.get("content") or description).strip()
    text = f"{title}\n\n{description}\n\n{content}"[:4000]   # stay within token budget

    client = _get_client()
    if client:
        return _process_with_gemini(client, title, text)
    else:
        logger.warning("Gemini API key not set – using rule-based fallback")
        return _process_fallback(title, text)


# ─── Gemini processing ─────────────────────────────────────────────────────────

_PROMPT_TEMPLATE = """You are a professional news analyst. Analyze the following news article and respond ONLY with valid JSON (no markdown, no extra text).

Article:
\"\"\"
{text}
\"\"\"

Return exactly this JSON structure:
{{
  "summary": "<1-2 sentence factual summary of the article>",
  "sentiment": "<one of: positive | negative | neutral>",
  "sentiment_score": <float 0.0-1.0 representing confidence>,
  "insights": [
    "<key insight 1>",
    "<key insight 2>",
    "<key insight 3>",
    "<key insight 4>",
    "<key insight 5>"
  ],
  "keywords": ["<keyword1>", "<keyword2>", "<keyword3>", "<keyword4>", "<keyword5>"]
}}

Rules:
- summary: Concise, factual, 1-2 sentences only.
- sentiment: Exactly one of positive/negative/neutral based on overall tone.
- sentiment_score: Confidence 0.0-1.0 (e.g. 0.85 = highly confident).
- insights: 3-5 specific, actionable insights drawn from the article.
- keywords: 3-5 most important topic keywords.
"""


def _process_with_gemini(client, title: str, text: str) -> Dict[str, Any]:
    """Call Gemini with rate-limit pacing and one 429 retry."""
    global _last_call_time

    # Pace requests to stay within 5/min free tier
    elapsed = time.time() - _last_call_time
    if elapsed < _RATE_LIMIT_DELAY:
        time.sleep(_RATE_LIMIT_DELAY - elapsed)

    prompt = _PROMPT_TEMPLATE.format(text=text)
    max_retries = 2
    for attempt in range(max_retries):
        try:
            _last_call_time = time.time()
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=1024,
                ),
            )
            raw = response.text.strip()
            # Strip markdown fences if present
            raw = re.sub(r'^```[a-z]*\n?', '', raw)
            raw = re.sub(r'```$', '', raw).strip()
            data = json.loads(raw)
            logger.info(f"Gemini processed: '{title[:50]}' → {data.get('sentiment','?')}")
            return {
                "summary": data.get("summary", ""),
                "sentiment": _validate_sentiment(data.get("sentiment", "neutral")),
                "sentiment_score": float(data.get("sentiment_score", 0.5)),
                "insights": json.dumps(data.get("insights", [])[:5]),
                "keywords": json.dumps(data.get("keywords", [])[:5]),
            }
        except Exception as e:
            err_str = str(e)
            # Handle 429 rate limit: always wait 65s (safe for 5/min free tier)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                logger.warning("Gemini rate limit hit — waiting 65s then retrying…")
                time.sleep(65)
                continue
            logger.error(f"Gemini error for '{title[:60]}': {e}")
            break
    return _process_fallback(title, text)


# ─── Rule-based fallback ───────────────────────────────────────────────────────

_POSITIVE_WORDS = {
    "growth", "increase", "success", "breakthrough", "innovation", "positive",
    "gain", "profit", "launch", "improve", "rise", "surge", "record", "win",
    "award", "benefit", "boost", "expand", "recover", "achieve", "advance",
}
_NEGATIVE_WORDS = {
    "decline", "fall", "crisis", "problem", "concern", "risk", "loss", "negative",
    "drop", "crash", "fail", "lawsuit", "fraud", "scandal", "layoff", "cut",
    "recession", "bankruptcy", "hack", "breach", "warn", "threat", "fear",
}


def _process_fallback(title: str, text: str) -> Dict[str, Any]:
    """Simple rule-based fallback when Gemini is unavailable."""
    words = set(text.lower().split())
    pos = len(words & _POSITIVE_WORDS)
    neg = len(words & _NEGATIVE_WORDS)

    if pos > neg:
        sentiment, score = "positive", min(0.5 + (pos - neg) * 0.05, 0.9)
    elif neg > pos:
        sentiment, score = "negative", min(0.5 + (neg - pos) * 0.05, 0.9)
    else:
        sentiment, score = "neutral", 0.5

    sentences = [s.strip() for s in text.replace("\n", ". ").split(".") if len(s.strip()) > 30]
    summary = ". ".join(sentences[:2]) + "." if sentences else f"{title}."

    insights = [
        f"This story covers developments related to: {title[:80]}",
        "Stakeholders and industry observers are monitoring the situation closely.",
        "The outcome may influence related sectors and market conditions.",
        "Further developments are expected as the story evolves.",
        "Context and background analysis would provide deeper understanding.",
    ]

    # Simple keyword extraction: most frequent meaningful words
    stop = {"the","a","an","and","or","but","in","on","at","to","for","of","is","are","was","were","be","been","has","have","had","this","that","with","from","by","as","it","its","not","we","they","he","she","i","you"}
    freq: Dict[str, int] = {}
    for w in text.lower().split():
        w = w.strip(".,!?;:\"'()[]")
        if len(w) > 3 and w not in stop:
            freq[w] = freq.get(w, 0) + 1
    keywords = sorted(freq, key=freq.get, reverse=True)[:5]

    return {
        "summary": summary[:300],
        "sentiment": sentiment,
        "sentiment_score": round(score, 2),
        "insights": json.dumps(insights[:5]),
        "keywords": json.dumps(keywords),
    }


def _validate_sentiment(value: str) -> str:
    valid = {"positive", "negative", "neutral"}
    return value.lower() if value.lower() in valid else "neutral"
