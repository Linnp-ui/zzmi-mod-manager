# 右键手动设置角色分类 — 设计 spec

日期：2026-12-03
状态：用户已选方案 A（抽出共享弹窗 helper，右键入口与启动确认入口复用）
范围：仅 `zzmi_mod_manager_gui.py` + `tests/test_auto_classify.py`。不改 README、exe、vbs、settings 结构、分类优先级。

## 背景与目标

当前只有「自动分类」和启动时对低置信度 Mod 的一次性确认弹窗；用户想随时手动指定或修改某个 Mod 的角色。手动结果必须持久保存并覆盖自动识别。

## 1. UI 入口

- 右键菜单在「★ 收藏」下方新增一项「设置角色分类…」。
- 点击后弹出 Combobox 对话框；样式与现有「未识别角色分类」一致（图标、居中、grab_set、modal 行为照旧）。
- 对话框标题「手动分类」；提示文案说明这是手动指定；`mod.display_name` 展示在提示下方。
- Combobox 选项 = `未分类/其他` + 已缓存官方角色名（`CHARACTERS_SETTINGS_KEY`，逐项 strip 并过滤空串），默认值为当前 `mod.character`；`state="readonly"`。
- 组头/空白处沿用现有判断，不弹菜单。

## 2. 共享弹窗 helper

- 把 `_prompt_uncertain_characters` 里「构建并展示选择弹窗」的部分抽成 `_ask_character(mod, title, prompt, on_save)`：保存时先销毁弹窗，再把选中的角色名回调给 `on_save`；取消不回调。保持现有非阻塞风格（不引入 `wait_window` 嵌套事件循环）。
- Combobox 默认值为传入 mod 的当前 `character`，选项 = `未分类/其他` + 官方角色名。
- `_prompt_uncertain_characters` 保持原有队列逻辑（`_prompted_uncertain`、逐个处理、保存后链式处理下一个），只把弹窗部分改为调用 helper。
- 右键新处理器 `_on_classify_menu` 用 `_menu_target`（base_name）在 `manager.list_mods()` 中定位 mod，调 helper 并把 `on_save` 接到 `_apply_character_choice`。

## 3. 持久化与分类优先级

- 保存一律走已有 `_apply_character_choice(mod, character)`：`set_character_override(base_name, character)` 写 `%APPDATA%\ZZMI Mod Manager\settings.json` 的 `character_overrides` → 更新 `mod.character` → `_refresh_list()` → 状态栏提示。
- `classify_mods` 现有优先级「人工覆盖 > hash > INI 投票 > 文件夹名」不做改动；override 以 `base_name` 为键，启用/禁用改名与重启后仍生效。
- 选「未分类/其他」即写入该值；不提供「恢复自动识别」入口（YAGNI，可手工编辑 settings.json 删除 override）。

## 4. 错误处理与兼容

- 不新增 I/O 路径或异常分支；设置写入失败仍沿用现有行为（异常冒泡由 Tk 回调打印，状态不变）。
- 不改动启动提醒、搜索、收藏、双击切换、分组渲染、滚动/选中保持、角色列表更新。

## 5. 测试与验证

- `tests/test_auto_classify.py` 新增 1 例：模拟 helper 返回选中角色后调用 `_on_classify_menu`，断言 `set_character_override` 被调用、`_apply_character_choice` 链路落盘且 `_refresh_list` 被调用。
- 验证：全量 `unittest`、`py_compile`、`git diff --check`；确认 settings.json 的 override 被写入。
