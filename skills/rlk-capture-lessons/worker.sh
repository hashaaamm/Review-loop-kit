#!/usr/bin/env bash
# Runs the rlk-capture-lessons skill on one pull request, in a throwaway worktree, without a person.
# Usage: bash worker.sh <PR number> [--open] [--dry-run]     Started by hook.sh in force mode.
#   --open      also when the PR is not merged yet, because it is approved or ready to merge
#   --dry-run   post and push nothing
set -euo pipefail
check=${CAPTURE_LESSONS_CHECK:-pre-commit run} # the command that runs this repository's own checks

pr=${1:?a PR number}
[[ "$pr" =~ ^[0-9]+$ ]] || { echo "not a PR number: $pr" >&2; exit 2; }
shift
open="" dry=""
for option in "$@"; do
  case "$option" in
    --open) open=yes ;;
    --dry-run) dry=--dry-run ;;
    *) echo "unknown option: $option" >&2; exit 2 ;;
  esac
done
branch="lessons/pr-$pr"

IFS=$'\t' read -r state base head < <(gh pr view "$pr" --json state,baseRefName,headRefName \
  --jq '[.state, .baseRefName, .headRefName] | @tsv')
case "$state$open" in
  MERGED* | OPENyes) ;;
  *) echo "PR $pr is not merged ($state): nothing to do"; exit 0 ;;
esac
case "$head" in lessons/*) echo "PR $pr came from this skill: nothing to do"; exit 0 ;; esac

repo=$(git rev-parse --show-toplevel)
# An approval and a merge often come seconds apart: one run at a time for each PR of this repository.
lock="$(cd "$(git rev-parse --git-common-dir)" && pwd)/rlk-capture-lessons-$pr.lock"
if ! (set -C; echo $$ >"$lock") 2>/dev/null; then
  if kill -0 "$(cat "$lock")" 2>/dev/null; then echo "already running on PR $pr: nothing to do"; exit 0; fi
  echo $$ >"$lock" # left behind by a run that was killed
fi
dir=""
clean_up() {
  cd "$repo"
  if [ -n "$dir" ]; then
    git worktree remove --force "$dir/repo" 2>/dev/null || true
    rm -rf "$dir"
  fi
  rm -f "$lock"
}
trap clean_up EXIT
dir=$(mktemp -d "${TMPDIR:-/tmp}/rlk-capture-lessons-$pr.XXXXXX")
git -C "$repo" fetch --quiet origin "$base"
git -C "$repo" worktree add --quiet --detach "$dir/repo" "origin/$base"
cd -P "$dir/repo" # its real path, as Claude writes it: on macOS the temporary folder is a link
skill=.claude/skills/rlk-capture-lessons
[ -f "$skill/SKILL.md" ] || { echo "the skill is not on $base yet" >&2; exit 1; }

# Where a new rule goes. There is no chat here, and `pr` needs the link that setup makes.
rules=comment
if [ "${CAPTURE_LESSONS_RULES:-}" = pr ]; then
  if [ -L .claude/rules/lessons ] && [ "$(readlink .claude/rules/lessons)" = ../../docs/agent-rules ]; then
    rules="pr"
  else
    echo "no link .claude/rules/lessons on $base: a new rule goes in the summary (run /rlk-capture-lessons setup)"
  fi
fi

# Only what the skill needs. It can push this one branch and nothing else.
allow=(
  Read Grep Glob Edit Write
  "Bash(gh pr view *)" "Bash(gh pr list *)" "Bash(gh pr diff *)" "Bash(gh pr checks *)"
  "Bash(gh run list *)" "Bash(gh run view *)" "Bash(gh issue view *)"
  "Bash(python3 -I $skill/chats.py $pr)" "Bash(python3 -I $PWD/$skill/chats.py $pr)"
  "Bash(git status *)" "Bash(git diff *)" "Bash(git log *)" "Bash(git show *)"
  "Bash(git add *)" "Bash(git commit *)" "Bash($check)" "Bash($check *)"
)
# Comments on lines of code, of this PR and of the recent ones it is compared with.
for n in "$pr" $(gh pr list --state merged --limit 11 --json number --jq '.[].number'); do
  # Exact commands: with a `*` at the end, `gh api` could also post.
  allow+=("Bash(gh api repos/{owner}/{repo}/pulls/$n/comments)"
    "Bash(gh api repos/{owner}/{repo}/pulls/$n/comments --paginate)")
done
if [ -z "$dry" ]; then
  allow+=(
    "Bash(git switch -c $branch)" "Bash(git push origin $branch)"
    "Bash(gh pr create --base $base --head $branch *)" "Bash(gh pr comment $pr --body-file *)"
  )
fi

# CAPTURE_LESSONS=off keeps this run from starting another one.
CAPTURE_LESSONS=off claude -p "/rlk-capture-lessons $pr --here --rules $rules $dry" \
  --permission-mode dontAsk --max-budget-usd "${CAPTURE_LESSONS_BUDGET:-3}" --strict-mcp-config \
  --allowedTools "${allow[@]}" </dev/null
