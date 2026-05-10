"""
News Intelligence API — FastAPI application
Endpoints: articles, stats, search, fetch pipeline trigger
"""

import json
import logging
import os
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, desc
from sqlalchemy.orm import Session

from .database import engine, get_db
from . import models, schemas
from .news_fetcher import run_pipeline

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ─── DB init ──────────────────────────────────────────────────────────────────
models.Base.metadata.create_all(bind=engine)

# ─── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="News Intelligence API",
    description="AI-powered news aggregation and analysis platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Background pipeline state ────────────────────────────────────────────────
pipeline_status = {"running": False, "last_run": None, "last_result": None}


def _run_pipeline_bg(max_articles: int):
    pipeline_status["running"] = True
    try:
        result = run_pipeline(max_articles=max_articles)
        pipeline_status["last_result"] = result
        pipeline_status["last_run"] = datetime.utcnow().isoformat()
    except Exception as e:
        logger.error(f"Background pipeline error: {e}")
        pipeline_status["last_result"] = {"error": str(e)}
    finally:
        pipeline_status["running"] = False


# ─── Startup ──────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    db = next(get_db())
    count = db.query(func.count(models.Article.id)).scalar()
    db.close()
    if count == 0:
        logger.info("No articles in DB — running initial pipeline…")
        import threading
        threading.Thread(target=_run_pipeline_bg, args=(50,), daemon=True).start()
    else:
        logger.info(f"DB already has {count} articles — skipping auto-fetch.")


# ─── Health ───────────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


# ─── Pipeline control ─────────────────────────────────────────────────────────
@app.post("/fetch", response_model=schemas.FetchResponse, tags=["Pipeline"])
def trigger_fetch(
    background_tasks: BackgroundTasks,
    max_articles: int = Query(default=100, ge=10, le=500),
):
    """Trigger a background news fetch + AI processing pipeline."""
    if pipeline_status["running"]:
        raise HTTPException(status_code=409, detail="Pipeline already running")
    background_tasks.add_task(_run_pipeline_bg, max_articles)
    return schemas.FetchResponse(
        message="Pipeline started in background",
        fetched=0, stored=0, processed=0,
    )


@app.get("/fetch/status", tags=["Pipeline"])
def fetch_status():
    return pipeline_status


# ─── Articles ─────────────────────────────────────────────────────────────────
@app.get("/articles", response_model=schemas.ArticleListResponse, tags=["Articles"])
def list_articles(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    search: Optional[str] = Query(default=None, description="Search in title/description"),
    sentiment: Optional[str] = Query(default=None, description="Filter by sentiment"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    source: Optional[str] = Query(default=None, description="Filter by source"),
    sort_by: str = Query(default="published_at", description="Sort field"),
    sort_order: str = Query(default="desc", description="asc or desc"),
    db: Session = Depends(get_db),
):
    query = db.query(models.Article)

    # Filters
    if search:
        like = f"%{search}%"
        query = query.filter(
            models.Article.title.ilike(like) |
            models.Article.description.ilike(like) |
            models.Article.summary.ilike(like)
        )
    if sentiment:
        query = query.filter(models.Article.sentiment == sentiment.lower())
    if category:
        query = query.filter(models.Article.category.ilike(f"%{category}%"))
    if source:
        query = query.filter(models.Article.source.ilike(f"%{source}%"))

    # Total before pagination
    total = query.count()

    # Sorting
    sort_col = getattr(models.Article, sort_by, models.Article.published_at)
    query = query.order_by(desc(sort_col) if sort_order == "desc" else sort_col)

    # Pagination
    offset = (page - 1) * page_size
    articles = query.offset(offset).limit(page_size).all()
    total_pages = max(1, (total + page_size - 1) // page_size)

    return schemas.ArticleListResponse(
        articles=articles,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@app.get("/articles/{article_id}", response_model=schemas.ArticleResponse, tags=["Articles"])
def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article


# ─── Stats ────────────────────────────────────────────────────────────────────
@app.get("/stats", response_model=schemas.StatsResponse, tags=["Analytics"])
def get_stats(db: Session = Depends(get_db)):
    total = db.query(func.count(models.Article.id)).scalar() or 0
    processed = db.query(func.count(models.Article.id)).filter(
        models.Article.ai_processed == True
    ).scalar() or 0

    # Sentiment breakdown
    sentiment_rows = (
        db.query(models.Article.sentiment, func.count(models.Article.id))
        .filter(models.Article.sentiment.isnot(None))
        .group_by(models.Article.sentiment)
        .all()
    )
    sentiment_breakdown = {row[0]: row[1] for row in sentiment_rows}

    # Category breakdown (top 10)
    category_rows = (
        db.query(models.Article.category, func.count(models.Article.id))
        .filter(models.Article.category.isnot(None))
        .group_by(models.Article.category)
        .order_by(desc(func.count(models.Article.id)))
        .limit(10)
        .all()
    )
    category_breakdown = {row[0]: row[1] for row in category_rows}

    # Source breakdown (top 10)
    source_rows = (
        db.query(models.Article.source, func.count(models.Article.id))
        .filter(models.Article.source.isnot(None))
        .group_by(models.Article.source)
        .order_by(desc(func.count(models.Article.id)))
        .limit(10)
        .all()
    )
    source_breakdown = {row[0]: row[1] for row in source_rows}

    # Latest fetch time
    latest = db.query(func.max(models.Article.fetched_at)).scalar()

    return schemas.StatsResponse(
        total_articles=total,
        processed_articles=processed,
        sentiment_breakdown=sentiment_breakdown,
        category_breakdown=category_breakdown,
        source_breakdown=source_breakdown,
        latest_fetch=latest,
    )


# ─── Sources & Categories (for filter dropdowns) ──────────────────────────────
@app.get("/filters", tags=["Analytics"])
def get_filters(db: Session = Depends(get_db)):
    sources = (
        db.query(models.Article.source)
        .filter(models.Article.source.isnot(None))
        .distinct()
        .order_by(models.Article.source)
        .all()
    )
    categories = (
        db.query(models.Article.category)
        .filter(models.Article.category.isnot(None))
        .distinct()
        .order_by(models.Article.category)
        .all()
    )
    return {
        "sources": [r[0] for r in sources if r[0]],
        "categories": [r[0] for r in categories if r[0]],
    }