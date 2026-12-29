# Help: rlk-pipeline-retro

**What it does.** Looks at finished work, finds what went wrong and where it started, and proposes a short list of small
changes to the way of working. You say yes or no to each.

**Use it when** an epic, a sprint or any piece of work is done, or the same mistakes keep coming back.

## How to call it

| You type | What it looks at |
| --- | --- |
| `/rlk-pipeline-retro` | This chat, when work was done in it; otherwise the last 20 merged pull requests |
| `/rlk-pipeline-retro this chat` | The work of this conversation |
| `/rlk-pipeline-retro my-branch` | One branch, story or pull request |
| `/rlk-pipeline-retro epic 3` | An epic, and whether it is really done |
| `/rlk-pipeline-retro last two weeks` | A period. Also a sprint, release or milestone |
| `/rlk-pipeline-retro last 30` | The last 30 merged pull requests |
| `/rlk-pipeline-retro since the last retro` | Everything after the last one |
| `/rlk-pipeline-retro last 30 --unattended` | Asks nothing, and only writes the report. The scope must be named |

## Which form you get

| The scope is | Form |
| --- | --- |
| This chat, a story, a branch, one pull request | Short: a list in the chat, and Markdown files |
| An epic with about five merged pull requests or more, a sprint, a period, many pull requests | A page for a team meeting |
| A project without GitHub | Short, from the files, the history and the chats |

## What you get

In `docs/retros/<id>/`: the report, and for the full form a page with the findings, their sources, whether the last
changes helped, and at most three changes to make.

## What it never does

It changes no file in the project and posts nothing before a clear yes to the exact change. It names no one, and it
does not review or refactor the code.

## Needs

Nothing more for the short form. GitHub and the `gh` command for pull requests.
