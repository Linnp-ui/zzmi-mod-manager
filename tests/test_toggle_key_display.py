import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class ToggleKeyDisplayTest(unittest.TestCase):
    def test_no_modifiers_token_is_stripped(self):
        self.assertEqual(gui._strip_no_modifiers("no_modifiers /"), "/")
        self.assertEqual(gui._strip_no_modifiers("no_modifiers VK_UP"), "VK_UP")

    def test_slash_key_is_preserved(self):
        self.assertEqual(gui._strip_no_modifiers("/"), "/")

    def test_mouse_buttons_are_not_shown_as_arrows(self):
        self.assertEqual(gui._symbolize_arrows("VK_RBUTTON"), "右键")
        self.assertEqual(gui._symbolize_arrows("VK_LBUTTON"), "左键")
        self.assertEqual(gui._symbolize_arrows("VK_MBUTTON"), "中键")
        self.assertFalse(gui._is_arrow_key("VK_RBUTTON"))

    def test_menu_key_section_shows_slash_as_key(self):
        text = (
            "[KeyMenu]\n"
            "condition = $active == 1\n"
            "key = no_modifiers /\n"
            "type = cycle\n"
            "$menu = 0,1\n"
        )
        mod = object.__new__(gui.Mod)
        entries = mod._parse_toggle_keys_from_text(text, "test.ini")
        self.assertEqual(len(entries), 1)
        obj = object.__new__(gui.ModManagerGUI)
        out = obj._format_toggle_keys_text(SimpleNamespace(toggle_keys=entries))
        self.assertIn("[KeyMenu]", out)
        self.assertIn("按键: /", out)
        self.assertNotIn("no_modifiers", out)


if __name__ == "__main__":
    unittest.main()
