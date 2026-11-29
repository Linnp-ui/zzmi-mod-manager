# Favorites In Category Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 取消独立的 `★ 收藏` 分组，改为收藏项在所属角色分类内置顶并显示 `★ ` 前缀。

**Architecture:** 只改两个文件。`grouped_mods` 先按搜索词过滤、再按角色分组，组内用稳定排序把收藏项放前面；`_update_listbox` 在收藏行的名称值前加 `★ `。行 iid、右键、双击、设置写盘逻辑均不变。

**Tech Stack:** Python 3.14 stdlib only (tkinter/ttk/unittest)，Windows。

Test command (always clear `LM_LICENSE_FILE`):

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
```

---

### Task 1: 分组逻辑改为组内收藏置顶

**Files:**
- Modify: `zzmi_mod_manager_gui.py` (`grouped_mods`)
- Test: `tests/test_search_favorites.py` (`SearchGroupingTest`)

- [ ] **Step 1: 更新测试（RED）**

把 `tests/test_search_favorites.py` 中 `test_grouping_puts_favorites_first_without_duplicates` 与 `test_grouping_filters_before_grouping` 替换为：

```python
    def test_grouping_puts_favorites_first_within_own_character(self):
        fav = self.make_mod("Fav", "Vivian", "fav")
        plain = self.make_mod("Plain", "Vivian", "plain")
        other = self.make_mod("Other", "未分类/其他", "other")
        groups = gui.grouped_mods([other, plain, fav], {"fav"}, "")
        self.assertEqual([c for c, _ in groups], ["Vivian", "未分类/其他"])
        self.assertEqual(groups[0][1], [fav, plain])
        self.assertEqual(groups[1][1], [other])

    def test_grouping_filters_before_grouping_and_keeps_favorite_in_role(self):
        fav = self.make_mod("Fav", "Vivian", "fav")
        plain = self.make_mod("Plain", "Vivian", "plain")
        groups = gui.grouped_mods([fav, plain], {"fav"}, "fav")
        self.assertEqual(groups, [("Vivian", [fav])])
```

并新增一条：

```python
    def test_grouping_pins_favorites_per_character_without_cross_grouping(self):
        fav_a = self.make_mod("FavA", "Vivian", "fav_a")
        plain_a = self.make_mod("PlainA", "Vivian", "plain_a")
        fav_b = self.make_mod("FavB", "Sigrid", "fav_b")
        plain_b = self.make_mod("PlainB", "Sigrid", "plain_b")
        groups = gui.grouped_mods([plain_a, fav_b, plain_b, fav_a], {"fav_a", "fav_b"}, "")
        self.assertEqual(groups, [("Sigrid", [fav_b, plain_b]), ("Vivian", [fav_a, plain_a])])
```

- [ ] **Step 2: 运行测试确认 RED**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest tests.test_search_favorites.SearchGroupingTest -v
```

Expected: 3 FAIL（旧实现仍产生 `★ 收藏` 组）。

- [ ] **Step 3: 改 `grouped_mods`**

整段替换为：

```python
def grouped_mods(mods: List[Mod], favorites: Set[str], query: str = "") -> List[Tuple[str, List[Mod]]]:
    """返回 [(角色, mods)]：每个角色组内收藏项置顶，稳定排序，无重复。"""
    matched = [m for m in mods if mod_matches_query(m, query)]
    groups: Dict[str, List[Mod]] = {}
    for mod in matched:
        groups.setdefault(mod.character or "未分类/其他", []).append(mod)
    result: List[Tuple[str, List[Mod]]] = []
    for char in sorted(groups, key=lambda c: (1 if c == "未分类/其他" else 0, c)):
        members = groups[char]
        starred = [m for m in members if m.base_name in favorites]
        rest = [m for m in members if m.base_name not in favorites]
        result.append((char, starred + rest))
    return result
```

