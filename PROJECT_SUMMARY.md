# Podcast Trend Intelligence System
## Project Summary & Reference Guide

**Created:** January 2026
**Location:** `C:\Users\matto\projects\Podcast_Analyzer`

---

## What This System Does

Analyzes podcast metadata as **leading indicators** for social, financial, employment, and political trends. Unlike social media sentiment (noisy, manipulated), podcasts represent considered discourse - people invest significant time creating long-form content.

### Key Signals Tracked

| Category | Keywords Monitored | What Rising Signals Mean |
|----------|-------------------|--------------------------|
| Financial Fear | recession, inflation, layoffs, bear market | Bearish sentiment, defensive positioning |
| Financial Greed | bull market, get rich, to the moon | Contrarian warning (potential top) |
| Employment | job search, career change, side hustle, layoffs | Labor market anxiety |
| Mental Health | anxiety, burnout, therapy, stress | Social stress indicators |
| Tech | AI, automation, tech layoffs, startup | Technology sector sentiment |
| Political | election, democracy, congress | Political engagement levels |

---

## Data Sources

### Active (No API Key Required)

| Source | What It Provides | Status |
|--------|------------------|--------|
| **iTunes Search API** | Keyword search result counts | **Working** |
| **iTunes Charts RSS** | Top podcasts by genre | Intermittent (Apple servers) |
| **RSS Feed Parsing** | Historical episode data | **Working** |

### Optional (Free API Key)

| Source | What It Provides | How to Get Key |
|--------|------------------|----------------|
| **Podcast Index** | Trending podcasts, new feeds, platform stats | https://api.podcastindex.org/ (free) |

### Not Using

| Source | Reason |
|--------|--------|
| Listen Notes | Rejected API request (no automated collection) |
| Podcast Industry Insights | API not available |

---

## File Structure

```
Podcast_Analyzer/
├── Core Collectors
│   ├── itunes_collector.py        # iTunes search & charts (no auth)
│   ├── podcastindex_collector.py  # Podcast Index API (free key)
│   ├── rss_parser.py              # RSS feed parsing for episodes
│   └── collect_all.py             # Master collection script
│
├── Analysis & Reports
│   ├── trend_analyzer.py          # Signal analysis & reporting
│   ├── job_market_intelligence.py # Employment-specific signals
│   └── reports/                   # Generated reports (daily)
│
├── Dashboard
│   └── dashboard/                 # React dashboard (npm run dev)
│
├── Automation
│   ├── run_daily.bat              # Windows scheduled task script
│   ├── run_daily.sh               # Linux/Mac cron script
│   └── setup_scheduler.ps1        # PowerShell to create task
│
├── Data
│   ├── podcast_trends.db          # SQLite database (all data)
│   └── logs/                      # Collection logs (daily)
│
└── Documentation
    ├── README.md                  # Quick start guide
    ├── ARCHITECTURE.md            # System design details
    └── PROJECT_SUMMARY.md         # This file
```

---

## Daily Commands

### Check Current Data
```bash
python itunes_collector.py summary
```

### Run Manual Collection
```bash
# iTunes only (no API key needed)
python collect_all.py --itunes-only

# Full collection (requires Podcast Index key)
python collect_all.py
```

### Generate Reports
```bash
python trend_analyzer.py report
python job_market_intelligence.py report
```

### Start Dashboard
```bash
cd dashboard
npm run dev
# Opens at http://localhost:5173
```

---

## Scheduled Task

| Setting | Value |
|---------|-------|
| Task Name | `PodcastTrendCollection` |
| Schedule | Daily at 6:00 AM |
| Script | `run_daily.bat` |

### Manage Task
```powershell
# Check status
schtasks /query /tn "PodcastTrendCollection"

# Run manually
schtasks /run /tn "PodcastTrendCollection"

# Delete
schtasks /delete /tn "PodcastTrendCollection" /f
```

---

## Timeline for Useful Data

| Timeframe | What You Get |
|-----------|--------------|
| Day 1 | Raw keyword counts (baseline) |
| Week 2 | Week-over-week changes visible |
| Month 1 | Z-score analysis becomes meaningful |
| Month 3+ | Seasonal patterns, robust signals |

---

## Environment Variables (Optional)

For Podcast Index API (free):
```
PODCAST_INDEX_API_KEY=your_key_here
PODCAST_INDEX_API_SECRET=your_secret_here
```

Set in Windows:
1. Search "Environment Variables" in Start menu
2. Click "Environment Variables" button
3. Add under "User variables"

---

## Sample Output

### iTunes Keyword Pulse
```
FINANCIAL
  recession                         100
  bitcoin                           100
  layoffs                            14 (-6.7%)  ← Signal!

EMPLOYMENT
  career change                     100
  side hustle                       100
  job search                         47

MENTAL_HEALTH
  burnout                           100
  anxiety                            98
```

### Trend Analysis Report
```
PODCAST TREND INTELLIGENCE REPORT - 2026-01-07
======================================================================

SUMMARY
High Severity Signals: 2
Medium Severity Signals: 4

MARKET IMPLICATIONS
Overall Sentiment: FEARFUL
Risk Level: MODERATE
Sectors to Watch:
  - Healthcare/Wellness (potential beneficiary)
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "No data available" | Run `python itunes_collector.py keywords` first |
| iTunes charts 503 error | Apple servers down, try again later |
| Podcast Index auth error | Set environment variables for API key/secret |
| Dashboard won't start | Run `cd dashboard && npm install` first |
| Scheduled task not running | Check Task Scheduler for errors |

---

## Cost Summary

| Service | Monthly Cost |
|---------|--------------|
| iTunes API | Free |
| Podcast Index | Free |
| RSS Parsing | Free |
| **Total** | **$0** |

---

## Future Enhancements (Ideas)

- [ ] Connect dashboard to live database (currently uses sample data)
- [ ] Add email alerts for high-severity signals
- [ ] Integrate with market data (SPY, VIX) for correlation analysis
- [ ] Build backtesting framework
- [ ] Add Discord/Slack webhook notifications

---

## Quick Reference Card

```
┌─────────────────────────────────────────────────────────────┐
│  PODCAST TREND INTELLIGENCE - QUICK REFERENCE               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  VIEW DATA:     python itunes_collector.py summary          │
│  COLLECT:       python collect_all.py --itunes-only         │
│  REPORT:        python trend_analyzer.py report             │
│  DASHBOARD:     cd dashboard && npm run dev                 │
│                                                             │
│  SCHEDULED:     Daily at 6:00 AM (automatic)                │
│  DATABASE:      podcast_trends.db                           │
│  LOGS:          logs/collection_YYYY-MM-DD.log              │
│                                                             │
│  API KEY:       https://api.podcastindex.org/ (optional)    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

*Document generated: January 2026*
