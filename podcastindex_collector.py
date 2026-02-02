"""
Podcast Index API Collector
Uses the free, open-source Podcast Index API for podcast discovery and trends

Register for free API keys at: https://api.podcastindex.org/
"""
import requests
import sqlite3
import hashlib
import time
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Optional

DB_PATH = Path(__file__).parent / "podcast_trends.db"

# Podcast Index API endpoint
API_BASE = "https://api.podcastindex.org/api/1.0"


class PodcastIndexClient:
    """Client for Podcast Index API with authentication."""

    def __init__(self, api_key: str = None, api_secret: str = None):
        """
        Initialize client with API credentials.
        Can use environment variables PODCAST_INDEX_API_KEY and PODCAST_INDEX_API_SECRET
        """
        self.api_key = api_key or os.environ.get("PODCAST_INDEX_API_KEY", "")
        self.api_secret = api_secret or os.environ.get("PODCAST_INDEX_API_SECRET", "")

        if not self.api_key or not self.api_secret:
            raise ValueError(
                "API credentials required. Set PODCAST_INDEX_API_KEY and PODCAST_INDEX_API_SECRET "
                "environment variables or pass them to the constructor.\n"
                "Get free keys at: https://api.podcastindex.org/"
            )

    def _get_headers(self) -> Dict[str, str]:
        """Generate authentication headers for API request."""
        auth_date = str(int(time.time()))
        hash_input = self.api_key + self.api_secret + auth_date
        authorization = hashlib.sha1(hash_input.encode()).hexdigest()

        return {
            "User-Agent": "PodcastTrendIntelligence/1.0",
            "X-Auth-Key": self.api_key,
            "X-Auth-Date": auth_date,
            "Authorization": authorization
        }

    def _request(self, endpoint: str, params: Dict = None) -> Dict:
        """Make authenticated request to API."""
        url = f"{API_BASE}/{endpoint}"
        try:
            resp = requests.get(url, headers=self._get_headers(), params=params, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.RequestException as e:
            print(f"API request failed: {e}")
            return {"status": "error", "description": str(e)}

    def search(self, query: str, max_results: int = 100) -> Dict:
        """Search for podcasts by term."""
        return self._request("search/byterm", {"q": query, "max": max_results})

    def trending(self, max_results: int = 100, lang: str = "en", cat: str = None) -> Dict:
        """Get trending podcasts."""
        params = {"max": max_results, "lang": lang}
        if cat:
            params["cat"] = cat
        return self._request("podcasts/trending", params)

    def recent_feeds(self, max_results: int = 100, lang: str = "en") -> Dict:
        """Get recently added podcast feeds."""
        return self._request("recent/feeds", {"max": max_results, "lang": lang})

    def recent_episodes(self, max_results: int = 100, lang: str = "en") -> Dict:
        """Get recently published episodes."""
        return self._request("recent/episodes", {"max": max_results, "lang": lang})

    def categories(self) -> Dict:
        """Get list of all categories."""
        return self._request("categories/list")

    def podcasts_by_category(self, category_id: int, max_results: int = 100) -> Dict:
        """Get podcasts in a specific category."""
        return self._request("podcasts/bycategory", {"id": category_id, "max": max_results})

    def podcast_by_feed_url(self, feed_url: str) -> Dict:
        """Look up podcast by feed URL."""
        return self._request("podcasts/byfeedurl", {"url": feed_url})

    def podcast_by_id(self, feed_id: int) -> Dict:
        """Look up podcast by Podcast Index ID."""
        return self._request("podcasts/byfeedid", {"id": feed_id})

    def episodes_by_feed_id(self, feed_id: int, max_results: int = 100) -> Dict:
        """Get episodes for a specific podcast."""
        return self._request("episodes/byfeedid", {"id": feed_id, "max": max_results})

    def stats(self) -> Dict:
        """Get overall Podcast Index stats."""
        return self._request("stats/current")


def init_db():
    """Initialize database tables for Podcast Index data."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Podcast Index trending snapshots
    c.execute("""
        CREATE TABLE IF NOT EXISTS podcastindex_trending (
            date TEXT,
            rank INTEGER,
            feed_id INTEGER,
            title TEXT,
            author TEXT,
            feed_url TEXT,
            description TEXT,
            categories TEXT,
            trending_score INTEGER,
            PRIMARY KEY (date, rank)
        )
    """)

    # Podcast Index recent feeds (new podcasts)
    c.execute("""
        CREATE TABLE IF NOT EXISTS podcastindex_recent_feeds (
            date TEXT,
            feed_id INTEGER,
            title TEXT,
            author TEXT,
            feed_url TEXT,
            categories TEXT,
            added_date TEXT,
            PRIMARY KEY (date, feed_id)
        )
    """)

    # Podcast Index category stats
    c.execute("""
        CREATE TABLE IF NOT EXISTS podcastindex_categories (
            date TEXT,
            category_id INTEGER,
            category_name TEXT,
            feed_count INTEGER,
            PRIMARY KEY (date, category_id)
        )
    """)

    # Podcast Index overall stats
    c.execute("""
        CREATE TABLE IF NOT EXISTS podcastindex_stats (
            date TEXT PRIMARY KEY,
            total_feeds INTEGER,
            total_episodes INTEGER,
            feeds_last_3_days INTEGER,
            episodes_last_3_days INTEGER
        )
    """)

    # Search results for trend keywords
    c.execute("""
        CREATE TABLE IF NOT EXISTS podcastindex_keyword_search (
            date TEXT,
            keyword TEXT,
            keyword_category TEXT,
            result_count INTEGER,
            PRIMARY KEY (date, keyword)
        )
    """)

    conn.commit()
    return conn


def collect_trending(client: PodcastIndexClient, conn):
    """Collect current trending podcasts."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    c = conn.cursor()

    print(f"Collecting trending podcasts for {today}...")

    result = client.trending(max_results=100)

    if result.get("status") == "true":
        feeds = result.get("feeds", [])
        for rank, feed in enumerate(feeds, 1):
            c.execute("""
                INSERT OR REPLACE INTO podcastindex_trending
                (date, rank, feed_id, title, author, feed_url, description, categories, trending_score)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                today, rank,
                feed.get("id"),
                feed.get("title", ""),
                feed.get("author", ""),
                feed.get("url", ""),
                feed.get("description", "")[:500],
                json.dumps(feed.get("categories", {})),
                feed.get("trendScore", 0)
            ))

        print(f"  Stored {len(feeds)} trending podcasts")
    else:
        print(f"  Error: {result.get('description', 'Unknown error')}")

    conn.commit()


def collect_recent_feeds(client: PodcastIndexClient, conn):
    """Collect recently added podcast feeds."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    c = conn.cursor()

    print(f"Collecting recent feeds for {today}...")

    result = client.recent_feeds(max_results=100)

    if result.get("status") == "true":
        feeds = result.get("feeds", [])
        for feed in feeds:
            c.execute("""
                INSERT OR REPLACE INTO podcastindex_recent_feeds
                (date, feed_id, title, author, feed_url, categories, added_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                today,
                feed.get("id"),
                feed.get("title", ""),
                feed.get("author", ""),
                feed.get("url", ""),
                json.dumps(feed.get("categories", {})),
                feed.get("newestItemPubdate", "")
            ))

        print(f"  Stored {len(feeds)} recent feeds")
    else:
        print(f"  Error: {result.get('description', 'Unknown error')}")

    conn.commit()


def collect_stats(client: PodcastIndexClient, conn):
    """Collect overall Podcast Index statistics."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    c = conn.cursor()

    print(f"Collecting stats for {today}...")

    result = client.stats()

    if result.get("status") == "true":
        stats = result.get("stats", {})
        c.execute("""
            INSERT OR REPLACE INTO podcastindex_stats
            (date, total_feeds, total_episodes, feeds_last_3_days, episodes_last_3_days)
            VALUES (?, ?, ?, ?, ?)
        """, (
            today,
            stats.get("feedCountTotal", 0),
            stats.get("episodeCountTotal", 0),
            stats.get("feedsWithNewEpisodes3days", 0),
            stats.get("feedsWithValueBlocks", 0)  # Placeholder
        ))
        print(f"  Total feeds: {stats.get('feedCountTotal', 0):,}")
        print(f"  Total episodes: {stats.get('episodeCountTotal', 0):,}")
    else:
        print(f"  Error: {result.get('description', 'Unknown error')}")

    conn.commit()


def collect_keyword_search(client: PodcastIndexClient, conn):
    """Search for trend keywords and store result counts."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    c = conn.cursor()

    # Import keywords from itunes_collector
    from itunes_collector import TREND_KEYWORDS

    print(f"Collecting keyword search results for {today}...")

    for category, keywords in TREND_KEYWORDS.items():
        print(f"\n  {category}:")
        for keyword in keywords:
            result = client.search(keyword, max_results=100)

            if result.get("status") == "true":
                count = result.get("count", 0)

                c.execute("""
                    INSERT OR REPLACE INTO podcastindex_keyword_search
                    (date, keyword, keyword_category, result_count)
                    VALUES (?, ?, ?, ?)
                """, (today, keyword, category, count))

                print(f"    {keyword}: {count} results")
            else:
                print(f"    {keyword}: Error")

            time.sleep(0.3)  # Rate limiting

    conn.commit()
    print("\nKeyword search complete!")


def print_trending_summary():
    """Print summary of trending podcasts."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("SELECT MAX(date) FROM podcastindex_trending")
    latest_date = c.fetchone()[0]

    if not latest_date:
        print("No trending data available")
        return

    print("=" * 70)
    print(f"PODCAST INDEX TRENDING - {latest_date}")
    print("=" * 70)

    c.execute("""
        SELECT rank, title, author, trending_score
        FROM podcastindex_trending
        WHERE date = ?
        ORDER BY rank LIMIT 20
    """, (latest_date,))

    print("\nTOP 20 TRENDING PODCASTS")
    print("-" * 70)
    for rank, title, author, score in c.fetchall():
        print(f"  {rank:>2}. {title[:45]:<45} (Score: {score})")

    conn.close()


def print_stats_summary():
    """Print Podcast Index stats."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("SELECT * FROM podcastindex_stats ORDER BY date DESC LIMIT 7")
    rows = c.fetchall()

    if not rows:
        print("No stats data available")
        return

    print("=" * 70)
    print("PODCAST INDEX STATS (Last 7 days)")
    print("=" * 70)
    print(f"\n{'Date':<12} {'Total Feeds':>15} {'Total Episodes':>18}")
    print("-" * 50)

    for row in rows:
        date, feeds, episodes, _, _ = row
        print(f"{date:<12} {feeds:>15,} {episodes:>18,}")

    conn.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python podcastindex_collector.py trending     - Collect trending podcasts")
        print("  python podcastindex_collector.py recent       - Collect recent feeds")
        print("  python podcastindex_collector.py stats        - Collect platform stats")
        print("  python podcastindex_collector.py keywords     - Search trend keywords")
        print("  python podcastindex_collector.py all          - Collect everything")
        print("  python podcastindex_collector.py summary      - Print trending summary")
        print("")
        print("Environment variables required:")
        print("  PODCAST_INDEX_API_KEY    - Your API key")
        print("  PODCAST_INDEX_API_SECRET - Your API secret")
        print("")
        print("Get free API keys at: https://api.podcastindex.org/")
        sys.exit(1)

    command = sys.argv[1]

    if command == "summary":
        print_trending_summary()
    elif command == "stats-summary":
        print_stats_summary()
    else:
        try:
            client = PodcastIndexClient()
            conn = init_db()

            if command == "trending":
                collect_trending(client, conn)
            elif command == "recent":
                collect_recent_feeds(client, conn)
            elif command == "stats":
                collect_stats(client, conn)
            elif command == "keywords":
                collect_keyword_search(client, conn)
            elif command == "all":
                collect_trending(client, conn)
                collect_recent_feeds(client, conn)
                collect_stats(client, conn)
                collect_keyword_search(client, conn)
            else:
                print(f"Unknown command: {command}")

            conn.close()

        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)
