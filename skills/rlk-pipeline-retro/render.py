"""Checks a retrospective and turns it into the pages for the meeting.

Usage:  python3 -I render.py FOLDER [--previous OTHER/retrospective.json]

FOLDER holds `retrospective.json`, written by the agent (schema.md says how), and `evidence.json` from
collect.py. This adds the numbers to retrospective.json, so nobody has to copy them by hand, and writes
next to it: `dashboard.html` for the meeting, `retrospective.md` and `actions.md`.

Work without merged pull requests, such as one chat, a branch or an epic outside GitHub, has no
evidence.json. It gets the short form: the same checks and Markdown pages, without the dashboard.

It refuses a retrospective that does not hold together, such as a finding without evidence, and says
what to fix. After that, retrospective.json is complete: rendering it again needs no evidence.json.

Standard library only, no network. Exit status: 0 when written, 1 when something has to be fixed, 2
when the arguments are wrong.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGES = ("Plan", "Criteria", "Build", "Check", "Review", "Release")
KINDS = (
    "test or check",
    "review point",
    "guide",
    "rule",
    "pointer",
    "tool or access",
    "story or criteria",
    "design step",
    "way of working",
)
HOW = ("add", "tighten", "move", "delete")
VERDICTS = ("accepted", "accepted with open items", "rejected")
LEVELS = ("high", "medium", "low")
DEBTS = ("technical", "cognitive", "intent", "verification")
APPROVAL = ("proposed", "approved", "later", "declined")
RESULTS = ("helped", "no effect", "too early", "not done")
MOST_ACTIONS = 3
SECRET = re.compile(
    r"gh[pousr]_\w{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|sk-[\w-]{20,}|xox[abprs]-[\w-]{10,}"
    r"|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}"
)

# For each part: the fields it must have, and those it may have.
TOP = (
    {"id", "title", "scope", "date", "in_short", "went_well", "findings", "actions"},
    {"previous_actions", "missing", "example", "repository", "numbers", "pull_requests", "previous", "notes"}
    | {"questions", "epic", "other_ideas", "follow_ups", "assumptions", "unattended"},
)
FINDING = (
    {"id", "title", "category", "found_in", "started_in", "evidence", "cause", "confidence"},
    {"prs", "serious", "debt", "seen_before"},
)
ACTION = (
    {"id", "title", "how", "kind", "target", "change", "findings", "priority", "expected", "measure"},
    {"owner", "approval"},
)
PREVIOUS = ({"title", "result"}, {"before", "after", "note"})
EPIC = ({"name", "verdict", "criteria", "items"}, {"unmet", "decided_by_team", "note"})
IDEA = ({"title", "target", "why"}, set())


def fields(where: str, item: object, spec: tuple) -> list:
    if not isinstance(item, dict):
        return [f"{where}: must be an object"]
    must, may = spec
    problems = [f"{where}: `{key}` is missing" for key in sorted(must - item.keys())]
    return problems + [f"{where}: `{key}` is not a known field" for key in sorted(item.keys() - must - may)]


def one_of(where: str, item: dict, key: str, allowed: tuple) -> list:
    if key not in item or item[key] in allowed:
        return []
    return [f"{where}: `{key}` must be one of: {', '.join(allowed)}"]


def links(where: str, evidence: object, known: set) -> list:
    problems = []
    if not isinstance(evidence, list) or not evidence:
        return [f"{where}: needs evidence with a link; without it, leave it out"]
    if not known:
        for item in evidence:
            problems += fields(f"{where}, evidence", item, ({"source", "note"}, {"url"}))
            if isinstance(item, dict) and not str(item.get("url", "https://")).startswith("https://"):
                problems.append(f"{where}: a link in the evidence must start with https://")
        return problems
    for item in evidence:
        problems += fields(f"{where}, evidence", item, ({"pr", "url", "note"}, set()))
        if isinstance(item, dict):
            if item.get("pr") not in known:
                problems.append(f"{where}: evidence is from pull request {item.get('pr')}, which is not in the scope")
            if not str(item.get("url", "")).startswith("https://"):
                problems.append(f"{where}: evidence needs a link that starts with https://")
    return problems


def finding_problems(finding: object, known: set) -> list:
    where = f"finding {finding.get('id', '?')}" if isinstance(finding, dict) else "finding"
    problems = fields(where, finding, FINDING)
    if problems:
        return problems
    for key, allowed in (("found_in", STAGES), ("started_in", STAGES), ("confidence", LEVELS), ("debt", DEBTS)):
        problems += one_of(where, finding, key, allowed)
    if not known:
        if finding.get("prs"):
            problems.append(f"{where}: names pull requests, but there is no evidence.json to compare them with")
        return problems + links(where, finding["evidence"], known)
    prs = finding.get("prs")
    if not isinstance(prs, list) or len(set(prs)) != len(prs):
        return [*problems, f"{where}: `prs` must be a list with each number once"]
    problems += [f"{where}: pull request {n} is not in the scope" for n in prs if n not in known]
    if len(prs) < 2 and not finding.get("serious"):
        problems.append(f"{where}: is in fewer than two pull requests; leave it out, or mark it `serious`")
    return problems + links(where, finding["evidence"], known)


def action_problems(action: object, findings: set) -> list:
    where = f"action {action.get('id', '?')}" if isinstance(action, dict) else "action"
    problems = fields(where, action, ACTION)
    if problems:
        return problems
    problems += one_of(where, action, "kind", KINDS)
    problems += one_of(where, action, "how", HOW)
    problems += one_of(where, action, "priority", LEVELS)
    problems += one_of(where, action, "approval", APPROVAL)
    unknown = set(action["findings"]) - findings
    if unknown or not action["findings"]:
        problems.append(f"{where}: `findings` must name at least one finding from this retrospective")
    if action.get("approval") == "approved" and not action.get("owner"):
        problems.append(f"{where}: is approved, so it needs an `owner`: a team or a role")
    return problems


def result_problems(item: object) -> list:
    where = "previous action"
    problems = fields(where, item, PREVIOUS)
    if problems:
        return problems
    problems += one_of(where, item, "result", RESULTS)
    for key in ("before", "after"):
        count = item.get(key)
        if count is not None and not (
            isinstance(count, dict)
            and all(type(count.get(k)) is int for k in ("prs", "of"))
            and 0 <= count["prs"] <= count["of"]
            and count["of"] > 0
        ):
            problems.append(f"{where}: `{key}` must be like " + '{"prs": 3, "of": 20}')
    if item["result"] in ("helped", "no effect") and not (item.get("before") and item.get("after")):
        problems.append(f"{where}: `{item['result']}` needs the numbers `before` and `after`; else it is `too early`")
    return problems


def epic_problems(epic: object, unattended: bool) -> list:
    problems = fields("epic", epic, EPIC)
    if problems:
        return problems
    problems += one_of("epic", epic, "verdict", VERDICTS)
    problems += one_of("epic", epic, "criteria", ("declared", "inferred"))
    for item in epic["items"]:
        problems += fields("epic, item", item, ({"title", "state"}, {"url"}))
        if isinstance(item, dict):
            problems += one_of("epic, item", item, "state", ("done", "dropped", "open"))
    if problems:
        return problems
    unfinished = any(item["state"] == "open" for item in epic["items"]) or bool(epic.get("unmet"))
    if unattended and epic.get("decided_by_team"):
        problems.append("epic: nobody was there, so it cannot be `decided_by_team`")
    if unfinished and epic["verdict"] != "rejected" and not epic.get("decided_by_team"):
        problems.append("epic: has open items or unmet criteria, so it is `rejected` until the team decides otherwise")
    return problems


def problems_in(retro: dict) -> list:
    problems = fields("retrospective", retro, TOP)
    if problems:
        return problems
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(retro["id"])):
        problems.append("retrospective: `id` may hold only small letters, digits and dashes")
    known = {p["number"] for p in retro.get("pull_requests", [])}
    if bool(known) != bool(retro.get("numbers")):
        return [*problems, "retrospective: `numbers` and `pull_requests` go together; both come from collect.py"]
    unattended = bool(retro.get("unattended"))
    if "epic" in retro:
        problems += epic_problems(retro["epic"], unattended)
    for item in retro.get("other_ideas", []):
        problems += fields("other idea", item, IDEA)
    if unattended and any(a.get("approval", "proposed") != "proposed" for a in retro["actions"] if isinstance(a, dict)):
        problems.append("retrospective: nobody was there, so every action stays `proposed`")
    for finding in retro["findings"]:
        problems += finding_problems(finding, known)
    for item in retro["went_well"]:
        problems += fields("went well", item, ({"title", "evidence"}, set()))
        problems += links("went well", item.get("evidence") if isinstance(item, dict) else None, known)
    names = [f.get("id") for f in retro["findings"] if isinstance(f, dict)]
    for action in retro["actions"]:
        problems += action_problems(action, set(names))
    names += [a.get("id") for a in retro["actions"] if isinstance(a, dict)]
    problems += [f"`{name}` is used as an id twice" for name in sorted({str(n) for n in names if names.count(n) > 1})]
    if len(retro["actions"]) > MOST_ACTIONS:
        problems.append(f"retrospective: at most {MOST_ACTIONS} actions; keep those that prevent the most")
    for item in retro.get("questions", []):
        problems += fields("question", item, ({"question"}, {"answer", "about"}))
    for item in retro.get("previous_actions", []):
        problems += result_problems(item)
    return problems


def clean(value: object) -> object:
    """The same data without known kinds of secrets."""
    if isinstance(value, str):
        return SECRET.sub("[secret removed]", value)
    if isinstance(value, list):
        return [clean(v) for v in value]
    return {k: clean(v) for k, v in value.items()} if isinstance(value, dict) else value


def in_order(retro: dict) -> dict:
    """Serious findings first, then those in the most pull requests; actions by priority."""
    retro["findings"].sort(key=lambda f: (not f.get("serious"), -len(f.get("prs", []))))
    retro["actions"].sort(key=lambda a: LEVELS.index(a["priority"]))
    return retro


def one_line(text: object) -> str:
    """Safe inside Markdown: one line, no HTML, no broken tables."""
    return " ".join(str(text).split()).replace("<", "&lt;").replace("|", "\\|")


def proof(evidence: list) -> str:
    def source(e: dict) -> str:
        name = f"#{e['pr']}" if "pr" in e else one_line(e["source"])
        return f"[{name}]({e['url']})" if e.get("url") else f"`{name}`"

    return "; ".join(f"{source(e)} {one_line(e['note'])}" for e in evidence)


def bullets(items: list, empty: str) -> list:
    return [f"- {one_line(item)}" for item in items] or [empty]


def epic_markdown(epic: dict) -> list:
    how = "its own criteria" if epic["criteria"] == "declared" else "criteria read from its plans and changes"
    lines = ["", f"## Is it done? {epic['verdict'].capitalize()}", ""]
    lines += [
        f"{one_line(epic['name'])}, judged by {how}." + (f" {one_line(epic['note'])}" if epic.get("note") else "")
    ]
    lines += ["", *(f"- {item['state']}: {one_line(item['title'])}" for item in epic["items"])]
    return lines + [f"- not met: {one_line(x)}" for x in epic.get("unmet", [])]


def front_matter(retro: dict) -> list:
    """For other tools: what was judged, and how."""
    epic = retro.get("epic")
    values = {"id": retro["id"], "date": retro["date"], "unattended": bool(retro.get("unattended"))}
    if epic:
        values.update(epic=epic["name"], verdict=epic["verdict"], criteria=epic["criteria"])
    return ["---", *(f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in values.items()), "---", ""]


def as_markdown(retro: dict) -> str:
    total = len(retro.get("pull_requests", []))
    lines = [*front_matter(retro), f"# {one_line(retro['title'])}", ""]
    lines += [f"{one_line(retro['scope'])}. {retro['date']}.", ""]
    lines += [one_line(retro["in_short"])] + (epic_markdown(retro["epic"]) if retro.get("epic") else [])
    lines += ["", "## What went well", ""]
    lines += [f"- {one_line(w['title'])} ({proof(w['evidence'])})" for w in retro["went_well"]] or ["Nothing noted."]
    if retro.get("previous_actions"):
        lines += ["", "## Did the last changes help?", ""]
        for item in retro["previous_actions"]:
            counts = [f"{key} {c['prs']} of {c['of']}" for key in ("before", "after") if (c := item.get(key))]
            detail = "; ".join([*counts, *([one_line(item["note"])] if item.get("note") else [])])
            lines.append(f"- {one_line(item['title'])}: **{item['result']}**" + (f" ({detail})" if detail else ""))
    lines += ["", "## What keeps coming back" if total else "## What went wrong", ""]
    for f in retro["findings"]:
        lines += [
            f"### {f['id']}. {one_line(f['title'])}",
            "",
            (f"- In {len(f['prs'])} of {total} pull requests. " if total else "- ")
            + f"Found in {f['found_in']}, started in {f['started_in']}.",
            f"- Seen: {proof(f['evidence'])}",
            f"- Likely cause ({f['confidence']} confidence): {one_line(f['cause'])}",
            "",
        ]
    if not retro["findings"]:
        lines += ["Nothing came back.", ""]
    if retro.get("questions"):
        lines += ["## Questions for the team", ""]
        lines += [
            f"- {one_line(q['question'])}" + (f" **{one_line(q['answer'])}**" if q.get("answer") else "")
            for q in retro["questions"]
        ]
        lines.append("")
    lines += ["## What we change", "", "See [actions.md](actions.md)."]
    if retro.get("other_ideas"):
        lines += ["", "## Other ideas, not now", ""]
        lines += [
            f"- {one_line(i['title'])}, in {one_line(i['target'])}: {one_line(i['why'])}" for i in retro["other_ideas"]
        ]
    if retro.get("follow_ups"):
        lines += ["", "## Seen in the code, for later", "", *bullets(retro["follow_ups"], "")]
    if retro.get("assumptions"):
        lines += ["", "## Assumed, because nobody was there to ask", "", *bullets(retro["assumptions"], "")]
    missing = [*retro.get("missing", []), *retro.get("notes", [])]
    lines += ["", "## What we could not see", "", *bullets(missing, "Nothing.")]
    return "\n".join(lines) + "\n"


def actions_markdown(retro: dict) -> str:
    lines = [f"# Actions: {one_line(retro['title'])}", ""]
    for a in retro["actions"]:
        approval = a.get("approval", "proposed")
        lines += [
            f"## {a['id']}. {one_line(a['title'])}",
            "",
            f"- [ ] {one_line(a['change'])}",
            f"- Where: {one_line(a['target'])} ({a['how']} a {a['kind']})",
            f"- Prevents: {', '.join(a['findings'])}",
            f"- Status: {approval}. Priority: {a['priority']}. Owner: {one_line(a.get('owner') or 'to agree')}",
            f"- We expect: {one_line(a['expected'])}",
            f"- We check next time: {one_line(a['measure'])}",
            "",
        ]
    if not retro["actions"]:
        lines += ["Nothing to change. That is a good result.", ""]
    return "\n".join(lines).rstrip() + "\n"


def as_html(retro: dict) -> str:
    """The dashboard: one file, with the data as JSON that cannot end the script it stands in."""
    data = json.dumps(retro, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", " ").replace("\u2029", " ")
    page = (HERE / "templates" / "dashboard.html").read_text(encoding="utf-8")
    title = one_line(retro["title"]).replace("\\|", "|")
    return page.replace("__TITLE__", title).replace("__DATA__", data)


def read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{path.name}: {error}") from None
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: must be an object")
    return data


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description="Check a retrospective and write its pages.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--previous", type=Path, help="retrospective.json of the last retrospective, to compare with")
    args = parser.parse_args(argv)
    try:
        retro = read(args.folder / "retrospective.json")
        if (args.folder / "evidence.json").exists():
            retro.update(read(args.folder / "evidence.json"))
        if args.previous:
            last = read(args.previous)
            retro["previous"] = {key: last.get(key) for key in ("id", "title", "date", "numbers")}
    except ValueError as error:
        print(f"render: {error}", file=sys.stderr)
        return 1
    problems = problems_in(retro)
    if problems:
        print("\n".join(f"FIX  {p}" for p in problems), file=sys.stderr)
        return 1
    retro = in_order(clean(retro))
    if retro.get("pull_requests"):
        hit = {n for finding in retro["findings"] if len(finding["prs"]) > 1 for n in finding["prs"]}
        retro["numbers"]["with_findings"] = round(len(hit) / len(retro["pull_requests"]), 3)
    pages = {
        "retrospective.json": json.dumps(retro, indent=1, ensure_ascii=False) + "\n",
        "retrospective.md": as_markdown(retro),
        "actions.md": actions_markdown(retro),
    }
    if retro.get("pull_requests"):
        pages["dashboard.html"] = as_html(retro)
    for name, text in pages.items():
        (args.folder / name).write_text(text, encoding="utf-8")
        print(args.folder / name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
