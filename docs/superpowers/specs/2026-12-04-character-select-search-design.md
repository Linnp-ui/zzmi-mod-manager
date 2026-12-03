# 角色选择弹窗搜索 — 设计 spec

日期：2026-12-04
状态：用户已确认方案（可输入 Combobox + 即时过滤）
范围：仅 `zzmi_mod_manager_gui.py` 的 `_ask_character` + `tests/test_auto_classify.py`。不改 settings 结构、分类优先级、其他 UI、README、exe。

## 背景与目标

手动分类与启动确认共用 `_ask_character` 弹窗，选项为 `未分类/其他` + 缓存的官方角色名，`state="readonly"`。角色多时只能滚动查找；目标是在该弹窗里输入关键字即可过滤角色，快速选中。

## 1. UI 交互

- Combobox 去掉 `state="readonly"`，变为可输入；保留下拉箭头、默认值（当前 `mod.character`）、宽度、图标、居中、`grab_set` modal 行为不变。
- 绑定 `<KeyRelease>`：对 `choice_var.get().strip()` 做忽略大小写的子串过滤，实时把 `values` 设为匹配项；无匹配时回退为完整列表，避免出现空下拉。
- Combobox 下加一行 `FONT_SMALL` / `COLORS["muted"]` 提示「输入关键字可搜索角色」，让功能可被发现。

## 2. 保存规则

- 点保存：`typed = choice_var.get().strip()`；若忽略大小写精确等于某个选项 → 保存该官方名（如 `yixuan` → `Yixuan`）；否则保存 `typed` 原文（支持自定义角色名）；`typed` 为空仍为 `UNCLASSIFIED`。
- `on_save` 回调与 `_apply_character_choice` 持久化链路（`character_overrides` → 更新 `mod.character` → `_refresh_list` → 状态栏）不变。

## 3. 错误处理与兼容

- 不新增 I/O 路径或异常分支。
- 共用 helper，手动分类与启动确认两处同时获得搜索能力；两处的标题、提示文案、回调逻辑不变。

## 4. 测试与验证

- `tests/test_auto_classify.py` 增 1–2 例：mock 触发 `<KeyRelease>` 回调，断言 `values` 被按输入过滤、无匹配时回退完整列表；断言保存时大小写不匹配的输入归一到官方名、自定义输入原文保存、空输入回退 `未分类/其他`。现有测试保持通过。
- 验证：全量 `unittest`、`py_compile`、`git diff --check`。
