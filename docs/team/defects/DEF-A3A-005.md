# DEF-A3A-005: Every signed-in page sends Google Analytics beacons (upstream property) with record URLs

| Field | Value |
|---|---|
| Component | `frontend/src/app.html` lines 11-20 (hard-coded `gtag.js?id=G-JNWHD22PPN`, `gtag('config', 'G-JNWHD22PPN')`) |
| Found by | Area 3a, request log of the Playwright exploration of the edit screen (2026-11-24): `POST https://www.google-analytics.com/g/collect?...tid=G-JNWHD22PPN...&dl=http%3A%2F%2Flocalhost%2Fleads%2F87df1098-...%2Fedit&en=page_view` and `en=scroll` |
| Requirement / rule | Privacy / data minimisation for a self-hosted CRM (no third-party transfer of usage data without consent); not covered by an FR |
| Severity | Major (privacy: every page view of a self-hosted install, including lead UUIDs in the URL, goes to an analytics property the operator does not own, without consent) |
| Priority | Medium (P2) |
| Status | Closed: Duplicate of DEF-A3B-003 (test-management triage 2026-11-25; Area 3b confirmed the same Google Analytics snippet in the ZAP passive scan and logged it with the Google Fonts SRI issue). Originally: open, handed to Area 3b |
| Triage decision | Accept; proposed fix: remove the snippet or load it only when an operator-provided env var (e.g. `PUBLIC_GA_ID`) is set, plus a consent banner |
| Pareto category | Privacy / third-party script |
| Linked risk | **R-13** Confidential lead data disclosed (third-party scripts, debug pages) (`docs/team/mgmt/03_risk_register.md`) |
| FR / BR | none (non-functional) |

## Steps to reproduce

1. Sign in, open `/leads/<id>/edit` in Chromium with request logging (`page.on('request')`).
2. Observe POSTs to `https://www.google-analytics.com/g/collect` with `tid=G-JNWHD22PPN` and `dl=` = the page URL (contains the lead id).

## Expected

No request to third-party analytics unless the operator configured it.

## Actual

Two beacons per page view (`page_view`, `scroll`) from the first load of every screen (observed on `/leads/<id>/edit`). Lighthouse best-practices still scores 100 (it does not flag analytics), so this was found only by the request log.

## Root cause

The upstream project's own analytics tag is part of the shared HTML template, so every self-hosted copy inherits it.
