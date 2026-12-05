import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class DeleteModBackendTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.xxmi = Path(self.tmp.name) / "XXMI Launcher"
        self.mods_path = self.xxmi / "ZZMI" / "Mods"
        self.mods_path.mkdir(parents=True)
        (self.mods_path / "ModA").mkdir()
        (self.mods_path / "ModA" / "d3dx.ini").write_text(
            "[Constants]\nmod_name = Mod A\n", encoding="utf-8")
        (self.mods_path / "DISABLED_ModB").mkdir()
        (self.mods_path / "DISABLED_ModB" / "d3dx.ini").write_text(
            "[Constants]\nmod_name = Mod B\n", encoding="utf-8")
        with patch.dict(os.environ, {"APPDATA": str(self.xxmi.parent)}):
            self.manager = gui.ModManager(xxmi_path=str(self.xxmi))

    def tearDown(self):
        self.tmp.cleanup()

    def test_delete_enabled_mod(self):
        self.assertTrue(self.manager.delete_mod("ModA"))
        self.assertFalse((self.mods_path / "ModA").exists())
        self.assertIsNone(self.manager.get_mod("ModA"))

    def test_delete_disabled_mod_by_base_name(self):
        self.assertTrue(self.manager.delete_mod("ModB"))
        self.assertFalse((self.mods_path / "DISABLED_ModB").exists())
        self.assertIsNone(self.manager.get_mod("DISABLED_ModB"))

    def test_delete_disabled_mod_by_full_name(self):
        self.assertTrue(self.manager.delete_mod("DISABLED_ModB"))
        self.assertFalse((self.mods_path / "DISABLED_ModB").exists())

    def test_delete_missing_mod_returns_false(self):
        self.assertFalse(self.manager.delete_mod("NoSuchMod"))


class DeleteModGUITest(unittest.TestCase):
    def setUp(self):
        self.mods = [SimpleNamespace(name=n, display_name=n) for n in ("a", "b")]
        obj = object.__new__(gui.ModManagerGUI)
        obj._menu_mods = list(self.mods)
        obj.root = MagicMock()
        obj.status_var = MagicMock()
        obj.manager = MagicMock()
        obj._refresh_list = MagicMock()
        obj._update_detail_panel = MagicMock()
        self.obj = obj

    def test_delete_mods_batch_reports_success_and_failure(self):
        self.obj.manager.delete_mod.side_effect = [True, False]
        self.obj._delete_mods(self.mods)
        self.assertEqual([c.args for c in self.obj.manager.delete_mod.call_args_list],
                         [("a",), ("b",)])
        self.obj._refresh_list.assert_called_once_with()
        self.obj.status_var.set.assert_called_once_with("已删除 1 项，失败: b")

    def test_delete_mods_batch_all_success(self):
        self.obj.manager.delete_mod.return_value = True
        self.obj._delete_mods(self.mods)
        self.obj.status_var.set.assert_called_once_with("已删除 2 项")

    def test_delete_menu_confirmation_runs_delete(self):
        dialog = MagicMock()
        dialog.winfo_screenwidth.return_value = 800
        dialog.winfo_reqwidth.return_value = 200
        dialog.winfo_screenheight.return_value = 600
        dialog.winfo_reqheight.return_value = 100
        buttons = {}

        def fake_button(_parent, **kwargs):
            buttons[kwargs["text"]] = kwargs.get("command")
            return MagicMock()

        with patch.object(gui, "set_window_icon"), \
                patch.object(gui.tk, "Toplevel", return_value=dialog), \
                patch.object(gui.tk, "Label", return_value=MagicMock()), \
                patch.object(gui.ttk, "Frame", return_value=MagicMock()), \
                patch.object(gui.ttk, "Button", side_effect=fake_button):
            self.obj._on_delete_menu()

        self.assertIn("取消", buttons)
        self.obj._delete_mods = MagicMock()
        buttons["删除"]()
        self.obj._delete_mods.assert_called_once_with(self.mods)
        dialog.destroy.assert_called()


if __name__ == "__main__":
    unittest.main()
