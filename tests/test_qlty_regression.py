from pathlib import Path
import ast
import re
import runpy
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[1]


class QltyRegression(unittest.TestCase):
    def test_comment_cli_rejects_repo_binary_and_redacts_errors(self):
        helper = runpy.run_path(str(ROOT / "skills/gh-address-comments/scripts/fetch_comments.py"))
        run = AsyncMock()
        with patch("shutil.which", return_value=str(ROOT / "gh.exe")), patch.dict(
            helper["_run"].__globals__, _capture=run
        ):
            with self.assertRaises(RuntimeError):
                helper["_run"](["gh", "auth", "status"])
            run.assert_not_called()
        with patch("shutil.which", return_value=str(ROOT.parent / "gh")), patch.dict(
            helper["_run"].__globals__, _capture=run
        ):
            run.return_value.returncode = 1
            run.return_value.stderr = "private fixture"
            with self.assertRaises(RuntimeError) as caught:
                helper["_run"](["gh", "api", "graphql"])
            run.assert_awaited_once()
            self.assertNotIn("private fixture", str(caught.exception))

    def test_ci_never_fetches_foreign_job(self):
        ci = runpy.run_path(str(ROOT / "skills/gh-fix-ci/scripts/inspect_pr_checks.py"))
        check = {"detailsUrl": "https://github.com/team/other/actions/runs/42/job/15"}
        with patch.dict(ci["analyze_check"].__globals__, fetch_repo_slug=lambda _: "team/project"), patch("subprocess.run") as run:
            data = ci["analyze_check"](check, ROOT, 20, 2)
            self.assertEqual(data["status"], "external")
            self.assertIsNone(data["jobId"])
            self.assertTrue(ci["fetch_job_log"]("../invalid", ROOT)[1])
            run.assert_not_called()

    def test_graphql_fields_are_literal(self):
        mod = runpy.run_path(str(ROOT / "skills/gh-address-comments/scripts/fetch_comments.py"))
        with patch.dict(mod["gh_api_graphql"].__globals__, _run_json=lambda args, stdin: args):
            args = mod["gh_api_graphql"]("team", "project", 12, "@fixture")
            for value in ("owner=team", "repo=project", "commentsCursor=@fixture"):
                self.assertEqual(args[args.index(value)-1], "-f")
            with self.assertRaises(ValueError):
                mod["gh_api_graphql"]("team", "project", "@fixture")

    def test_ci_rejects_flags_and_foreign_urls(self):
        ci = runpy.run_path(str(ROOT / "skills/gh-fix-ci/scripts/inspect_pr_checks.py"))
        with patch.dict(ci["resolve_pr"].__globals__, fetch_repo_slug=lambda _: "team/project"):
            for value in ("--help", "https://github.com/team/other/pull/42", "0"):
                self.assertIsNone(ci["resolve_pr"](value, ROOT))
            self.assertEqual(ci["resolve_pr"]("https://github.com/team/project/pull/42", ROOT), "42")
        for value in ("https://example.invalid/team/project/actions/runs/42", "https://github.com/team/project/actions/runs/42x"):
            self.assertIsNone(ci["extract_run_id"](value))
        self.assertEqual(ci["extract_job_id"]("https://github.com/team/project/actions/runs/42/job/15?x=1"), "15")

    def test_screen_data_never_requests_permissions(self):
        screen = runpy.run_path(str(ROOT / "skills/screenshot/scripts/take_screenshot.py"))
        fn = screen["ensure_macos_permissions"]
        with patch.dict(fn.__globals__, macos_screen_capture_granted=lambda: False), patch("subprocess.run") as run:
            with self.assertRaises(SystemExit):
                fn()
            run.assert_not_called()
            with self.assertRaises(SystemExit):
                screen["activate_app"]("-e")
            run.assert_not_called()

    def test_capture_path_is_literal(self):
        screen = runpy.run_path(str(ROOT / "skills/screenshot/scripts/take_screenshot.py"))
        resolve = screen["resolve_output_path"]
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(resolve.__globals__, ensure_parent=lambda _: None):
                self.assertTrue(resolve("-test.png", "temp", "png", "Linux").is_absolute())
                for fmt in ("out/png", "../png", "-help"):
                    with self.assertRaises(SystemExit):
                        resolve(tmp, "temp", fmt, "Linux")
                with self.assertRaises(SystemExit):
                    resolve(str(Path(tmp)/"abc%Y.png"), "temp", "png", "Linux")

    def test_git_log_options(self):
        for name, function in (("build_ownership_map", "run_git_log"), ("community_maintainers", "iter_commits_from_git")):
            mod = runpy.run_path(str(ROOT / f"skills/security-ownership-map/scripts/{name}.py"))
            with patch("shutil.which", return_value=str(ROOT.parent / "git")), patch("subprocess.Popen", side_effect=RuntimeError) as proc:
                with self.assertRaises(RuntimeError):
                    list(mod[function](str(ROOT), "2026-01-01", "now", False))
                args = proc.call_args.args[0]
                self.assertTrue(Path(args[0]).is_absolute())
                for option in ("--no-ext-diff", "--no-textconv", "--since=2026-01-01", "--until=now"):
                    self.assertIn(option, args)

    def test_https_and_redirect_policy(self):
        api = runpy.run_path(str(ROOT / "skills/spoe-parlamentsforensik/scripts/parliament_api.py"))
        origin = "https://www.parlament.gv.at"
        request = Request(origin + "/example")
        handler = api["ParliamentRedirect"]()
        for url in ("http://www.parlament.gv.at/", origin + ".invalid/", origin + "@example.invalid/",
                    origin + ":8443/", "file:///example", origin + "/x\n"):
            with self.assertRaises(ValueError):
                api["check_url"](url)
            with self.assertRaises(ValueError):
                handler.redirect_request(request, None, 302, "", {}, url)
        self.assertEqual(handler.redirect_request(request, None, 302, "", {}, origin + "/ok").full_url,
                         origin + "/ok")

    def test_cli_resolution_rejects_repo_and_relative_paths(self):
        ci = runpy.run_path(str(ROOT / "skills/gh-fix-ci/scripts/inspect_pr_checks.py"))
        for executable in ("./gh", str(ROOT / "gh.exe")):
            with patch.dict(ci["cli_path"].__globals__, which=lambda _: executable):
                with self.assertRaises(FileNotFoundError):
                    ci["cli_path"]("gh", ROOT)

    def test_activation_passes_name_as_data(self):
        screen = runpy.run_path(str(ROOT / "skills/screenshot/scripts/take_screenshot.py"))
        name = 'Example "App"'
        with patch("subprocess.run") as run:
            screen["activate_app"](name)
        args = run.call_args.args[0]
        self.assertEqual(args[0], "/usr/bin/osascript")
        self.assertEqual(args, ["/usr/bin/osascript", "-e",
                                'set targetApp to system attribute "CAPTURE_APP_NAME"\n'
                                'tell application targetApp to activate'])
        self.assertEqual(run.call_args.kwargs["env"], {"CAPTURE_APP_NAME": name})
        self.assertNotIn(name, args[2])

    def test_action_refs_and_credentials(self):
        for workflow in ("build-plugin-bundles.yml", "skill-ci.yml"):
            content = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
            refs = re.findall(r"uses:\s+actions/[\w-]+@(\S+)", content)
            self.assertTrue(refs)
            for ref in refs:
                self.assertRegex(ref, "^[0-9a-f]{40}$")
            self.assertRegex(content, r"actions/checkout@[^\n]+\n\s+with:\s+persist-credentials: false")

    def test_runtime_checks_survive_optimization(self):
        for path in ("gh-address-comments/scripts/fetch_comments.py",
                     "security-ownership-map/scripts/build_ownership_map.py",
                     "security-ownership-map/scripts/community_maintainers.py"):
            code = (ROOT / "skills" / path).read_text(encoding="utf-8")
            self.assertFalse(any(isinstance(n, ast.Assert) for n in ast.walk(ast.parse(code))))
            self.assertRegex(code, r"if (?:pr_meta|proc\.stdout) is None:\s+raise RuntimeError")

    def test_collector_rejects_bad_plan_before_writing(self):
        collector = runpy.run_path(str(ROOT / "skills/deep-research/scripts/collector.py"))
        with tempfile.TemporaryDirectory() as tmp:
            ws = collector["get_workspace"](tmp)
            plan = Path(tmp) / "plan.json"
            plan.write_text("{", encoding="utf-8")
            with self.assertRaises(ValueError):
                collector["add_evidence"](ws, "test", "Q1", "", "", "")
            self.assertEqual(list((Path(tmp) / "evidence").iterdir()), [])
            self.assertEqual(plan.read_text(encoding="utf-8"), "{")
