"""
Podcast Industry Insights API Data Collector
Collects category-level trend data from Apple Podcasts
"""
import requests
import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
import time

# Configuration
API_BASE = "https://api.podcastindustryinsights.com"
DB_PATH = Path(__file__).parent / "podcast_trends.db"

# Key categories to monitor for trend analysis
CATEGORIES = {
    # Business & Finance
    1321: "Business",
    1412: "Investing", 
    1446: "Entrepreneurship",
    1490: "Careers",
    
    # News & Politics
    1325: "News",
    1468: "Government",
    1527: "Politics",
    
    # Social & Wellbeing
    1511: "Mental Health",
    1512: "Self-Improvement",
    1513: "Relationships",
    1302: "Personal Journals",
    
    # Other interesting signals
    1310: "Education",
    1324: "Comedy",
    1309: "True Crime",
    1314: "Technology",
}


def init_db():
    """Initialize SQLite database with required tables"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Category daily stats
    c.execute("""
        CREATE TABLE IF NOT EXISTS category_daily (
            date TEXT,
            category_id INTEGER,
            category_name TEXT,
            total INTEGER,
            active INTEGER,
            inactive INTEGER,
            added INTEGER,
            removed INTEGER,
            reactivated INTEGER,
            PRIMARY KEY (date, category_id)
        )
    """)
    
    # Platform-level stats
    c.execute("""
        CREATE TABLE IF NOT EXISTS platform_daily (
            date TEXT PRIMARY KEY,
            total_podcasts INTEGER,
            active_podcasts INTEGER,
            inactive_podcasts INTEGER,
            total_episodes INTEGER
        )
    """)
    
    # Calculated metrics
    c.execute("""
        CREATE TABLE IF NOT EXISTS category_metrics (
            date TEXT,
            category_id INTEGER,
            category_name TEXT,
            growth_7d REAL,
            growth_30d REAL,
            velocity_7d REAL,
            zscore_added REAL,
            PRIMARY KEY (date, category_id)
        )
    """)
    
    conn.commit()
    return conn


def fetch_categories(api_key: str, parents_only: bool = False) -> dict:
    """Fetch current stats for all categories"""
    url = f"{API_BASE}/v1/applepodcasts/categories"
    params = {"parentsOnly": str(parents_only).lower()}
    headers = {"API-Key": api_key}
    
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    return resp.json()


def fetch_category_history(api_key: str, category_id: int, days: int = 90) -> list:
    """Fetch historical data for a single category"""
    url = f"{API_BASE}/v1/applepodcasts/categories/{category_id}"
    headers = {"API-Key": api_key}
    params = {"limit": days, "order": "desc"}
    
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    return resp.json().get("results", [])


def fetch_platform_overview(api_key: str) -> dict:
    """Fetch overall platform stats"""
    url = f"{API_BASE}/v1/applepodcasts"
    headers = {"API-Key": api_key}
    params = {"limit": 1}
    
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    return results[0] if results else {}


def store_category_data(conn, date: str, category_id: int, data: dict):
    """Store category data point"""
    c = conn.cursor()
    c.execute("""
        INSERT OR REPLACE INTO category_daily 
        (date, category_id, category_name, total, active, inactive, added, removed, reactivated)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        date,
        category_id,
        data.get("name", ""),
        data.get("total", 0),
        data.get("active", 0),
        data.get("inactive", 0),
        data.get("added", 0),
        data.get("removed", 0),
        data.get("reactivated", 0),
    ))
    conn.commit()


def calculate_metrics(conn, category_id: int, lookback_days: int = 90):
    """Calculate derived metrics for a category"""
    c = conn.cursor()
    
    # Get historical data
    c.execute("""
        SELECT date, total, added 
        FROM category_daily 
        WHERE category_id = ? 
        ORDER BY date DESC 
        LIMIT ?
    """, (category_id, lookback_days))
    
    rows = c.fetchall()
    if len(rows) < 7:
        return None
    
    # Calculate metrics
    latest = rows[0]
    total_7d_ago = rows[6][1] if len(rows) > 6 else rows[-1][1]
    total_30d_ago = rows[29][1] if len(rows) > 29 else rows[-1][1]
    
    growth_7d = (latest[1] - total_7d_ago) / total_7d_ago if total_7d_ago else 0
    growth_30d = (latest[1] - total_30d_ago) / total_30d_ago if total_30d_ago else 0
    
    # Velocity: average daily adds over last 7 days
    recent_adds = [r[2] for r in rows[:7]]
    velocity_7d = sum(recent_adds) / len(recent_adds) if recent_adds else 0
    
    # Z-score for adds (vs 30-day average)
    all_adds = [r[2] for r in rows[:30]]
    if len(all_adds) > 1:
        mean_adds = sum(all_adds) / len(all_adds)
        std_adds = (sum((x - mean_adds)**2 for x in all_adds) / len(all_adds)) ** 0.5
        zscore_added = (latest[2] - mean_adds) / std_adds if std_adds > 0 else 0
    else:
        zscore_added = 0
    
    return {
        "growth_7d": growth_7d,
        "growth_30d": growth_30d,
        "velocity_7d": velocity_7d,
        "zscore_added": zscore_added,
    }


