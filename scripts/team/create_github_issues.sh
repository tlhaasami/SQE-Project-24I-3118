#!/usr/bin/env bash
# Create one GitHub issue per defect record (docs/team/defects/DEF-*.md) with
# severity / priority / status / area / risk labels. NOT run yet: the human runs
# it once, after the repository has been pushed to GitHub and `gh auth login` is done.
#
#   python scripts/team/build_mgmt_artifacts.py     # refresh docs/team/mgmt/github_issues.json
#   bash scripts/team/create_github_issues.sh        # add DRY_RUN=1 to only print the commands
#
# Input : docs/team/mgmt/github_issues.json (title, labels, body_file = the defect record)
# Output: docs/team/mgmt/github_issue_urls.tsv (defect id -> issue URL); add the URLs to the
#         defect records / 06_defect_log.md afterwards. Records that are Fixed / Closed are
#         created and then closed with a comment, so the lifecycle is visible on GitHub.
set -euo pipefail
cd "$(dirname "$0")/../.."
JSON=docs/team/mgmt/github_issues.json
OUT=docs/team/mgmt/github_issue_urls.tsv
run() { if [ "${DRY_RUN:-0}" = "1" ]; then printf 'DRY: %q ' "$@"; echo; else "$@"; fi; }

command -v gh >/dev/null || { echo "gh CLI not found"; exit 1; }
[ "${DRY_RUN:-0}" = "1" ] || gh auth status >/dev/null

# labels (idempotent: --force updates colour/description if the label exists)
while IFS=$'\t' read -r name color desc; do
  run gh label create "$name" --color "$color" --description "$desc" --force
done <<'EOF'
defect	d73a4a	Defect found by the SE3002 test team
severity:critical	b60205	Severity Critical
severity:major	d93f0b	Severity Major
severity:minor	fbca04	Severity Minor
severity:trivial	c2e0c6	Severity Trivial
priority:high	b60205	Priority High
priority:medium	fbca04	Priority Medium
priority:low	0e8a16	Priority Low
status:open	1d76db	Lifecycle: open (accepted, not fixed)
status:fixed	0e8a16	Lifecycle: fixed and verified by re-test
status:closed	cccccc	Lifecycle: closed without fix (duplicate / won't fix)
duplicate	cfd3d7	Duplicate of another record
wontfix	ffffff	Will not be fixed
EOF

python - "$JSON" <<'PY' > /tmp/sqe_issues.tsv
import json, sys
for i in json.load(open(sys.argv[1], encoding="utf-8")):
    print("\t".join([i["defect_id"], i["title"], ",".join(i["labels"]), i["body_file"],
                     "1" if i["close_after_create"] else "0", i["close_reason"]]))
PY
# area / risk labels are created on the fly
cut -f3 /tmp/sqe_issues.tsv | tr ',' '\n' | grep -E '^(area|risk):' | sort -u | while read -r l; do
  run gh label create "$l" --color ededed --force
done

: > "$OUT"
while IFS=$'\t' read -r id title labels body close reason; do
  url=$(run gh issue create --title "$title" --body-file "$body" --label "$labels")
  echo -e "$id\t$url" | tee -a "$OUT"
  if [ "$close" = "1" ] && [ "${DRY_RUN:-0}" != "1" ]; then
    gh issue close "$url" --reason "$reason" --comment "Lifecycle state from the defect record: $(grep -m1 '^| Status' "$body" | cut -d'|' -f3 | sed 's/^ *//;s/ *$//')"
  fi
done < /tmp/sqe_issues.tsv
echo "created $(wc -l < "$OUT") issues -> $OUT"
