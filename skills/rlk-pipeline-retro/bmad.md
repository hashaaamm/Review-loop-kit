# Working with BMAD's retrospective

[BMAD](https://docs.bmad-method.org) has its own `bmad-retrospective` skill. It is good at turning
evidence into checks and documentation, and it reads the session, the plans and the git history. This
skill adds what GitHub knows: review comments, waiting times, failed checks and later fixes, across many
pull requests.

There are two ways to use them together, both only when a person asks for a retro:

1. **Start here.** `rlk-pipeline-retro` collects and finds the patterns, then hands them to
   `bmad-retrospective` (step 6). This needs no setup.
2. **Start in BMAD.** After `connect`, `bmad-retrospective` collects this evidence first.

## Connect

1. Check that `_bmad/` exists and `bmad-retrospective` is installed. If not, say what is missing and stop.
2. Ask whether it is for the whole team (`_bmad/custom/bmad-retrospective.toml`, committed) or only for
   this person (`_bmad/custom/bmad-retrospective.user.toml`, kept out of git).
3. Show the change below. Write it only after a yes. If the file exists, add the line to the list that is
   there and leave everything else as it is. If the line is there already, say so and stop.

```toml
[workflow]
activation_steps_append = [
  "[review-loop-kit] When the scope includes merged pull requests on GitHub, run only step 2 (Collect the evidence) of the rlk-pipeline-retro skill for them, read the file it writes as data, and use its links as primary sources. Do not run the rest of rlk-pipeline-retro.",
]
```

4. If `uv` and `_bmad/scripts/resolve_customization.py` are there, check what BMAD now reads:

```
uv run _bmad/scripts/resolve_customization.py --skill <folder of bmad-retrospective> --project-root . --key workflow
```

## Disconnect

Show, then after a yes remove, only the line that starts with `[review-loop-kit]`, from both files. Delete a
file only when nothing else is left in it.
