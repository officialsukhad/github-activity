#!/usr/bin/env bash
# Shared for Ubuntu cron and manually triggered GitHub Actions.
# The latest remote main is always the source of truth for the counter.
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ "$(git branch --show-current)" != "main" ]]; then
  echo "ERROR: Run this script from a checkout of main." >&2
  exit 1
fi

# Do not overwrite unrelated local work on the Ubuntu server.
if [[ -n "$(git status --porcelain)" ]]; then
  echo "ERROR: Repository has uncommitted files; preserve them before retrying." >&2
  exit 1
fi

git fetch --quiet origin "+refs/heads/main:refs/remotes/origin/main"
if ! git merge-base --is-ancestor HEAD origin/main; then
  echo "ERROR: Local main has unpublished commits; refusing to discard them." >&2
  exit 1
fi

# A concurrent VPS/manual push may race. Retry from latest remote state.
for attempt in 1 2 3 4 5; do
  echo "Rotation attempt $attempt/5"
  git fetch --quiet origin "+refs/heads/main:refs/remotes/origin/main"
  git reset --hard origin/main

  python3 scripts/rotate_activity.py
  git add -A -- activity/

  if git diff --cached --quiet; then
    echo "No activity changes to commit"
    exit 0
  fi

  step="$(tr -d '\r\n' < activity/counter.txt)"
  git -c user.name="Sukhad Sahay" -c user.email="officialsukhad@gmail.com" \
    commit -m "chore(activity): automated rotation $step/10 [skip ci]"

  if git push origin HEAD:refs/heads/main; then
    echo "Successfully pushed activity step $step/10"
    exit 0
  fi

  echo "Remote moved before push; retrying using latest counter..."
  sleep 3
done

echo "ERROR: Could not push after 5 attempts." >&2
exit 1
