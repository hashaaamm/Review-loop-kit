# What goes in retrospective.json

You write this file; `render.py` checks it and adds the numbers from `evidence.json`. Plain words and short
sentences: it is read out in a meeting. See [`example/retrospective.json`](example/retrospective.json).

| Field | What it holds |
| --- | --- |
| `id` | The date and scope, for the folder name: `2026-03-31-sprint-12` |
| `title` | Such as "Sprint 12 retrospective" |
| `scope`, `date` | "Pull requests merged from 1 to 31 March 2026"; the date as `2026-03-31` |
| `in_short` | Two or three sentences: what came back most, where it started, what to do first |
| `went_well` | A list of `title` and `evidence` |
| `findings` | See below. `render.py` puts serious ones first, then those in the most pull requests |
| `questions` | Optional, for the team. At most five: `question`, and optionally `about` (a few words of context) and `answer` |
| `actions` | See below; at most three. `render.py` sorts them by priority |
| `previous_actions` | Optional. For each action from last time: `title`, `result`, `before`, `after`, `note` |
| `missing` | Optional. What you could not read or measure, one sentence each |
| `other_ideas` | Optional. Changes that did not make the three: `title`, `target`, `why` |
| `follow_ups` | Optional. Problems in the code itself, one line each, for later |
| `epic` | Optional. Is it done? See [`epic.md`](epic.md) and below |
| `unattended`, `assumptions` | With `--unattended`: `true`, and every choice a person would have made |

**Evidence** is always a list of `pr` (a number in the scope), `url` (straight to the comment, commit or run)
and `note` (what it shows, in your own words; no names and no long quotes).

**The short form** has no `evidence.json` and so no pull requests to count. There, evidence is a list of `source` (such as
`src/webhook.py:12`, a commit, or "a chat on this branch"), `note`, and optionally `url`; and a finding has no `prs`.

## A finding

| Field | What it holds |
| --- | --- |
| `id` | `F1`, `F2`, … |
| `title` | The mistake in a few words: "Submitting twice makes two claims" |
| `category` | The kind of mistake, the same words for the same kind: "Edge cases", "Rebuilds what exists", "Security", "Misread story", "Unused code", "Hard to review" |
| `found_in`, `started_in` | `Plan`, `Criteria`, `Build`, `Check`, `Review` or `Release` |
| `prs` | Every pull request that has it, each once |
| `evidence` | Proof for at least two of them |
| `cause`, `confidence` | Why it could happen, and `high`, `medium` or `low` |
| `serious` | Optional, `true`: security, lost data or a broken release. Only then is one pull request enough |
| `debt` | Optional: `technical`, `cognitive`, `intent` or `verification` |
| `seen_before` | Optional, `true`: it was in the last retrospective too |

## An action

| Field | What it holds |
| --- | --- |
| `id`, `title` | `A1`, …, and what it is in a few words |
| `how` | `add`, `tighten`, `move` or `delete` |
| `kind` | `test or check`, `review point`, `guide`, `rule`, `pointer`, `tool or access`, `story or criteria`, `design step` or `way of working` |
| `target` | The exact file or place it changes |
| `change` | What changes there, concretely enough to say yes or no to |
| `findings` | The ids of the findings it prevents |
| `priority` | `high`, `medium` or `low` |
| `expected` | What should be different afterwards |
| `measure` | What the next retrospective counts: "Pull requests with F1: now 6 of 24" |
| `owner`, `approval` | Leave out until the team decides. `approval` is then `approved`, `later` or `declined`; an owner is a team or a role |

## A previous action

`result` is `helped`, `no effect`, `too early` or `not done`. `before` and `after` are counts like
`{"prs": 6, "of": 20}`: pull requests with that mistake, out of all of them. `helped` and `no effect` need both.

## An epic

| Field | What it holds |
| --- | --- |
| `name` | The epic |
| `verdict` | `accepted`, `accepted with open items` or `rejected` |
| `criteria` | `declared` when it says what done means, `inferred` when you had to read it from the plans and changes |
| `items` | Each with `title`, `state` (`done`, `dropped` or `open`) and optionally `url` |
| `unmet` | Optional. Criteria without proof, a few words each |
| `decided_by_team`, `note` | Optional. `true` when people decided otherwise, and why |
