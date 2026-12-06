# ZZMI Mod Manager

**中文** · [English](README.en.md)

独立 Tkinter GUI，用于管理 XXMI Launcher 中的 ZZMI（Zenless Zone Zero）mod。
GUI 入口 `zzmi_mod_manager_gui.py`，不带参数；另有纯标准库 CLI fallback `zzmi_mod_manager_simple.py`。

GitHub Release exe：[v1.5.0 / Windows x64](https://github.com/Linnp-ui/zzmi-mod-manager/releases/tag/v1.5.0)；本地 `ZZMI Mod Manager.exe`；GitHub asset `ZZMI.Mod.Manager.exe`。

v1.5.0 新增：工具栏窗口置顶开关（重启后恢复）；预览图下方「截图为预览图」按钮（截取当前活动窗口，可勾选不再提醒）；列表与详情面板滚动条在窄窗格下不再被遮挡。

### 运行环境

- Python 3.8+，需要 `tkinter`（本项目在 Python 3.14 测试）；截图预览功能需要 `Pillow`（已打包进 exe；源码运行时需 `pip install pillow`）。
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

窗口标题 `ZZMI Mod Manager`，约 `1100x840`；工具栏 **刷新** / **更新角色分类** / **多选模式** / **📌 置顶** + 搜索框。置顶状态写入 `settings.json`，重启后恢复。

#### 左侧 Mod 列表

- `ZZMI/Mods` 下所有目录显示为 `[启用] <name>` / `[禁用] <name>`。
- 按角色分组 `── <角色> (<count>) ──`；`未分类/其他` 最后；分组标题不可选。
- **双击** mod 行切换启用/禁用；**无确认弹窗**。
- **右键**可收藏 / 设置角色分类 / **删除 Mod**；删除会先弹确认框（列出名称，不可恢复），支持多选批量删除。
- **多选模式**：按钮切换；进入或退出时清空已选 Mod；普通点击累加选中，Ctrl/Shift 范围选择。
- 角色分类从 GameBanana 同步（含 Sunbringer 三个子角色：Eldreda / Lindverne / Dracaene Sunbringer），也可右键手动设置。
- 状态栏 `总计 / 启用 / 禁用`；操作结果 `已启用/已禁用`；删除显示 `已删除 N 项`；失败 `切换失败` / `失败: <名称>`。
- 刷新/切换后保留滚动位置与选择。

#### 右侧 Mod 信息

- 预览图来自 `<mod>/preview/`，第一个排序后 `.png/.gif/.ppm/.pgm`；约缩放 360px；否则提示。
- 预览图下方 **📷 截图为预览图**：确认后本窗口隐藏，3 秒内切到目标窗口，截取当前活动窗口保存为 `<mod>/preview/preview.png`；可勾选「以后不再提醒」（写入 `settings.json`）。
- `状态`, `文件夹`, `角色分类`, `大小`, `文件数`。
- **服饰/部件切换按键（仅展示）**：任意 `.ini` 的 `[Key*]`；显示 `section`, `key`+`back`, 来源；`key`+`back` 合并；`type`, `condition`, `$var = value` 仅用于合并/是否显示，**不显示**；`no_*`（含 `no_modifiers`）去掉，`/` 等按键保留；方向键 `↑↓←→`、鼠标键 `左键/右键/中键`；方向键条目最后；按 `section+key+type` 合并；无 `key`/`back`/`type`/`$var` 的条目跳过。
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
python -m pip install pyinstaller pillow
python -m PyInstaller --onefile --windowed --name "ZZMI Mod Manager" --hidden-import PIL.ImageGrab zzmi_mod_manager_gui.py
```

本环境 uv 管理 Python 时可用 `uvx pyinstaller ...`（PyInstaller 是 build 工具，不是项目运行依赖）。输出 `dist\ZZMI Mod Manager.exe`；`zzmi_mod_manager_simple.py` 打包。`dist/`, `build/`, `*.spec`, `*.exe` gitignore；exe 作为 release asset，不提交。`start_gui_hidden.vbs`（硬编码 `python.exe`+脚本路径）**未包含**进 repo/exe。

```powershell
git tag v1.5.0
git push origin v1.5.0
gh release create v1.5.0 "dist\ZZMI Mod Manager.exe#Windows x64" --title "ZZMI Mod Manager v1.5.0" --notes "窗口置顶开关、预览图截图、窄窗格滚动条修复"
```

当前 GitHub Release: https://github.com/Linnp-ui/zzmi-mod-manager/releases/tag/v1.5.0
asset: `ZZMI.Mod.Manager.exe`（GitHub 把空格改成点）。

### 注意 / 已知限制

- GUI 不带 CLI 参数；无 `zzmi_mod_manager.py`。
- Windows stdout/stderr UTF-8 `errors='replace'`。
- UI 中文；字体 `SimSun`。
- 未签名 exe；v1.5.0 已在本机用 PyInstaller 打包并核验 Pillow/ImageGrab 已打入；CI 构建流程同步更新，尚未在 CI 实跑。
- `backup_mods` 未接按钮；无 restore；`mod_description`/`mod_version`/`mod_author` 解析不显示；`condition`/`type`/`$var` 不显示。

### 测试

```powershell
python -m unittest discover -s tests -t . -v
```
