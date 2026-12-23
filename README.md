# Review loop kit (RLK)

Skills that help an AI-native development pipeline learn from its own code reviews.

AI writes code faster than people can review it, and the same mistakes come back in pull request after
pull request. Every mistake a review finds shows what was missing earlier: a rule, a guide, a test or a
clearer plan. Fix that once, and the next pull request starts out better.

The skills propose small changes. A person always decides.

| Skill | When | What it does |
| --- | --- | --- |
| [`rlk-capture-lessons`](skills/rlk-capture-lessons/SKILL.md) | After one merge | Looks at what a pull request needed after its first version. Opens one small PR with a rule, guide, test or check when it is worth it, and otherwise leaves a comment of a few lines |
| [`rlk-pipeline-retro`](skills/rlk-pipeline-retro/SKILL.md) | On demand, over many merges | Finds the mistakes that keep coming back and where the time went, asks a few questions, and proposes one to three changes |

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

You need [`gh`](https://cli.github.com), signed in, and a project on GitHub. `rlk-pipeline-retro` also needs
Python 3.9 or later, with no packages. The skills follow the open `SKILL.md` format; the hook and the background
worker are for Claude Code.

## Use

```
/rlk-capture-lessons 128
/rlk-capture-lessons 128 --dry-run
/rlk-pipeline-retro --last 20
/rlk-pipeline-retro --since 2026-01-31
```

**After every merge, by itself:** installing turns nothing on. Add the hook from the
[hook guide](skills/rlk-capture-lessons/hook-guide.md) to start `rlk-capture-lessons` after each merge made
through Claude Code.

## With BMAD

`rlk-pipeline-retro` works together with BMAD's own `bmad-retrospective`. Start here and it hands its
evidence over, or run `/rlk-pipeline-retro connect` once so BMAD's retro collects the evidence itself. Both
run only when you ask. See [how they work together](skills/rlk-pipeline-retro/bmad.md).

## What the skills may do

- They never merge or approve anything.
- `rlk-capture-lessons` comments on the merged pull request, and may open one PR from a branch `lessons/pr-<n>`.
  With `--dry-run` it does neither.
- `rlk-pipeline-retro` only reads until you say yes to a change.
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
