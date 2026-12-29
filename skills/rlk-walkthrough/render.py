"""Checks a walkthrough and turns it into one page.

Usage:  python3 -I render.py FOLDER [--part base|criteria|testing|stories|standards|risks|design|onboarding]

FOLDER holds `walkthrough.json`, written by the agent (schema.md says how). This writes `walkthrough.html`
next to it: one file, with every view that was asked for, that opens from disk and loads nothing. Pages of the
Technical Design Kit named in `diagrams` are put inside it, in the colours of this page.

Several agents can write it together: each part may be a file of its own, `parts/<part>.json`, and this joins
them. `--part` checks one of them while the others are still being written, and writes no page. `base` is what they
all build on: the intent, the stops and the map.

It refuses a walkthrough that does not hold together, such as a risk that points at no stop, and says
what to fix.

Standard library only, no network. Exit status: 0 when written, 1 when something has to be fixed, 2
when the arguments are wrong.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Each view, and the parts of walkthrough.json it is drawn from.
VIEWS = {
    "intent": ("criteria",),
    "map": ("map",),
    "story": ("stories",),
    "standards": ("standards",),
    "risk": ("risks",),
    "design": ("design",),
    "proof": ("criteria", "testing"),
    "onboarding": ("onboarding",),
}
# The parts that a helper can write by itself. The map is not one: every part points at its boxes.
PARTS = tuple(dict.fromkeys(part for parts in VIEWS.values() for part in parts if part != "map"))
CHANGE = ("new", "changed", "removed", "same")
LEVELS = ("low", "medium", "high", "critical")
INTENT = ("stated", "inferred", "missing")
# Where a change can come from. ITSELF is the change: it says why only after the fact.
ITSELF = ("pull request", "commit")
ORIGIN = ("issue", "story", "epic", "requirement", "discussion", "incident", "design", "review", *ITSELF)
PROOF = ("proven", "partly", "missing")
RUN = ("passed", "failed", "not run")
EVIDENCE = ("test", "check", "seen", "read")
STANDARD = ("met", "broken", "missing")
DESIGN = ("same", "different", "missing", "extra")
STORY = ("main", "failure", "alternative")
SECRET = re.compile(
    r"gh[pousr]_\w{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|sk-[\w-]{20,}|xox[abprs]-[\w-]{10,}"
    r"|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
# A pull request on GitHub. "Files changed" has an anchor for every line: the hash of the path, a side, the line.
PULL = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/pull/\d+")
# People paste these commands without much thought, so what can do harm outside a test is refused. Not a full list.
HARM = re.compile(
    r"\bsudo\b|\|\s*(?:ba|z|da)?sh\b|\brm\s+-\w+\s+[\"']?(?:/|~|\$HOME)|\bgit\s+push\b|\bgh\s+pr\s+merge\b"
    r"|\bterraform\s+(?:apply|destroy)\b|\bset\s+-e|\bexit\b"
)

# The colours of this repository's pages, under the names every page of the Technical Design Kit uses.
KIT_LOOK = """<style>
:root, :root[data-theme="light"] {
  --bg: #f6f8fb; --surface: #ffffff; --raised: #f2f5f9; --fg: #10141b; --muted: #546073; --faint: #66728a;
  --line: #dfe5ed; --grid: #dfe5ed; --seg: #e8edf3; --seg-on: #ffffff; --edge: #8b97a8;
  --accent: #0b7490; --accent-bg: #dcf3f8; --svc: #0b7490; --svc-bg: #dcf3f8; --agent: #7c3aed; --agent-bg: #f0e9fe;
  --py: #15754a; --py-bg: #dcf5e8; --exit: #cf3529; --exit-bg: #fde6e3;
  --io: #9a5200; --io-bg: #fdf0d9; --human: #9a5200; --human-bg: #fdf0d9;
}
:root[data-theme="dark"] {
  --bg: #0e1116; --surface: #161b23; --raised: #1f2631; --fg: #eeece6; --muted: #9aa5b5; --faint: #8390a2;
  --line: #2a3240; --grid: #2a3240; --seg: #232b37; --seg-on: #3a4557; --edge: #64728a;
  --accent: #4fd1e8; --accent-bg: #15313a; --svc: #4fd1e8; --svc-bg: #15313a; --agent: #b79cf5; --agent-bg: #292341;
  --py: #6fdca4; --py-bg: #17352a; --exit: #ff6b5e; --exit-bg: #3b2023;
  --io: #f2b13d; --io-bg: #362c1b; --human: #f2b13d; --human-bg: #362c1b;
}
:root {
  --font-display: "Bricolage Grotesque", Inter, "Segoe UI Variable Display", "Segoe UI", system-ui, sans-serif;
  --font-body: Inter, "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system, sans-serif;
}
#fstoggle { display: none; }
</style>
"""
# The diagram fills the window, so it starts in the kit's own full screen mode, and Escape closes it.
KIT_OPEN = """<script>
(function () {
  var full = document.getElementById("fstoggle");
  if (full) full.click();
  window.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    e.stopImmediatePropagation();
    window.parent.postMessage({ source: "rlk-diagram" }, "*");
  }, true);
})();
</script>
"""


# `docker exec` and `docker run` read the terminal, and with it the lines that were pasted after them.
EATS = re.compile(r"\bdocker\s+(?:compose\s+)?(?:exec|run)\b")
WIPES = re.compile(r"\bdocker\s+compose\b.*\bdown\b.*\s(?:-v|--volumes)\b")
NAMED = re.compile(r"\bCOMPOSE_PROJECT_NAME=\S+\s+docker\b|\s(?:-p|--project-name)[ =]\S+")


class Check:
    """Collects what has to be fixed, so the agent sees everything at once."""

    def __init__(self) -> None:
        self.problems: list = []

    def say(self, text: str) -> None:
        self.problems.append(text)

    def item(self, where: str, value: object, must: str, may: str = "") -> dict:
        """`value` as an object with the fields in `must`, and at most those in `may`."""
        if not isinstance(value, dict):
            self.say(f"{where}: must be an object")
            return {}
        for key in must.split():
            if value.get(key) in (None, "", [], {}):
                self.say(f"{where}: `{key}` is missing")
        for key in value:
            if key not in must.split() and key not in may.split():
                self.say(f"{where}: `{key}` is not a field; schema.md lists them")
        return value

    def items(self, where: str, value: object, least: int, most: int) -> list:
        if not isinstance(value, list):
            self.say(f"{where}: must be a list")
            return []
        if not least <= len(value) <= most:
            self.say(f"{where}: has {len(value)}, must be {least} to {most}")
        return value

    def one_of(self, where: str, item: dict, key: str, allowed: tuple) -> None:
        if item.get(key) is not None and item[key] not in allowed:
            self.say(f"{where}: `{key}` must be one of: {', '.join(allowed)}")

    def short(self, where: str, text: object, most: int) -> None:
        if len(str(text or "")) > most:
            self.say(f"{where}: `{text}` is over {most} characters and would not fit in the drawing")

    def known(self, where: str, refs: object, ids: set) -> None:
        for ref in refs if isinstance(refs, list) else [refs]:
            if ref is not None and (not isinstance(ref, str) or ref not in ids):
                self.say(f"{where}: points at `{ref}`, which does not exist")

    def ids(self, where: str, items: list) -> set:
        found = [i.get("id") for i in items if isinstance(i, dict) and isinstance(i.get("id"), str)]
        for name in sorted({i for i in found if found.count(i) > 1}):
            self.say(f"{where}: the id `{name}` is used twice")
        return set(found)

    def link(self, where: str, source: object) -> None:
        source = self.item(where, source, "label", "url")
        self.url(where, source.get("url"))

    def url(self, where: str, url: object) -> None:
        if url is not None and not re.match(r"https://[^\s\"'<>]+$", str(url)):
            self.say(f"{where}: `url` must start with https://")


def check_top(c: Check, w: dict) -> None:
    c.item(
        "walkthrough",
        w,
        "title target date summary risk risk_why minutes intent views route route_why stops explain",
        "size commit state code_url example criteria map stories standards risks design onboarding testing checks"
        " not_checked diagrams",
    )
    c.one_of("walkthrough", w, "risk", LEVELS)
    c.one_of("walkthrough", w, "state", ("draft", "open", "merged"))
    if not isinstance(w.get("minutes"), int):
        c.say("walkthrough: `minutes` must be a whole number")
    c.link("target", w.get("target"))
    c.url("code_url", w.get("code_url"))
    intent = c.item("intent", w.get("intent"), "status before goal", "quote source origin story searched outside")
    c.one_of("intent", intent, "status", INTENT)
    if intent.get("status") == "stated" and not (intent.get("quote") and intent.get("source")):
        c.say("intent: `stated` needs a `quote` and its `source`; without them it is `inferred` or `missing`")
    if intent.get("source") is not None:
        c.link("intent source", intent["source"])
    if intent.get("story") is not None:
        c.item("intent story", intent["story"], "who wants so", "source")
    origin = c.items("intent origin", intent.get("origin", []), 0, 8)
    for step in origin:
        step = c.item("intent origin", step, "kind label says", "url date")
        c.one_of(f"intent origin {step.get('label')}", step, "kind", ORIGIN)
        c.url(f"intent origin {step.get('label')}", step.get("url"))
    if not {s.get("kind") for s in origin if isinstance(s, dict)} & (set(ORIGIN) - set(ITSELF)) and not intent.get(
        "searched"
    ):
        c.say("intent: nothing outside the change says why it was made; list in `searched` where you looked for it")
    c.items("intent searched", intent.get("searched", []), 0, 10)
    views = c.items("views", w.get("views"), 1, len(VIEWS))
    c.known("views", views, set(VIEWS))
    c.known("route", c.items("route", w.get("route"), 1, len(VIEWS)), {v for v in views if isinstance(v, str)})
    for n, card in enumerate(c.items("explain", w.get("explain"), 3, 6), 1):
        c.item(f"explain {n}", card, "question answer")
    for n, run in enumerate(c.items("checks", w.get("checks", []), 0, 12), 1):
        c.item(f"check {n}", run, "name result", "ok")


def check_stops(c: Check, stops: list, nodes: set) -> None:
    for stop in stops:
        where = f"stop {stop.get('id', '?')}" if isinstance(stop, dict) else "stop"
        stop = c.item(where, stop, "id title file line change what why question", "code hot node was was_line")
        c.one_of(where, stop, "change", CHANGE)
        c.short(where, stop.get("title"), 60)
        if not isinstance(stop.get("line"), int):
            c.say(f"{where}: `line` must be a whole number")
        file = str(stop.get("file", ""))
        if file.startswith(("/", "~")) or ".." in file.split("/"):
            c.say(f"{where}: `file` must be a path inside the repository")
        if len(str(stop.get("code", "")).split("\n")) > 18:
            c.say(f"{where}: `code` is over 18 lines; show the lines that matter")
        # A reader judges a change by what it replaced, so a changed stop shows both.
        was = stop.get("was")
        if stop.get("change") == "changed" and stop.get("code") and not was:
            c.say(f"{where}: is `changed`, so give in `was` the old lines that `code` replaces, and `was_line`")
        if was is not None:
            if stop.get("change") != "changed" or not stop.get("code"):
                c.say(f"{where}: `was` is for a `changed` stop with `code`; a removed stop has its old lines in `code`")
            if not isinstance(stop.get("was_line"), int):
                c.say(f"{where}: `was` needs `was_line`, the first of those lines in the old file, a whole number")
            if len(str(was).split("\n")) > 18:
                c.say(f"{where}: `was` is over 18 lines; show the lines that matter")
            if was == stop.get("code"):
                c.say(f"{where}: `was` and `code` are the same, so nothing changed here: make it `same`")
        if stop.get("node"):
            c.known(where, stop["node"], nodes)


def check_map(c: Check, drawing: dict, nodes: set) -> None:
    c.item("map", drawing, "nodes edges says")
    at, change = {}, {}
    for node in c.items("map nodes", drawing.get("nodes"), 2, 12):
        node = c.item("map node", node, "id label col row change", "sub")
        where = f"map node {node.get('id')}"
        c.one_of(where, node, "change", CHANGE)
        c.short(where, node.get("label"), 18)
        c.short(where, node.get("sub"), 24)
        place = (node.get("col"), node.get("row"))
        if not (place[0] in range(5) and place[1] in range(4)):
            c.say(f"{where}: `col` must be 0 to 4 and `row` 0 to 3")
        elif place in at.values():
            c.say(f"{where}: another node is at the same `col` and `row`")
        else:
            at[node.get("id")] = place
        change[node.get("id")] = node.get("change")
    for edge in c.items("map edges", drawing.get("edges"), 1, 18):
        edge = c.item("map edge", edge, "from to label", "change")
        where = f"map edge {edge.get('from')} to {edge.get('to')}"
        c.known(where, [edge.get("from"), edge.get("to")], nodes)
        c.one_of(where, edge, "change", CHANGE)
        c.short(where, edge.get("label"), 15)
        a, b = at.get(edge.get("from")), at.get(edge.get("to"))
        if a and b:
            for axis in (0, 1):
                low, high = sorted((a[axis], b[axis]))
                if a[1 - axis] == b[1 - axis] and any(
                    p[1 - axis] == a[1 - axis] and low < p[axis] < high for p in at.values()
                ):
                    c.say(f"{where}: runs through a node between them; move one of them")


def check_stories(c: Check, stories: object, stops: set) -> None:
    for story in c.items("stories", stories, 1, 5):
        story = c.item("story", story, "title kind lanes steps", "says")
        where = f"story {story.get('title')}"
        c.one_of(where, story, "kind", STORY)
        lanes = c.items(f"{where}: lanes", story.get("lanes"), 2, 6)
        for lane in lanes:
            lane = c.item(f"{where}: lane", lane, "id label")
            c.short(where, lane.get("label"), 16)
        ids = c.ids(where, lanes)
        for n, step in enumerate(c.items(f"{where}: steps", story.get("steps"), 2, 12), 1):
            step = c.item(f"{where}, step {n}", step, "from to label detail", "stop problem")
            c.known(f"{where}, step {n}", [step.get("from"), step.get("to")], ids)
            c.known(f"{where}, step {n}", step.get("stop"), stops)
            c.short(f"{where}, step {n}", step.get("label"), 34)


def check_criteria(c: Check, criteria: object, stops: set) -> None:
    for item in c.items("criteria", criteria, 1, 12):
        item = c.item("criterion", item, "id text source proof", "stops evidence gap")
        where = f"criterion {item.get('id')}"
        c.one_of(where, item, "proof", PROOF)
        c.known(where, item.get("stops", []), stops)
        evidence = c.items(f"{where}: evidence", item.get("evidence", []), 0, 6)
        for e in evidence:
            c.one_of(where, c.item(f"{where}: evidence", e, "kind text", "source"), "kind", EVIDENCE)
        kinds = {e.get("kind") for e in evidence if isinstance(e, dict)}
        if item.get("proof") == "proven" and not kinds & {"test", "check", "seen"}:
            c.say(f"{where}: `proven` needs a test, a check or something seen working; reading the code is `partly`")
        if item.get("proof") in ("partly", "missing") and not item.get("gap"):
            c.say(f"{where}: say in `gap` what is not proven")


def check_steps(c: Check, where: str, steps: object, least: int) -> None:
    for n, step in enumerate(c.items(where, steps, least, 12), 1):
        step = c.item(f"{where}, step {n}", step, "do expect", "run")
        found = HARM.search(str(step.get("run", "")))
        if found:
            c.say(f"{where}, step {n}: `{found.group(0)}` does not belong in a command that people paste")
        for line in str(step.get("run", "")).replace("\\\n", " ").split("\n"):
            if EATS.search(line) and "<" not in line and "|" not in line[: EATS.search(line).start()]:
                c.say(f"{where}, step {n}: `docker exec` and `run` swallow what is pasted next; end with `</dev/null`")
            if WIPES.search(line) and not NAMED.search(line):
                c.say(f"{where}, step {n}: `down -v` deletes a database; name the project in the same line with `-p`")


def check_testing(c: Check, testing: object, criteria: object) -> None:
    testing = c.item("testing", testing, "where runs", "needs setup teardown")
    check_steps(c, "testing setup", testing.get("setup", []), 0)
    check_steps(c, "testing teardown", testing.get("teardown", []), 0)
    known = c.ids("criteria", criteria) if isinstance(criteria, list) else None
    for run in c.items("testing runs", testing.get("runs"), 1, 10):
        run = c.item("testing run", run, "title shows status steps", "proves setup cleanup")
        where = f"testing run {run.get('title')}"
        c.one_of(where, run, "status", RUN)
        if known is not None:
            c.known(where, run.get("proves", []), known)
        check_steps(c, f"{where}: setup", run.get("setup", []), 0)
        check_steps(c, where, run.get("steps"), 1)
        check_steps(c, f"{where}: cleanup", run.get("cleanup", []), 0)


def check_judgements(c: Check, w: dict, wanted: set, stops: set, nodes: set) -> None:
    if "standards" in wanted:
        for item in c.items("standards", w["standards"], 1, 12):
            item = c.item("standard", item, "rule source status expected found", "stop")
            c.one_of(f"standard {item.get('rule')}", item, "status", STANDARD)
            c.known(f"standard {item.get('rule')}", item.get("stop"), stops)
    if "risks" in wanted:
        for item in c.items("risks", w["risks"], 1, 7):
            item = c.item("risk", item, "title level tag fails notice undo stop", "node older")
            c.one_of(f"risk {item.get('title')}", item, "level", LEVELS)
            c.known(f"risk {item.get('title')}", item.get("stop"), stops)
            if item.get("node"):
                c.known(f"risk {item.get('title')}", item["node"], nodes)
    if "design" in wanted:
        design = c.item("design", w["design"], "source rows")
        c.link("design source", design.get("source"))
        for row in c.items("design rows", design.get("rows"), 1, 12):
            row = c.item("design row", row, "topic status", "agreed built decide stop")
            where = f"design row {row.get('topic')}"
            c.one_of(where, row, "status", DESIGN)
            c.known(where, row.get("stop"), stops)
            if row.get("status") != "missing" and not row.get("built"):
                c.say(f"{where}: `built` is missing")
            if row.get("status") != "extra" and not row.get("agreed"):
                c.say(f"{where}: `agreed` is missing")
            if row.get("status") != "same" and not row.get("decide"):
                c.say(f"{where}: say in `decide` what a person has to choose")
    if "onboarding" in wanted:
        on = c.item("onboarding", w["onboarding"], "start read words", "traps try")
        c.known("onboarding", c.items("onboarding: read", on.get("read"), 2, 8), stops)
        for word in c.items("onboarding: words", on.get("words"), 1, 10):
            c.item("onboarding word", word, "word means")


def marked_up(value: object, where: str = "") -> list:
    """Where text holds backticks, which the page shows as they are. Quotes, code and commands may hold them."""
    if isinstance(value, dict):
        return [
            f
            for key, v in value.items()
            if key not in ("quote", "code", "was", "run")
            for f in marked_up(v, f"{where} {key}")
        ]
    if isinstance(value, list):
        return [f for n, v in enumerate(value, 1) for f in marked_up(v, f"{where} {n}")]
    return [f"{where.strip()}: holds a backtick, and the page shows plain text"] if "`" in str(value) else []


def problems_in(w: object) -> list:
    c = Check()
    if not isinstance(w, dict):
        return ["walkthrough.json must hold one object"]
    check_top(c, w)
    drawing = w.get("map") if isinstance(w.get("map"), dict) else {}
    nodes = c.ids("map nodes", drawing["nodes"]) if isinstance(drawing.get("nodes"), list) else set()
    stops = c.items("stops", w.get("stops"), 1, 14)
    stop_ids = c.ids("stops", stops)
    check_stops(c, stops, nodes)

    wanted = {part for v in w.get("views") or [] if isinstance(v, str) for part in VIEWS.get(v, ())}
    for part in sorted({*wanted, *(p for p in ("map", *PARTS) if p in w)}):
        value = w.get(part)
        if value is None:
            c.say(f"{part}: is missing, and a view needs it; when there is nothing, write {{'none': 'why'}}")
        if value is None or (isinstance(value, dict) and "none" in value):
            wanted.discard(part)
            if value is not None and not (isinstance(value["none"], str) and value["none"].strip() and len(value) == 1):
                c.say(f"{part}: `none` stands alone and says why there is nothing")
        else:
            wanted.add(part)
    if "map" in wanted:
        check_map(c, drawing, nodes)
    if "stories" in wanted:
        check_stories(c, w["stories"], stop_ids)
    if "criteria" in wanted:
        check_criteria(c, w["criteria"], stop_ids)
    if "testing" in wanted:
        check_testing(c, w["testing"], w.get("criteria"))
    check_judgements(c, w, wanted, stop_ids, nodes)
    c.problems += marked_up(w)
    if SECRET.search(json.dumps(w, ensure_ascii=False)):
        c.say("walkthrough: holds something that looks like a key or token; take it out")
    return c.problems


def read_diagrams(c: Check, w: dict, folder: Path) -> list:
    """The pages the Technical Design Kit made, in this repository's colours. Its own files stay as they are."""
    pages = []
    for item in c.items("diagrams", w.get("diagrams", []), 0, 4):
        item = c.item("diagram", item, "view file title says")
        where = f"diagram {item.get('file')}"
        c.known(where, item.get("view"), {v for v in w.get("views") or [] if isinstance(v, str)})
        path = (folder / str(item.get("file"))).resolve()
        if folder.resolve() not in path.parents or not path.is_file():
            c.say(f"{where}: is not a file in the walkthrough's folder")
            continue
        page = path.read_text(encoding="utf-8")
        if 'id="design-data"' not in page or "</head>" not in page or "</body>" not in page:
            c.say(f"{where}: is not a page of the Technical Design Kit")
        elif SECRET.search(page):
            c.say(f"{where}: holds something that looks like a key or token; take it out")
        else:
            page = page.replace("</head>", KIT_LOOK + "</head>", 1)
            body, end = page.rsplit("</body>", 1)
            page = body + KIT_OPEN + "</body>" + end
            pages.append({"view": item.get("view"), "title": item.get("title"), "says": item.get("says"), "page": page})
    return pages


