"""
Seed sample data for testing without API keys
Run this to populate the database with realistic test data
"""
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import random

DB_PATH = Path(__file__).parent / "podcast_trends.db"

# Category IDs matching podcast_insights_collector.py
CATEGORIES = {
    1321: "Business",
    1412: "Investing",
    1446: "Entrepreneurship",
    1490: "Careers",
    1325: "News",
    1468: "Government",
    1527: "Politics",
    1511: "Mental Health",
    1512: "Self-Improvement",
    1513: "Relationships",
    1302: "Personal Journals",
    1310: "Education",
    1324: "Comedy",
    1309: "True Crime",
    1314: "Technology",
}

# Keyword sets matching listen_notes_tracker.py
KEYWORD_SETS = {
    "financial_fear": ["recession", "inflation", "layoffs", "bear market", "unemployment"],
    "financial_greed": ["bull market", "all time high", "meme stock", "get rich"],
    "crypto_sentiment": ["bitcoin", "ethereum", "crypto", "NFT", "web3"],
    "employment_anxiety": ["job search", "career change", "laid off", "burnout"],
    "employment_optimism": ["hiring", "job offer", "promotion", "talent war"],
    "mental_health": ["anxiety", "depression", "therapy", "stress", "meditation"],
    "political_engagement": ["election", "democracy", "congress", "protest"],
}

def seed_category_data(conn, days=90):
    """Seed category_daily table with realistic data"""
    c = conn.cursor()

    print("Seeding category data...")

    for cat_id, cat_name in CATEGORIES.items():
        # Base values vary by category
        base_total = random.randint(50000, 200000)
        base_active = int(base_total * 0.6)
        base_added = random.randint(50, 200)

        for day_offset in range(days, -1, -1):
            date = (datetime.utcnow() - timedelta(days=day_offset)).strftime("%Y-%m-%d")

            # Add some trend and randomness
            trend_factor = 1 + (day_offset / days) * 0.1  # Slight growth over time
            noise = random.uniform(0.85, 1.15)

            # Some categories get a spike in recent days (simulating signals)
            recent_spike = 1.0
            if day_offset < 7:
                if cat_name in ["Careers", "Investing", "Mental Health"]:
                    recent_spike = random.uniform(1.2, 1.5)

            total = int(base_total * trend_factor * noise)
            active = int(base_active * trend_factor * noise)
            added = int(base_added * noise * recent_spike)
            removed = random.randint(5, 30)
            reactivated = random.randint(2, 15)

            c.execute("""
                INSERT OR REPLACE INTO category_daily
                (date, category_id, category_name, total, active, inactive, added, removed, reactivated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (date, cat_id, cat_name, total, active, total - active, added, removed, reactivated))

    conn.commit()
    print(f"  Seeded {len(CATEGORIES)} categories x {days+1} days")

def seed_keyword_data(conn, days=30):
    """Seed keyword_daily table"""
    c = conn.cursor()

    print("Seeding keyword data...")

    for keyword_set, keywords in KEYWORD_SETS.items():
        for keyword in keywords:
            base_count = random.randint(500, 3000)

            for day_offset in range(days, -1, -1):
                date = (datetime.utcnow() - timedelta(days=day_offset)).strftime("%Y-%m-%d")

                noise = random.uniform(0.7, 1.3)

                # Add spikes for fear/anxiety keywords recently
                recent_spike = 1.0
                if day_offset < 5 and keyword_set in ["financial_fear", "employment_anxiety"]:
                    recent_spike = random.uniform(1.3, 1.8)

                episode_count = int(base_count * noise * recent_spike)
                podcast_count = int(episode_count * 0.3)

                c.execute("""
                    INSERT OR REPLACE INTO keyword_daily
                    (date, keyword, keyword_set, episode_count, podcast_count)
                    VALUES (?, ?, ?, ?, ?)
                """, (date, keyword, keyword_set, episode_count, podcast_count))

    conn.commit()
    print(f"  Seeded {sum(len(kw) for kw in KEYWORD_SETS.values())} keywords x {days+1} days")

def seed_job_market_data(conn, days=30):
    """Seed job market specific tables"""
    c = conn.cursor()

    print("Seeding job market data...")

    job_keywords = {
        "job_search_activity": ["job search", "job hunting", "resume tips", "linkedin"],
        "layoff_signals": ["laid off", "layoffs", "unemployment benefits"],
        "hiring_signals": ["hiring", "job openings", "recruiting"],
        "career_transition": ["career change", "career pivot", "career coach"],
        "remote_work": ["remote work", "work from home", "hybrid work"],
        "side_hustle": ["side hustle", "freelance", "gig economy"],
        "gen_z_employment": ["first job", "entry level", "internship", "new grad"],
        "experienced_professional": ["executive job search", "senior position", "leadership role"],
        "ghost_job_frustration": ["ghost job", "fake job posting", "never heard back"],
    }

    for category, keywords in job_keywords.items():
        for keyword in keywords:
            base_count = random.randint(200, 1500)

            for day_offset in range(days, -1, -1):
                date = (datetime.utcnow() - timedelta(days=day_offset)).strftime("%Y-%m-%d")
                noise = random.uniform(0.7, 1.3)

                # Recent spike in ghost job frustration
                spike = 1.0
                if day_offset < 7 and category == "ghost_job_frustration":
                    spike = random.uniform(1.3, 1.6)
                if day_offset < 7 and category == "gen_z_employment":
                    spike = random.uniform(1.2, 1.4)

                count = int(base_count * noise * spike)

                c.execute("""
                    INSERT OR REPLACE INTO job_market_keywords
                    (date, keyword, category, episode_count, week_avg, month_avg, zscore)
                    VALUES (?, ?, ?, ?, NULL, NULL, NULL)
                """, (date, keyword, category, count))

    # Calculate and store composite indices
    for day_offset in range(days, -1, -1):
        date = (datetime.utcnow() - timedelta(days=day_offset)).strftime("%Y-%m-%d")

        indices = {}
        for category in job_keywords.keys():
            c.execute("""
                SELECT SUM(episode_count) FROM job_market_keywords
                WHERE date = ? AND category = ?
            """, (date, category))
            result = c.fetchone()[0] or 0

            # Map to index names
            index_map = {
                "job_search_activity": "job_seeker_activity_index",
                "layoff_signals": "layoff_fear_index",
                "hiring_signals": "hiring_optimism_index",
                "remote_work": "remote_work_interest",
                "career_transition": "career_change_index",
                "ghost_job_frustration": "ghost_job_frustration",
                "gen_z_employment": "gen_z_job_sentiment",
                "experienced_professional": "experienced_job_sentiment",
            }
            if category in index_map:
                indices[index_map[category]] = result

        c.execute("""
            INSERT OR REPLACE INTO job_market_indices
            (date, job_seeker_activity_index, layoff_fear_index, hiring_optimism_index,
             remote_work_interest, career_change_index, ghost_job_frustration,
             gen_z_job_sentiment, experienced_job_sentiment)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            date,
            indices.get("job_seeker_activity_index", 0),
            indices.get("layoff_fear_index", 0),
            indices.get("hiring_optimism_index", 0),
            indices.get("remote_work_interest", 0),
            indices.get("career_change_index", 0),
            indices.get("ghost_job_frustration", 0),
            indices.get("gen_z_job_sentiment", 0),
            indices.get("experienced_job_sentiment", 0),
        ))

    conn.commit()
    print(f"  Seeded job market data for {days+1} days")

