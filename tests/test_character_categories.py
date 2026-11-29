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
        with patch.object(gui.urllib.request, "urlopen", return_value=fake_response(payload)) as call:
            names = gui.fetch_character_names()
        self.assertEqual(names, ["Velina Airgid", "Sunna"])
        self.assertEqual(call.call_args.args[0], gui.GAMEBANANA_CATEGORIES_URL)
        self.assertEqual(call.call_args.kwargs["timeout"], gui.CHARACTER_FETCH_TIMEOUT)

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
                         {"astra yao", "astrayao", "astra"})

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
