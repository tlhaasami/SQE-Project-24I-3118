# Area 1: SonarQube static analysis (metrics, risks, quality gate)

## 1. How it was run (real run, 2026-11-25)

| Item | Value |
|---|---|
| Server | SonarQube Community Build **26.11.0.134175**, Docker image `sonarqube:community` (`docker-compose.sonar.yml`, compose project `area1-sonar`, embedded H2 DB) |
| Scanner | `sonarsource/sonar-scanner-cli:latest` container on network `area1-sonar-net`, repo bind-mounted at `/usr/src` |
| Script | `bash tools/sonar/run_sonar.sh` (server up, admin password, token, gate via `tools/sonar/setup_gate.py`, 2 scans, export via `tools/sonar/export_metrics.py`, CC probe, gate verdict). `PY=python` on Windows. |
| Projects | **`sqe-crm-backend`**: whole `backend/` (414 Python + template files analysed; excluded: migrations, upstream tests, static, seed scripts) with `tests/team` as test code; **`sqe-crm-leads-scope`**: only the 7 business-logic files of the scope document; **`area1-cc-probe`**: per-function complexity probe (section 4) |
| Coverage import | our unit-suite coverage.py Cobertura XML over the whole backend (`--cov=/app --cov-branch`), paths normalised by `tools/sonar/normalize_coverage.py` → `docs/team/results/area1_coverage_sonar.xml`; scanner log: "Parsing report ... area1_coverage_sonar.xml" |
| Quality profile | SonarQube 26 default **"Sonar way core"** (232 Python rules) |
| Durations | backend scan 8 min 25 s (first) / 4 min 27 s, scope scan 4 min 14 s / 3 min 58 s (Windows bind mount) |
| Raw evidence | `docs/team/results/area1_sonar_metrics.json` (summary), `docs/team/results/area1_raw/sonar/` (API dumps `measures_*`, `measures_tree_*`, `issues_*`, `hotspots_*`, `gate_*.json`, scanner logs, console logs), screenshots `area1_raw/sonar/screenshots/01..09_*.png` (Playwright/Chromium, `tools/sonar/screenshots.mjs`) |

Scanner warnings worth knowing: "make sure to run the analysis inside a git repository" (git inside the scanner container did not accept the bind-mounted repo, so SCM blame was not used; it does not affect any metric below), a frontend `tsconfig.json` reference not resolved (frontend is not in `sonar.sources`), two webforms template files not parseable as JS.

## 2. Metrics

| Metric | Whole backend (`sqe-crm-backend`) | Business-logic scope (`sqe-crm-leads-scope`) |
|---|---|---|
| Lines of code (ncloc) / files / functions | 69 904 / 420 / 2 922 | 734 / 7 / 35 |
| Cyclomatic complexity (sum) | 10 550 | 131 |
| Cognitive complexity (sum) | 9 837 | 114 |
| Duplicated lines density / blocks | 1.5 % / 80 blocks (1 516 lines) | 0.0 % / 0 |
| Code smells | 18 | 1 (in test code, see below) |
| Bugs | 18 | 0 |
| Vulnerabilities | 160 | 0 |
| Security hotspots | 0 (see note) | 0 |
| Coverage (line / branch) | 31.1 % (38.9 % / 4.0 %) | 86.2 % (87.6 % / 81.7 %) |
| Technical debt (sqale_index) / debt ratio | 250 min / 0.0 % | 10 min / 0.0 % |
| Maintainability rating | **A** | **A** |
| Reliability rating | **C** (worst bug MAJOR) | **A** |
| Security rating | **D** (CRITICAL vulnerabilities) | **A** |
| Security review rating | A | A |
| Quality gate | OK (Sonar way, no conditions failing) | **OK** (Area1 Leads Gate, 8 conditions evaluated) |

Per in-scope file (cyclomatic / cognitive / coverage from Sonar): `services.py` 34 / 38 / 100 %, `serializer.py` 42 / 25 / 79.5 %, `permissions.py` 21 / 14 / 51.7 %, `updates.py` 17 / 23 / 100 %, `source_rules.py` 10 / 10 / 100 %, `access.py` 7 / 4 / 100 %, `workflow.py` 0 / 0 / 100 %.

