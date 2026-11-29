import builtins
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class SettingsMergeTest(unittest.TestCase):
    def test_favorites_default_empty_when_file_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gui.favorite_mods(Path(d) / "settings.json"), set())

    def test_favorites_default_empty_when_json_bad(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            p.write_text("{bad", encoding="utf-8")
            self.assertEqual(gui.favorite_mods(p), set())

    def test_set_favorite_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            gui.set_mod_favorite("foo", True, p)
            self.assertEqual(gui.favorite_mods(p), {"foo"})
            gui.set_mod_favorite("foo", False, p)
            self.assertEqual(gui.favorite_mods(p), set())

    def test_set_reminder_preserves_favorites(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            gui.set_mod_favorite("foo", True, p)
            gui.set_startup_reminder_enabled(False, p)
            self.assertEqual(gui.favorite_mods(p), {"foo"})
            self.assertFalse(gui.startup_reminder_enabled(p))

    def test_set_favorite_preserves_reminder(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            gui.set_startup_reminder_enabled(False, p)
            gui.set_mod_favorite("bar", True, p)
            self.assertFalse(gui.startup_reminder_enabled(p))
            self.assertEqual(gui.favorite_mods(p), {"bar"})

    def test_non_list_favorites_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            p.write_text(json.dumps({"favorite_mods": "foo"}), encoding="utf-8")
            self.assertEqual(gui.favorite_mods(p), set())

    def test_favorites_default_empty_when_unreadable(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            p.mkdir()
            self.assertEqual(gui.favorite_mods(p), set())

    def test_set_favorite_aborts_when_read_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            original = {"show_startup_reminder": False, "favorite_mods": ["foo"]}
            p.write_text(json.dumps(original), encoding="utf-8")
            real_open = builtins.open

            def fail_on_read(file, mode="r", *args, **kwargs):
                if "r" in mode:
                    raise OSError("locked")
                return real_open(file, mode, *args, **kwargs)

            with patch("builtins.open", side_effect=fail_on_read):
                with self.assertRaises(OSError):
                    gui.set_mod_favorite("x", True, p)
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), original)
