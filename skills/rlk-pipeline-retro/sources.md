# Where the evidence comes from

Go through all that exist for this scope. A source you cannot read is not a reason to stop: go on, and name it
under `missing`.

| # | Source | How to read it | What to look for |
| --- | --- | --- | --- |
| 1 | **This chat** | You have it | Corrections, second tries, wrong turns, what had to be looked up |
| 2 | **Earlier chats** | `python3 -I <skill>/chats.py --branch <branch>`, or `<pull request>`, or `--since <date> --until <date>` | The same correction twice, "we already have…", commands that keep failing, long searches |
| 3 | **Merged pull requests** | `python3 -I <skill>/collect.py <scope>`, then read all of `evidence.md` in the folder it prints; leave `evidence.json` as it is | Comments that led to a change, commits after opening, failed checks, later fixes, waiting |
| 4 | **Stories, plans and their notes** | [`project-context.md`](project-context.md) says where they are | What was wanted but not said, what changed halfway, decisions a person had to make, review notes, proof marked as not done, reasons for being blocked, work put off |
| 5 | **The history** | `git log --stat`, `git log --grep=<word>`, `git show <commit>`; or what the project uses instead of git | Fixes of fixes, reverts, files that change together, work outside the story |
| 6 | **The checks the project has** | Open each one; many are hidden from a plain `ls`, so use `ls -a`: `.github/workflows/`, `.pre-commit-config.yaml`, linter, type and test settings, `Makefile`, `package.json`, `pyproject.toml` | Does it really run the tests, and stop when they fail? Checks that are empty, broken, switched off, or never run. Mistakes one more rule in an existing tool would catch |
| 7 | **The guidance the project has** | `AGENTS.md`, `CLAUDE.md`, `.claude/rules/`, `.cursor/rules/`, `REVIEW.md`, `CONTRIBUTING.md`, `TESTING.md`, `GLOSSARY.md`, `docs/` | Was it written down and ignored, written in the wrong place, out of date, or missing? |
| 8 | **The last retro** | The newest `docs/retros/*/retrospective.json` | Its actions, and the mistakes they should have stopped |

`collect.py` takes `--last N`, `--since` and `--until`, `--milestone`, `--label`, or `--pr 12 15 19`. It needs `gh`, signed
in, and changes nothing.

## Know the limits

- A rebase makes old commits look new. Time before a pull request was opened is not in GitHub.
- A "possible" later fix only shares files: open both before you say so.
- Praise and questions are comments too, and are not mistakes. A new request in a chat is not a correction.
- `chats.py` sees only Claude Code chats on this machine: not those of colleagues, in the cloud, or in another tool. It
  reads none when `CAPTURE_LESSONS_CHATS` is `off`.
- A note that says "done" or "tests pass" is a claim. The run or the file is the proof.
