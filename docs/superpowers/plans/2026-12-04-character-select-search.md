# 角色选择弹窗搜索 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让共用的角色选择弹窗支持输入关键字即时过滤角色，保存时精确匹配归一到官方名、否则按原文保存。

**Architecture:** 全部改动集中在 `ModManagerGUI._ask_character`：Combobox 由 readonly 改为可输入，`<KeyRelease>` 回调按子串过滤 `values`；`on_ok` 在保存时做忽略大小写的精确匹配归一。持久化仍走既有 `_apply_character_choice`，不改 settings 结构与分类优先级。

**Tech Stack:** Python 3.14 标准库 Tkinter / ttk，`unittest` + `unittest.mock`。

---

### Task 1: 先写失败测试

**Files:**
- Modify: `tests/test_auto_classify.py`（在 `test_ask_character_preselects_current_and_calls_on_save` 之后、`test_prompt_uncertain_uses_shared_dialog_and_chains_next` 之前插入两个测试）

- [ ] **Step 1: 插入以下两个测试**

```python
    def test_ask_character_filters_choices_while_typing(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.root = MagicMock()
        mod = self.make_mod("weird", character="Yixuan")
        var = MagicMock()
        with patch.object(gui, "settings_path", return_value=self.settings), \
             patch.object(gui.tk, "Toplevel", return_value=MagicMock()), \
             patch.object(gui, "set_window_icon"), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "StringVar", return_value=var), \
             patch.object(gui.ttk, "Combobox") as combo, \
             patch.object(gui.ttk, "Button"):
            obj._ask_character(mod, "手动分类", "请选择该 Mod 的角色分类：",
                               lambda _: None)
        on_search = combo.bind.call_args.args[1]
        self.assertEqual(combo.bind.call_args.args[0], "<KeyRelease>")

        var.get.return_value = "  roxy  "
        on_search()
        combo.__setitem__.assert_called_with("values", ["Roxy Ifrita Pryce"])

        var.get.return_value = "zzz"
        on_search()
        combo.__setitem__.assert_called_with("values", [
            gui.UNCLASSIFIED, "Hoshimi Miyabi", "Roxy Ifrita Pryce",
            "Norma Hollowell", "Lucia Elowen", "Seed", "Yixuan"])

    def test_ask_character_save_normalizes_or_keeps_custom_text(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.root = MagicMock()
        mod = self.make_mod("weird", character="Yixuan")
        var = MagicMock()
        with patch.object(gui, "settings_path", return_value=self.settings), \
             patch.object(gui.tk, "Toplevel", return_value=MagicMock()), \
             patch.object(gui, "set_window_icon"), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "StringVar", return_value=var), \
             patch.object(gui.ttk, "Combobox"), \
             patch.object(gui.ttk, "Button") as button:
            saved = []
            obj._ask_character(mod, "手动分类", "请选择该 Mod 的角色分类：",
                               saved.append)
        on_ok = button.call_args.kwargs["command"]
        var.get.return_value = "  yixuan "
        on_ok()
        var.get.return_value = "  自定义角色  "
        on_ok()
        var.get.return_value = "   "
        on_ok()
        self.assertEqual(saved, ["Yixuan", "自定义角色", gui.UNCLASSIFIED])
```

- [ ] **Step 2: 运行测试确认失败**

Run: `& "C:\Users\13195\.local\bin\python.exe" -m unittest discover -s "C:\Users\13195\zzmi-mod-manager\tests" -p "test_auto_classify.py" -v`

Expected: 两个新测试 FAIL（`combo.bind` 未被调用 / `AssertionError`），其余原有测试 PASS。

---

### Task 2: 实现搜索并验证

**Files:**
- Modify: `zzmi_mod_manager_gui.py:1376-1388`（`_ask_character` 的 Combobox 与 `on_ok`）

- [ ] **Step 1: 替换 Combobox 与 on_ok 代码块**

把当前代码：

```python
        choice_var = tk.StringVar(value=mod.character or UNCLASSIFIED)
        ttk.Combobox(dialog, textvariable=choice_var, values=choices,
                     state="readonly", width=28).pack(padx=12, pady=(0, 12))

        def on_ok():
            selected = choice_var.get() or UNCLASSIFIED
            dialog.destroy()
            on_save(selected)
```

替换为：

```python
        choice_var = tk.StringVar(value=mod.character or UNCLASSIFIED)
        combo = ttk.Combobox(dialog, textvariable=choice_var, values=choices,
                             width=28)
        combo.pack(padx=12, pady=(0, 12))
        tk.Label(dialog, text="输入关键字可搜索角色", font=FONT_SMALL,
                 bg=COLORS["bg"], fg=COLORS["muted"]).pack(
                     anchor=tk.W, padx=12, pady=(0, 8))

        def on_search(_event=None):
            typed = choice_var.get().strip().lower()
            combo["values"] = [c for c in choices if typed in c.lower()] or choices

        combo.bind("<KeyRelease>", on_search)

        def on_ok():
            typed = choice_var.get().strip()
            selected = next((c for c in choices if c.lower() == typed.lower()),
                            typed or UNCLASSIFIED)
            dialog.destroy()
            on_save(selected)
```

说明：`choices` 构建代码保持不变；无匹配时 `or choices` 回退完整列表；`next(..., typed or UNCLASSIFIED)` 实现精确匹配归一 / 原文保存 / 空值回退。

- [ ] **Step 2: 运行测试确认通过**

Run: `& "C:\Users\13195\.local\bin\python.exe" -m unittest discover -s "C:\Users\13195\zzmi-mod-manager\tests" -p "test_auto_classify.py" -v`

Expected: 全部测试 PASS（含原有 `test_ask_character_preselects_current_and_calls_on_save`，其 `"Roxy"` 原文保存仍成立）。

- [ ] **Step 3: 全量验证**

Run: `& "C:\Users\13195\.local\bin\python.exe" -m unittest discover -s "C:\Users\13195\zzmi-mod-manager\tests" -v`

Run: `& "C:\Users\13195\.local\bin\python.exe" -m py_compile "C:\Users\13195\zzmi-mod-manager\zzmi_mod_manager_gui.py"`

Run: `git -C "C:\Users\13195\zzmi-mod-manager" diff --check`

Expected: 全部退出码 0，无输出/无报错。

- [ ] **Step 4: 提交**

```bash
git -C "C:\Users\13195\zzmi-mod-manager" add zzmi_mod_manager_gui.py tests/test_auto_classify.py
git -C "C:\Users\13195\zzmi-mod-manager" commit -m "feat: add type-to-filter search in character select dialog"
```

---

### 自我检查

- spec 第 1 节 UI 交互 → Task 2 Step 1；spec 第 2 节保存规则 → Task 2 Step 1 + Task 1 第二个测试；spec 第 4 节测试验证 → Task 1 + Task 2 Step 2/3。无遗漏。
- 无占位符；测试中的方法名 `_ask_character`、`on_ok`、`on_search`、`choices` 与实现一致。
