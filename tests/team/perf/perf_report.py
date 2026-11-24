"""Build the table of the 4 k6 runs from the raw outputs, and cross-check the
k6 summary against the raw per-request points.

    python tests/team/perf/perf_report.py docs/team/results/area3b_raw/perf

For every <run>_summary.json: p95, requests/s, unexpected failure %, expected
rejections (k6 handleSummary, steady window). Independently, from
<run>_points.json.gz (k6 --out json): the steady-window http_req_duration
values -> p95 (linear interpolation) and count, the status-code distribution and
the first/last steady request timestamps. Writes perf_results.md / .json.
"""

import gzip
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

out = Path(sys.argv[1])
ORDER = ["wl1_runA", "wl1_runB", "wl5_runA", "wl5_runB"]


def pct(values, p):
    v = sorted(values)
    if not v:
        return None
    k = (len(v) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


rows = []
for run in ORDER:
    s = out / f"{run}_summary.json"
    if not s.exists():
        continue
    a = json.loads(s.read_text(encoding="utf-8"))["area3b"]
    durs, statuses, times = [], Counter(), []
    pts = out / f"{run}_points.json.gz"
    if pts.exists():
        with gzip.open(pts, "rt", encoding="utf-8") as fh:
            for line in fh:
                d = json.loads(line)
                if d.get("type") != "Point":
                    continue
                tags = d["data"].get("tags") or {}
                if tags.get("phase") != "steady":
                    continue
                if d["metric"] == "http_req_duration":
                    durs.append(d["data"]["value"])
                    times.append(d["data"]["time"])
                elif d["metric"] == "http_reqs":
                    statuses[tags.get("status", "?")] += 1
    st = a["steady"]
    rows.append({
        "run": run, "vus": a["vus"], "steady_window_s": a["steady_window_s"],
        "requests": st["requests"], "requests_per_s": st["requests_per_s"],
        "p95_ms": round(st["p95_ms"], 1) if st["p95_ms"] is not None else None,
        "median_ms": round(st["median_ms"], 1), "p99_ms": round(st["p99_ms"], 1), "max_ms": round(st["max_ms"], 1),
        "unexpected_failure_pct": st["unexpected_failure_pct"], "expected_rejections": st["expected_rejections"],
        "created_ok": st["created_ok"], "ramp_requests_excluded": a["ramp_requests_excluded"],
        "p95_limit_ms": a["limits"]["p95_ms"], "meets_limits": a["meets_limits"],
        "raw_points_steady_count": len(durs),
        "raw_points_p95_ms": round(pct(durs, 95), 1) if durs else None,
        "raw_status_codes": dict(statuses),
        "first_steady_request": min(times) if times else None, "last_steady_request": max(times) if times else None,
    })

(out / "perf_results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
lines = [
    "# k6 results - POST /api/leads/ (steady window only)",
    "",
    f"Generated {datetime.now().isoformat(timespec='seconds')} from the raw files in this folder.",
    "",
    "| Run | VUs | Steady window | Requests | Req/s | p95 (ms) | p95 limit | Median | p99 | Max | Unexpected failures | Expected 400 dup. | Meets limits | Raw-points p95 / count | Status codes |",
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
]
for r in rows:
    lines.append(
        f"| {r['run']} | {r['vus']} | {r['steady_window_s']} s | {r['requests']} | {r['requests_per_s']} | **{r['p95_ms']}** | {r['p95_limit_ms']} | "
        f"{r['median_ms']} | {r['p99_ms']} | {r['max_ms']} | {r['unexpected_failure_pct']} % | {r['expected_rejections']} | "
        f"{'YES' if r['meets_limits'] else 'NO'} | {r['raw_points_p95_ms']} / {r['raw_points_steady_count']} | {r['raw_status_codes']} |"
    )
(out / "perf_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
