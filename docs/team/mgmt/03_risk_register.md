# 03 Risk register

> **Retrospective document.** This register was first written on 2026-11-25 (commit `688a4c3`, 02:00 +05:00), **after** all test execution, from the test basis, the code and the results; it was updated after the teacher-review fixes (2026-11-25). No risk register existed before the tests. The inherent scores are therefore a reconstruction of what the risk would have been judged before testing (from the test basis and code complexity), not a record of a judgement made at that time, and hindsight bias cannot be excluded. Reasons it was written afterwards: the project was executed in one compressed, AI-assisted session in which the workstream briefs (`prompts/02..05`) were the only planning artefacts (`01_test_plan.md`, document status).

Source of truth: `docs/team/mgmt/03_risk_register.csv` (scores, technique, evidence, residual). The register tables in section 2 are **generated** from the CSV and the defect records by `python scripts/team/build_mgmt_artifacts.py` (do not edit them by hand). Linked defects come from the `Linked risk` field of every `docs/team/defects/DEF-*.md` (all 37 records carry an R-id). Picture: `img/risk_matrix.png` (inherent and residual side by side).

## 1. Scales, matrix thresholds and what the level decides

| Likelihood (L) | Meaning | Impact (I) | Meaning |
|---|---|---|---|
| 1 | rare: needs an unusual combination | 1 | cosmetic, no user effect |
| 2 | unlikely | 2 | minor inconvenience, workaround obvious |
| 3 | possible: plausible in normal use or with one fault | 3 | a user task fails or data quality degrades, recoverable |
| 4 | likely: ordinary inputs/conditions trigger it | 4 | wrong or lost business data, security weakness, availability loss |
| 5 | almost certain / observed on every run | 5 | irreversible wrong state, data leak across users/orgs |

Score = L x I. **Low 1-4, Medium 5-9, High 10-15, Critical 16-25.** Inherent scores were reconstructed from the test basis and code complexity (SonarQube: `convert_lead_to_account` cyclomatic 23 / cognitive 29, `update_lead` 15 / 22, `LeadDetailView.patch` 22 / 44; `results/area1_sonar_analysis.md`, `area1_sonar_function_complexity.md`); residual scores use the observed results (open defects raise or keep L, passing evidence lowers it).

| Level | Technique and depth required for **product** risks (applied in the register below) |
|---|---|
| Critical | All applicable techniques at maximum depth at >= 3 levels: white-box 100 % statement + branch, state transition (all pairs), decision tables, MCC/MC-DC where >= 3 conditions, mutation with targeted mutants and rule operators (CI-gated), API EP/BVA + read-back, e2e main/alternative/exception flows, recovery |
| High | >= 2 test levels; systematic black-box (EP, 3-point BVA, decision table) + one dedicated tool (axe/Lighthouse, ZAP, audit, k6, failure injection) |
| Medium | one level, targeted cases + tool scan or contract check |
| Low | review / smoke |

**Project risks** (R-14..R-18) are not treated with test techniques: each has a **mitigation** (reduces likelihood or impact now) and a **contingency** (what is done if it happens), table 2.3.

## 2. Register

<!-- BEGIN GENERATED REGISTER (build_mgmt_artifacts.py) -->

### 2.1 Product risks: assessment

