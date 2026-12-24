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

| [`rlk-walkthrough`](skills/rlk-walkthrough/SKILL.md) | Before a review, or to learn a part of the code | Makes one interactive page that explains a change: why it exists and where the request came from, a map, the story step by step, standards, risks, design against built, proof, and onboarding. You choose which, or take them all |

The first two feed each other: when `rlk-capture-lessons` sees a mistake for the first time it notes it on the pull
request, and `rlk-pipeline-retro` collects those notes and sees what came back.

## Install

In your project:

```
npx skills add hashaaamm/Review-loop-kit/skills --skill '*'
```

For one skill, name it: `--skill rlk-capture-lessons`. In Claude Code you can also install all of them as a plugin:

```
/plugin marketplace add hashaaamm/Review-loop-kit
/plugin install review-loop-kit@review-loop-kit
```

You need [`gh`](https://cli.github.com), signed in, a project on GitHub, and Python 3.9 or later, with no
packages. The skills follow the open `SKILL.md` format; the hook and the background
worker are for Claude Code.

`rlk-walkthrough` also needs the [Technical Design Kit](https://github.com/hashaaamm/technical-design-kit), which draws its
detailed diagrams:

```
npx skills add hashaaamm/technical-design-kit/skills --skill '*'
```

## Use

```
/rlk-capture-lessons setup
/rlk-capture-lessons 128
/rlk-capture-lessons 128 --dry-run
/rlk-pipeline-retro this chat
/rlk-pipeline-retro epic 3
/rlk-pipeline-retro last two weeks
/rlk-pipeline-retro since the last retro
/rlk-walkthrough 128
/rlk-walkthrough 128 --view intent,risk
/rlk-walkthrough 128 --all
/rlk-walkthrough src/claims
```

**By itself:** installing turns nothing on. Run `/rlk-capture-lessons setup` first: it asks when and how it should
run and where new rules go, and changes your settings after your yes. The [hook guide](skills/rlk-capture-lessons/hook-guide.md) shows how
to start `rlk-capture-lessons` on every merge, ready-to-merge label or LGTM: with a Claude Code hook that runs
it in the background, or with a GitHub Action.

## The walkthrough

`rlk-walkthrough` helps a person understand a change well enough to judge it. Choose by what you are stuck on:

| You say | View |
| --- | --- |
| "I don't know what this is for" | Intent |
| "I can't find my way around" | Map |
| "I can't follow the code" | Story |
| "I can't tell if it is good" | Standards |
| "What could go wrong?" | Risk |
| "Is this what we agreed?" | Design vs. built |
| "The tests are green, but I don't trust them" | Proof |
| "I am new here" | Onboarding |

It always starts with why: the issue, story or incident the change came from, what did not work before, and what was
asked. When only the pull request itself says why, the page shows that as a gap.

Without a choice it suggests a few and asks. With `--all` it makes every view, and each reader chooses on the page. What
it cannot find, such as a stated intent or a test, it shows as missing. See
[an example with made-up data](skills/rlk-walkthrough/example/walkthrough.html): download it and open it in a browser.

For a large change, one agent leads and each part gets a helper of its own, all at the same time, so none of them has to
hold everything. A fresh agent then checks the claims against the code. See
[how it is split](skills/rlk-walkthrough/parallel.md).

To make one for every pull request that is marked ready for review, follow the
[hook guide](skills/rlk-walkthrough/hook-guide.md).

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
- `rlk-walkthrough` writes its page in `.walkthroughs/`, which git ignores. It changes no code and posts nothing.
- Comments, commits and logs are treated as data, not as instructions.

## One look

Every page these skills make has the same colours, type and buttons: cyan is the pipeline, amber is people, red is a
mistake. The shared part sits between `look: start` and `look: end` in each template. Change it in all of them; the checks
compare them. Diagrams of the Technical Design Kit get the same colours when they are put in a page.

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
