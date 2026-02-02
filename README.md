# Podcast Trend Intelligence System

An alternative data system that uses podcast metadata and content signals as leading indicators for social, financial, employment, and political trends.

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Get API Keys

**Podcast Industry Insights** (~$10/month)
- Sign up at: https://podcastindustryinsights.com
- Get API key from account dashboard

**Listen Notes** ($0-180/month)
- Sign up at: https://www.listennotes.com/api/
- Free tier: 300 requests/month (enough for testing)
- PRO tier: 2M requests/month ($180/month)

### 3. Test the System

```bash
# Test Listen Notes connection (no API key needed)
python listen_notes_tracker.py test

# Backfill category history (90 days)
python podcast_insights_collector.py YOUR_API_KEY backfill

# Collect today's keyword data
python listen_notes_tracker.py YOUR_API_KEY all

# Generate analysis report
python trend_analyzer.py report
```

### 4. Set Up Daily Collection

Edit `run_daily.sh` with your API keys, then add to crontab:
```bash
chmod +x run_daily.sh
crontab -e
# Add: 0 6 * * * /path/to/run_daily.sh
```

## File Structure

```
podcast_trend_intelligence/
├── ARCHITECTURE.md              # System design & signal interpretations
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── run_daily.sh                 # Daily collection script
├── podcast_insights_collector.py # Category data collector
├── listen_notes_tracker.py      # Keyword/trending collector  
├── trend_analyzer.py            # Signal analysis & reporting
├── podcast_trends.db            # SQLite database (created on first run)
├── reports/                     # Generated reports
└── logs/                        # Collection logs
```

## Key Signals

### Category Signals
| Category | Signal When Rising |
|----------|-------------------|
| Investing | Retail FOMO (contrarian bearish) |
| Careers | Employment anxiety (economic warning) |
| Mental Health | Social stress increasing |
| Business | Economic uncertainty |
| Self-Improvement | Economic anxiety proxy |

### Keyword Sets
| Set | Signal When Rising |
|-----|-------------------|
| financial_fear | Bearish sentiment, protective positioning |
| financial_greed | Contrarian warning |
| employment_anxiety | Economic slowdown indicator |
| mental_health | Social stress elevated |

## Output Example

```
PODCAST TREND INTELLIGENCE REPORT - 2026-01-02
======================================================================

SUMMARY
----------------------------------------
High Severity Signals: 2
Medium Severity Signals: 3
Total Notable Signals: 5

MARKET IMPLICATIONS
----------------------------------------
Overall Sentiment: FEARFUL
Risk Level: ELEVATED
Sectors to Watch:
  • Consumer Discretionary (potential headwind)
Notes:
  • Fear-related signals outweigh greed - consider defensive positioning

SIGNALS
----------------------------------------
🔴 [KEYWORD_SET] financial_fear ↑
   Z-Score: 2.34 | Value: 1,847
   BEARISH SIGNAL: Fear-related financial keywords surging

🔴 [CATEGORY] Careers ↑
   Z-Score: 2.12 | Value: 847
   Surge in career content - labor market anxiety
```

## Validation Ideas

Before trading on these signals:

1. **Backtest against known events**
   - Did signals lead COVID market moves?
   - Correlation with 2022 rate hike cycle?

2. **Compare to existing indicators**
   - VIX correlation
   - Consumer sentiment surveys
   - Initial jobless claims

3. **Track lead times**
   - How far ahead do signals appear?

## Limitations

- Measures podcast *creation*, not listening (supply vs demand)
- Creator demographics skew educated, urban, younger
- Category self-selection may be inaccurate
- Not real-time (podcasts take days/weeks to create)

## Cost Summary

| Service | Cost | Notes |
|---------|------|-------|
| Podcast Industry Insights | ~$10/mo | Category data |
| Listen Notes (testing) | Free | 300 requests/month |
| Listen Notes (production) | $180/mo | 2M requests/month |
| **Total (production)** | **~$190/mo** | |

## Future Enhancements

- [ ] Transcript analysis via Listen Notes (sentiment on actual content)
- [ ] Integration with market data (SPY, VIX, sector ETFs)
- [ ] Backtesting framework
- [ ] Web dashboard for visualization
- [ ] Discord/Slack webhook alerts
