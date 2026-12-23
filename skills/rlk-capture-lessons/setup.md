# Set up rlk-capture-lessons

For `/rlk-capture-lessons setup`. It decides when the skill runs by itself, how, and where a new rule goes.
Run it again to change an answer. A person has to be there: if nobody can answer, stop.

Change nothing before a clear yes to the exact change. Only ever touch what this page names. **Never change
`permissions`, `defaultMode` or any other safety setting, and never suggest `bypassPermissions`**: none
of it is needed.

## 1. Check what is there

Run these one at a time, and show the result as a short list with what to do about each problem:

- `gh auth status`: signed in, and the project is on GitHub (`gh repo view --json visibility,defaultBranchRef`).
- `jq --version` and `python3 --version` (3.9 or later).
- `.claude/skills/rlk-capture-lessons/hook.sh` is in this project. If not, the skill came as a plugin or for
  this person only: `npx skills add hashaaamm/Review-loop-kit/skills --skill rlk-capture-lessons` puts it there.
- What is set already: `CAPTURE_LESSONS*` and a hook with `rlk-capture-lessons/hook.sh` in
  `.claude/settings.json` and `.claude/settings.local.json`.

## 2. Ask four questions, in one message

Say in a few words what each answer means. The first answer is the one to recommend.

**How should it run?** (`CAPTURE_LESSONS`)

- `ask`: after a merge, Claude starts it in the background of your session. It can ask you for permission.
- `force`: a separate background worker, always, without you. It costs its own usage, at most 3 dollars a run.
- Only by hand: no hook.

**When?** (`CAPTURE_LESSONS_ON`, one or more; skip it for "only by hand")

- `merge`, `ready` (the label `ready-to-merge`), `lgtm` (an approval, or a comment that says LGTM)

**Where should a new rule go?** (`CAPTURE_LESSONS_RULES`)

- `comment`: the finished text in the summary on the pull request, ready to paste. Changes nothing.
- `pr`: in the lessons PR, so you only review and merge. This needs the link from step 4.
- `chat`: shown here, and you say where to put it. Not with `force`: it has no chat.

Tests, checks and guides come as a PR in every case. This is only about rules, because Claude Code protects
`.claude/`, where rules live.

**For whom?**

- Only me: `.claude/settings.local.json`, kept out of git.
- The whole team: `.claude/settings.json`, committed.

If the repository is public, also say that the skill reads the AI chats on this machine and is told not to
quote them, and that `CAPTURE_LESSONS_CHATS` set to `off` turns that off.

## 3. Show the change, then write it after a yes

Show the full change to the settings file. Keep everything that is in it already, and add to a list of
hooks instead of replacing it. When this skill's hook is there, change it: never add a second.

- `env`: `CAPTURE_LESSONS`, `CAPTURE_LESSONS_ON` (names with spaces between them) and
  `CAPTURE_LESSONS_RULES`. With `force`, also `CAPTURE_LESSONS_CHECK`: the command that runs this project's own
  checks. Find it, and show it.
- `hooks`: the block from [`hook-guide.md`](hook-guide.md), exactly.
- "Only by hand": no hook. Remove this skill's hook if it is there, and nothing else.

Claude Code may ask the person once more before it writes in `.claude/`. That is as it should be. If it is
refused, give the text to paste. Then check that the file is still valid: `jq . <file>`.

For "only me", check that git ignores the file: `git check-ignore .claude/settings.local.json`.

## 4. Only for `pr`: the link

A background run may not write in `.claude/`. So new rules get a folder of their own that it may write in,
and one link makes Claude Code load them as rules:

```
.claude/rules/lessons -> ../../docs/agent-rules
```

Say this plainly before you ask: **every file in `docs/agent-rules/` becomes an instruction to Claude, for
everyone in this project.** A background run can propose one only through a PR, so a person reads it first.
Rules that exist already stay where they are.

After a yes: make `docs/agent-rules/` with a `README.md` of one line ("Rules for coding agents, proposed by
rlk-capture-lessons and approved in a pull request."), then `mkdir -p .claude/rules` and
`ln -s ../../docs/agent-rules .claude/rules/lessons`. If something else is at either place, stop and ask.

It works only once both are on the branch that pull requests merge into. Until then a rule goes in the
summary. On Windows, git needs `core.symlinks` for links: suggest `comment` there.

## 5. Finish

Say, in a few lines:

- what was set, in which file, and what still has to be committed: with `force`, the skill itself has to be
  on the branch that pull requests merge into; with `pr`, the link and the folder too. Commit only when asked;
- that it starts with the **next** session;
- how to try it: `/rlk-capture-lessons <a merged PR> --dry-run`, and offer to do that now;
- how to stop it: run setup again, or set `CAPTURE_LESSONS` to `off`.
