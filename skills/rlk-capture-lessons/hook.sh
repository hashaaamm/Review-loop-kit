#!/usr/bin/env bash
# Runs after Claude Code runs a `gh pr` command (see hook-guide.md). It acts on three of them:
#   merge   gh pr merge
#   ready   gh pr edit --add-label ready-to-merge     (CAPTURE_LESSONS_LABEL names another label)
#   lgtm    gh pr review --approve, or a comment or review that says LGTM
# CAPTURE_LESSONS_ON lists the ones you want (default: "merge ready lgtm").
# CAPTURE_LESSONS picks the mode:
#   ask (default)  tell Claude to run the skill in a background sub-agent of this session
#   force          start a separate background worker; Claude has no say in it
#   off            do nothing
# It never fails the command: whatever goes wrong here, it exits 0.
set -u
[ "${CAPTURE_LESSONS:-ask}" != off ] || exit 0
here=$(cd "$(dirname "$0")" && pwd)
input=$(cat)

say() { # text for Claude, as the JSON a PostToolUse hook returns
  jq -nc --arg t "$1" \
    '{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $t}}'
}

# The command as written, and without its quoted texts: a PR text that mentions `gh pr merge` is no merge.
raw=$(jq -r '.tool_input.command // ""' <<<"$input" 2>/dev/null)
bare=$(jq -r '.tool_input.command // "" | gsub("\"(\\\\.|[^\"\\\\])*\"|\u0027[^\u0027]*\u0027"; "_"; "s")' \
  <<<"$input" 2>/dev/null)
label=${CAPTURE_LESSONS_LABEL:-ready-to-merge}

event="" part=""
while read -r line; do
  case "$line" in
    *" --help"*) continue ;;
    "gh pr merge"*) event=merge ;;
    "gh pr edit "*--add-label*) [[ "$raw" != *"$label"* ]] || event=ready ;;
    "gh pr review "*--approve* | "gh pr review "*" -a"*) event=lgtm ;;
    "gh pr comment"* | "gh pr review"*) ! grep -qiw lgtm <<<"$raw" || event=lgtm ;;
  esac
  part=$line
  [ -z "$event" ] || break
done <<<"${bare//[;&|]/$'\n'}"
[ -n "$event" ] || exit 0
[[ " ${CAPTURE_LESSONS_ON:-merge ready lgtm} " == *" $event "* ]] || exit 0

if [ "${CAPTURE_LESSONS:-ask}" != force ]; then
  say "A pull request was just merged, marked ready to merge, or approved ($event). Run the rlk-capture-lessons skill once with that PR's number. It works in a background sub-agent, so carry on and do not wait for it. Skip it when it already ran on this PR and nothing changed since, or when the PR's branch starts with lessons/."
  exit 0
fi

# The PR: the number or link given to the command, else the PR of the current branch.
case "$part " in
  *" -R"* | *" --repo"*)
    say "rlk-capture-lessons did not start: the command named a repository. Run /rlk-capture-lessons <number> in that project."
    exit 0
    ;;
esac
cwd=$(jq -r '.cwd // "."' <<<"$input")
cd "$cwd" 2>/dev/null || exit 0
pr=$(tr ' ' '\n' <<<"$part" | sed -nE 's#^(https://[^ ]*/pull/)?([0-9]+)$#\2#p' | head -n 1)
[ -n "$pr" ] || pr=$(gh pr view --json number --jq .number 2>/dev/null)
if ! [[ "$pr" =~ ^[0-9]+$ ]]; then
  say "rlk-capture-lessons did not start: the number of the PR was not found. Run /rlk-capture-lessons <number>."
  exit 0
fi

# `gh pr merge --auto` leaves the PR open until its checks pass: it is ready, not merged.
args=("$pr")
if [ "$event" != merge ] || [[ "$part " == *" --auto "* ]]; then args+=(--open); fi
log="${TMPDIR:-/tmp}/rlk-capture-lessons-$pr.log"
nohup bash "$here/worker.sh" "${args[@]}" >>"$log" 2>&1 </dev/null &
say "rlk-capture-lessons is running on PR $pr in a separate background process. Do not run the skill yourself. Its log is $log."
exit 0
