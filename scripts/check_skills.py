"""Checks every skill before it is released.

Usage:  python3 -I scripts/check_skills.py

1. Front matter that strict YAML parsers read as written: `npx skills add` silently skips a skill that
   fails. `name` is the folder's name, and `description` is there and not over 1024 characters.
2. Links between files in this repository point at something.
3. The plugin manifests carry the same version.
4. Files that two skills share, so that each works alone, are the same.
5. Every page has the same look: the block between `look: start` and `look: end` in its template.

Standard library only. Exit status: 0 when everything passes, 1 otherwise.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ("chats.py",)
SPECIAL_START = tuple("!&*|>%@`{[,?-#")


def front_matter_problems(skill: Path) -> list:
    m = re.match(r"---\n(.*?)\n---\n", skill.read_text(encoding="utf-8"), re.S)
    if not m:
        return ["no front matter at the top"]
    problems, values = [], {}
    for line in m.group(1).split("\n"):
        km = re.match(r"([a-z-]+): (.+)$", line)
        if not km:
            problems.append(f"not a `key: value` line: {line}")
            continue
        key, value = km.group(1), km.group(2).strip()
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except ValueError:
                problems.append(f"`{key}` is not one quoted value")
        elif value.startswith((*SPECIAL_START, "'")) or ": " in value or " #" in value:
            problems.append(f"`{key}` holds a character YAML reads differently; put it in double quotes")
        values[key] = value
    if values.get("name") != skill.parent.name:
        problems.append("`name` is not the folder's name")
    if not 0 < len(values.get("description", "")) <= 1024:
        problems.append("`description` is missing or over 1024 characters")
    return problems


def link_problems(page: Path) -> list:
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
    links = re.findall(r"\]\(([^)\s#]+)[^)]*\)", text)
    return [f"link to nothing: {x}" for x in links if "://" not in x and not (page.parent / x).exists()]


def main() -> int:
    problems = []
    skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
    for skill in skills:
        problems += [f"{skill.relative_to(ROOT)}: {p}" for p in front_matter_problems(skill)]
    for page in [ROOT / "README.md", *sorted((ROOT / "skills").rglob("*.md"))]:
        problems += [f"{page.relative_to(ROOT)}: {p}" for p in link_problems(page)]
    manifests = [ROOT / d / "plugin.json" for d in (".claude-plugin", ".cursor-plugin")]
    if len({json.loads(m.read_text(encoding="utf-8"))["version"] for m in manifests}) != 1:
        problems.append("the plugin manifests carry different versions")
    for name in SHARED:
        copies = sorted((ROOT / "skills").glob(f"*/{name}"))
        if len({copy.read_bytes() for copy in copies}) != 1:
            problems.append(f"the copies of {name} are not the same")
    looks = {}
    for page in sorted((ROOT / "skills").rglob("*.html")):
        if "example" in page.parts:
            continue
        m = re.search(r"/\* look: start.*?/\* look: end \*/", page.read_text(encoding="utf-8"), re.S)
        looks[page.relative_to(ROOT)] = m.group(0) if m else None
    if None in looks.values() or len(set(looks.values())) > 1:
        problems.append(f"the pages do not have the same look: {', '.join(map(str, looks))}")
    if not skills:
        problems.append("no skills found")
    print("\n".join(f"FAIL {p}" for p in problems) or f"ok   {len(skills)} skills, their links and the manifests")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
