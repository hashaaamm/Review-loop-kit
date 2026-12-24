# Make a walkthrough for every pull request that is ready

The skill runs only when you ask for it. This page shows how to start it by itself, each time a pull request is marked
ready for review. Nothing here is on until you add it.

| You want | Use | It sees |
| --- | --- | --- |
| A page on your machine, when Claude Code marks a pull request as ready | [A Claude Code hook](#a-claude-code-hook) | `gh pr ready`, run by Claude Code |
| A page for the whole team, whoever clicks | [A GitHub Action](#a-github-action) | Every "Ready for review" on GitHub |

Both make all eight views, so each reader chooses on the page. To make fewer, change `--all` to, for example,
`--view intent,story,risk`.

## Before you start

Both skills have to be in the project:

```
npx skills add hashaaamm/Review-loop-kit/skills --skill rlk-walkthrough
npx skills add hashaaamm/technical-design-kit/skills --skill '*'
```

## A Claude Code hook

Add this to `.claude/settings.json` for the whole team, or to `.claude/settings.local.json` for yourself, next to any
hooks that are there already. Then start a new session.

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(gh pr ready*)",
            "command": "echo '{\"hookSpecificOutput\": {\"hookEventName\": \"PostToolUse\", \"additionalContext\": \"A pull request was just marked ready for review. Start one background sub-agent that runs the rlk-walkthrough skill with the arguments: <the number of that pull request> --all --unattended. Carry on and do not wait for it. When it ends, tell the person where the page is and what it says is missing. Skip it when the command had --undo or failed, or when a walkthrough of the same commit is there.\"}}'",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

After `gh pr ready`, the hook tells Claude to make the page in a background sub-agent, with the permissions of your
session. The page lands in `.walkthroughs/pr-<n>/walkthrough.html`, which git ignores.

Good to know:

- **It does not see the button on GitHub's website**, or a command in your own terminal. Run `/rlk-walkthrough <n>` for
  those, or use the Action.
- **A pull request that never was a draft** is never marked ready. To include those, add a second entry with
  `"if": "Bash(gh pr create*)"` and the same command, with its first sentence changed to "A pull request was just
  created. When it is not a draft:".
- **Claude still decides.** The hook gives it an instruction, and nearly always it follows.
- **Each page costs usage,** more with all views than with two. For all of them, one agent leads several others. In a trial with
  five views on a small pull request that took about 6 minutes and 600,000 tokens.
- **To stop it,** remove the entry.

You can also ask Claude: "Add the hook from the rlk-walkthrough hook guide to my settings". It shows the change first.

## A GitHub Action

Save this as `.github/workflows/walkthrough.yml`. It is an example that has not run in this form: try it on a small pull
request before you rely on it. Both skills have to be committed in `.claude/skills/` on the branch you merge into. With
links to `.agents/skills/`, commit that folder too.

```yaml
name: walkthrough
on:
  pull_request:
    types: [ready_for_review, opened]

permissions:
  contents: read
  pull-requests: read
  issues: read
  checks: read

concurrency:
  group: walkthrough-${{ github.event.pull_request.number }}
  cancel-in-progress: true

jobs:
  walkthrough:
    # Never drafts, and never forks: their text would reach a job that holds your key.
    if: >-
      !github.event.pull_request.draft &&
      github.event.pull_request.head.repo.full_name == github.repository
    runs-on: ubuntu-24.04
    timeout-minutes: 30
    env:
      GH_TOKEN: ${{ github.token }}
    steps:
      # The branch you merge into: the skill comes from there, not from the pull request.
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.event.pull_request.base.ref }}
          fetch-depth: 0
      - run: git fetch origin "pull/${{ github.event.pull_request.number }}/head"
      - uses: anthropics/claude-code-action@bbf0250c9672175517039bce8e01e0ec1dfc7b23 # v1.0.298
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          github_token: ${{ github.token }}
          prompt: /rlk-walkthrough ${{ github.event.pull_request.number }} --all --unattended
          claude_args: >-
            --max-budget-usd 5
            --allowedTools "Read,Grep,Glob,Write,Edit,Skill,Agent,Bash(gh pr view *),Bash(gh pr diff *),Bash(gh pr checks *),Bash(gh issue view *),Bash(git log *),Bash(git diff *),Bash(git show *),Bash(python3 -I .claude/skills/rlk-walkthrough/render.py *),Bash(python3 -I .claude/skills/design-request-flow/check_design.py *),Bash(python3 -I .claude/skills/design-architecture/check_design.py *),Bash(python3 -I .claude/skills/design-database/check_design.py *)"
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: walkthrough-${{ github.event.pull_request.number }}
          path: .walkthroughs/*/walkthrough.html
          include-hidden-files: true
          if-no-files-found: error
          retention-days: 30
```

Then add the secret `ANTHROPIC_API_KEY` in the repository's settings on GitHub, under Secrets and variables, Actions.

The page is under **Artifacts** on the summary of the run. Download it and open it in a browser. Everyone who can read the
repository can download it, and it holds parts of your code.

The job can read the pull request and nothing more: it cannot push, comment or approve.
