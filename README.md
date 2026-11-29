# ZZMI Mod Manager / ZZMI Mod Manager

**中文 | English**

Standalone Tkinter GUI for managing ZZMI (Zenless Zone Zero) mods in XXMI Launcher.
独立 Tkinter GUI，用于管理 XXMI Launcher 中的 ZZMI（绝区零）mod。

GitHub Release exe: [v1.0.0 / Windows x64](https://github.com/Linnp-ui/zzmi-mod-manager/releases/tag/v1.0.0)
GitHub Release exe：[v1.0.0 / Windows x64](https://github.com/Linnp-ui/zzmi-mod-manager/releases/tag/v1.0.0)

- **中文版**见下方 `## 中文`。
- **English** version below `## English`.
- GUI entry point / GUI 入口: `zzmi_mod_manager_gui.py`, no arguments / 不带参数。
- Separate stdlib-only CLI fallback / 独立标准库 CLI fallback: `zzmi_mod_manager_simple.py`.
- Windows exe / Windows 可执行文件: `ZZMI Mod Manager.exe` locally; GitHub asset `ZZMI.Mod.Manager.exe`.

---

## 中文

### 简介

独立 Tkinter GUI，用于管理 XXMI Launcher 中的 ZZMI（Zenless Zone Zero）mod。
GUI 入口 `zzmi_mod_manager_gui.py`，不带参数；另有纯标准库 CLI fallback `zzmi_mod_manager_simple.py`。

### 运行环境

- Python 3.8+，需要 `tkinter`（本项目在 Python 3.14 测试）；标准库 only，无外部 Python 依赖。
- 需要安装 XXMI Launcher；`<XXMI Launcher>/ZZMI/Mods` 必须存在。
- **修改 mod 前请关闭 XXMI Launcher**，避免文件锁导致重命名失败。
- 若使用可执行文件，**不需要 Python**；仍需 XXMI Launcher `ZZMI\Mods`，仍需关闭 XXMI Launcher。未签名 `.exe` 可能触发 Windows SmartScreen。

### 运行

源码运行：

```powershell
python zzmi_mod_manager_gui.py
```

或指定解释器：

```powershell
& "C:\Users\13195\.local\bin\python.exe" "zzmi_mod_manager_gui.py"
```

Windows exe（本地构建名 `ZZMI Mod Manager.exe`；GitHub Release asset 名 `ZZMI.Mod.Manager.exe`）：

```powershell
.\dist\ZZMI Mod Manager.exe
```

XXMI Launcher 路径自动探测顺序：

1. `%APPDATA%\XXMI Launcher`（若 `ZZMI` 存在）
2. `%LOCALAPPDATA%\XXMI Launcher`（若 `ZZMI` 存在）
3. `%APPDATA%\XXMI Launcher`（fallback；若 `ZZMI/Mods` 缺失抛 `FileNotFoundError`）

### 使用

窗口标题 `ZZMI Mod Manager`，约 `1100x840`；工具栏 **刷新** + **统计**。

#### 左侧 Mod 列表

- `ZZMI/Mods` 下所有目录显示为 `[启用] <name>` / `[禁用] <name>`。
- 按角色分组 `── <角色> (<count>) ──`；`未分类/其他` 最后；分组标题不可选。
- **双击** mod 行切换启用/禁用；**无确认弹窗**。
- 状态栏 `总计 / 启用 / 禁用`；操作结果 `已启用/已禁用`；失败 `切换失败`。
- 刷新/切换后保留滚动位置与选择。

#### 右侧 Mod 信息

- 预览图来自 `<mod>/preview/`，第一个排序后 `.png/.gif/.ppm/.pgm`；约缩放 360px；否则提示。
- `状态`, `文件夹`, `角色分类`, `大小`, `文件数`。
- **服饰/部件切换按键（仅展示）**：任意 `.ini` 的 `[Key*]`；显示 `section`, `key`+`back`, 来源；`key`+`back` 合并；`type`, `condition`, `$var = value` 仅用于合并/是否显示，**不显示**；`no_*` 去掉；方向键 `↑↓←→`；方向键条目最后；按 `section+key+type` 合并；无 `key`/`back`/`type`/`$var` 的条目跳过。
- 任意 `.ini` `[Constants]` `mod_name`, `mod_description`, `mod_version`, `mod_author`；`mod_name` 覆盖显示名；description/version/author **不显示**；INI 解析错误忽略。

### CLI fallback

`python zzmi_mod_manager_simple.py` 输出 quick mod list（`[启用]/[禁用]`, `Total/Enabled/Disabled`），**不修改 mod**。
`zzmi_mod_manager_gui.main()` 在 `FileNotFoundError` 时**同进程**调 `zzmi_mod_manager_simple.main()`（不是 `subprocess`），PyInstaller exe 不需要额外 `.py`。没有 `zzmi_mod_manager.py`；`zzmi_mod_manager_simple.py` 已包含。

### 启用/禁用如何工作

`ZZMI/Mods` 下重命名：

- 启用 `<name>`
- 禁用 `DISABLED_<name>`（已 `DISABLED` 开头算禁用；去掉 `DISABLED` + 前导 `_` 恢复名字）
- XXMI `d3dx.ini` 排除 `DISABLED*` 目录
- 重命名失败（如文件锁）`切换失败`；**关闭 XXMI Launcher**

### 备份

`ModManager.backup_mods()`（代码）把 `ZZMI/Mods` 复制到 `<XXMI Launcher>/Backups/mods_backup_YYYYMMDD_HHMMSS/Mods` 并写 `backup_info.json`。
**未接 GUI 按钮**；本脚本**无 restore**。

### 构建 Windows exe / GitHub Release

GitHub Releases 能托管 `.exe` asset；**不会**自动把 Python 打包成 exe。`.github/workflows/build.yml` 在 `windows-latest` 构建（`workflow_dispatch` 或 `v*` tag）并上传 `ZZMI-Mod-Manager-Windows` artifact。本地：

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name "ZZMI Mod Manager" zzmi_mod_manager_gui.py
```

本环境 uv 管理 Python 时可用 `uvx pyinstaller ...`（PyInstaller 是 build 工具，不是项目运行依赖）。输出 `dist\ZZMI Mod Manager.exe`；`zzmi_mod_manager_simple.py` 打包。`dist/`, `build/`, `*.spec`, `*.exe` gitignore；exe 作为 release asset，不提交。`start_gui_hidden.vbs`（硬编码 `python.exe`+脚本路径）**未包含**进 repo/exe。

```powershell
git tag v1.0.0
git push origin v1.0.0
gh release create v1.0.0 "dist\ZZMI Mod Manager.exe#Windows x64" --title "ZZMI Mod Manager v1.0.0"
```

GitHub Release: https://github.com/Linnp-ui/zzmi-mod-manager/releases/tag/v1.0.0
asset: `ZZMI.Mod.Manager.exe`（GitHub 把空格改成点）。

### 注意 / 已知限制

- GUI 不带 CLI 参数；无 `zzmi_mod_manager.py`。
- Windows stdout/stderr UTF-8 `errors='replace'`。
- UI 中文；字体 `SimSun`。
- 未签名 exe；未在本 README 重新验证 CI/运行 exe。
- `backup_mods` 未接按钮；无 restore；`mod_description`/`mod_version`/`mod_author` 解析不显示；`condition`/`type`/`$var` 不显示。

### 测试

```powershell
python -m unittest discover -s tests -t . -v
```

---

## English

### Overview

Standalone Tkinter GUI for managing ZZMI (Zenless Zone Zero) mods in XXMI Launcher.
GUI entry point `zzmi_mod_manager_gui.py`, no arguments; separate stdlib-only CLI fallback `zzmi_mod_manager_simple.py`.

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

Window title `ZZMI Mod Manager`, ~`1100x840`; toolbar **刷新** (refresh) + **统计** (stats).

#### Mod list (left)

- All directories under `ZZMI/Mods` shown as `[启用] <name>` / `[禁用] <name>`.
- Grouped by character (`── <角色> (<count>) ──`); `未分类/其他` last; group headers not selectable.
- **Double-click** a mod row to toggle; **no confirmation dialog**.
- Status bar `总计 / 启用 / 禁用`; `已启用/已禁用`; `切换失败` on failure.
- Scroll position and selection preserved.

#### Mod info (right)

- Preview from `<mod>/preview/`, first sorted `.png/.gif/.ppm/.pgm`, ~360px; otherwise a hint.
- `状态`, `文件夹`, `角色分类`, `大小`, `文件数`.
- **服饰/部件切换按键（仅展示）**: any `.ini` `[Key*]`; shows `section`, `key`+`back`, source; `key`+`back` combined; `type`, `condition`, `$var = value` used for merging/eligibility but **not displayed**; `no_*` stripped; arrows `↑↓←→`; arrow entries last; merged by `section+key+type`; entries with no `key`/`back`/`type`/`$var` skipped.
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
git tag v1.0.0
git push origin v1.0.0
gh release create v1.0.0 "dist\ZZMI Mod Manager.exe#Windows x64" --title "ZZMI Mod Manager v1.0.0"
```

Release: https://github.com/Linnp-ui/zzmi-mod-manager/releases/tag/v1.0.0
asset: `ZZMI.Mod.Manager.exe` (GitHub converts spaces to dots).

### Notes / known limitations

- GUI takes no CLI arguments; no `zzmi_mod_manager.py`.
- On Windows, stdout/stderr reconfigured UTF-8 `errors='replace'`.
- UI strings Chinese; fonts `SimSun`.
- Unsigned exe; this README does not re-verify CI or running exe.
- `backup_mods` not wired; no restore; `mod_description`/`mod_version`/`mod_author` parsed not displayed; `condition`/`type`/`$var` not displayed.

### Tests

```powershell
python -m unittest discover -s tests -t . -v
```
