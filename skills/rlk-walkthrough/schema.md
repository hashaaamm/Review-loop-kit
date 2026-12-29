# walkthrough.json

`render.py` reads this file, checks it, and writes `walkthrough.html` next to it.
[`example/walkthrough.json`](example/walkthrough.json) is a full one, with made-up data. Fields in *italics* are optional.
All text is plain text: no Markdown, no backticks and no HTML.

## The top

| Field | What it holds |
| --- | --- |
| `title` | What the change does, in a few words |
| `target` | `{ "label": "PR 128", "url": "https://..." }`. *`url`*: always give it for a pull request. When it is one on GitHub, every stop that changed also links to its line in "Files changed" |
| `date` | The day you made this, `2026-03-12` |
| `summary` | Two to four sentences: what changed, what works, what does not yet |
| `risk`, `risk_why` | `low`, `medium`, `high` or `critical`, and one sentence |
| `minutes` | How long a careful reader needs, a whole number: about two for each stop, more when the code is hard |
| `intent` | See below |
| `views` | The views to make: `intent`, `map`, `story`, `standards`, `risk`, `design`, `proof`, `onboarding` |
| `route`, `route_why` | Some of those views, in the order you suggest, and one sentence on why |
| `stops` | See below |
| `explain` | Three to six `{ "question", "answer" }` the owner has to be able to answer |
| *`commit`* | The commit you read. Always give it when there is one |
| *`state`* | `draft`, `open` or `merged` |
| *`size`* | `8 files, +412 −38` |
| *`code_url`* | Where the code is, at this commit, ending in `/`: `https://github.com/<owner>/<repo>/blob/<commit>/`. Makes the file of every stop a link |
| *`checks`* | `{ "name", "result", "ok" }`: what ran, and how it ended |
| *`not_checked`* | What you could not see or did not do, one sentence each |
| *`diagrams`* | Pages of the Technical Design Kit: `{ "view", "file", "title", "says" }`. `file` is inside this folder. `title` is a short name, such as `Full request flow`: it is on the button that opens the diagram across the whole window |
| *`example`* | `true` for made-up data |

## The intent

Why the change exists, and where the request came from. The page always shows it, whichever views were chosen.

| Field | What it holds |
| --- | --- |
| `status` | `stated`, `inferred` or `missing` |
| `before` | What was wrong or missing, for whom, and how it was noticed. When nobody wrote it down, say that |
| `goal` | What should be different now, in your own words |
| `quote`, `source` | With `stated`: the reason, word for word, and where it stands: `{ "label", "url" }` |
| *`origin`* | At most eight steps, oldest first: `{ "kind", "label", "says", "url", "date" }`. *`url`*, *`date`*. `kind` is `issue`, `story`, `epic`, `requirement`, `discussion`, `incident`, `design`, `review`, `pull request` or `commit` |
| *`story`* | The user story: `{ "who", "wants", "so", "source" }`. *`source`*: which story, when it is not the one of this change. The page writes "As who, I want wants, so that so" |
| `searched` | Where you looked. Needed when `origin` holds only the pull request and commits, or nothing |
| *`outside`* | What is not part of it, a list |

## Stops

The places in the code that explain it, in reading order: three to eight as a rule, fourteen at most. The views point at them by `id`.

| Field | What it holds |
| --- | --- |
| `id` | A short name |
| `title` | What a reader learns here, at most 60 characters. Not the name of the file |
| `file`, `line` | The path in the repository, and the first line shown |
| `change` | `new`, `changed`, `removed` or `same`: of the function or part you show, not of its file |
| `what`, `why` | What it does, and why it is here. One sentence each |
| `question` | One question that makes the reader think. A stop in code that did not change is fine: its `change` is `same` |
| *`code`* | At most 18 lines, copied exactly. For instructions or documents, the sentences that matter |
| *`hot`* | The lines to mark, counted from 1 in `code` |
| *`was`*, *`was_line`* | For a `changed` stop with `code`, both are needed: the old lines that `code` replaces, at most 18, copied exactly from the base, and the first of them in the old file. The page shows them as one list: red for what went, green for what came. A `removed` stop has its old lines in `code` |
| *`node`* | The box on the map this belongs to |

## One file, or several

Everything can be in `walkthrough.json`. When [several agents](parallel.md) write it, `criteria`, `testing`, `stories`, `standards`, `risks`,
`design` and `onboarding` can each be a file of their own instead: `parts/<name>.json`, such as `parts/risks.json`:

