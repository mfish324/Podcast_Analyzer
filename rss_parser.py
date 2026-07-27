"""
RSS Feed Parser for Episode-Level Analysis
Parses podcast RSS feeds to extract episode data with historical dates
"""
import feedparser
import requests
import sqlite3
import re
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from collections import Counter
import time

DB_PATH = Path(__file__).parent / "podcast_trends.db"

# Keywords to search for in episode content
ANALYSIS_KEYWORDS = {
    "financial_fear": [
        "recession", "depression", "crash", "bear market", "inflation",
        "layoff", "layoffs", "downsizing", "unemployment", "bankruptcy",
        "foreclosure", "debt crisis", "market crash", "economic collapse"
    ],
    "financial_greed": [
        "bull market", "all time high", "to the moon", "millionaire",
        "get rich", "wealth", "passive income", "financial freedom",
        "invest now", "buy the dip", "diamond hands"
    ],
    "employment_anxiety": [
        "job search", "job hunting", "career change", "laid off",
        "fired", "unemployment", "job loss", "resume", "interview tips",
        "quiet quitting", "burnout", "work stress"
    ],
    "mental_health": [
        "anxiety", "depression", "mental health", "therapy", "therapist",
        "stress", "burnout", "meditation", "mindfulness", "self care",
        "wellness", "panic", "overwhelm"
    ],
    "tech_trends": [
        "artificial intelligence", "ai ", " ai", "chatgpt", "gpt",
        "machine learning", "automation", "robots", "tech layoffs"
    ],
    "crypto": [
        "bitcoin", "crypto", "ethereum", "blockchain", "nft",
        "web3", "defi", "cryptocurrency"
    ]
}