- [ ] **Step 4: 运行测试确认 GREEN**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
```

Expected: 48 tests OK（原 47 + 1 新；另 2 条改写后通过）。

- [ ] **Step 5: 提交**

```bash
git add zzmi_mod_manager_gui.py tests/test_search_favorites.py
git commit -m "feat: pin favorites inside their character group"
```

---

### Task 2: 收藏行显示 `★ ` 前缀

**Files:**
- Modify: `zzmi_mod_manager_gui.py` (`_update_listbox`)
- Test: `tests/test_search_favorites.py` (`GuiWiringTest`)

- [ ] **Step 1: 更新渲染测试（RED）**

把 `test_update_listbox_renders_favorites_group_first` 整体替换为：

```python
    def test_update_listbox_marks_favorite_with_star_inside_character_group(self):
        obj = self.make_gui()
        obj.favorites = {"fav"}
        obj.search_var.get.return_value = ""
        fav = SimpleNamespace(name="fav", display_name="Alice", character="Vivian",
                              is_enabled=True, base_name="fav")
        plain = SimpleNamespace(name="plain", display_name="Plain", character="Vivian",
                                is_enabled=False, base_name="plain")
        obj.manager.list_mods.return_value = [plain, fav]
        inserts = []
        obj.mod_tree.insert.side_effect = lambda *args, **kwargs: inserts.append(kwargs)
        obj._update_listbox()
        self.assertEqual([i["iid"] for i in inserts], ["group:Vivian", "fav", "plain"])
        self.assertEqual(inserts[0]["values"], ("Vivian (2)", ""))
        self.assertEqual(inserts[0]["tags"], ("group",))
        self.assertEqual(inserts[1]["image"], obj.dot_enabled)
        self.assertEqual(inserts[1]["values"], ("★ Alice", "Vivian"))
        self.assertEqual(inserts[2]["image"], obj.dot_disabled)
        self.assertEqual(inserts[2]["values"], ("Plain", "Vivian"))
        self.assertEqual(obj.mod_row_name["fav"], "fav")
```

- [ ] **Step 2: 运行测试确认 RED**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest tests.test_search_favorites.GuiWiringTest -v
```

Expected: FAIL（`inserts[1]["values"]` 为 `("Alice", "Vivian")`，无 `★ `）。

- [ ] **Step 3: 给收藏行名称加前缀**

在 `_update_listbox` 的 mod 行插入中，把 `values=(mod.display_name, mod.character or "未分类/其他")` 改为：

```python
                    values=(("★ " if mod.base_name in self.favorites else "") + mod.display_name,
                            mod.character or "未分类/其他"),
```

不改动其他行、iid 映射、滚动/选中保持逻辑。

- [ ] **Step 4: 运行测试确认 GREEN**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
C:\Users\13195\.local\bin\python.exe -m py_compile zzmi_mod_manager_gui.py
git diff --check
```

Expected: 48 tests OK；编译与 diff 检查干净。

- [ ] **Step 5: 真实 Tk 自检**

运行一个临时脚本（不入库）：创建 `ModManagerGUI`，设 `app.favorites = {"velina_lune_bride_fix"}` 后调 `_update_listbox()`，断言 Velina 组内首行 iid 为该 mod 且 `values[0].startswith("★ ")`；再设 `app.search_var.set("velina")` 调 `_on_search_changed()`，断言状态栏仍为 `匹配: 3 / 总计: 32`。

- [ ] **Step 6: 提交**

```bash
git add zzmi_mod_manager_gui.py tests/test_search_favorites.py
git commit -m "feat: mark favorites with star in list"
```

---

## Spec coverage

| Spec 章节 | 任务 |
| --- | --- |
| 1 分组逻辑 | Task 1 |
| 2 显示与 `★ ` 前缀 | Task 2 |
| 3 错误处理与兼容 | 两任务均不改写盘/右键/双击/提醒 |
| 4 测试 | Task 1/2 的 TDD 步骤 + Task 2 Step 5 真实 Tk 自检 |
