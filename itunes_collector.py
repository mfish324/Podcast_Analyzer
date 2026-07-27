"""
iTunes Podcast API Collector
Uses Apple's free, unauthenticated APIs for podcast discovery and search
"""
import requests
import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path
import time
from typing import List, Dict, Optional

DB_PATH = Path(__file__).parent / "podcast_trends.db"

# iTunes API endpoints (no authentication required)
ITUNES_SEARCH_URL = "https://itunes.apple.com/search"
ITUNES_LOOKUP_URL = "https://itunes.apple.com/lookup"
ITUNES_RSS_URL = "https://rss.itunes.apple.com/api/v1"

# Genre IDs for iTunes podcast categories
ITUNES_GENRES = {
    1321: "Business",
    1303: "Comedy",
    1304: "Education",
    1483: "Fiction",
    1511: "Government",
    1512: "Health & Fitness",
    1301: "Arts",
    1305: "Kids & Family",
    1502: "Leisure",
    1310: "Music",
    1489: "News",
    1314: "Religion & Spirituality",
    1533: "Science",
    1324: "Society & Culture",
    1545: "Sports",
    1318: "Technology",
    1309: "TV & Film",
    1487: "True Crime",
}

# Keywords to track for trend analysis
TREND_KEYWORDS = {
    "financial": [
        "recession", "inflation", "stock market", "investing",
        "cryptocurrency", "bitcoin", "economy", "federal reserve",
        "interest rates", "bear market", "bull market",
        "market crash", "yield curve", "consumer spending",
        "housing market", "mortgage rates", "credit card debt",
        "savings", "personal finance", "wealth", "passive income"
    ],
    "employment": [
        # Job search / seeker activity
        "job search", "job hunting", "looking for work", "job interview",
        "interview tips", "resume", "cover letter", "linkedin",
        # Hiring / optimism
        "hiring", "job openings", "recruiting", "talent acquisition",
        "new job", "job offer", "promotion", "salary negotiation",
        # Layoffs / fear
        "layoffs", "tech layoffs", "laid off", "downsizing",
        "unemployment", "job loss", "fired", "severance",
        # Career transition
        "career change", "career pivot", "switching careers", "career coach",
        # Remote / hybrid
        "remote work", "work from home", "hybrid work", "return to office",
        # Side hustle / gig
        "side hustle", "freelance", "gig economy", "passive income",
        # Workplace culture (gen-z themed)
        "quiet quitting", "burnout", "work life balance", "great resignation",
        # Senior / experienced
        "executive job search", "leadership role", "senior position", "c-suite"
    ],
    "mental_health": [
        "anxiety", "depression", "mental health", "therapy",
        "stress", "burnout", "meditation", "self care", "wellness",
        "mindfulness", "panic attack", "trauma", "grief",
        "loneliness", "addiction", "ptsd", "sleep"
    ],
    "political": [
        "election", "politics", "democracy", "congress",
        "president", "government", "policy",
        "supreme court", "senate", "campaign", "voter",
        "protest", "civil rights", "immigration", "tariffs"
    ],
    "tech": [
        "artificial intelligence", "AI", "machine learning",
        "chatgpt", "automation", "tech layoffs", "startup",
        "generative ai", "openai", "anthropic", "llm",
        "robotics", "self driving", "cybersecurity", "data privacy"
    ]
}