def init_db():
    """Initialize database tables for RSS episode data."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Parsed episodes from RSS feeds
    c.execute("""
        CREATE TABLE IF NOT EXISTS rss_episodes (
            episode_id TEXT PRIMARY KEY,
            podcast_id TEXT,
            podcast_name TEXT,
            episode_title TEXT,
            episode_description TEXT,
            published_date TEXT,
            duration_seconds INTEGER,
            feed_url TEXT,
            parsed_date TEXT
        )
    """)

    # Keyword occurrences by date (aggregated from episodes)
    c.execute("""
        CREATE TABLE IF NOT EXISTS rss_keyword_daily (
            date TEXT,
            keyword TEXT,
            keyword_category TEXT,
            episode_count INTEGER,
            PRIMARY KEY (date, keyword)
        )
    """)

    # Podcast feeds we're tracking
    c.execute("""
        CREATE TABLE IF NOT EXISTS rss_tracked_feeds (
            feed_url TEXT PRIMARY KEY,
            podcast_name TEXT,
            last_parsed TEXT,
            episode_count INTEGER,
            status TEXT
        )
    """)

    conn.commit()
    return conn


def clean_html(text: str) -> str:
    """Remove HTML tags from text."""
    if not text:
        return ""
    clean = re.sub(r'<[^>]+>', ' ', text)
    clean = re.sub(r'\s+', ' ', clean)
    return clean.strip()


def parse_duration(duration_str: str) -> int:
    """Parse duration string to seconds."""
    if not duration_str:
        return 0

    try:
        # Handle HH:MM:SS format
        if ':' in str(duration_str):
            parts = str(duration_str).split(':')
            if len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            elif len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
        # Handle seconds as integer
        return int(duration_str)
    except:
        return 0


def parse_feed(feed_url: str) -> Tuple[Optional[Dict], List[Dict]]:
    """
    Parse an RSS feed and extract podcast info and episodes.
    Returns (podcast_info, list_of_episodes)
    """
    try:
        # Some feeds need a user agent
        headers = {'User-Agent': 'PodcastTrendIntelligence/1.0'}
        response = requests.get(feed_url, headers=headers, timeout=30)
        response.raise_for_status()

        feed = feedparser.parse(response.content)

        if feed.bozo and not feed.entries:
            print(f"  Warning: Feed parsing issues for {feed_url}")
            return None, []

        # Extract podcast info
        podcast_info = {
            "title": feed.feed.get("title", "Unknown"),
            "author": feed.feed.get("author", feed.feed.get("itunes_author", "")),
            "description": clean_html(feed.feed.get("description", "")),
            "link": feed.feed.get("link", ""),
            "language": feed.feed.get("language", "en"),
            "categories": [],
        }

        # Extract categories
        if hasattr(feed.feed, 'tags'):
            podcast_info["categories"] = [t.term for t in feed.feed.tags if hasattr(t, 'term')]

        # Extract episodes
        episodes = []
        for entry in feed.entries:
            # Parse published date
            pub_date = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                try:
                    pub_date = datetime(*entry.published_parsed[:6]).strftime("%Y-%m-%d")
                except:
                    pass

            # Get duration
            duration = 0
            if hasattr(entry, 'itunes_duration'):
                duration = parse_duration(entry.itunes_duration)

            episode = {
                "id": entry.get("id", entry.get("link", "")),
                "title": entry.get("title", ""),
                "description": clean_html(entry.get("description", entry.get("summary", ""))),
                "published_date": pub_date,
                "duration": duration,
                "link": entry.get("link", ""),
            }
            episodes.append(episode)

        return podcast_info, episodes

    except Exception as e:
        print(f"  Error parsing feed {feed_url}: {e}")
        return None, []


def analyze_keywords(text: str) -> Dict[str, List[str]]:
    """
    Analyze text for keyword occurrences.
    Returns dict of {category: [found_keywords]}
    """
    if not text:
        return {}

    text_lower = text.lower()
    found = {}

    for category, keywords in ANALYSIS_KEYWORDS.items():
        matches = []
        for keyword in keywords:
            if keyword.lower() in text_lower:
                matches.append(keyword)
        if matches:
            found[category] = matches

    return found


def store_episodes(conn, feed_url: str, podcast_info: Dict, episodes: List[Dict]):
    """Store parsed episodes in database."""
    c = conn.cursor()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    podcast_id = feed_url  # Use feed URL as podcast ID

    for episode in episodes:
        episode_id = f"{podcast_id}:{episode['id']}"

        c.execute("""
            INSERT OR REPLACE INTO rss_episodes
            (episode_id, podcast_id, podcast_name, episode_title, episode_description,
             published_date, duration_seconds, feed_url, parsed_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            episode_id,
            podcast_id,
            podcast_info.get("title", ""),
            episode.get("title", ""),
            episode.get("description", "")[:2000],  # Limit description length
            episode.get("published_date"),
            episode.get("duration", 0),
            feed_url,
            today
        ))

    # Update tracked feeds
    c.execute("""
        INSERT OR REPLACE INTO rss_tracked_feeds
        (feed_url, podcast_name, last_parsed, episode_count, status)
        VALUES (?, ?, ?, ?, ?)
    """, (
        feed_url,
        podcast_info.get("title", ""),
        today,
        len(episodes),
        "active"
    ))

    conn.commit()
    return len(episodes)


