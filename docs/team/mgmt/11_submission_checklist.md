# 11 Submission checklist: remaining HUMAN steps

**Update 2026-11-29 (GitHub execution, AI agent with the student's authorisation):** items 3-7 were executed on GitHub in https://github.com/tlhaasami/SQE-Project-24I-3118 (account tlhaasami): push, branch protection (`ci_scenarios/branch_protection.json`), the first pipeline runs and one CI fix (`ci_scenarios/README.md` s.6), fix PR #36 red -> green -> merged, blocked PR #21 refused, 37 GitHub Issues, PDF + zip rebuilt. Items 2, 8 and 9 remain the student's. Everything else below must be done by the student. Apart from that update, none of it has been done by the AI agents, and nothing in the repository or the PDF may claim it before it happens. The PDF shows each missing item as **"PENDING - to be filled before submission"**. Work top to bottom; tick each box with the date.

State at hand-over (2026-11-25, after the teacher-review round): all tests and documents committed; three teacher-agent reviews recorded (`reviews/`, `09_ai_use_record.md` s.2.2) and their AI-fixable findings fixed; all four team CI suites dry-run locally (`ci_scenarios/review_dryrun/`); SonarQube container stopped; shared-stack frontend serves the a11y fix; PDF and zip rebuilt in `../submission/` from the current `main`; `scripts/team/check_report_consistency.py` PASS.

**Open items only the human can do** (raised by the moderate and strict reviewers; each has a section below):

| # | Item | Reviewer ids | Section |
|---|---|---|---|
| 1 | ~~Written instructor approval for a solo submission~~ **done 2026-11-29: approved** | M-05, S-02, L-11 | 0 |
| 2 | Verify every AI output and record it (`09` s.5 and s.6), log HUMAN effort, fill the weekly log of `07` | M-03, S-01, L-03, M-09 | 1 |
| 3 | ~~Public GitHub repository, link in the PDF~~ **done 2026-11-29** | M-02, S-04, L-05 | 2 |
| 4 | ~~Branch protection on `main` requiring `merge-gate`~~ **done 2026-11-29** | S-03 | 3 |
| 5 | ~~Fix PR red -> green and blocked PR on GitHub Actions, URLs~~ **done 2026-11-29** (screenshots optional, not taken) | M-01, S-03, L-01 | 4 |
| 6 | ~~GitHub Issues for the 37 records; close DEF-A1-001 via the merged PR~~ **done 2026-11-29** | M-04, L-02 | 5 |
| 7 | ~~Rebuild PDF + zip with the real links~~ **done 2026-11-29** (rebuild again after your own verification edits) | M-02 | 6 |
| 8 | Registration row in the Section B sheet | M-05, S-02 | 7 |
| 9 | Rehearse the viva incl. both live tasks | S-01 (15 hard questions in `reviews/teacher_review_strict.md`) | 8 |

**Finalising the PDF:** every link in the PDF comes from `docs/team/links.yaml` (repository URL, Actions run URLs, issue-URL file, registration flag). Fill it, commit, and run `.venv-report/Scripts/python scripts/team/build_report.py` then `bash scripts/team/make_submission.sh` (section 6); nothing else needs editing by hand.

## 0. Group size (do this first)

- [x] **Done 2026-11-29: the instructor approved the solo submission** (as reported by the student, Talha Sami, 24I-3118, on 2026-11-29). Background: the brief says "Groups of two to three students" and the Section B registration tab says "Groups must have 2 or 3 members. No exemptions."; the student asked the instructor, who granted the exemption for this solo project. Keep the instructor's reply (message / e-mail) with your records so it can be shown in the viva. File names (`Project_24I-3118_B.*`) and the solo area ownership (one person owns areas 1, 2, 3 and test management) stay as they are.

## 1. Verify the AI-assisted work (brief s.7: "check every output")

- [ ] Work through `09_ai_use_record.md` s.5 row by row: run the named command, read the named file, mark the row with the date and what you checked or changed. Do not tick a row you have not done.
- [ ] Do the manual checks in `09_ai_use_record.md` s.6 (re-run each runner once, read every document).
- [ ] Work through the "Student actions before submission" table (`09_ai_use_record.md` s.6) and compare each number.
- [ ] Add any further AI use to `09_ai_use_record.md` s.2 (the three teacher-agent reviews and the review-fix round are already recorded there), with your changes. Keep the transcripts (s.3).
- [ ] Log your own verification effort in `docs/team/effort_log.csv` (area `HUMAN`).

## 2. Public GitHub repository

```bash
gh auth login
gh repo create <your-user>/<repo-name> --public --source . --remote origin --description "SE3002 SQE: automated testing of BottleCRM (Django-CRM) Leads"
git push -u origin main
git push origin ci-scenario/fix-def-a1-001 ci-scenario/blocked-uncovered-delete-rule
```

- [ ] Repository is public and shows the full history (`git log` on GitHub).
- [ ] Put the URL into `docs/team/links.yaml` (`repo_url`).

## 3. Branch protection and environment (`ci_scenarios/README.md` s.0)

- [ ] Wait for the first `PR quality gate` run on `main` to finish (it creates the `merge-gate` check). Record its URL as `ci_runs.main_push_run`. If a job fails, read the log and fix the cause; never add `continue-on-error` or `|| true`.
- [ ] Settings -> Branches: protect `main`, require a PR, require status check `merge-gate`, require up-to-date branches, no bypass for admins, block force pushes.
- [ ] Settings -> Environments: `production`, deployment branches `main` only.

## 4. The two pull-request scenarios (`ci_scenarios/README.md` s.1-2)

- [ ] Fix PR (DEF-A1-001): branch from `main`, `git am docs/team/ci_scenarios/fix_pr/0001-*.patch`, push, open the PR -> expect **red** (`unit-coverage` fails, `merge-gate` blocks). Screenshot + run URL.
- [ ] Then `git am docs/team/ci_scenarios/fix_pr/0002-*.patch`, push -> expect **green**. Screenshot + run URL. Merge.
- [ ] Blocked PR: branch from `main`, `git am docs/team/ci_scenarios/blocked_pr/0001-*.patch`, push, open the PR -> expect **red** and the merge button blocked. Screenshot + run URL. Leave it open or close it unmerged.
- [ ] Record all URLs in `ci_scenarios/README.md` s.3 **and** in `docs/team/links.yaml` (`ci_runs.*`). Save the screenshots under `docs/team/ci_scenarios/screenshots/`.
- [ ] After the fix PR is merged: set DEF-A1-001 to Closed in `docs/team/defects/DEF-A1-001.md`, re-run `python scripts/team/build_mgmt_artifacts.py`, update `04_exit_criteria.md` / `08_test_completion_report.md` (RC-1 then counts 5 open Majors, EC-12 becomes met if both runs behaved as expected). The decision stays HOLD unless RC-1 and RC-3 reach 0.

## 5. GitHub Issues (brief s.2 "Defects: GitHub Issues")

```bash
DRY_RUN=1 bash scripts/team/create_github_issues.sh   # prints what it would do
bash scripts/team/create_github_issues.sh             # creates labels + 37 issues, writes docs/team/mgmt/github_issue_urls.tsv
```

- [ ] Check a few issues on GitHub (severity, priority, status, triage labels). Close the ones whose status is Fixed / Closed.
- [ ] Commit `docs/team/mgmt/github_issue_urls.tsv`; the PDF build reads it (`github_issue_urls_tsv` in `links.yaml`) and shows each issue link in the findings register.

## 6. Rebuild the PDF and the zip (one command each)

```bash
.venv-report/Scripts/python scripts/team/build_report.py    # reads docs/team/links.yaml -> ../submission/Project_24I-3118_B.pdf
.venv-report/Scripts/python scripts/team/check_report_consistency.py   # PDF numbers == result files (must print RESULT: PASS)
git add -A docs/team && git commit -m "docs: real GitHub links, issues, verification record"
bash scripts/team/make_submission.sh                        # -> ../submission/Project_24I-3118_B.zip (with .git), verified
```

(First time only: `python -m venv .venv-report && .venv-report/Scripts/python -m pip install markdown pyyaml pymupdf matplotlib`; the e2e Playwright install in `tests/team/e2e` provides Chromium.)

- [ ] Search the new PDF for unfinished placeholders: only items you deliberately leave open may remain, and each must be explained.
- [ ] Build the zip **after** the last commit (the script refuses uncommitted changes) and push the same commit to GitHub.
- [ ] File names exactly `Project_24I-3118_B.pdf` and `Project_24I-3118_B.zip` (pairs/groups: all roll numbers, brief s.6).

## 7. Registration (Section B tab of the shared sheet)

Columns of the tab: Member 1 Roll Number | Member 2 Roll Number | Member 3 Roll Number (if applicable) | Original GitHub Repository URL | Project Description. Draft row (only after step 0 is settled; check that nobody in Section B has registered Django-CRM first):

| Member 1 | Member 2 | Member 3 | Original GitHub Repository URL | Project Description |
|---|---|---|---|---|
| 24I-3118 | | | https://github.com/Django-CRM/Django-CRM | BottleCRM (Django-CRM) is an open-source, multi-tenant CRM (Django REST Framework, SvelteKit, PostgreSQL; MIT) and our chosen MIS. The selected module is Leads, with two related workflows: (1) create a lead and (2) change a lead's status / convert it into an Account, Contact and Opportunity. The Lead record created by workflow 1 is read and changed by workflow 2. |

- [ ] Registered (the sheet asks for the *original* upstream URL; your own public repository https://github.com/tlhaasami/SQE-Project-24I-3118 is already in the PDF via `links.yaml`). Then set `registration.sheet_row_done: true` in `links.yaml` and rebuild the PDF. **Still open (student).**

## 8. Viva preparation

- [ ] Rehearse with `10_viva_prep.md`: re-run one test per area and explain its assertions; explain every component (the viva can zero any component you cannot explain).
- [ ] Live task drill: a business-rule change (e.g. probability limit 100 -> 50) and an updated spec (`openapi/demo_changed_spec.yaml`): predict which tests and which pipeline gate fail, make the change, show the result (`results/area2_regeneration_demo.md`).
- [ ] Be ready to show the commit history (`git log --format='%h %an %s'`) and to say which commits were AI-assisted (all carry a `Co-Authored-By: Claude ...` trailer; the trailer text does not always name the model that ran, `09_ai_use_record.md` s.1).

## 9. Known items to be able to explain

- The ZAP evidence (`docs/team/results/area3b_raw/security/zap_*`) contains two magic-link tokens of the local dev stack in URLs. They were single-use, already consumed during the run, and grant nothing; they were not scrubbed because raw evidence must not be edited.
- `.env.docker` is the upstream development configuration (default passwords for the local containers), not a secret.
- Commit trailers: 43 commits say "Claude Sonnet 5.5", 13 say "Claude Opus 5.5" (before the final pass); the models that ran were mostly Opus 5.5 (main session Sonnet 5.5). Real counts and reasons: `09_ai_use_record.md` s.1.
- The local SonarQube admin password used on 2026-11-24/25 was a throw-away for a local, now-stopped container; the scripts now default to a placeholder, but the old value remains in git history (it grants nothing outside that container).
- All management documents (plan, estimates, risk register, exit criteria, progress reports) are retrospective and say so; the use-case specification was committed after the UC-01 tests (`use_cases.md`, document history).
- `scripts/team/reproduce_all.sh` chains the runners but was not executed end to end as one command.
