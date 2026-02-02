"""
Real Data Viewer
Generates HTML report from actual collected data
"""
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "podcast_trends.db"
OUTPUT_PATH = Path(__file__).parent / "data_report.html"


def get_data():
    """Fetch all real data from database."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Get all dates
    c.execute("SELECT DISTINCT date FROM itunes_keyword_counts ORDER BY date DESC")
    dates = [r[0] for r in c.fetchall()]

    # Get data by date and category
    data = {}
    for date in dates:
        data[date] = {}
        c.execute("""
            SELECT keyword_category, keyword, result_count
            FROM itunes_keyword_counts
            WHERE date = ?
            ORDER BY keyword_category, result_count DESC
        """, (date,))

        for cat, kw, count in c.fetchall():
            if cat not in data[date]:
                data[date][cat] = []
            data[date][cat].append({"keyword": kw, "count": count})

    conn.close()
    return dates, data


def calculate_changes(data, dates):
    """Calculate day-over-day changes."""
    if len(dates) < 2:
        return {}

    latest = dates[0]
    previous = dates[1]

    changes = {}
    for cat in data[latest]:
        changes[cat] = {}
        latest_dict = {kw["keyword"]: kw["count"] for kw in data[latest][cat]}
        prev_dict = {kw["keyword"]: kw["count"] for kw in data.get(previous, {}).get(cat, [])}

        for kw, count in latest_dict.items():
            prev_count = prev_dict.get(kw, count)
            if prev_count > 0:
                pct_change = ((count - prev_count) / prev_count) * 100
            else:
                pct_change = 0
            changes[cat][kw] = pct_change

    return changes


def generate_html(dates, data, changes):
    """Generate HTML report."""
    latest = dates[0] if dates else "No data"

    # Color coding for changes
    def change_color(pct):
        if pct > 0:
            return "#22c55e"  # green
        elif pct < 0:
            return "#ef4444"  # red
        return "#6b7280"  # gray

    def change_str(pct):
        if pct == 0:
            return '<span style="color: #6b7280">—</span>'
        sign = "+" if pct > 0 else ""
        color = change_color(pct)
        return f'<span style="color: {color}; font-weight: bold">{sign}{pct:.1f}%</span>'

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Podcast Trend Data - {latest}</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f3f4f6;
            padding: 20px;
            color: #1f2937;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        h1 {{
            font-size: 24px;
            margin-bottom: 5px;
            color: #111827;
        }}
        .subtitle {{ color: #6b7280; margin-bottom: 20px; }}
        .stats-bar {{
            display: flex;
            gap: 20px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}
        .stat-box {{
            background: white;
            padding: 15px 20px;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        .stat-box .label {{ font-size: 12px; color: #6b7280; }}
        .stat-box .value {{ font-size: 24px; font-weight: bold; color: #111827; }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 20px;
        }}
        .card {{
            background: white;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        .card-header {{
            background: #3b82f6;
            color: white;
            padding: 12px 16px;
            font-weight: 600;
            text-transform: uppercase;
            font-size: 14px;
        }}
        .card-header.financial {{ background: #10b981; }}
        .card-header.employment {{ background: #3b82f6; }}
        .card-header.mental_health {{ background: #8b5cf6; }}
        .card-header.political {{ background: #ef4444; }}
        .card-header.tech {{ background: #f59e0b; }}
        .card-body {{ padding: 0; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 10px 16px; text-align: left; }}
        th {{
            background: #f9fafb;
            font-size: 11px;
            text-transform: uppercase;
            color: #6b7280;
            font-weight: 600;
        }}
        tr:not(:last-child) td {{ border-bottom: 1px solid #f3f4f6; }}
        .keyword {{ font-weight: 500; }}
        .count {{
            font-family: 'SF Mono', Monaco, monospace;
            font-size: 14px;
        }}
        .history {{
            margin-top: 30px;
            background: white;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            padding: 20px;
        }}
        .history h2 {{
            font-size: 18px;
            margin-bottom: 15px;
        }}
        .history table th, .history table td {{
            padding: 8px 12px;
            font-size: 13px;
        }}
        .highlight {{ background: #fef3c7; }}
        .footer {{
            margin-top: 30px;
            text-align: center;
            color: #9ca3af;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Podcast Trend Intelligence</h1>
        <p class="subtitle">Real Data Report - {latest}</p>

        <div class="stats-bar">
            <div class="stat-box">
                <div class="label">Days of Data</div>
                <div class="value">{len(dates)}</div>
            </div>
            <div class="stat-box">
                <div class="label">Keywords Tracked</div>
                <div class="value">45</div>
            </div>
            <div class="stat-box">
                <div class="label">Categories</div>
                <div class="value">5</div>
            </div>
            <div class="stat-box">
                <div class="label">Date Range</div>
                <div class="value" style="font-size: 16px">{dates[-1] if dates else 'N/A'} to {dates[0] if dates else 'N/A'}</div>
            </div>
        </div>

        <div class="grid">
"""

    # Add category cards
    if dates and data:
        latest_data = data[dates[0]]
        category_colors = {
            "financial": "financial",
            "employment": "employment",
            "mental_health": "mental_health",
            "political": "political",
            "tech": "tech"
        }

        category_names = {
            "financial": "Financial",
            "employment": "Employment",
            "mental_health": "Mental Health",
            "political": "Political",
            "tech": "Tech"
        }

        for cat in ["financial", "employment", "mental_health", "political", "tech"]:
            if cat not in latest_data:
                continue

            html += f"""
            <div class="card">
                <div class="card-header {category_colors.get(cat, '')}">{category_names.get(cat, cat)}</div>
                <div class="card-body">
                    <table>
                        <thead>
                            <tr>
                                <th>Keyword</th>
                                <th>Count</th>
                                <th>Change</th>
                            </tr>
                        </thead>
                        <tbody>
"""
            for item in latest_data[cat]:
                kw = item["keyword"]
                count = item["count"]
                pct = changes.get(cat, {}).get(kw, 0)
                highlight = ' class="highlight"' if abs(pct) >= 1 else ''
                html += f"""
                            <tr{highlight}>
                                <td class="keyword">{kw}</td>
                                <td class="count">{count}</td>
                                <td>{change_str(pct)}</td>
                            </tr>
"""
            html += """
                        </tbody>
                    </table>
                </div>
            </div>
"""

    html += """
        </div>
"""

    # Add historical table
    if len(dates) > 1:
        html += """
        <div class="history">
            <h2>Historical Data (All Days)</h2>
            <table>
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Financial</th>
                        <th>Employment</th>
                        <th>Mental Health</th>
                        <th>Political</th>
                        <th>Tech</th>
                    </tr>
                </thead>
                <tbody>
"""
        for date in dates:
            totals = {}
            for cat in ["financial", "employment", "mental_health", "political", "tech"]:
                totals[cat] = sum(item["count"] for item in data.get(date, {}).get(cat, []))

            html += f"""
                    <tr>
                        <td><strong>{date}</strong></td>
                        <td>{totals.get('financial', 0)}</td>
                        <td>{totals.get('employment', 0)}</td>
                        <td>{totals.get('mental_health', 0)}</td>
                        <td>{totals.get('political', 0)}</td>
                        <td>{totals.get('tech', 0)}</td>
                    </tr>
"""
        html += """
                </tbody>
            </table>
        </div>
"""

    html += f"""
        <div class="footer">
            Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} |
            Data source: iTunes Search API |
            Database: podcast_trends.db
        </div>
    </div>
</body>
</html>
"""
    return html


def main():
    print("Generating real data report...")

    dates, data = get_data()

    if not dates:
        print("No data found in database!")
        return

    changes = calculate_changes(data, dates)
    html = generate_html(dates, data, changes)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Report saved to: {OUTPUT_PATH}")
    print(f"Data range: {dates[-1]} to {dates[0]} ({len(dates)} days)")

    # Open in browser
    import webbrowser
    webbrowser.open(f"file://{OUTPUT_PATH.resolve()}")


if __name__ == "__main__":
    main()
