# Podcast Trend Intelligence System
## Alternative Data for Social, Financial, Employment & Political Trend Analysis

### Executive Summary

This system uses podcast metadata and content signals as leading indicators for broader societal trends. Unlike traditional sentiment analysis that relies on social media (which is noisy and manipulated), podcasts represent **considered discourse** - people invest significant time creating and consuming long-form content, making it a higher-signal data source.

---

## Data Sources & APIs

### 1. Podcast Industry Insights API (Primary - Category Trends)
**Best for**: Macro-level category growth/decline analysis

**Endpoint**: `https://api.podcastindustryinsights.com`

| Endpoint | Data Available | Use Case |
|----------|---------------|----------|
| `/v1/applepodcasts/categories` | All category stats (total, active, added, removed) | Track which topics are gaining/losing creator interest |
| `/v1/applepodcasts/categories/{id}` | Historical data for single category | Time-series analysis of specific verticals |
| `/v1/applepodcasts/added` | New podcasts by date | Spike detection for emerging topics |
| `/v1/applepodcasts` | Overall platform stats | Macro health of podcasting ecosystem |

**Key Categories to Monitor**:
| Category ID | Name | Signal Type |
|-------------|------|-------------|
| 1321 | Business | Economic sentiment |
| 1412 | Investing | Financial confidence |
| 1325 | News | Current events engagement |
| 1468 | Government | Political interest |
| 1511 | Mental Health | Social wellbeing |
| 1313 | Self-Improvement | Economic anxiety proxy |
| 1467 | Careers | Employment market health |

**Pricing**: Membership required (~$10/month for API access)

---

### 2. Listen Notes API (Primary - Content Analysis)
**Best for**: Episode-level keyword/topic tracking, trending search terms

**Endpoint**: `https://listen-api.listennotes.com/api/v2`

| Endpoint | Data Available | Use Case |
|----------|---------------|----------|
| `/search` | Full-text search on 189M+ episodes | Track keyword mentions over time |
| `/trending_searches` | Top 10 trending search terms | Real-time interest signals |
| `/typeahead` | Search suggestions | Emerging topic detection |
| `/best_podcasts?genre_id={id}` | Top podcasts by category | Track category popularity shifts |

**Pricing**:
- FREE: 300 requests/month
- PRO: $180/month (2M requests)
- ENTERPRISE: Custom pricing

---

### 3. Podchaser API (Secondary - Chart Rankings)
**Best for**: Historical chart position data, popularity tracking

**Features**:
- Apple Podcasts & Spotify chart history
- Rankings by country and category
- 90-day historical data (Pro)

**Use Case**: Track when specific shows or categories are surging in listener interest

---

## Architecture Design

```
┌─────────────────────────────────────────────────────────────────────┐
│                     DATA COLLECTION LAYER                          │
├─────────────────┬─────────────────┬─────────────────┬──────────────┤
│ Podcast Industry│   Listen Notes  │    Podchaser    │  RSS Direct  │
│   Insights API  │       API       │       API       │    Scraper   │
│  (Categories)   │   (Episodes)    │    (Charts)     │  (Fallback)  │
└────────┬────────┴────────┬────────┴────────┬────────┴──────┬───────┘
         │                 │                 │               │
         ▼                 ▼                 ▼               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     DATA STORAGE LAYER                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │   SQLite     │  │   Time-Series│  │     Keyword Index        │  │
│  │  (Metadata)  │  │   (DuckDB)   │  │   (SQLite FTS5)          │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    ANALYSIS LAYER                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │  Category    │  │   Keyword    │  │     Anomaly Detection    │  │
│  │  Velocity    │  │   Frequency  │  │     (Z-score/EWMA)       │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    OUTPUT LAYER                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │   Dashboard  │  │   Alerts     │  │     API / Export         │  │
│  │   (React)    │  │   (Email)    │  │     (JSON/CSV)           │  │
│  └──────────────┘  └──────────────┘  └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Signal Types & Hypotheses

### 1. Category Growth Rate Signals
**Metric**: 7-day/30-day rolling average of `added` podcasts per category

| Signal | Interpretation | Potential Action |
|--------|---------------|------------------|
| Business category +50% growth | Economic uncertainty, people seeking guidance | Defensive positioning |
| Investing category spike | Retail interest surge (often contrarian indicator) | Watch for market tops |
| Mental Health category surge | Social stress increasing | Healthcare/wellness plays |
| Careers category spike | Job market anxiety | Employment downturn leading indicator |

### 2. Keyword Frequency Signals
**Metric**: Episode count mentioning specific terms, normalized by total episodes

**Keywords to track by domain**:

**Financial**:
- `recession`, `inflation`, `layoffs`, `unemployment`, `rate hike`
- `crypto`, `bitcoin`, `meme stock`, `YOLO`
- `401k`, `retirement`, `debt`, `bankruptcy`

**Employment**:
- `job search`, `career change`, `side hustle`, `quiet quitting`
- `remote work`, `return to office`, `layoffs`, `hiring freeze`

**Political**:
- Candidate names, policy terms, party names
- `election`, `democracy`, `protest`

**Social**:
- `mental health`, `anxiety`, `depression`, `burnout`
- `dating`, `loneliness`, `community`

### 3. Trending Search Signals
**Metric**: Listen Notes `/trending_searches` endpoint

This reveals what people are actively searching for on podcast platforms - real-time interest signals.

---

## Implementation Plan

### Phase 1: Data Collection (Week 1-2)
1. Set up API credentials for Podcast Industry Insights and Listen Notes
2. Build data collectors for each endpoint
3. Create SQLite schema for storing historical data
4. Implement daily cron job for data collection

### Phase 2: Analysis Engine (Week 3-4)
1. Build category velocity calculations
2. Implement keyword frequency tracking with Listen Notes search
3. Create anomaly detection (simple z-score first, EWMA later)
4. Build backtesting framework to validate signals

### Phase 3: Output & Alerting (Week 5-6)
1. Build simple dashboard (React or even just Excel export)
2. Implement email alerts for significant anomalies
3. Create API endpoint for integration with trading systems

---

## Cost Estimate

| Service | Monthly Cost | Notes |
|---------|-------------|-------|
| Podcast Industry Insights | ~$10 | Basic membership |
| Listen Notes PRO | $180 | 2M requests/month |
| Server (if needed) | $5-20 | Simple VPS or local |
| **Total** | **~$200/month** | |

---

## Validation Strategy

Before trusting these signals for trading:

1. **Backtest against known events**: Did podcast signals lead market moves during COVID, 2022 rate hikes, etc.?
2. **Correlation analysis**: Compare category growth rates to sector ETF performance
3. **Lead time analysis**: How much advance notice do podcast signals provide?

---

## Limitations & Caveats

1. **Supply vs Demand**: We're measuring podcast *creation*, not listening. Someone might create a podcast no one listens to.
2. **Lag**: Podcast creation takes time (days to weeks), so this won't catch fast-moving news.
3. **Category accuracy**: Podcasts self-select categories, which may not be accurate.
4. **Sample bias**: Podcast creators skew educated, urban, younger - not representative of full population.

---

## Next Steps

1. **Get API Keys**: Sign up for Podcast Industry Insights and Listen Notes
2. **Run the starter scripts**: Validate API access and data quality
3. **Pick 3-5 keywords**: Start with a focused hypothesis to test
4. **Build 90-day history**: Collect enough data to see patterns
5. **Validate one signal**: Pick the most promising signal and backtest thoroughly
