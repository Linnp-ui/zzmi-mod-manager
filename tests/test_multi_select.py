import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class MultiSelectTest(unittest.TestCase):
    def setUp(self):
        self.mods = [SimpleNamespace(
            name=n, base_name=n, display_name=n, character="Yixuan", is_enabled=True)
            for n in ("a", "b", "c")]
        obj = object.__new__(gui.ModManagerGUI)
        obj.favorites = set()
        obj.selected_mod = None
        obj.mod_row_name = {m.name: m.name for m in self.mods}
        obj.mod_tree = MagicMock()
        obj.mod_tree.selection.return_value = ("a", "b")
        obj.mod_tree.identify_row.return_value = "b"
        obj.manager = MagicMock()
        obj.manager.get_mod.side_effect = (
            lambda name: next((m for m in self.mods if m.name == name), None))
        obj.manager.list_mods.return_value = self.mods
        obj.status_var = MagicMock()
        obj.root = MagicMock()
        obj.context_menu = MagicMock()
        obj.multi_select = False
        obj.multi_select_btn = MagicMock()
        obj._menu_target = None
        obj._menu_mods = []
        obj.info_title_var = MagicMock()
        obj.info_basic_var = MagicMock()
        obj._update_detail_panel = MagicMock()
        obj._refresh_list = MagicMock()
        obj._update_listbox = MagicMock()
        obj._ask_character = MagicMock()
        self.obj = obj

    def test_toggle_multi_select_updates_button_and_state(self):
        self.obj._toggle_multi_select()
        self.assertTrue(self.obj.multi_select)
        self.obj.multi_select_btn.config.assert_called_once_with(text="退出多选")
        self.obj._toggle_multi_select()
        self.assertFalse(self.obj.multi_select)
        self.obj.multi_select_btn.config.assert_called_with(text="多选模式")

    def test_enter_multi_select_clears_selection_and_detail(self):
        self.obj.selected_mod = self.mods[0]
        self.obj._toggle_multi_select()
        self.obj.mod_tree.selection_remove.assert_called_once_with("a", "b")
        self.assertIsNone(self.obj.selected_mod)
        self.obj._update_detail_panel.assert_called_once_with(None)

    def test_exit_multi_select_also_clears_selection(self):
        self.obj.multi_select = True
        self.obj.selected_mod = self.mods[0]
        self.obj._toggle_multi_select()
        self.obj.mod_tree.selection_remove.assert_called_once_with("a", "b")
        self.assertIsNone(self.obj.selected_mod)
        self.obj._update_detail_panel.assert_called_once_with(None)

    def test_left_click_in_multi_mode_accumulates(self):
        self.obj.multi_select = True
        self.obj.mod_tree.identify_row.return_value = "c"
        self.assertEqual(self.obj._on_left_click(SimpleNamespace(y=10, state=0)), "break")
        self.obj.root.after.assert_called_once()
        self.obj.root.after.call_args.args[1]()
        self.obj.mod_tree.selection_add.assert_called_once_with("c")

    def test_left_click_with_ctrl_keeps_native_behavior(self):
        self.obj.multi_select = True
        self.assertIsNone(self.obj._on_left_click(SimpleNamespace(y=10, state=0x0004)))
        self.obj.root.after.assert_not_called()

    def test_selected_mods_collects_all_and_skips_headers(self):
        self.obj.mod_row_name["group:X"] = None
        self.obj.mod_tree.selection.return_value = ("a", "group:X", "b")
        self.assertEqual(self.obj._selected_mods(), self.mods[:2])

    def test_right_click_collects_selection(self):
        self.obj._on_right_click(SimpleNamespace(y=10, x_root=1, y_root=2))
        self.assertEqual(self.obj._menu_mods, self.mods[:2])
        self.assertEqual(self.obj._menu_target, "b")

    def test_multi_selection_shows_count_in_detail(self):
        self.obj._on_select(None)
        self.assertIsNone(self.obj.selected_mod)
        self.obj.info_title_var.set.assert_called_with("已选 2 项")

    def test_batch_classify_applies_to_all_selected(self):
        self.obj._menu_mods = self.mods[:2]
        self.obj._on_classify_menu()
        self.obj._ask_character.assert_called_once()
        self.assertIn("2 个 Mod", self.obj._ask_character.call_args.args[2])
        on_save = self.obj._ask_character.call_args.args[-1]
        with patch.object(gui, "set_character_override") as save:
            on_save("Jane Doe")
        self.assertEqual(save.call_count, 2)
        self.assertEqual([m.character for m in self.mods[:2]], ["Jane Doe", "Jane Doe"])
        self.assertEqual(self.mods[2].character, "Yixuan")
        self.obj._refresh_list.assert_called_once_with()
        self.obj.status_var.set.assert_called_once_with("已设置角色分类: 2 项 -> Jane Doe")

    def test_single_classify_still_uses_one_mod_path(self):
        self.obj._menu_mods = self.mods[:1]
        self.obj._on_classify_menu()
        on_save = self.obj._ask_character.call_args.args[-1]
        with patch.object(gui, "set_character_override") as save:
            on_save("Belle")
        save.assert_called_once_with("a", "Belle")
        self.obj.status_var.set.assert_called_once_with("已设置角色分类: a -> Belle")

    def test_batch_favorite_updates_all(self):
        self.obj._menu_mods = self.mods[:2]
        with patch.object(gui, "set_mod_favorite") as save:
            self.obj._on_favorite_menu()
        self.assertEqual([c.args for c in save.call_args_list],
                         [("a", True), ("b", True)])
        self.assertEqual(self.obj.favorites, {"a", "b"})
        self.obj._update_listbox.assert_called_once_with()

    def test_double_click_toggles_clicked_row_only(self):
        self.obj.manager.toggle_mod.return_value = True
        self.obj._on_double_click(SimpleNamespace(y=10))
        self.obj.manager.toggle_mod.assert_called_once_with("b")


if __name__ == "__main__":
    unittest.main()
