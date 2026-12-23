"""Tests of render.py on the made-up example: what it accepts, refuses and writes."""

import contextlib
import copy
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "rlk-pipeline-retro"
spec = importlib.util.spec_from_file_location("render", SKILL / "render.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)
EXAMPLE = json.loads((SKILL / "example" / "retrospective.json").read_text(encoding="utf-8"))


class Render(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.retro = copy.deepcopy(EXAMPLE)
        self.retro["findings"].sort(key=lambda f: f["id"])  # F1 first, whatever the example shows first

    def run_main(self, *more, evidence=None):
        (self.folder / "retrospective.json").write_text(json.dumps(self.retro), encoding="utf-8")
        if evidence:
            (self.folder / "evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = render.main([str(self.folder), *more])
        return code, err.getvalue()

    def written(self, name):
        return (self.folder / name).read_text(encoding="utf-8")

    def refused(self, *parts):
        code, err = self.run_main()
        self.assertEqual(code, 1)
        for part in parts:
            self.assertIn(part, err)
        self.assertFalse((self.folder / "dashboard.html").exists())

    def test_the_example_is_up_to_date(self):
        self.assertEqual(self.run_main(), (0, ""))
        for page in ("dashboard.html", "retrospective.md", "actions.md", "retrospective.json"):
            self.assertEqual(self.written(page), (SKILL / "example" / page).read_text(encoding="utf-8"), page)

    def test_numbers_come_from_the_evidence_and_the_last_retro(self):
        keys = ("repository", "numbers", "pull_requests", "notes")
        evidence = {key: self.retro.pop(key) for key in keys}
        del self.retro["previous"]
        self.refused("there is no evidence.json")
        last = self.folder / "last.json"
        last.write_text(json.dumps({"id": "feb", "title": "February", "date": "2026-02-28", "numbers": {"merged": 9}}))
        self.assertEqual(self.run_main("--previous", str(last), evidence=evidence), (0, ""))
        result = json.loads(self.written("retrospective.json"))
        self.assertEqual(result["numbers"], evidence["numbers"])
        self.assertEqual(result["previous"]["numbers"], {"merged": 9})

    def test_the_order_is_by_weight(self):
        self.retro["findings"].reverse()
        self.retro["actions"].reverse()
        self.assertEqual(self.run_main()[0], 0)
        result = json.loads(self.written("retrospective.json"))
        self.assertTrue(result["findings"][0]["serious"])
        counts = [len(f["prs"]) for f in result["findings"][1:]]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual([a["priority"] for a in result["actions"]], ["high", "high", "medium"])

    def test_a_finding_needs_proof_from_the_scope(self):
        first, second = self.retro["findings"][:2]
        first["evidence"] = []
        second["prs"] = [102, 999]
        second["evidence"][0]["url"] = "javascript:alert(1)"
        self.refused("F1: needs evidence", "F2: pull request 999 is not in the scope", "starts with https://")

    def test_once_is_no_pattern_unless_it_was_serious(self):
        serious = next(f for f in self.retro["findings"] if f.get("serious"))
        self.assertEqual(len(serious["prs"]), 1)
        del serious["serious"]
        self.refused("fewer than two pull requests")

    def test_actions_are_few_and_owned(self):
        self.retro["actions"][0]["approval"] = "approved"
        self.retro["actions"][1]["findings"] = ["F99"]
        self.retro["actions"].append({**self.retro["actions"][2], "id": "A4"})
        self.refused("A1: is approved, so it needs an `owner`", "A2: `findings`", "at most 3 actions")

    def test_a_change_only_helped_when_it_was_counted(self):
        del self.retro["previous_actions"][0]["after"]
        self.retro["previous_actions"][1]["before"] = {"prs": 5, "of": 2}
        self.refused("`helped` needs the numbers", "`before` must be like")

    def short(self):
        """One piece of work without pull requests, such as a branch."""
        for key in ("numbers", "pull_requests", "previous", "previous_actions", "epic"):
            del self.retro[key]
        proof = [{"source": "src/webhook.py:12", "note": "retries for ever"}]
        self.retro["went_well"] = [{"title": "Small steps", "evidence": proof}]
        self.retro["findings"] = self.retro["findings"][:1]
        del self.retro["findings"][0]["prs"]
        self.retro["findings"][0]["evidence"] = proof
        self.retro["actions"] = self.retro["actions"][:1]
        del self.retro["questions"]

    def test_the_short_form_has_no_dashboard(self):
        self.short()
        self.assertEqual(self.run_main(), (0, ""))
        text = self.written("retrospective.md")
        self.assertIn("`src/webhook.py:12` retries for ever", text)
        self.assertIn("## What went wrong", text)
        self.assertFalse((self.folder / "dashboard.html").exists())

    def test_an_epic_with_open_work_is_not_accepted(self):
        epic = self.retro["epic"]
        del epic["decided_by_team"]
        self.refused("epic: has open items")
        epic["verdict"] = "rejected"
        self.assertEqual(self.run_main()[0], 0)
        head = self.written("retrospective.md").split("---")[1]
        self.assertIn('verdict: "rejected"', head)
        self.assertIn('criteria: "declared"', head)

    def test_nobody_there_means_nothing_decided(self):
        self.retro["unattended"] = True
        self.retro["actions"][0].update(approval="approved", owner="claims team")
        self.refused("cannot be `decided_by_team`", "every action stays `proposed`")

    def test_typing_mistakes_are_found(self):
        self.retro["findings"][0]["started_in"] = "Coding"
        self.retro["findings"][1]["id"] = "F1"
        self.retro["extra"] = 1
        self.refused("`extra` is not a known field")
        del self.retro["extra"]
        self.refused("`started_in` must be one of", "`F1` is used as an id twice")

    def test_text_from_others_stays_text(self):
        token = "ghp_" + "a" * 36
        self.retro["findings"][0]["title"] = f"</script><img src=x onerror=alert(1)> | {token}"
        self.assertEqual(self.run_main()[0], 0)
        page = self.written("dashboard.html")
        self.assertEqual(page.count("</script>"), 2)
        self.assertNotIn("<img", page + self.written("retrospective.md"))
        for name in ("dashboard.html", "retrospective.md", "retrospective.json"):
            self.assertNotIn(token, self.written(name))

    def test_the_dashboard_loads_nothing(self):
        page = (SKILL / "templates" / "dashboard.html").read_text(encoding="utf-8")
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("innerHTML", page)
        self.assertEqual(re.findall(r"(?:src|href)=\"http|@import|url\((?!#)", page), [])

    def test_unreadable_files(self):
        (self.folder / "retrospective.json").write_text("{", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(render.main([str(self.folder)]), 1)


if __name__ == "__main__":
    unittest.main()
