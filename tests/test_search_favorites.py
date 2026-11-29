import builtins
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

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

    def test_grouping_puts_favorites_first_within_own_character(self):
        fav = self.make_mod("Fav", "Vivian", "fav")
        plain = self.make_mod("Plain", "Vivian", "plain")
        other = self.make_mod("Other", "未分类/其他", "other")
        groups = gui.grouped_mods([other, plain, fav], {"fav"}, "")
        self.assertEqual([c for c, _ in groups], ["Vivian", "未分类/其他"])
        self.assertEqual(groups[0][1], [fav, plain])
        self.assertEqual(groups[1][1], [other])

    def test_grouping_filters_before_grouping_and_keeps_favorite_in_role(self):
        fav = self.make_mod("Fav", "Vivian", "fav")
        plain = self.make_mod("Plain", "Vivian", "plain")
        groups = gui.grouped_mods([fav, plain], {"fav"}, "fav")
        self.assertEqual(groups, [("Vivian", [fav])])

    def test_grouping_pins_favorites_per_character_without_cross_grouping(self):
        fav_a = self.make_mod("FavA", "Vivian", "fav_a")
        plain_a = self.make_mod("PlainA", "Vivian", "plain_a")
        fav_b = self.make_mod("FavB", "Sigrid", "fav_b")
        plain_b = self.make_mod("PlainB", "Sigrid", "plain_b")
        groups = gui.grouped_mods([plain_a, fav_b, plain_b, fav_a], {"fav_a", "fav_b"}, "")
        self.assertEqual(groups, [("Sigrid", [fav_b, plain_b]), ("Vivian", [fav_a, plain_a])])

    def test_grouping_no_match_or_empty_favorites(self):
        mods = [self.make_mod("Plain", "Vivian", "plain")]
        self.assertEqual(gui.grouped_mods(mods, set(), ""), [("Vivian", mods)])
        self.assertEqual(gui.grouped_mods(mods, set(), "zzz"), [])


