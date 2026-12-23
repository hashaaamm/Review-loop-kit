# Where the lessons come from

Go through all of them, in this order. `<n>` is the PR. Keep `{owner}/{repo}` as written: `gh` fills it in.
A source you cannot read is not a reason to stop: go on, and name it in the summary.

| # | Source | How to read it | What to look for |
| --- | --- | --- | --- |
| 1 | **Changes after the first version** | `commits` in `gh pr view <n> --json commits,createdAt`; what they changed: `gh pr diff <n>` | Commits after the PR was opened, above all those that follow a review or a failed check. The best signal there is |
| 2 | **Review comments by people** | `gh pr view <n> --json reviews,comments`, and those on lines of code: `gh api repos/{owner}/{repo}/pulls/<n>/comments --paginate` | What a person had to point out, and whether it led to a change |
| 3 | **AI review findings** | The same two commands; the author is a bot, such as CodeRabbit, Copilot or Claude | Findings that were fixed. Leave out those that were waved away for a good reason |
| 4 | **Failed checks** | `gh pr checks <n>`, `gh run list --branch <head branch>`, then `gh run view <id> --log-failed` | What failed, and whether it could have been run before pushing. Leave out flaky runs, or name the flakiness as the mistake |
| 5 | **AI coding chats** | `python3 -I <this skill's folder>/chats.py <n>` | Where a person corrected, repeated or stopped the agent, and commands that kept failing. See below |
| 6 | **The story** | The PR's text, and `gh issue view <issue> --comments` for each issue it links to | What was wanted but never said, and what changed halfway |
| 7 | **Bugs found later** | `gh pr list --state merged --search "<n> in:body"`, and the issues that mention this PR | A fix or revert that points back here. If this PR is itself a fix, look at the PR that brought the bug: what let it through? |

## About the chats

`chats.py` reads the Claude Code chats kept on this machine that worked on the PR's branch. It prints only
what the person said and the tool calls that failed. Look for:

- the same correction twice: the agent lacked a rule or a guide;
- "we already have…", "not like that", "use … instead": knowledge that is not written down;
- a long detour before the right approach: a missing design, or a missing guide;
- the same command failing again and again: setup or tools nobody described.

A new request is not a correction, and one failed command is not a mistake.

What it cannot see:

- chats on someone else's machine, in the cloud, or in another tool such as Cursor or Codex;
- chats that Claude Code has cleaned up already;
- a chat that never was on the PR's branch, or a worktree outside the repository that is gone.

When someone runs this skill by hand they can add what they remember, or paste a chat from another tool.

**Chats are private.** They often hold things nobody meant to publish. Use them to find the cause and
describe the mistake in the work. Never quote or link to them.
