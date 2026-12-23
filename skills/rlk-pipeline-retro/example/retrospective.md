---
id: "2026-03-31-march"
date: "2026-03-31"
unattended: false
epic: "Claims for customers"
verdict: "accepted with open items"
criteria: "declared"
---

# March retrospective: claims

Pull requests merged from 2 to 30 March 2026. 2026-03-31.

Actions that should happen once still happen twice: 6 of 24 pull requests had this, and people found every one of them in review. The stories never said what a second click should do. Start there, with one line in the story template and one shared test.

## Is it done? Accepted with open items

Claims for customers, judged by its own criteria. The team agreed to ship without the recording of phone reports.

- done: Submit and change a claim
- done: The assistant creates and cancels claims
- done: Pay out a claim
- open: Record a claim reported by phone

## What went well

- Small slices with screen and logic together were merged the same day. ([#105](https://example.com/claims/pull/105) 4 hours, no changes asked; [#112](https://example.com/claims/pull/112) 3 hours, no changes asked)
- Permission checks were there from the first version. ([#114](https://example.com/claims/pull/114) payout checks the handler's role; [#116](https://example.com/claims/pull/116) assignment does too)
- Pull requests with a map of the change needed fewer questions. ([#118](https://example.com/claims/pull/118) the reviewer started at the critical file)

## Did the last changes help?

- Check permissions in one shared place: **helped** (before 7 of 19; after 1 of 24; The one left is F5: a file link, not an endpoint.)
- Rule: remove debug code before opening a pull request: **no effect** (before 4 of 19; after 5 of 24; People still remove it by hand. A linter can do this instead of a rule.)
- Draw a design before work on the assistant: **not done** (No owner was agreed.)

## What keeps coming back

### F5. A customer could see another customer's file

- In 1 of 24 pull requests. Found in Release, started in Check.
- Seen: [#103](https://example.com/claims/pull/103#c9) fixed the next day, no sign that it was used
- Likely cause (high confidence): Uploads are served by link, and no check covers who may open one.

### F1. A second click does the work twice

- In 6 of 24 pull requests. Found in Review, started in Criteria.
- Seen: [#101](https://example.com/claims/pull/101#c1) two clicks make two claims; [#109](https://example.com/claims/pull/109#c2) the assistant creates a claim before the customer confirms; [#114](https://example.com/claims/pull/114#c3) a retry pays out a second time
- Likely cause (high confidence): None of the six stories says what happens on a second click or a retry. The agent built the normal path, and its own tests expect only that.

### F2. Rebuilds a helper we already have

- In 5 of 24 pull requests. Found in Review, started in Build.
- Seen: [#106](https://example.com/claims/pull/106#c1) a new date filter next to shared/dates; [#107](https://example.com/claims/pull/107#c2) its own CSV writer; [#120](https://example.com/claims/pull/120#c1) a third way to format money
- Likely cause (high confidence): No guide lists the shared helpers, so the agent only finds them when the prompt names them.

### F6. Debug code left in

- In 5 of 24 pull requests. Found in Review, started in Check.
- Seen: [#104](https://example.com/claims/pull/104#c1) a print in the cancel step; [#117](https://example.com/claims/pull/117#c2) a test account in the form
- Likely cause (high confidence): There is a rule against it, but nothing enforces it. A linter can.

### F3. Too large to review in one sitting

- In 4 of 24 pull requests. Found in Review, started in Plan.
- Seen: [#109](https://example.com/claims/pull/109) 1,480 lines, 3 rounds, 4 days open; [#114](https://example.com/claims/pull/114) 1,310 lines, waited 2 days for a first review
- Likely cause (medium confidence): The assistant and payout work went from story to code without a design step, so the structure was discussed in the pull request.

### F4. No test for a service that is down

- In 3 of 24 pull requests. Found in Review, started in Check.
- Seen: [#103](https://example.com/claims/pull/103#c4) upload fails without a message; [#114](https://example.com/claims/pull/114#c6) payout stops halfway on a 503
- Likely cause (medium confidence): The test setup has no simple way to make a service fail, so nobody writes these tests.

## Questions for the team

- What were we waiting for before the first review?
- Why could the assistant and payout work not be split?
- What did you correct in the chat with the agent that never reached a pull request?

## What we change

See [actions.md](actions.md).

## Other ideas, not now

- Delete the rule about debug code, in .claude/rules/style.md: Nobody follows it (F6). Turn on the linter's check instead.
- Move the release steps out of CLAUDE.md, in CONTRIBUTING.md: The agent reads 40 lines about releases in every chat, and needed them once.
- Say where the assistant's tools are defined, in CLAUDE.md, one line: The agent searched for them in three chats.

## Seen in the code, for later

- Money is formatted in three places. Worth one helper when someone is in that code.

## What we could not see

- Stories live in another tool that could not be read, except for the text copied into pull requests.
- Logs of failed checks older than 90 days are gone.
- Chats were read on one machine only; the other people's chats are not here.
