# ZZMI Mod Manager

**English** · [中文](README.md)

Standalone Tkinter GUI for managing ZZMI (Zenless Zone Zero) mods in XXMI Launcher.
GUI entry point `zzmi_mod_manager_gui.py`, no arguments; separate stdlib-only CLI fallback `zzmi_mod_manager_simple.py`.

GitHub Release exe: [v1.4.0 / Windows x64](https://github.com/Linnp-ui/zzmi-mod-manager/releases/tag/v1.4.0); local `ZZMI Mod Manager.exe`; GitHub asset `ZZMI.Mod.Manager.exe`.

### Requirements

- Python 3.8+ with `tkinter` (tested on Python 3.14); standard library only, no external Python packages.
- XXMI Launcher installed; `<XXMI Launcher>/ZZMI/Mods` must exist.
- **Close XXMI Launcher before changing mods** to avoid file-lock rename failures.
- If using an executable, **Python is not required**; XXMI Launcher `ZZMI\Mods` is still required, and XXMI Launcher should still be closed. Unsigned `.exe` may trigger Windows SmartScreen.

### Run

Source:

```powershell
python zzmi_mod_manager_gui.py
```

Or a specific interpreter:

```powershell
& "C:\Users\13195\.local\bin\python.exe" "zzmi_mod_manager_gui.py"
```

Windows exe (local `ZZMI Mod Manager.exe`; GitHub Release asset `ZZMI.Mod.Manager.exe`):

```powershell
.\dist\ZZMI Mod Manager.exe
```

XXMI Launcher path auto-detection:

1. `%APPDATA%\XXMI Launcher` (if `ZZMI` exists)
2. `%LOCALAPPDATA%\XXMI Launcher` (if `ZZMI` exists)
3. `%APPDATA%\XXMI Launcher` (fallback; raises `FileNotFoundError` if `ZZMI/Mods` is missing)

### Usage

Window title `ZZMI Mod Manager`, ~`1100x840`; toolbar **刷新** (refresh) / **更新角色分类** (sync characters) / **多选模式** (multi-select) + a search box.

#### Mod list (left)

- All directories under `ZZMI/Mods` shown as `[启用] <name>` / `[禁用] <name>`.
- Grouped by character (`── <角色> (<count>) ──`); `未分类/其他` last; group headers not selectable.
- **Double-click** a mod row to toggle; **no confirmation dialog**.
- **Right-click** to favorite, set character, or **delete a mod**; deletion asks for confirmation (lists names, irreversible) and supports batch deletion.
- **Multi-select**: toggled by button; entering or exiting clears the current selection; plain clicks accumulate, Ctrl/Shift select a range.
- Characters are synced from GameBanana (including Sunbringer's three subcharacters: Eldreda / Lindverne / Dracaene Sunbringer); manual override via right-click.
- Status bar `总计 / 启用 / 禁用`; `已启用/已禁用`; `已删除 N 项` after deletion; `切换失败` / `失败: <name>` on failure.
- Scroll position and selection preserved.

#### Mod info (right)

- Preview from `<mod>/preview/`, first sorted `.png/.gif/.ppm/.pgm`, ~360px; otherwise a hint.
- `状态`, `文件夹`, `角色分类`, `大小`, `文件数`.
- **服饰/部件切换按键（仅展示）**: any `.ini` `[Key*]`; shows `section`, `key`+`back`, source; `key`+`back` combined; `type`, `condition`, `$var = value` used for merging/eligibility but **not displayed**; `no_*` (including `no_modifiers`) stripped while `/` and other keys are kept; arrows `↑↓←→`, mouse buttons `Left/Right/Middle` (shown in Chinese); arrow entries last; merged by `section+key+type`; entries with no `key`/`back`/`type`/`$var` skipped.
- Any `.ini` `[Constants]` `mod_name`, `mod_description`, `mod_version`, `mod_author`; `mod_name` overrides display; description/version/author **not displayed**; INI parse errors ignored.

### CLI fallback

`python zzmi_mod_manager_simple.py` prints a quick mod list (`[启用]/[禁用]`, `Total/Enabled/Disabled`) and **does not modify mods**.
On `FileNotFoundError`, `zzmi_mod_manager_gui.main()` calls `zzmi_mod_manager_simple.main()` **in-process** (not `subprocess`), so the PyInstaller exe does not need a separate `.py`. No `zzmi_mod_manager.py`; `zzmi_mod_manager_simple.py` is included.

### Enable/disable

Under `ZZMI/Mods`, renaming:

- Enabled `<name>`
- Disabled `DISABLED_<name>` (name already starting `DISABLED` counts disabled; strip `DISABLED` + leading `_` restores)
- XXMI `d3dx.ini` excludes `DISABLED*`
- Rename failure (e.g. file lock) `切换失败`; **close XXMI Launcher**

### Backup

`ModManager.backup_mods()` copies `ZZMI/Mods` to `<XXMI Launcher>/Backups/mods_backup_YYYYMMDD_HHMMSS/Mods` and writes `backup_info.json`.
**Not wired to a GUI button**; **no restore** in this script.

### Build Windows executable / GitHub Release

GitHub Releases can host `.exe` assets; it does **not** build them. `.github/workflows/build.yml` builds on `windows-latest` (`workflow_dispatch` or `v*` tag) and uploads `ZZMI-Mod-Manager-Windows`. Locally:

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name "ZZMI Mod Manager" zzmi_mod_manager_gui.py
```

On uv-managed Python, use `uvx pyinstaller ...` (PyInstaller is a build tool, not a runtime dependency). Output `dist\ZZMI Mod Manager.exe`; `zzmi_mod_manager_simple.py` bundled. `dist/`, `build/`, `*.spec`, `*.exe` gitignored; exe is a release asset, not committed. `start_gui_hidden.vbs` (hardcoded `python.exe` + script path) is **not** included.

```powershell
git tag v1.4.0
git push origin v1.4.0
gh release create v1.4.0 "dist\ZZMI Mod Manager.exe#Windows x64" --title "ZZMI Mod Manager v1.4.0"
```

Current release: https://github.com/Linnp-ui/zzmi-mod-manager/releases/tag/v1.4.0
asset: `ZZMI.Mod.Manager.exe` (GitHub converts spaces to dots).

### Notes / known limitations

- GUI takes no CLI arguments; no `zzmi_mod_manager.py`.
- On Windows, stdout/stderr reconfigured UTF-8 `errors='replace'`.
- UI strings Chinese; fonts `SimSun`.
- Unsigned exe; the v1.4.0 CI build was verified, but the exe was not run locally.
- `backup_mods` not wired; no restore; `mod_description`/`mod_version`/`mod_author` parsed not displayed; `condition`/`type`/`$var` not displayed.

### Tests

```powershell
python -m unittest discover -s tests -t . -v
```
