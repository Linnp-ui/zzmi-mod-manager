import sys
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class ThemeTest(unittest.TestCase):
    def test_palette_and_fonts_defined(self):
        self.assertEqual(gui.COLORS["accent"], "#2563eb")
        self.assertEqual(gui.COLORS["success"], "#10b981")
        self.assertEqual(gui.FONT_BODY, ("Segoe UI", 11))
        self.assertEqual(gui.FONT_MONO, ("Consolas", 11))

    def test_group_header_is_visually_distinct_from_mod_rows(self):
        self.assertEqual(gui.COLORS["heading_bg"], "#eef1f5")
        self.assertEqual(gui.COLORS["group_bg"], "#dbeafe")
        self.assertEqual(gui.COLORS["group_text"], "#1d4ed8")
        self.assertNotEqual(gui.COLORS["group_bg"], gui.COLORS["surface"])
        self.assertNotEqual(gui.COLORS["group_text"], gui.COLORS["text"])

    def test_configure_styles_uses_clam_and_accent_button(self):
        style = MagicMock()
        gui._configure_styles(style)
        style.theme_use.assert_called_once_with("clam")
        kwargs = [call.kwargs for call in style.configure.call_args_list]
        self.assertTrue(any(kw.get("background") == gui.COLORS["accent"] for kw in kwargs))
        self.assertTrue(any(kw.get("font") == gui.FONT_BODY for kw in kwargs))

    def test_status_dots_are_green_and_gray(self):
        photos = []

        def make_photo(width, height):
            photo = MagicMock()
            photos.append(photo)
            return photo

        with patch.object(gui.tk, "PhotoImage", side_effect=make_photo):
            enabled, disabled = gui._make_status_dots()
        self.assertEqual(photos[0].put.call_args.args[0], gui.COLORS["success"])
        self.assertEqual(photos[1].put.call_args.args[0], gui.COLORS["disabled"])


class DetailLayoutTest(unittest.TestCase):
    def find_label(self, widget, variable):
        for child in widget.winfo_children():
            try:
                matches = str(child.cget("textvariable")) == str(variable)
            except tk.TclError:
                matches = False
            if matches:
                return child
            found = self.find_label(child, variable)
            if found is not None:
                return found
        return None

    def test_preview_sits_left_of_info_text(self):
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        root.withdraw()
        try:
            obj = object.__new__(gui.ModManagerGUI)
            obj.root = root
            obj.title_font = gui.FONT_TITLE
            obj.info_font = gui.FONT_BODY
            obj.status_font = gui.FONT_SMALL
            obj._create_widgets()

            preview = obj.preview_label
            title = self.find_label(root, obj.info_title_var)
            basic = self.find_label(root, obj.info_basic_var)
            self.assertIsNotNone(title)
            self.assertIsNotNone(basic)
            self.assertIs(title.master, basic.master)
            self.assertIsNot(preview.master, title.master)
            self.assertEqual(preview.master.pack_info()["side"], "left")
            self.assertEqual(title.master.pack_info()["side"], "left")
            buttons = [w for w in preview.master.winfo_children()
                       if "Button" in w.winfo_class()]
            self.assertTrue(any("截图为预览图" in w.cget("text") for w in buttons))
        finally:
            root.destroy()


class DetailPanelTest(unittest.TestCase):
    def test_basic_info_has_four_lines_with_role_fallback(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.info_title_var = MagicMock()
        obj.info_basic_var = MagicMock()
        obj._render_preview_image = MagicMock()
        obj._set_toggle_text = MagicMock()
        mod = SimpleNamespace(
            name="DISABLED_foo", display_name="Foo", is_enabled=False,
            character=None, get_size_display=lambda: "1.0 MB", file_count=3,
            get_preview_status=lambda: (None, "no preview"), toggle_keys=[],
        )
        obj._update_detail_panel(mod)
        text = obj.info_basic_var.set.call_args.args[0]
        self.assertEqual(text.splitlines(), [
            "状态: 禁用",
            "文件夹: DISABLED_foo",
            "角色分类: 未分类/其他",
            "大小: 1.0 MB | 文件数: 3",
        ])
