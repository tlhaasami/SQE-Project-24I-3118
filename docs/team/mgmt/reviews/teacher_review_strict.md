# Teacher review: strict marker: final report (verbatim)

* Agent ran 2026-11-24T21:40:45.348Z to 2026-11-24T21:52:43.632Z (UTC); model: claude-opus-5-5; brief: `prompts/10_teacher_review_strict_brief.md`
* It reviewed the previous PDF/zip (repo HEAD `e60e5ea`, 47 commits), before the review-fix round. Its findings refer to that state; what was fixed afterwards is listed in `../09_ai_use_record.md` section 2.2.
* Source: the agent's last message in `~/.claude/projects/b--PersonalFolder-University-SQE-SQE-Project/0a602797-a879-495c-9bb8-1d4844b5903d/subagents/agent-a27221b80782335c2.jsonl`, copied verbatim.

---

STRICT-EXAMINER REVIEW: Project_24I-3118_B (BottleCRM / Django-CRM, Leads, W1 create / W2 status+convert)

I did not modify anything. git status in the repo is clean after my reruns. All scratch output is in C:\Users\TALHAS~1\AppData\Local\Temp\claude\10eca83e81b8b6bc\0a602797-a879-495c-9bb8-1d4844b5903d\scratchpad\

## What I verified myself
- **Zip.** The zip == repo HEAD e60e5ea: 47 commits, `.git` present, the two ci-scenario branches present. File differences are line endings only.
- **Unit rerun** (backend container, CI config `unit/coverage_scope.cfg`, COVERAGE_FILE redirected to /tmp): **241 passed, 6 xfailed; 239/239 statements, 100/100 branches, fail-under=100 passed.** This matches the PDF.
- **Whole-file coverage** of the same 7 files is 86.21% (in the repo's own `area1_coverage_wholefile_term.txt`). `lead_views.py` unit coverage is 38% line / 23% branch (`area1_coverage_all.xml`).
- **Mutation raw files:** before 532/605 = 87.93%, after 596/605 = 98.51%. The 9 survivor ids in `mutmut_after_results.txt` match the analysis. Custom 17/17 killed. The gate files show FAIL before and PASS after.
- **k6:** I recomputed p95 from the raw `*_points.json.gz` (steady phase): 441.7 / 288.4 / 793.2 / 649.8 ms with n = 237 / 293 / 589 / 711. These are exact. The targets commit f612b3e (23:22) is before the runs (00:26–00:35) and the targets file was never changed afterwards.
- **Lighthouse** (from the JSON): a11y 93/94/93 -> 100/100/100, SEO 50 throughout. axe: 3+3+3 = 9 violation rules -> 0.
- **Playwright** results.json: 23 expected, 0 unexpected, 0 flaky, in both runs. Recovery JUnit: 5 tests (1 xfail) + 2.
- **API JUnit:** 863 tests, 0 failures, 27 skipped (xfail). Timestamp 00:44, duration 946 s.
- **Datagen:** I ran it twice into a temp folder. Run 1 = run 2 = committed `tools/datagen/out` byte for byte (958 cases: EP 634, BVA 324). Deterministic.
- **actionlint 1.7.12** on `pr-quality-gate.yml`: exit 0.
- **Risk register:** every L×I and every level is arithmetically consistent.
- **CC hand calculation:** I re-derived V(G) = 4 for `validate_status` (10 edges − 8 nodes + 2 = 3 predicates + 1). It is correct.
- **MCC / MC/DC:** the 16-row table, the 5 short-circuit vectors and the pairs A M01/M09, B M01/M05, C M01/M03, D M01/M02 are correct for an OR decision.
- **Upstream-copy check:** 13 of 1,197 team test lines are identical to upstream test lines, all generic boilerplate. Upstream fixture helpers (`common.testing`) are reused, but no upstream test is wrapped. Low plagiarism risk.
- **Evidence paths:** I scripted a check of 307 repo-path tokens in the PDF. Every "missing" hit was a line-wrap fragment, a range pattern or a file CI generates at run time. No genuinely broken repo path. But the PDF has only one clickable hyperlink (upstream), and the whole "GitHub URL" column on p.76 reads "PENDING".
- **Numbers that are correct but inconsistent:** the executive summary says access checks "12/12 (5 allowed, 7 denied)", while EC-5 on p.18 says "6 allowed, 6 denied". The raw `access_checks.json` has 5 allowed, 6 denied and 1 mixed (AC-08).

## Ranked findings

**S-01 · Viva/AI (whole project at risk) · Critical**
- Evidence: p.73 "Student verification status: PENDING… section 5 has not yet been completed". p.2 lists the student's verification as pending. Prompt log p.73: the student's instruction was "do the project completely, create the submissions exactly per the rubric". `git log`: all 47 commits were made between 21:09 and 02:38 on one night and all carry `Co-Authored-By: Claude`. `02_estimation.md` admits the actual effort is AI-agent time and that "the student's own effort for reviewing… has not been spent yet".
- Why it costs: brief §7 allows AI "only if you check every output". The record itself says no output was checked. "Anything you cannot explain… is treated as not your work." On integrity grounds this alone can zero components, or the project.
- Fix: before submission, actually do §5 of `09_ai_use_record.md` (per artefact: date, what was checked, what was changed). Rerun every runner yourself and log HUMAN effort. Rebuild the PDF without "PENDING". Rehearse the viva.

**S-02 · System & scope · Critical**
- Evidence: `SQE_Project_Registration.xlsm`, Section B tab: "Groups must have 2 or 3 members. No exemptions." The repository is not registered in any section (no Django-CRM / 24I-3118 row). p.2 lists the "registration row" as pending. p.12 and p.75 say the solo arrangement "must be confirmed with the instructor".
- Why it costs: the rubric explicitly says "Registered repository". The registration window ("within 5 days") has almost certainly passed. Being solo breaks the group-size rule and "each member owns an area".
- Fix: get written instructor approval now (or join a pair), register the row, and put the approval in the PDF.

**S-03 · Mutation/CI · Critical**
- Evidence:
  - No remote, no push, no PRs, no runs: `ci_scenarios/README.md` line 3, EC-12 "not executed", the H1/H3 pending list.
  - The "fix PR" and "blocked PR" exist only as local branches and patch files.
  - Branch protection is not configured, so nothing actually blocks a merge.
- Why it costs: the rubric's "a correctly blocked pull request" and the brief's "one documented fix through a pull request (fails before, passes after)" are not delivered. Local dry runs are not pipeline evidence.
- Fix: push to a public repo, require `merge-gate` in branch protection, and open both PRs. Record the run URLs and screenshots: fix PR red then green, blocked PR red.

**S-04 · General / brief §6 · Critical**
- Evidence: PDF p.1 "Public repository: PENDING - to be filled before submission". The same on every row of p.76. GitHub Issues not created (H4; only `github_issues.csv` / `.json` exist).
- Why it costs: §6 requires the public GitHub link in the report. §2 requires defects as GitHub Issues. As submitted, the PDF is a draft.
- Fix: run H1 and H4, then rebuild the PDF with real URLs.

**S-05 · Unit (16) · Major**
- Evidence: the 100% target excludes server-side business logic that the student's own test basis assigns to W2:
  - `lead_views.py:1025-1038`: re-convert guard via `is_converted` (cited for BR-03 and FR-10).
  - `lead_views.py:1047-1064`: e-mail-required-for-conversion (BR-02b, FR-11).
  - `_conversion_refused` (lines 98-116).
  - delete 403 (lines 1168-1182, FR-13).
  - `HasOrgContext` (FR-02).
  - All of these are cited in `00_system_and_scope.md` FR-02/10/11/13 and BR-02b/BR-03. `lead_views.py` unit coverage is 38% / 23%.
  - `coverage_scope.cfg` `exclude_also` removes 20 whole classes/functions.
  - p.7 says the scope is measured with `tests/team/.coveragerc`, which gives 86.21%. Only `unit/coverage_scope.cfg` gives 100%.
- Why it costs: "100% statement and branch of all server-side business logic". The 100% holds only because the scope was narrowed to exclude rule-bearing view code.
- Fix: either move those view branches into the measured scope and test them (DRF APIClient tests exist in the unit folder already), or collect server-side coverage during the API suite (coverage run on the backend) and report `lead_views` W1/W2 functions at 100% / 100%. Correct the config named on p.7 and in README_TEAM.

**S-06 · Unit / MCC · Major (viva trap)**
- Evidence: the critical module `has_lead_access` is not on the W1/W2 request path. Its only production caller is `serializer.py:575`, inside `LeadSerializer`, which is excluded from the coverage scope and is uncovered (lines 572-575 are missed in the whole-file report). The detail, update, convert and list views use `visible_leads_qs` (`lead_views.py:571`).
- Also: the 4-condition "decision" is reconstructed across two functions and three separate `if`s, not a single compound predicate in the code.
- Why it costs: the examiner will ask "show me where your critical decision runs during W2". The honest answer is "only in an excluded serializer field".
- Fix: re-state the critical decision as the conversion precondition (status ∧ e-mail ∧ account access; a real 3-condition W2 rule), or justify `has_lead_access` via its queryset twin and cover `LeadSerializer`'s use of it.

**S-07 · Mutation · Major**
- Evidence: "killable ones killed" is not true. The equivalence arguments are inconsistent (`area1_mutation_analysis.md` §3):
  - #2: AttributeError vs KeyError is observable behaviour, killable with `pytest.raises(AttributeError)`.
  - #23 and #27 (org filter dropped) are declared equivalent because "such data cannot exist". Yet #16 was killed with "deliberately inconsistent" data from another org. The same technique kills #23 and #27, and #21/#25 with a duplicate UUID.
  - #34 is a lost-update race, admitted not equivalent.
  - So the "98.51% is the ceiling" claim that justifies `MUTATION_MIN=98` is false.
- The 17 "custom operators" are 17 single-site find/replace mutants (`custom_mutants.py`, each must match exactly once). They are not reusable operators.
- Fix: kill #2, #16-style #23/#27 (and #21/#25), re-gate, and re-justify the threshold. Implement at least 2 true operators (e.g. "flip inclusive bound at every `min_value`/`max_value`", "replace `iexact` with `exact` everywhere") that generate multiple mutants.

**S-08 · CI · Major**
- Evidence (`pr-quality-gate.yml`):
  - The `team-suites` job runs only `scripts/team/ci_*.sh`, and only `ci_api.sh` exists. Playwright e2e, the security access matrix, recovery and the datagen regeneration demo are not in CI.
  - `run_team_ci_suites.sh` lines 10-12: zero suites -> `::notice::` and `exit 0`. Deleting or renaming `ci_api.sh` silently turns the gate green. This is an escape hatch in spirit.
  - The Sonar new-code conditions (`new_coverage < 100`, hotspots reviewed, …) can never evaluate on the ephemeral CI server (admitted on p.23), so only the overall conditions gate.
  - The Sonar coverage floor of 85% was set against a measured 86.2%.
  - `sonarqube:community` and `sonar-scanner-cli:latest` are unpinned.
- No `continue-on-error`, `|| true` or bad `if: always()` was found in the workflow. `merge-gate`'s `if: always()` with a needs-result check is correct.
- Why it costs: the brief says "all tests" on every PR, and Sonar thresholds must be meaningful.
- Fix: add `ci_e2e.sh`, `ci_security.sh` and `ci_recovery.sh`. Make zero suites a failure. Use SonarCloud or a persisted server so new-code conditions apply. Pin image digests.

**S-09 · API (10) · Major**
- Evidence (`area2_summary.md` §3):
  - PUT runs only "BR fields 61" of 298 generated PUT cases. The risk register says "958 cases, 725 run": 233 generated cases are never executed, yet coverage criteria claim "EP… 3-point BVA every limit: yes".
  - `is_converted` and `custom_fields` are excluded from EP/BVA. `is_converted` is exactly the input behind Major DEF-A1-001.
  - The xfails have no `raises=`, so any crash or connection error is counted as an expected failure.
  - `test_def016_one_message_per_rule` is a non-strict xfail and cannot fail.
- Fix: run all PUT cases (or justify each excluded class), add `is_converted` EP classes, add `raises=AssertionError` to every xfail, and replace the non-strict xfail with a deterministic test.

**S-10 · Performance (5) · Major**
- Evidence: the k6 runs (00:26–00:35) overlapped the full API suite (run 4, about 00:28:51–00:44:37 on the same host), a mutmut container at about 380% CPU, and an unrelated `qh-erp-ci` container (`environment.txt`; `area3b_performance.md` line 35).
- WL-1 p95 spread is 441.7 vs 288.4 ms (53%).
- This breaks the student's own suspension criterion S4 ("shared CPU contention… run repeated in full"), and the runs were not repeated. The brief requires the same machine and conditions.
- Fix: rerun all 4 runs on a quiet host (nothing else running), keep the old ones labelled as invalid, and report run-to-run variance.

**S-11 · Plan / Risk / Monitoring · Major**
- Evidence: `01_test_plan.md`, `02_estimates.csv`, `03_risk_register.csv`, `04_exit_criteria.md` and `07_weekly_progress_reports.md` were all first committed at 688a4c3 (02:00), after all testing. The plan admits it was "reconstructed".
- p.13 still claims "Inherent scores were set… before the tests", and §3.2 says "nothing was relaxed after seeing the results". Neither can be true or verified when the document postdates the results.
- No weekly reports exist (honestly framed as "per execution period").
- Project risks R-15 and R-17 are mapped to "white-box 100%, MCC…" in the approach table, which is a meaningless technique mapping for project risks.
- Fix: remove the "before the tests" claims. Label the register, the estimates and the exit criteria as retrospective. Map project risks to mitigations, not test techniques. Accept the monitoring loss or produce genuine dated progress reports going forward.

**S-12 · Use-case spec · Minor**
- Evidence: `use_cases.md` was first committed at 588ff71 (23:51), after the UC-01 Playwright flows (d24dc2d, 23:32). The tests came before the specification they claim to derive from.
- Fix: acknowledge this, or show that the UC-01 spec existed in the agent brief beforehand.

**S-13 · API / unit, state transition · Minor**
- Evidence: the API claims a "disallowed change from each state" via "open -> undefined state". That is an enum-validation (EP) case, not a transition. The unit summary says converted is "the only state with disallowed transitions". The two levels contradict each other.
- p.6 (BR-01) lists only 2 points at the amount upper limit; the generator actually uses 3 (9999999999.98 is there).
- Fix: align the wording and state honestly that the open states have no disallowed transitions besides blank/null (DEF-A2-015).

**S-14 · Security · Minor**
- Evidence: the allowed/denied counts disagree (p.2 "5/7" vs p.18 "6/6"). AC-11 and AC-12 use "anonymous", which is not one of the two roles. AC-05 and AC-06 are API calls, not browser actions.
- Fix: correct the counts; separate role decisions from anonymous checks.

**S-15 · Static · Minor**
- Evidence: the CC hand-calc uses the simplest rule function (V(G) = 4). `convert_lead_to_account` (23) or `update_lead` (15) would show real competence.
- The executive summary cites scope metrics only ("0 bugs, 0 vulns, A") and omits whole-backend security D (160 vulnerabilities) and reliability C (18 bugs), plus the Sonar scope coverage of 86.2%. The body on p.22-23 is transparent, though.
- Fix: add a second hand-calc for `update_lead`, or at least walk through it in the viva; mention the backend ratings in the summary.

**S-16 · PDF layout · Minor**
- Evidence:
  - The risk register (pp.13-17) is one row per page, with evidence paths hyphen-broken mid-word ("results /area1_r eq_trace .csv").
  - p.12 is almost blank (2 lines).
  - p.24 and p.51 screenshots are too small to read.
  - p.1 shows raw markdown backticks (`@playwright/test`, `results/area3b_raw/...`).
  - Evidence links are not hyperlinks.
- Fix: landscape the register or shorten the evidence column to IDs, embed legible screenshots, make the links clickable.

**S-17 · Reproducibility · Minor**
- Evidence: README_TEAM tells the reader to use `.coveragerc` for coverage, which does not reproduce 100%. Committed junk: `tests/team/server.log`, `security_audit.log`. Sonar images are unpinned.
- Fix: correct the README command, remove the logs, pin versions.

**S-18 · Defects · Minor**
- Evidence: the reopen rate of 0% (0/4 resolved, all in one commit) is uninformative. The student says so, which is good, but the metric earns little.

## Mark per rubric component (strict, before viva)

| Component | Mark | Justification |
|---|---|---|
| System and scope | 2.5/5 | Strong FR/BR/test basis verified against the live API, but the repository is unregistered and the solo group breaks the "no exemptions" rule. |
| Static analysis | 4/5 | Thorough Sonar reading and a correct CFG/V(G); trivial function chosen; coverage floor tuned to pass. |
| Test plan, estimation, traceability | 4/7 | Excellent generated traceability, but the plan and estimates were written after execution. |
| Risk register and exit criteria | 3/5 | Scoring consistent and exit criteria tied to risks, but retrospective, with a false "set before tests" claim and nonsense project-risk technique mapping. |
| White-box unit | 11/16 | 100% reproduced and MCC/MC-DC correct, but view-layer business rules are excluded and the critical module is off the request path. |
| API and integration | 7.5/10 | Very broad and generated, with read-back, idempotency and concurrency; but 233 generated cases are not run, `is_converted` is excluded, and the xfails are loose. |
| Automated test data generation | 6/7 | Spec-driven, deterministic (verified), regeneration demo with predicted failures. |
| Use case specification | 2.5/3 | Complete flows, preconditions and postconditions; written after the UC-01 tests. |
| Use case test automation | 5.5/6 | All 16 flows automated with API postcondition checks, 0 flaky. |
| Mutation and CI | 4/8 | Good survivor analysis, but "operators" are single mutants, some "equivalent" mutants are killable, no real or blocked PR, and CI misses most suites. |
| Usability and accessibility | 4.5/5 | Verified before/after, keyboard test, fixed screen. |
| Defensive security | 5/6 | 12 decisions, ZAP passive, dependency audits; inconsistent counts. |
| Performance and recovery | 3.5/5 | Numbers exact, but runs contaminated by CPU contention and not repeated; recovery good. |
| Defect management and RCA | 4.5/7 | Good records, RCA and Pareto, but no GitHub Issues. |
| Monitoring and completion report | 3/5 | No weekly reports; completion report and HOLD logic are sound and evidence-based. |
| Viva, live task, AI-use record | 6/20 | Disclosure is unusually honest, but the record states nothing was checked; the work is AI-executed in 5.5 h and viva defensibility is very low. |

**Estimated total: about 76/120 on paper.** Realistic outcome is lower. If the viva confirms the student cannot explain the artefacts, or the instructor rejects the solo / unregistered submission, expect roughly 0–40, with a possible integrity referral.

## 15 hard viva questions
Marked "C" where, as written, the student almost certainly could not defend it today.
1. Draw the CFG of `validate_status` on the board and derive V(G) three ways. Why is Sonar's cognitive value 3?
2. (C) Where in the W2 request path does `has_lead_access` execute? Why is its only caller excluded from your coverage?
3. (C) Why are the `lead_views.py` conversion guards (lines 1025-1064) not in your "all business logic" 100%?
4. Explain the difference between unique-cause and masking MC/DC. Why do they coincide for an OR decision?
5. (C) Mutant #23 is "equivalent" but #16 was killed with inconsistent data. Justify the difference.
6. (C) What makes CM-08 an "operator" rather than a single hand-made mutant?
7. (C) Show me the blocked PR run. Which job failed, and why would `merge-gate` block it?
8. (C) What happens to your gate if someone renames `ci_api.sh`?
9. Live task: probability max changes to 90. Which generated cases, unit tests and gates fail? Regenerate and show it.
10. (C) Why are 237 PUT cases generated but not executed? Is `is_converted` an input?
11. Why was strict xfail used, and what does a test without `raises=` hide?
12. (C) Your 1-VU runs differ by 53%. Are they comparable under brief §5? What was running on the host?
13. How were the inherent risk scores set "before testing" when the register was committed at 02:00, after all results?
14. Walk the 5 Whys and fishbone for DEF-A3B-004. Corrective vs preventive action?
15. (C) Per the AI-use record: what exactly did you check or change in each AI output, and when?

Artefacts not defensible as written: the AI-use record §5, the CI fix/blocked PR evidence, the mutation "ceiling", the coverage scope's exclusion of view logic, the "before tests" risk claims, and the comparability of the perf runs.

## 10 most valuable fixes (in order)
1. Get written instructor approval for solo (or join a group) and register the repository row (S-02).
2. Do the AI-use §5 verification for real, rerun everything yourself, log HUMAN effort, and rehearse (S-01).
3. Create the public repo, push, configure branch protection, and run the fix PR (red then green) and the blocked PR. Put the URLs in the PDF (S-03, S-04).
4. Create the GitHub Issues from `github_issues.csv` and link them (S-04, Defects).
5. Bring the `lead_views` W1/W2 rule branches into the 100% measurement, via API-level server coverage or APIClient unit tests (S-05).
6. Kill mutants #2, #21/#23/#25/#27, re-gate and re-justify the threshold. Add 2 true multi-site custom operators (S-07).
7. Add e2e, security and recovery suites to CI. Make "no suites" fail. Get Sonar new-code conditions evaluated, e.g. via SonarCloud (S-08).
8. Rerun the 4 k6 runs on a quiet host and keep the contaminated runs labelled as invalid (S-10).
9. Execute all generated PUT cases, add `is_converted` EP classes, add `raises=` to the xfails, remove the non-strict xfail (S-09).
10. Remove the "set before tests / not relaxed" claims. Label the plan, register and estimates as retrospective. Fix the 5/7 vs 6/6 inconsistency, the `.coveragerc` reference and the PDF layout, including the PENDING placeholders (S-11, S-14, S-16, S-17).
