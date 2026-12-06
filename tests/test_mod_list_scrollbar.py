import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import tkinter as tk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class ModListScrollbarTest(unittest.TestCase):
    def _build_app(self, root):
        gui._configure_styles(tk.ttk.Style())
        obj = object.__new__(gui.ModManagerGUI)
        obj.root = root
        obj.title_font = gui.FONT_TITLE
        obj.info_font = gui.FONT_BODY
        obj.status_font = gui.FONT_SMALL
        with patch.object(gui, "favorite_mods", return_value=set()):
            obj._create_widgets()
        root.update_idletasks()
        return obj

    def _assert_scrollbar_at_right_edge(self, text_widget):
        frame = text_widget.master
        scrollbar = next(w for w in frame.winfo_children()
                         if "Scrollbar" in w.winfo_class())
        frame_right = frame.winfo_x() + frame.winfo_width()
        scroll_right = scrollbar.winfo_x() + scrollbar.winfo_width()
        self.assertGreaterEqual(scrollbar.winfo_width(), scrollbar.winfo_reqwidth())
        self.assertLessEqual(frame_right - scroll_right, 20)

    def test_scrollbar_stays_visible_when_list_pane_is_narrow(self):
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        root.geometry("900x600")
        root.update_idletasks()
        try:
            obj = self._build_app(root)
            pane = obj.mod_tree.master.master
            pane.sashpos(0, 250)
            root.update_idletasks()
            self._assert_scrollbar_at_right_edge(obj.mod_tree)
        finally:
            root.destroy()

    def test_info_scrollbar_stays_visible_when_detail_pane_is_narrow(self):
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display available")
        root.geometry("900x600")
        root.update_idletasks()
        try:
            obj = self._build_app(root)
            pane = obj.toggle_text.master.master.master.master
            pane.sashpos(0, 700)
            root.update_idletasks()
            self._assert_scrollbar_at_right_edge(obj.toggle_text)
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