```json
{ "risks": [], "stops": [], "not_checked": [] }
```

`stops` and `not_checked` are optional, and are added to those in `walkthrough.json`. `render.py <folder> --part risks` checks one file,
and `--part base` checks the intent, the stops and the map. `render.py <folder>` joins them all.

## What each view needs

| View | Field |
| --- | --- |
| `intent` | `criteria` |
| `proof` | `criteria` and `testing` |
| `map` | `map` |
| `story` | `stories` |
| `standards` | `standards` |
| `risk` | `risks`. With a `map`, the boxes that hold a risk turn red |
| `design` | `design` |
| `onboarding` | `onboarding` |

When you looked and there is nothing, write `{ "none": "why" }`, such as
`"design": { "none": "No design was found in docs/ or in the pull request." }`. The page then says that.

**`criteria`**: `id`, `text`, `source` (where it was asked, such as `Story 2.7, criterion 3`), `proof` (`proven`, `partly`, `missing`). *`stops`*, a list. *`evidence`*, a list of
`{ "kind", "text", "source" }`, where `kind` is `test`, `check`, `seen` (someone saw it work) or `read` (you only read the code).
`gap`: what is not proven, needed unless it is `proven`. Leave `stops` out when nothing in the
change fits: a wrong stop is worse than none.

**`testing`**: how a person tests it, with commands to copy. `where`: the environment, such as `the local app on http://localhost:8000`.
*`needs`*: tools and access, a list. *`setup`*: steps that most tests need. *`teardown`*: how to remove all of it. `runs`: one to ten tests, each with `title`, `shows` (what you
learn from it), `status` (`passed`, `failed`, `not run`), `steps`, *`proves`* (ids of criteria), and *`setup`* and *`cleanup`*, steps for this test only.

A step: `do` (one sentence), `expect` (what you should see) and *`run`*, the command. Leave `run` out for something to click. The page
has a button to copy one command, the setup, or a whole test, for one terminal in bash or zsh. So: no prompts such as `$`, no
comments, no `exit` or `set -e` (they close the terminal), and no command that waits for a key: a sign-in is a step without
`run`. End `docker compose exec` and `run` with `-T` and `</dev/null`, or they swallow the lines after them. Give a test stack a project name of its
own, and repeat it in the line that deletes it (`docker compose -p <name> down -v`): a new terminal has forgotten it. A script over
14 lines is folded on the page; keep it as short as you can.

**`map`**: `says`, the one thing it shows. `nodes`: `id`, `label` (18 characters), *`sub`* (24), `col` (0 to 4), `row` (0 to 3),
`change`. `edges`: `from`, `to`, `label` (15), *`change`*. Requests go from left to right. A line may not run through a box.

**`stories`**: one to five of `title`, `kind` (`main`, `failure`, `alternative`), *`says`*, `lanes` (two to six `{ "id", "label" }`,
16 characters) and `steps` (two to twelve). A step: `from`, `to`, `label` (34), `detail`, *`stop`*, and *`problem`*: `true` where it
goes wrong. A step from a lane to itself is fine. Tell the normal path first, then the way it is most likely to
fail. A problem that needs a condition is a story of its own, with the condition in its title.

**`standards`**: at most twelve of `rule`, `source`, `status`, `expected`, `found`, *`stop`*. `status`: `met`; `broken`, something is there and goes against
the rule; or `missing`, what the rule asks for is not there at all.

**`risks`**: at most seven that this change brings or makes worse, of `title`, `level`, `tag` (the kind, in a few words: `Permission`), `fails` (how), `notice` (would we see it?), `undo` (can we?), `stop`, *`node`*. *`older`*: `true` when it was there
before and this change should have dealt with it. The level: `critical`, people
are harmed or data is lost and it cannot be undone; `high`, it hurts users and is hard to undo; `medium`, it can be undone; `low`, a nuisance.

**`design`**: `source` and `rows`: `topic`, `status` (`same`, `different`, `missing`, `extra`), `agreed`, `built`, *`stop`*, and `decide`: what
a person has to choose, needed unless it is `same`.

**`onboarding`**: `start` (two or three sentences for a newcomer), `read` (stops, in order), `words` (`{ "word", "means" }`),
*`traps`* and *`try`*, lists of sentences.
