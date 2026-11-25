# k6 results - POST /api/leads/ (steady window only)

Generated 2026-11-25T05:17:53 from the raw files in this folder.

| Run | VUs | Steady window | Requests | Req/s | p95 (ms) | p95 limit | Median | p99 | Max | Unexpected failures | Expected 400 dup. | Meets limits | Raw-points p95 / count | Status codes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wl1_runA | 1 | 70 s | 507 | 7.24 | **163.8** | 500 | 132.1 | 183.7 | 267.5 | 0 % | 0 | YES | 163.8 / 507 | {'200': 507} |
| wl1_runB | 1 | 70 s | 497 | 7.1 | **175.4** | 500 | 135.6 | 192.0 | 219.2 | 0 % | 0 | YES | 175.4 / 497 | {'200': 497} |
| wl5_runA | 5 | 70 s | 1346 | 19.23 | **327.8** | 1000 | 255.5 | 441.8 | 492.0 | 0 % | 0 | YES | 327.8 / 1346 | {'200': 1346} |
| wl5_runB | 5 | 70 s | 1325 | 18.93 | **328.0** | 1000 | 259.4 | 435.8 | 568.0 | 0 % | 0 | YES | 328.0 / 1325 | {'200': 1325} |
