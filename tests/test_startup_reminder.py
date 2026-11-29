import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
