"""
Job Market Intelligence Module
Extracts employment and labor market signals from podcast data
Designed to inform job board strategy (RJRP, GamedJobs)
"""
import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Optional
import requests

DB_PATH = Path(__file__).parent / "podcast_trends.db"

# Employment-specific keyword tracking
EMPLOYMENT_KEYWORDS = {
    "job_search_activity": [
        "job search", "job hunting", "looking for work", "job interview",
        "resume tips", "linkedin", "job application", "cover letter"
    ],
    "layoff_signals": [
        "laid off", "layoffs", "downsizing", "restructuring", 
        "severance", "unemployment benefits", "job loss"
    ],
    "hiring_signals": [
        "hiring", "job openings", "talent acquisition", "recruiting",
        "job offer", "we're hiring", "new job"
    ],
    "career_transition": [
        "career change", "career pivot", "switching careers", 
        "career transition", "new career", "career coach"
    ],
    "remote_work": [
        "remote work", "work from home", "hybrid work", "remote job",
        "digital nomad", "remote first", "return to office"
    ],
    "side_hustle": [
        "side hustle", "freelance", "gig economy", "passive income",
        "multiple income streams", "side business", "hustle culture"
    ],
    "gen_z_employment": [
        "gen z workplace", "first job", "entry level", "internship",
        "college graduate", "new grad", "starting career"
    ],
    "experienced_professional": [
        "executive job search", "senior position", "leadership role",
        "c-suite", "director level", "management position", "10 years experience"
    ],
    "industry_specific": {
        "tech": ["tech layoffs", "software developer job", "coding bootcamp", "tech hiring"],
        "healthcare": ["nursing jobs", "healthcare hiring", "medical career"],
        "finance": ["finance jobs", "banking career", "fintech hiring"],
        "retail": ["retail jobs", "store manager", "retail hiring"]
    }
}

# Ghost job detection keywords (for RJRP specifically)
GHOST_JOB_INDICATORS = [
    "ghost job", "fake job posting", "job scam", "never heard back",
    "applied to hundreds", "job posting but not hiring", "posting for months",
    "no response from recruiter", "application black hole"
]

# Mapping from iTunes Search keywords (table: itunes_keyword_counts) to the
# job-market categories used by calculate_composite_indices(). Used by
# derive_job_market_from_itunes() so the dashboard works without Listen Notes.
# Each iTunes keyword belongs to exactly one category to avoid double-counting.
# Categories without strong direct iTunes matches use the closest available
# proxy and are documented inline.
ITUNES_EMPLOYMENT_KEYWORDS = {
    "job_search_activity":     ["job search", "job hunting", "looking for work",
                                "job interview", "interview tips", "resume",
                                "cover letter", "linkedin"],
    "layoff_signals":          ["layoffs", "tech layoffs", "laid off",
                                "downsizing", "job loss", "fired", "severance"],
    "hiring_signals":          ["hiring", "job openings", "recruiting",
                                "talent acquisition", "new job", "job offer",
                                "promotion", "salary negotiation"],
    "career_transition":       ["career change", "career pivot",
                                "switching careers", "career coach"],
    "remote_work":             ["remote work", "work from home",
                                "hybrid work", "return to office"],
    "side_hustle":             ["side hustle", "freelance", "gig economy",
                                "passive income"],
    "gen_z_employment":        ["quiet quitting", "burnout",
                                "work life balance", "great resignation"],
    "experienced_professional": ["executive job search", "leadership role",
                                 "senior position", "c-suite"],
    "ghost_job_frustration":   ["unemployment"],
}

@dataclass
class JobMarketSignal:
    """Employment-specific trend signal"""
    category: str
    indicator: str
    current_value: float
    trend: str  # INCREASING, DECREASING, STABLE
    change_pct: float
    zscore: float
    interpretation: str
    actionable_insight: str
    relevance_rjrp: str  # How this affects RJRP strategy
    relevance_gamedjobs: str  # How this affects GamedJobs strategy


