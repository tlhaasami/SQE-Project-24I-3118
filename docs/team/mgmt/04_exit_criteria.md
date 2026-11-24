# 04 Exit criteria and release criteria

Criteria were set from the risk levels (`03_risk_register.md`). Actual values are copied from the result files named in each row; nothing was relaxed after seeing the results. Where a criterion is not met, it stays not met.

## 1. Exit criteria (actual vs target)

| ID | Type | Criterion (measurable) | Target | How measured | Evidence | Actual | Met | Tied to risk |
|---|---|---|---|---|---|---|---|---|
| EC-1 | Functional | Requirements covered by executed tests | 17/17 FR+BR covered; each at >= 2 levels | `build_traceability.py` over all result files | `mgmt/05_traceability_matrix.md` | 17/17 covered (100 %), 17/17 at >= 2 levels | **Yes** | all |
| EC-2 | Functional (white-box) | Statement and branch coverage of the business-logic scope | 100 % / 100 %, no in-scope exclusions | coverage.py `branch=True`, `--cov-fail-under=100` | `results/area1_coverage_scope_term.txt`, `area1_summary.md` s.1 | 239/239 statements, 100/100 branches = 100 % | **Yes** | R-01, R-02 |
| EC-3 | Functional (fault detection) | Mutation score on the BR module; custom BR operators killed | >= 98 %; 17/17 | mutmut 3.8.1 + `check_score.py --min 98 --custom-min 100` | `results/area1_mutation_analysis.md`, `area1_raw/mutation/gate_after.txt` | 98.51 % (596/605); 17/17 | **Yes** | R-01 |
| EC-4 | Functional | MCC complete and MC/DC pairs on the critical module `has_lead_access` | 16/16 MCC rows executed, independence pair for each of 4 conditions | pytest MCC/MC-DC tests | `mcc/mcc_tables.md` | 16/16 rows pass; pairs A M01/M09, B M01/M05, C M01/M03, D M01/M02 | **Yes** | R-02 |
| EC-5 | Security | Access decisions behave as the access matrix says | 12/12 (>= 1 allowed and >= 1 denied per role) | Playwright through ZAP | `results/area3b_raw/security/access_checks.json` | 12/12 PASS (5 allowed, 6 denied, 1 mixed list check; 10 role decisions + 2 anonymous). Per role: USER 3 allowed / 4 denied; ADMIN 2 allowed / **0 denied** (the in-org matrix has no ADMIN denial; cross-org isolation is evidenced by RLS, not by this suite); anonymous 0 / 2; AC-08 mixed (both roles) | **Partly** (corrected in review: the "denied per role" part does not hold for ADMIN) | R-02 |
| EC-6 | Functional | No unexpected failure in the final runs of every automated suite | 0 unexpected failures (xfail only for recorded defects) | junit / Playwright JSON | `area1_pytest_full.txt`, `area2_raw_output.txt`, `area3a_playwright_*/results.json` | unit 241 passed + 6 xfail; API 1129 passed + 52 strict xfail, 0 failed (review-fix run 2026-11-25; before review fixes 836 + 27); e2e 23/23 expected in both runs, 0 flaky | **Yes** | R-18 |
| EC-7 | Functional / integrity | Open Critical or Major defects linked to the Critical/High functional risks R-01, R-05, R-06 | 0 | defect log | `mgmt/06_defect_log.csv` | **5 open Major**: DEF-A1-001 (R-01), DEF-A2-014 (R-05), DEF-A2-001, DEF-A3B-004, DEF-A3B-006 (R-06) | **No** | R-01, R-05, R-06 |
| EC-8 | Reliability | Failure-and-recovery cases leave no partial and no duplicate record | 7/7 | pytest, test double + isolated real outage | `results/area3b_raw/recovery/*_junit.xml` | 6/7; DEF-A3B-004 leaves a committed lead without assignee (strict xfail) | **No** | R-06 |
| EC-9 | Performance | `POST /api/leads/` p95 and unexpected failures, each run | WL-1 p95 <= 500 ms, WL-5 p95 <= 1000 ms, failures < 1 % (targets committed before the runs, `f612b3e`) | k6 1.4.2, 70 s steady window, 2 runs each | `results/area3b_raw/perf/perf_results.md` | WL-1 441.7 / 288.4 ms; WL-5 793.2 / 649.8 ms; 0 % failures in all 4 | **Yes** | R-11 |
| EC-10 | Usability / accessibility | Key screens of both use cases | 0 serious/critical axe violations, Lighthouse accessibility >= 90 on 3 screens, keyboard test passes | axe-core 4.14.1, Lighthouse 13.6.0, USAB-W1 | `results/area3a_a11y_compare.md`, `area3a_summary.md` | after fix: axe 0 violations on 3/3; Lighthouse 100/100/100 (before 93/94/93); USAB-W1 keyboard pass | **Yes** | R-10 |
| EC-11 | Security | Known vulnerabilities and valid passive-scan findings on the W1/W2 path | 0 High advisories in runtime dependencies; 0 open valid Medium+ ZAP alert types | pnpm audit, pip-audit, ZAP 2.17.0 triage | `results/area3b_summary.md` C/D, `defects/DEF-A3B-007.md` | **5 High** npm advisories (SvelteKit 3.0.1 x2, follow-redirects 1.16.0 x3); **4** valid Medium alert types open (CSP, anti-clickjacking, SRI, CORS) | **No** | R-07, R-08, R-13 |
| EC-12 | Process | PR quality gate proven on GitHub: fix PR red -> green, one PR blocked | both runs recorded with URLs | GitHub Actions | `ci_scenarios/README.md` s.3 | **not executed** (no remote, no push); verified locally only | **No (pending human step)** | R-17 |

Summary: 8 of 12 met; EC-7, EC-8, EC-11 not met on evidence; EC-12 not yet executed.

## 2. The three release criteria (shown in the PDF)

Chosen so that the decision rests on the highest risks and on measured evidence from three different quality characteristics: functional integrity (R-01/R-05/R-06), performance (R-11) and security (R-07/R-08/R-13).

| Release criterion | Target | Actual | Evidence | Result |
|---|---|---|---|---|
| **RC-1 Functional integrity**: open Critical/Major defects on the W1/W2 business-rule and write path (risks R-01, R-05, R-06) | 0 | 5 (DEF-A1-001, DEF-A2-014, DEF-A2-001, DEF-A3B-004, DEF-A3B-006) | `mgmt/06_defect_log.csv` | **NOT MET** |
| **RC-2 Performance**: `POST /api/leads/` p95 and failure rate in all 4 runs | p95 <= 500 ms (1 VU), <= 1000 ms (5 VUs); failures < 1 % | max p95 441.7 ms (1 VU), 793.2 ms (5 VUs); 0.00 % failures | `results/area3b_raw/perf/perf_results.md` | **MET** |
| **RC-3 Security**: High advisories in runtime dependencies + valid Medium+ passive-scan alert types | 0 and 0 | 5 High advisories; 4 valid Medium alert types | `results/area3b_summary.md` C, D | **NOT MET** |

**Decision: HOLD** (see `08_test_completion_report.md` s.7 for the conditions to release).
