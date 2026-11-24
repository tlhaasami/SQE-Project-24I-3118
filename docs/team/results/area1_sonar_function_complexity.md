# SonarQube per-function complexity (probe profile, real scan)

Source: `docs/team/results/area1_raw/sonar/cc_probe_issues.json` (rules python:FunctionComplexity with threshold 1 and python:S3776 with threshold 0, so every function with cyclomatic > 1 or cognitive > 0 is reported with its value). Functions with cyclomatic 1 and cognitive 0 are absent.

| File | Line (def) | Cyclomatic (S1541) | Cognitive (S3776) |
|---|---|---|---|
| backend/common/permissions.py | 11 | 3 | 2 |
| backend/common/permissions.py | 56 | 2 | 1 |
| backend/common/permissions.py | 69 | 2 | 1 |
| backend/common/permissions.py | 78 | 3 | 2 |
| backend/common/permissions.py | 112 | 6 | 5 |
| backend/common/permissions.py | 161 | 4 | 3 |
| backend/leads/access.py | 16 | 3 | 2 |
| backend/leads/access.py | 36 | 2 | 1 |
| backend/leads/access.py | 43 | 2 | 1 |
| backend/leads/serializer.py | 123 | 3 | 2 |
| backend/leads/serializer.py | 159 | 3 | 2 |
| backend/leads/serializer.py | 170 | 1 (not reported) | 1 |
| backend/leads/serializer.py | 181 | 4 | 3 |
| backend/leads/serializer.py | 210 | 4 | 3 |
| backend/leads/serializer.py | 291 | 6 | 5 |
| backend/leads/serializer.py | 422 | 4 | 3 |
| backend/leads/serializer.py | 440 | 4 | 3 |
| backend/leads/serializer.py | 565 | 2 | 1 |
| backend/leads/serializer.py | 589 | 3 | 2 |
| backend/leads/services.py | 24 | 5 | 3 |
| backend/leads/services.py | 32 | 3 | 3 |
| backend/leads/services.py | 52 | 3 | 3 |
| backend/leads/services.py | 71 | 23 | 29 |
| backend/leads/source_rules.py | 45 | 10 | 10 |
| backend/leads/updates.py | 28 | 2 | 1 |
| backend/leads/updates.py | 36 | 15 | 22 |
