# Actions: March retrospective: claims

## A1. Say what happens the second time

- [ ] Add one line to the criteria: “On a second click, a retry or a refresh: …”. A story with a form or a payment is not ready without it.
- Where: .github/ISSUE_TEMPLATE/story.md (add a story or criteria)
- Prevents: F1
- Status: proposed. Priority: high. Owner: to agree
- We expect: The agent builds and tests the second click from the start.
- We check next time: Pull requests with F1. Now 6 of 24.

## A2. One test that submits everything twice

- [ ] Run every endpoint that creates or pays something twice with the same request, and expect one result. New endpoints join by themselves.
- Where: tests/test_submit_twice.py (add a test or check)
- Prevents: F1
- Status: proposed. Priority: high. Owner: to agree
- We expect: Nobody has to find this in a review again.
- We check next time: F1 found by the check instead of by a person.

## A3. A short list of shared helpers

- [ ] List the helpers for dates, money, CSV and uploads, with one example each. CLAUDE.md says to look there before writing a new one.
- Where: docs/guides/shared-helpers.md, with one line in CLAUDE.md (add a guide)
- Prevents: F2
- Status: proposed. Priority: medium. Owner: to agree
- We expect: The agent extends what we have.
- We check next time: Pull requests with F2. Now 5 of 24.
