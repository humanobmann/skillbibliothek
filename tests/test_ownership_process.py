"""Exercise process lifetime without starting Git or inspecting author data."""
import io
import os
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/security-ownership-map/scripts"
BLOCK = "---\naaa\n\nname\na@example.invalid\n2026-01-01T00:00:00Z\nname\na@example.invalid\n2026-01-01T00:00:00Z\npath\n"


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.runner = runpy.run_path(str(SCRIPTS / "run_ownership_map.py"))
        self.builder = runpy.run_path(str(SCRIPTS / "build_ownership_map.py"))

    def run_cli(self, args, networkx=True, failure=None):
        build = Mock(return_value=Path("result"), side_effect=failure)
        main = self.builder["main"]
        with patch.object(sys, "argv", ["run_ownership_map.py", *args]), \
                patch.dict(sys.modules, {"networkx": Mock() if networkx else None}), \
                patch.dict(main.__globals__, {"build_ownership_map": build}), \
                patch("runpy.run_path", return_value=self.builder) as load, \
                patch("subprocess.Popen", side_effect=AssertionError("unexpected child")), \
                patch("sys.stdout", new_callable=io.StringIO), \
                patch("sys.stderr", new_callable=io.StringIO):
            status = self.runner["main"]()
        load.assert_called_once_with(str(SCRIPTS / "build_ownership_map.py"))
        return status, build

    def test_option_shaped_values_are_never_reparsed(self):
        status, build = self.run_cli([
            "--repo=--repo", "--out=--out", "--since=--since", "--until=--until",
            "--cochange-exclude=--no-cochange", "--cochange-exclude=*.lock",
            "--author-exclude-regex=--help", "--author-exclude-regex=x y",
            "--sensitive-config=--graphml",
        ])
        self.assertEqual(status, 0)
        build.assert_called_once()
        args = build.call_args.args[0]
        self.assertEqual((args.repo, args.out, args.since, args.until), ("--repo", "--out", "--since", "--until"))
        self.assertEqual(args.cochange_exclude, ["--no-cochange", "*.lock"])
        self.assertEqual(args.author_exclude_regex, ["--help", "x y"])
        self.assertEqual(args.sensitive_config, "--graphml")
        self.assertFalse(args.no_cochange or args.graphml)

    def test_runner_and_builder_share_default_values_and_types(self):
        status, build = self.run_cli([])
        self.assertEqual(status, 0)
        with patch.object(sys, "argv", ["build_ownership_map.py"]):
            self.assertEqual(vars(build.call_args.args[0]), vars(self.builder["parse_args"]()))
        status, build = self.run_cli([
            "--include-merges", "--no-default-author-excludes", "--no-default-cochange-excludes",
            "--emit-commits", "--graphml", "--no-communities", "--no-cochange",
            "--identity", "committer", "--date-field", "committer", "--cochange-max-files", "12",
            "--cochange-min-count", "7", "--cochange-min-jaccard", "0.2", "--community-top-owners", "4",
            "--bus-factor-threshold", "2", "--stale-days", "18", "--owner-threshold", "0.75",
        ])
        self.assertEqual(status, 0)
        args = build.call_args.args[0]
        self.assertTrue(args.include_merges and args.no_default_author_excludes and args.no_default_cochange_excludes)
        self.assertTrue(args.emit_commits and args.graphml and args.no_cochange)
        self.assertFalse(args.communities)
        self.assertEqual((args.identity, args.date_field), ("committer", "committer"))
        self.assertEqual((args.cochange_max_files, args.cochange_min_count, args.cochange_min_jaccard), (12, 7, 0.2))
        self.assertEqual((args.community_top_owners, args.bus_factor_threshold, args.stale_days, args.owner_threshold),
                         (4, 2, 18, 0.75))

    def test_runner_preserves_exit_codes(self):
        status, build = self.run_cli([], networkx=False)
        self.assertEqual(status, 2)
        build.assert_not_called()
        status, _ = self.run_cli([], failure=RuntimeError("test"))
        self.assertEqual(status, 1)
        for option in ("--unknown", "--identity=x", "--half-life-days=7", "--max-community-files=1", "--min-touches=2"):
            with self.subTest(option=option), self.assertRaises(SystemExit) as caught:
                self.run_cli([option])
            self.assertEqual(caught.exception.code, 2)

    def test_json_metadata_does_not_mutate_graphml_attributes(self):
        graph = {"name": "sample"}
        data = {"graph": graph, "nodes": [], "edges": []}
        communities = [{"id": 0, "size": 2}]
        self.builder["add_community_metadata"](data, communities)
        self.assertEqual(graph, {"name": "sample"})
        self.assertEqual(data["graph"], {"name": "sample", "community_maintainers": communities})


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
