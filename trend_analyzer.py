"""
Podcast Trend Analyzer
Combines category and keyword data for actionable signals
"""
import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

DB_PATH = Path(__file__).parent / "podcast_trends.db"

@dataclass
class Signal:
    """Represents a trend signal"""
    name: str
    signal_type: str  # CATEGORY, KEYWORD, TRENDING
    metric: str
    value: float
    zscore: float
    direction: str  # UP, DOWN
    severity: str  # LOW, MEDIUM, HIGH
    interpretation: str
    
    def to_dict(self):
        return {
            "name": self.name,
            "type": self.signal_type,
            "metric": self.metric,
            "value": self.value,
            "zscore": self.zscore,
            "direction": self.direction,
            "severity": self.severity,
            "interpretation": self.interpretation
        }


# Signal interpretation mappings
CATEGORY_INTERPRETATIONS = {
    "Business": {
        "UP": "Rising interest in business content - possible economic uncertainty driving people to seek guidance",
        "DOWN": "Declining business content interest - possible market complacency"
    },
    "Investing": {
        "UP": "Surge in investing content - potential retail investor FOMO (historically a contrarian signal)",
        "DOWN": "Declining investing interest - possible market fear or capitulation"
    },
    "Mental Health": {
        "UP": "Rising mental health content - increasing social stress indicators",
        "DOWN": "Declining mental health content - possible improvement in social wellbeing"
    },
    "Careers": {
        "UP": "Surge in career content - labor market anxiety, potential employment downturn ahead",
        "DOWN": "Declining career content - stable employment conditions"
    },
    "Self-Improvement": {
        "UP": "Rising self-improvement content - often correlates with economic anxiety",
        "DOWN": "Declining self-improvement - possible contentment or distraction"
    },
    "News": {
        "UP": "Rising news engagement - heightened public attention to current events",
        "DOWN": "News fatigue - potential complacency period"
    },
    "Government": {
        "UP": "Rising political content - increasing political engagement/tension",
        "DOWN": "Declining political interest - post-event normalization"
    }
}

KEYWORD_SET_INTERPRETATIONS = {
    "financial_fear": {
        "UP": "BEARISH SIGNAL: Fear-related financial keywords surging - protective positioning warranted",
        "DOWN": "Fear keywords declining - possible complacency or genuine improvement"
    },
    "financial_greed": {
        "UP": "CAUTION: Greed keywords surging - historically precedes corrections",
        "DOWN": "Greed keywords declining - fear taking over"
    },
    "employment_anxiety": {
        "UP": "Employment anxiety rising - potential leading indicator for economic slowdown",
        "DOWN": "Employment anxiety declining - labor market stabilizing"
    },
    "mental_health": {
        "UP": "Social stress indicators elevated",
        "DOWN": "Social wellbeing improving"
    },
    "crypto_sentiment": {
        "UP": "Crypto buzz increasing - speculative interest returning",
        "DOWN": "Crypto interest waning"
    }
}


def get_db_connection():
    return sqlite3.connect(DB_PATH)