class GuiWiringTest(unittest.TestCase):
    def make_gui(self):
        gui_obj = object.__new__(gui.ModManagerGUI)
        gui_obj.favorites = set()
        gui_obj.selected_mod = None
        gui_obj.mod_row_index = {}
        gui_obj.mod_row_name = {}
        gui_obj.mod_tree = MagicMock()
        gui_obj.mod_tree.yview.return_value = (0.0, 1.0)
        gui_obj.mod_tree.get_children.return_value = []
        gui_obj.mod_tree.identify_row.return_value = ""
        gui_obj.dot_enabled = MagicMock()
        gui_obj.dot_disabled = MagicMock()
        gui_obj.manager = MagicMock()
        gui_obj.status_var = MagicMock()
        gui_obj.search_var = MagicMock()
        gui_obj.search_var.get.return_value = ""
        gui_obj.root = MagicMock()
        gui_obj.context_menu = MagicMock()
        gui_obj._menu_target = None
        gui_obj._update_detail_panel = MagicMock()
        return gui_obj

    def test_set_favorite_success_updates_memory_and_list(self):
        obj = self.make_gui()
        obj._update_listbox = MagicMock()
        with patch.object(gui, "set_mod_favorite") as save:
            obj._set_favorite("foo", True)
        save.assert_called_once_with("foo", True)
        self.assertEqual(obj.favorites, {"foo"})
        obj._update_listbox.assert_called_once_with()
        with patch.object(gui, "set_mod_favorite") as save:
            obj._set_favorite("foo", False)
        self.assertEqual(obj.favorites, set())

    def test_set_favorite_write_failure_keeps_state_and_reports(self):
        obj = self.make_gui()
        obj._update_listbox = MagicMock()
        with patch.object(gui, "set_mod_favorite", side_effect=OSError("read-only")):
            obj._set_favorite("foo", True)
        self.assertEqual(obj.favorites, set())
        obj._update_listbox.assert_not_called()
        obj.status_var.set.assert_called_once_with("收藏保存失败: read-only")

    def test_right_click_mod_shows_toggle_menu(self):
        obj = self.make_gui()
        obj.mod_tree.identify_row.return_value = "DISABLED_foo"
        obj.mod_row_name["DISABLED_foo"] = "DISABLED_foo"
        mod = SimpleNamespace(base_name="foo")
        obj.manager.get_mod.return_value = mod
        obj._select_mod_by_name = MagicMock()
        event = SimpleNamespace(y=40, x_root=100, y_root=200)
        obj._on_right_click(event)
        obj._select_mod_by_name.assert_called_once_with("DISABLED_foo")
        obj.context_menu.entryconfigure.assert_called_once_with(0, label="★ 收藏")
        obj.context_menu.tk_popup.assert_called_once_with(100, 200, 0)
        self.assertEqual(obj._menu_target, "foo")

    def test_right_click_header_opens_nothing(self):
        obj = self.make_gui()
        obj.mod_tree.identify_row.return_value = ""
        obj._on_right_click(SimpleNamespace(y=5, x_root=1, y_root=2))
        obj.context_menu.entryconfigure.assert_not_called()
        obj.context_menu.tk_popup.assert_not_called()

    def test_right_click_group_header_opens_nothing(self):
        obj = self.make_gui()
        obj.mod_tree.identify_row.return_value = "group:Vivian"
        obj._on_right_click(SimpleNamespace(y=5, x_root=1, y_root=2))
        obj.context_menu.entryconfigure.assert_not_called()
        obj.context_menu.tk_popup.assert_not_called()

    def test_left_click_group_header_breaks_selection(self):
        obj = self.make_gui()
        obj.mod_tree.identify_row.return_value = "group:Vivian"
        self.assertEqual(obj._on_left_click(SimpleNamespace(y=5)), "break")

    def test_left_click_mod_row_allows_selection(self):
        obj = self.make_gui()
        obj.mod_tree.identify_row.return_value = "DISABLED_foo"
        obj.mod_row_name["DISABLED_foo"] = "DISABLED_foo"
        self.assertIsNone(obj._on_left_click(SimpleNamespace(y=5)))

    def test_select_group_header_clears_selection_without_detail_change(self):
        obj = self.make_gui()
        obj.mod_tree.selection.return_value = ("group:Vivian",)
        obj._on_select(None)
        obj.mod_tree.selection_remove.assert_called_once_with("group:Vivian")
        obj._update_detail_panel.assert_not_called()

    def test_favorite_menu_toggles_already_favorite_mod(self):
        obj = self.make_gui()
        obj.favorites = {"foo"}
        obj.mod_tree.identify_row.return_value = "DISABLED_foo"
        obj.mod_row_name["DISABLED_foo"] = "DISABLED_foo"
        obj.manager.get_mod.return_value = SimpleNamespace(base_name="foo")
        obj._select_mod_by_name = MagicMock()
        obj._update_listbox = MagicMock()
        obj._on_right_click(SimpleNamespace(y=40, x_root=100, y_root=200))
        obj.context_menu.entryconfigure.assert_called_once_with(0, label="★ 取消收藏")
        with patch.object(gui, "set_mod_favorite") as save:
            obj._on_favorite_menu()
        save.assert_called_once_with("foo", False)
        self.assertEqual(obj.favorites, set())

    def test_update_listbox_marks_favorite_with_star_inside_character_group(self):
        obj = self.make_gui()
        obj.favorites = {"fav"}
        obj.search_var.get.return_value = ""
        fav = SimpleNamespace(name="fav", display_name="Alice", character="Vivian",
                              is_enabled=True, base_name="fav")
        plain = SimpleNamespace(name="plain", display_name="Plain", character="Vivian",
                                is_enabled=False, base_name="plain")
        obj.manager.list_mods.return_value = [plain, fav]
        inserts = []
        obj.mod_tree.insert.side_effect = lambda *args, **kwargs: inserts.append(kwargs)
        obj._update_listbox()
        self.assertEqual([i["iid"] for i in inserts], ["group:Vivian", "fav", "plain"])
        self.assertEqual(inserts[0]["text"], "Vivian (2)")
        self.assertEqual(inserts[0]["values"], ("",))
        self.assertEqual(inserts[0]["tags"], ("group",))
        self.assertEqual(inserts[1]["image"], obj.dot_enabled)
        self.assertEqual(inserts[1]["text"], "★ Alice")
        self.assertEqual(inserts[1]["values"], ("Vivian",))
        self.assertEqual(inserts[2]["image"], obj.dot_disabled)
        self.assertEqual(inserts[2]["text"], "Plain")
        self.assertEqual(inserts[2]["values"], ("Vivian",))
        self.assertEqual(obj.mod_row_name["fav"], "fav")
