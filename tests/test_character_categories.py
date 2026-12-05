import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


def fake_response(payload: bytes):
    response = MagicMock()
    response.__enter__.return_value.read.return_value = payload
    return response


class CharacterFetchTest(unittest.TestCase):
    def test_fetch_parses_names_from_api(self):
        payload = json.dumps([{"_sName": "Velina Airgid"}, {"_sName": "Sunna"},
                              {"_sName": ""}, {"_x": "no name"}]).encode("utf-8")
        subs = json.dumps([{"_sName": "Eldreda Sunbringer"},
                           {"_sName": "Lindverne Sunbringer"},
                           {"_sName": "Dracaene Sunbringer"}]).encode("utf-8")
        with patch.object(gui.urllib.request, "urlopen",
                          side_effect=[fake_response(payload), fake_response(subs)]) as call:
            names = gui.fetch_character_names()
        self.assertEqual(names, ["Velina Airgid", "Sunna", "Eldreda Sunbringer",
                                 "Lindverne Sunbringer", "Dracaene Sunbringer"])
        self.assertEqual([c.args[0].full_url for c in call.call_args_list],
                         [gui.GAMEBANANA_CATEGORIES_URL, gui.SUNBRINGER_SUBCATEGORIES_URL])
        self.assertEqual(call.call_args_list[0].args[0].headers["User-agent"], gui.CHARACTER_USER_AGENT)
        self.assertEqual(call.call_args_list[0].kwargs["timeout"], gui.CHARACTER_FETCH_TIMEOUT)

    def test_fetch_subcategory_failure_keeps_main_names(self):
        payload = json.dumps([{"_sName": "Sunbringer"}]).encode("utf-8")
        with patch.object(gui.urllib.request, "urlopen",
                          side_effect=[fake_response(payload), OSError("offline")]):
            self.assertEqual(gui.fetch_character_names(), ["Sunbringer"])

    def test_fetch_rejects_bad_json_and_empty_list(self):
        with patch.object(gui.urllib.request, "urlopen", return_value=fake_response(b"{bad")):
            with self.assertRaises(ValueError):
                gui.fetch_character_names()
        with patch.object(gui.urllib.request, "urlopen",
                          return_value=fake_response(json.dumps([]).encode("utf-8"))):
            with self.assertRaises(ValueError):
                gui.fetch_character_names()


class CharacterAliasTest(unittest.TestCase):
    def setUp(self):
        self.old_cache = gui._character_aliases_cache
        gui._character_aliases_cache = None

    def tearDown(self):
        gui._character_aliases_cache = self.old_cache

    def test_alias_variants(self):
        self.assertEqual(set(gui._alias_variants("Astra Yao")),
                         {"astra yao", "astrayao", "astra", "yao"})

    def test_official_names_win_over_fallback_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"characters": ["Astra Yao", "Ye Shunguang", "Velina Airgid"]}),
                            encoding="utf-8")
            with patch.object(gui, "settings_path", return_value=path):
                mod = object.__new__(gui.Mod)
                for folder, expected in [
                    ("astrayao_all-in-one_", "Astra Yao"),
                    ("yeshunguang_nsfw", "Ye Shunguang"),
                    ("velina_lune_bride_fix", "Velina Airgid"),
                ]:
                    mod.name = folder
                    mod.display_name = folder
                    self.assertEqual(mod._detect_character(), expected)

    def test_fallback_alias_works_without_cache(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(gui, "settings_path", return_value=Path(d) / "settings.json"):
                mod = object.__new__(gui.Mod)
                mod.name = "wanye_outfit"
                mod.display_name = "wanye_outfit"
                self.assertEqual(mod._detect_character(), "万叶")

    def test_mods_named_by_last_word_of_official_name_are_classified(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"characters": ["Hoshimi Miyabi"]}), encoding="utf-8")
            with patch.object(gui, "settings_path", return_value=path):
                mod = object.__new__(gui.Mod)
                mod.name = "miyabi_-_apostles_of_the_goddess_v10"
                mod.display_name = mod.name
                self.assertEqual(mod._detect_character(), "Hoshimi Miyabi")

    def test_eldreda_fallback_alias_is_classified(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(gui, "settings_path", return_value=Path(d) / "settings.json"):
                mod = object.__new__(gui.Mod)
                mod.name = "mushoku_eldreda_free"
                mod.display_name = mod.name
                self.assertEqual(mod._detect_character(), "Eldreda")


class CharacterCacheTest(unittest.TestCase):
    def setUp(self):
        self.old_cache = gui._character_aliases_cache
        gui._character_aliases_cache = None

    def tearDown(self):
        gui._character_aliases_cache = self.old_cache

    def test_set_character_names_preserves_other_settings_and_resets_cache(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"favorite_mods": ["foo"],
                                        "show_startup_reminder": False}), encoding="utf-8")
            with patch.object(gui, "settings_path", return_value=path):
                gui.character_aliases()
                gui.set_character_names(["Sunna"])
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["characters"], ["Sunna"])
            self.assertEqual(data["favorite_mods"], ["foo"])
            self.assertFalse(data["show_startup_reminder"])
            self.assertIsNone(gui._character_aliases_cache)


class CharacterButtonTest(unittest.TestCase):
    def make_gui(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.status_var = MagicMock()
        obj.manager = MagicMock()
        obj._refresh_list = MagicMock()
        return obj

    def test_update_characters_success_refreshes_and_reports(self):
        obj = self.make_gui()
        with patch.object(gui, "fetch_character_names", return_value=["Sunna", "Aria"]), \
             patch.object(gui, "set_character_names") as save:
            obj._update_characters()
        save.assert_called_once_with(["Sunna", "Aria"])
        obj._refresh_list.assert_called_once_with()
        obj.status_var.set.assert_called_once_with("已更新角色分类: 2 个角色")

    def test_update_characters_failure_keeps_state(self):
        obj = self.make_gui()
        with patch.object(gui, "fetch_character_names", side_effect=OSError("timeout")), \
             patch.object(gui, "set_character_names") as save:
            obj._update_characters()
        save.assert_not_called()
        obj._refresh_list.assert_not_called()
        obj.status_var.set.assert_called_once_with("角色分类更新失败: timeout")