def collect_daily_data(api_key: str):
    """Main collection routine - run daily"""
    conn = init_db()
    today = datetime.utcnow().strftime("%Y-%m-%d")
    
    print(f"Collecting data for {today}...")
    
    # Fetch all categories
    try:
        cat_data = fetch_categories(api_key)
        results = cat_data.get("results", {})
        
        for cat_id, cat_info in results.items():
            cat_id_int = int(cat_id)
            if cat_id_int in CATEGORIES:
                store_category_data(conn, today, cat_id_int, cat_info)
                print(f"  Stored: {cat_info.get('name', cat_id)}")
                time.sleep(0.5)  # Rate limiting
                
    except Exception as e:
        print(f"Error fetching categories: {e}")
    
    # Fetch platform overview
    try:
        platform = fetch_platform_overview(api_key)
        c = conn.cursor()
        c.execute("""
            INSERT OR REPLACE INTO platform_daily 
            (date, total_podcasts, active_podcasts, inactive_podcasts, total_episodes)
            VALUES (?, ?, ?, ?, ?)
        """, (
            today,
            platform.get("total", 0),
            platform.get("active", 0),
            platform.get("inactive", 0),
            platform.get("episodes", 0),
        ))
        conn.commit()
        print(f"  Platform: {platform.get('total', 0):,} total podcasts")
    except Exception as e:
        print(f"Error fetching platform data: {e}")
    
    conn.close()
    print("Done!")


def backfill_history(api_key: str, days: int = 90):
    """Backfill historical data for key categories"""
    conn = init_db()
    
    for cat_id, cat_name in CATEGORIES.items():
        print(f"Backfilling {cat_name}...")
        try:
            history = fetch_category_history(api_key, cat_id, days)
            for record in history:
                date = record.get("date", "")[:10]  # Extract date portion
                store_category_data(conn, date, cat_id, record)
            print(f"  Stored {len(history)} days")
            time.sleep(1)  # Rate limiting
        except Exception as e:
            print(f"  Error: {e}")
    
    conn.close()


def generate_report(output_path: str = None):
    """Generate current trend report"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Get latest date
    c.execute("SELECT MAX(date) FROM category_daily")
    latest_date = c.fetchone()[0]
    
    if not latest_date:
        print("No data available")
        return
    
    report = {
        "date": latest_date,
        "categories": []
    }
    
    for cat_id, cat_name in CATEGORIES.items():
        metrics = calculate_metrics(conn, cat_id)
        if metrics:
            report["categories"].append({
                "id": cat_id,
                "name": cat_name,
                **metrics
            })
    
    # Sort by absolute z-score (most unusual activity first)
    report["categories"].sort(key=lambda x: abs(x.get("zscore_added", 0)), reverse=True)
    
    conn.close()
    
    if output_path:
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"Report saved to {output_path}")
    
    return report


def print_trend_summary():
    """Print a quick summary of current trends"""
    report = generate_report()
    if not report:
        return
    
    print(f"\n{'='*60}")
    print(f"PODCAST CATEGORY TRENDS - {report['date']}")
    print(f"{'='*60}\n")
    
    print(f"{'Category':<20} {'7d Growth':>10} {'30d Growth':>10} {'Velocity':>10} {'Z-Score':>10}")
    print("-" * 60)
    
    for cat in report["categories"]:
        zscore = cat.get("zscore_added", 0)
        flag = "***" if abs(zscore) > 2 else "* " if abs(zscore) > 1 else "  "
        print(f"{cat['name']:<20} {cat['growth_7d']*100:>9.2f}% {cat['growth_30d']*100:>9.2f}% {cat['velocity_7d']:>10.1f} {zscore:>9.2f}{flag}")
    
    print("\n* = unusual activity (|z| > 1), *** = highly unusual (|z| > 2)")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python podcast_insights_collector.py <API_KEY> collect    - Collect today's data")
        print("  python podcast_insights_collector.py <API_KEY> backfill   - Backfill 90 days")
        print("  python podcast_insights_collector.py report               - Generate report")
        print("  python podcast_insights_collector.py summary              - Print trend summary")
        sys.exit(1)
    
    if sys.argv[1] == "report":
        generate_report("trend_report.json")
    elif sys.argv[1] == "summary":
        print_trend_summary()
    elif len(sys.argv) >= 3:
        api_key = sys.argv[1]
        command = sys.argv[2]
        
        if command == "collect":
            collect_daily_data(api_key)
        elif command == "backfill":
            backfill_history(api_key)
        else:
            print(f"Unknown command: {command}")
