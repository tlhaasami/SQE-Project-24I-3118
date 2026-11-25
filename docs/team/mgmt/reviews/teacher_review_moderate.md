# Teacher review: moderate marker: final report (verbatim)

* Agent ran 2026-11-24T21:40:45.262Z to 2026-11-24T21:55:55.265Z (UTC); model: claude-opus-5-5; brief: `prompts/09_teacher_review_moderate_brief.md`
* It reviewed the previous PDF/zip (repo HEAD `e60e5ea`, 47 commits), before the review-fix round. Its findings refer to that state; what was fixed afterwards is listed in `../09_ai_use_record.md` section 2.2.
* Source: the agent's last message in `~/.claude/projects/b--PersonalFolder-University-SQE-SQE-Project/0a602797-a879-495c-9bb8-1d4844b5903d/subagents/agent-ac25f64921303ec09.jsonl`, copied verbatim.

---

## SE3002 marking report: Project_24I-3118_B (solo, Section B), BottleCRM / Django-CRM Leads. Moderate, rubric-literal marking.

I changed nothing in the repo or the submission folder. Everything I generated went to my scratchpad. For the API re-run I used a scratch copy of tests/team/api with freshly minted JWTs, because the committed token file had expired. Sources I used: the brief PDF (all 7 pages), the full 78-page report PDF, the repo at HEAD e60e5ea, the zip, `git log`, and the live stack on :8000/:5181.

### What I re-ran, compared with what the PDF claims

| Check | PDF claim | My result | Match |
|---|---|---|---|
| Unit tests + coverage in the backend container, scope config, `--cov-fail-under=100` | 241 passed, 6 xfail; 239/239 statements, 100/100 branches | 241 passed, 6 xfailed, TOTAL 239 / 0 / 100 / 0 = 100.00 % | yes |
| `tools/datagen/generate.py` on leads_api.yaml, diffed against tools/datagen/out | 958 cases (634 EP, 324 BVA) | 958 / 634 / 324, `diff -r` identical (deterministic) | yes |
| Generator on demo_changed_spec.yaml, diffed against out_demo | 30 cases changed | identical to the committed out_demo | yes |
| openapi-spec-validator on both specs | valid | both VALID | yes |
| Generator unit tests | 56 passed | 56 passed | yes |
| API subset against the live stack: state transitions, idempotency, decision tables, cross-workflow | 30 + 9 + 32 + 7 | 78 passed | yes |
| API `-m BR_01` generated cases | – | 93 passed | yes |
| test_weaknesses.py | 19 xfail | 19 xfailed, 1 passed, 1 failed | yes (the failure is FileNotFound because my scratch copy has no docs/api; not a real failure) |
| mutmut re-run in area1-mutmut, repo mounted read-only + check_score.py | 596/605 = 98.51 %, gate PASS | 596 killed, 9 survived, 154 not checked; 98.51 %, MUTATION GATE: PASS | yes |
| Custom operators CM-01, 06, 08, 12 | killed | all 4 killed, by the same first-failing tests as the PDF lists | yes |
| actionlint 1.7.12 on pr-quality-gate.yml | 0 errors | exit 0 | yes |
| Playwright results.json (I did not re-run e2e) | 23/23 expected in both runs | both runs: expected 23, unexpected 0, flaky 0 | yes |
| Zip | contains .git | 105 .git entries, HEAD → main, both ci-scenario branches present | yes |

Every number I re-ran matched, and I found no fabricated evidence. Almost all lost marks come from steps the PDF itself marks PENDING, and from process and authorship weaknesses.

### Ranked findings

**M-01 – Mutation/CI (8) – Critical.** The CI gate never ran on GitHub. There is no fix PR going red then green and no PR the pipeline blocked.
- Evidence: PDF p.34, all five GitHub links read "PENDING - to be filled before submission". PDF p.19 EC-12 is "No (pending human step)". R-17 stays Critical (p.17, p.72). `git remote -v` is empty.
- Why it costs marks: the rubric names "a correctly blocked pull request"; the brief asks for one documented fix PR (fails before, passes after) and one blocked PR. Local patches plus local_verification.txt are only partial evidence.
- Fix: push to a public repo, set branch protection on `merge-gate`, run fix_pr 0001 (red) then 0002 (green) and blocked_pr/0001, and put the run URLs and screenshots in ci_scenarios/README.md s.3 and the PDF.

