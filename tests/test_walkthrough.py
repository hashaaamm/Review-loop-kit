"""Tests of rlk-walkthrough: its example, what render.py accepts, refuses and writes, and the hook in its guide."""

import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "rlk-walkthrough"
spec = importlib.util.spec_from_file_location("walkthrough_render", SKILL / "render.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)
EXAMPLE = json.loads((SKILL / "example" / "walkthrough.json").read_text(encoding="utf-8"))


class Walkthrough(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "page"
        shutil.copytree(SKILL / "example" / "diagrams", self.folder / "diagrams")
        self.w = copy.deepcopy(EXAMPLE)

    def run_main(self):
        (self.folder / "walkthrough.json").write_text(json.dumps(self.w), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = render.main([str(self.folder)])
        return code, err.getvalue()

    def page(self):
        self.assertEqual(self.run_main(), (0, ""))
        return (self.folder / "walkthrough.html").read_text(encoding="utf-8")

    def refused(self, *parts):
        code, err = self.run_main()
        self.assertEqual(code, 1, "it was accepted")
        for part in parts:
            self.assertIn(part, err)
        self.assertFalse((self.folder / "walkthrough.html").exists())

    def test_the_example_is_up_to_date_and_shows_every_view(self):
        self.assertEqual(self.page(), (SKILL / "example" / "walkthrough.html").read_text(encoding="utf-8"))
        self.assertEqual(set(self.w["views"]), set(render.VIEWS))

    def test_one_view_needs_only_its_own_part(self):
        for view, parts in render.VIEWS.items():
            with self.subTest(view):
                self.w = copy.deepcopy(EXAMPLE)
                self.w.update(views=[view], route=[view], diagrams=[])
                for other in set(render.PARTS) - set(parts):
                    del self.w[other]
                self.page()
                part = parts[-1]
                del self.w[part]
                (self.folder / "walkthrough.html").unlink()
                self.refused(f"{part}: is missing")

    def split(self):
        """The example as several agents would write it: a base, and one file for each part."""
        (self.folder / "parts").mkdir()
        for part in render.PARTS:
            self.write_part(part, {part: self.w.pop(part)})

    def write_part(self, part, value):
        (self.folder / "parts" / f"{part}.json").write_text(json.dumps(value), encoding="utf-8")

    def check_part(self, part):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = render.main([str(self.folder), "--part", part])
        return code, out.getvalue() + err.getvalue()

    def test_parts_make_the_same_page_as_one_file(self):
        self.split()
        self.write_part("risks", {"risks": EXAMPLE["risks"], "not_checked": ["The load."]})
        data = json.loads(re.search(r'id="data">(.*?)</script>', self.page(), re.S).group(1))
        self.assertEqual(data.pop("not_checked"), [*EXAMPLE["not_checked"], "The load."])
        self.assertEqual(data, {key: value for key, value in EXAMPLE.items() if key != "not_checked"})

    def test_a_part_can_be_checked_before_the_rest_is_written(self):
        self.split()
        for later in ("summary", "risk", "risk_why", "minutes", "route", "route_why", "explain", "views"):
            del self.w[later]
        shutil.rmtree(self.folder / "parts")
        (self.folder / "parts").mkdir()
        self.refused("`summary` is missing")
        self.assertEqual(self.check_part("base"), (0, "ok   base\n"))
        for part in render.PARTS:
            with self.subTest(part):
                self.assertEqual(self.check_part(part)[0], 1)
                self.write_part(part, {part: EXAMPLE[part]})
                self.assertEqual(self.check_part(part), (0, f"ok   {part}\n"))
        broken = copy.deepcopy(EXAMPLE["risks"])
        broken[0]["stop"] = "gone"
        self.write_part("risks", {"risks": broken})
        code, said = self.check_part("risks")
        self.assertEqual((code, said.count("FIX")), (1, 1))
        self.assertIn("points at `gone`", said)
        self.assertFalse((self.folder / "walkthrough.html").exists())

    def test_a_part_keeps_to_its_own_file(self):
        self.split()
        self.write_part("risks", {"risks": EXAMPLE["risks"], "summary": "x", "stops": [EXAMPLE["stops"][0]]})
        self.write_part("design", {"standards": []})
        self.write_part("notes", {"notes": []})
        self.w["stories"] = EXAMPLE["stories"]
        self.refused(
            "`summary` belongs somewhere else",
            "the id `confirm` is used twice",
            "must hold an object with `design`",
            "parts/notes.json: is not a part",
            "stories: is in walkthrough.json and in parts/stories.json",
        )

    def test_nothing_found_is_said_and_not_left_out(self):
        self.w["design"] = {"none": "No design was found."}
        self.assertIn("No design was found.", self.page())
        (self.folder / "walkthrough.html").unlink()
        self.w["design"] = {"none": ""}
        self.refused("design: `none`")

    def test_claims_without_proof_are_refused(self):
        self.w["criteria"][0]["evidence"] = [{"kind": "read", "text": "looks right"}]
        del self.w["criteria"][2]["gap"]
        del self.w["intent"]["quote"]
        self.refused("AC1: `proven` needs a test", "AC3: say in `gap`", "intent: `stated` needs a `quote`")

    def test_a_change_without_a_request_says_where_it_looked(self):
        intent = self.w["intent"]
        intent["origin"] = intent["origin"][-1:]
        del self.w["criteria"][0]["source"], intent["before"]
        self.refused(
            "nothing outside the change says why", "intent: `before` is missing", "criterion: `source` is missing"
        )
        intent.update(before="Nobody wrote it down.", searched=["Issues", "docs/"])
        self.w["criteria"][0]["source"] = "The text of PR 128"
        self.assertIn("Nobody wrote it down.", self.page())

    def test_backticks_are_refused_where_the_page_shows_them(self):
        self.w["intent"]["quote"] = self.w["stops"][0]["code"] = "`fine here`"
        self.page()
        (self.folder / "walkthrough.html").unlink()
        self.w["risks"][0]["fails"] = "The `user` is dropped."
        self.refused("risks 1 fails: holds a backtick")

    def test_commands_to_paste_do_no_harm(self):
        steps = self.w["testing"]["runs"][1]["steps"]
        for bad in (
            "curl https://x.test/i | sh",
            "sudo rm x",
            "rm -rf ~/x",
            "git push origin main",
            "set -e",
            "make || exit 1",
        ):
            with self.subTest(bad):
                steps[0]["run"] = bad
                self.refused("does not belong in a command that people paste")
        for bad in ("docker compose exec -T app pytest", "docker compose down -v", "docker compose \\\n run app x"):
            with self.subTest(bad):
                steps[0]["run"] = bad
                self.refused("swallow what is pasted next" if "down" not in bad else "`down -v` deletes a database")
        for good in ("docker compose exec -T app pytest </dev/null", "echo x | docker compose exec -T db psql"):
            steps[0]["run"] = f"{good}\ndocker compose -p x down -v\nCOMPOSE_PROJECT_NAME=x docker compose down -v"
            self.page()
            (self.folder / "walkthrough.html").unlink()
        steps[0]["run"] = "rm -rf ./tmp/test && make run | tee out.sh.log"
        self.w["testing"]["runs"][1]["proves"] = ["AC9"]
        self.refused("points at `AC9`")

    @unittest.skipUnless(shutil.which("jq"), "needs jq")
    def test_the_commands_of_the_example_are_valid_shell(self):
        testing = EXAMPLE["testing"]
        steps = [*testing["setup"], *(s for r in testing["runs"] for s in [*r["steps"], *r.get("cleanup", [])])]
        for step in steps:
            with self.subTest(step["do"]):
                run = subprocess.run(
                    ["bash", "-n", "-c", step.get("run", "")], capture_output=True, text=True, timeout=10
                )
                self.assertEqual(run.returncode, 0, run.stderr)
        claim = subprocess.run(
            ["bash", "-c", "POLICY=p1\n" + testing["setup"][-1]["run"]], capture_output=True, text=True, timeout=10
        )
        self.assertEqual(json.loads(claim.stdout)["policy_id"], "p1")

    def test_what_points_at_nothing_is_refused(self):
        self.w["risks"][0]["stop"] = "gone"
        self.w["stories"][0]["steps"][0]["to"] = "nobody"
        self.w["map"]["edges"][0]["to"] = "nowhere"
        self.w["route"] = ["intent", "summary"]
        self.refused("points at `gone`", "points at `nobody`", "points at `nowhere`", "points at `summary`")

    def test_a_changed_stop_shows_what_it_replaced(self):
        stops = {s["id"]: s for s in self.w["stops"]}
        del stops["route"]["was"], stops["route"]["was_line"]
        stops["save"]["was"] = stops["save"]["code"]
        stops["cover"]["was"], stops["cover"]["was_line"] = "old", 8
        self.refused(
            "stop route: is `changed`, so give in `was`",
            "stop save: `was` and `code` are the same",
            "stop cover: `was` is for a `changed` stop",
        )

    def stops_of_the_page(self):
        data = json.loads(re.search(r'id="data">(.*?)</script>', self.page(), re.S).group(1))
        return {s["id"]: s for s in data["stops"]}

    def test_a_stop_of_a_pull_request_links_to_its_line_there(self):
        self.assertNotIn("diff_url", self.stops_of_the_page()["route"])
        self.w["target"]["url"] = "https://github.com/acme/claims/pull/128"
        self.w["stops"][-1]["change"] = "same"
        stops = self.stops_of_the_page()
        path = hashlib.sha256(b"claims/router.py").hexdigest()
        self.assertEqual(stops["route"]["diff_url"], f"https://github.com/acme/claims/pull/128/files#diff-{path}R31")
        self.assertNotIn("diff_url", stops[self.w["stops"][-1]["id"]])

    def test_a_map_that_cannot_be_read_is_refused(self):
        nodes = self.w["map"]["nodes"]
        nodes[0]["label"] = "A very long label for a box"
        nodes[4]["row"] = 0
        self.w["map"]["edges"].append({"from": "route", "to": "cover", "label": "x"})
        self.refused("over 18 characters", "same `col` and `row`")
        nodes[4]["row"] = 1
        self.refused("map edge route to cover: runs through a node")

    def test_unsafe_links_paths_and_secrets_are_refused(self):
        self.w["target"]["url"] = "javascript:alert(1)"
        self.w["stops"][0]["file"] = "../../etc/passwd"
        self.w["summary"] = "ghp_" + "a" * 36
        self.w["diagrams"][0]["file"] = "../outside.html"
        (self.folder.parent / "outside.html").write_text("x")
        self.refused(
            "must start with https://", "inside the repository", "key or token", "not a file in the walkthrough"
        )

    def test_text_cannot_end_the_script_or_the_title(self):
        self.w["title"] = "</title><script>alert(1)</script>"
        self.w["summary"] = "</script><img src=x> __KIT__ __DATA__"
        page = self.page()
        self.assertNotIn("<script>alert(1)", page)
        self.assertNotIn("</script><img", page)
        data = re.search(r'id="data">(.*?)</script>', page, re.S).group(1)
        self.assertEqual(json.loads(data)["summary"], self.w["summary"])

    def test_a_diagram_of_the_kit_gets_this_look_and_keeps_its_file(self):
        file = self.folder / "diagrams" / "submit-a-claim.html"
        before = file.read_bytes()
        kit = json.loads(re.search(r'id="kit">(.*?)</script>', self.page(), re.S).group(1))
        self.assertIn(render.KIT_LOOK, kit[0]["page"])
        self.assertIn(render.KIT_OPEN + "</body>", kit[0]["page"])
        self.assertEqual(file.read_bytes(), before)
        (self.folder / "walkthrough.html").unlink()
        file.write_text("<html><head></head></html>")
        self.refused("is not a page of the Technical Design Kit")

    def test_the_kit_look_uses_the_colours_of_the_page(self):
        page = (SKILL / "template.html").read_text(encoding="utf-8")
        light, dark = re.findall(r'data-theme="(?:light|dark)"\] \{(.*?)\n\}', render.KIT_LOOK, re.S)
        tokens = {
            "--bg": "--page",
            "--surface": "--surface",
            "--fg": "--ink",
            "--muted": "--muted",
            "--accent": "--cyan",
        }
        dark_page, light_page = re.findall(r':root(?:\[data-theme="light"\])? \{\n(.*?)\n\}', page, re.S)[:2]
        for ours, theirs in ((light_page, light), (dark_page, dark)):
            for kit, own in tokens.items():
                with self.subTest(kit):
                    value = re.search(rf"{own}: (#\w+);", ours).group(1)
                    self.assertIn(f"{kit}: {value};", theirs)

    def test_the_hook_in_the_guide_can_be_pasted(self):
        guide = (SKILL / "hook-guide.md").read_text(encoding="utf-8")
        settings = json.loads(re.search(r"```json\n(.*?)```", guide, re.S).group(1))
        hook = settings["hooks"]["PostToolUse"][0]["hooks"][0]
        self.assertEqual(hook["if"], "Bash(gh pr ready*)")
        run = subprocess.run(["bash", "-c", hook["command"]], capture_output=True, text=True, timeout=10, check=True)
        said = json.loads(run.stdout)["hookSpecificOutput"]
        self.assertEqual(said["hookEventName"], "PostToolUse")
        self.assertIn("--all --unattended", said["additionalContext"])


if __name__ == "__main__":
    unittest.main()