def init_job_market_db():
    """Initialize job market specific tables"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Job market keyword tracking
    c.execute("""
        CREATE TABLE IF NOT EXISTS job_market_keywords (
            date TEXT,
            keyword TEXT,
            category TEXT,
            episode_count INTEGER,
            week_avg REAL,
            month_avg REAL,
            zscore REAL,
            PRIMARY KEY (date, keyword)
        )
    """)
    
    # Job market composite indices
    c.execute("""
        CREATE TABLE IF NOT EXISTS job_market_indices (
            date TEXT PRIMARY KEY,
            job_seeker_activity_index REAL,
            layoff_fear_index REAL,
            hiring_optimism_index REAL,
            remote_work_interest REAL,
            career_change_index REAL,
            ghost_job_frustration REAL,
            gen_z_job_sentiment REAL,
            experienced_job_sentiment REAL
        )
    """)
    
    # Industry-specific signals
    c.execute("""
        CREATE TABLE IF NOT EXISTS industry_job_signals (
            date TEXT,
            industry TEXT,
            signal_strength REAL,
            trend TEXT,
            PRIMARY KEY (date, industry)
        )
    """)
    
    conn.commit()
    return conn


def search_listen_notes(api_key: str, keyword: str, days_back: int = 7) -> int:
    """Search Listen Notes for episode count matching keyword"""
    url = "https://listen-api.listennotes.com/api/v2/search"
    headers = {"X-ListenAPI-Key": api_key}
    
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days_back)
    
    params = {
        "q": keyword,
        "type": "episode",
        "sort_by_date": 1,
        "published_after": int(start_date.timestamp() * 1000),
        "published_before": int(end_date.timestamp() * 1000),
    }
    
    try:
        resp = requests.get(url, headers=headers, params=params)
        resp.raise_for_status()
        return resp.json().get("total", 0)
    except Exception as e:
        print(f"Error searching '{keyword}': {e}")
        return 0


def collect_job_market_data(api_key: str, days_back: int = 7):
    """Collect all job market related keyword data"""
    conn = init_job_market_db()
    today = datetime.utcnow().strftime("%Y-%m-%d")
    c = conn.cursor()
    
    print(f"Collecting job market data for {today}...")
    
    # Collect main categories
    for category, keywords in EMPLOYMENT_KEYWORDS.items():
        if isinstance(keywords, dict):  # Industry-specific nested dict
            for industry, industry_keywords in keywords.items():
                for keyword in industry_keywords:
                    count = search_listen_notes(api_key, keyword, days_back)
                    c.execute("""
                        INSERT OR REPLACE INTO job_market_keywords 
                        (date, keyword, category, episode_count, week_avg, month_avg, zscore)
                        VALUES (?, ?, ?, ?, NULL, NULL, NULL)
                    """, (today, keyword, f"industry_{industry}", count))
                    print(f"  {keyword}: {count}")
        else:
            for keyword in keywords:
                count = search_listen_notes(api_key, keyword, days_back)
                c.execute("""
                    INSERT OR REPLACE INTO job_market_keywords 
                    (date, keyword, category, episode_count, week_avg, month_avg, zscore)
                    VALUES (?, ?, ?, ?, NULL, NULL, NULL)
                """, (today, keyword, category, count))
                print(f"  {keyword}: {count}")
    
    # Collect ghost job frustration data (specifically for RJRP)
    print("\n  Ghost job indicators:")
    for keyword in GHOST_JOB_INDICATORS:
        count = search_listen_notes(api_key, keyword, days_back)
        c.execute("""
            INSERT OR REPLACE INTO job_market_keywords 
            (date, keyword, category, episode_count, week_avg, month_avg, zscore)
            VALUES (?, ?, ?, ?, NULL, NULL, NULL)
        """, (today, keyword, "ghost_job_frustration", count))
        print(f"  {keyword}: {count}")
    
    conn.commit()
    
    # Calculate composite indices
    calculate_composite_indices(conn, today)
    
    conn.close()
    print("Done!")


def derive_job_market_from_itunes(conn, dates=None):
    """Populate job_market_keywords + job_market_indices from itunes_keyword_counts.

    Listen Notes is paid; iTunes Search is free and already collected daily by
    itunes_collector. This pulls counts straight from itunes_keyword_counts,
    aggregates them into the categories used by calculate_composite_indices,
    and writes one set of rows per date.

    Args:
        conn: sqlite3 connection to podcast_trends.db.
        dates: Optional iterable of YYYY-MM-DD strings. If None, runs for every
               date present in itunes_keyword_counts (full backfill).
    """
    c = conn.cursor()

    if dates is None:
        c.execute("SELECT DISTINCT date FROM itunes_keyword_counts ORDER BY date")
        dates = [r[0] for r in c.fetchall()]

    # Build a per-keyword history of *non-zero* iTunes reads so we can
    # forward-fill on partial-failure days. Without this, a single missing
    # keyword (API hiccup) collapses its category index to whatever the
    # other keywords summed to and makes the chart look like a cliff.
    all_kws = {kw for kws in ITUNES_EMPLOYMENT_KEYWORDS.values() for kw in kws}
    history = {}
    for kw in all_kws:
        c.execute("""
            SELECT date, result_count FROM itunes_keyword_counts
            WHERE keyword = ? AND result_count > 0
            ORDER BY date
        """, (kw,))
        history[kw] = dict(c.fetchall())

    def lookup(keyword, date):
        v = history[keyword].get(date)
        if v:
            return v
        prior = [d for d in history[keyword] if d < date]
        return history[keyword][max(prior)] if prior else 0

    written = 0
    for date in dates:
        for category, keywords in ITUNES_EMPLOYMENT_KEYWORDS.items():
            for keyword in keywords:
                count = lookup(keyword, date)
                c.execute("""
                    INSERT OR REPLACE INTO job_market_keywords
                    (date, keyword, category, episode_count, week_avg, month_avg, zscore)
                    VALUES (?, ?, ?, ?, NULL, NULL, NULL)
                """, (date, keyword, category, count))
        calculate_composite_indices(conn, date)
        written += 1

    conn.commit()
    return written


def calculate_composite_indices(conn, date: str):
    """Calculate composite job market indices"""
    c = conn.cursor()
    
    indices = {}
    
    # Job Seeker Activity Index (higher = more people actively searching)
    c.execute("""
        SELECT SUM(episode_count) FROM job_market_keywords
        WHERE date = ? AND category = 'job_search_activity'
    """, (date,))
    indices["job_seeker_activity_index"] = c.fetchone()[0] or 0
    
    # Layoff Fear Index
    c.execute("""
        SELECT SUM(episode_count) FROM job_market_keywords
        WHERE date = ? AND category = 'layoff_signals'
    """, (date,))
    indices["layoff_fear_index"] = c.fetchone()[0] or 0
    
    # Hiring Optimism Index
    c.execute("""
        SELECT SUM(episode_count) FROM job_market_keywords
        WHERE date = ? AND category = 'hiring_signals'
    """, (date,))
    indices["hiring_optimism_index"] = c.fetchone()[0] or 0
    
    # Remote Work Interest
    c.execute("""
        SELECT SUM(episode_count) FROM job_market_keywords
        WHERE date = ? AND category = 'remote_work'
    """, (date,))
    indices["remote_work_interest"] = c.fetchone()[0] or 0
    
    # Career Change Index
    c.execute("""
        SELECT SUM(episode_count) FROM job_market_keywords
        WHERE date = ? AND category = 'career_transition'
    """, (date,))
    indices["career_change_index"] = c.fetchone()[0] or 0
    
    # Ghost Job Frustration (key metric for RJRP!)
    c.execute("""
        SELECT SUM(episode_count) FROM job_market_keywords
        WHERE date = ? AND category = 'ghost_job_frustration'
    """, (date,))
    indices["ghost_job_frustration"] = c.fetchone()[0] or 0
    
    # Gen Z Job Sentiment
    c.execute("""
        SELECT SUM(episode_count) FROM job_market_keywords
        WHERE date = ? AND category = 'gen_z_employment'
    """, (date,))
    indices["gen_z_job_sentiment"] = c.fetchone()[0] or 0
    
    # Experienced Professional Sentiment
    c.execute("""
        SELECT SUM(episode_count) FROM job_market_keywords
        WHERE date = ? AND category = 'experienced_professional'
    """, (date,))
    indices["experienced_job_sentiment"] = c.fetchone()[0] or 0
    
    # Store indices
    c.execute("""
        INSERT OR REPLACE INTO job_market_indices 
        (date, job_seeker_activity_index, layoff_fear_index, hiring_optimism_index,
         remote_work_interest, career_change_index, ghost_job_frustration,
         gen_z_job_sentiment, experienced_job_sentiment)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        date,
        indices["job_seeker_activity_index"],
        indices["layoff_fear_index"],
        indices["hiring_optimism_index"],
        indices["remote_work_interest"],
        indices["career_change_index"],
        indices["ghost_job_frustration"],
        indices["gen_z_job_sentiment"],
        indices["experienced_job_sentiment"]
    ))
    
    conn.commit()
    return indices