def aggregate_keywords_by_date(conn):
    """
    Aggregate keyword occurrences by publish date from stored episodes.
    This creates the time-series data for trend analysis.
    """
    c = conn.cursor()

    print("Aggregating keywords by date...")

    # Clear existing aggregations
    c.execute("DELETE FROM rss_keyword_daily")

    # Get all episodes
    c.execute("""
        SELECT published_date, episode_title, episode_description
        FROM rss_episodes
        WHERE published_date IS NOT NULL
    """)

    # Count keywords by date
    date_keyword_counts = {}  # {date: {keyword: count}}

    for pub_date, title, description in c.fetchall():
        if not pub_date:
            continue

        text = f"{title} {description}"
        found_keywords = analyze_keywords(text)

        if pub_date not in date_keyword_counts:
            date_keyword_counts[pub_date] = {}

        for category, keywords in found_keywords.items():
            for keyword in keywords:
                key = (keyword, category)
                if key not in date_keyword_counts[pub_date]:
                    date_keyword_counts[pub_date][key] = 0
                date_keyword_counts[pub_date][key] += 1

    # Store aggregations
    for date, keyword_counts in date_keyword_counts.items():
        for (keyword, category), count in keyword_counts.items():
            c.execute("""
                INSERT OR REPLACE INTO rss_keyword_daily
                (date, keyword, keyword_category, episode_count)
                VALUES (?, ?, ?, ?)
            """, (date, keyword, category, count))

    conn.commit()
    print(f"  Aggregated {len(date_keyword_counts)} dates")


def get_feed_urls_from_db(conn, limit: int = 100) -> List[str]:
    """Get feed URLs from any source table that exists."""
    c = conn.cursor()
    urls = []

    for table in ("discovered_podcasts", "podcastindex_trending"):
        try:
            c.execute(
                f"SELECT DISTINCT feed_url FROM {table} "
                f"WHERE feed_url IS NOT NULL AND feed_url != '' LIMIT ?",
                (limit - len(urls),),
            )
            urls.extend(row[0] for row in c.fetchall())
        except sqlite3.OperationalError:
            # Table doesn't exist (e.g. Podcast Index never set up) — skip.
            continue
        if len(urls) >= limit:
            break

    return urls[:limit]


def lookup_feed_urls_from_itunes(conn, limit: int = 50) -> List[str]:
    """
    Look up feed URLs for discovered podcasts that don't have them yet.
    Uses iTunes lookup API.
    """
    from itunes_collector import lookup_podcast

    c = conn.cursor()

    # Get podcasts without feed URLs
    c.execute("""
        SELECT podcast_id, name FROM discovered_podcasts
        WHERE (feed_url IS NULL OR feed_url = '')
        LIMIT ?
    """, (limit,))

    podcasts = c.fetchall()
    feed_urls = []

    print(f"Looking up feed URLs for {len(podcasts)} podcasts...")

    for podcast_id, name in podcasts:
        result = lookup_podcast(podcast_id)
        if result and result.get("feedUrl"):
            feed_url = result["feedUrl"]

            # Update database
            c.execute("""
                UPDATE discovered_podcasts
                SET feed_url = ?, last_updated = ?
                WHERE podcast_id = ?
            """, (feed_url, datetime.now(timezone.utc).strftime("%Y-%m-%d"), podcast_id))

            feed_urls.append(feed_url)
            print(f"  Found: {name[:40]}")

        time.sleep(0.3)  # Rate limiting

    conn.commit()
    return feed_urls


def parse_multiple_feeds(feed_urls: List[str], conn, max_feeds: int = 50):
    """Parse multiple RSS feeds and store episodes."""
    print(f"Parsing {min(len(feed_urls), max_feeds)} RSS feeds...")

    total_episodes = 0
    successful = 0

    def _safe(s):
        # Strip characters the local console encoding can't handle (Windows cp1252).
        return str(s).encode("ascii", errors="replace").decode("ascii")

    for i, feed_url in enumerate(feed_urls[:max_feeds]):
        print(f"\n[{i+1}/{min(len(feed_urls), max_feeds)}] {feed_url[:60]}...")

        try:
            podcast_info, episodes = parse_feed(feed_url)
        except Exception as e:
            print(f"  Error parsing feed: {_safe(e)[:120]}")
            podcast_info, episodes = None, None

        if podcast_info and episodes:
            try:
                stored = store_episodes(conn, feed_url, podcast_info, episodes)
                total_episodes += stored
                successful += 1
                title = podcast_info.get("title", "")[:40]
                print(f"  Stored {stored} episodes from '{_safe(title)}'")
            except Exception as e:
                print(f"  Store failed: {_safe(e)[:120]}")
        else:
            print(f"  Failed to parse")

        time.sleep(0.5)  # Be nice to servers

    print(f"\nParsed {successful} feeds, stored {total_episodes} episodes")
    return total_episodes


