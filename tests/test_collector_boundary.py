"""Use isolated synthetic files only. No app is activated."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "skills"
collector = runpy.run_path(str(ROOT / "deep-research/scripts/collector.py"))
screen = runpy.run_path(str(ROOT / "screenshot/scripts/take_screenshot.py"))


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.work = self.root / "work"
        self.work.mkdir()
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.chdir(self.work))

    def cli(self, *args):
        with patch.object(sys, "argv", ["collector", *args]):
            collector["main"]()

    def test_workspace_must_stay_in_project(self):
        for path in ("../outside", str(self.root / "outside")):
            with self.assertRaises((ValueError, SystemExit)):
                self.cli("list", "--ws", path)
            self.assertFalse((self.root / "outside").exists())

    def test_report_must_stay_in_project(self):
        with self.assertRaises((ValueError, SystemExit)):
            self.cli("report", "--out", "../outside.md")
        self.assertFalse((self.root / "outside.md").exists())

    def test_report_cannot_replace_the_research_plan_or_evidence(self):
        self.cli("init", "--topic", "Topic", "--questions", "A")
        for path in (".research/plan.json", ".research/evidence/EVID-0001.json"):
            with self.assertRaises((ValueError, SystemExit)):
                self.cli("report", "--out", path)

    def test_linked_plan_rejected_before_collection(self):
        ws = collector["get_workspace"]()
        target = self.root / "fixture.json"
        target.write_text("{}", encoding="utf-8")
        os.link(target, Path(ws) / "plan.json")
        with self.assertRaises(ValueError):
            collector["add_evidence"](ws, "x", "Q1", "", "", "")
        self.assertEqual(list((Path(ws) / "evidence").iterdir()), [])

    def test_normal_workspace_preserves_evidence_and_custom_output(self):
        self.cli("init", "--ws", "data", "--topic", "Überblick", "--questions", "A")
        self.cli("add", "--ws", "data", "--topic", "A", "--sub-q", "Q1", "--url",
                 "https://example.invalid", "--raw", "a", "--claim", "b")
        self.cli("report", "--ws", str(self.work / "data"), "--out", "summary.md")
        self.assertIn("EVID-0001", Path("summary.md").read_text(encoding="utf-8"))

    def test_application_label_is_literal_data_outside_the_command(self):
        with patch("subprocess.run") as run:
            run.return_value.returncode = 0
            screen["activate_app"]("Example Editor")
            command = run.call_args.args[0]
            self.assertEqual(command[:2], ["/usr/bin/osascript", "-e"])
            self.assertNotIn("Example Editor", command[2])
            self.assertEqual(command[3:], [])
            self.assertEqual(run.call_args.kwargs["env"], {"CAPTURE_APP_NAME": "Example Editor"})
            self.assertTrue(run.call_args.kwargs["check"])
            self.assertGreater(run.call_args.kwargs["timeout"], 0)

    def test_existing_capture_files_are_preserved(self):
        base = self.work / "capture.png"
        suffix = self.work / "capture-w1.png"
        for path in (base, suffix):
            path.write_bytes(b"fixture")
        with self.assertRaises(SystemExit):
            screen["resolve_output_path"](str(base), "temp", "png", "Linux")
        with self.assertRaises(SystemExit):
            screen["multi_output_paths"](base, ["w1", "w2"])
        self.assertEqual(suffix.read_bytes(), b"fixture")

    def test_invalid_activation_rejected_and_failure_stops_capture(self):
        with patch("subprocess.run") as run:
            for label in ("-e", "bad\nname", "../app", "file:app", " "):
                with self.assertRaises(SystemExit):
                    screen["activate_app"](label)
            run.assert_not_called()
            run.side_effect = screen["subprocess"].CalledProcessError(1, ["osascript"])
            with self.assertRaises(SystemExit):
                screen["activate_app"]("Example Editor")