def init_db():
    """Initialize database tables for iTunes data"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # iTunes chart snapshots
    c.execute("""
        CREATE TABLE IF NOT EXISTS itunes_charts (
            date TEXT,
            country TEXT,
            genre_id INTEGER,
            genre_name TEXT,
            rank INTEGER,
            podcast_id TEXT,
            podcast_name TEXT,
            artist_name TEXT,
            feed_url TEXT,
            PRIMARY KEY (date, country, genre_id, rank)
        )
    """)

    # iTunes keyword search results
    c.execute("""
        CREATE TABLE IF NOT EXISTS itunes_keyword_counts (
            date TEXT,
            keyword TEXT,
            keyword_category TEXT,
            result_count INTEGER,
            PRIMARY KEY (date, keyword)
        )
    """)

    # Discovered podcasts (for RSS parsing later)
    c.execute("""
        CREATE TABLE IF NOT EXISTS discovered_podcasts (
            podcast_id TEXT PRIMARY KEY,
            name TEXT,
            artist TEXT,
            feed_url TEXT,
            genre_ids TEXT,
            first_seen TEXT,
            last_updated TEXT
        )
    """)

    conn.commit()
    return conn


def search_podcasts(query: str, limit: int = 200) -> Dict:
    """
    Search iTunes for podcasts matching a query.
    Returns result count and podcast details.
    No authentication required.
    """
    params = {
        "term": query,
        "entity": "podcast",
        "limit": limit,
        "media": "podcast"
    }

    resp = requests.get(ITUNES_SEARCH_URL, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def get_top_charts(country: str = "us", genre_id: int = None, limit: int = 100) -> List[Dict]:
    """
    Get top podcast charts from iTunes RSS feed.
    No authentication required.
    """
    # Build URL for RSS feed
    if genre_id:
        url = f"{ITUNES_RSS_URL}/{country}/podcasts/top-podcasts/all/{limit}/explicit.json"
    else:
        url = f"{ITUNES_RSS_URL}/{country}/podcasts/top-podcasts/all/{limit}/explicit.json"

    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        results = data.get("feed", {}).get("results", [])
        return results
    except Exception as e:
        print(f"Error fetching charts: {e}")
        return []


def get_genre_charts(country: str = "us", genre_id: int = 1321, limit: int = 100) -> List[Dict]:
    """
    Get top podcasts for a specific genre.
    Uses iTunes lookup with genre filtering.
    """
    # iTunes RSS generator for specific genres
    url = f"{ITUNES_RSS_URL}/{country}/podcasts/top-podcasts/{genre_id}/{limit}/explicit.json"

    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data.get("feed", {}).get("results", [])
    except Exception as e:
        print(f"Error fetching genre {genre_id} charts: {e}")
        return []


def lookup_podcast(podcast_id: str) -> Optional[Dict]:
    """
    Look up a podcast by iTunes ID to get feed URL and details.
    """
    params = {
        "id": podcast_id,
        "entity": "podcast"
    }

    try:
        resp = requests.get(ITUNES_LOOKUP_URL, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results", [])
        return results[0] if results else None
    except Exception as e:
        print(f"Error looking up podcast {podcast_id}: {e}")
        return None


def collect_keyword_counts(conn):
    """
    Search iTunes for each tracked keyword and store result counts.
    This gives us a daily snapshot of how much content exists for each topic.
    """
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    c = conn.cursor()

    print(f"Collecting keyword counts for {today}...")

    for category, keywords in TREND_KEYWORDS.items():
        print(f"\n  {category}:")
        for keyword in keywords:
            try:
                result = search_podcasts(keyword, limit=200)
            except Exception as e:
                # Skip the insert on API failure — leave any prior row for
                # (today, keyword) intact rather than overwriting it with 0,
                # which used to corrupt the time series.
                print(f"    {keyword}: SKIPPED (API error: {e})")
                time.sleep(0.3)
                continue

            count = result.get("resultCount", 0)
            c.execute("""
                INSERT OR REPLACE INTO itunes_keyword_counts
                (date, keyword, keyword_category, result_count)
                VALUES (?, ?, ?, ?)
            """, (today, keyword, category, count))

            print(f"    {keyword}: {count} results")
            time.sleep(0.3)  # Rate limiting

    conn.commit()
    print("\nKeyword collection complete!")


def collect_charts(conn, country: str = "us"):
    """
    Collect current top podcast charts overall and by genre.
    """
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    c = conn.cursor()

    print(f"Collecting charts for {today}...")

    # Get overall top charts
    print("\n  Overall Top 100:")
    top_podcasts = get_top_charts(country, limit=100)

    for rank, podcast in enumerate(top_podcasts, 1):
        podcast_id = podcast.get("id", "")

        c.execute("""
            INSERT OR REPLACE INTO itunes_charts
            (date, country, genre_id, genre_name, rank, podcast_id, podcast_name, artist_name, feed_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            today, country, 0, "All",
            rank, podcast_id,
            podcast.get("name", ""),
            podcast.get("artistName", ""),
            ""  # Feed URL requires separate lookup
        ))

        # Store in discovered podcasts
        c.execute("""
            INSERT OR IGNORE INTO discovered_podcasts
            (podcast_id, name, artist, feed_url, genre_ids, first_seen, last_updated)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            podcast_id,
            podcast.get("name", ""),
            podcast.get("artistName", ""),
            "",
            json.dumps(podcast.get("genres", [])),
            today, today
        ))

    print(f"    Stored {len(top_podcasts)} podcasts")

    # Get charts by genre
    for genre_id, genre_name in ITUNES_GENRES.items():
        print(f"\n  {genre_name} Top 50:")
        genre_podcasts = get_genre_charts(country, genre_id, limit=50)

        for rank, podcast in enumerate(genre_podcasts, 1):
            podcast_id = podcast.get("id", "")

            c.execute("""
                INSERT OR REPLACE INTO itunes_charts
                (date, country, genre_id, genre_name, rank, podcast_id, podcast_name, artist_name, feed_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                today, country, genre_id, genre_name,
                rank, podcast_id,
                podcast.get("name", ""),
                podcast.get("artistName", ""),
                ""
            ))

            # Store in discovered podcasts
            c.execute("""
                INSERT OR IGNORE INTO discovered_podcasts
                (podcast_id, name, artist, feed_url, genre_ids, first_seen, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                podcast_id,
                podcast.get("name", ""),
                podcast.get("artistName", ""),
                "",
                json.dumps(podcast.get("genres", [])),
                today, today
            ))

        print(f"    Stored {len(genre_podcasts)} podcasts")
        time.sleep(0.5)  # Rate limiting

    conn.commit()
    print("\nChart collection complete!")


def generate_keyword_report(conn) -> Dict:
    """Generate a report of current keyword trends."""
    c = conn.cursor()

    # Get latest date
    c.execute("SELECT MAX(date) FROM itunes_keyword_counts")
    latest_date = c.fetchone()[0]

    if not latest_date:
        return {"error": "No data available"}

    # Get 7-day ago date for comparison
    c.execute("""
        SELECT DISTINCT date FROM itunes_keyword_counts
        WHERE date < ? ORDER BY date DESC LIMIT 1
    """, (latest_date,))
    prev_row = c.fetchone()
    prev_date = prev_row[0] if prev_row else None

    report = {
        "date": latest_date,
        "previous_date": prev_date,
        "categories": {}
    }

    for category in TREND_KEYWORDS.keys():
        c.execute("""
            SELECT keyword, result_count
            FROM itunes_keyword_counts
            WHERE date = ? AND keyword_category = ?
            ORDER BY result_count DESC
        """, (latest_date, category))

        keywords = []
        for keyword, count in c.fetchall():
            entry = {"keyword": keyword, "count": count, "change": None}

            if prev_date:
                c.execute("""
                    SELECT result_count FROM itunes_keyword_counts
                    WHERE date = ? AND keyword = ?
                """, (prev_date, keyword))
                prev_row = c.fetchone()
                if prev_row and prev_row[0]:
                    prev_count = prev_row[0]
                    entry["change"] = round((count - prev_count) / prev_count * 100, 1)

            keywords.append(entry)

        report["categories"][category] = keywords

    return report


def print_keyword_summary():
    """Print a summary of keyword trends."""
    conn = sqlite3.connect(DB_PATH)
    report = generate_keyword_report(conn)
    conn.close()

    if "error" in report:
        print(report["error"])
        return

    print("=" * 70)
    print(f"ITUNES KEYWORD PULSE - {report['date']}")
    print("=" * 70)

    for category, keywords in report["categories"].items():
        print(f"\n{category.upper()}")
        print("-" * 40)

        for kw in keywords:
            change_str = ""
            if kw["change"] is not None:
                sign = "+" if kw["change"] >= 0 else ""
                change_str = f" ({sign}{kw['change']}%)"
            print(f"  {kw['keyword']:<30} {kw['count']:>6}{change_str}")


def print_chart_summary():
    """Print summary of current charts."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("SELECT MAX(date) FROM itunes_charts")
    latest_date = c.fetchone()[0]

    if not latest_date:
        print("No chart data available")
        return

    print("=" * 70)
    print(f"ITUNES CHART SUMMARY - {latest_date}")
    print("=" * 70)

    # Overall top 10
    print("\nOVERALL TOP 10")
    print("-" * 40)
    c.execute("""
        SELECT rank, podcast_name, artist_name
        FROM itunes_charts
        WHERE date = ? AND genre_id = 0
        ORDER BY rank LIMIT 10
    """, (latest_date,))

    for rank, name, artist in c.fetchall():
        print(f"  {rank:>2}. {name[:40]:<40}")

    # Top by genre
    for genre_id, genre_name in list(ITUNES_GENRES.items())[:5]:
        print(f"\n{genre_name.upper()} TOP 5")
        print("-" * 40)
        c.execute("""
            SELECT rank, podcast_name
            FROM itunes_charts
            WHERE date = ? AND genre_id = ?
            ORDER BY rank LIMIT 5
        """, (latest_date, genre_id))

        for rank, name in c.fetchall():
            print(f"  {rank:>2}. {name[:50]}")

    conn.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python itunes_collector.py keywords    - Collect keyword search counts")
        print("  python itunes_collector.py charts      - Collect chart rankings")
        print("  python itunes_collector.py all         - Collect everything")
        print("  python itunes_collector.py summary     - Print keyword summary")
        print("  python itunes_collector.py chart-summary - Print chart summary")
        sys.exit(1)

    command = sys.argv[1]

    if command == "keywords":
        conn = init_db()
        collect_keyword_counts(conn)
        conn.close()

    elif command == "charts":
        conn = init_db()
        collect_charts(conn)
        conn.close()

    elif command == "all":
        conn = init_db()
        collect_keyword_counts(conn)
        collect_charts(conn)
        conn.close()

    elif command == "summary":
        print_keyword_summary()

    elif command == "chart-summary":
        print_chart_summary()

    else:
        print(f"Unknown command: {command}")
