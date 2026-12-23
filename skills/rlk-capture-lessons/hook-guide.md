# Run rlk-capture-lessons by itself

Installing the skill turns nothing on. **Start with setup:**

```
/rlk-capture-lessons setup
```

It checks what you need, asks when and how the skill should run and where new rules go, shows the change to
your settings, and makes it after your yes. Background runs do not start before that. The rest of this page
explains what setup does, for when you want to do it by hand.

| You want | Use | Reads AI chats? |
| --- | --- | --- |
| To run it when Claude Code merges or approves for you | [The hook](#the-hook), on your machine | Yes, those on your machine |
| To catch every merge and approval, whoever clicks | [A GitHub Action](#a-github-action) | No: chats are not on GitHub |

## When it runs

| Event | What starts it in the hook | What starts it in the Action |
| --- | --- | --- |
| `merge` | `gh pr merge` | The PR is merged |
| `ready` | `gh pr edit <n> --add-label ready-to-merge` | The label `ready-to-merge` is added |
| `lgtm` | `gh pr review --approve`, or a `gh pr comment` or `gh pr review` that says LGTM | An approving review |

More than one can happen to the same PR. The skill posts one summary. It speaks again only when a review,
comment, commit or failed check came after that, and then only about what is new.

## The hook

### 1. Add it

The skill has to be in the project, at `.claude/skills/rlk-capture-lessons/` (`npx skills add` puts it
there; the Claude Code plugin does not). You need `gh` (signed in), `jq` and Python 3.9 or later. Add this
to the project's `.claude/settings.json`, next to any hooks it already has, then start a new session:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(gh pr *)",
            "command": "bash \"$CLAUDE_PROJECT_DIR/.claude/skills/rlk-capture-lessons/hook.sh\"",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

It looks at every `gh pr` command that succeeded, and does nothing unless it is one of the three events. To
have it for yourself only, put it in `.claude/settings.local.json` and keep that file out of git.

### 2. Choose how it runs

`CAPTURE_LESSONS` decides what [`hook.sh`](hook.sh) does. Until it is set, the hook only says that setup is
missing:

| Mode | What it does | Sure to run? | Permissions |
| --- | --- | --- | --- |
| `ask` | Tells Claude to run the skill, which works in a background sub-agent of your session | Nearly always: Claude still decides | Those of your session |
| `force` | Starts [`worker.sh`](worker.sh), a separate `claude -p` in the background | Yes, Claude has no say | A short fixed list |
| `off` | Nothing | - | - |

To let it do its job without you, use `force`. Set this in `.claude/settings.local.json`, then start a new
session:

```json
{
  "env": {
    "CAPTURE_LESSONS": "force",
    "CAPTURE_LESSONS_RULES": "comment",
    "CAPTURE_LESSONS_CHECK": "npm test"
  }
}
```

### 3. Choose where a new rule goes

Tests, checks and guides come as a PR. Rules live in `.claude/`, which Claude Code protects: a run without
a person there may not write in it. So you choose, with `CAPTURE_LESSONS_RULES`:

| Value | Where the rule goes | Needs |
| --- | --- | --- |
| `comment` (default) | In the summary on the PR, ready to paste | Nothing |
| `chat` | Shown to you in the session, and you say where to put it | `ask` mode |
| `pr` | In the lessons PR, in `docs/agent-rules/` | A link, made by setup and committed |

For `pr`, the link `.claude/rules/lessons` points to `docs/agent-rules`, so Claude Code loads what is there
as rules. That means **every file in that folder becomes an instruction to Claude for the whole project**, so
review those PRs like code. Without the link on the branch you merge into, the worker uses `comment`.

### 4. Other settings

| Variable | Default | What it does |
| --- | --- | --- |
| `CAPTURE_LESSONS_ON` | `merge ready lgtm` | The events that start it. For merges only: `merge` |
| `CAPTURE_LESSONS_LABEL` | `ready-to-merge` | The label that means ready |
| `CAPTURE_LESSONS_RULES` | `comment` | Where a new rule goes, see above |
| `CAPTURE_LESSONS_CHATS` | on | `off` reads no AI chats |
| `CAPTURE_LESSONS_CHECK` | `pre-commit run` | `force` only: the command that runs your project's own checks |
| `CAPTURE_LESSONS_BUDGET` | `3` | `force` only: stop a run at this many dollars |

### What force mode may do

It needs `claude` on your `PATH`, and the skill committed on the branch you merge into. The worker makes a
worktree of its own in a temporary folder and removes it afterwards, so your checkout is not touched. It can
push only `lessons/pr-<n>`, open a PR from it, and comment on the PR it learns from. It cannot merge. Each
run is a session of its own that you pay for.

The log is `rlk-capture-lessons-<n>.log` in your temporary folder (`$TMPDIR`, or `/tmp`).

### What the hook does not see

- **A merge, label or approval on GitHub's website, or in your own terminal.** The hook sees only what
  Claude Code runs. Run `/rlk-capture-lessons <n>` for those, or use the Action.
- **The word "LGTM" typed to Claude in the chat.** It starts when Claude then approves or merges the PR.
- **With `gh pr merge --auto`** it runs right away, while the PR waits for its checks.

### Your chats

The skill reads the Claude Code chats on your machine that worked on the PR's branch, through
[`chats.py`](chats.py). It is told never to quote them in the summary or the PR. That is an instruction to a
model, not a lock: for a public repository or sensitive work, set `CAPTURE_LESSONS_CHATS` to `off`, or
use `--dry-run` first.

## A GitHub Action

Save this as `.github/workflows/capture-lessons.yml`. It is an example: try it on a small PR before you rely
on it. The skill has to be committed at `.claude/skills/rlk-capture-lessons/` on the branch you merge into.

```yaml
name: capture lessons
on:
  pull_request:
    types: [closed, labeled]
  pull_request_review:
    types: [submitted]

permissions:
  contents: write # push lessons/pr-<n>
  pull-requests: write # open the PR and post the summary
  issues: read
  actions: read # logs of failed checks

concurrency:
  group: capture-lessons-${{ github.event.pull_request.number }}

jobs:
  learn:
    # Merged, labelled ready, or approved by someone from the team. Never forks, never its own PRs.
    if: >-
      github.event.pull_request.head.repo.full_name == github.repository &&
      !startsWith(github.event.pull_request.head.ref, 'lessons/') && (
        (github.event.action == 'closed' && github.event.pull_request.merged) ||
        (github.event.action == 'labeled' && github.event.label.name == 'ready-to-merge') ||
        (github.event.review.state == 'approved' &&
          contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.review.author_association))
      )
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    env:
      GH_TOKEN: ${{ github.token }}
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.base.ref }}
          fetch-depth: 0
      - uses: anthropics/claude-code-action@bbf0250c9672175517039bce8e01e0ec1dfc7b23 # v1.0.298
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          github_token: ${{ github.token }}
          prompt: /rlk-capture-lessons ${{ github.event.pull_request.number }} --here
          claude_args: >-
            --max-budget-usd 3
            --allowedTools "Read,Grep,Glob,Edit,Write,Bash(gh pr view *),Bash(gh pr list *),Bash(gh pr diff *),Bash(gh pr checks *),Bash(gh run list *),Bash(gh run view *),Bash(gh issue view *),Bash(gh api repos/{owner}/{repo}/pulls/${{ github.event.pull_request.number }}/comments --paginate),Bash(git status *),Bash(git diff *),Bash(git log *),Bash(git show *),Bash(git add *),Bash(git commit *),Bash(git switch -c lessons/*),Bash(git push origin lessons/*),Bash(gh pr create *),Bash(gh pr comment *)"
```

Then, in the repository's settings on GitHub:

1. Add the secret `ANTHROPIC_API_KEY`, under Secrets and variables, Actions.
2. Turn on "Allow GitHub Actions to create and approve pull requests", under Actions, General. Without it
   the skill can only suggest.
3. Create the label `ready-to-merge`, if you want to use it.

Good to know:

- Add the command that runs your project's checks to `--allowedTools`, or the new PR will say it was not
  checked.
- GitHub does not start other workflows for a PR made with its built-in token. Close and reopen the new PR
  to run your CI on it.
- Use the hook in `force` mode or the Action, not both: they do the same work twice.

## Try it without posting anything

- In a session: `/rlk-capture-lessons <n> --dry-run`
- The forced worker: `bash .claude/skills/rlk-capture-lessons/worker.sh <n> --dry-run`, with `--open` for a
  PR that is not merged yet
