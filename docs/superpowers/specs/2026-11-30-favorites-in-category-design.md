# 收藏项在所属角色分类内置顶 — 设计 spec

日期：2026-11-30
状态：已批准（用户确认「收藏之后在自己分类置顶，不是额外开一个收藏分类」+ 选「名称前加 ★」）
范围：仅 `zzmi_mod_manager_gui.py` + `tests/test_search_favorites.py`。不改 README、exe、vbs、settings 结构。

## 背景与目标

当前收藏会单独占一个 `★ 收藏` 分组置顶。用户希望改为：收藏项留在自己的角色分类里，但在该分类内部排到最前面；同时保留一个可见的收藏标记。

## 1. 分组逻辑（`grouped_mods`）

- 先按搜索词过滤（逻辑不变，仍匹配显示名 + 角色）。
- 按 `mod.character or "未分类/其他"` 分组，`未分类/其他` 仍排最后，其余按角色名排序。
- **每个角色组内**：收藏项（`mod.base_name in favorites`）排在前面，非收藏项在后，各自内部保持原来的相对顺序（稳定排序）。
- 不再产生 `★ 收藏` 组；每个 mod 仍只出现一次；空组不返回。
- 删除旧逻辑中 `starred` / `rest` 的全局拆分。

## 2. 列表显示（`_update_listbox`）

- mod 行的名称列：收藏项显示 `"★ " + mod.display_name`，非收藏项显示 `mod.display_name`。
- 组头仍显示 `角色名 (数量)`，不再有 `★ 收藏`。
- 行 iid 仍是 `mod.name`；`mod_row_index` / `mod_row_name` 映射不变；右键收藏、双击切换仍按 iid 解析 mod，收藏写盘键仍是 `mod.base_name`。
- 搜索匹配仍基于原始 `display_name` 和角色，不带 `★`（输入 `★` 不会命中，接受此限制）。
- 状态栏 `匹配 n / 总计 m` 计数逻辑不变（仍为各分组长度之和）。

## 3. 错误处理与兼容

- 无新增 I/O，无新增错误路径；收藏写失败仍沿用「先写盘、成功后才更新内存并刷新；失败则状态栏报错且状态不变」。
- 启动提醒、设置文件结构、右键菜单、双击切换、滚动/选中保持全部不变。

## 4. 测试

- 更新 `SearchGroupingTest`：
  - 不再断言 `★ 收藏` 组；改为断言同一角色组里收藏项排在最前、非收藏在后、无重复。
  - 搜索过滤测试改为期望收藏项留在角色组内。
- 更新 `GuiWiringTest.test_update_listbox_renders_favorites_group_first`：首行是 `group:Vivian`，收藏行 iid `fav` 且 values 为 `("★ Alice", "Vivian")`，非收藏行无 `★`。
- 新增一条测试：跨多个角色时，每个角色的收藏各自置顶，且收藏项不会出现在其他角色组。
- 验证：全量 unittest、`py_compile`、`git diff --check`、真实 Tk 进程内自检（搜索 + 分组渲染）。
