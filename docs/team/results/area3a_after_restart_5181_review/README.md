# Accessibility re-run on the restarted stack (:5181), review fix G3 (2026-11-25)

Why: the "after" numbers in `../area3a_a11y_compare.md` came from a second dev server on :5190, while "before" was measured on the stack's :5181. This folder holds an **after** run on the same host/port as **before** (http://localhost:5181, the stack's frontend container after its frontend-only restart, which serves fix `36e7a6a`), so before vs after is like for like.

Commands (from `tests/team/e2e`, existing tooling, unchanged except the output location):

```bash
A11Y_LABEL=after_restart_5181 A11Y_OUT=<repo>/docs/team/results/area3a_after_restart_5181_review \
  npx playwright test specs/a11y_axe.spec.ts                       # axe_console.txt: 3 passed
LH_OUT=<repo>/docs/team/results/area3a_after_restart_5181_review \
  node tools/lighthouse_run.mjs after_restart_5181                  # lighthouse_console.txt: rc=0
A11Y_RUNS="before=docs/team/results,after_restart_5181=docs/team/results/area3a_after_restart_5181_review" \
  A11Y_COMPARE_OUT=area3a_a11y_compare_5181_like_for_like node tools/a11y_merge.mjs
```

Result (raw: `area3a_lighthouse_after_restart_5181_*.report.{json,html}`, `area3a_lighthouse_after_restart_5181_summary.json`, `area3a_axe_after_restart_5181_*.{json,html}`; comparison `../area3a_a11y_compare_5181_like_for_like.{md,json}`):

| Screen | LH a11y before (:5181) -> after (:5181) | Best practices | SEO | axe rules / nodes before -> after |
|---|---|---|---|---|
| create | 93 -> 100 | 100 -> 100 | 50 -> 50 | 3 / 18 -> 0 / 0 |
| detail | 94 -> 100 | 100 -> 100 | 50 -> 50 | 3 / 12 -> 0 / 0 |
| edit | 93 -> 100 | 100 -> 100 | 50 -> 50 | 3 / 17 -> 0 / 0 |

`<main>` verified: axe `landmark-one-main` and `region` are in `passes` on all three screens and Lighthouse audit `landmark-one-main` scores 1 (every report's `finalDisplayedUrl` is the requested :5181 screen, not `/login`). The remaining 2 Lighthouse findings per screen are the SEO audits `meta-description` and `is-crawlable` (DEF-A3A-006). Same numbers as the earlier "after (:5190)" run (`../area3a_lighthouse_after_*`), which is kept.

Lighthouse 13.6.0, HeadlessChrome 156, desktop preset; run 2026-11-25 03:17-03:21 +0500 while another workstream's mutation-testing container was running (only accessibility / best-practices / SEO categories, which do not depend on timing).
