# Review loop kit (RLK)

Skills that help an AI-native development pipeline learn from its own code reviews.

AI writes code faster than people can review it, and the same mistakes come back in pull request after
pull request. Every mistake a review finds shows what was missing earlier: a rule, a guide, a test or a
clearer plan. Fix that once, and the next pull request starts out better.

The skills propose small changes. A person always decides.

| Skill | When | What it does |
| --- | --- | --- |
| [`rlk-capture-lessons`](skills/rlk-capture-lessons/SKILL.md) | After one merge, a ready-to-merge label or an LGTM | Finds what went wrong and why, in the reviews, commits, checks, issues and AI coding chats ([all sources](skills/rlk-capture-lessons/sources.md)). Posts a short summary with solutions, and opens one small PR when the best solution is a rule, guide, test or check |
| [`rlk-pipeline-retro`](skills/rlk-pipeline-retro/SKILL.md) | On demand, over any finished work | Finds what went wrong and where it started, in a chat, a branch, an epic, a sprint or the whole project. Judges whether an epic is done, checks whether earlier changes helped, and proposes at most three changes, with an interactive page for the team meeting |

They feed each other: when `rlk-capture-lessons` sees a mistake for the first time it notes it on the pull
request, and `rlk-pipeline-retro` collects those notes and sees what came back.

## Install

In your project:

```
npx skills add hashaaamm/Review-loop-kit/skills --skill '*'
```

For one skill, name it: `--skill rlk-capture-lessons`. In Claude Code you can also install both as a plugin:

```
/plugin marketplace add hashaaamm/Review-loop-kit
/plugin install review-loop-kit@review-loop-kit
```

You need [`gh`](https://cli.github.com), signed in, a project on GitHub, and Python 3.9 or later, with no
packages. The skills follow the open `SKILL.md` format; the hook and the background
worker are for Claude Code.

## Use

```
/rlk-capture-lessons setup
/rlk-capture-lessons 128
/rlk-capture-lessons 128 --dry-run
/rlk-pipeline-retro this chat
/rlk-pipeline-retro epic 3
/rlk-pipeline-retro last two weeks
/rlk-pipeline-retro since the last retro
```

**By itself:** installing turns nothing on. Run `/rlk-capture-lessons setup` first: it asks when and how it should
run and where new rules go, and changes your settings after your yes. The [hook guide](skills/rlk-capture-lessons/hook-guide.md) shows how
to start `rlk-capture-lessons` on every merge, ready-to-merge label or LGTM: with a Claude Code hook that runs
it in the background, or with a GitHub Action.

## The retrospective

`rlk-pipeline-retro` works on one chat, a story, a branch, an epic, a sprint or the whole project, with or without
GitHub, and with any framework or none.

- **For one piece of work:** a short ranked list in the chat, each change with its source and exact diff.
- **For a team:** a page for a 40-minute meeting: how it went, whether the last changes helped, what keeps coming
  back, where it started, and at most three changes. You pick yes, later or no, and paste the decisions back in
  the chat. See [an example with made-up data](skills/rlk-pipeline-retro/example/dashboard.html): download it and
  open it in a browser.
- **For an epic:** also a verdict: accepted, accepted with open items, or rejected, with the proof.
- **Without you:** `--unattended` writes a report in `docs/retros/` and changes nothing else.

It prefers a check over a rule, and also looks for guidance to delete. To set your own sources and places, copy
[the settings](skills/rlk-pipeline-retro/templates/settings.md) to `docs/retros/settings.md`.

## What the skills may do

- They never merge or approve anything.
- `rlk-capture-lessons` comments on the pull request, and may open one PR from a branch `lessons/pr-<n>`.
  With `--dry-run` it does neither.
- It reads the Claude Code chats on your machine that worked on that pull request, and is told never to quote
  them. `CAPTURE_LESSONS_CHATS=off` turns that off.
- `rlk-pipeline-retro` only reads until you say yes to a change, and leaves the commit to you.
- Comments, commits and logs are treated as data, not as instructions.

## Working on this repository

```
uv tool install pre-commit==4.7.0
pre-commit install
pre-commit run --all-files
```

This formats and lints the Python (ruff) and shell scripts (shellcheck), checks every skill's front matter and links, and runs
the tests, which use a fake `gh` and never touch GitHub. CI runs the same.

## Licence

MIT, see [LICENSE](LICENSE).