def seed_trending_searches(conn, days=14):
    """Seed trending searches"""
    c = conn.cursor()

    print("Seeding trending searches...")

    trending_terms = [
        "ai jobs", "remote work 2026", "tech layoffs", "career change",
        "side hustle ideas", "interview tips", "salary negotiation",
        "work life balance", "mental health at work", "startup jobs",
        "recession proof jobs", "freelance", "passive income", "chatgpt"
    ]

    for day_offset in range(days, -1, -1):
        date = (datetime.utcnow() - timedelta(days=day_offset)).strftime("%Y-%m-%d")

        # Shuffle and pick top 10 for each day
        random.shuffle(trending_terms)
        for rank, term in enumerate(trending_terms[:10], 1):
            c.execute("""
                INSERT OR REPLACE INTO trending_searches
                (date, rank, term)
                VALUES (?, ?, ?)
            """, (date, rank, term))

    conn.commit()
    print(f"  Seeded {days+1} days of trending searches")

def main():
    print("=" * 50)
    print("Seeding Podcast Trend Intelligence Database")
    print("=" * 50)
    print()

    conn = sqlite3.connect(DB_PATH)

    seed_category_data(conn, days=90)
    seed_keyword_data(conn, days=30)
    seed_job_market_data(conn, days=30)
    seed_trending_searches(conn, days=14)

    conn.close()

    print()
    print("=" * 50)
    print("Done! You can now run:")
    print("  python trend_analyzer.py report")
    print("  python job_market_intelligence.py report")
    print("  python listen_notes_tracker.py summary")
    print("  python podcast_insights_collector.py summary")
    print("=" * 50)

if __name__ == "__main__":
    main()
