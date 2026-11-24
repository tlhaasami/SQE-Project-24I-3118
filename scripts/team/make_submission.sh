#!/usr/bin/env bash
# Build the submission zip (brief section 6): Project_24I-3118_B.zip with the
# repository at HEAD *including .git* (full commit history and branches).
#
#   bash scripts/team/make_submission.sh [OUT_DIR]     # default: ../submission
#
# * Content = a copy of .git + the files tracked at HEAD (git reset --hard).
#   Untracked / ignored files never enter the zip: node_modules, .venv*,
#   __pycache__, *.pyc, Playwright test-results, tests/team/.auth (minted
#   tokens), .env.docker.local, docker volumes, docs/team/report/build.
# * Refuses to run with uncommitted changes to tracked files (the zip must
#   equal HEAD); ALLOW_DIRTY=1 overrides.
# * Secret scan of the staged tree (JWTs, private keys, GitHub/API tokens);
#   any hit aborts. Known, accepted content: the ZAP evidence contains two
#   already-consumed, single-use magic-link tokens of the local dev stack
#   (docs/team/results/area3b_raw/security/zap_*); they grant nothing and are
#   left untouched because editing raw evidence is not allowed.
# * Verifies the result: extracts the zip to a temporary folder, runs
#   `git log` and `git status` inside it, then deletes the folder.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
NAME="Project_24I-3118_B"
OUT="${1:-$ROOT/../submission}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
PY="${PY:-$(command -v python3 || command -v python)}"

if [[ "${ALLOW_DIRTY:-0}" != "1" ]] && ! git diff --quiet HEAD --; then
  echo "uncommitted changes to tracked files; commit first (or ALLOW_DIRTY=1)" >&2
  git status --short >&2
  exit 1
fi

STAGE="$OUT/_staging"
rm -rf "$STAGE"
mkdir -p "$STAGE"
trap 'rm -rf "$STAGE" "$OUT/_verify_extract"' EXIT

echo "== stage HEAD $(git rev-parse --short HEAD) + .git"
# Copy .git, then let git itself materialise the tracked files of HEAD with the
# line endings stored in the repository (core.autocrlf=false: LF, so `git
# status` is clean on Linux and on Windows alike).
mkdir -p "$STAGE/$NAME"
cp -a .git "$STAGE/$NAME/.git"
rm -rf "$STAGE/$NAME/.git/worktrees"
git -C "$STAGE/$NAME" -c core.autocrlf=false reset --hard -q HEAD
if [[ -n "$(git -C "$STAGE/$NAME" status --porcelain --untracked-files=no)" ]]; then
  echo "staged tree differs from HEAD:" >&2
  git -C "$STAGE/$NAME" status --short --untracked-files=no | head -20 >&2
  exit 1
fi

echo "== secret scan"
# Allow-listed (upstream baseline 95ab5a7, not ours): two upstream unit-test
# fixtures whose "private keys" are literal placeholders ("not-a-real-key").
if grep -rIlE --exclude-dir=.git \
     --exclude=test_import_hardening.py --exclude=test_push.py \
     -e 'eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}' \
     -e '-----BEGIN [A-Z ]*PRIVATE KEY-----' \
     -e 'gh[pousr]_[A-Za-z0-9]{30,}' -e 'github_pat_[A-Za-z0-9_]{30,}' \
     -e 'sk-[A-Za-z0-9]{32,}' -e 'AKIA[0-9A-Z]{16}' \
     "$STAGE/$NAME"; then
  echo "possible secret(s) in the files above; aborting" >&2
  exit 1
fi
echo "no JWTs, private keys or API tokens found"

echo "== zip"
ZIP="$OUT/$NAME.zip"
rm -f "$ZIP"
"$PY" - "$STAGE" "$NAME" "$ZIP" <<'PY'
import os, sys, zipfile
stage, name, out = sys.argv[1:4]
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for dp, dns, fns in os.walk(os.path.join(stage, name)):
        dns.sort()
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            z.write(p, os.path.relpath(p, stage).replace(os.sep, "/"))
            n += 1
print(f"{n} files -> {out} ({os.path.getsize(out) / 1e6:.1f} MB)")
PY

echo "== verify extracted copy"
V="$OUT/_verify_extract"
rm -rf "$V"
mkdir -p "$V"
"$PY" -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$ZIP" "$V"
echo "top level: $(ls -A "$V")"
echo "inside $NAME/: $(ls -A "$V/$NAME" | tr '\n' ' ')"
echo "commits: $(git -C "$V/$NAME" rev-list --count HEAD); branches: $(git -C "$V/$NAME" branch --format='%(refname:short)' | tr '\n' ' ')"
git -C "$V/$NAME" log --oneline -5
if [[ -n "$(git -C "$V/$NAME" status --porcelain --untracked-files=no)" ]]; then
  echo "extracted copy differs from HEAD" >&2
  exit 1
fi
echo "extracted copy: git log works, working tree = HEAD"
echo "done: $ZIP"
