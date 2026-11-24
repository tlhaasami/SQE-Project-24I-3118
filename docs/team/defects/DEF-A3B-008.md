# DEF-A3B-008: Backend lockfile pins vulnerable transitive packages (pillow 12.3.0, brotli 1.2.0, pyasn1 0.6.4)

| Field | Value |
|---|---|
| Component | `backend/uv.lock` (exported to `docs/team/results/area3b_raw/deps/backend_requirements_uv_export.txt`): `pillow==12.3.0` (via weasyprint, `backend/pyproject.toml:98`), `brotli==1.2.0` (via fonttools <- weasyprint), `pyasn1==0.6.4` (via pyasn1-modules <- google-auth) |
| Found by | Area 3b dependency audit, pip-audit 2.10.1 (PyPI/OSV advisory data), 2026-11-24 18:45 UTC |
| Requirement / rule | Security quality criterion: no known High-severity advisory in runtime dependencies |
| Severity | **Minor for the Leads workflows / Major for the product**: none of the three packages is on the W1/W2 code path (no image, PDF or ASN.1 decoding in lead create/convert), but they run in the same backend process (invoice PDF rendering with weasyprint/Pillow, Google sign-in with google-auth) |
| Priority | Medium |
| Status | Open |
| Triage decision | Accept: bump in a dependency PR (`uv lock --upgrade-package pillow --upgrade-package brotli --upgrade-package pyasn1`) |
| Pareto category | Vulnerable / outdated dependency |
| Linked risk | **R-08** Known-vulnerable third-party components (`docs/team/mgmt/03_risk_register.md`) |

## Evidence (raw: `pip_audit_backend.json`, `pip_audit_backend_stdout.txt`)

`Found 48 known vulnerabilities in 3 packages` among 95 pinned packages checked (runtime + dev group of `uv.lock`).

| Package | Version | Advisories | Fix version | Examples | Likely impact |
|---|---|---|---|---|---|
| pillow | 12.3.0 | 42 | 13.0.0 | PYSEC-2026-4327 (CVE-2026-112394) raw decoder over-read; GHSA-4rr5-89j8-mwwm libtiff use-after-free; GHSA-78g4-xqwv-q3g8 bundled libopenjp2 heap overflow; many DoS (PDF/GIF/BMP decoders) | Memory corruption / DoS when the server decodes an attacker-supplied image (e.g. an uploaded logo rendered into an invoice PDF) |
| brotli | 1.2.0 | 2 (PYSEC-2026-4322/4323, CVE-2026-111497) | 1.2.1 | out-of-bounds write in the decoder | Only when decompressing untrusted Brotli data (fonttools WOFF2 in PDF rendering) |
| pyasn1 | 0.6.4 | 4 (CVE-2026-119194..119197) | 0.6.5 | CPU/memory DoS decoding crafted BER/DER | Google OAuth token handling path; DoS |

All other 92 packages, including the ones on the W1/W2 path (Django 6.1.2, djangorestframework, djangorestframework-simplejwt, psycopg, django-cors-headers, celery/kombu/redis), had **no known vulnerability** at audit time (verified control).

## Root cause

Transitive dependencies are locked and not refreshed; no audit step in CI.

## Corrective action

`cd backend && uv lock --upgrade-package pillow --upgrade-package brotli --upgrade-package pyasn1`, rebuild the image, rerun the team suites and pip-audit.

## Preventive action

Same as DEF-A3B-007: pip-audit in CI (fail on fixable High), scheduled dependency updates.
