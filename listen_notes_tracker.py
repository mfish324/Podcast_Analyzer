"""
Listen Notes API Keyword Tracker
Tracks keyword frequency in podcast episodes for trend analysis
"""
import requests
import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
import time
from typing import List, Dict, Optional

# Configuration
API_BASE = "https://listen-api.listennotes.com/api/v2"
TEST_API_BASE = "https://listen-api-test.listennotes.com/api/v2"  # For testing without API key
DB_PATH = Path(__file__).parent / "podcast_trends.db"

# Keywords to track by domain
KEYWORD_SETS = {
    "financial_fear": [
        "recession", "depression", "market crash", "bear market",
        "inflation", "stagflation", "bankruptcy", "foreclosure",
        "layoffs", "downsizing", "unemployment"
    ],
    "financial_greed": [
        "bull market", "all time high", "to the moon", "diamond hands",
        "meme stock", "YOLO investing", "get rich", "millionaire"
    ],
    "crypto_sentiment": [
        "bitcoin", "ethereum", "crypto winter", "blockchain",
        "NFT", "web3", "defi", "cryptocurrency"
    ],
    "employment_anxiety": [
        "job search", "career change", "laid off", "unemployment",
        "quiet quitting", "burnout", "work life balance",
        "side hustle", "gig economy", "freelance"
    ],
    "employment_optimism": [
        "hiring", "job offer", "promotion", "raise",
        "talent war", "great resignation", "dream job"
    ],
    "mental_health": [
        "anxiety", "depression", "therapy", "mental health",
        "stress", "burnout", "meditation", "self care"
    ],
    "political_engagement": [
        "election", "democracy", "voting", "congress",
        "president", "legislation", "protest", "activism"
    ],
    "economic_policy": [
        "federal reserve", "interest rates", "stimulus",
        "fiscal policy", "monetary policy", "quantitative easing"
    ]
}


