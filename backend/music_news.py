# Music News RSS Feed Aggregator
# Fetches news from major music industry sources

import asyncio
import hashlib
from datetime import datetime, timezone
from typing import Optional
import xml.etree.ElementTree as ET
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/news", tags=["Music News"])

# RSS Feed Sources
RSS_SOURCES = {
    "billboard": {
        "name": "Billboard",
        "url": "https://www.billboard.com/feed/",
        "category": "charts",
        "icon": "chart-bar",
        "color": "#ff0050"
    },
    "mbw": {
        "name": "Music Business Worldwide",
        "url": "https://www.musicbusinessworldwide.com/feed/",
        "category": "business",
        "icon": "briefcase",
        "color": "#1a1a2e"
    },
    "variety": {
        "name": "Variety Music",
        "url": "https://variety.com/v/music/feed/",
        "category": "entertainment",
        "icon": "film",
        "color": "#e50914"
    },
    "pitchfork": {
        "name": "Pitchfork",
        "url": "https://pitchfork.com/feed/feed-news/rss",
        "category": "reviews",
        "icon": "music",
        "color": "#ff0000"
    },
    "digitalmusicnews": {
        "name": "Digital Music News",
        "url": "https://www.digitalmusicnews.com/feed/",
        "category": "industry",
        "icon": "globe",
        "color": "#0066cc"
    },
    "hypebot": {
        "name": "Hypebot",
        "url": "https://www.hypebot.com/feed/",
        "category": "tech",
        "icon": "cpu",
        "color": "#6b21a8"
    }
}

# Cache for RSS feeds
_feed_cache = {}
_cache_ttl = 300  # 5 minutes


class NewsItem(BaseModel):
    id: str
    title: str
    description: str
    link: str
    pub_date: str
    source: str
    source_name: str
    category: str
    color: str
    icon: str
    image_url: Optional[str] = None


class NewsResponse(BaseModel):
    items: list[NewsItem]
    sources: list[dict]
    last_updated: str
    total_count: int


def parse_rss_date(date_str: str) -> datetime:
    """Parse various RSS date formats"""
    formats = [
        "%a, %d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S GMT",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%SZ",
        "%a, %d %b %Y %H:%M:%S +0000",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    return datetime.now(timezone.utc)


def extract_image_from_item(item: ET.Element) -> Optional[str]:
    """Extract image URL from RSS item"""
    # Try media:content
    for elem in item.iter():
        if 'content' in elem.tag.lower() and elem.get('url'):
            url = elem.get('url', '')
            if any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']):
                return url
        if 'thumbnail' in elem.tag.lower() and elem.get('url'):
            return elem.get('url')
        if 'enclosure' in elem.tag.lower() and elem.get('type', '').startswith('image'):
            return elem.get('url')
    
    # Try to find image in description
    desc = item.find('description')
    if desc is not None and desc.text:
        import re
        img_match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', desc.text)
        if img_match:
            return img_match.group(1)
    
    return None


def clean_html(text: str) -> str:
    """Remove HTML tags and clean text"""
    if not text:
        return ""
    import re
    # Remove HTML tags
    clean = re.sub(r'<[^>]+>', '', text)
    # Decode HTML entities
    clean = clean.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    clean = clean.replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' ')
    # Clean whitespace
    clean = ' '.join(clean.split())
    # Limit length
    if len(clean) > 300:
        clean = clean[:297] + '...'
    return clean