## 3. What each metric says about quality and risk

**Complexity.** 10 550 cyclomatic over 2 922 functions ≈ 3.6 per function on average, but concentrated: in the Leads module `lead_views.py` (104 / cognitive 168), `intake_presets.py` (134 / 171), `csv_import.py` (124 / 136), `intake.py` (108 / 109). In our scope, `convert_lead_to_account` (cyclomatic 23, cognitive 29) and `update_lead` (15 / 22) are above the usual cognitive threshold of 15. Cyclomatic complexity is a lower bound on the number of tests for branch coverage, and high cognitive complexity predicts defects from misunderstanding: those two functions needed the largest decision tables and held 55 of the 73 surviving mutants of the first mutation run. Risk: changes to conversion / update logic are the most likely to regress; they are the ones the mutation gate protects most.

**Cognitive vs cyclomatic.** Where cognitive > cyclomatic (`update_lead`, `convert_lead_to_account`, `lead_views.py`) the code is nested; where cognitive < cyclomatic (`serializer.py`, `access.py`) it is flat guard clauses. Details and the hand calculation: `area1_cc_handcalc.md`.

**Duplication.** 1.5 % overall is low; the duplicated blocks in Leads are in views (`lead_interactions.py` 5.9 %, `lead_views.py` 3.4 %, `kanban_views.py` 2.9 %), i.e. HTTP glue copied between endpoints, not business rules (scope: 0 %). Risk: a fix applied to one copy of view code and not the other (the docstrings of `access.py`/`accounts/access.py` describe exactly such historic drift).

**Code smells (18) and technical debt (250 min, ratio 0.0 %, rating A).** Very low because the default 26.x profile "Sonar way core" is small (232 rules; it does not include S3776 cognitive complexity or S1541). The real smells: `python:S3516` "method always returns the same value" (5, BLOCKER: `sentry_scrub.py`, `portal_auth_views.py`, `opportunity/models.py:791`, `webforms/service.py`), `python:S1845` name clashes (2), `python:S1313` hard-coded IP in `webhooks/ssrf.py` (1, an SSRF block-list, intended), `python:S8786` super-linear regexes (9: `cases/inbound/*.py`, CSV importers; a ReDoS-type performance risk on attacker-supplied e-mail text). The only smell in the scope project is in test code (`tests/team/security/session_controls.spec.ts:74`, "Add at least one assertion", owned by the security area; reported to them, not changed by Area 1). Maintainability A here means "little debt by this rule set", not "easy to change" (see complexity).

**Bugs (18, reliability C).** 17 are accessibility/HTML rules on e-mail and PDF templates (`Web:S5254` missing `lang`, `Web:PageWithoutTitleCheck`, `Web:S5256` table headers), including the Leads template `leads/templates/leads/enquired_again_email.html:6` (2 bugs). One Python bug: `python:S5855` redundant regex alternative in `cases/inbound/text.py:142`. None is in the W1/W2 business logic. Risk: low functional impact; e-mail accessibility issues relate to the usability/accessibility area.

**Vulnerabilities (160, security D) and hotspots (0).** In SonarQube 26 the former hotspot rules are reported as vulnerabilities, and the hotspot metric is marked "Deprecated" in the UI (screenshot 01). Triage of the 160:
* 153 × `python:S2245` (pseudo-random generator) in `common/management/commands/seed_data.py` (84) and `invoices/seed.py`-style demo-data code (69): **false positive for security** (demo data, not tokens or secrets).
* `python:S4830` CRITICAL `cases/inbound/sns.py:81` "enable certificate validation": `HTTPSHandler(context=ssl.create_default_context())` validates certificates by default → **false positive**.
* `python:S4790` CRITICAL `cases/inbound/sns.py:201` SHA-1: required by AWS SNS signature version 1 (the code also supports version 2 / SHA-256) → **accepted protocol constraint**.
* `python:S2068` `crm/settings.py:170` hard-coded password: `os.environ.get("DBPASSWORD", "postgres")` → **real configuration risk**: a production deployment that forgets `DBPASSWORD` silently uses the default (unlike `SECRET_KEY`, which is enforced outside dev). Recommendation: fail fast like `SECRET_KEY`.
* `python:S5332` `webhooks/events.py:392` plain HTTP, `Web:S5247` disabled auto-escaping in `webforms/templates/webforms/submission_email.html:7`, `Web:S5725` (2) missing SRI on external scripts: worth review by the security area.
None is in the Leads module or the scope; the security rating D is driven by the two CRITICAL findings, both of which our triage classifies as non-exploitable.