def analyze_category_signals() -> List[Signal]:
    """Analyze category data for signals"""
    signals = []
    conn = get_db_connection()
    c = conn.cursor()
    
    # Get latest data with 30-day comparison
    c.execute("""
        SELECT 
            cd.category_name,
            cd.total,
            cd.added,
            cd.active,
            (SELECT AVG(added) FROM category_daily cd2 
             WHERE cd2.category_id = cd.category_id 
             AND cd2.date > date(cd.date, '-30 days')) as avg_added,
            (SELECT total FROM category_daily cd3 
             WHERE cd3.category_id = cd.category_id 
             AND cd3.date = date(cd.date, '-30 days')) as total_30d_ago
        FROM category_daily cd
        WHERE cd.date = (SELECT MAX(date) FROM category_daily)
    """)
    
    for row in c.fetchall():
        name, total, added, active, avg_added, total_30d_ago = row
        
        if not avg_added or avg_added == 0:
            continue
            
        # Calculate z-score for daily adds
        # Get std dev
        c.execute("""
            SELECT added FROM category_daily 
            WHERE category_name = ? 
            ORDER BY date DESC LIMIT 30
        """, (name,))
        adds = [r[0] for r in c.fetchall()]
        
        if len(adds) < 7:
            continue
            
        mean_adds = sum(adds) / len(adds)
        std_adds = (sum((x - mean_adds)**2 for x in adds) / len(adds)) ** 0.5
        zscore = (added - mean_adds) / std_adds if std_adds > 0 else 0
        
        # Calculate 30-day growth
        growth_30d = ((total - total_30d_ago) / total_30d_ago * 100) if total_30d_ago else 0
        
        # Determine direction and severity
        direction = "UP" if zscore > 0 else "DOWN"
        if abs(zscore) > 2:
            severity = "HIGH"
        elif abs(zscore) > 1:
            severity = "MEDIUM"
        else:
            severity = "LOW"
        
        # Get interpretation
        interp_map = CATEGORY_INTERPRETATIONS.get(name, {})
        interpretation = interp_map.get(direction, f"{name} showing unusual activity")
        
        if abs(zscore) > 1:  # Only report notable signals
            signals.append(Signal(
                name=name,
                signal_type="CATEGORY",
                metric="daily_adds_zscore",
                value=added,
                zscore=round(zscore, 2),
                direction=direction,
                severity=severity,
                interpretation=interpretation
            ))
    
    conn.close()
    return signals


def analyze_keyword_signals() -> List[Signal]:
    """Analyze keyword data for signals"""
    signals = []
    conn = get_db_connection()
    c = conn.cursor()
    
    # Get keyword set aggregates
    c.execute("""
        SELECT keyword_set, SUM(episode_count) as total
        FROM keyword_daily
        WHERE date = (SELECT MAX(date) FROM keyword_daily)
        GROUP BY keyword_set
    """)
    
    latest_data = {row[0]: row[1] for row in c.fetchall()}
    
    for keyword_set, current_total in latest_data.items():
        # Get historical data for z-score
        c.execute("""
            SELECT SUM(episode_count) as total
            FROM keyword_daily
            WHERE keyword_set = ?
            GROUP BY date
            ORDER BY date DESC
            LIMIT 30
        """, (keyword_set,))
        
        totals = [r[0] for r in c.fetchall()]
        
        if len(totals) < 7:
            continue
        
        mean_total = sum(totals) / len(totals)
        std_total = (sum((x - mean_total)**2 for x in totals) / len(totals)) ** 0.5
        zscore = (current_total - mean_total) / std_total if std_total > 0 else 0
        
        direction = "UP" if zscore > 0 else "DOWN"
        if abs(zscore) > 2:
            severity = "HIGH"
        elif abs(zscore) > 1:
            severity = "MEDIUM"
        else:
            severity = "LOW"
        
        interp_map = KEYWORD_SET_INTERPRETATIONS.get(keyword_set, {})
        interpretation = interp_map.get(direction, f"{keyword_set} showing unusual activity")
        
        if abs(zscore) > 1:
            signals.append(Signal(
                name=keyword_set,
                signal_type="KEYWORD_SET",
                metric="episode_count_zscore",
                value=current_total,
                zscore=round(zscore, 2),
                direction=direction,
                severity=severity,
                interpretation=interpretation
            ))
    
    conn.close()
    return signals


