"""Tests of rlk-capture-lessons's hook and worker with fake `gh` and `claude` programs: nothing is posted."""

import json
import os
import re
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "rlk-capture-lessons"
GH = """#!/usr/bin/env bash
case "$*" in
  "pr view --json number --jq .number") echo 77 ;;
  "pr view 5 "*) printf 'OPEN\\tmain\\tfeature\\n' ;;
  "pr view 6 "*) printf 'MERGED\\tmain\\tlessons/pr-1\\n' ;;
  "pr view "*) printf 'MERGED\\tmain\\tfeature\\n' ;;
  "pr list "*) echo 3 ;;
  *) exit 1 ;;
esac
"""
CLAUDE = """#!/usr/bin/env bash
{ echo "MODE=$CAPTURE_LESSONS"; echo "PWD=$PWD"; printf '%s\\n' "$@"; } > "$RECORD"
"""


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.test", *args], cwd=cwd, check=True)


class Hook(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        (self.tmp / "bin").mkdir()
        for name, text in (("gh", GH), ("claude", CLAUDE)):
            (self.tmp / "bin" / name).write_text(text)
            (self.tmp / "bin" / name).chmod(0o755)
        self.record = self.tmp / "record"
        self.env = {
            **os.environ,
            "PATH": f"{self.tmp / 'bin'}{os.pathsep}{os.environ['PATH']}",
            "RECORD": str(self.record),
            "TMPDIR": str(self.tmp),
        }
        for key in list(self.env):
            if key.startswith("CAPTURE_LESSONS"):
                del self.env[key]

    def project(self):
        """A project with the skill committed on main, and a remote to fetch from."""
        origin, repo = self.tmp / "origin.git", self.tmp / "project"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(origin))
        git(self.tmp, "init", "-q", "-b", "main", str(repo))
        target = repo / ".claude" / "skills" / "rlk-capture-lessons"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text((SKILL / "SKILL.md").read_text(encoding="utf-8"), encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "first")
        git(repo, "remote", "add", "origin", str(origin))
        git(repo, "push", "-q", "origin", "main")
        return repo

    def hook(self, command, cwd=None, **env):
        run = subprocess.run(
            ["bash", str(SKILL / "hook.sh")],
            input=json.dumps({"tool_input": {"command": command}, "cwd": str(cwd or self.tmp)}),
            env={**self.env, **env},
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)["hookSpecificOutput"]["additionalContext"] if run.stdout else ""

    def worker(self, *args, cwd=None, **env):
        return subprocess.run(
            ["bash", str(SKILL / "worker.sh"), *args],
            cwd=cwd or self.tmp,
            env={**self.env, **env},
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_nothing_runs_before_setup(self):
        for mode in ({}, {"CAPTURE_LESSONS": ""}, {"CAPTURE_LESSONS": "typo"}):
            said = self.hook("gh pr merge 12", **mode)
            self.assertIn("not set up yet. Do not run it", said)
            self.assertIn("/rlk-capture-lessons setup", said)
        self.assertFalse(self.record.exists())
        self.assertEqual(self.hook("gh pr view 12"), "")

    def test_ask_passes_the_choice_and_off_is_silent(self):
        for choice, passed in (("chat", "chat"), ("pr", "pr"), ("", "comment"), ("x; rm", "comment")):
            said = self.hook("gh pr merge 12 --squash", CAPTURE_LESSONS="ask", CAPTURE_LESSONS_RULES=choice)
            self.assertIn("Start one background sub-agent", said)
            self.assertIn(f"--rules {passed}.", said)
        self.assertEqual(self.hook("gh pr merge 12", CAPTURE_LESSONS="off"), "")

    def test_it_starts_on_a_merge_a_ready_label_and_an_lgtm(self):
        for event, command in (
            ("merge", "cd x && gh pr merge 12"),
            ("ready", 'gh pr edit 12 --add-label "ready-to-merge"'),
            ("lgtm", "gh pr review 12 --approve"),
            ("lgtm", "gh pr review 12 -a"),
            ("lgtm", 'gh pr comment 12 --body "LGTM, nice & small"'),
        ):
            with self.subTest(command):
                self.assertIn(f"({event})", self.hook(command, CAPTURE_LESSONS="ask"))
                self.assertIn(f"({event})", self.hook(command, CAPTURE_LESSONS="ask", CAPTURE_LESSONS_ON=event))
                self.assertEqual(self.hook(command, CAPTURE_LESSONS="ask", CAPTURE_LESSONS_ON="other"), "")
        self.assertIn(
            "(ready)", self.hook("gh pr edit 1 --add-label ship", CAPTURE_LESSONS="ask", CAPTURE_LESSONS_LABEL="ship")
        )

    def test_it_stays_silent_on_other_commands(self):
        for command in (
            "gh pr view 12",
            "gh pr merge --help",
            "gh pr edit 12 --add-label bug",
            'gh pr comment 12 --body "please fix"',
            'gh pr create --title x --body "first\ngh pr merge 12\nLGTM; gh pr merge 12"',
            "git commit -m 'gh pr merge 12'",
        ):
            with self.subTest(command):
                self.assertEqual(self.hook(command, CAPTURE_LESSONS="ask"), "")

    def test_force_starts_the_worker_on_the_right_pull_request(self):
        repo = self.project()
        self.assertIn("running on PR 12 ", self.hook("gh pr merge 12 --squash", repo, CAPTURE_LESSONS="force"))
        for _ in range(100):
            if self.record.exists() and self.record.read_text().count("\n") > 5:
                break
            time.sleep(0.1)
        self.assertIn("/rlk-capture-lessons 12 --here", self.record.read_text())
        link = "gh pr merge https://github.com/a/b/pull/34"
        self.assertIn("running on PR 34 ", self.hook(link, CAPTURE_LESSONS="force"))
        self.assertIn("running on PR 77 ", self.hook("gh pr merge --squash", CAPTURE_LESSONS="force"))
        numbers = 'gh pr comment 8 --body "LGTM, see 99"'
        self.assertIn("running on PR 8 ", self.hook(numbers, CAPTURE_LESSONS="force"))
        self.assertIn("did not start", self.hook("gh pr merge 12 -R a/b", CAPTURE_LESSONS="force"))

    def test_the_worker_may_do_little_and_cleans_up(self):
        repo = self.project()
        run = self.worker("12", cwd=repo, CAPTURE_LESSONS_CHECK="npm test")
        self.assertEqual(run.returncode, 0, run.stderr)
        said = self.record.read_text()
        self.assertIn("MODE=off", said)
        self.assertNotIn(f"PWD={repo}\n", said)
        for allowed in (
            "Bash(npm test)",
            "Bash(git push origin lessons/pr-12)",
            "Bash(gh pr comment 12 --body-file *)",
            "Bash(python3 -I .claude/skills/rlk-capture-lessons/chats.py 12)",
        ):
            self.assertIn(allowed + "\n", said)
        self.assertNotIn("merge *", said)
        self.assertNotRegex(said, r"gh api [^)]*\*\)")
        trees = subprocess.run(["git", "worktree", "list"], cwd=repo, capture_output=True, text=True).stdout
        self.assertEqual(trees.count("\n"), 1, trees)
        self.assertEqual(list((repo / ".git").glob("*.lock")), [])

    def test_the_chat_reader_is_allowed_under_its_real_path(self):
        (self.tmp / "real").mkdir()
        (self.tmp / "link").symlink_to(self.tmp / "real")
        run = self.worker("12", cwd=self.project(), TMPDIR=str(self.tmp / "link"))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(f"Bash(python3 -I {self.tmp / 'real'}/", self.record.read_text())

    def test_a_dry_run_cannot_push_or_comment(self):
        run = self.worker("12", "--dry-run", cwd=self.project())
        self.assertEqual(run.returncode, 0, run.stderr)
        for refused in ("git push", "gh pr create", "gh pr comment"):
            self.assertNotIn(refused, self.record.read_text())

    def test_a_rule_goes_in_the_pull_request_only_with_the_link(self):
        repo = self.project()
        for choice in ("pr", "chat", ""):
            self.assertEqual(self.worker("12", cwd=repo, CAPTURE_LESSONS_RULES=choice).returncode, 0)
            self.assertIn("--rules comment", self.record.read_text())
        (repo / "docs" / "agent-rules").mkdir(parents=True)
        (repo / "docs" / "agent-rules" / "README.md").write_text("Rules\n")
        (repo / ".claude" / "rules").mkdir()
        (repo / ".claude" / "rules" / "lessons").symlink_to("../../docs/agent-rules")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "link")
        git(repo, "push", "-q", "origin", "main")
        self.assertEqual(self.worker("12", cwd=repo, CAPTURE_LESSONS_RULES="pr").returncode, 0)
        self.assertIn("--rules pr", self.record.read_text())

    def test_an_open_pull_request_needs_a_reason(self):
        repo = self.project()
        self.assertIn("not merged", self.worker("5", cwd=repo).stdout)
        self.assertFalse(self.record.exists())
        run = self.worker("5", "--open", cwd=repo)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("/rlk-capture-lessons 5 --here", self.record.read_text())

    def test_only_one_run_at_a_time_for_a_pull_request(self):
        repo = self.project()
        lock = repo / ".git" / "rlk-capture-lessons-12.lock"
        lock.write_text(str(os.getpid()))
        self.assertIn("already running", self.worker("12", cwd=repo).stdout)
        self.assertTrue(lock.exists())
        self.assertFalse(self.record.exists())
        gone = subprocess.Popen(["true"])
        gone.wait()
        lock.write_text(str(gone.pid))
        self.assertEqual(self.worker("12", cwd=repo).returncode, 0)
        self.assertTrue(self.record.exists())

    def test_the_worker_stops_when_there_is_nothing_to_do(self):
        self.assertIn("not merged", self.worker("5").stdout)
        self.assertIn("came from this skill", self.worker("6").stdout)
        self.assertEqual(self.worker("12; rm -rf x").returncode, 2)
        self.assertEqual(self.worker("12", "--merge").returncode, 2)
        self.assertFalse(self.record.exists())

    def test_the_hook_in_the_guide_is_valid(self):
        blocks = re.findall(r"```json\n(.*?)```", (SKILL / "hook-guide.md").read_text(encoding="utf-8"), re.S)
        hook = json.loads(blocks[0])["hooks"]["PostToolUse"][0]["hooks"][0]
        self.assertEqual(hook["if"], "Bash(gh pr *)")
        self.assertIn("/.claude/skills/rlk-capture-lessons/hook.sh", hook["command"])


if __name__ == "__main__":
    unittest.main()
