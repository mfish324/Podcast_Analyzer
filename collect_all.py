"""
Master Collection Script
Runs all data collectors for the Podcast Trend Intelligence System
"""
import sys
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "podcast_trends.db"


def run_itunes_collection():
    """Run iTunes API collection (no auth required)."""
    print("\n" + "=" * 70)
    print("ITUNES COLLECTION (Free, No Auth)")
    print("=" * 70)

    from itunes_collector import init_db, collect_keyword_counts, collect_charts

    conn = init_db()
    collect_keyword_counts(conn)
    collect_charts(conn)
    conn.close()

    print("[OK] iTunes collection complete")


def run_job_market_derivation():
    """Derive today's job market indices from itunes_keyword_counts."""
    print("\n" + "=" * 70)
    print("JOB MARKET INDICES")
    print("=" * 70)

    from job_market_intelligence import init_job_market_db, derive_job_market_from_itunes

    conn = init_job_market_db()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    n = derive_job_market_from_itunes(conn, dates=[today])
    conn.close()

    print(f"[OK] Job market indices derived for {today} from itunes_keyword_counts ({n} date written)")


def run_podcastindex_collection():
    """Run Podcast Index API collection (requires free API key)."""
    print("\n" + "=" * 70)
    print("PODCAST INDEX COLLECTION (Requires API Key)")
    print("=" * 70)

    try:
        from podcastindex_collector import (
            PodcastIndexClient, init_db,
            collect_trending, collect_recent_feeds,
            collect_stats, collect_keyword_search
        )

        client = PodcastIndexClient()
        conn = init_db()

        collect_trending(client, conn)
        collect_recent_feeds(client, conn)
        collect_stats(client, conn)
        collect_keyword_search(client, conn)

        conn.close()
        print("[OK] Podcast Index collection complete")

    except ValueError as e:
        print(f"[SKIP] Podcast Index: {e}")
        print("       Set PODCAST_INDEX_API_KEY and PODCAST_INDEX_API_SECRET")
        print("       Get free keys at: https://api.podcastindex.org/")


def run_rss_parsing(max_feeds: int = 30):
    """Parse RSS feeds for episode-level data."""
    print("\n" + "=" * 70)
    print("RSS FEED PARSING")
    print("=" * 70)

    from rss_parser import (
        init_db, get_feed_urls_from_db,
        lookup_feed_urls_from_itunes, parse_multiple_feeds,
        aggregate_keywords_by_date
    )

    conn = init_db()

    # First, try to get feed URLs we already have
    feed_urls = get_feed_urls_from_db(conn, limit=100)

    # If we don't have many, look them up from iTunes
    if len(feed_urls) < 20:
        print("Looking up additional feed URLs from iTunes...")
        new_urls = lookup_feed_urls_from_itunes(conn, limit=50)
        feed_urls.extend(new_urls)

    if feed_urls:
        parse_multiple_feeds(feed_urls, conn, max_feeds=max_feeds)
        aggregate_keywords_by_date(conn)
        print("[OK] RSS parsing complete")
    else:
        print("[SKIP] No feed URLs available yet. Run iTunes collection first.")

    conn.close()


def generate_reports():
    """Generate analysis reports."""
    print("\n" + "=" * 70)
    print("GENERATING REPORTS")
    print("=" * 70)

    from trend_analyzer import generate_daily_report, save_report

    report = generate_daily_report()
    save_report(report)
    print("[OK] Reports generated")


def print_summary():
    """Print a quick summary of collected data."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    print("\n" + "=" * 70)
    print("DATA SUMMARY")
    print("=" * 70)

    # iTunes keyword counts
    c.execute("SELECT COUNT(*) FROM itunes_keyword_counts WHERE date = (SELECT MAX(date) FROM itunes_keyword_counts)")
    itunes_keywords = c.fetchone()[0]

    def safe_count(query):
        try:
            c.execute(query)
            return c.fetchone()[0]
        except sqlite3.OperationalError:
            return 0

    # iTunes charts
    itunes_charts = safe_count("SELECT COUNT(*) FROM itunes_charts WHERE date = (SELECT MAX(date) FROM itunes_charts)")

    # Podcast Index trending (table may not exist if Podcast Index never set up)
    pi_trending = safe_count("SELECT COUNT(*) FROM podcastindex_trending WHERE date = (SELECT MAX(date) FROM podcastindex_trending)")

    # RSS episodes
    rss_episodes = safe_count("SELECT COUNT(*) FROM rss_episodes")

    # RSS keyword aggregations
    rss_dates = safe_count("SELECT COUNT(DISTINCT date) FROM rss_keyword_daily")

    print(f"\n  iTunes Keywords Today:     {itunes_keywords}")
    print(f"  iTunes Chart Entries:      {itunes_charts}")
    print(f"  Podcast Index Trending:    {pi_trending}")
    print(f"  RSS Episodes Stored:       {rss_episodes}")
    print(f"  RSS Keyword Date Points:   {rss_dates}")

    conn.close()


def main():
    print("=" * 70)
    print("PODCAST TREND INTELLIGENCE - DATA COLLECTION")
    print(f"Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print("=" * 70)

    # Parse command line args
    skip_rss = "--skip-rss" in sys.argv
    skip_reports = "--skip-reports" in sys.argv
    itunes_only = "--itunes-only" in sys.argv

    # Always run iTunes (free, no auth)
    run_itunes_collection()

    # Derive today's job market indices from the iTunes counts just collected
    run_job_market_derivation()

    # Run Podcast Index if not iTunes-only
    if not itunes_only:
        run_podcastindex_collection()

    # Run RSS parsing unless skipped
    if not skip_rss and not itunes_only:
        run_rss_parsing(max_feeds=30)

    # Generate reports unless skipped
    if not skip_reports:
        generate_reports()

    # Print summary
    print_summary()

    print("\n" + "=" * 70)
    print("COLLECTION COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv:
        print("Usage: python collect_all.py [options]")
        print("")
        print("Options:")
        print("  --itunes-only    Only run iTunes collection (free, no auth)")
        print("  --skip-rss       Skip RSS feed parsing")
        print("  --skip-reports   Skip report generation")
        print("  --help, -h       Show this help message")
        print("")
        print("Environment variables:")
        print("  PODCAST_INDEX_API_KEY     - Podcast Index API key (optional)")
        print("  PODCAST_INDEX_API_SECRET  - Podcast Index API secret (optional)")
        sys.exit(0)

    main()
