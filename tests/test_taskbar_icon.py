import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class TaskbarIconTest(unittest.TestCase):
    def test_set_app_user_model_id_calls_shell32(self):
        windll = MagicMock()
        with patch.object(gui.ctypes, "windll", windll):
            gui.set_app_user_model_id("ZZMI.ModManager")
        windll.shell32.SetCurrentProcessExplicitAppUserModelID.assert_called_once_with(
            "ZZMI.ModManager")

    def test_main_sets_app_user_model_id_before_tk_root(self):
        order = []

        def make_root(*args, **kwargs):
            order.append("tk")
            return MagicMock()

        with patch.object(gui, "set_app_user_model_id",
                          side_effect=lambda: order.append("appid")), \
             patch.object(gui.tk, "Tk", side_effect=make_root), \
             patch.object(gui, "ModManager", return_value=MagicMock()), \
             patch.object(gui, "ModManagerGUI", return_value=MagicMock()), \
             patch.object(gui, "show_startup_reminder"):
            gui.main()
        self.assertEqual(order, ["appid", "tk"])


if __name__ == "__main__":
    unittest.main()