def print_keyword_trends():
    """Print keyword trends from RSS episode data."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    print("=" * 70)
    print("RSS EPISODE KEYWORD TRENDS")
    print("=" * 70)

    # Get date range
    c.execute("SELECT MIN(date), MAX(date) FROM rss_keyword_daily")
    min_date, max_date = c.fetchone()

    if not max_date:
        print("No keyword data available. Run aggregation first.")
        return

    print(f"\nData range: {min_date} to {max_date}")

    # Get top keywords by category
    for category in ANALYSIS_KEYWORDS.keys():
        print(f"\n{category.upper()}")
        print("-" * 40)

        c.execute("""
            SELECT keyword, SUM(episode_count) as total
            FROM rss_keyword_daily
            WHERE keyword_category = ?
            GROUP BY keyword
            ORDER BY total DESC
            LIMIT 10
        """, (category,))

        for keyword, count in c.fetchall():
            print(f"  {keyword:<30} {count:>6} episodes")

    conn.close()


def print_historical_analysis():
    """Print historical keyword trends by month."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    print("=" * 70)
    print("HISTORICAL KEYWORD TRENDS BY MONTH")
    print("=" * 70)

    # Get monthly aggregates for key categories
    for category in ["financial_fear", "employment_anxiety", "mental_health"]:
        print(f"\n{category.upper()}")
        print("-" * 50)

        c.execute("""
            SELECT strftime('%Y-%m', date) as month, SUM(episode_count) as total
            FROM rss_keyword_daily
            WHERE keyword_category = ?
            GROUP BY month
            ORDER BY month DESC
            LIMIT 12
        """, (category,))

        for month, count in c.fetchall():
            bar = "#" * min(int(count / 10), 40)
            print(f"  {month}: {count:>5} {bar}")

    conn.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python rss_parser.py parse <feed_url>     - Parse a single feed")
        print("  python rss_parser.py parse-discovered     - Parse feeds from discovered podcasts")
        print("  python rss_parser.py lookup-feeds         - Look up missing feed URLs from iTunes")
        print("  python rss_parser.py aggregate            - Aggregate keywords by date")
        print("  python rss_parser.py trends               - Print keyword trends")
        print("  python rss_parser.py history              - Print historical analysis")
        sys.exit(1)

    command = sys.argv[1]
    conn = init_db()

    if command == "parse" and len(sys.argv) > 2:
        feed_url = sys.argv[2]
        podcast_info, episodes = parse_feed(feed_url)
        if podcast_info:
            stored = store_episodes(conn, feed_url, podcast_info, episodes)
            print(f"Stored {stored} episodes from '{podcast_info['title']}'")

            # Show sample keyword analysis
            print("\nSample keyword analysis (first 3 episodes):")
            for ep in episodes[:3]:
                text = f"{ep['title']} {ep['description']}"
                found = analyze_keywords(text)
                if found:
                    print(f"  {ep['title'][:50]}: {found}")
        else:
            print("Failed to parse feed")

    elif command == "parse-discovered":
        feed_urls = get_feed_urls_from_db(conn, limit=100)
        if feed_urls:
            parse_multiple_feeds(feed_urls, conn, max_feeds=50)
            aggregate_keywords_by_date(conn)
        else:
            print("No feed URLs found. Run iTunes or Podcast Index collectors first.")

    elif command == "lookup-feeds":
        lookup_feed_urls_from_itunes(conn, limit=50)

    elif command == "aggregate":
        aggregate_keywords_by_date(conn)

    elif command == "trends":
        print_keyword_trends()

    elif command == "history":
        print_historical_analysis()

    else:
        print(f"Unknown command: {command}")

    conn.close()
