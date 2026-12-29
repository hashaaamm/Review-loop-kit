# Help: rlk-capture-lessons

**What it does.** Reads what happened around one pull request, finds what went wrong and why, and posts one short
summary with solutions on it.

**Use it when** a pull request is merged or ready to merge, and you want the next one to go better.

## How to call it

| You type | What happens |
| --- | --- |
| `/rlk-capture-lessons` | The pull request of this branch |
| `/rlk-capture-lessons 128` | Pull request 128 |
| `/rlk-capture-lessons 128 --dry-run` | Shows the summary here. Posts and pushes nothing. Start with this one |
| `/rlk-capture-lessons 128 --rules comment` | A new rule goes in the summary, as text to paste. Also `chat` or `pr` |
| `/rlk-capture-lessons setup` | Asks when it should run by itself, and sets that up |

## Which one to choose

| You want | Use |
| --- | --- |
| To see what it would say, without anyone else seeing it | `--dry-run` |
| Lessons after every merge, without asking for them | `setup` |
| What keeps coming back over many pull requests | `/rlk-pipeline-retro` instead |
| To understand a change before you review it | `/rlk-walkthrough` instead |

## What you get

Always: one comment on the pull request. Only when the best solution is a small change in the repository: one new pull
request with that change, for a person to merge or close.

## What it never does

It never touches the branch of the pull request, never names a person, and never quotes a chat.

## Needs

GitHub, and the `gh` command signed in.
