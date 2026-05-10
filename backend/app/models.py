from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float
from sqlalchemy.sql import func
from .database import Base


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    
    # Core article fields
    title = Column(String(500), nullable=False, index=True)
    description = Column(Text)
    content = Column(Text)
    url = Column(String(1000), unique=True, nullable=False, index=True)
    image_url = Column(String(1000))
    source = Column(String(200), index=True)
    author = Column(String(300))
    category = Column(String(100), index=True)
    country = Column(String(100))
    language = Column(String(10))
    
    # Timestamps
    published_at = Column(DateTime(timezone=True))
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))

    # AI-generated fields
    summary = Column(Text)
    sentiment = Column(String(20), index=True)  # positive, negative, neutral
    sentiment_score = Column(Float)              # confidence score 0-1
    insights = Column(Text)                      # JSON string of key insights
    keywords = Column(Text)                      # JSON string of extracted keywords
    
    # Processing flag
    ai_processed = Column(Boolean, default=False, index=True)

    def __repr__(self):
        return f"<Article id={self.id} title={self.title[:50]!r}>"