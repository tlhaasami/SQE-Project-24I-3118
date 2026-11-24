# k6 results - POST /api/leads/ (steady window only)

Generated 2026-11-25T00:36:22 from the raw files in this folder.

| Run | VUs | Steady window | Requests | Req/s | p95 (ms) | p95 limit | Median | p99 | Max | Unexpected failures | Expected 400 dup. | Meets limits | Raw-points p95 / count | Status codes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wl1_runA | 1 | 70 s | 237 | 3.39 | **441.7** | 500 | 279.9 | 520.9 | 667.4 | 0 % | 0 | YES | 441.7 / 237 | {'200': 237} |
| wl1_runB | 1 | 70 s | 293 | 4.19 | **288.4** | 500 | 241.3 | 335.7 | 527.2 | 0 % | 0 | YES | 288.4 / 293 | {'200': 293} |
| wl5_runA | 5 | 70 s | 589 | 8.41 | **793.2** | 1000 | 586.3 | 1032.6 | 1262.7 | 0 % | 0 | YES | 793.2 / 589 | {'200': 589} |
| wl5_runB | 5 | 70 s | 711 | 10.16 | **649.8** | 1000 | 479.8 | 794.2 | 867.5 | 0 % | 0 | YES | 649.8 / 711 | {'200': 711} |
