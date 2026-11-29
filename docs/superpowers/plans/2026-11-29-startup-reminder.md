# Startup Reminder Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Show a Chinese startup reminder to close XXMI Launcher before changing mods, with `以后不再提醒` persisted.

**Architecture:** Add stdlib-only helpers in `zzmi_mod_manager_gui.py`; store `{"show_startup_reminder": bool}` in `%APPDATA%\ZZMI Mod Manager\settings.json`; show a custom Tk `Toplevel` after `root.mainloop` starts via `root.after(0, show_startup_reminder, root)`.

**Tech Stack:** Python 3.8+, Tkinter, `json`, `pathlib`, `unittest.mock`; no external packages.

---

## Spec

Read `docs/superpowers/specs/2026-11-29-startup-reminder-design.md`. Keep scope: no README change, no mod toggle changes, no `zzmi_mod_manager_simple.py` change, no release rebuild in this plan unless separately requested.

## Files

- Create: `tests/test_startup_reminder.py`
- Modify: `zzmi_mod_manager_gui.py`
- No change: `.gitignore`, `.github/workflows/build.yml`, `zzmi_mod_manager_simple.py`, `README.md`, `README.en.md`, `start_gui_hidden.vbs`, existing `tests/test_*.py`

## Task 1: Settings persistence helpers

**Files:**
- Create: `tests/test_startup_reminder.py`
- Modify: `zzmi_mod_manager_gui.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_startup_reminder.py`:

```python
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class StartupReminderSettingsTest(unittest.TestCase):
    def test_default_true_when_settings_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(gui.startup_reminder_enabled(Path(d) / "settings.json"))

    def test_false_when_saved_false(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"show_startup_reminder": False}), encoding="utf-8")
            self.assertFalse(gui.startup_reminder_enabled(path))

    def test_true_when_key_missing(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text("{}", encoding="utf-8")
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_true_when_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text("{not json", encoding="utf-8")
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_true_when_json_not_object(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text("[]", encoding="utf-8")
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_true_when_unreadable(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.mkdir()
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_set_false_creates_parent_and_round_trips(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "nested" / "settings.json"
            gui.set_startup_reminder_enabled(False, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"show_startup_reminder": False})
            self.assertFalse(gui.startup_reminder_enabled(path))

    def test_set_true_round_trips(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            gui.set_startup_reminder_enabled(False, path)
            gui.set_startup_reminder_enabled(True, path)
            self.assertTrue(gui.startup_reminder_enabled(path))

    def test_settings_path_uses_appdata_or_home_fallback(self):
        with patch.dict("os.environ", {"APPDATA": r"C:\Users\me\AppData\Roaming"}, clear=False):
            self.assertEqual(gui.reminder_settings_path(), Path(r"C:\Users\me\AppData\Roaming") / "ZZMI Mod Manager" / "settings.json")
        with patch.dict("os.environ", {}, clear=True), patch.object(Path, "home", return_value=Path(r"C:\Users\me")):
            self.assertEqual(gui.reminder_settings_path(), Path(r"C:\Users\me") / "AppData" / "Roaming" / "ZZMI Mod Manager" / "settings.json")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to verify RED**

```powershell
python -m unittest discover -s tests -t . -v
```

Expected: `AttributeError` / `ModuleNotFoundError` style failure: `gui.startup_reminder_enabled`, `gui.set_startup_reminder_enabled`, or `gui.reminder_settings_path` missing; no existing test regressions are required to pass until implementation exists.

- [ ] **Step 3: Implement minimal persistence**

Insert near imports in `zzmi_mod_manager_gui.py`, after `_NO_MODIFIER_RE`/`_strip_no_modifiers` or before `class Mod`, keeping style `Dict/List/Optional` and no new dependency:

```python
STARTUP_REMINDER_TEXT = "修改 mod 前请关闭 XXMI Launcher，避免文件锁导致重命名失败。"
REMINDER_SETTINGS_KEY = "show_startup_reminder"
REMINDER_APP_NAME = "ZZMI Mod Manager"


def reminder_settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / REMINDER_APP_NAME / "settings.json"
    return Path.home() / "AppData" / "Roaming" / REMINDER_APP_NAME / "settings.json"