**Coverage.** Whole backend 31.1 % comes from our *unit* suite only (imports execute module-level code, hence line 38.9 % but branch 4.0 %); upstream tests are not ours and API/e2e tests run against the live server (no coverage collected). Scope 86.2 % (Sonar) vs 100 % (coverage.py, `area1_coverage_scope_term.txt`): Sonar measures *whole files*; the 13.8 % gap is exactly the out-of-scope classes of `serializer.py` (kanban/pipeline serializers) and `permissions.py` (DRF permission classes) that `coverage_scope.cfg` excludes (justified in `area1_uncovered_justification.md`). Per file, every fully in-scope file shows 100 % in Sonar too.

## 4. Per-function complexity (probe)

`area1_sonar_function_complexity.md`: a probe profile with S1541 (cyclomatic, threshold 1) and S3776 (cognitive, threshold 0) turns every function into an issue carrying its value. `validate_status` = cyclomatic 4 / cognitive 3 (hand calculation 4, `area1_cc_handcalc.md`).

## 5. Quality gate "Area1 Leads Gate" (applied to `sqe-crm-leads-scope`)

Created by `tools/sonar/setup_gate.py`; last evaluation: **OK** (`area1_raw/sonar/gate_scope.json`, screenshot 08).

| Condition | Threshold | Measured | Justification from evidence |
|---|---|---|---|
| bugs | > 0 fails | 0 | the business logic is bug-free today; any new Sonar bug in the rules code is a regression |
| vulnerabilities | > 0 fails | 0 | same; scope handles authorisation (BR-02), a vulnerability there is a high risk |
| reliability / security / maintainability rating | worse than A fails | A / A / A | measured A for all three; keeps the gate at the measured level |
| security_hotspots_reviewed | < 100 % fails | (no hotspots) | any new hotspot must be reviewed before merge |
| duplicated_lines_density | > 3 % fails | 0.0 % | Sonar way default (3 %); duplication of rule code was the root cause of the historic access-check drift |
| coverage (overall, Sonar) | < 85 % fails | 86.2 % | measured floor rounded down: the in-scope files are whole files incl. out-of-scope classes, so 100 % is not attainable in Sonar's per-file view; the exact 100 % statement+branch gate on the scope is enforced by coverage.py in the `unit-coverage` job |
| new_violations, new_coverage (< 100 %), new_duplicated_lines_density, new_security_hotspots_reviewed | SonarQube "Clean as You Code" defaults (new_coverage tightened from 80 to 100) | 0 new violations | evaluated from the second analysis on (first analysis has no new-code period) |

**CI use.** `.github/workflows/pr-quality-gate.yml` job `sonarqube` starts the same SonarQube container inside the job, runs `tools/sonar/run_sonar.sh` with `GATE_ONLY=1`, and the script exits 1 unless `api/qualitygates/project_status` of `sqe-crm-leads-scope` is `OK`; `merge-gate` needs this job. Because the server is ephemeral, each CI run is a *first* analysis: only the overall-code conditions apply there, and no `SONAR_TOKEN` secret is required (a token is minted at run time). The new-code conditions apply to the persistent local server (as in the run above). Alternative documented for the human: SonarCloud with a `SONAR_TOKEN` secret would keep history and evaluate new-code conditions on PRs.