**M-02 – Package / System and scope – Critical.** There is no public GitHub link anywhere.
- Evidence: PDF p.1 "Public repository PENDING". PDF p.76: all 16 evidence links are PENDING.
- Why it costs marks: brief s.6 requires the public GitHub link in the report, and evidence links are a required PDF item. As it stands the PDF reads as unfinished.
- Fix: as in 11_submission_checklist.md s.2, then fill links.yaml and rebuild the PDF.

**M-03 – Viva/AI record (20) – Critical.** The AI-use record has no "what you checked or changed", and none of the student's verification is done.
- Evidence: PDF p.73 "Student verification status: PENDING". Section 5 is all unticked; the record states it does not claim the outputs were checked. The work was done by 7 AI agents in about 5.5 hours (p.9 s.6, p.73).
- Why it costs marks: brief s.7 allows AI only if every output is checked and the record lists tool, purpose, output and what was checked or changed. One of the four required elements is missing, and anything that cannot be explained in the viva is treated as not the student's work.
- Fix: complete s.5 row by row with dates and real changes, log the HUMAN effort, add this teacher-agent review to s.2, and rehearse the 10_viva_prep.md live tasks.

**M-04 – Defects (7) – Major.** No defect exists as a GitHub Issue.
- Evidence: PDF p.60 "GitHub issue links: PENDING", and every row of the findings register shows PENDING. github_issues.json and create_github_issues.sh exist but were never run.
- Why it costs marks: the brief requires defects as GitHub Issues with severity, priority, status and triage decision.
- Fix: run scripts/team/create_github_issues.sh, commit github_issue_urls.tsv, rebuild the PDF.

**M-05 – System and scope (5) – Major.** The repository is not registered, and the group size breaks the brief.
- Evidence: SQE_Project_Registration.xlsm has no Django-CRM / BottleCRM / 3118 entry in Sections A, B or C. The checklist (s.0) quotes the Section B tab: "Groups must have 2 or 3 members. No exemptions."
- Why it costs marks: the rubric asks for a "registered repository". A solo submission may be refused outright.
- Fix: get written instructor approval for solo work and add the registration row now.

**M-06 – Mutation/CI (8) – Major.** "All tests" do not run on PRs.
- Evidence: scripts/team/ contains only ci_api.sh as a `ci_*.sh` suite. Playwright e2e, usability/axe, the security access matrix and the recovery tests are not in CI. run_team_ci_suites.sh exits 0 with a notice when no suite script exists, which acts as a soft bypass.
- Fix: add ci_e2e.sh, ci_security.sh and ci_recovery.sh (or explicit jobs), and fail when no suite is found.

**M-07 – Unit (16) – Major.** The 100 % scope leaves out business-rule code that lives in views.
- Evidence: coverage_scope.cfg only includes 7 files. backend/leads/views/lead_views.py:1025-1064 holds the BR-02b already-converted refusal and the e-mail-required-before-conversion refusal. The PDF p.7 cites these lines as the BR-02/FR-11 basis but excludes them from the unit 100 % target ("HTTP glue").
- Why it costs marks: the brief says "100 % ... of all server-side business logic". These lines are covered only at API level.
- Fix: move the precondition into a service function and unit-test it, or add these view methods to the scope with APIRequestFactory tests, and re-gate at 100 %.

**M-08 – Plan/estimation (7) – Major.** The plan, the estimates and the schedule were reconstructed after execution.
- Evidence: PDF p.8 "reconstructed on 2026-11-25 ... no written plan existed before execution". PDF p.10 "No estimate was written before execution". Actuals are AI-agent minutes (7 % of PERT), so "estimate vs actual" is not meaningful.
- Fix: you cannot fake a prior plan. Log real human verification effort against the per-area PERT values (02_estimation.md), and keep the honesty caveat.

**M-09 – Monitoring (5) – Major.** There are no weekly progress reports.
- Evidence: PDF p.69: four "execution periods" inside one evening, presented as "Honest framing".
- Why it costs marks: the brief asks for a weekly progress report against the plan with control actions. GQM and the completion report are good.
- Fix: from now to the viva, keep dated weekly entries for the remaining work (push, CI, issues, verification, fixes) with control actions and recomputed GQM.

**M-10 – Viva/AI record – Minor.** The model attribution in the commits is inaccurate.
- Evidence: `git log`: 39 of 47 commits carry "Co-Authored-By: Claude Sonnet 5.5"; only 8 carry "Opus 5.5". Yet the AI record (p.73) says the model was Opus 5.5 and that mainly the packaging agent used the Sonnet trailer.
- Why it costs marks: the disclosure does not match the history, and the viva checks commit history. Also, all 47 commits are by one author and all are AI co-authored.
- Fix: correct the 09 record table, stating which commits carry which trailer and why.

