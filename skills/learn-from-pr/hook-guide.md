# Run learn-from-pr after every merge

Installing the skill turns nothing on: until you add the hook below, it runs only when you ask for
it. With the hook, it runs each time Claude Code runs `gh pr merge`.

## Add the hook

The skill has to be in the project, at `.claude/skills/learn-from-pr/` (`npx skills add` puts it
there; the Claude Code plugin does not). You need `gh` (signed in) and `jq`. Add this to the project's
`.claude/settings.json`, next to any hooks it already has, then start a new session:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(gh pr merge *)",
            "command": "bash \"$CLAUDE_PROJECT_DIR/.claude/skills/learn-from-pr/hook.sh\"",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

To have it for yourself only, put it in `.claude/settings.local.json` and keep that file out of git.

## Choose the mode

`LEARN_FROM_PR` decides what [`hook.sh`](hook.sh) does after a merge:

| Mode | What it does | Sure to run? | Permissions |
| --- | --- | --- | --- |
| `ask` (default) | Tells Claude to run the skill, which works in a background sub-agent of your session | Nearly always: Claude still decides | Those of your session |
| `force` | Starts [`worker.sh`](worker.sh), a separate `claude -p` in the background | Yes, Claude has no say | A short fixed list |
| `off` | Nothing | - | - |

For `force`, set this in `.claude/settings.local.json`, then start a new session:

```json
{
  "env": {
    "LEARN_FROM_PR": "force",
    "LEARN_FROM_PR_CHECK": "npm test"
  }
}
```

`LEARN_FROM_PR_CHECK` is the command that runs your project's own checks; without it the worker uses
`pre-commit run`.

Force mode also needs `claude` on your `PATH`, and the skill committed on the branch you merge into. The
worker makes a worktree of its own in a temporary folder and removes it afterwards, so your checkout is
not touched. It can push only `learn/pr-<n>`, open a PR from it, and comment on the merged PR. It cannot
merge. Each run is a session of its own that you pay for, stopped at 3 dollars; `LEARN_FROM_PR_BUDGET`
changes that.

The log is `learn-from-pr-<n>.log` in your temporary folder (`$TMPDIR`, or `/tmp`).

## What the hook does not see

- **A merge with the button on GitHub, or in your own terminal.** The hook sees only what Claude Code
  runs. Run `/learn-from-pr <n>` for those.
- **`gh pr merge --auto`.** Nothing is merged yet when the command ends. Run the skill later.

To catch every merge, whoever makes it, start the skill from a GitHub Action on `pull_request`,
type `closed`, when `github.event.pull_request.merged` is true.

## Try it without posting anything

- In a session: `/learn-from-pr <n> --dry-run`
- The forced worker: `bash .claude/skills/learn-from-pr/worker.sh <n> --dry-run`
