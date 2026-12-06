import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class ScreenshotConfirmSettingsTest(unittest.TestCase):
    def test_default_true_when_settings_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(gui.screenshot_confirm_enabled(Path(d) / "settings.json"))

    def test_false_when_saved_false(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"show_screenshot_confirm": False}), encoding="utf-8")
            self.assertFalse(gui.screenshot_confirm_enabled(path))

    def test_true_when_key_missing_or_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            for value in ({"always_on_top": True}, {"show_screenshot_confirm": "false"},
                          {"show_screenshot_confirm": 0}):
                path.write_text(json.dumps(value), encoding="utf-8")
                self.assertTrue(gui.screenshot_confirm_enabled(path))
            path.write_text("{not json", encoding="utf-8")
            self.assertTrue(gui.screenshot_confirm_enabled(path))
            path.unlink()
            path.mkdir()
            self.assertTrue(gui.screenshot_confirm_enabled(path))

    def test_true_when_path_resolution_fails(self):
        with patch.object(gui, "settings_path", side_effect=OSError("no env")):
            self.assertTrue(gui.screenshot_confirm_enabled())

    def test_set_false_round_trips_and_preserves_other_keys(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "nested" / "settings.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"show_startup_reminder": False}), encoding="utf-8")
            gui.set_screenshot_confirm_enabled(False, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")),
                             {"show_startup_reminder": False, "show_screenshot_confirm": False})
            self.assertFalse(gui.screenshot_confirm_enabled(path))
            gui.set_screenshot_confirm_enabled(True, path)
            self.assertTrue(gui.screenshot_confirm_enabled(path))


class ScreenshotConfirmDialogTest(unittest.TestCase):
    def _ok_button(self):
        buttons = []
        for call in gui.ttk.Button.call_args_list:
            if call.kwargs.get("command") is not None:
                buttons.append(call)
        return buttons[0].kwargs["command"]

    def test_noop_when_disabled(self):
        with patch.object(gui, "screenshot_confirm_enabled", return_value=False), \
             patch.object(gui.tk, "Toplevel") as toplevel:
            self.assertTrue(gui.confirm_screenshot(object(), "msg"))
        toplevel.assert_not_called()

    def test_checked_ok_persists_false_and_returns_true(self):
        root = object()
        dialog = MagicMock()
        check_var = MagicMock()
        check_var.get.return_value = True
        dialog.wait_window.side_effect = lambda *_: self._ok_button()()
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar", return_value=check_var), \
             patch.object(gui.ttk, "Frame"), \
             patch.object(gui.ttk, "Button") as button, \
             patch.object(gui, "screenshot_confirm_enabled", return_value=True), \
             patch.object(gui, "set_screenshot_confirm_enabled") as save:
            result = gui.confirm_screenshot(root, "msg")
        self.assertTrue(result)
        save.assert_called_once_with(False)
        dialog.destroy.assert_called_once_with()
        dialog.transient.assert_called_once_with(root)
        dialog.grab_set.assert_called_once_with()
        dialog.wait_window.assert_called_once_with(dialog)

    def test_unchecked_ok_returns_true_without_saving(self):
        dialog = MagicMock()
        check_var = MagicMock()
        check_var.get.return_value = False
        dialog.wait_window.side_effect = lambda *_: self._ok_button()()
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar", return_value=check_var), \
             patch.object(gui.ttk, "Frame"), \
             patch.object(gui.ttk, "Button"), \
             patch.object(gui, "screenshot_confirm_enabled", return_value=True), \
             patch.object(gui, "set_screenshot_confirm_enabled") as save:
            result = gui.confirm_screenshot(object(), "msg")
        self.assertTrue(result)
        save.assert_not_called()

    def test_cancel_returns_false(self):
        dialog = MagicMock()
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar"), \
             patch.object(gui.ttk, "Frame"), \
             patch.object(gui.ttk, "Button") as button, \
             patch.object(gui, "screenshot_confirm_enabled", return_value=True):
            result = gui.confirm_screenshot(object(), "msg")
            cancel = button.call_args_list[1].kwargs["command"]
            cancel()
        self.assertFalse(result)
        dialog.destroy.assert_called_once_with()

    def test_dialog_centers_on_screen(self):
        dialog = MagicMock()
        dialog.winfo_reqwidth.return_value = 400
        dialog.winfo_reqheight.return_value = 200
        dialog.winfo_screenwidth.return_value = 1920
        dialog.winfo_screenheight.return_value = 1080
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar"), \
             patch.object(gui.ttk, "Frame"), \
             patch.object(gui.ttk, "Button"), \
             patch.object(gui, "screenshot_confirm_enabled", return_value=True):
            gui.confirm_screenshot(object(), "msg")
        dialog.geometry.assert_called_once_with("+760+440")


if __name__ == "__main__":
    unittest.main()