def analyze_trending_for_themes() -> List[dict]:
    """Analyze trending searches for notable themes"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Get recent trending terms
    c.execute("""
        SELECT date, term FROM trending_searches
        WHERE date >= date('now', '-7 days')
        ORDER BY date DESC, rank
    """)
    
    # Theme keywords to watch for
    financial_keywords = ["stock", "market", "crypto", "bitcoin", "invest", "money", "economy"]
    political_keywords = ["trump", "biden", "election", "congress", "democrat", "republican"]
    crisis_keywords = ["war", "crisis", "disaster", "emergency", "outbreak"]
    
    themes = {
        "financial": [],
        "political": [],
        "crisis": []
    }
    
    for date, term in c.fetchall():
        term_lower = term.lower()
        for kw in financial_keywords:
            if kw in term_lower:
                themes["financial"].append({"date": date, "term": term})
                break
        for kw in political_keywords:
            if kw in term_lower:
                themes["political"].append({"date": date, "term": term})
                break
        for kw in crisis_keywords:
            if kw in term_lower:
                themes["crisis"].append({"date": date, "term": term})
                break
    
    conn.close()
    return themes


def generate_daily_report() -> dict:
    """Generate comprehensive daily report"""
    category_signals = analyze_category_signals()
    keyword_signals = analyze_keyword_signals()
    trending_themes = analyze_trending_for_themes()
    
    # Sort signals by severity and zscore
    all_signals = category_signals + keyword_signals
    all_signals.sort(key=lambda x: (
        {"HIGH": 0, "MEDIUM": 1, "LOW": 2}[x.severity],
        -abs(x.zscore)
    ))
    
    report = {
        "date": datetime.utcnow().strftime("%Y-%m-%d"),
        "generated_at": datetime.utcnow().isoformat(),
        "summary": {
            "high_severity_signals": len([s for s in all_signals if s.severity == "HIGH"]),
            "medium_severity_signals": len([s for s in all_signals if s.severity == "MEDIUM"]),
            "total_signals": len(all_signals)
        },
        "signals": [s.to_dict() for s in all_signals],
        "trending_themes": trending_themes,
        "market_implications": generate_market_implications(all_signals)
    }
    
    return report


def generate_market_implications(signals: List[Signal]) -> dict:
    """Generate actionable market implications from signals"""
    implications = {
        "overall_sentiment": "NEUTRAL",
        "sectors_to_watch": [],
        "risk_level": "NORMAL",
        "notes": []
    }
    
    # Analyze signal patterns
    fear_signals = [s for s in signals if "fear" in s.name.lower() and s.direction == "UP"]
    greed_signals = [s for s in signals if "greed" in s.name.lower() and s.direction == "UP"]
    employment_signals = [s for s in signals if "employment" in s.name.lower() or s.name == "Careers"]
    
    # Overall sentiment
    if len(fear_signals) > len(greed_signals):
        implications["overall_sentiment"] = "FEARFUL"
        implications["notes"].append("Fear-related signals outweigh greed - consider defensive positioning")
    elif len(greed_signals) > len(fear_signals):
        implications["overall_sentiment"] = "GREEDY"
        implications["notes"].append("Greed signals elevated - historically a contrarian warning")
    
    # Risk level
    high_severity = [s for s in signals if s.severity == "HIGH"]
    if len(high_severity) >= 3:
        implications["risk_level"] = "ELEVATED"
    elif len(high_severity) >= 1:
        implications["risk_level"] = "MODERATE"
    
    # Sector implications
    for signal in signals:
        if signal.name == "Investing" and signal.direction == "UP":
            implications["sectors_to_watch"].append("Retail-heavy sectors (potential top)")
        if signal.name == "Mental Health" and signal.direction == "UP":
            implications["sectors_to_watch"].append("Healthcare/Wellness (potential beneficiary)")
        if signal.name == "Careers" and signal.direction == "UP":
            implications["sectors_to_watch"].append("Consumer Discretionary (potential headwind)")
    
    return implications


def format_text_report(report: dict) -> str:
    """Format report as readable text"""
    lines = []
    lines.append("=" * 70)
    lines.append(f"PODCAST TREND INTELLIGENCE REPORT - {report['date']}")
    lines.append("=" * 70)
    lines.append("")
    
    # Summary
    lines.append("SUMMARY")
    lines.append("-" * 40)
    lines.append(f"High Severity Signals: {report['summary']['high_severity_signals']}")
    lines.append(f"Medium Severity Signals: {report['summary']['medium_severity_signals']}")
    lines.append(f"Total Notable Signals: {report['summary']['total_signals']}")
    lines.append("")
    
    # Market implications
    impl = report['market_implications']
    lines.append("MARKET IMPLICATIONS")
    lines.append("-" * 40)
    lines.append(f"Overall Sentiment: {impl['overall_sentiment']}")
    lines.append(f"Risk Level: {impl['risk_level']}")
    if impl['sectors_to_watch']:
        lines.append("Sectors to Watch:")
        for sector in impl['sectors_to_watch']:
            lines.append(f"  - {sector}")
    if impl['notes']:
        lines.append("Notes:")
        for note in impl['notes']:
            lines.append(f"  - {note}")
    lines.append("")
    
    # Signals
    if report['signals']:
        lines.append("SIGNALS")
        lines.append("-" * 40)
        for signal in report['signals']:
            marker = "[!!!]" if signal['severity'] == "HIGH" else "[!!]" if signal['severity'] == "MEDIUM" else "[!]"
            arrow = "^" if signal['direction'] == "UP" else "v"
            lines.append(f"{marker} [{signal['type']}] {signal['name']} {arrow}")
            lines.append(f"   Z-Score: {signal['zscore']} | Value: {signal['value']}")
            lines.append(f"   {signal['interpretation']}")
            lines.append("")
    else:
        lines.append("No notable signals detected today.")
        lines.append("")
    
    # Trending themes
    themes = report['trending_themes']
    if any(themes.values()):
        lines.append("TRENDING THEMES")
        lines.append("-" * 40)
        for theme_name, items in themes.items():
            if items:
                lines.append(f"{theme_name.upper()}: {', '.join(set(i['term'] for i in items[:5]))}")
    
    lines.append("")
    lines.append(f"Generated at: {report['generated_at']}")
    
    return "\n".join(lines)


def send_alert_email(report: dict, to_email: str, smtp_config: dict):
    """Send alert email if high severity signals detected"""
    if report['summary']['high_severity_signals'] == 0:
        return
    
    text_report = format_text_report(report)
    
    msg = MIMEMultipart()
    msg['Subject'] = f"🚨 Podcast Trend Alert - {report['summary']['high_severity_signals']} High Severity Signals"
    msg['From'] = smtp_config['from_email']
    msg['To'] = to_email
    
    msg.attach(MIMEText(text_report, 'plain'))
    
    try:
        with smtplib.SMTP(smtp_config['host'], smtp_config['port']) as server:
            server.starttls()
            server.login(smtp_config['username'], smtp_config['password'])
            server.send_message(msg)
        print(f"Alert email sent to {to_email}")
    except Exception as e:
        print(f"Failed to send email: {e}")


def save_report(report: dict, output_dir: Path = None):
    """Save report to files"""
    if output_dir is None:
        output_dir = Path(__file__).parent / "reports"
    output_dir.mkdir(exist_ok=True)
    
    date_str = report['date']
    
    # Save JSON
    json_path = output_dir / f"report_{date_str}.json"
    with open(json_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    # Save text
    text_path = output_dir / f"report_{date_str}.txt"
    with open(text_path, 'w') as f:
        f.write(format_text_report(report))
    
    print(f"Reports saved to {output_dir}")
    return json_path, text_path


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python trend_analyzer.py report          - Generate and print report")
        print("  python trend_analyzer.py save            - Generate and save report")
        print("  python trend_analyzer.py json            - Output report as JSON")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "report":
        report = generate_daily_report()
        print(format_text_report(report))
    
    elif command == "save":
        report = generate_daily_report()
        save_report(report)
        print(format_text_report(report))
    
    elif command == "json":
        report = generate_daily_report()
        print(json.dumps(report, indent=2))
    
    else:
        print(f"Unknown command: {command}")