def as_json(value: object) -> str:
    """JSON for a script block: `<` is written as an escape, so nothing in the data can end the block."""
    text = json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")
    return text.replace("\u2028", " ").replace("\u2029", " ")


def with_links(w: dict) -> dict:
    """Each stop that is part of a pull request on GitHub gets the address of its line in "Files changed"."""
    pull = PULL.match(str(w["target"].get("url", "")))
    if not pull:
        return w
    stops = []
    for stop in w["stops"]:
        if stop["change"] != "same":
            path, side = hashlib.sha256(stop["file"].encode()).hexdigest(), "L" if stop["change"] == "removed" else "R"
            stop = {**stop, "diff_url": f"{pull.group(0)}/files#diff-{path}{side}{stop['line']}"}
        stops.append(stop)
    return {**w, "stops": stops}


def as_html(w: dict, diagrams: list) -> str:
    # Split, not replaced one after the other: the data may hold the word __KIT__.
    page = (HERE / "template.html").read_text(encoding="utf-8")
    top, rest = page.split("__DATA__")
    middle, end = rest.split("__KIT__")
    title = html.escape(str(w["title"]))
    return top.replace("__TITLE__", title) + as_json(with_links(w)) + middle + as_json(diagrams) + end


def read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{path.name} cannot be read: {error}") from None


