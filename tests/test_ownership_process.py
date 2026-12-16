"""Exercise process lifetime without starting Git or inspecting author data."""
import io
import os
import runpy
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/security-ownership-map/scripts"
BLOCK = "---\naaa\n\nname\na@example.invalid\n2026-01-01T00:00:00Z\nname\na@example.invalid\n2026-01-01T00:00:00Z\npath\n"


class HistoryTests(unittest.TestCase):
    def test_both_parsers_load_only_the_bundled_git_options(self):
        helper = str((SCRIPTS / "git_history_options.py").resolve())
        for module, name in (("build_ownership_map", "run_git_log"),
                             ("community_maintainers", "iter_commits_from_git")):
            call = runpy.run_path(str(SCRIPTS / (module + ".py")))[name]
            with patch("runpy.run_path", wraps=runpy.run_path) as loaded, \
                    patch("shutil.which", return_value=str(ROOT / "git.exe")), \
                    patch("subprocess.Popen") as start:
                with self.assertRaises(FileNotFoundError):
                    next(call(str(ROOT), None, None, True))
                loaded.assert_called_once_with(helper)
                start.assert_not_called()

    def cases(self):
        for module, name in (("build_ownership_map", "run_git_log"),
                             ("community_maintainers", "iter_commits_from_git")):
            current = runpy.run_path(str(SCRIPTS / (module + ".py")))
            call = current[name]
            self.devnull = current["subprocess"].DEVNULL
            self.expired = current["subprocess"].TimeoutExpired
            child = Mock(stdout=io.StringIO(BLOCK * 2), stderr=io.StringIO("private"))
            child.poll.return_value = None
            with patch("shutil.which", return_value=str(ROOT.parent / "git")), \
                 patch("subprocess.Popen", return_value=child) as start, \
                 patch.object(os, "environ", {**os.environ, "GIT_DIR": "other", "GIT_WORK_TREE": "other"}):
                yield call(str(ROOT), None, None, False), child, start
    def test_cancel_reaps_and_separates_repository(self):
        for history, child, start in self.cases():
            next(history)
            history.close()
            child.terminate.assert_called_once()
            child.wait.assert_called()
            self.assertTrue(child.stdout.closed)
            options = start.call_args.kwargs
            self.assertNotIn("GIT_DIR", options["env"])
            self.assertNotIn("GIT_WORK_TREE", options["env"])
            self.assertEqual(options["env"]["GIT_TERMINAL_PROMPT"], "0")
            self.assertEqual(options["env"]["GIT_NO_LAZY_FETCH"], "1")

    def test_failure_is_redacted_without_stderr_pipe(self):
        for history, child, start in self.cases():
            child.wait.return_value = 1
            child.poll.return_value = 1
            with self.assertRaisesRegex(RuntimeError, "^git log failed$"):
                list(history)
            self.assertTrue(child.stdout.closed)
            self.assertEqual(start.call_args.kwargs["stderr"], self.devnull)

    def test_success_preserves_stream(self):
        for history, child, _ in self.cases():
            child.wait.return_value = 0
            child.poll.return_value = 0
            self.assertEqual(len(list(history)), 2)
            self.assertTrue(child.stdout.closed)
            child.terminate.assert_not_called()

    def test_slow_shutdown_reaps_after_forced_stop(self):
        for history, child, _ in self.cases():
            child.wait.side_effect = [self.expired("git", 3), 1]
            next(history)
            history.close()
            child.kill.assert_called_once()
            self.assertEqual(child.wait.call_count, 2)
