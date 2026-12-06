import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class AlwaysOnTopSettingsTest(unittest.TestCase):
    def test_default_false_when_settings_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(gui.always_on_top_enabled(Path(d) / "settings.json"))

    def test_true_when_saved_true(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"always_on_top": True}), encoding="utf-8")
            self.assertTrue(gui.always_on_top_enabled(path))

    def test_false_when_key_missing_or_non_boolean(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            for value in ({}, {"always_on_top": False}, {"always_on_top": "true"},
                          {"always_on_top": 1}):
                path.write_text(json.dumps(value), encoding="utf-8")
                self.assertFalse(gui.always_on_top_enabled(path))

    def test_false_when_unreadable_or_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text("{not json", encoding="utf-8")
            self.assertFalse(gui.always_on_top_enabled(path))
            path.unlink()
            path.mkdir()
            self.assertFalse(gui.always_on_top_enabled(path))

    def test_false_when_path_resolution_fails(self):
        with patch.object(gui, "settings_path", side_effect=OSError("no env")):
            self.assertFalse(gui.always_on_top_enabled())

    def test_set_round_trips_and_preserves_other_keys(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "nested" / "settings.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({"show_startup_reminder": False}), encoding="utf-8")
            gui.set_always_on_top_enabled(True, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")),
                             {"show_startup_reminder": False, "always_on_top": True})
            self.assertTrue(gui.always_on_top_enabled(path))
            gui.set_always_on_top_enabled(False, path)
            self.assertFalse(gui.always_on_top_enabled(path))


class AlwaysOnTopGuiTest(unittest.TestCase):
    def _gui(self):
        app = object.__new__(gui.ModManagerGUI)
        app.root = MagicMock()
        app.always_on_top_btn = MagicMock()
        return app

    def test_update_applies_topmost_and_button_text(self):
        app = self._gui()
        app.always_on_top = True
        app._update_always_on_top()
        app.root.attributes.assert_called_once_with("-topmost", True)
        app.always_on_top_btn.config.assert_called_once_with(text="📌 取消置顶")

        app.root.reset_mock()
        app.always_on_top_btn.reset_mock()
        app.always_on_top = False
        app._update_always_on_top()
        app.root.attributes.assert_called_once_with("-topmost", False)
        app.always_on_top_btn.config.assert_called_once_with(text="📌 置顶")

    def test_toggle_persists_and_applies(self):
        app = self._gui()
        app.always_on_top = False
        with patch.object(gui, "set_always_on_top_enabled") as save:
            app._toggle_always_on_top()
        save.assert_called_once_with(True)
        self.assertTrue(app.always_on_top)
        app.root.attributes.assert_called_once_with("-topmost", True)

    def test_init_loads_saved_value_and_applies(self):
        def fake_create_widgets(self):
            self.always_on_top_btn = MagicMock()

        root = MagicMock()
        with patch.object(gui, "always_on_top_enabled", return_value=True), \
             patch.object(gui, "favorite_mods", return_value=set()), \
             patch.object(gui.ttk, "Style"), \
             patch.object(gui.ModManagerGUI, "_create_widgets",
                          autospec=True, side_effect=fake_create_widgets), \
             patch.object(gui.ModManagerGUI, "_refresh_list"):
            app = gui.ModManagerGUI(root, MagicMock())
        self.assertTrue(app.always_on_top)
        root.attributes.assert_called_once_with("-topmost", True)


if __name__ == "__main__":
    unittest.main()
