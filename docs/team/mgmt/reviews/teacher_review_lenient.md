# Teacher review: lenient marker: final report (verbatim)

* Agent ran 2026-11-24T21:40:45.165Z to 2026-11-24T21:43:36.889Z (UTC); model: claude-sonnet-5-5; brief: `prompts/08_teacher_review_lenient_brief.md`
* It reviewed the previous PDF/zip (repo HEAD `e60e5ea`, 47 commits), before the review-fix round. Its findings refer to that state; what was fixed afterwards is listed in `../09_ai_use_record.md` section 2.2.
* Source: the agent's last message in `~/.claude/projects/b--PersonalFolder-University-SQE-SQE-Project/0a602797-a879-495c-9bb8-1d4844b5903d/subagents/agent-a304aebbd134a6452.jsonl`, copied verbatim.

---

LENIENT MARKING REPORT, SE3002 final project, roll 24I-3118, Section B (solo)

Method. I read the brief and the full 78-page PDF text (319 KB). I sampled the repo: docs/team/results, mgmt, ci_scenarios, .github/workflows, tests/team. I did not render page images because my image script failed on a path error, so layout is judged from extracted text only. I made no changes to the repo.

Overall: the technical depth is exceptional and the numbers are consistent and traceable. The marks are lost on four things:
- Nothing was run on GitHub.
- The student has not verified the AI-generated work.
- The plan and estimates were written after the work was done.
- The submission is a solo project.

SPOT-CHECKED NUMERIC CLAIMS (against raw files)
1. Unit tests: "241 passed, 6 xfailed" matches the last line of area1_pytest_full.txt. OK.
2. Mutation: "596/605 = 98.51 %" matches area1_raw/mutation/gate_after.txt. The 154 "not checked" mutants are out-of-scope serializer/permissions mutants and are disclosed in area1_mutation_analysis.md. OK.
3. API tests: "836 passed, 27 xfailed in 946 s" matches area2_raw_output.txt. OK.
4. ZAP: 14315 messages, 4734 instances and 15 alert types match zap_alerts_summary.md. OK.
5. pip-audit: 48 advisories in 3 packages matches pip_audit_backend.json. OK.
6. Access checks: the file has 12 checks and the PDF says "12/12". The allowed/denied split does NOT match across the PDF. See L-06.
7. The Sonar scope numbers, 10 CC for validate_status, and the 4 = 4 hand calculation are internally consistent (area1_cc_handcalc.md and PDF p.25).

Requirement counts, all met or exceeded:
- 13 functional requirements, split across the two workflows with at least 3 each.
- 4 business rules: boundary (BR-01), decision with 2+ Booleans (BR-02), state change (BR-03), plus uniqueness (BR-04).
- 2 roles, ADMIN and USER.
- 18 risks on a 5x5 matrix: 13 product risks (R-01 to R-13) and 5 project risks (R-14 to R-18).
- 12 exit criteria and 3 release criteria with actual vs target, ending in HOLD.
- Traceability matrix at 17/17.
- Use cases: 2 UCs, each with 1 main, 3 alternative and 4 exception flows.
- File name Project_24I-3118_B.pdf/.zip follows the rule for a solo student. The zip contains .git (105 entries, 47 commits).

FINDINGS, ranked

L-01 | Mutation & CI gate (8) | Critical
- Evidence: PDF p.34-37 and §5.4 show "Fix PR ... PENDING", "Blocked PR ... PENDING", "GitHub runs PENDING". EC-12 reads "not executed (no remote, no push)". 08_test_completion_report.md §8 lists H1 and H3 as not done.
- Cost: the brief requires a documented fix through a pull request (red then green) and one PR the pipeline blocked. Only local dry-runs exist. The "correctly blocked pull request" part of the rubric is unproven. The PDF itself admits it.
- Fix: push to a public GitHub repo, set branch protection, run the fix PR (red then green) and the blocked PR, and paste the run URLs and screenshots into §5.4 and §12.

L-02 | Defect mgmt/RCA (7) and Monitoring (5) | Major
- Evidence: PDF §9 and §12 show GitHub issue links as "PENDING". Defects exist only as markdown and CSV (35 records, 34 unique). Every status is Open, so there is no real lifecycle (reopen rate 0.0 % is vacuous).
- Cost: the brief says "Defects: GitHub Issues with severity, priority, status and triage decision". Lifecycle evidence is thin.
- Fix: run scripts/team/create_github_issues.sh. Close DEF-A1-001 after the fix PR merges. Put the issue URLs in §9.

L-03 | Viva/AI record (20) | Critical
- Evidence: PDF p.73 says "Student verification status: PENDING". §5 of 09_ai_use_record.md is not completed. §2.2 says the work was done by AI agents and that the human effort "has not been spent yet". All 47 commits are by a single author, with Claude co-author trailers.
- Cost: the brief says anything the student cannot explain in the viva is treated as not theirs. A lenient marker still sees a record that discloses AI use but shows no human check or change. This puts the viva score at high risk.
- Fix: do the §5 verification: re-run each suite, write what you checked or changed with dates, and log HUMAN effort. Rehearse using 10_viva_prep.md. Rebuild the PDF.

L-04 | Test plan/estimation (7) | Major
- Evidence: PDF p.8 and p.10 say the plan baseline was "reconstructed on 2026-11-25" and that "no estimate was written before execution". Estimates are in human hours, with actuals about 14x smaller (7 % of E).
- Cost: the brief wants a plan kept updated and three-point estimates compared with actual effort. Reconstructed estimates look like after-the-fact evidence, and the comparison is not meaningful. The honest disclosure helps, but the marks are reduced.
- Fix: add student-side effort (review, rerun, viva prep) to the actuals and add a short note on why the comparison is still informative. Do not invent earlier dates.

