"""Synthetic executable selection tests. No PDF or language tools are started."""

import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SKILLS = Path(__file__).resolve().parents[1] / "skills"
with patch.object(sys, "path", sys.path.copy()):
    doctor = runpy.run_path(str(SKILLS / "humanizer-de/scripts/doctor.py"))
    spell = runpy.run_path(str(SKILLS / "humanizer-de/scripts/spell_lint.py"))
    pdf = runpy.run_path(str(SKILLS / "danke-fuer-nichts-publishing-audit/scripts/audit_pdf_package.py"))


def result(output="", code=0):
    return subprocess.CompletedProcess([], code, output, "")


class LocalExecutables(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.file = self.root / "-sample.pdf"
        self.file.touch()
        self.tool = self.root / "tool.exe"
        self.tool.touch()
        for target in ("shutil.which", "subprocess.run"):
            mock = patch(target)
            self.addCleanup(mock.stop)
            setattr(self, target.split(".")[1], mock.start())
        self.which.return_value = str(self.tool)

    def test_pdf_errors_stop_at_first_failure(self):
        for failure in (result(code=1), OSError(), subprocess.TimeoutExpired("pdf", 1)):
            with self.subTest(failure=failure):
                self.run.reset_mock()
                self.run.side_effect = [result("Pages: 2"), failure]
                self.assertEqual(pdf["inspect"](self.file, None, None)["status"], "STOP")
                self.assertEqual(self.run.call_count, 2)

    def test_pdf_raster_is_still_check(self):
        self.run.side_effect = [result("Pages: 35"), result(), result(), result()]
        report = pdf["inspect"](self.file, None, None)
        self.assertEqual(report["status"], "CHECK")
        for call in self.run.call_args_list:
            self.assertEqual(call.args[0][0], str(self.tool))
            self.assertIn(str(self.file), call.args[0])
            self.assertGreater(call.kwargs["timeout"], 0)
        self.assertIn("25", self.run.call_args_list[1].args[0])

    def test_pdf_bad_page_count_stops(self):
        for info in ("", "Pages: 0", "Pages: ?"):
            self.run.reset_mock()
            self.run.return_value = result(info)
            self.assertEqual(pdf["inspect"](self.file, None, None)["status"], "STOP")
            self.run.assert_called_once()

    def test_pdf_text_and_fonts_ready(self):
        self.run.side_effect = [result("Pages: 1"), result("Text"), result("Font"), result()]
        self.assertEqual(pdf["inspect"](self.file, 1, None)["status"], "READY")

    def test_local_venv_requires_explicit_invocation(self):
        local = self.root / ".venv/bin/python"
        local.parent.mkdir(parents=True)
        local.touch()
        self.assertEqual(doctor["select_python"](self.root), Path(sys.executable))
        with patch.object(sys, "executable", str(local)):
            self.assertEqual(doctor["select_python"](self.root), local)

    def test_hunspell_pinned_for_both_inputs(self):
        self.run.side_effect = [result(), result("alt"), result("alt\nneu")]
        report = spell["lint"]("alt", "alt neu")
        self.assertEqual(report["findings"][0]["words"], ["neu"])
        self.which.assert_called_once_with("hunspell")
        self.assertEqual([call.args[0][0] for call in self.run.call_args_list], [str(self.tool)] * 3)

    def test_hunspell_failure_reasons(self):
        for failure, reason in [(result(code=1), "dictionary_missing"),
                                (subprocess.TimeoutExpired("hunspell", 1), "hunspell_timeout")]:
            self.run.side_effect = [failure]
            self.assertEqual(spell["lint"]("", "")["reason"], reason)

    def test_current_directory_tools_never_run(self):
        with patch.object(Path, "cwd", return_value=self.root):
            self.assertIsNone(doctor["checked_tool"](self.tool))
            self.assertEqual(spell["lint"]("", "")["reason"], "hunspell_missing")
            self.assertEqual(pdf["inspect"](self.file, None, None)["status"], "STOP")
        self.run.assert_not_called()

    def test_reject_relative_batch_and_checkout_binaries(self):
        batch = self.root / "tool.cmd"
        batch.touch()
        for candidate in ("tool.exe", str(batch), str(Path(__file__).resolve())):
            self.which.return_value = candidate
            self.assertEqual(spell["lint"]("", "")["reason"], "hunspell_missing")
            self.assertEqual(doctor["hunspell_checks"]()[0]["status"], "missing")
            self.assertEqual(pdf["inspect"](self.file, None, None)["status"], "STOP")
            self.run.assert_not_called()
