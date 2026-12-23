# Is the epic done?

For an epic, a release or any larger goal, the retro also answers one question: is it done? This goes in `epic` in
`retrospective.json`.

1. **Find its items** and their state: open issues, a milestone, a task list, or a file such as `tickets.toml`,
   `tasks.md` or `sprint-status.yaml`. When the project has a command that shows the state, use the one that only
   reads. Each item is `done`, `dropped` (someone decided so) or `open`. An item nobody closed is `open`, also
   when its code seems to be there.
2. **Find its criteria:** what it said would be true at the end. Then `criteria` is `declared`. When nothing is written,
   read them from the plans and the changes, and say `inferred`.
3. **Look for proof of each:** a test, a run, a page you can open. "It is built" is not proof. What has none goes in
   `unmet`, in a few words.
4. **Give the verdict:**
   - `rejected` when an item is open or a criterion is not met. Name each one.
   - `accepted with open items` when only small things are left that the criteria do not ask for, or when the team
     decides so.
   - `accepted` when everything is done and proven.

A person can decide otherwise. Then set `decided_by_team`, with the reason in `note`. With `--unattended` nobody can, so
open work always means `rejected`.

This is a judgement on paper only. **Close nothing**: leave the epic, its stories, its plans and their states as they are.
