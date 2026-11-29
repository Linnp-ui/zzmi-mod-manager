# Startup reminder design

## Goal

Add a manager startup reminder and let the user choose not to be reminded again.

## Chosen reminder

At `ZZMI Mod Manager` startup, if enabled, show:

> 修改 mod 前请关闭 XXMI Launcher，避免文件锁导致重命名失败。

## Recommendation

Custom Tkinter `Toplevel` dialog, not `messagebox.showinfo`, because `messagebox` has no `以后不再提醒` checkbox.

## Scope

- `zzmi_mod_manager_gui.py`
- New `tests/test_startup_reminder.py`
- New persisted setting; no new runtime dependency
- No changes to mod toggle logic, `backup_mods`, `zzmi_mod_manager_simple.py`, release artifacts, or `.github/workflows/build.yml`
- README not changed in this design stage

## Components

- `STARTUP_REMINDER_TEXT`: exact Chinese reminder string
- `reminder_settings_path() -> Path`: `%APPDATA%\ZZMI Mod Manager\settings.json`, falling back to `Path.home() / "AppData" / "Roaming" / "ZZMI Mod Manager" / "settings.json"` when `APPDATA` is unset
- `startup_reminder_enabled(settings_path=None) -> bool`: `true` by default; reads `show_startup_reminder`; invalid JSON / missing file / missing key / unreadable file => `true`
- `set_startup_reminder_enabled(enabled, settings_path=None) -> None`: creates parent directory, writes JSON `{"show_startup_reminder": bool}`, preserves no unrelated settings because none exist yet; raises `OSError` on write failure rather than silently claiming success
- `show_startup_reminder(root) -> None`: no-op if `not startup_reminder_enabled()`; otherwise builds `Toplevel`, label, `BooleanVar`, `Checkbutton` `以后不再提醒`, `知道了` button; `transient(root)`, `grab_set`, `wait_window`; on `知道了`, if checked calls `set_startup_reminder_enabled(False)`
- `main()`: after constructing `ModManagerGUI`, `root.after(0, show_startup_reminder, root)`, then `root.mainloop()`

## Persistence

`settings.json` is manager-owned, not XXMI/ZZMI game data. `.gitignore` need not change because it lives outside the repo. Existing `.gitignore` already prevents `XXMI Launcher Config.json` and `ZZMI/`, but not `settings.json` in the repo; implementation must not write settings into the repo.

## Behavior

- First run / no `settings.json`: reminder shown
- `show_startup_reminder=false`: reminder not shown
- `以后不再提醒` checked + `知道了`: write `false`, reminder not shown next startup
- `以后不再提醒` unchecked + `知道了`: reminder shown next startup
- Closing the dialog window counts as `知道了` with current checkbox state? **No** — only the `知道了` button commits; window close just closes without writing settings. This avoids accidental persistence.
- Corrupt JSON / missing key: show reminder
- Write failure while saving `false`: dialog closes but setting not persisted; no false claim in code. UI does not add extra error dialog in this scope.

## Testing

TDD red-green for:

1. default `true` when no settings file
2. `false` after saved `show_startup_reminder=false`
3. invalid JSON => `true`
4. missing key => `true`
5. `set_startup_reminder_enabled(False)` writes parseable JSON and round-trips
6. `set_startup_reminder_enabled(True)` round-trips
7. settings parent directory is created
8. `show_startup_reminder` no-op when disabled (mock Tk `Toplevel` not constructed)
9. `show_startup_reminder` constructs dialog and persists `false` when checked + `知道了` (mock Tk widgets)

Existing 5 tests remain. `python -m py_compile`, `python -m unittest discover -s tests -t . -v`, `git diff --check` must pass before completion.

## Error handling

- Reading settings must not prevent app startup.
- Writing settings failure must not silently persist `false`.
- Tk widget creation failure should not break existing app startup; `show_startup_reminder` should catch `Exception` around dialog construction. **Testing `messagebox` is not needed.**

## Not in scope

- Re-enable UI menu
- Cross-platform Linux/mac settings path
- i18n/English reminder
- Changing XXMI Launcher process detection
- Fixing `zzmi_mod_manager_simple.py` or release packaging
