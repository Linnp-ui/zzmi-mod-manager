import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from zzmi_mod_manager_simple import find_xxmi_path, list_mods, main


class ZzmiModManagerSimpleTest(unittest.TestCase):
    def test_list_mods_sorted_skips_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "b").mkdir()
            (root / "DISABLED_a").mkdir()
            (root / "a").mkdir()
            (root / "file.txt").touch()
            self.assertEqual([p.name for p in list_mods(root)], ["a", "b", "DISABLED_a"])

    def test_find_xxmi_path_prefers_roaming_with_zzmi(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            roaming = home / "AppData" / "Roaming" / "XXMI Launcher"
            local = home / "AppData" / "Local" / "XXMI Launcher"
            (roaming / "ZZMI").mkdir(parents=True)
            local.mkdir(parents=True)
            with patch.object(Path, "home", return_value=home):
                self.assertEqual(find_xxmi_path(), roaming)

    def test_main_lists_mods(self):
        with tempfile.TemporaryDirectory() as d:
            xxmi = Path(d)
            mods = xxmi / "ZZMI" / "Mods"
            mods.mkdir(parents=True)
            (mods / "foo").mkdir()
            (mods / "DISABLED_bar").mkdir()
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main(xxmi)
            self.assertEqual(rc, 0)
            text = out.getvalue()
            self.assertIn("Total: 2", text)
            self.assertIn("Enabled: 1", text)
            self.assertIn("Disabled: 1", text)
            self.assertIn("[启用] foo", text)
            self.assertIn("[禁用] DISABLED_bar", text)

    def test_main_missing_mods_returns_error(self):
        with tempfile.TemporaryDirectory() as d:
            err = io.StringIO()
            with patch("sys.stderr", err):
                rc = main(Path(d))
            self.assertEqual(rc, 1)
            self.assertIn("ZZMI Mods not found", err.getvalue())


if __name__ == "__main__":
    unittest.main()