**Honest statement of the new-code weakness and the compensating control (review fix F5 iv, 2026-11-25).** In CI the gate is evaluated on an *ephemeral* server, so every CI analysis is the project's first analysis and SonarQube has no new-code period: the four new-code conditions above (new_violations, new_coverage, new_duplicated_lines_density, new_security_hotspots_reviewed) are **not applied in CI**; only the overall-code conditions decide there. A green "Area1 Leads Gate" in CI therefore means "the whole scope meets the overall thresholds", not "the PR's new code meets the new-code thresholds". Two controls compensate:

1. `tools/sonar/check_scope_metrics.py`, called by `tools/sonar/run_sonar.sh` after the gate (step 8), reads the scope project's measures directly from `api/measures/component` and fails the job unless **bugs = 0, vulnerabilities = 0, security_hotspots = 0, reliability / security / maintainability rating = A, duplicated_lines_density <= 3 %, coverage >= SCOPE_COVERAGE_MIN**. This does not depend on how the gate was configured or which conditions SonarQube chose to evaluate; its JSON verdict is written to `area1_raw/sonar/scope_metrics_check.json`.
2. New-code *coverage* is enforced more strictly outside Sonar: the `unit-coverage` job fails below 100 % statement and branch coverage of the scope (coverage.py), so any new uncovered line in the scope blocks the PR regardless of Sonar.

Server and scanner images are pinned by digest (`docker-compose.sonar.yml`: SonarQube Community Build 26.11.0.134175, `sonarqube@sha256:7b2296713a92...`; `run_sonar.sh`: SonarScanner CLI 8.5.0.16571, `sonarsource/sonar-scanner-cli@sha256:8bb84373f003...`), so CI analyses with exactly the versions measured here. The values measured after the scope extension and the floor derived from them (76 %) are in section 6.

## 6. Re-scan after the review fixes (2026-11-25)

Same server version (26.11.0.134175, now pinned by digest), same gate, scope project extended by `backend/leads/views/lead_views.py` (F1). Coverage input: the whole-backend XML of the final unit suite (433 tests). Raw: `area1_raw/sonar/run_sonar_console_review.txt` (full run incl. CC probe), `run_sonar_console_review_gate76.txt` (gate + metric check re-evaluated with the derived floor), `scope_metrics_check.json`, `gate_scope.json`, `area1_sonar_metrics.json`; the pre-fix values are kept in `area1_raw/review_fixes/before_review_fixes/`.

| Metric (scope project) | Before review fixes (7 files) | After (8 files) |
|---|---|---|
| ncloc | 734 | 1 685 |
| cyclomatic / cognitive | 131 / 114 | 235 / 282 |
| bugs / vulnerabilities / hotspots | 0 / 0 / 0 | 0 / 0 / 0 |
| code smells | 1 | 1 |
| duplication | 0.0 % | 1.6 % |
| ratings reliability / security / maintainability | A / A / A | A / A / A |
| coverage (Sonar, whole files) | 86.2 % | **76.4 %** |
| gate "Area1 Leads Gate" | OK | **OK** |
| explicit metric check (`check_scope_metrics.py`) | (did not exist) | **PASS** |

Whole backend (reported only): coverage 31.1 % -> 31.6 %, everything else unchanged (69 904 ncloc, 18 bugs, 160 vulnerabilities, gate OK).

**New coverage floor: 76 %** (`SCOPE_COVERAGE_MIN`, workflow env and `run_sonar.sh` default; was 85 %). Evidence: Sonar measures *whole files*, and `lead_views.py` is now in the scope project as a whole file; its read side (list, totals, detail context, comment upload: 138 statements, excluded from the unit scope as documented in `area1_uncovered_justification.md`) is not executed by unit tests, so the Sonar figure dropped from 86.2 % to 76.4 % while coverage.py reports 100.00 % on the exact scope. The floor is the measured value rounded down: any PR that removes tests of the scope, or adds untested code to these 8 files, lowers it and fails both this check and the 100 % coverage.py gate. The 1.6 % duplication (under the 3 % limit) is the repeated custom-fields / id-list parsing in `put` and `patch` of `lead_views.py` (upstream code).
