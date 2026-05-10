"""
Free RSS News Fetcher — pulls real articles from major news outlets
via publicly available RSS feeds. No API key required.
"""

import logging
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List, Dict, Any, Optional

import requests

logger = logging.getLogger(__name__)

# ─── Free RSS feeds from major outlets ─────────────────────────────────────────
RSS_FEEDS = [
    {"url": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml", "source": "New York Times", "category": "world"},
    {"url": "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml", "source": "New York Times", "category": "technology"},
    {"url": "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml", "source": "New York Times", "category": "business"},
    {"url": "https://rss.nytimes.com/services/xml/rss/nyt/Science.xml", "source": "New York Times", "category": "science"},
    {"url": "https://feeds.bbci.co.uk/news/world/rss.xml", "source": "BBC News", "category": "world"},
    {"url": "https://feeds.bbci.co.uk/news/technology/rss.xml", "source": "BBC News", "category": "technology"},
    {"url": "https://feeds.bbci.co.uk/news/business/rss.xml", "source": "BBC News", "category": "business"},
    {"url": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml", "source": "BBC News", "category": "science"},
    {"url": "http://rss.cnn.com/rss/edition_world.rss", "source": "CNN", "category": "world"},
    {"url": "http://rss.cnn.com/rss/edition_technology.rss", "source": "CNN", "category": "technology"},
    {"url": "http://rss.cnn.com/rss/money_news_international.rss", "source": "CNN", "category": "business"},
    {"url": "https://www.aljazeera.com/xml/rss/all.xml", "source": "Al Jazeera", "category": "world"},
    {"url": "https://feeds.reuters.com/reuters/topNews", "source": "Reuters", "category": "world"},
    {"url": "https://feeds.reuters.com/reuters/technologyNews", "source": "Reuters", "category": "technology"},
    {"url": "https://feeds.reuters.com/reuters/businessNews", "source": "Reuters", "category": "business"},
    {"url": "https://feeds.reuters.com/reuters/scienceNews", "source": "Reuters", "category": "science"},
]

# Common RSS date formats
DATE_FORMATS = [
    "%a, %d %b %Y %H:%M:%S %z",
    "%a, %d %b %Y %H:%M:%S %Z",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%SZ",
    "%a, %d %b %Y %H:%M:%S",
]


def _parse_rss_date(date_str: Optional[str]) -> Optional[datetime]:
    if not date_str:
        return None
    date_str = date_str.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(date_str, fmt)
        except (ValueError, TypeError):
            continue
    return None


def _get_text(item: ET.Element, tag: str) -> Optional[str]:
    """Safely get text from an XML element."""
    el = item.find(tag)
    if el is not None and el.text:
        return el.text.strip()
    return None


def _extract_image(item: ET.Element) -> Optional[str]:
    """Try to find an image URL from various RSS elements."""
    # media:thumbnail or media:content
    for ns in ["media", "{http://search.yahoo.com/mrss/}"]:
        for tag in ["thumbnail", "content"]:
            el = item.find(f"{ns}:{tag}" if not ns.startswith("{") else f"{ns}{tag}")
            if el is not None:
                url = el.get("url")
                if url:
                    return url
    # enclosure (common in RSS 2.0)
    enc = item.find("enclosure")
    if enc is not None:
        enc_type = enc.get("type", "")
        if "image" in enc_type:
            return enc.get("url")
    return None


def fetch_rss_feed(feed_info: Dict[str, str]) -> List[Dict[str, Any]]:
    """Fetch and parse a single RSS feed."""
    url = feed_info["url"]
    source = feed_info["source"]
    category = feed_info["category"]
    articles = []

    try:
        resp = requests.get(url, timeout=10, headers={
            "User-Agent": "NewsIntelligencePlatform/1.0"
        })
        resp.raise_for_status()
        root = ET.fromstring(resp.content)

        # RSS 2.0 format
        for item in root.findall(".//item"):
            title = _get_text(item, "title")
            link = _get_text(item, "link")
            if not title or not link:
                continue

            description = _get_text(item, "description") or ""
            # Clean HTML tags from description
            import re
            description = re.sub(r"<[^>]+>", "", description).strip()

            articles.append({
                "title": title,
                "link": link,
                "description": description,
                "content": description,  # RSS usually has desc only
                "image_url": _extract_image(item),
                "source_id": source,
                "creator": None,
                "category": [category],
                "country": None,
                "language": "en",
                "pubDate": _get_text(item, "pubDate"),
            })

    except Exception as e:
        logger.warning(f"Failed to fetch RSS feed {source}/{category}: {e}")

    return articles


def fetch_all_rss(max_articles: int = 200) -> List[Dict[str, Any]]:
    """Fetch articles from all configured RSS feeds."""
    all_articles = []
    seen_urls = set()

    for feed in RSS_FEEDS:
        try:
            items = fetch_rss_feed(feed)
            for item in items:
                url = item.get("link", "")
                if url not in seen_urls:
                    seen_urls.add(url)
                    all_articles.append(item)
            logger.info(f"  RSS {feed['source']}/{feed['category']}: {len(items)} articles")
        except Exception as e:
            logger.warning(f"  RSS {feed['source']} failed: {e}")

        if len(all_articles) >= max_articles:
            break

    logger.info(f"Total RSS articles fetched: {len(all_articles)}")
    return all_articles[:max_articles]
