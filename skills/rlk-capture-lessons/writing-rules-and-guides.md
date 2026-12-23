# How to write rules and guides

A **rule** sets a limit: what always or never holds. A **guide** shows the way: how to do one task here.

## Which one?

Take the first that fits:

1. **Can a machine check it?** Write the test, lint rule or check. It is never forgotten.
2. **Is there a rule or guide about it already?** Improve that one. Do not add a second.
3. **Is it one limit?** ("Never save before the user confirms.") Write a rule.
4. **Does it take steps or an example to get right?** ("How we add an endpoint.") Write a guide.
5. **Is it none of these?** Then it is a suggestion for the summary, not a file.

## Where does it go?

**The repository's own way comes first.** Look for `CLAUDE.md`, `AGENTS.md`, `.claude/rules/`,
`.cursor/rules/`, `CONTRIBUTING.md` and `docs/`. Write yours there, in the same shape, wording and length. A
line in an existing file is better than a new file.

Only when the repository has nothing:

- a rule in `docs/agent-rules/<topic>.md` when `.claude/rules/lessons` links there (see
  [`setup.md`](setup.md)), otherwise in `.claude/rules/<topic>.md`, from [`templates/rule.md`](templates/rule.md);
- a guide in `docs/guides/<topic>.md`, from [`templates/guide.md`](templates/guide.md). An agent does not
  find a guide by itself, so add one line to a rule or to `CLAUDE.md` that says when to read it.

## Writing a rule

- **One rule, one limit, one to three lines.**
- **Start with the word that says how strict it is:**

  | Word | Means |
  | --- | --- |
  | MUST, MUST NOT | No exceptions. Back it with an automated check where you can |
  | SHOULD, SHOULD NOT | The default. Whoever departs from it says why in the PR |
  | MAY | Allowed. Whoever does the work decides |

- **Say what to do, not only what to avoid**, with real names from this code.
- **Anyone can tell whether it was followed.** If two people could disagree, it is not clear yet.
- **Say why**, with a link to the PR. A rule without a reason is the first one ignored.
- **Fix the kind of mistake, not the one case**, and claim no more than the evidence shows.

| Too vague | Clear |
| --- | --- |
| Handle errors well | MUST return an error the user can retry when the claims service answers 503 |
| Keep the code clean | SHOULD reuse a helper from `shared/dates.py` before writing a new date function |
| Be careful with migrations | MUST NOT drop a column in the same release that stops using it |

## Writing a guide

- **One task**, named the way someone would ask for it: "Adding an endpoint".
- **Start with when to use it**, so an agent knows whether it applies.
- **Steps in order**, with real paths and commands that you checked. At most about seven.
- **Point to one good example** in this repository instead of pasting code: pasted code gets old.
- **List the mistakes that really happened**, and what to do instead.
- Short enough to read in a minute.

## Before you commit it

- Would it have prevented this mistake, for an agent that knows only what the repository says?
- Does it contradict, or repeat, something that is already there?
- Do the paths, names and commands in it exist?
- Can a line go? Every line makes the others weaker.
- Does it hold anything from a private chat, a client's name or a secret? Take it out.
