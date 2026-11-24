# DEF-A3B-003: Every CRM page loads Google Analytics (upstream property G-JNWHD22PPN) and Google Fonts without SRI

| Field | Value |
|---|---|
| Component | `frontend/src/app.html:5-20` (preconnect + stylesheet `fonts.googleapis.com`, `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN">` and `gtag('config', 'G-JNWHD22PPN')`), rendered on every page incl. `/leads/<id>` and `/leads/<id>/edit` |
| Found by | Area 3b OWASP ZAP passive scan: "Cross-Domain JavaScript Source File Inclusion" (plugin 10017, Low) and "Sub Resource Integrity Attribute Missing" (plugin 90003, Medium) on the W1/W2 pages; confirmed in source |
| Requirement / rule | Confidentiality of lead data (PII) and least privilege for third-party code |
| Severity | **Major (Medium risk)**: a self-hosted CRM sends page views of authenticated pages (URLs with lead ids, page titles, client IP, browser data) to a Google Analytics property that belongs to the upstream project, not to the operator; third-party script runs with full DOM access to lead PII and, with no CSP (DEF-A3B-001), nothing limits it |
| Priority | Medium |
| Status | Open |
| Triage decision | Accept; remove or make opt-in by configuration. Master record for the Google Analytics finding: DEF-A3A-005 (Area 3a, same snippet) is closed as its duplicate |
| Pareto category | Security configuration / third-party components |
| Linked risk | **R-13** Confidential lead data disclosed (third-party scripts, debug pages) (`docs/team/mgmt/03_risk_register.md`) |

## Steps to reproduce

`bash scripts/team/run_security.sh`; see `zap_alerts_summary.md` (rows 10017 and 90003) and `zap_urls_seen.json`; or open any page source (`view-source:http://localhost:5181/leads`).
(Our runs were on localhost; we did not measure what Google receives, which would require observing third-party traffic - not done.)

## Expected

No third-party script on authenticated pages unless the operator configures one; third-party resources pinned with `integrity` or self-hosted.

## Actual

The tag and the font stylesheet are hard-coded in the HTML template for every install.

## Root cause

The template of the vendor's hosted SaaS (bottlecrm.io analytics) is shared with the open-source self-hosted build.

## Corrective / preventive action

Remove the gtag block or render it only when `PUBLIC_GA_ID` is set; self-host the fonts; add a CSP that lists allowed script origins (DEF-A3B-001); add a check in CI that `app.html` contains no third-party `<script src>`.
