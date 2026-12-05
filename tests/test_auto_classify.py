import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui

OTHER = "未分类/其他"


class AutoClassifyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.settings = Path(self.tmp.name) / "settings.json"
        self.settings.write_text(json.dumps({
            gui.CHARACTERS_SETTINGS_KEY: [
                "Hoshimi Miyabi", "Roxy Ifrita Pryce", "Norma Hollowell",
                "Lucia Elowen", "Seed", "Yixuan",
            ],
        }), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def make_mod(self, name, character=OTHER, tokens=None, hashes=None):
        mod = object.__new__(gui.Mod)
        mod.name = name
        mod.display_name = name
        mod.base_name = gui.mod_base_name(name)
        mod.character = character
        mod.override_tokens = list(tokens or [])
        mod.ini_hashes = list(hashes or [])
        return mod

    def test_mod_collects_override_tokens_and_hashes(self):
        folder = Path(self.tmp.name) / "mod"
        folder.mkdir()
        (folder / "x.ini").write_text(
            "[TextureOverrideMiyabiBody]\nhash = abcdef12\n"
            "[TextureOverrideNormalMap]\nhash = 12345678\n",
            encoding="utf-8",
        )
        mod = gui.Mod(folder)
        self.assertIn("Miyabi", mod.override_tokens)
        self.assertIn("abcdef12", mod.ini_hashes)

    def test_ini_vote_uses_exact_token_not_substring(self):
        mod = self.make_mod("m", tokens=["Normal", "NormalMap"])
        votes = gui._ini_votes(mod, ["Norma Hollowell", "Lucia Elowen"])
        self.assertNotIn("Norma Hollowell", votes)

    def test_ini_vote_canonicalizes_short_alias_to_official_name(self):
        mod = self.make_mod("m", tokens=["Roxy", "Roxy"])
        votes = gui._ini_votes(mod, ["Roxy Ifrita Pryce"])
        self.assertEqual(votes["Roxy Ifrita Pryce"], 2)

    def test_hash_table_skips_hash_shared_by_two_characters(self):
        a = self.make_mod("a", "Yixuan", hashes=["11111111", "22222222"])
        b = self.make_mod("b", "Yixuan", hashes=["11111111"])
        c = self.make_mod("c", "Astra Yao", hashes=["22222222"])
        table = gui.build_hash_table([a, b, c])
        self.assertEqual(table["11111111"], "Yixuan")
        self.assertNotIn("22222222", table)

    def test_hash_match_classifies_mod_with_unknown_folder_name(self):
        seed = self.make_mod("seed", "Yixuan", hashes=["11111111", "22222222"])
        target = self.make_mod("mystery", hashes=["11111111", "22222222"])
        uncertain = gui.classify_mods([seed, target], self.settings)
        self.assertEqual(target.character, "Yixuan")
        self.assertNotIn(target, uncertain)

    def test_strong_ini_vote_classifies_mod_with_unknown_folder_name(self):
        mod = self.make_mod("weird_folder", tokens=["Miyabi"] * 5)
        gui.classify_mods([mod], self.settings)
        self.assertEqual(mod.character, "Hoshimi Miyabi")

    def test_low_confidence_mod_stays_unclassified_and_is_reported(self):
        mod = self.make_mod("fix", tokens=["Lucia", "Lucia", "Seed"])
        uncertain = gui.classify_mods([mod], self.settings)
        self.assertEqual(mod.character, OTHER)
        self.assertEqual(uncertain, [mod])

    def test_other_prefix_folder_is_unclassified_without_prompt(self):
        mod = self.make_mod("OTHER_fix", character="Yixuan",
                            tokens=["Miyabi"] * 5, hashes=["11111111"] * 2)
        uncertain = gui.classify_mods([mod], self.settings)
        self.assertEqual(mod.character, OTHER)
        self.assertEqual(uncertain, [])

    def test_manual_override_wins_over_all_signals(self):
        mod = self.make_mod("m", hashes=["11111111"] * 2, tokens=["Miyabi"] * 5)
        gui.set_character_override(mod.base_name, OTHER, self.settings)
        gui.classify_mods([mod], self.settings)
        self.assertEqual(mod.character, OTHER)

    def test_set_character_override_preserves_other_settings(self):
        gui.set_character_override("foo", "Yixuan", self.settings)
        data = json.loads(self.settings.read_text(encoding="utf-8"))
        self.assertEqual(data[gui.CHARACTER_OVERRIDES_KEY]["foo"], "Yixuan")
        self.assertIn(gui.CHARACTERS_SETTINGS_KEY, data)

    def test_refresh_mods_applies_auto_classification(self):
        root = Path(self.tmp.name) / "XXMI"
        folder = root / "ZZMI" / "Mods" / "weird_folder"
        folder.mkdir(parents=True)
        (folder / "x.ini").write_text(
            "[TextureOverrideMiyabiBody]\nhash = abcdef12\n" * 5,
            encoding="utf-8",
        )
        with patch.object(gui, "settings_path", return_value=self.settings):
            manager = gui.ModManager(xxmi_path=str(root))
        self.assertEqual(manager.get_mod("weird_folder").character, "Hoshimi Miyabi")
        self.assertEqual(manager.uncertain_mods, [])

    def test_apply_character_choice_saves_override_and_refreshes(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.manager = MagicMock()
        obj.status_var = MagicMock()
        obj._refresh_list = MagicMock()
        mod = self.make_mod("weird")
        with patch.object(gui, "settings_path", return_value=self.settings):
            obj._apply_character_choice(mod, "Yixuan")
        data = json.loads(self.settings.read_text(encoding="utf-8"))
        self.assertEqual(data[gui.CHARACTER_OVERRIDES_KEY]["weird"], "Yixuan")
        self.assertEqual(mod.character, "Yixuan")
        obj._refresh_list.assert_called_once_with()

    def test_ask_character_preselects_current_and_calls_on_save(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.root = MagicMock()
        mod = self.make_mod("weird", character="Yixuan")
        dialog = MagicMock()
        var = MagicMock()
        var.get.return_value = "Roxy"
        with patch.object(gui, "settings_path", return_value=self.settings), \
             patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui, "set_window_icon"), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "StringVar", return_value=var) as stringvar, \
             patch.object(gui.ttk, "Combobox") as combo, \
             patch.object(gui.ttk, "Button") as button:
            saved = []
            obj._ask_character(mod, "手动分类", "请选择该 Mod 的角色分类：", saved.append)
        self.assertEqual(stringvar.call_args.kwargs["value"], "Yixuan")
        values = combo.call_args.kwargs["values"]
        self.assertEqual(values[0], gui.UNCLASSIFIED)
        self.assertIn("Hoshimi Miyabi", values)
        button.call_args.kwargs["command"]()
        self.assertEqual(saved, ["Roxy"])

    def test_ask_character_filters_choices_while_typing(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.root = MagicMock()
        mod = self.make_mod("weird", character="Yixuan")
        var = MagicMock()
        with patch.object(gui, "settings_path", return_value=self.settings), \
             patch.object(gui.tk, "Toplevel", return_value=MagicMock()), \
             patch.object(gui, "set_window_icon"), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "StringVar", return_value=var), \
             patch.object(gui.ttk, "Combobox") as combo, \
             patch.object(gui.ttk, "Button"):
            obj._ask_character(mod, "手动分类", "请选择该 Mod 的角色分类：",
                               lambda _: None)
        instance = combo.return_value
        on_search = instance.bind.call_args.args[1]
        self.assertEqual(instance.bind.call_args.args[0], "<KeyRelease>")

        var.get.return_value = "  roxy  "
        on_search()
        instance.__setitem__.assert_called_with("values", ["Roxy Ifrita Pryce"])

        var.get.return_value = "zzz"
        on_search()
        instance.__setitem__.assert_called_with("values", [
            gui.UNCLASSIFIED, "Hoshimi Miyabi", "Lucia Elowen",
            "Norma Hollowell", "Roxy Ifrita Pryce", "Seed", "Yixuan"])

    def test_ask_character_save_normalizes_or_keeps_custom_text(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.root = MagicMock()
        mod = self.make_mod("weird", character="Yixuan")
        var = MagicMock()
        with patch.object(gui, "settings_path", return_value=self.settings), \
             patch.object(gui.tk, "Toplevel", return_value=MagicMock()), \
             patch.object(gui, "set_window_icon"), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "StringVar", return_value=var), \
             patch.object(gui.ttk, "Combobox"), \
             patch.object(gui.ttk, "Button") as button:
            saved = []
            obj._ask_character(mod, "手动分类", "请选择该 Mod 的角色分类：",
                               saved.append)
        on_ok = button.call_args.kwargs["command"]
        var.get.return_value = "  yixuan "
        on_ok()
        var.get.return_value = "  自定义角色  "
        on_ok()
        var.get.return_value = "   "
        on_ok()
        self.assertEqual(saved, ["Yixuan", "自定义角色", gui.UNCLASSIFIED])

    def test_prompt_uncertain_uses_shared_dialog_and_chains_next(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj._prompted_uncertain = set()
        obj.root = MagicMock()
        obj.manager = MagicMock()
        mod = self.make_mod("weird")
        obj.manager.uncertain_mods = [mod]
        obj._ask_character = MagicMock()
        obj._apply_character_choice = MagicMock()
        obj._prompt_uncertain_characters()
        obj._ask_character.assert_called_once()
        obj._ask_character.call_args.args[-1]("Yixuan")
        obj._apply_character_choice.assert_called_once_with(mod, "Yixuan")
        obj.root.after.assert_called_once_with(0, obj._prompt_uncertain_characters)

    def test_classify_menu_opens_dialog_and_applies_choice(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj._menu_target = "weird"
        obj.manager = MagicMock()
        mod = self.make_mod("weird", character="Yixuan")
        obj.manager.list_mods.return_value = [mod]
        obj._ask_character = MagicMock()
        obj._apply_character_choice = MagicMock()
        obj._on_classify_menu()
        obj._ask_character.assert_called_once()
        obj._ask_character.call_args.args[-1]("Roxy")
        obj._apply_character_choice.assert_called_once_with(mod, "Roxy")


    def test_classify_mods_canonicalizes_stored_names_to_official(self):
        data = json.loads(self.settings.read_text(encoding="utf-8"))
        data[gui.CHARACTER_OVERRIDES_KEY] = {
            "foo": "jane", "bar": gui.UNCLASSIFIED, "baz": "eldreda",
        }
        data[gui.HASH_CHARACTERS_KEY] = {"11111111": "roxy"}
        self.settings.write_text(json.dumps(data), encoding="utf-8")
        mod = self.make_mod("foo", tokens=["Miyabi"] * 5)
        gui.classify_mods([mod], self.settings)
        self.assertEqual(mod.character, "Jane Doe")
        stored = json.loads(self.settings.read_text(encoding="utf-8"))
        self.assertEqual(stored[gui.CHARACTER_OVERRIDES_KEY], {
            "foo": "Jane Doe", "bar": gui.UNCLASSIFIED, "baz": "Eldreda",
        })
        self.assertEqual(stored[gui.HASH_CHARACTERS_KEY],
                         {"11111111": "Roxy Ifrita Pryce"})


if __name__ == "__main__":
    unittest.main()
