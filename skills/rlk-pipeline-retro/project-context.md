# Find the project's own context

A finding is only as good as what you compare it with. Look for what this project uses to plan, build and
check its work. Expect nothing: use what is there, and name what is not in `missing`.

| Look for | Usual places | Tells you |
| --- | --- | --- |
| Stories and criteria | The issue a pull request links to, `.github/ISSUE_TEMPLATE/`, `docs/`, `specs/`, `stories/` | Whether it was said what was wanted |
| Epics and their state | Milestones, issues with sub-issues, `epic-*/`, `tickets.toml`, `tasks.md`, `sprint-status.yaml` | What is done, dropped or open |
| Plans and what came of them | `*-plan.md`, `*-result.md`, `spec-*.md`, `plan.md`, often next to the story | What was decided, what was not proven, what blocked the work |
| Review notes and work put off | Review sections in those files, `deferred-work.md`, `TODO`, notes about friction | What was known and left |
| Decisions | `docs/adr/`, `docs/architecture*`, `docs/design*` | Whether the design was settled first |

Checks and guidance are in [`sources.md`](sources.md).

Stories in Jira, Linear or another tool: use a connector when there is one, and otherwise say that you
could not read them.

## Frameworks

Recognise a framework by its files, and use its own words and places in what you propose.

| Framework | You see | Read | A change usually goes in |
| --- | --- | --- | --- |
| None | None of the below | The table above | The files the project has already |
| [Spec Kit](https://github.com/github/spec-kit) | `specs/<number>-<name>/`, often with `.specify/` | `spec.md` for what was wanted, `plan.md` for the design, `tasks.md` for the slices | The project's `constitution.md`, or its templates |
| [Technical Design Kit](https://github.com/hashaaamm/technical-design-kit) | Pages made by `design-…` skills, with a Markdown brief next to them | The brief, and the open questions on the hub page | The design that was missing or out of date |
| Another one | A folder or skills you do not know | Its own README first | Where its README says |

Compare a pull request with its story and design, and ask two things. Does the change do what was agreed? If
not, who could have known: was it missing from the story, or was it there and missed?
