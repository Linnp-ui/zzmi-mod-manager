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


class SearchGroupingTest(unittest.TestCase):
    def make_mod(self, name, character="Role", base_name=None):
        return SimpleNamespace(
            display_name=name,
            character=character,
            base_name=base_name if base_name is not None else name,
        )

    def test_mod_base_name_strips_disabled_prefix(self):
        self.assertEqual(gui.mod_base_name("DISABLED_foo"), "foo")
        self.assertEqual(gui.mod_base_name("foo"), "foo")

    def test_mod_base_name_from_folder_name(self):
        mod = gui.Mod(Path("DISABLED_foo"))
        self.assertEqual(mod.base_name, "foo")

    def test_matches_query_is_case_insensitive_on_name_and_character(self):
        mod = self.make_mod("Alice Outfit", "Vivian")
        self.assertTrue(gui.mod_matches_query(mod, "alice"))
        self.assertTrue(gui.mod_matches_query(mod, "VIVIAN"))
        self.assertTrue(gui.mod_matches_query(mod, "  Alice  "))
        self.assertTrue(gui.mod_matches_query(mod, ""))
        self.assertFalse(gui.mod_matches_query(mod, "nope"))

    def test_matches_query_tolerates_missing_character(self):
        mod = SimpleNamespace(display_name="Foo", character=None, base_name="foo")
        self.assertFalse(gui.mod_matches_query(mod, "vivian"))
        self.assertEqual(gui.grouped_mods([mod], set(), "vivian"), [])

    def test_grouping_puts_favorites_first_without_duplicates(self):
        fav = self.make_mod("Fav", "Vivian", "fav")
        same_role = self.make_mod("Plain", "Vivian", "plain")
        other = self.make_mod("Other", "未分类/其他", "other")
        groups = gui.grouped_mods([other, same_role, fav], {"fav"}, "")
        self.assertEqual([c for c, _ in groups], ["★ 收藏", "Vivian", "未分类/其他"])
        self.assertEqual(groups[0][1], [fav])
        self.assertEqual(groups[1][1], [same_role])
        self.assertEqual(groups[2][1], [other])

    def test_grouping_filters_before_grouping(self):
        fav = self.make_mod("Fav", "Vivian", "fav")
        plain = self.make_mod("Plain", "Vivian", "plain")
        groups = gui.grouped_mods([fav, plain], {"fav"}, "fav")
        self.assertEqual(groups, [("★ 收藏", [fav])])

    def test_grouping_no_match_or_empty_favorites(self):
        mods = [self.make_mod("Plain", "Vivian", "plain")]
        self.assertEqual(gui.grouped_mods(mods, set(), ""), [("Vivian", mods)])
        self.assertEqual(gui.grouped_mods(mods, set(), "zzz"), [])