def startup_reminder_enabled(settings_path: Optional[Path] = None) -> bool:
    path = Path(settings_path) if settings_path is not None else reminder_settings_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return True
        value = data.get(REMINDER_SETTINGS_KEY, True)
        return value is not False
    except Exception:
        return True


def set_startup_reminder_enabled(enabled: bool, settings_path: Optional[Path] = None) -> None:
    path = Path(settings_path) if settings_path is not None else reminder_settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump({REMINDER_SETTINGS_KEY: bool(enabled)}, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)
```

Notes for implementer: `value is not False` means `"false"` string still shows reminder; only JSON boolean `false` disables. Write errors propagate. Read errors return `True`. `os.replace` is atomic on same directory. `tmp_path` cleanup on write failure is not required by tests; do not swallow write errors.

- [ ] **Step 4: Run to verify GREEN**

```powershell
python -m unittest discover -s tests -t . -v
```

Expected: previous 5 tests + 9 new tests = `Ran 14 tests ... OK`. Note `test_true_when_unreadable` uses a directory named `settings.json`; on Windows `open` raises `PermissionError`, caught -> `True`.

- [ ] **Step 5: Commit**

```powershell
git add zzmi_mod_manager_gui.py tests/test_startup_reminder.py
git commit -m "feat: persist startup reminder setting"
```

## Task 2: Custom Tkinter startup dialog

**Files:**
- Modify: `tests/test_startup_reminder.py`
- Modify: `zzmi_mod_manager_gui.py`

- [ ] **Step 1: Append failing tests**

```python
class StartupReminderDialogTest(unittest.TestCase):
    def test_noop_when_disabled(self):
        with patch.object(gui, "startup_reminder_enabled", return_value=False), \
             patch.object(gui.tk, "Toplevel") as toplevel:
            gui.show_startup_reminder(object())
        toplevel.assert_not_called()

    def test_checked_ok_persists_false_and_destroys_dialog(self):
        root = object()
        dialog = MagicMock()
        check_var = MagicMock()
        check_var.get.return_value = True
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar", return_value=check_var), \
             patch.object(gui.ttk, "Button") as button, \
             patch.object(gui, "startup_reminder_enabled", return_value=True), \
             patch.object(gui, "set_startup_reminder_enabled") as save:
            gui.show_startup_reminder(root)
            callback = button.call_args.kwargs["command"]
            callback()
        save.assert_called_once_with(False)
        dialog.destroy.assert_called_once_with()
        dialog.transient.assert_called_once_with(root)
        dialog.grab_set.assert_called_once_with()
        dialog.wait_window.assert_called_once_with(dialog)

    def test_unchecked_ok_destroys_without_saving(self):
        dialog = MagicMock()
        check_var = MagicMock()
        check_var.get.return_value = False
        with patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "Checkbutton"), \
             patch.object(gui.tk, "BooleanVar", return_value=check_var), \
             patch.object(gui.ttk, "Button") as button, \
             patch.object(gui, "startup_reminder_enabled", return_value=True), \
             patch.object(gui, "set_startup_reminder_enabled") as save:
            gui.show_startup_reminder(object())
            callback = button.call_args.kwargs["command"]
            callback()
        save.assert_not_called()
        dialog.destroy.assert_called_once_with()
```

Required observable behavior: disabled => no `Toplevel`; checked `知道了` => `set_startup_reminder_enabled(False)` + destroy; unchecked `知道了` => no save + destroy. Window-close protocol must not call `set_startup_reminder_enabled`.

- [ ] **Step 2: Run RED**

```powershell
python -m unittest discover -s tests -t . -v
```

Expected: `gui.show_startup_reminder` missing / test failure.

- [ ] **Step 3: Implement minimal dialog**

Use `tk` widgets to keep `SimSun`, no `messagebox`:

```python
def show_startup_reminder(root: "tk.Tk") -> None:
    if not startup_reminder_enabled():
        return
    try:
        dialog = tk.Toplevel(root)
        dialog.title("运行提醒")
        dialog.transient(root)
        dialog.grab_set()
        dialog.resizable(False, False)

        tk.Label(dialog, text=STARTUP_REMINDER_TEXT, justify=tk.LEFT, wraplength=360, padx=12, pady=10).pack(fill=tk.X)
        dont_remind = tk.BooleanVar(master=dialog, value=False)
        tk.Checkbutton(dialog, text="以后不再提醒", variable=dont_remind).pack(anchor=tk.W, padx=12, pady=(0, 8))

        def on_ok():
            if dont_remind.get():
                set_startup_reminder_enabled(False)
            dialog.destroy()

        ttk.Button(dialog, text="知道了", command=on_ok).pack(pady=(0, 10))
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    except Exception:
        # A reminder must never prevent the app from starting.
        return
    dialog.wait_window(dialog)