async def fetch_rss_feed(source_key: str, source_config: dict) -> list[NewsItem]:
    """Fetch and parse a single RSS feed"""
    cache_key = source_key
    now = datetime.now(timezone.utc).timestamp()
    
    # Check cache
    if cache_key in _feed_cache:
        cached_data, cached_time = _feed_cache[cache_key]
        if now - cached_time < _cache_ttl:
            return cached_data
    
    items = []
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                source_config["url"],
                headers={
                    "User-Agent": "LabelOS/1.0 Music News Aggregator",
                    "Accept": "application/rss+xml, application/xml, text/xml"
                },
                follow_redirects=True
            )
            response.raise_for_status()
            
            # Parse XML
            root = ET.fromstring(response.text)
            
            # Find all items (RSS 2.0 or Atom)
            channel = root.find('channel')
            if channel is not None:
                rss_items = channel.findall('item')
            else:
                # Try Atom format
                rss_items = root.findall('.//{http://www.w3.org/2005/Atom}entry')
            
            for item in rss_items[:10]:  # Limit to 10 items per source
                # Get title
                title_elem = item.find('title')
                if title_elem is None:
                    title_elem = item.find('{http://www.w3.org/2005/Atom}title')
                title = title_elem.text if title_elem is not None else "Sans titre"
                
                # Get link
                link_elem = item.find('link')
                if link_elem is None:
                    link_elem = item.find('{http://www.w3.org/2005/Atom}link')
                    link = link_elem.get('href') if link_elem is not None else ""
                else:
                    link = link_elem.text or ""
                
                # Get description
                desc_elem = item.find('description')
                if desc_elem is None:
                    desc_elem = item.find('{http://www.w3.org/2005/Atom}summary')
                description = clean_html(desc_elem.text if desc_elem is not None else "")
                
                # Get publication date
                pub_date_elem = item.find('pubDate')
                if pub_date_elem is None:
                    pub_date_elem = item.find('{http://www.w3.org/2005/Atom}published')
                    if pub_date_elem is None:
                        pub_date_elem = item.find('{http://www.w3.org/2005/Atom}updated')
                
                pub_date = parse_rss_date(pub_date_elem.text if pub_date_elem is not None else "")
                
                # Get image
                image_url = extract_image_from_item(item)
                
                # Generate unique ID
                item_id = hashlib.md5(f"{source_key}:{link}".encode()).hexdigest()[:12]
                
                items.append(NewsItem(
                    id=item_id,
                    title=title.strip() if title else "Sans titre",
                    description=description,
                    link=link.strip() if link else "",
                    pub_date=pub_date.isoformat(),
                    source=source_key,
                    source_name=source_config["name"],
                    category=source_config["category"],
                    color=source_config["color"],
                    icon=source_config["icon"],
                    image_url=image_url
                ))
            
            # Cache the results
            _feed_cache[cache_key] = (items, now)
            
    except Exception as e:
        print(f"Error fetching {source_key}: {e}")
        # Return cached data if available, even if expired
        if cache_key in _feed_cache:
            return _feed_cache[cache_key][0]
    
    return items


@router.get("/feed", response_model=NewsResponse)
async def get_music_news(
    sources: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 20
):
    """
    Get aggregated music news from multiple sources
    
    - sources: Comma-separated source keys (billboard,mbw,pitchfork)
    - category: Filter by category (charts, business, reviews, etc.)
    - limit: Maximum number of items to return
    """
    # Determine which sources to fetch
    if sources:
        source_keys = [s.strip() for s in sources.split(",") if s.strip() in RSS_SOURCES]
    else:
        source_keys = list(RSS_SOURCES.keys())
    
    # Fetch all feeds concurrently
    tasks = [
        fetch_rss_feed(key, RSS_SOURCES[key])
        for key in source_keys
    ]
    results = await asyncio.gather(*tasks)
    
    # Flatten and combine all items
    all_items = []
    for items in results:
        all_items.extend(items)
    
    # Filter by category if specified
    if category:
        all_items = [item for item in all_items if item.category == category]
    
    # Sort by publication date (newest first)
    all_items.sort(key=lambda x: x.pub_date, reverse=True)
    
    # Limit results
    all_items = all_items[:limit]
    
    # Get source info
    sources_info = [
        {
            "key": key,
            "name": config["name"],
            "category": config["category"],
            "color": config["color"],
            "icon": config["icon"]
        }
        for key, config in RSS_SOURCES.items()
    ]
    
    return NewsResponse(
        items=all_items,
        sources=sources_info,
        last_updated=datetime.now(timezone.utc).isoformat(),
        total_count=len(all_items)
    )


@router.get("/sources")
async def get_news_sources():
    """Get list of available news sources"""
    return {
        "sources": [
            {
                "key": key,
                "name": config["name"],
                "url": config["url"],
                "category": config["category"],
                "color": config["color"],
                "icon": config["icon"]
            }
            for key, config in RSS_SOURCES.items()
        ]
    }


@router.get("/categories")
async def get_news_categories():
    """Get list of news categories"""
    categories = set(config["category"] for config in RSS_SOURCES.values())
    return {
        "categories": sorted(list(categories))
    }
