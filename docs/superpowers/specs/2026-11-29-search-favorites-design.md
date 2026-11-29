# 搜索 + 收藏 — 设计 spec

日期：2026-11-29
状态：已批准（对话中逐节确认）
范围：仅 `zzmi_mod_manager_gui.py` + `tests/`（新增 `tests/test_search_favorites.py`）。不改 README、exe、vbs、`zzmi_mod_manager_simple.py`。

## 背景与目标

日常操作效率痛点：mod 变多后靠滚动找费劲，常用 mod 没有固定入口。目标：

1. 列表上方搜索框，实时按**显示名 + 角色**过滤。
2. 右键菜单收藏/取消收藏，列表顶部固定 `── ★ 收藏 (n) ──` 分组。

非目标（YAGNI，本次不做）：批量启用禁用、按作者/描述搜索、列式 UI（Treeview）、配置拆模块。

## 1. 配置数据（settings.json）

路径：`%APPDATA%\ZZMI Mod Manager\settings.json`（无 `APPDATA` 时回退 `Path.home()/AppData/Roaming/...`，沿用现状）。

```json
{
  "show_startup_reminder": true,
  "favorite_mods": ["base_folder_name"]
}
```

- 函数改名 `reminder_settings_path` → `settings_path`（常量 `REMINDER_APP_NAME` / `REMINDER_SETTINGS_KEY` 不动，新增 `FAVORITE_SETTINGS_KEY = "favorite_mods"`）。
- **`set_startup_reminder_enabled` 改为读-合并-写**：只改 `show_startup_reminder`，保留其他键。现状整文件覆写会在勾选「以后不再提醒」时清空收藏 —— 必须修。
- 新增：
  - `favorite_mods(settings_path=None) -> set[str]`：文件缺失 / JSON 坏 / 非 dict → 空集合；`favorite_mods` 键的值非 list → 忽略（空集合），list 中只取字符串元素。
  - `set_mod_favorite(name: str, favorite: bool, settings_path=None) -> None`：读-合并-写；写失败（含 `mkdir`/`os.replace`/`json.dump`）原样抛出，不吞。
- 原子写沿用：tmp 文件 + `os.replace`。
- 收藏键 = 去掉 `DISABLED_` 前缀后的文件夹名（与启用/禁用切换使用的同一套名字逻辑），不用显示名 `mod_name`：mod 显示名变化不影响收藏。

## 2. 搜索过滤

- 搜索框：工具栏行尾 `tk.Entry`，绑定 `tk.StringVar` + `<KeyRelease>` → 调 `_update_listbox()`。
- 匹配：`q = query.strip().lower()`；`q in mod._get_display_name().lower()` 或 `q in character.lower()`；空查询匹配全部。匹配逻辑抽成可测纯函数（如 `mod_matches_query(mod, q) -> bool`）。
- 分组规则（`_update_listbox`）：
  1. `── ★ 收藏 (n) ──` 在最前，只列**匹配当前查询**的收藏；收藏集合为空或匹配数为 0 时不显示该空组。
  2. 其余角色组只列**非收藏且匹配**的 mod → 每个 mod 在列表中只出现一次。
  3. 组头计数 = 过滤后数量。
  4. 无匹配 → 列表为空（不加占位行）。
- 状态栏：搜索词非空时显示 `匹配 n / 总计 m`；搜索词清空后恢复现状文案。
- 过滤后：选中项仍存在 → 保持选中；不存在 → 清空选择（复用 `_select_mod_by_name` / 现有选择保持逻辑）。双击切换、滚动位置保持逻辑零改动。

## 3. 右键收藏

- listbox 绑定 `<Button-3>`：
  - 命中**组头行或空白** → 不弹菜单。
  - 命中 **mod 行**：若该行不在当前选中集，先选中它；弹 `tk.Menu`，光标处 `post`。菜单唯一一项按当前状态显示 `★ 收藏` 或 `★ 取消收藏`。
- 动作顺序：**先 `set_mod_favorite(...)` 写盘 → 成功才更新内存收藏集合并 `_update_listbox()`**；写失败 → 状态栏 `收藏保存失败: <异常信息>`，内存不变、列表不刷新、程序不崩。
- 不改单击选中、双击切换启用/禁用行为。

## 4. 错误处理

| 场景 | 行为 |
| --- | --- |
| 配置读失败（文件缺失/坏 JSON） | 提醒默认 true；收藏默认空集合 |
| 收藏/提醒写失败 | 弹窗/菜单动作处向上抛或状态栏提示；不出现假成功 |
| mod 切换失败（文件锁） | 沿用现有 `切换失败` |
| 启动提醒弹窗 | 行为零改动，现有测试守护 |

## 5. 测试（TDD）

`tests/test_search_favorites.py`（新增）：

- 配置：`favorite_mods` 缺文件/坏 JSON/非 dict → 空集合；round trip（存→读一致）；`set_mod_favorite` 增、删；**`set_startup_reminder_enabled(False)` 后 `favorite_mods` 保留**（回归关键，也测反向：设收藏不丢提醒键）。
- 过滤：`mod_matches_query` 大小写不敏感、匹配名、匹配角色、空串匹配、不匹配。
- 分组：收藏置顶且不重复出现在角色组、计数为过滤后数量、无匹配为空列表（对可测的纯函数/小组件函数断言，GUI 部分沿用 mock 手法）。
- 右键：命中 mod 行弹菜单并按状态显示文案；收藏动作成功 → 写盘+刷新；写失败 → 状态栏提示且不刷新（mock）。
- 全量回归：现有 21 测试 + 新测试全绿（`LM_LICENSE_FILE='' python -m unittest discover -s tests -t .`），`py_compile` 干净。

## 验收标准

1. 输入字符即实时过滤，匹配显示名或角色，大小写不敏感。
2. 右键 mod 行可收藏/取消；收藏出现在列表最顶部★分组，且不与角色分组重复。
3. 勾选「以后不再提醒」后收藏仍在；反之亦然。
4. 写配置失败时状态栏可见错误，无假成功，程序不崩。
5. 双击切换、滚动/选择保持、启动提醒行为与现状一致（回归测试通过）。
