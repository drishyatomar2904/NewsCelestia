"""
News Fetcher — pulls articles from NewsData.io API with pagination,
deduplication, and AI processing.
"""

import os
import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

import requests
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from .models import Article
from .ai_processor import process_article

load_dotenv()
logger = logging.getLogger(__name__)

NEWSDATA_BASE_URL = "https://newsdata.io/api/1/latest"
DEFAULT_CATEGORIES = "business,technology,science,world,politics"
DEFAULT_LANGUAGE = "en"


def _parse_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    """Parse datetime strings from NewsData.io or RSS feeds."""
    if not dt_str:
        return None
    formats = [
        "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S",
        "%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z",
        "%a, %d %b %Y %H:%M:%S",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(dt_str.strip(), fmt)
        except (ValueError, TypeError):
            continue
    return None


def _has_valid_api_key() -> bool:
    """Check if a real (non-placeholder) NewsData.io key is configured."""
    key = os.getenv("NEWSDATA_API_KEY", "")
    return bool(key) and "YOUR_" not in key.upper() and "HERE" not in key.upper()


def fetch_page(api_key: str, page_token: Optional[str] = None,
               categories: str = DEFAULT_CATEGORIES,
               language: str = DEFAULT_LANGUAGE) -> Dict[str, Any]:
    """Fetch a single page of results from NewsData.io."""
    params: Dict[str, Any] = {
        "apikey": api_key,
        "category": categories,
        "language": language,
        "size": 10,  # max per free-tier page
    }
    if page_token:
        params["page"] = page_token

    resp = requests.get(NEWSDATA_BASE_URL, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()


def fetch_news_articles(max_articles: int = 100,
                        categories: str = DEFAULT_CATEGORIES) -> List[Dict[str, Any]]:
    """
    Fetch articles. Uses NewsData.io API if key is set,
    otherwise falls back to free RSS feeds (no key needed).
    """
    all_articles: List[Dict[str, Any]] = []

    # 1. Always fetch from free RSS feeds for broad coverage
    try:
        from .rss_fetcher import fetch_all_rss
        rss_articles = fetch_all_rss(max_articles // 2)
        all_articles.extend(rss_articles)
        logger.info(f"Added {len(rss_articles)} articles from RSS feeds")
    except Exception as e:
        logger.error(f"Error fetching RSS: {e}")

    # 2. Add NewsData API articles if key is valid
    if _has_valid_api_key():
        api_key = os.getenv("NEWSDATA_API_KEY", "")
        newsdata_target = max_articles - len(all_articles)
        if newsdata_target > 0:
            logger.info("NewsData API key found, adding premium articles...")
    next_page: Optional[str] = None
    attempts = 0
    max_pages = (max_articles // 10) + 2

    while len(all_articles) < max_articles and attempts < max_pages:
        try:
            data = fetch_page(api_key, next_page, categories)
        except requests.HTTPError as e:
            logger.error(f"HTTP error fetching news (page {attempts}): {e}")
            break
        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            break

        results = data.get("results") or []
        all_articles.extend(results)
        next_page = data.get("nextPage")
        attempts += 1

        logger.info(f"  Page {attempts}: fetched {len(results)} articles "
                    f"(total so far: {len(all_articles)})")

        if not next_page or not results:
            break

        # Polite rate-limit pause (free tier: 200 req/day)
        time.sleep(0.5)

    return all_articles[:max_articles]


def store_articles(raw_articles: List[Dict[str, Any]], db: Session,
                   process_ai: bool = True) -> Dict[str, int]:
    """
    Deduplicate, validate, and persist articles to DB.
    Optionally run AI processing per article.
    Returns counts: fetched, skipped, stored, processed.
    """
    counts = {"fetched": len(raw_articles), "skipped": 0, "stored": 0, "processed": 0}

    for raw in raw_articles:
        url = (raw.get("link") or "").strip()
        title = (raw.get("title") or "").strip()

        # Skip if missing required fields
        if not url or not title:
            counts["skipped"] += 1
            continue

        # Deduplicate by URL
        if db.query(Article).filter(Article.url == url).first():
            counts["skipped"] += 1
            continue

        # Build article
        article = Article(
            title=title,
            description=raw.get("description"),
            content=raw.get("content"),
            url=url,
            image_url=raw.get("image_url"),
            source=raw.get("source_id"),
            author=", ".join(raw.get("creator") or []) or None,
            category=", ".join(raw.get("category") or []) or None,
            country=", ".join(raw.get("country") or []) or None,
            language=raw.get("language"),
            published_at=_parse_datetime(raw.get("pubDate")),
        )

        # AI processing
        if process_ai:
            try:
                ai = process_article(raw)
                article.summary = ai.get("summary")
                article.sentiment = ai.get("sentiment")
                article.sentiment_score = ai.get("sentiment_score")
                article.insights = ai.get("insights")
                article.keywords = ai.get("keywords")
                article.ai_processed = True
                article.processed_at = datetime.utcnow()
                counts["processed"] += 1
            except Exception as e:
                logger.error(f"AI processing failed for '{title[:60]}': {e}")

        db.add(article)
        db.commit()
        counts["stored"] += 1

    logger.info(f"Pipeline complete: {counts}")
    return counts


def run_pipeline(max_articles: int = 100, db: Session = None) -> Dict[str, int]:
    """Top-level pipeline: fetch → validate → store → AI process."""
    from .database import SessionLocal

    own_session = db is None
    if own_session:
        db = SessionLocal()

    try:
        logger.info(f"Starting news pipeline (target: {max_articles} articles)…")
        raw = fetch_news_articles(max_articles)
        if not raw:
            return {"fetched": 0, "skipped": 0, "stored": 0, "processed": 0}
        return store_articles(raw, db, process_ai=True)
    finally:
        if own_session:
            db.close()