```

Important: `except Exception` wraps dialog construction, but **not** `set_startup_reminder_enabled(False)` silently. In the implementation, call `set_startup_reminder_enabled(False)` inside `on_ok`; if it raises, Tk callback will report it; code must not print "saved". To avoid outer `except Exception` swallowing save errors, structure as:

```python
try:
    ...construct...
except Exception:
    return
dialog.wait_window(dialog)  # outside construction try
```

Do **not** wrap `on_ok` body in broad `except`. `dialog.wait_window(dialog)` should be outside `try`. The no-op-on-dialog-failure requirement does not require swallowing `set_startup_reminder_enabled`.

The test above should be simplified by tests that call `on_ok` and assert; broad mocking is only a sketch. Implementation must register `dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)`; no `set_startup_reminder_enabled` on close. `知道了` when unchecked destroys without saving `True`.

- [ ] **Step 4: Run GREEN**

```powershell
python -m unittest discover -s tests -t . -v
```

Expected all existing + new dialog tests pass; note GUI itself is not launched in tests.

- [ ] **Step 5: Commit**

```powershell
git add zzmi_mod_manager_gui.py tests/test_startup_reminder.py
git commit -m "feat: add startup reminder dialog"
```

## Task 3: Hook startup reminder into `main()`

**Files:**
- Modify: `tests/test_startup_reminder.py`
- Modify: `zzmi_mod_manager_gui.py`

- [ ] **Step 1: Add failing test**

Append:

```python
def test_main_schedules_startup_reminder_before_mainloop(self):
    root = MagicMock()
    manager = MagicMock()
    with patch.object(gui.tk, "Tk", return_value=root), \
         patch.object(gui, "ModManager", return_value=manager), \
         patch.object(gui, "ModManagerGUI", return_value=MagicMock()), \
         patch.object(gui, "show_startup_reminder") as show:
        gui.main()
    root.after.assert_called_once_with(0, gui.show_startup_reminder, root)
    root.mainloop.assert_called_once_with()
    show.assert_not_called()
    names = [call[0] for call in root.method_calls]
    self.assertLess(names.index("after"), names.index("mainloop"))
```

Expected RED: `root.after` not called / `show_startup_reminder` missing. `gui.main()` calls `root.mainloop`; mocked `after` does not invoke callback.

- [ ] **Step 2: Run RED**

```powershell
python -m unittest discover -s tests -t . -v
```

- [ ] **Step 3: Minimal `main()` change**

Replace current `app = ModManagerGUI(root, manager); root.mainloop()` with:

```python
app = ModManagerGUI(root, manager)
root.after(0, show_startup_reminder, root)
root.mainloop()
```

Keep `app` reference. Do not call `show_startup_reminder(root)` before `root.mainloop()`. Existing `FileNotFoundError` fallback remains unchanged: `from zzmi_mod_manager_simple import main as simple_main; simple_main(); sys.exit(1)`. Existing `except Exception` remains unchanged.

- [ ] **Step 4: Run GREEN**

```powershell
python -m unittest discover -s tests -t . -v
```

- [ ] **Step 5: Commit**

```powershell
git add zzmi_mod_manager_gui.py tests/test_startup_reminder.py
git commit -m "feat: show startup reminder on manager launch"
```

## Task 4: Full verification

- [ ] `python -m py_compile zzmi_mod_manager_gui.py zzmi_mod_manager_simple.py tests\__init__.py tests\test_gui_fallback.py tests\test_zzmi_mod_manager_simple.py tests\test_startup_reminder.py`
- [ ] `python -m unittest discover -s tests -t . -v` → no failures; count = 5 existing + 9 Task-1 + dialog tests + hook test
- [ ] `git diff --check`
- [ ] `git status --short --branch`
- [ ] Do **not** claim exe was rebuilt; README/release exe unchanged; no real GUI smoke test unless separately run. The mocked tests prove scheduling, not visual rendering.
