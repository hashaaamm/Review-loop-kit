#!/usr/bin/env bash
# Runs the rlk-capture-lessons skill on one merged PR, in a throwaway worktree, without a person.
# Usage: bash worker.sh <PR number> [--dry-run]     Started by hook.sh in force mode.
set -euo pipefail
check=${CAPTURE_LESSONS_CHECK:-pre-commit run} # the command that runs this repository's own checks

pr=${1:?a PR number}
[[ "$pr" =~ ^[0-9]+$ ]] || { echo "not a PR number: $pr" >&2; exit 2; }
dry=${2:-}
branch="lessons/pr-$pr"

IFS=$'\t' read -r state base head < <(gh pr view "$pr" --json state,baseRefName,headRefName \
  --jq '[.state, .baseRefName, .headRefName] | @tsv')
[ "$state" = MERGED ] || { echo "PR $pr is not merged ($state): nothing to do"; exit 0; }
case "$head" in lessons/*) echo "PR $pr came from this skill: nothing to do"; exit 0 ;; esac

repo=$(git rev-parse --show-toplevel)
dir=$(mktemp -d "${TMPDIR:-/tmp}/rlk-capture-lessons-$pr.XXXXXX")
trap 'cd "$repo"; git -C "$repo" worktree remove --force "$dir/repo" 2>/dev/null || true; rm -rf "$dir"' EXIT
git -C "$repo" fetch --quiet origin "$base"
git -C "$repo" worktree add --quiet --detach "$dir/repo" "origin/$base"
cd "$dir/repo"
[ -f .claude/skills/rlk-capture-lessons/SKILL.md ] || { echo "the skill is not on $base yet" >&2; exit 1; }

# Only what the skill needs. It can push this one branch and nothing else.
allow=(
  Read Grep Glob Edit Write
  "Bash(gh pr view *)" "Bash(gh pr list *)" "Bash(gh pr diff *)" "Bash(gh pr checks *)"
  "Bash(gh run list *)" "Bash(gh run view *)"
  "Bash(git status *)" "Bash(git diff *)" "Bash(git log *)" "Bash(git show *)"
  "Bash(git add *)" "Bash(git commit *)" "Bash($check)" "Bash($check *)"
)
# Comments on lines of code, of this PR and of the recent ones it is compared with.
for n in "$pr" $(gh pr list --state merged --limit 11 --json number --jq '.[].number'); do
  allow+=("Bash(gh api repos/{owner}/{repo}/pulls/$n/comments --paginate)")
done
if [ "$dry" != --dry-run ]; then
  allow+=(
    "Bash(git switch -c $branch)" "Bash(git push origin $branch)"
    "Bash(gh pr create --base $base --head $branch *)" "Bash(gh pr comment $pr --body-file *)"
  )
fi

# CAPTURE_LESSONS=off keeps this run from starting another one.
CAPTURE_LESSONS=off claude -p "/rlk-capture-lessons $pr --here $dry" \
  --permission-mode dontAsk --max-budget-usd "${CAPTURE_LESSONS_BUDGET:-3}" --strict-mcp-config \
  --allowedTools "${allow[@]}" </dev/null