L-05 | Report front matter / evidence links | Major
- Evidence: PDF p.1 says "Public repository PENDING". The §12 evidence-link table has about 10 rows of "PENDING - to be filled before submission".
- Cost: the brief requires a public GitHub link and evidence links in the PDF. The cover page says the PDF is not final.
- Fix: fill in the public URL, regenerate the PDF with the real links, and remove the PENDING markers.

L-06 | Security (6) / internal consistency | Minor
- Evidence: the executive summary (PDF p.2) says "12/12 (5 allowed, 7 denied)". EC-5 and §8.1 say "6 allowed, 6 denied". access_checks.json has 5 clear "allowed", 6 clear "denied" and 1 mixed list check.
- Cost: an obvious mismatch between sections that a marker will notice.
- Fix: use one count everywhere (5 allowed, 6 denied, 1 mixed or list).

L-07 | CI gate (8) | Minor to Major
- Evidence: .github/workflows/ still contains the upstream tests.yml. It has `git push || true` (line 97), `|| true` (line 96) and a prettier `|| echo` warning (line 327). pr-quality-gate.yml itself is clean ("no continue-on-error, no || true").
- Cost: the brief says "no escape hatches". A strict reader can count the leftover upstream workflows. They are probably not required checks, but this is unexplained.
- Fix: delete or disable the upstream workflows, or state in the report that they are inert and excluded from merge-gate.

L-08 | Static analysis (5) | Minor
- Evidence: the executive summary shows scope-only figures ("0 bugs, 0 vulnerabilities, 1 smell"). The whole backend has 18 bugs, 160 vulnerabilities and security rating D (PDF p.22). The whole-backend gate is "Sonar way" OK, but the scope gate was tuned to measured values (coverage 85 % floor, 86.2 % measured).
- Cost: the headline looks rosier than the whole-system result. The explanation is in §5.1, so this is mild.
- Fix: put the whole-backend figures, or a pointer to them, in the executive summary.

L-09 | White-box unit (16) | Minor
- Evidence: 100 % statement and branch is claimed only on the selected 239-statement scope. Out-of-scope serializer/permission classes are excluded. Sonar shows 86.2 % for the same files. Unit tests use SQLite, not Postgres. Six strict xfails exist.
- Cost: the scope exclusions are defended, so this is mild. A marker may still want an explicit uncovered-code justification table in the PDF.
- Fix: add one line to §5.2 pointing to area1_uncovered_justification.md.

L-10 | Performance (5) | Minor
- Evidence: perf was run while mutation testing was loading the CPU (about 380-400 %). Only POST /api/leads/ was measured, not W2. Recovery: 4/5 test-double cases pass plus 1 strict xfail (DEF-A3B-004), and real outages pass 2/2.
- Cost: the runs are disclosed as comparable-with-caveat. A rerun on a quiet host would strengthen the evidence.
- Fix: rerun k6 on an idle machine, or state the caveat next to the table.

L-11 | System and scope / group size | Minor
- Evidence: a solo submission. The brief says groups of two to three and the PDF says "must be confirmed with the instructor".
- Cost: nothing in the rubric is penalised if the instructor approved it.
- Fix: get written approval and quote it in §11.

L-12 | Layout | Minor
- Evidence: in the extracted text of PDF p.13-17, the risk register's "Test evidence" column wraps at about 8 characters per line, and the linked-defects cells are one token per line. The register is hard to read.
- Cost: presentation.
- Fix: widen those columns or move the evidence paths to a footnote.

Gaps I did not find: no fabricated numbers in the spot checks. Honesty about pending items is high.

MARKS (lenient)
| Component | Mark | Reason |
|---|---|---|
| System and scope | 5/5 | |
| Static analysis | 5/5 | |
| Test plan/estimation/traceability | 5/7 | L-04 |
| Risk register/exit criteria | 5/5 | |
| White-box unit | 15/16 | L-09 |
| API/integration | 10/10 | |
| Test data generation | 7/7 | |
| Use case spec | 3/3 | |
| Use case automation | 6/6 | |
| Mutation & CI gate | 5/8 | L-01, L-07 |
| Usability/accessibility | 5/5 | |
| Security | 5/6 | L-06 |
| Performance/recovery | 5/5 | L-10 caveat |
| Defect mgmt/RCA | 5/7 | L-02 |
| Monitoring/completion | 5/5 | |
| Viva/AI record | 10/20 | L-03 is the largest risk |
| Total | 111/120 | pre-viva estimate; the viva could swing it either way |

TOP 5 FIXES
1. Push the repo public and run the fix PR (red then green) and the blocked PR on GitHub Actions. Paste the URLs and screenshots into §5.4 and §12 (L-01, L-05).
2. Complete the student's verification section of the AI-use record. Rerun every suite yourself and rehearse the viva on every area (L-03).
3. Create the GitHub Issues from the prepared script. Close DEF-A1-001 after the fix PR merges so there is a real lifecycle (L-02).
4. Fill every PENDING placeholder, rebuild the PDF, and fix the 5/7 vs 6/6 access-decision mismatch (L-05, L-06).
5. Remove or neutralise the upstream workflows that contain `|| true`. Add the student's own effort to the estimation comparison (L-07, L-04).