**M-11 – Defects (7) – Minor.** The corrective-action patch reference is broken.
- Evidence: DEF-A1-001.md:46 and PDF p.60 cite `ci_scenarios/fix_pr/0001-fix-converts-boolean-text.patch`, which does not exist. The real fix is `0002-fix-leads-is_converted-sent-as-text-false-no-longer-.patch`.
- Fix: correct the path and regenerate.

**M-12 – Security (6) – Minor.** The access-decision counts disagree.
- Evidence: PDF p.2 says "12/12 (5 allowed, 7 denied)"; p.18 EC-5 and p.52 say "6 allowed, 6 denied". access_checks.json actually holds 5 allowed (AC-01/02/04/07/10), 6 denied (AC-03/05/06/09/11/12) and 1 mixed (AC-08). AC-11 and AC-12 are anonymous, not one of the two roles.
- Fix: use one correct breakdown everywhere.

**M-13 – Usability (5) – Minor.** Before and after were measured on different servers.
- Evidence: before = :5181, after = :5190 (second dev server). The p.51 re-scan of :5181 after the restart is axe-only; Lighthouse was not re-run there.
- Fix: re-run Lighthouse on :5181 now that it serves the fix, and quote like-for-like numbers.

**M-14 – Performance (5) – Minor.** The runs were not on a quiet machine.
- Evidence: PDF p.58: a mutation container was at about 380-400 % CPU during WL-1 A, WL-5 A and WL-1 B. The p95 spread is 441.7 vs 288.4 ms, and p99 broke the limit in two runs. This is disclosed, but comparability is weakened.
- Fix: repeat all four runs with nothing else running and replace the table, keeping the old one labelled.

**M-15 – API (10) – Minor.** Not every generated case was executed for PUT.
- Evidence: PDF p.41: 233 of 958 generated cases (PUT non-rule fields) were not run. The brief says EP/BVA "on every input".
- Fix: run the remaining PUT cases or justify each excluded field per operation in the coverage matrix.

**M-16 – Presentation – Minor.**
- Evidence: root-cause cells in the findings register are cut off with "..." (pp.60-61). Quoted UI messages show empty names: "Changes to “” are on the record", "An account named ''" (p.45). DEF-A3B-002 lost its "*" (p.53).
- Fix: widen or wrap the cells and escape the markdown.

**M-17 – Package hygiene – Minor.**
- Evidence: tests/team/server.log (115 KB) and tests/team/security_audit.log are tracked. Upstream .github/workflows/tests.yml (lines 95 and 97, `|| true`) is still active, so "no escape hatches" is only true for our own workflow.
- Fix: untrack the logs and disable or document the upstream workflow.

### Marks per rubric component

