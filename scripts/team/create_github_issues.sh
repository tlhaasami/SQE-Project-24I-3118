#!/usr/bin/env bash
# Create one GitHub issue per defect record (docs/team/defects/DEF-*.md) with
# severity / priority / status / category / area / risk labels. Run once after
# the repository has been pushed to GitHub and `gh auth login` is done; it is
# idempotent (an issue whose title starts with "[DEF-id]" is reused).
#
#   python scripts/team/build_mgmt_artifacts.py     # refresh docs/team/mgmt/github_issues.json
#   bash scripts/team/create_github_issues.sh        # add DRY_RUN=1 to only print the commands
#
# Input : docs/team/mgmt/github_issues.json (title, labels, body_file = the defect record)
# Output: docs/team/mgmt/github_issue_urls.tsv (defect id -> issue URL). Records that are
#         Fixed / Closed are created and then closed with a triage comment (after all
#         issues exist, so the duplicate can link its master issue), so the lifecycle is
#         visible on GitHub.
set -euo pipefail
cd "$(dirname "$0")/../.."
JSON=docs/team/mgmt/github_issues.json
OUT=docs/team/mgmt/github_issue_urls.tsv
run() { if [ "${DRY_RUN:-0}" = "1" ]; then printf 'DRY:'; printf ' %q' "$@"; echo; else "$@"; fi; }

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
status:in-progress	5319e7	Lifecycle: in progress (fix pull request open)
status:fixed	0e8a16	Lifecycle: fixed and verified by re-test
status:closed	cccccc	Lifecycle: closed without fix (duplicate / won't fix)
duplicate	cfd3d7	Duplicate of another record
wontfix	ffffff	Will not be fixed
EOF

TSV="$(mktemp)"
trap 'rm -f "$TSV"' EXIT
# tr -d '\r': Python on Windows writes CRLF, which would corrupt the last column.
python - "$JSON" <<'PY' | tr -d '\r' > "$TSV"
import json, sys
for i in json.load(open(sys.argv[1], encoding="utf-8")):
    print("\t".join([i["defect_id"], i["title"], ",".join(i["labels"]), i["body_file"],
                     "1" if i["close_after_create"] else "0", i["close_reason"]]))
PY

# area / risk / category labels are created on the fly
cut -f3 "$TSV" | tr ',' '\n' | grep -E '^(area|risk|category):' | sort -u | while read -r l; do
  case "$l" in category:*) c=c5def5 ;; *) c=ededed ;; esac
  run gh label create "$l" --color "$c" --force
done

existing() {   # URL of an issue whose title starts with "[DEF-id]" (any state), else empty
  gh issue list --state all --limit 300 --json title,url \
    --jq ".[] | select(.title | startswith(\"[$1]\")) | .url" | head -1
}

: > "$OUT"
closes=()
while IFS=$'\t' read -r id title labels body close reason; do
  url=""
  [ "${DRY_RUN:-0}" = "1" ] || url="$(existing "$id")"
  [ -n "$url" ] || url="$(run gh issue create --title "$title" --body-file "$body" --label "$labels")"
  printf '%s\t%s\n' "$id" "$url" | tee -a "$OUT"
  if [ "$close" = "1" ]; then closes+=("$id|$url|$body|$reason"); fi
done < "$TSV"

for c in ${closes[@]+"${closes[@]}"}; do
  IFS='|' read -r id url body reason <<< "$c"
  if [ "${DRY_RUN:-0}" = "1" ]; then echo "DRY: close $id ($reason)"; continue; fi
  [ "$(gh issue view "$url" --json state --jq .state)" = "CLOSED" ] && continue
  st="$(grep -m1 '^| Status' "$body" | cut -d'|' -f3 | sed 's/^ *//;s/ *$//')"
  msg="Triage (test management, from the defect record ${body}): ${st}"
  master="$(printf '%s' "$st" | grep -oE 'Duplicate of DEF-[A-Z0-9]+-[0-9]+' | grep -oE 'DEF-[A-Z0-9]+-[0-9]+' | head -1)" || master=""
  if [ -n "$master" ]; then
    murl="$(awk -F'\t' -v m="$master" '$1 == m {print $2}' "$OUT")"
    msg="Duplicate of ${murl:-$master}. ${msg}"
  fi
  gh issue close "$url" --reason "$reason" --comment "$msg"
done
echo "created/reused $(wc -l < "$OUT") issues -> $OUT"
