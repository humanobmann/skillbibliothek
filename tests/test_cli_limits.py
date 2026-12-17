import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CI = runpy.run_path(str(ROOT / "skills/gh-fix-ci/scripts/inspect_pr_checks.py"))
COMMENTS = runpy.run_path(str(ROOT / "skills/gh-address-comments/scripts/fetch_comments.py"))


class CliLimits(unittest.TestCase):
    def invoke(self, script, **options):
        run = CI["run_gh_command_raw"]
        with patch.dict(run.__globals__, cli_path=lambda *_: sys.executable, **options):
            return run(["-I", "-c", script], ROOT)

    def test_limit_is_inclusive(self):
        self.assertEqual(self.invoke("print('abcd', end='')", MAX_OUTPUT=4), (0, b"abcd", ""))

    def test_reject_large_output_on_both_channels(self):
        for stream in ("stdout", "stderr"):
            with self.subTest(stream=stream):
                code, data, error = self.invoke(
                    f"import sys; sys.{stream}.write('private' * 50000)", MAX_OUTPUT=1024)
                self.assertNotEqual(code, 0)
                self.assertEqual(data, b"")
                self.assertNotIn("private", error)
                self.assertIn("limit", error)

    def test_timeout_discards_partial_output(self):
        code, data, error = self.invoke(
            "import time; print('private', flush=True); time.sleep(2)", CLI_TIMEOUT=0.25)
        self.assertNotEqual(code, 0)
        self.assertEqual(data, b"")
        self.assertIn("timeout", error)

    def test_inherited_pipe_is_not_success(self):
        code, data, error = self.invoke(
            "import subprocess,sys;"
            "subprocess.Popen([sys.executable,'-I','-c','import time;time.sleep(2)'])",
            CLI_TIMEOUT=0.4,
        )
        self.assertEqual((code, data, error), (124, b"", "GitHub CLI timeout"))

    def test_log_errors_are_private_and_pending_still_works(self):
        fetch = CI["fetch_run_log"]
        for message in ("private", "private still in progress"):
            with patch.dict(fetch.__globals__, run_gh_command=lambda *a, **k: CI["GhResult"](1, "", message)):
                data, error = fetch("123", ROOT)
                self.assertEqual(data, "")
                self.assertNotIn("private", error)
                self.assertEqual(CI["is_log_pending_message"](error), "still" in message)

    def comments(self, script, stdin=None, **options):
        run = COMMENTS["_run"]
        with patch("shutil.which", return_value=sys.executable), patch.dict(run.__globals__, **options):
            return run(["gh", "-I", "-c", script], stdin)

    def test_comments_timeout_discards_inherited_pipe(self):
        with self.assertRaisesRegex(RuntimeError, "timeout"):
            self.comments(
                "import subprocess,sys;"
                "subprocess.Popen([sys.executable,'-I','-c','import time;time.sleep(2)'])",
                CLI_TIMEOUT=0.4,
            )

    def test_comments_bounded_and_stdin_preserved(self):
        self.assertEqual(self.comments("import sys; sys.stdout.write(sys.stdin.read())",
                                       "test", MAX_OUTPUT=4), "test")
        with self.assertRaisesRegex(RuntimeError, "limit"):
            self.comments("print('private' * 20000)", MAX_OUTPUT=1000)
        with self.assertRaisesRegex(RuntimeError, "exit code 1"):
            self.comments("import sys; sys.exit('private')")
