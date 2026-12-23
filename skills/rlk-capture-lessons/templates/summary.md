# Template: the summary on the PR

Post only what is inside the block that fits. Keep the first line: it marks the summary as this skill's.

## When there were mistakes

```markdown
<!-- rlk-capture-lessons -->
## Lessons from this PR

**In short:** <one or two sentences: what went wrong most, and what we do about it>

| What went wrong | Found by | What was missing | Solution |
| --- | --- | --- | --- |
| <the mistake, with a link to where it shows> | <review, AI review, failed check, while building, after the merge> | <a guardrail, knowledge, a clear story, a design> | <the file, check or sentence that prevents it> |

**Change proposed:** #<new PR>, <what it adds, in a few words>

**Suggestions**
- <one concrete thing to do, and where; the most useful first>

Seen once: <a mistake that could come back but got no change, in a few words>

<sub>Read: <the sources you read>. Not read: <the sources you could not read, and why>.</sub>
```

- At most five rows and three suggestions. Leave out every part you do not need.
- One or two short sentences in a cell. A suggestion adds something: do not repeat a solution from the table.
- "Change proposed" is there only when you opened a PR.
- "Seen once" is only for a mistake that is in no other PR you looked at. One line for each mistake, each
  starting with exactly `Seen once:`, because later runs and `rlk-pipeline-retro` search for it.
- The last line names all seven sources from `sources.md`, as read or not read.
- Never quote a chat, and name no one.

## When there were none

```markdown
<!-- rlk-capture-lessons -->
**Lessons from this PR:** all good, nothing to improve.

<sub>Read: <sources>. Not read: <sources, and why>.</sub>
```

## Example

```markdown
<!-- rlk-capture-lessons -->
## Lessons from this PR

**In short:** a double click made two claims, and only a reviewer noticed. A new test now catches it.

| What went wrong | Found by | What was missing | Solution |
| --- | --- | --- | --- |
| [Submitting twice made two claims](https://example.com) | Review | A guardrail | A test that submits twice and expects one claim |
| [The error page was built twice](https://example.com) | Review | A clear story | The story says which existing screen to reuse |

**Change proposed:** #131, a test for double submits

**Suggestions**
- Add "what happens on a second click?" to the criteria of stories with a form.

Seen once: a new screen where one existed

<sub>Read: commits, review comments, AI review, checks, story, later bugs. Not read: AI chats (none on this machine).</sub>
```
