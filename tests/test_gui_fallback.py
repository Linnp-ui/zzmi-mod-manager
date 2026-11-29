import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui
import zzmi_mod_manager_simple


class GuiFallbackTest(unittest.TestCase):
    def test_file_not_found_uses_simple_main_not_subprocess(self):
        root = MagicMock()
        with patch.object(gui.tk, "Tk", return_value=root), \
             patch.object(gui, "ModManager", side_effect=FileNotFoundError("no XXMI")), \
             patch.object(gui, "ModManagerGUI"), \
             patch.object(zzmi_mod_manager_simple, "main", return_value=0) as simple_main, \
             patch("subprocess.call") as subprocess_call, \
             self.assertRaises(SystemExit) as cm:
            gui.main()
        simple_main.assert_called_once_with()
        subprocess_call.assert_not_called()
        self.assertEqual(cm.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