| Component | Max | Mark | Justification |
|---|---|---|---|
| System and scope | 5 | 3.5 | Upstream URL, MIT licence and commit hash recorded; baseline 95ab5a7; install/start/seed/reset documented; 13 FR (≥3 per workflow); 4 BR with limit, ≥2-condition decision and state change; 2 roles; test basis with a recorded doc-vs-code discrepancy. Loses for no registration, no public repo link, and a solo group (M-02, M-05). |
| Static analysis and metrics | 5 | 4.5 | Real SonarQube 26.11 run; all requested metrics reported and explained (complexity, duplication, smells, bugs, vulnerabilities with triage, coverage gap explained, debt, ratings). Hand CFG gives V(G) = 4 three ways, equal to the Sonar S1541 probe. Small deduction: a simple 3-predicate function was chosen. |
| Test plan, estimation, traceability | 7 | 5 | Plan contains every item the brief lists. Traceability is generated: 17/17 requirements at ≥2 levels. Loses for the post-hoc plan and estimates, and AI-minute actuals (M-08). |
| Risk register and exit criteria | 5 | 4.5 | 13 product + 5 project risks on a 5×5 matrix, level mapped to technique and depth, inherent and residual scores. 12 measurable exit criteria and 3 release criteria tied to R-01/02/05/06. Small deduction: the "inherent" scores were written after the tests. |
| White-box unit | 16 | 13.5 | 100 % statement and branch reproduced. Complete 16-row MCC, short-circuit argued, MC/DC pairs taken from the MCC table, plus may_delete_lead and is_org_admin. All 4 BRs covered. Loses for the view-resident rule code left out (M-07). |
| API and integration | 10 | 9 | Generated EP and 3-point BVA; 14 coverage criteria; rule rejections; 13 invalid transitions; repeated and concurrent requests; read-back after success and rejection; 17 weakness records. Reproduced. Small deduction for M-15. |
| Automated test data generation | 7 | 6.5 | Valid OpenAPI 3.0.3; deterministic generator (reproduced byte-identical); two constraints changed with a diff, 12/12 predicted failures. Small deduction: the demo changes a spec copy, not the live spec. |
| Use case specification | 3 | 3 | 2 UCs, each with 3 alternative and 4 exception flows, preconditions, minimal guarantees and success postconditions, traced to FR/BR. |
| Use case test automation | 6 | 5.5 | All 16 flows automated; shown result plus API and reload postconditions (checked in the UC-02-EF4 code); 23/23 in two runs per results.json. I did not re-run these. |
| Mutation and CI quality gate | 8 | 4 | Mutation is strong and reproduced: score 98.51 %, 17 custom operators, all 73 survivors classified, 64 killed, threshold justified. The CI half is largely missing: no GitHub run, no fix or blocked PR (M-01), and not all tests run (M-06). |
| Usability and accessibility | 5 | 4.5 | Both task tests present, including a rejected value then corrected and a keyboard test with Tab-order assertion and Enter submit. Lighthouse + axe on 3 key screens, merged issue list with element/impact/fix, one fix verified before and after. Small deduction for M-13. |
| Defensive security | 6 | 5.5 | 12 Playwright access decisions with role, action, expected, observed and evidence; ZAP passive run alongside Playwright with source-corroborated controls; pip-audit and pnpm audit with package versions and impact. Deduction for M-12. |
| Performance and recovery | 5 | 4.5 | Limits fixed before the runs (commit f612b3e precedes f2e5944); 1 VU ×2 and 5 VUs ×2; 70 s steady window; p95, rps and fail % reported and compared. Recovery uses a test double plus real outages with no-duplicate checks. Deduction for CPU contention (M-14). |
| Defect management and RCA | 7 | 4.5 | 35 records with severity, priority, status and triage; 4 RCAs with 5 Whys and fishbones, corrective and preventive actions; Pareto by category; linked to risk ids. Loses for no GitHub Issues (M-04) and the broken reference (M-11). |
| Monitoring and completion report | 5 | 3.5 | GQM metrics read in context. Completion report has tested and not tested, deviations, open defects, residual risk per risk, and a HOLD with 3 release criteria. Weekly reports are missing (M-09). |
| Viva, live task, AI-use record | 20 | 9 (provisional) | The record discloses tools, purpose, outputs and kept prompts, but "what you checked or changed" is empty and verification is pending. All work is AI-generated in one evening, and commit attribution is inaccurate. Range 0–16 depending on the viva: the viva rule can zero any component the student cannot explain. |
| **Total** | **120** | **≈91** | Provisional. About 98–102 is realistic if M-01 to M-05 are closed and the viva goes well. |

### The 8 most valuable fixes
1. Create the public GitHub repo, push main and both ci-scenario branches, and put the link in the PDF (M-02). This unblocks fixes 2–3.
2. Run the fix PR (red then green) and the blocked PR on GitHub Actions with branch protection on `merge-gate`, and record URLs and screenshots (M-01). Worth about +3 in Mutation/CI and removes R-17 / EC-12.
3. Create the 35 GitHub Issues with the prepared script, link them in the findings register, and close DEF-A1-001 through the merged PR (M-04). Worth about +2.
4. Complete the AI-use record s.5 honestly (what was checked or changed, with dates), fix the trailer disclosure, and prepare for the viva by re-running each area's commands yourself (M-03, M-10). This protects most of the 20 viva marks.
5. Get written approval for solo work and register the repo in the Section B sheet (M-05).
6. Add CI suite scripts for Playwright e2e, the security access matrix and the recovery tests, and fail when no suite exists (M-06).
7. Bring the view-resident BR-02b and FR-11 checks in lead_views.py:1025-1064 into the unit 100 % scope, via a service function or direct view unit tests (M-07).
8. Fix the evidence inconsistencies and add real weekly entries for the remaining work: the access counts (M-12), the broken patch path (M-11), Lighthouse re-run on :5181 (M-13), perf re-run on a quiet host (M-14), and weekly reports with control actions (M-09). Then rebuild the PDF so no "PENDING" text remains.

Scratch outputs are in C:\Users\TALHAS~1\AppData\Local\Temp\claude\10eca83e81b8b6bc\0a602797-a879-495c-9bb8-1d4844b5903d\scratchpad (mut\mutmut_grader_results.txt, cm\cm.json, dg_out, dg_demo, brief.txt, sub.txt).