def generate_job_market_report() -> Dict:
    """Generate comprehensive job market intelligence report"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Get latest indices
    c.execute("""
        SELECT * FROM job_market_indices
        ORDER BY date DESC LIMIT 1
    """)
    row = c.fetchone()
    
    if not row:
        return {"error": "No data available"}
    
    columns = [desc[0] for desc in c.description]
    latest = dict(zip(columns, row))
    
    # Get 7-day and 30-day comparisons
    c.execute("""
        SELECT * FROM job_market_indices
        WHERE date = date(?, '-7 days')
    """, (latest['date'],))
    week_ago = c.fetchone()
    week_ago = dict(zip(columns, week_ago)) if week_ago else None
    
    c.execute("""
        SELECT * FROM job_market_indices
        WHERE date = date(?, '-30 days')
    """, (latest['date'],))
    month_ago = c.fetchone()
    month_ago = dict(zip(columns, month_ago)) if month_ago else None
    
    # Build report
    report = {
        "date": latest['date'],
        "generated_at": datetime.utcnow().isoformat(),
        "indices": {},
        "signals": [],
        "rjrp_insights": [],
        "gamedjobs_insights": []
    }
    
    # Process each index
    index_names = [
        'job_seeker_activity_index', 'layoff_fear_index', 'hiring_optimism_index',
        'remote_work_interest', 'career_change_index', 'ghost_job_frustration',
        'gen_z_job_sentiment', 'experienced_job_sentiment'
    ]
    
    for idx_name in index_names:
        current = latest.get(idx_name, 0)
        week_change = ((current - week_ago[idx_name]) / week_ago[idx_name] * 100) if week_ago and week_ago.get(idx_name) else 0
        month_change = ((current - month_ago[idx_name]) / month_ago[idx_name] * 100) if month_ago and month_ago.get(idx_name) else 0
        
        report["indices"][idx_name] = {
            "current": current,
            "week_change_pct": round(week_change, 1),
            "month_change_pct": round(month_change, 1),
            "trend": "UP" if week_change > 10 else "DOWN" if week_change < -10 else "STABLE"
        }
    
    # Generate actionable insights
    
    # RJRP-specific insights
    ghost_trend = report["indices"]["ghost_job_frustration"]["trend"]
    if ghost_trend == "UP":
        report["rjrp_insights"].append({
            "priority": "HIGH",
            "insight": "Ghost job frustration rising - prime time for RJRP marketing",
            "action": "Emphasize 'verified active jobs' messaging in ads and content",
            "metric": f"Ghost job frustration up {report['indices']['ghost_job_frustration']['week_change_pct']}% WoW"
        })
    
    exp_trend = report["indices"]["experienced_job_sentiment"]["trend"]
    if exp_trend == "UP":
        report["rjrp_insights"].append({
            "priority": "MEDIUM",
            "insight": "Experienced professional job activity increasing",
            "action": "Double down on experienced professional targeting in outreach",
            "metric": f"Experienced job content up {report['indices']['experienced_job_sentiment']['week_change_pct']}% WoW"
        })
    
    # GamedJobs-specific insights
    genz_trend = report["indices"]["gen_z_job_sentiment"]["trend"]
    if genz_trend == "UP":
        report["gamedjobs_insights"].append({
            "priority": "HIGH",
            "insight": "Gen Z job search activity increasing",
            "action": "Push gamification features and early career content",
            "metric": f"Gen Z job content up {report['indices']['gen_z_job_sentiment']['week_change_pct']}% WoW"
        })
    
    side_hustle = report["indices"].get("career_change_index", {})
    if side_hustle.get("trend") == "UP":
        report["gamedjobs_insights"].append({
            "priority": "MEDIUM",
            "insight": "Career change content surging - people exploring options",
            "action": "Feature 'career pivot' job categories and skills-based matching",
            "metric": f"Career change content up {side_hustle.get('week_change_pct', 0)}% WoW"
        })
    
    # Market-wide signals
    layoff_trend = report["indices"]["layoff_fear_index"]["trend"]
    hiring_trend = report["indices"]["hiring_optimism_index"]["trend"]
    
    if layoff_trend == "UP" and hiring_trend == "DOWN":
        report["signals"].append({
            "type": "MARKET_WARNING",
            "message": "Layoff fear rising while hiring optimism declining - labor market softening",
            "implication": "Expect increased job seeker traffic, may need to filter for quality"
        })
    elif layoff_trend == "DOWN" and hiring_trend == "UP":
        report["signals"].append({
            "type": "MARKET_POSITIVE",
            "message": "Hiring optimism rising, layoff fears declining - labor market strengthening",
            "implication": "Competition for candidates may increase, emphasize employer value props"
        })
    
    conn.close()
    return report


def format_job_market_report(report: Dict) -> str:
    """Format job market report as readable text"""
    lines = []
    lines.append("=" * 70)
    lines.append(f"JOB MARKET INTELLIGENCE REPORT - {report['date']}")
    lines.append("=" * 70)
    lines.append("")
    
    # Indices Summary
    lines.append("KEY INDICES")
    lines.append("-" * 40)

    for idx_name, data in report.get("indices", {}).items():
        trend_emoji = "[UP]" if data['trend'] == "UP" else "[DOWN]" if data['trend'] == "DOWN" else "[--]"
        display_name = idx_name.replace("_", " ").title()
        lines.append(f"{trend_emoji} {display_name}")
        lines.append(f"   Current: {data['current']:,} | Week: {data['week_change_pct']:+.1f}% | Month: {data['month_change_pct']:+.1f}%")
    
    lines.append("")
    
    # Market Signals
    if report.get("signals"):
        lines.append("MARKET SIGNALS")
        lines.append("-" * 40)
        for signal in report["signals"]:
            lines.append(f"[{signal['type']}] {signal['message']}")
            lines.append(f"   -> {signal['implication']}")
        lines.append("")
    
    # RJRP Insights
    if report.get("rjrp_insights"):
        lines.append("RJRP ACTIONABLE INSIGHTS")
        lines.append("-" * 40)
        for insight in report["rjrp_insights"]:
            priority_marker = "[!!!]" if insight['priority'] == "HIGH" else "[!!]"
            lines.append(f"{priority_marker} [{insight['priority']}] {insight['insight']}")
            lines.append(f"   Action: {insight['action']}")
            lines.append(f"   Metric: {insight['metric']}")
        lines.append("")
    
    # GamedJobs Insights
    if report.get("gamedjobs_insights"):
        lines.append("GAMEDJOBS ACTIONABLE INSIGHTS")
        lines.append("-" * 40)
        for insight in report["gamedjobs_insights"]:
            priority_marker = "[!!!]" if insight['priority'] == "HIGH" else "[!!]"
            lines.append(f"{priority_marker} [{insight['priority']}] {insight['insight']}")
            lines.append(f"   Action: {insight['action']}")
            lines.append(f"   Metric: {insight['metric']}")
        lines.append("")
    
    lines.append(f"Generated at: {report['generated_at']}")
    
    return "\n".join(lines)


def export_for_dashboard(output_path: str = None) -> Dict:
    """Export data in format suitable for dashboard visualization"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Get last 30 days of indices
    c.execute("""
        SELECT * FROM job_market_indices
        ORDER BY date DESC LIMIT 30
    """)
    rows = c.fetchall()
    columns = [desc[0] for desc in c.description]
    
    historical_data = [dict(zip(columns, row)) for row in rows]
    
    # Get keyword breakdown for latest date
    c.execute("""
        SELECT category, keyword, episode_count
        FROM job_market_keywords
        WHERE date = (SELECT MAX(date) FROM job_market_keywords)
        ORDER BY episode_count DESC
    """)
    keyword_breakdown = [{"category": r[0], "keyword": r[1], "count": r[2]} for r in c.fetchall()]
    
    export_data = {
        "generated_at": datetime.utcnow().isoformat(),
        "historical_indices": historical_data,
        "keyword_breakdown": keyword_breakdown,
        "chart_config": {
            "primary_indices": ["job_seeker_activity_index", "layoff_fear_index", "hiring_optimism_index"],
            "secondary_indices": ["ghost_job_frustration", "gen_z_job_sentiment", "experienced_job_sentiment"],
            "colors": {
                "job_seeker_activity_index": "#3B82F6",
                "layoff_fear_index": "#EF4444",
                "hiring_optimism_index": "#10B981",
                "ghost_job_frustration": "#F59E0B",
                "gen_z_job_sentiment": "#8B5CF6",
                "experienced_job_sentiment": "#06B6D4"
            }
        }
    }
    
    if output_path:
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2)
        print(f"Dashboard data exported to {output_path}")

    # Also write into dashboard/public/ so Vite serves it at /job_market_dashboard.json
    public_path = Path(__file__).parent / "dashboard" / "public" / "job_market_dashboard.json"
    if public_path.parent.exists():
        with open(public_path, 'w') as f:
            json.dump(export_data, f, indent=2)
        print(f"Dashboard data exported to {public_path}")

    conn.close()
    return export_data


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python job_market_intelligence.py rebuild            - Rebuild indices from itunes_keyword_counts")
        print("  python job_market_intelligence.py derive-today       - Derive indices for today only")
        print("  python job_market_intelligence.py report             - Generate report")
        print("  python job_market_intelligence.py export             - Export for dashboard")
        print("  python job_market_intelligence.py <API_KEY> collect  - (legacy) Collect via Listen Notes")
        sys.exit(1)

    if sys.argv[1] == "report":
        report = generate_job_market_report()
        print(format_job_market_report(report))

    elif sys.argv[1] == "export":
        export_for_dashboard("job_market_dashboard.json")

    elif sys.argv[1] == "rebuild":
        conn = init_job_market_db()
        n = derive_job_market_from_itunes(conn)
        conn.close()
        print(f"Rebuilt job_market indices for {n} dates from itunes_keyword_counts")

    elif sys.argv[1] == "derive-today":
        conn = init_job_market_db()
        today = datetime.utcnow().strftime("%Y-%m-%d")
        n = derive_job_market_from_itunes(conn, dates=[today])
        conn.close()
        print(f"Derived job_market indices for {today} from itunes ({n} date written)")

    elif len(sys.argv) >= 3:
        api_key = sys.argv[1]
        command = sys.argv[2]

        if command == "collect":
            collect_job_market_data(api_key)
        else:
            print(f"Unknown command: {command}")
