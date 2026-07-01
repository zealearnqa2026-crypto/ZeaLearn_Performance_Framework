import csv
import json
import statistics
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

class PerfTracker:
    def __init__(self, username):
        self.username = username
        self.events = []

    def mark(self, step, start, status="PASS", extra=None):
        self.events.append({
            "username": self.username,
            "step": step,
            "duration_sec": round(time.time() - start, 3),
            "status": status,
            "extra": extra or {}
        })

    def save(self):
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        safe = self.username.replace("@", "_").replace("+", "_").replace(".", "_")
        output = REPORTS_DIR / f"performance_{safe}.json"
        output.write_text(json.dumps(self.events, indent=2), encoding="utf-8")

def percentile(values, pct):
    if not values:
        return 0
    values = sorted(values)
    index = int(round((pct / 100) * (len(values) - 1)))
    return round(values[index], 3)

def build_dashboard():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    json_files = sorted(REPORTS_DIR.glob("performance_*.json"))
    rows = []

    for file in json_files:
        try:
            rows.extend(json.loads(file.read_text(encoding="utf-8")))
        except Exception:
            pass

    if not rows:
        (REPORTS_DIR / "executive_dashboard.html").write_text(
            "<html><body><h1>No performance results found</h1></body></html>",
            encoding="utf-8"
        )
        return

    csv_path = REPORTS_DIR / "performance_summary.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["username", "step", "duration_sec", "status", "extra"])
        writer.writeheader()
        writer.writerows(rows)

    total_users = len(set(r["username"] for r in rows))
    passed_events = sum(1 for r in rows if r["status"] == "PASS")
    failed_events = sum(1 for r in rows if r["status"] != "PASS")

    grouped = {}
    for row in rows:
        grouped.setdefault(row["step"], []).append(float(row["duration_sec"]))

    metric_rows = []
    for step, durations in grouped.items():
        metric_rows.append({
            "step": step,
            "count": len(durations),
            "avg": round(statistics.mean(durations), 3),
            "min": round(min(durations), 3),
            "max": round(max(durations), 3),
            "median": round(statistics.median(durations), 3),
            "p95": percentile(durations, 95),
            "p99": percentile(durations, 99)
        })

    html = f"""
    <html><head><title>ZeaLearn V21.2 Dashboard</title>
    <style>
    body{{font-family:Arial;margin:24px;background:#f6f8fb;color:#1f2937}}
    .cards{{display:flex;gap:16px;flex-wrap:wrap;margin-bottom:24px}}
    .card{{background:white;padding:18px;border-radius:14px;box-shadow:0 2px 10px rgba(0,0,0,.08);min-width:180px}}
    .num{{font-size:30px;font-weight:bold;color:#2563eb}}
    table{{width:100%;border-collapse:collapse;background:white;margin-bottom:28px}}
    th{{background:#0f172a;color:white;text-align:left;padding:10px}}
    td{{padding:9px;border-bottom:1px solid #e5e7eb}}
    </style></head><body>
    <h1>ZeaLearn V21.2 Enterprise Performance Dashboard</h1>
    <div class="cards">
      <div class="card"><div>Total Users</div><div class="num">{total_users}</div></div>
      <div class="card"><div>Total Events</div><div class="num">{len(rows)}</div></div>
      <div class="card"><div>Passed Events</div><div class="num">{passed_events}</div></div>
      <div class="card"><div>Failed Events</div><div class="num">{failed_events}</div></div>
    </div>
    <h2>Aggregate Response-Time Metrics</h2>
    <table><tr><th>Step</th><th>Count</th><th>Average</th><th>Min</th><th>Max</th><th>Median</th><th>P95</th><th>P99</th></tr>
    """
    for m in metric_rows:
        html += f"<tr><td>{m['step']}</td><td>{m['count']}</td><td>{m['avg']}</td><td>{m['min']}</td><td>{m['max']}</td><td>{m['median']}</td><td>{m['p95']}</td><td>{m['p99']}</td></tr>"
    html += "</table><h2>Raw Event Details</h2><table><tr><th>User</th><th>Step</th><th>Duration</th><th>Status</th></tr>"
    for row in rows:
        html += f"<tr><td>{row['username']}</td><td>{row['step']}</td><td>{row['duration_sec']} sec</td><td>{row['status']}</td></tr>"
    html += "</table></body></html>"
    (REPORTS_DIR / "executive_dashboard.html").write_text(html, encoding="utf-8")