def init_db():
    """Initialize database tables for keyword tracking"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Keyword search results
    c.execute("""
        CREATE TABLE IF NOT EXISTS keyword_daily (
            date TEXT,
            keyword TEXT,
            keyword_set TEXT,
            episode_count INTEGER,
            podcast_count INTEGER,
            PRIMARY KEY (date, keyword)
        )
    """)
    
    # Trending searches
    c.execute("""
        CREATE TABLE IF NOT EXISTS trending_searches (
            date TEXT,
            rank INTEGER,
            term TEXT,
            PRIMARY KEY (date, rank)
        )
    """)
    
    # Keyword metrics
    c.execute("""
        CREATE TABLE IF NOT EXISTS keyword_metrics (
            date TEXT,
            keyword_set TEXT,
            total_episodes INTEGER,
            avg_episode_count REAL,
            zscore REAL,
            trend_direction TEXT,
            PRIMARY KEY (date, keyword_set)
        )
    """)
    
    conn.commit()
    return conn


def search_keyword(api_key: str, keyword: str, days_back: int = 7) -> Dict:
    """Search for episodes containing a keyword in recent days"""
    url = f"{API_BASE}/search"
    headers = {"X-ListenAPI-Key": api_key}
    
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days_back)
    
    params = {
        "q": keyword,
        "type": "episode",
        "sort_by_date": 1,  # Sort by date
        "published_after": int(start_date.timestamp() * 1000),
        "published_before": int(end_date.timestamp() * 1000),
    }
    
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    return resp.json()


def get_trending_searches(api_key: str) -> List[str]:
    """Get current trending search terms"""
    url = f"{API_BASE}/trending_searches"
    headers = {"X-ListenAPI-Key": api_key}
    
    resp = requests.get(url, headers=headers)
    resp.raise_for_status()
    data = resp.json()
    return data.get("terms", [])


def get_typeahead_suggestions(api_key: str, query: str) -> Dict:
    """Get search suggestions for a query"""
    url = f"{API_BASE}/typeahead"
    headers = {"X-ListenAPI-Key": api_key}
    params = {
        "q": query,
        "show_podcasts": 1,
        "show_genres": 1,
    }
    
    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    return resp.json()


def collect_keyword_data(api_key: str, days_back: int = 7):
    """Collect episode counts for all tracked keywords"""
    conn = init_db()
    today = datetime.utcnow().strftime("%Y-%m-%d")
    
    print(f"Collecting keyword data for {today} (looking back {days_back} days)...")
    
    for keyword_set, keywords in KEYWORD_SETS.items():
        print(f"\n  {keyword_set}:")
        
        for keyword in keywords:
            try:
                result = search_keyword(api_key, keyword, days_back)
                episode_count = result.get("total", 0)
                
                # Count unique podcasts (requires parsing results)
                results = result.get("results", [])
                podcast_ids = set(r.get("podcast", {}).get("id") for r in results)
                podcast_count = len(podcast_ids)
                
                c = conn.cursor()
                c.execute("""
                    INSERT OR REPLACE INTO keyword_daily 
                    (date, keyword, keyword_set, episode_count, podcast_count)
                    VALUES (?, ?, ?, ?, ?)
                """, (today, keyword, keyword_set, episode_count, podcast_count))
                conn.commit()
                
                print(f"    {keyword}: {episode_count} episodes")
                time.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                print(f"    {keyword}: Error - {e}")
    
    conn.close()
    print("\nDone!")


def collect_trending_searches(api_key: str):
    """Collect current trending search terms"""
    conn = init_db()
    today = datetime.utcnow().strftime("%Y-%m-%d")
    
    print(f"Collecting trending searches for {today}...")
    
    try:
        terms = get_trending_searches(api_key)
        c = conn.cursor()
        
        for rank, term in enumerate(terms, 1):
            c.execute("""
                INSERT OR REPLACE INTO trending_searches 
                (date, rank, term)
                VALUES (?, ?, ?)
            """, (today, rank, term))
        
        conn.commit()
        print(f"  Stored {len(terms)} trending terms")
        
        for rank, term in enumerate(terms, 1):
            print(f"    {rank}. {term}")
            
    except Exception as e:
        print(f"Error: {e}")
    
    conn.close()


def calculate_keyword_set_metrics(conn, keyword_set: str, lookback_days: int = 30) -> Optional[Dict]:
    """Calculate aggregate metrics for a keyword set"""
    c = conn.cursor()
    
    # Get historical data for this keyword set
    c.execute("""
        SELECT date, SUM(episode_count) as total
        FROM keyword_daily 
        WHERE keyword_set = ?
        GROUP BY date
        ORDER BY date DESC
        LIMIT ?
    """, (keyword_set, lookback_days))
    
    rows = c.fetchall()
    if len(rows) < 7:
        return None
    
    values = [r[1] for r in rows]
    latest = values[0]
    
    # Calculate z-score
    mean_val = sum(values) / len(values)
    std_val = (sum((x - mean_val)**2 for x in values) / len(values)) ** 0.5
    zscore = (latest - mean_val) / std_val if std_val > 0 else 0
    
    # Determine trend direction
    avg_recent = sum(values[:7]) / 7 if len(values) >= 7 else latest
    avg_older = sum(values[7:14]) / 7 if len(values) >= 14 else mean_val
    
    if avg_recent > avg_older * 1.1:
        trend = "UP"
    elif avg_recent < avg_older * 0.9:
        trend = "DOWN"
    else:
        trend = "FLAT"
    
    return {
        "total_episodes": latest,
        "avg_episode_count": mean_val,
        "zscore": zscore,
        "trend_direction": trend
    }


def generate_keyword_report():
    """Generate a report of keyword trends"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Get latest date
    c.execute("SELECT MAX(date) FROM keyword_daily")
    latest_date = c.fetchone()[0]
    
    if not latest_date:
        print("No keyword data available")
        return None
    
    report = {
        "date": latest_date,
        "keyword_sets": [],
        "trending_searches": []
    }
    
    # Keyword set metrics
    for keyword_set in KEYWORD_SETS.keys():
        metrics = calculate_keyword_set_metrics(conn, keyword_set)
        if metrics:
            report["keyword_sets"].append({
                "name": keyword_set,
                **metrics
            })
    
    # Get today's trending searches
    c.execute("""
        SELECT term FROM trending_searches 
        WHERE date = ? 
        ORDER BY rank
    """, (latest_date,))
    report["trending_searches"] = [r[0] for r in c.fetchall()]
    
    conn.close()
    return report


