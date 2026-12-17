#!/bin/sh
# Evidence gate. Run this from the result repository before reporting or accepting any work.
# Usage: sh /tmp/gate.sh [repo-dir]
REPO="${1:-$PWD}"
cd "$REPO" || exit 1
echo "== HEAD =="
git log --oneline -1 2>&1
echo "== last commit files =="
git show --stat --oneline HEAD 2>&1 | head -20
echo "== working tree =="
git status --short 2>&1 | head -20
echo "== untracked or modified files above mean the work is NOT committed =="
