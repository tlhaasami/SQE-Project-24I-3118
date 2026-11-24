# DEF-A3A-006: Lighthouse SEO 50: no meta description; pages blocked from indexing (`noindex`)

| Field | Value |
|---|---|
| Component | `frontend/src/routes/(app)/+layout.svelte` line 75 (`<meta name="robots" content="noindex" />`), `frontend/src/app.html` (no `<meta name="description">`) |
| Found by | Lighthouse 13.6.0 (desktop) SEO category on all three key screens, `meta-description` and `is-crawlable` failed, 2026-11-24 |
| Requirement / rule | Lighthouse SEO audits (brief, Section 3) |
| Severity | Trivial |
| Priority | Low (P4) |
| Status | Closed: Won't fix (`is-crawlable`: by design); Deferred (`meta-description`) |
| Triage decision | Rejected as a product defect for `is-crawlable`: the screens are authenticated CRM records and must not be indexed, `noindex` is intentional and correct. `meta-description` is harmless to add but has no user value behind a login; deferred. Both are reported as findings, not fixed. |
| Pareto category | SEO (not applicable to authenticated pages) |
| Linked risk | **R-10** UI not usable with keyboard / assistive technology or misleading (`docs/team/mgmt/03_risk_register.md`) |
| FR / BR | none |

## Evidence

`docs/team/results/area3a_lighthouse_before_{create,detail,edit}.report.json`: `audits["is-crawlable"]` item `<meta name="robots" content="noindex" />`; `audits["meta-description"]` "Document does not have a meta description". SEO score 50 on all three screens before and after the accessibility fix.
