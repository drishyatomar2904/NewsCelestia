from pydantic import BaseModel, HttpUrl
from typing import List, Optional
from datetime import datetime


class ArticleBase(BaseModel):
    title: str
    description: Optional[str] = None
    content: Optional[str] = None
    url: str
    image_url: Optional[str] = None
    source: Optional[str] = None
    author: Optional[str] = None
    category: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None
    published_at: Optional[datetime] = None


class ArticleCreate(ArticleBase):
    pass


class ArticleResponse(ArticleBase):
    id: int
    fetched_at: Optional[datetime] = None
    processed_at: Optional[datetime] = None
    summary: Optional[str] = None
    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = None
    insights: Optional[str] = None      # JSON string
    keywords: Optional[str] = None      # JSON string
    ai_processed: bool = False

    model_config = {"from_attributes": True}


class ArticleListResponse(BaseModel):
    articles: List[ArticleResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class FetchResponse(BaseModel):
    message: str
    fetched: int
    stored: int
    processed: int


class StatsResponse(BaseModel):
    total_articles: int
    processed_articles: int
    sentiment_breakdown: dict
    category_breakdown: dict
    source_breakdown: dict
    latest_fetch: Optional[datetime] = None