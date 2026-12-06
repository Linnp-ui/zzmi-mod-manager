import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class ForegroundWindowTest(unittest.TestCase):
    def test_non_windows_returns_zero(self):
        with patch.object(gui.sys, "platform", "linux"):
            self.assertEqual(gui.foreground_window_handle(), 0)

    def test_windows_returns_foreground_hwnd(self):
        with patch.object(gui.sys, "platform", "win32"), \
             patch.object(gui.ctypes, "windll", create=True) as windll:
            windll.user32.GetForegroundWindow.return_value = 456
            self.assertEqual(gui.foreground_window_handle(), 456)
            windll.user32.GetForegroundWindow.assert_called_once_with()


class ScreenshotPreviewTest(unittest.TestCase):
    def _app(self, mod=None):
        app = object.__new__(gui.ModManagerGUI)
        app.root = MagicMock()
        app.selected_mod = mod
        app._update_detail_panel = MagicMock()
        return app

    def _mod(self, root):
        mod = MagicMock()
        mod.path = Path(root)
        mod.PREVIEW_DIR_NAME = "preview"
        return mod

    def test_confirm_hides_window_and_schedules_capture(self):
        with tempfile.TemporaryDirectory() as d:
            mod = self._mod(d)
            app = self._app(mod)
            with patch.object(gui, "confirm_screenshot", return_value=True) as ask:
                app._on_screenshot_preview()
            ask.assert_called_once()
            app.root.withdraw.assert_called_once_with()
            app.root.after.assert_called_once_with(
                3000, app._save_screenshot, mod, Path(d) / "preview" / "preview.png")

    def test_cancel_does_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            app = self._app(self._mod(d))
            with patch.object(gui, "confirm_screenshot", return_value=False):
                app._on_screenshot_preview()
            app.root.withdraw.assert_not_called()
            app.root.after.assert_not_called()

    def test_no_target_mod_does_nothing(self):
        app = self._app(None)
        with patch.object(gui, "confirm_screenshot") as ask:
            app._on_screenshot_preview()
        ask.assert_not_called()

    def test_existing_preview_warns_about_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            mod = self._mod(d)
            (Path(d) / "preview").mkdir()
            (Path(d) / "preview" / "preview.png").write_bytes(b"old")
            app = self._app(mod)
            with patch.object(gui, "confirm_screenshot", return_value=True) as ask:
                app._on_screenshot_preview()
            self.assertIn("覆盖", ask.call_args.args[1])

    def test_capture_saves_png_and_restores_window(self):
        with tempfile.TemporaryDirectory() as d:
            mod = self._mod(d)
            app = self._app(mod)
            grab = MagicMock()
            target = Path(d) / "preview" / "preview.png"
            with patch.object(gui, "ImageGrab", grab), \
                 patch.object(gui, "foreground_window_handle", return_value=123), \
                 patch.object(gui.messagebox, "showerror") as err:
                app._save_screenshot(mod, target)
            grab.grab.assert_called_once_with(window=123)
            grab.grab.return_value.save.assert_called_once_with(target)
            self.assertTrue(target.parent.is_dir())
            app.root.deiconify.assert_called_once_with()
            err.assert_not_called()
            app._update_detail_panel.assert_called_once_with(mod)

    def test_failure_restores_window_and_reports_error(self):
        with tempfile.TemporaryDirectory() as d:
            mod = self._mod(d)
            app = self._app(mod)
            with patch.object(gui, "ImageGrab", None), \
                 patch.object(gui, "foreground_window_handle", return_value=123), \
                 patch.object(gui.messagebox, "showerror") as err:
                app._save_screenshot(mod, Path(d) / "preview" / "preview.png")
            app.root.deiconify.assert_called_once_with()
            err.assert_called_once()
            self.assertIn("Pillow", err.call_args.args[1])
            app._update_detail_panel.assert_not_called()

    def test_no_foreground_window_reports_error(self):
        with tempfile.TemporaryDirectory() as d:
            mod = self._mod(d)
            app = self._app(mod)
            grab = MagicMock()
            with patch.object(gui, "ImageGrab", grab), \
                 patch.object(gui, "foreground_window_handle", return_value=0), \
                 patch.object(gui.messagebox, "showerror") as err:
                app._save_screenshot(mod, Path(d) / "preview" / "preview.png")
            grab.grab.assert_not_called()
            self.assertIn("活动窗口", err.call_args.args[1])
            app.root.deiconify.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