def add_part(w: dict, path: Path) -> list:
    """Puts the file of one helper into the walkthrough: its part, extra stops, and what it did not check."""
    part, value = path.stem, read_json(path)
    if part not in PARTS:
        return [f"parts/{path.name}: is not a part; the names are: {', '.join(PARTS)}"]
    if not isinstance(value, dict) or part not in value:
        return [f"parts/{path.name}: must hold an object with `{part}`"]
    problems = [
        f"parts/{path.name}: `{key}` belongs somewhere else; this file holds `{part}`, `stops` and `not_checked`"
        for key in value
        if key not in (part, "stops", "not_checked")
    ]
    if part in w:
        problems.append(f"{part}: is in walkthrough.json and in parts/{path.name}; keep one")
    w[part] = value[part]
    for key in ("stops", "not_checked"):
        more = value.get(key, [])
        if isinstance(more, list) and isinstance(w.get(key, []), list):
            w[key] = [*w.get(key, []), *more]
        else:
            problems.append(f"parts/{path.name}: `{key}` must be a list")
    return problems


def check_one(w: dict, folder: Path, part: str) -> list:
    """What is wrong in one part, while the others are still being written."""
    if part == "base":
        ours = ("stop", "map", "intent", "target", "code_url")
        return [p for p in problems_in({**w, "views": ["map"], "route": ["map"]}) if p.startswith(ours)]
    views = [view for view, parts in VIEWS.items() if part in parts]
    w = {**w, "views": views, "route": views}
    before = problems_in({**w, part: {"none": "not written yet"}})
    problems = add_part(w, folder / "parts" / f"{part}.json")
    return problems + [p for p in problems_in(w) if p not in before]


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description="Check a walkthrough and write its page.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--part", choices=("base", *PARTS), help="only check this part, and write nothing")
    args = parser.parse_args(argv)
    folder, diagrams = args.folder, []
    try:
        w = read_json(folder / "walkthrough.json")
        if not isinstance(w, dict):
            raise ValueError("walkthrough.json must hold one object")
        if args.part:
            problems = check_one(w, folder, args.part)
        else:
            problems = [p for path in sorted((folder / "parts").glob("*.json")) for p in add_part(w, path)]
            c = Check()
            diagrams = read_diagrams(c, w, folder)
            problems += problems_in(w) + c.problems
    except ValueError as error:
        print(f"render: {error}", file=sys.stderr)
        return 1
    if problems:
        print("\n".join(f"FIX  {p}" for p in problems), file=sys.stderr)
        return 1
    if args.part:
        print(f"ok   {args.part}")
        return 0
    page = folder / "walkthrough.html"
    page.write_text(as_html(w, diagrams), encoding="utf-8")
    print(page)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
