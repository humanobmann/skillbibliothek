"""Only synthetic helper responses. Do not start capture or request permissions."""
import runpy
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

screen = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                            "skills/screenshot/scripts/take_screenshot.py"))
process = screen["subprocess"]


class CapturePrivacy(unittest.TestCase):
    def test_window_timeout_stops_before_capture(self):
        opts = SimpleNamespace(region=None, window_id=None, active_window=True)
        paths = {name: str(Path(__file__).resolve().parents[2] / name) for name in ("import", "xdotool")}
        with patch("shutil.which", side_effect=paths.get), patch("subprocess.run") as capture, \
                patch("subprocess.check_output", side_effect=process.TimeoutExpired(["private"], 10)) as lookup:
            with self.assertRaisesRegex(SystemExit, "lookup failed"):
                screen["capture_linux"](opts, Path("private"))
            capture.assert_not_called()
            self.assertEqual(lookup.call_args.kwargs["timeout"], 10)

    def test_default_location_timeout_uses_desktop(self):
        with patch("subprocess.run", side_effect=process.TimeoutExpired(["private"], 10)):
            self.assertEqual(screen["mac_default_dir"](), Path.home() / "Desktop")

    def test_invalid_capture_inputs_never_start_a_process(self):
        target = Path.cwd() / "synthetic.png"
        with patch("subprocess.run") as run:
            for opts in (dict(window=-1), dict(window="bad"), dict(display=0),
                         dict(fmt="unknown"), dict(region=(1, 2, 0, 3))):
                with self.subTest(opts=opts), self.assertRaises(SystemExit):
                    screen["run"]("screencapture", target, **opts)
            with self.assertRaises(SystemExit):
                screen["run"]("unknown", target)
            with self.assertRaises(SystemExit):
                screen["run"]("scrot", Path("relative.png"))
            run.assert_not_called()

    def test_linux_modes_preserve_literal_arguments(self):
        target = Path.cwd() / "capture space.png"
        binaries = {name: str(Path.cwd().parent / name) for name in
                    ("scrot", "gnome-screenshot", "import")}
        with patch("shutil.which", side_effect=binaries.get), patch("subprocess.run") as call:
            for tool, opts, flags in (
                ("scrot", dict(region=(-10, 0, 5, 6)), ["-a", "-10,0,5,6"]),
                ("gnome-screenshot", dict(active=True), ["-w", "-f"]),
                ("import", dict(window=12), ["-window", "12"]),
                ("import", dict(region=(1, 2, 5, 6)), ["-window", "root", "-crop", "5x6+1+2"]),
            ):
                screen["run"](tool, target, **opts)
                self.assertEqual(call.call_args.args[0], [binaries[tool], *flags, str(target)])

    def test_only_boolean_true_grants_access(self):
        for value in (False, None, "false", 1, "true", {}, [True], True):
            with self.subTest(value=value), patch.dict(
                screen["macos_screen_capture_granted"].__globals__,
                swift_json=lambda *_: {"screenCapture": value}
            ):
                self.assertIs(screen["macos_screen_capture_granted"](), value is True)

    def test_reject_broken_helper_data_without_echo(self):
        for text in ("private-title", '["private-title"]',
                     '{"screenCapture":false,"screenCapture":true}'):
            with self.subTest(text=text), patch("subprocess.run") as run:
                run.return_value.stdout = text
                with self.assertRaises(SystemExit) as caught:
                    screen["swift_json"](screen["MAC_PERM_SCRIPT"])
                self.assertNotIn("private-title", str(caught.exception))

    def test_failed_calls_hide_paths_and_helper_data(self):
        for error in (process.CalledProcessError(1, ["private"], stderr="private"),
                      process.TimeoutExpired(["private"], 60)):
            for name, arg in (("run", ("screencapture", Path.cwd() / "private.png")), ("swift_json", (screen["MAC_WINDOW_SCRIPT"],))):
                with self.subTest(name=name, error=type(error)), patch("subprocess.run", side_effect=error):
                    with self.assertRaises(SystemExit) as caught:
                        screen[name](*arg)
                    self.assertNotIn("private", str(caught.exception))

    def test_interactive_selection_preserves_user_timing(self):
        with patch("subprocess.run") as run:
            screen["run"]("screencapture", Path.cwd() / "out.png", interactive=True)
            self.assertIsNone(run.call_args.kwargs.get("timeout"))
            screen["run"]("screencapture", Path.cwd() / "out.png")
            self.assertGreater(run.call_args.kwargs["timeout"], 0)
            self.assertEqual(run.call_args.kwargs["stderr"], process.DEVNULL)
