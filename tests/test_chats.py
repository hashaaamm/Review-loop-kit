"""Tests of chats.py on made-up chats and a fake `gh`: no real chat is read."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "rlk-capture-lessons" / "chats.py"
GH = """#!/usr/bin/env bash
[ "$1 $2 $3" = "pr view 12" ] || { echo "no such PR" >&2; exit 1; }
echo '{"headRefName": "feature", "baseRefName": "main"}'
"""
FAKE_TOKEN = "ghp_" + "a" * 36


class Chats(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.repo = self.tmp / "my.project"
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        (self.tmp / "bin").mkdir()
        (self.tmp / "bin" / "gh").write_text(GH)
        (self.tmp / "bin" / "gh").chmod(0o755)

    def row(self, kind, content, branch="feature", **more):
        return {
            "type": kind,
            "message": {"content": content},
            "gitBranch": branch,
            "cwd": str(self.repo),
            "timestamp": "2026-03-01T08:00:00Z",
            **more,
        }

    def chat(self, *rows, folder=None):
        name = "".join(c if c.isalnum() else "-" for c in str(folder or self.repo))
        home = self.tmp / "claude" / "projects" / name
        home.mkdir(parents=True, exist_ok=True)
        lines = "".join(json.dumps(r) + "\n" for r in rows)
        (home / f"{len(list(home.iterdir()))}.jsonl").write_text(lines + '{"cut off')

    def run_script(self, *args, **env):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args],
            cwd=self.repo,
            env={
                **os.environ,
                "PATH": f"{self.tmp / 'bin'}{os.pathsep}{os.environ['PATH']}",
                "CLAUDE_CONFIG_DIR": str(self.tmp / "claude"),
                "CAPTURE_LESSONS_CHATS": "",
                **env,
            },
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_it_shows_corrections_and_failures_only(self):
        call = {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "npm test"}}
        result = {"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": "Exit code 1"}
        self.chat(
            self.row("user", "Build the form"),
            self.row("assistant", [{"type": "text", "text": "I wrote a date helper"}, call]),
            self.row("user", [result]),
            self.row("user", [result]),
            self.row("user", [{"type": "text", "text": f"We have one already {FAKE_TOKEN}"}]),
            self.row("user", "from the app", isMeta=True),
            self.row("user", "from a task", origin={"kind": "task-notification"}),
            self.row("user", "from a sub-agent", isSidechain=True),
            self.row("user", "<command-name>/clear</command-name>"),
        )
        run = self.run_script("12")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(
            '"We have one already [secret removed]" (after the agent said: "I wrote a date helper")', run.stdout
        )
        self.assertIn('2x `Bash npm test`: "Exit code 1"', run.stdout)
        for left_out in (FAKE_TOKEN, "from the app", "from a task", "from a sub-agent", "/clear"):
            self.assertNotIn(left_out, run.stdout)

    def test_it_reads_this_branch_and_what_led_up_to_it(self):
        self.chat(
            self.row("user", "older work", branch="other"),
            self.row("user", "the plan", branch="main"),
            self.row("user", "on the branch"),
            self.row("user", "next thing", branch="main"),
        )
        self.chat(self.row("user", "only on main", branch="main"))
        elsewhere = Path(f"{self.repo}-two")
        self.chat(self.row("user", "another project", cwd=str(elsewhere)), folder=elsewhere)
        said = self.run_script("12").stdout
        self.assertIn("the plan", said)
        self.assertIn("on the branch", said)
        for left_out in ("older work", "next thing", "only on main", "another project"):
            self.assertNotIn(left_out, said)

    def test_a_chat_that_goes_from_one_branch_to_the_next(self):
        self.chat(
            self.row("user", "about the other branch", branch="other"),
            self.row("user", "now do the next one", branch="other"),
            self.row("assistant", "making a branch", branch="other"),
            self.row("assistant", "done"),
        )
        said = self.run_script("12").stdout
        self.assertIn("now do the next one", said)
        self.assertNotIn("about the other branch", said)

    def test_a_long_chat_gets_shorter_messages_before_it_is_cut_off(self):
        self.chat(*[self.row("user", f"number {n} " + "word " * 100) for n in range(60)])
        said = self.run_script("12").stdout
        self.assertLess(len(said), 26_000)
        self.assertIn("number 59", said)
        self.assertNotIn("Cut off here", said)
        self.chat(*[self.row("user", f"{n} " + "word " * 100) for n in range(300)])
        said = self.run_script("12").stdout
        self.assertLess(len(said), 26_000)
        self.assertIn("Cut off here", said)

    def test_nothing_to_read(self):
        self.assertIn("No chats", self.run_script("12").stdout)
        self.chat(self.row("user", "private"))
        off = self.run_script("12", CAPTURE_LESSONS_CHATS="off")
        self.assertNotIn("private", off.stdout)
        self.assertEqual(off.returncode, 0)

    def test_a_branch_or_a_period_needs_no_github(self):
        (self.tmp / "bin" / "gh").write_text("#!/bin/sh\nexit 1\n")
        self.chat(
            self.row("user", "in february", timestamp="2026-02-27T08:00:00Z", branch="main"),
            self.row("user", "in march", timestamp="2026-03-31T23:00:00Z"),
        )
        self.assertIn("in march", self.run_script("--branch", "feature").stdout)
        march = self.run_script("--since", "2026-03-01", "--until", "2026-03-31").stdout
        self.assertIn("in march", march)
        self.assertNotIn("in february", march)

    def test_wrong_arguments_and_unknown_pull_requests(self):
        self.assertEqual(self.run_script("12; ls").returncode, 2)
        self.assertEqual(self.run_script().returncode, 2)
        self.assertEqual(self.run_script("12", "--branch", "x").returncode, 2)
        self.assertEqual(self.run_script("--since", "soon").returncode, 2)
        self.assertEqual(self.run_script("13").returncode, 1)


if __name__ == "__main__":
    unittest.main()
