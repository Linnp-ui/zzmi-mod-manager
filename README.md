# ZZMI Mod Manager

Standalone Tkinter GUI for managing ZZMI (Zenless Zone Zero) mods in XXMI Launcher.
GUI entry point: `zzmi_mod_manager_gui.py`; it takes no arguments. Separate stdlib-only CLI fallback: `zzmi_mod_manager_simple.py`.

## Requirements

- Python 3.8+ with `tkinter` (tested on Python 3.14); standard library only, no external packages
- XXMI Launcher installed; `<XXMI Launcher>/ZZMI/Mods` must exist
- **Close XXMI Launcher before changing mods** (avoid file-lock failures)

## Run

```powershell
python zzmi_mod_manager_gui.py
```

(On Windows you can point at a specific interpreter, e.g.
`& "C:\Users\13195\.local\bin\python.exe" "zzmi_mod_manager_gui.py"`.)

XXMI Launcher path is auto-detected in this order:

1. `%APPDATA%\XXMI Launcher` (if `ZZMI` exists)
2. `%LOCALAPPDATA%\XXMI Launcher` (if `ZZMI` exists)
3. `%APPDATA%\XXMI Launcher` (fallback; raises `FileNotFoundError` if `ZZMI/Mods` is missing)

## Usage

Window title `ZZMI Mod Manager`, ~1100x840. Two toolbar buttons: **刷新** (refresh) and **统计** (stats).

### Mod list (left)

- All directories under `ZZMI/Mods` are shown as `[启用] <name>` / `[禁用] <name>`
- Grouped by detected character (`── <角色> (<count>) ──`); `未分类/其他` last; group headers are not selectable
- **Double-click** a mod row to toggle enable/disable; no confirmation dialog
- Status bar shows `总计 / 启用 / 禁用`, last action `已启用/已禁用`, or `切换失败`
- Scroll position and selection are preserved after refresh/toggle

### Mod info (right)

- Preview image from `<mod>/preview/`, first sorted file with `.png/.gif/.ppm/.pgm`, scaled to ~360px; otherwise a hint message
- `状态`, `文件夹`, `角色分类`, `大小`, `文件数`
- **服饰/部件切换按键（仅展示）**: `[Key*]` sections from any `.ini`, showing `section`, `key`+`back`, source file; `key`+`back` combined; `type`, `condition`, `$var = value` are parsed for merging/eligibility but **not displayed**; `no_*` modifiers stripped; arrow keys shown as `↑↓←→`, arrow entries last; merged by `section+key+type`; entries with no `key`/`back`/`type`/`$var` skipped

### Metadata

Mod name/description/version/author are read from any `.ini` `[Constants]` keys
`mod_name`, `mod_description`, `mod_version`, `mod_author`. `mod_name` overrides display name;
description/version/author are parsed but **not displayed** in this GUI. INI parse errors are ignored.

## How enable/disable works

Mods are renamed under `ZZMI/Mods`:

- Enabled: `<name>`
- Disabled: `DISABLED_<name>` (a name already starting with `DISABLED` counts as disabled; stripping `DISABLED` + leading `_` restores the name)
- XXMI's `d3dx.ini` excludes `DISABLED*` folders
- Renaming failure (e.g. file lock) returns `切换失败`; **close XXMI Launcher**

## Backup

`ModManager.backup_mods()` (in code) copies `ZZMI/Mods` to
`<XXMI Launcher>/Backups/mods_backup_YYYYMMDD_HHMMSS/Mods` and writes `backup_info.json`.
It is **not wired to a GUI button** in this script. There is **no restore** in this script.

## CLI fallback

`python zzmi_mod_manager_simple.py` prints a quick mod list (`[启用]/[禁用]`, `Total/Enabled/Disabled`) and **does not modify mods**.
On `FileNotFoundError`, `zzmi_mod_manager_gui.main()` calls `zzmi_mod_manager_simple.main()` **in-process** (not `subprocess`),
so the PyInstaller exe does not need a separate `.py` file. No `zzmi_mod_manager.py`; `zzmi_mod_manager_simple.py` is included.

## Build Windows executable / GitHub Release

GitHub Releases can host `.exe` assets; it does **not** build them. `.github/workflows/build.yml` builds on `windows-latest`
(`workflow_dispatch` or `v*` tag) and uploads `ZZMI-Mod-Manager-Windows`. Locally:

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name "ZZMI Mod Manager" zzmi_mod_manager_gui.py
```

Output: `dist\ZZMI Mod Manager.exe`; `zzmi_mod_manager_simple.py` is bundled. Runtime still needs XXMI Launcher `ZZMI\Mods`; close XXMI Launcher.
Unsigned exe may trigger Windows SmartScreen. `dist/`, `build/`, `*.spec`, `*.exe` are gitignored; exe is a release asset, not committed.

```powershell
git tag v1.0.0
git push origin v1.0.0
gh release create v1.0.0 "dist\ZZMI Mod Manager.exe#Windows x64" --title "ZZMI Mod Manager v1.0.0"
```

## Notes / known limitations

- GUI takes no CLI arguments; no `zzmi_mod_manager.py`.
- On Windows, stdout/stderr are reconfigured to UTF-8 with `errors='replace'`.
- UI strings are Chinese; fonts use `SimSun`.