def print_keyword_summary():
    """Print summary of keyword trends"""
    report = generate_keyword_report()
    if not report:
        return
    
    print(f"\n{'='*70}")
    print(f"PODCAST KEYWORD TRENDS - {report['date']}")
    print(f"{'='*70}\n")
    
    print("KEYWORD SET ANALYSIS:")
    print(f"{'Keyword Set':<25} {'Episodes':>10} {'Avg':>10} {'Z-Score':>10} {'Trend':>8}")
    print("-" * 70)
    
    # Sort by z-score
    sorted_sets = sorted(report["keyword_sets"], 
                        key=lambda x: abs(x.get("zscore", 0)), 
                        reverse=True)
    
    for ks in sorted_sets:
        zscore = ks.get("zscore", 0)
        flag = "!!!" if abs(zscore) > 2 else "! " if abs(zscore) > 1 else "  "
        trend_emoji = "📈" if ks["trend_direction"] == "UP" else "📉" if ks["trend_direction"] == "DOWN" else "➡️"
        
        print(f"{ks['name']:<25} {ks['total_episodes']:>10,} {ks['avg_episode_count']:>10,.0f} {zscore:>10.2f}{flag} {trend_emoji}")
    
    print("\n! = elevated activity, !!! = highly elevated")
    
    if report["trending_searches"]:
        print(f"\nTRENDING SEARCHES TODAY:")
        for i, term in enumerate(report["trending_searches"], 1):
            print(f"  {i}. {term}")


def compare_to_market_events():
    """
    Placeholder for correlating podcast signals with market data.
    Could be extended to pull SPY, VIX, sector ETFs, etc.
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Example: Get financial_fear metrics over time
    c.execute("""
        SELECT date, SUM(episode_count) as total
        FROM keyword_daily 
        WHERE keyword_set = 'financial_fear'
        GROUP BY date
        ORDER BY date DESC
        LIMIT 30
    """)
    
    fear_data = c.fetchall()
    
    print("\nFINANCIAL FEAR INDEX (Last 30 days):")
    print("-" * 40)
    for date, total in fear_data[:10]:  # Show last 10 days
        bar = "█" * int(total / 100) if total else ""
        print(f"{date}: {total:>6} {bar}")
    
    conn.close()


# Test mode functions (no API key needed)
def test_api_connection():
    """Test API connection using mock server"""
    url = f"{TEST_API_BASE}/search"
    params = {"q": "startup", "type": "episode"}
    
    try:
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        print("[OK] API connection successful (test mode)")
        print(f"  Sample result count: {data.get('total', 0)}")
        return True
    except Exception as e:
        print(f"[FAIL] API connection failed: {e}")
        return False


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python listen_notes_tracker.py test                    - Test API connection")
        print("  python listen_notes_tracker.py <API_KEY> keywords      - Collect keyword data")
        print("  python listen_notes_tracker.py <API_KEY> trending      - Collect trending searches")
        print("  python listen_notes_tracker.py <API_KEY> all           - Collect all data")
        print("  python listen_notes_tracker.py summary                 - Print keyword summary")
        print("  python listen_notes_tracker.py fear                    - Show fear index")
        sys.exit(1)
    
    if sys.argv[1] == "test":
        test_api_connection()
    elif sys.argv[1] == "summary":
        print_keyword_summary()
    elif sys.argv[1] == "fear":
        compare_to_market_events()
    elif len(sys.argv) >= 3:
        api_key = sys.argv[1]
        command = sys.argv[2]
        
        if command == "keywords":
            collect_keyword_data(api_key)
        elif command == "trending":
            collect_trending_searches(api_key)
        elif command == "all":
            collect_keyword_data(api_key)
            collect_trending_searches(api_key)
        else:
            print(f"Unknown command: {command}")
