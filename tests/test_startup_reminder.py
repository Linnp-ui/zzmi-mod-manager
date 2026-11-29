import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class StartupReminderSettingsTest(unittest.TestCase):
    def test_default_true_when_settings_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(gui.startup_reminder_enabled(Path(d) / "settings.json"))

    def test_false_when_saved_false(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"show_startup_reminder": False}), encoding="utf-8")
            self.assertFalse(gui.startup_reminder_enabled(path))

    def test_true_when_key_missing(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text("{}", encoding="utf-8")
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_true_when_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text("{not json", encoding="utf-8")
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_true_when_json_not_object(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text("[]", encoding="utf-8")
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_true_when_unreadable(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.mkdir()
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_true_when_path_resolution_fails(self):
        with patch.object(gui, "reminder_settings_path", side_effect=OSError("no env")):
            self.assertTrue(gui.startup_reminder_enabled())

    def test_set_false_creates_parent_and_round_trips(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "nested" / "settings.json"
            gui.set_startup_reminder_enabled(False, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"show_startup_reminder": False})
            self.assertFalse(gui.startup_reminder_enabled(path))

    def test_set_true_round_trips(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            gui.set_startup_reminder_enabled(False, path)
            gui.set_startup_reminder_enabled(True, path)
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_settings_path_uses_appdata_or_home_fallback(self):
        with patch.dict("os.environ", {"APPDATA": r"C:\Users\me\AppData\Roaming"}, clear=False):
            self.assertEqual(gui.reminder_settings_path(), Path(r"C:\Users\me\AppData\Roaming") / "ZZMI Mod Manager" / "settings.json")
        with patch.dict("os.environ", {}, clear=True), patch.object(Path, "home", return_value=Path(r"C:\Users\me")):
            self.assertEqual(gui.reminder_settings_path(), Path(r"C:\Users\me") / "AppData" / "Roaming" / "ZZMI Mod Manager" / "settings.json")


class StartupReminderDialogTest(unittest.TestCase):
    def test_noop_when_disabled(self):
        with patch.object(gui, "startup_reminder_enabled", return_value=False), \
             patch.object(gui.tk, "Toplevel") as toplevel:
            gui.show_startup_reminder(object())
        toplevel.assert_not_called()

    def test_checked_ok_persists_false_and_destroys_dialog(self):
        root = object()
        dialog = MagicMock()
        check_var = MagicMock()
        check_var.get.return_value = True
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar", return_value=check_var), \
             patch.object(gui.ttk, "Button") as button, \
             patch.object(gui, "startup_reminder_enabled", return_value=True), \
             patch.object(gui, "set_startup_reminder_enabled") as save:
            gui.show_startup_reminder(root)
            callback = button.call_args.kwargs["command"]
            callback()
        save.assert_called_once_with(False)
        dialog.destroy.assert_called_once_with()
        dialog.transient.assert_called_once_with(root)
        dialog.grab_set.assert_called_once_with()
        dialog.wait_window.assert_called_once_with(dialog)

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
             patch.object(gui.ttk, "Button"), \
             patch.object(gui, "startup_reminder_enabled", return_value=True):
            gui.show_startup_reminder(object())
        dialog.update_idletasks.assert_called_once_with()
        dialog.geometry.assert_called_once_with("+760+440")

    def test_save_failure_still_destroys_dialog_and_propagates(self):
        dialog = MagicMock()
        check_var = MagicMock()
        check_var.get.return_value = True
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar", return_value=check_var), \
             patch.object(gui.ttk, "Button") as button, \
             patch.object(gui, "startup_reminder_enabled", return_value=True), \
             patch.object(gui, "set_startup_reminder_enabled", side_effect=OSError("read-only")):
            gui.show_startup_reminder(object())
            callback = button.call_args.kwargs["command"]
            with self.assertRaises(OSError):
                callback()
        dialog.destroy.assert_called_once_with()

    def test_unchecked_ok_destroys_without_saving(self):
        dialog = MagicMock()
        check_var = MagicMock()
        check_var.get.return_value = False
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar", return_value=check_var), \
             patch.object(gui.ttk, "Button") as button, \
             patch.object(gui, "startup_reminder_enabled", return_value=True), \
             patch.object(gui, "set_startup_reminder_enabled") as save:
            gui.show_startup_reminder(object())
            callback = button.call_args.kwargs["command"]
            callback()
        save.assert_not_called()
        dialog.destroy.assert_called_once_with()

    def test_main_schedules_startup_reminder_before_mainloop(self):
        root = MagicMock()
        manager = MagicMock()
        with patch.object(gui.tk, "Tk", return_value=root), \
             patch.object(gui, "ModManager", return_value=manager), \
             patch.object(gui, "ModManagerGUI", return_value=MagicMock()), \
             patch.object(gui, "show_startup_reminder") as show:
            gui.main()
            root.after.assert_called_once_with(0, gui.show_startup_reminder, root)
        root.mainloop.assert_called_once_with()
        show.assert_not_called()
        names = [call[0] for call in root.method_calls]
        self.assertLess(names.index("after"), names.index("mainloop"))


if __name__ == "__main__":
    unittest.main()
