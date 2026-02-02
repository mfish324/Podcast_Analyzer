#!/bin/bash
# Daily podcast trend data collection - Hybrid System
# Usage: ./run_daily.sh
# Add to crontab: 0 6 * * * /path/to/run_daily.sh
#
# Optional environment variables:
#   PODCAST_INDEX_API_KEY    - For Podcast Index API (free)
#   PODCAST_INDEX_API_SECRET - For Podcast Index API (free)
#
# Get free Podcast Index keys at: https://api.podcastindex.org/

set -e

PROJECT_DIR="$(dirname "$0")"
DATE=$(date +%Y-%m-%d)
LOG_FILE="$PROJECT_DIR/logs/collection_$DATE.log"
REPORT_DIR="$PROJECT_DIR/reports"

# Ensure directories exist
mkdir -p "$PROJECT_DIR/logs" "$REPORT_DIR"

log() {
    echo "[$(date '+%H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log "=== Podcast Trend Collection Started ==="

# 1. Run master collection (iTunes + Podcast Index + RSS)
log "Running master collection..."
python3 "$PROJECT_DIR/collect_all.py" >> "$LOG_FILE" 2>&1

# 2. Generate trend analysis report
log "Generating trend analysis report..."
python3 "$PROJECT_DIR/trend_analyzer.py" save >> "$LOG_FILE" 2>&1

# 3. Generate job market report
log "Generating job market report..."
python3 "$PROJECT_DIR/job_market_intelligence.py" report > "$REPORT_DIR/job_market_$DATE.txt" 2>> "$LOG_FILE"

# 4. Export dashboard data
log "Exporting dashboard data..."
python3 "$PROJECT_DIR/job_market_intelligence.py" export >> "$LOG_FILE" 2>&1
mv job_market_dashboard.json "$REPORT_DIR/dashboard_$DATE.json" 2>/dev/null || true

log "=== Collection Complete ==="

# Print quick summary to stdout
echo ""
echo "=== Daily Summary ==="
echo ""
echo "iTunes Keyword Pulse:"
python3 "$PROJECT_DIR/itunes_collector.py" summary 2>/dev/null | head -20
echo ""
echo "Trend Analysis:"
python3 "$PROJECT_DIR/trend_analyzer.py" report 2>/dev/null | head -25
echo ""
echo "Reports saved to: $REPORT_DIR"
echo "Full log: $LOG_FILE"