| ID | Risk and description | Linked FR/BR | L | I | Inherent | Residual L x I | Residual |
|---|---|---|---|---|---|---|---|
| **R-01** | **Conversion done wrongly**: A lead is converted unintentionally, twice, wrongly refused, or with altered data; conversion is irreversible (BR-03) and creates Account/Contact/Opportunity from the shared Lead | FR-08, FR-10, FR-11, BR-02b, BR-03 | 4 | 5 | 20 Critical | 4 x 5 | 20 Critical |
| **R-02** | **Access-control leak**: A USER reads, changes, converts or deletes a lead of another user or org (BR-02a, RLS) | FR-03, FR-12, FR-13, BR-02a | 3 | 5 | 15 High | 1 x 5 | 5 Medium |
| **R-03** | **Invalid data accepted**: Values outside the rules are stored (limits, status enum, source keys) or a lead ends up outside the 5-state machine | FR-04, FR-06, FR-07, BR-01, BR-03 | 4 | 3 | 12 High | 3 x 2 | 6 Medium |
| **R-04** | **Duplicate leads**: Repeated or concurrent create requests store two leads with the same e-mail in one org (BR-04) | FR-05, BR-04 | 3 | 4 | 12 High | 1 x 4 | 4 Low |
| **R-05** | **HTTP 500 on malformed input**: A malformed body (wrong JSON type, wrong field type) crashes the endpoint instead of a 400 | FR-01, FR-09 | 4 | 3 | 12 High | 4 x 3 | 12 High |
| **R-06** | **Partial write / dependency outage**: A failure part-way through a write (DB error, broker down, long derived value) leaves an incomplete lead, commits a change the client was told failed, or misleads the user | FR-01, FR-09, FR-13, BR-04 | 3 | 5 | 15 High | 3 x 5 | 15 High |
| **R-07** | **Security misconfiguration**: W1/W2 screens served without CSP / X-Frame-Options / nosniff (clickjacking of Convert), CORS allow-all | FR-10 (Convert screen), NFR-SEC | 4 | 3 | 12 High | 4 x 3 | 12 High |
| **R-08** | **Vulnerable dependencies**: Known-vulnerable packages in the runtime path of W1/W2 | NFR-SEC | 4 | 3 | 12 High | 4 x 3 | 12 High |
| **R-09** | **Authentication / session weaknesses**: Unauthenticated access, confusing auth errors, cookies outliving tokens | FR-02 | 3 | 3 | 9 Medium | 2 x 3 | 6 Medium |
| **R-10** | **Accessibility / usability barriers**: Keyboard and screen-reader users cannot complete W1/W2; UI misleads about data | FR-01, FR-08, FR-10, NFR-A11Y | 4 | 3 | 12 High | 2 x 3 | 6 Medium |
| **R-11** | **Performance under concurrency**: Create lead becomes too slow or fails when several members save at once | FR-01, NFR-PERF | 2 | 3 | 6 Medium | 1 x 3 | 3 Low |
| **R-12** | **Inconsistent API contract**: Clients misread responses: 5 error envelopes, HTML 404 for non-UUID ids, inconsistent blank handling | FR-02, FR-09, FR-12, BR-01 | 4 | 2 | 8 Medium | 4 x 2 | 8 Medium |
| **R-13** | **Confidential data disclosed**: Lead URLs/ids sent to an upstream Google Analytics property; debug pages with stack traces | NFR-SEC | 3 | 4 | 12 High | 4 x 4 | 16 Critical |

### 2.2 Product risks: treatment (technique and depth from the level), evidence, defects, residual note

