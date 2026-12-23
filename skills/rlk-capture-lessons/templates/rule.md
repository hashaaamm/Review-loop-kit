# Rule: <topic>

- MUST <what always holds, with no exceptions>
- MUST NOT <what is never allowed>
- SHOULD <the default; a PR that departs from it says why>
- SHOULD NOT <what to avoid unless the PR says why>
- MAY <what is allowed, and left to whoever does the work>

Why: <the mistake, and a link to the PR where it happened>
Check: <the test or check that enforces it, or "none: a reviewer looks for it">

<!-- Delete this block. Keep only the lines you need; most rules are one or two. For a rule about some
files only, start the file with front matter that has `paths:`.

Example:

# Rule: submitting claims

- MUST create exactly one claim for each request
- MUST NOT save before the user confirms

Why: a double click made two claims, #128
Check: tests/test_submit.py::test_double_submit
-->
