#!/usr/bin/env bash
# Re-run the starter suite on the untouched `baseline` commit in a clean, temporary git worktree,
# so files added later (pytest.ini, new tests) cannot influence the result.
# Usage (from the repository root, with .venv created):  bash tools/run_baseline.sh
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PY="$REPO/.venv/bin/python"
WT="$(mktemp -d)/baseline_check"

git -C "$REPO" worktree add --detach "$WT" baseline >/dev/null 2>&1 || { echo "worktree add failed"; exit 1; }
cd "$WT" || exit 1
echo "### baseline commit: $(git rev-parse --short HEAD)  ($(git log -1 --format=%s))"
"$PY" -m pytest -v -p no:cacheprovider
"$PY" -m pytest -p no:cacheprovider --cov=bookstore --cov-branch --cov-report=term-missing
cd "$REPO" && git worktree remove --force "$WT" && git worktree prune