| ID | Technique and depth | Evidence | Linked defects | Residual note |
|---|---|---|---|---|
| **R-01** | Critical -> maximum depth: unit state transition (all 25 pairs) + decision tables (converts C1-C8, refusal R1-R4, opportunity O1-O6) + MCC/MC-DC of the conversion precondition P on the real W2 request path (16 rows, 4 pairs, PATCH and PUT) + targeted mutants and rule operators (OP-STAT, OP-GUARD); API state transition (30) + DT-2 (8) + generated is_converted classes (JSON/form/multipart) + re-convert idempotency; e2e UC-02 AF1/AF2/EF1/EF2/EF4 + USAB-W2; recovery of conversion (3 test-double cases) | E01, E02, E03, E04, E05, E06 | A1-001 (Maj, fixed), A1-003 (Min, open), A1-004 (Maj, open), A2-009 (Min, open), A3A-004 (Min, open) | Raised after the review fixes: DEF-A1-001 (Major) is also triggered by JSON clients (strings "false"/"0", generated API cases) and DEF-A1-004 (Major, new) converts on PUT with a blank e-mail and no Contact; both open. Fix for DEF-A1-001 verified locally (ci_scenarios: 447 passed, 100 % on 493 stmts / 204 branches) but not merged; after both fixes L would drop to 1 (score 5, Medium) |
| **R-02** | High -> MCC 32 rows of the visibility decision V = O and (A or B or C or D) as the views use it, each as PATCH and DELETE, MC/DC pairs + SQL short-circuit proof; secondary has_lead_access 16 rows, may_delete_lead, is_org_admin, HasOrgContext H1-H6; API DT-1 8 rules x GET/PATCH/DELETE (24) + foreign-lead path cases; Playwright access matrix 12 checks (10 role decisions + 2 anonymous); RLS policy inspection | E02, E07, E08, E09 | A2-003 (Min, open) | 0 access leaks found; 0 surviving rule-operator mutants on the role conditions (OP-AUTH 39/39); only DEF-A2-003 (unknown assignee silently dropped, Minor) open. Gap: the access matrix has no denied case for ADMIN (EC-5 Partly); cross-org isolation rests on RLS inspection |
| **R-03** | High -> generated EP + 3-point BVA on every input (1041 cases, all run; before review fixes 958 / 725) for POST/PATCH/PUT; unit EP 84 + BVA 14; e2e EF3/EF4 boundary flows | E10, E11, E12 | A1-002 (Min, open), A2-004 (Min, open), A2-008 (Triv, open), A2-010 (Triv, open), A2-012 (Triv, open), A2-015 (Min, open), A2-018 (Min, open) | 7 open Minor/Trivial weaknesses (blank status x2, empty lead, website text, paging, custom_fields, form/multipart PUT clears is_active DEF-A2-018); no BR-01 limit is wrong |
| **R-04** | High -> unit DT E1-E5 + custom operators (case-sensitive, cross-org, self-colliding uniqueness); API repeated create (4 variants) + 6 concurrent creates; e2e UC-01-EF1, USAB-W1; perf runs count duplicate 400s | E03, E06, E13 | A2-016 (Triv, open) | 6 concurrent creates -> exactly 1 lead; 0 duplicate rejections in the 3 675 steady-window creates of perf run set 2; only message quality DEF-A2-016 (Trivial, now reproduced deterministically) |
| **R-05** | High -> generated wrong_type / malformed classes for every input; body-shape weakness tests; contract check on every response | E03, E14, E15 | A2-014 (Maj, open) | DEF-A2-014 (Major) open: a JSON array body gives 500 on POST/PATCH/PUT; nothing is written; tracked by strict xfail |
| **R-06** | High -> recovery tests with a test double at 5 failure points + real Postgres/Redis outage on an isolated stack; combined-boundary API cases | E16, E17, E18 | A2-001 (Maj, open), A3B-004 (Maj, open), A3B-005 (Min, open), A3B-006 (Maj, open) | 3 Major open (DEF-A2-001 partial PATCH commit, DEF-A3B-004 non-atomic create, DEF-A3B-006 broker hang) + DEF-A3B-005 (Minor) |
| **R-07** | High -> OWASP ZAP passive scan while Playwright runs both workflows; header/CORS checks SC-04/SC-05; source/config corroboration | E19, E20, E21 | A3B-001 (Maj, open), A3B-002 (Min, open) | DEF-A3B-001 (Major) and DEF-A3B-002 (Minor) open; fixes are configuration only |
| **R-08** | High -> pip-audit 2.10.1 on 95 pinned backend packages; pnpm audit on 419 frontend packages; reachability triage per advisory | E22, E23, E24 | A3B-007 (Maj, open), A3B-008 (Min, open) | 5 High + 6 Moderate npm advisories (SvelteKit 3.0.1, follow-redirects 1.16.0) on the UI server path; 48 backend advisories in 3 packages off the W1/W2 path; patches exist |
| **R-09** | Medium -> API auth tests (6 credential variants x 6 operations = 36); cookie attribute checks SC-01..03; anonymous access checks AC-11/12 | E03, E21, E08 | A2-002 (Min, open), A3B-009 (Min, open) | No unauthenticated access found; DEF-A2-002 (403 not 401) and DEF-A3B-009 (cookie lifetime) open, Minor |
| **R-10** | High -> axe-core full scan + Lighthouse on the 3 key screens before/after; keyboard-only task test USAB-W1 (tab order + Enter submit); error-recovery tests USAB-W1/W2 | E25, E26, E27 | A3A-001 (Min, fixed), A3A-002 (Maj, fixed), A3A-003 (Maj, fixed), A3A-006 (Triv, won't fix) | 3 a11y/UI defects fixed and verified (axe 0 violations, Lighthouse a11y 100 on 3 screens); other screens not audited; DEF-A3A-006 SEO won't fix |
| **R-11** | Medium -> k6 OSS: 1 VU x2 and 5 VUs x2, 70 s steady window, targets committed before the first run (f612b3e); repeated on a quiet machine (run set 2) | E28, E29, E30 | none | Run set 2 (quiet machine, result of record): p95 163.8 / 175.4 ms (1 VU, limit 500), 327.8 / 328.0 ms (5 VUs, limit 1000), 0 % failures; run set 1 (contended, superseded) was also within limits (max 441.7 / 793.2 ms); measured on the dev server (runserver, DEBUG) |
| **R-12** | Medium -> contract check (status + JSON schema) on every API response against openapi/leads_api.yaml | E07, E31 | A2-005 (Min, open), A2-006 (Triv, open), A2-011 (Triv, open) | Documented in the team spec; 3 Minor/Trivial records open |
| **R-13** | High -> ZAP passive scan of every W1/W2 request, source review of app.html; error responses inspected in API tests | E32, E33, E34 | A2-017 (Min, open), A3A-005 (Maj, dup), A3B-003 (Maj, open) | GA snippet confirmed on every page (DEF-A3B-003 Major; DEF-A3A-005 its duplicate); DEBUG pages are environment-only (DEF-A2-017) |

### 2.3 Project risks: mitigation and contingency (not test techniques)

| ID | Risk and description | L | I | Inherent | Mitigation and contingency | Evidence | Residual | Residual note |
|---|---|---|---|---|---|---|---|---|
| **R-14** | **Inaccurate test basis**: Upstream docs and OpenAPI do not match the API, so expected results or generated data could be wrong | 4 | 3 | 12 High | **Mitigation:** every FR/BR verified against the running API (52 checks, 0 FAIL); own OpenAPI written and validated; doc/code discrepancies recorded as defects. **Contingency:** where documents and code disagree, code + live behaviour is the test basis and a defect record is raised | E35, E36 | 2 x 3 = 6 Medium | Test basis = code + live behaviour; DEF-A2-007 and DEF-A2-013 logged |
| **R-15** | **Solo resource and compressed schedule**: One person owns areas 1, 2, 3 and test management; the work was AI-assisted and executed in one evening; every component is examined in the viva | 4 | 5 | 20 Critical | **Mitigation:** parallel AI workstreams with written briefs; AI-use record; verification checklist with expected numbers and viva prep per area (09, 10); three teacher-agent reviews and a review-fix round. **Contingency:** if the student cannot verify an artefact before the deadline, remove it or mark it unverified rather than submit it as understood; ask the instructor about the solo arrangement early | E37, E38, E39 | 3 x 5 = 15 High | Open until the student has re-run and understood every artefact (09 s.5/s.6; demonstrated in the viva) |
| **R-16** | **Tool / environment problems**: Windows + Docker Desktop bind mount (no hot reload, CRLF scripts, slow scans), ~50-90 KB/s network (1.5 h first build, slow image pulls), host CPU shared between workstreams | 5 | 3 | 15 High | **Mitigation:** .gitattributes LF, pnpm retries, second dev server :5190, isolated compose projects (perf, CI dry runs), mutation in Linux containers, waits logged with 0 effort. **Contingency:** repeat any measurement taken under contention on a quiet machine and keep the first run labelled (done for k6: run set 2) | E40, E39, E27, E41 | 3 x 2 = 6 Medium | Worked around and documented; the contended perf run set 1 was repeated on a quiet machine (run set 2) |
| **R-17** | **CI gate not proven on GitHub**: The PR quality gate had never run on GitHub Actions before 2026-11-29; until then all four team suites (api, e2e, security, recovery) and the gates were only dry-run locally | 4 | 4 | 16 Critical | **Mitigation:** workflow linted (actionlint 1.7.12, 0 errors; shellcheck clean); team-suites matrix with a REQUIRED list (missing or zero suites fail); local clean-worktree dry runs of every suite; fix-PR and blocked-PR scenarios verified locally with the same commands. **Contingency:** if the GitHub runs cannot be done in time, submit the local logs labelled as local and report EC-12 as not met | E42, E43, E44, E45, E46, E47, E48 | 1 x 4 = 4 Low | Mitigated 2026-11-29: pipeline run on GitHub (first run https://github.com/tlhaasami/SQE-Project-24I-3118/actions/runs/46276129798 found one portability defect, fixed in a559864); fix PR red -> green (https://github.com/tlhaasami/SQE-Project-24I-3118/pull/36) and blocked PR (https://github.com/tlhaasami/SQE-Project-24I-3118/pull/21) with merge-gate required and enforced for admins. Residual 1 x 4: runner-image or action updates may break a future run |
| **R-18** | **Flaky / non-deterministic evidence**: Timing-dependent tests or concurrent runs give false results (hydration, races, shared output files, mutant isolation) | 3 | 3 | 9 Medium | **Mitigation:** strict xfail with raises=AssertionError everywhere, deterministic reproduction of DEF-A2-016, run 3 discarded and clean run 4, two identical full API runs after the review fixes, hydration proof + retry annotation, mutation runs invalidated and re-run with --tmpfs /app. **Contingency:** resumption rule of the plan: repeat the affected run in full and keep the invalid run labelled | E10, E27, E06, E39 | 2 x 3 = 6 Medium | Final runs: API 0 failed in two identical runs (1 181 tests), e2e 0 flaky (x2), mutation re-run clean, perf repeated on a quiet machine |

Legend, defects: id without the `DEF-` prefix (severity Maj/Min/Triv, status). Records: `docs/team/defects/DEF-*.md`.

**Legend, evidence ids** (paths relative to `docs/team/`):

| Id | Evidence file or folder | Id | Evidence file or folder | Id | Evidence file or folder |
|---|---|---|---|---|---|
| E01 | `results/area1_req_trace.csv` | E17 | `results/area3b_raw/recovery/` | E33 | `defects/DEF-A3B-003.md` |
| E02 | `mcc/mcc_tables.md` | E18 | `defects/DEF-A2-001.md` | E34 | `defects/DEF-A2-017.md` |
| E03 | `results/area2_api_report.md` | E19 | `results/area3b_security.md` | E35 | `evidence/api_rule_verification.md` |
| E04 | `usecases/use_cases.md` | E20 | `results/area3b_raw/security/zap_report.md` | E36 | `results/area2_spec_comparison.md` |
| E05 | `results/area3b_raw/recovery/test_double_junit.xml` | E21 | `results/area3b_raw/security/session_controls.json` | E37 | `mgmt/09_ai_use_record.md` |
| E06 | `results/area1_mutation_analysis.md` | E22 | `results/area3b_raw/deps/` | E38 | `mgmt/10_viva_prep.md` |
| E07 | `results/area2_api_coverage_matrix.md` | E23 | `defects/DEF-A3B-007.md` | E39 | `effort_log.csv` |
| E08 | `results/area3b_raw/security/access_checks.json` | E24 | `defects/DEF-A3B-008.md` | E40 | `README_TEAM.md` |
| E09 | `results/area3b_raw/security/rls_policies_isolated_db.txt` | E25 | `results/area3a_a11y_compare.md` | E41 | `results/area3b_raw/perf/environment.txt` |
| E10 | `results/area2_summary.md` | E26 | `results/area3a_a11y_findings.md` | E42 | `results/area1_raw/review_fixes/actionlint_shellcheck.txt` |
| E11 | `tools/datagen/out/` | E27 | `results/area3a_summary.md` | E43 | `ci_scenarios/local_verification_review.txt` |
| E12 | `results/area1_summary.md` | E28 | `results/area3b_perf_targets.md` | E44 | `ci_scenarios/review_dryrun/` |
| E13 | `results/area3b_raw/perf_rerun/perf_results.json` | E29 | `results/area3b_raw/perf_rerun/perf_results.md` | E45 | `.github/workflows/pr-quality-gate.yml` |
| E14 | `defects/DEF-A2-014.md` | E30 | `results/area3b_perf_rerun_note.md` | E46 | `ci_scenarios/README.md s.3 and s.6` |
| E15 | `results/area2_observed_status_codes.json` | E31 | `openapi/leads_api.yaml` | E47 | `ci_scenarios/branch_protection.json` |
| E16 | `results/area3b_performance.md` | E32 | `results/area3b_raw/security/zap_alerts_summary.md` | E48 | `ci_scenarios/github_evidence/` |

**Inherent 5 x 5 matrix** (rows = likelihood, columns = impact; cell = score / level / risks)

| L \ I | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **5** | 5 M | 10 H | 15 H: **R-16** | 20 C | 25 C |
| **4** | 4 L | 8 M: **R-12** | 12 H: **R-03, R-05, R-07, R-08, R-10, R-14** | 16 C: **R-17** | 20 C: **R-01, R-15** |
| **3** | 3 L | 6 M | 9 M: **R-09, R-18** | 12 H: **R-04, R-13** | 15 H: **R-02, R-06** |
| **2** | 2 L | 4 L | 6 M: **R-11** | 8 M | 10 H |
| **1** | 1 L | 2 L | 3 L | 4 L | 5 M |

**Residual 5 x 5 matrix** (rows = likelihood, columns = impact; cell = score / level / risks)

| L \ I | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **5** | 5 M | 10 H | 15 H | 20 C | 25 C |
| **4** | 4 L | 8 M: **R-12** | 12 H: **R-05, R-07, R-08** | 16 C: **R-13** | 20 C: **R-01** |
| **3** | 3 L | 6 M: **R-03, R-16** | 9 M | 12 H | 15 H: **R-06, R-15** |
| **2** | 2 L | 4 L | 6 M: **R-09, R-10, R-14, R-18** | 8 M | 10 H |
| **1** | 1 L | 2 L | 3 L: **R-11** | 4 L: **R-04, R-17** | 5 M: **R-02** |

<!-- END GENERATED REGISTER -->

![Risk matrix](img/risk_matrix.png)

## 3. Reading the register

* **Highest risks** (inherent Critical): R-01 conversion (20), R-15 solo/compressed schedule (20), R-17 CI not proven (16). Next: R-02 access control and R-06 partial writes (15). The exit criteria EC-2..EC-5, EC-7, EC-8 and the release criterion RC-1 are tied to R-01, R-02, R-05 and R-06 (`04_exit_criteria.md`).
* **Testing lowered** R-02 (15 -> 5), R-04 (12 -> 4), R-10 (12 -> 6), R-11 (6 -> 3), R-14 (12 -> 6), R-03 (12 -> 6): strong passing evidence, only minor records open.
* **Testing confirmed** R-05, R-06, R-07, R-08 (score unchanged: defects found and still open) and **raised** R-13 (12 -> 16: the Google Analytics snippet was observed on every page).
* **R-01 residual 20 (Critical) after the review fixes** (before them: 15 High). Two open Major defects now drive it: DEF-A1-001 (a "not converted" flag sent as text converts the lead; the review-fix API run showed that JSON clients sending the strings `"false"` / `"0"` are affected too, not only form clients) and the new DEF-A1-004 (PUT `status=converted` with `email: ""` converts the lead without an e-mail and without a Contact, found by the MCC of the conversion precondition on the real request path). Ordinary inputs trigger both, so L = 4. The DEF-A1-001 fix is prepared and verified locally (`ci_scenarios/fix_pr/`); with both fixes merged R-01 would fall to 1 x 5 = 5 (Medium).
* **R-02 caveat**: the Playwright access matrix contains no denied case for the ADMIN role (EC-5 "Partly"); ADMIN's limits (cross-org) are evidenced by RLS inspection and the unit MCC of V (O = false rows), not by that suite.
* **New defect DEF-A2-018** (form / multipart PUT clears `is_active`, Minor) is linked to R-03; it does not change R-03's residual level.
* **Project risks**: R-15 stays High until the student has verified every artefact (pending human step); R-17 was Critical until the two pull-request runs existed on GitHub; since 2026-11-29 (runs in `ci_scenarios/README.md` s.3) its residual is 4 Low; R-16 was reduced by repeating the contended performance runs on a quiet machine.
* Defects per risk (37 records, from `generated_metrics.json` -> `by_risk`): R-03 7, R-01 5, R-06 4, R-10 4, R-12 3, R-13 3, R-07 2, R-08 2, R-09 2, R-14 2, R-02 1, R-04 1, R-05 1; R-11 and the project risks R-15..R-18 have no defect records (R-17's gap is tracked here and in `08_test_completion_report.md`, not as a product defect).
