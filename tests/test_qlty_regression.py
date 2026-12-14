from pathlib import Path
import ast
import re
import runpy
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request

ROOT = Path(__file__).resolve().parents[1]


class QltyRegression(unittest.TestCase):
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
        self.assertEqual(args[-1], name)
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
