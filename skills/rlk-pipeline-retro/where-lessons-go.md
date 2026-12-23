# Where a lesson goes

The right words in the wrong file do not work. Take the first that fits:

| The lesson | Goes in | Because |
| --- | --- | --- |
| A machine can see it | A test, linter, type check, commit hook or CI step | It never forgets, and costs the agent nothing |
| It needs judgement when reading a change | `REVIEW.md`, or the project's review list | The reviewer has room for it; whoever writes the code has not |
| How to branch, open a pull request, or release | `CONTRIBUTING.md` | Needed at that moment only |
| How tests are set up and run here | `TESTING.md` | Needed when writing tests |
| What a word means in this business | `GLOSSARY.md` | One meaning, one place |
| How to do one kind of task | A guide in `docs/guides/` | Steps and a good example, read when needed |
| Where to find something | One line in the agent's instruction file | Only when the work really lost time on it |
| What was wanted | The story template or the criteria | The agent can only build what was said |
| A command that is slow, noisy or easy to get wrong | A small script or a setting, or access to the log | Better than a line that explains the problem |
| It holds in every chat, and nothing above fits | `AGENTS.md` or `CLAUDE.md` | Every line there is read every time |

Use the files the project has. When a file does not exist, propose it only if there is enough to put in it;
otherwise use the closest one that does. Look first whether it is written somewhere already: then make that line
clearer or move it, and do not add a second.

A rule is one to three lines that anyone can check, with its reason. It says what to do instead, not only what to avoid.
Once is a note; twice is worth a line.

## Keep the agent's instruction file short

`AGENTS.md` and `CLAUDE.md` are read in every chat, so every line costs something every time, and a long list is
followed less well. Around a hundred lines is plenty.

- **Belongs there:** what the code cannot show, and what goes wrong when the agent does not know it. Rules about what is
  forbidden here. Commands that differ from the obvious one. Mistakes that really happened.
- **Does not:** a tour of the folders, a list of the tools used, pasted code, general advice, plans, history, and copies of
  other files. Those get old, and the agent can look.
- **A pointer needs a clear moment:** "before you change `src/billing/`, read …", not "when it is complex, read …".

## Taking lines away

Someone wrote each line for a reason, so removing one needs a better reason. Any of these is enough:

1. What it is about no longer exists, or it was never true. Show that.
2. A check already fails when it is broken. A tool that only looks at the same files is not enough.
3. It says the same as another line, or the opposite of one that is right.
4. The person who owns it says it can go.

"Nothing went wrong lately" is no reason: perhaps the line works. When a check replaces a line, keep the line until the
check runs. Moving a line to a file that nobody opens is deleting it.

Show every removal by itself, with its reason. A yes to the whole change is not a yes to each deletion.
