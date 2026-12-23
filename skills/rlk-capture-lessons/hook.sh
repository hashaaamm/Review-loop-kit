#!/usr/bin/env bash
# Runs after Claude Code runs `gh pr merge` (see hook-guide.md). CAPTURE_LESSONS picks the mode:
#   ask (default)  tell Claude to run the skill in a background sub-agent of this session
#   force          start a separate background worker; Claude has no say in it
#   off            do nothing
# It never fails the merge: whatever goes wrong here, it exits 0.
set -u
here=$(cd "$(dirname "$0")" && pwd)
input=$(cat)

say() { # text for Claude, as the JSON a PostToolUse hook returns
  jq -nc --arg t "$1" \
    '{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $t}}'
}

case "${CAPTURE_LESSONS:-ask}" in
  off) exit 0 ;;
  force) ;;
  *)
    say "A gh pr merge command just ran. If it merged a pull request, run the rlk-capture-lessons skill once with that PR's number. It works in a background sub-agent, so carry on and do not wait for it. Skip it when nothing was merged yet (--auto, --help), or when the merged branch starts with lessons/."
    exit 0
    ;;
esac

# The PR: the number or link given to the command, else the PR of the current branch.
command=$(jq -r '.tool_input.command // ""' <<<"$input")
cwd=$(jq -r '.cwd // "."' <<<"$input")
cd "$cwd" 2>/dev/null || exit 0
pr=$(sed -nE 's/.*gh pr merge([^;&|]*).*/\1/p' <<<"$command" | tr ' ' '\n' |
  sed -nE 's#^(https://[^ ]*/pull/)?([0-9]+)$#\2#p' | head -n 1)
[ -n "$pr" ] || pr=$(gh pr view --json number --jq .number 2>/dev/null)
if ! [[ "$pr" =~ ^[0-9]+$ ]]; then
  say "rlk-capture-lessons did not start: the number of the merged PR was not found. Run /rlk-capture-lessons <number>."
  exit 0
fi

log="${TMPDIR:-/tmp}/rlk-capture-lessons-$pr.log"
nohup bash "$here/worker.sh" "$pr" >"$log" 2>&1 </dev/null &
say "rlk-capture-lessons is running on PR $pr in a separate background process. Do not run the skill yourself. Its log is $log."
exit 0
