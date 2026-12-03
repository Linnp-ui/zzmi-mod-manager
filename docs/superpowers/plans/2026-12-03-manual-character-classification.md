# 右键手动设置角色分类 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让用户右键 Mod 即可随时手动指定/修改角色分类，结果持久保存并覆盖自动识别。

**Architecture:** 把现有「未识别角色分类」弹窗抽成共享 helper `_ask_character(mod, title, prompt, on_save)`（非阻塞回调风格），启动确认与新右键入口都复用它；保存统一走已有 `_apply_character_choice`，不改分类优先级与设置结构。

**Tech Stack:** Python 3.14 标准库 tkinter / ttk；unittest；仓库内 `C:\Users\13195\.local\bin\python.exe`。

Execution: 本会话内联执行（按会话目标直接推进，不另行询问）。

---

### Task 1: 先写失败测试

**Files:**
- Modify: `tests/test_auto_classify.py`

- [ ] **Step 1: 在 `AutoClassifyTest` 中追加以下三个测试（追加在 `test_apply_character_choice_saves_override_and_refreshes` 之后、`if __name__` 之前）**

```python
    def test_ask_character_preselects_current_and_calls_on_save(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.root = MagicMock()
        mod = self.make_mod("weird", character="Yixuan")
        dialog = MagicMock()
        var = MagicMock()
        var.get.return_value = "Roxy"
        with patch.object(gui, "settings_path", return_value=self.settings), \
             patch.object(gui.tk, "Toplevel", return_value=dialog), \
             patch.object(gui, "set_window_icon"), \
             patch.object(gui.tk, "Label"), \
             patch.object(gui.tk, "StringVar", return_value=var) as stringvar, \
             patch.object(gui.ttk, "Combobox") as combo, \
             patch.object(gui.ttk, "Button") as button:
            saved = []
            obj._ask_character(mod, "手动分类", "请选择该 Mod 的角色分类：", saved.append)
        self.assertEqual(stringvar.call_args.kwargs["value"], "Yixuan")
        values = combo.call_args.kwargs["values"]
        self.assertEqual(values[0], gui.UNCLASSIFIED)
        self.assertIn("Hoshimi Miyabi", values)
        button.call_args.kwargs["command"]()
        self.assertEqual(saved, ["Roxy"])

    def test_prompt_uncertain_uses_shared_dialog_and_chains_next(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj._prompted_uncertain = set()
        obj.root = MagicMock()
        obj.manager = MagicMock()
        mod = self.make_mod("weird")
        obj.manager.uncertain_mods = [mod]
        obj._ask_character = MagicMock()
        obj._apply_character_choice = MagicMock()
        obj._prompt_uncertain_characters()
        obj._ask_character.assert_called_once()
        obj._ask_character.call_args.args[-1]("Yixuan")
        obj._apply_character_choice.assert_called_once_with(mod, "Yixuan")
        obj.root.after.assert_called_once_with(0, obj._prompt_uncertain_characters)

    def test_classify_menu_opens_dialog_and_applies_choice(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj._menu_target = "weird"
        obj.manager = MagicMock()
        mod = self.make_mod("weird", character="Yixuan")
        obj.manager.list_mods.return_value = [mod]
        obj._ask_character = MagicMock()
        obj._apply_character_choice = MagicMock()
        obj._on_classify_menu()
        obj._ask_character.assert_called_once()
        obj._ask_character.call_args.args[-1]("Roxy")
        obj._apply_character_choice.assert_called_once_with(mod, "Roxy")
```

- [ ] **Step 2: 运行测试确认失败**

Run (repo root): `& "C:\Users\13195\.local\bin\python.exe" -m unittest tests.test_auto_classify -v`
Expected: 3 个新测试 FAIL（`ModManagerGUI` 没有 `_ask_character` / `_on_classify_menu`，`_prompt_uncertain_characters` 也未调用 helper）。

---

### Task 2: 抽出共享弹窗 helper 并改造启动确认

**Files:**
- Modify: `zzmi_mod_manager_gui.py`（替换 `_prompt_uncertain_characters` 整段，原 1275–1317 行）

- [ ] **Step 1: 用下面代码替换现有 `_prompt_uncertain_characters` 方法整段**

```python
    def _ask_character(self, mod: "Mod", title: str, prompt: str, on_save) -> None:
        """角色选择弹窗：保存时回调选中的角色名，取消不回调。"""
        dialog = tk.Toplevel(self.root)
        set_window_icon(dialog)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS["bg"])
        tk.Label(dialog, text=prompt, font=FONT_BODY,
                 bg=COLORS["bg"], fg=COLORS["text"]).pack(
                     anchor=tk.W, padx=12, pady=(12, 4))
        tk.Label(dialog, text=mod.display_name, font=FONT_TITLE,
                 bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor=tk.W, padx=12, pady=(0, 10))
        names = _read_settings().get(CHARACTERS_SETTINGS_KEY, [])
        if not isinstance(names, list):
            names = []
        choices = [UNCLASSIFIED] + [n.strip() for n in names
                                   if isinstance(n, str) and n.strip()]
        choice_var = tk.StringVar(value=mod.character or UNCLASSIFIED)
        ttk.Combobox(dialog, textvariable=choice_var, values=choices,
                     state="readonly", width=28).pack(padx=12, pady=(0, 12))

        def on_ok():
            selected = choice_var.get() or UNCLASSIFIED
            dialog.destroy()
            on_save(selected)

        ttk.Button(dialog, text="保存", style="Accent.TButton",
                   command=on_ok).pack(pady=(0, 10))
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() - dialog.winfo_reqwidth()) // 2
        y = (dialog.winfo_screenheight() - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")

    def _prompt_uncertain_characters(self) -> None:
        """低置信度 mod 逐个让用户确认一次，结果记入本地映射表。"""
        pending = [m for m in getattr(self.manager, "uncertain_mods", [])
                   if m.base_name not in self._prompted_uncertain]
        if not pending:
            return
        mod = pending[0]
        self._prompted_uncertain.add(mod.base_name)

        def on_save(selected: str):
            self._apply_character_choice(mod, selected)
            self.root.after(0, self._prompt_uncertain_characters)

        self._ask_character(mod, "未识别角色分类",
                            "无法自动识别角色，请选择该 Mod 的分类：", on_save)
```

- [ ] **Step 2: 运行测试确认启动确认相关用例通过，右键菜单用例仍失败**

Run: `& "C:\Users\13195\.local\bin\python.exe" -m unittest tests.test_auto_classify -v`
Expected: `test_ask_character_preselects_current_and_calls_on_save` 与 `test_prompt_uncertain_uses_shared_dialog_and_chains_next` PASS；`test_classify_menu_opens_dialog_and_applies_choice` FAIL（缺少 `_on_classify_menu`）。

---

### Task 3: 新增右键菜单入口并完成验证

**Files:**
- Modify: `zzmi_mod_manager_gui.py`（菜单创建处 958 行；`_on_favorite_menu` 之后 1129 行）

- [ ] **Step 1: 在右键菜单「★ 收藏」下方加一项**

将：
```python
        self.context_menu.add_command(label="★ 收藏", command=self._on_favorite_menu)
```
改为：
```python
        self.context_menu.add_command(label="★ 收藏", command=self._on_favorite_menu)
        self.context_menu.add_command(label="设置角色分类…", command=self._on_classify_menu)
```

- [ ] **Step 2: 在 `_on_favorite_menu` 方法之后插入新处理器**

```python
    def _on_classify_menu(self):
        base_name = self._menu_target
        if base_name is None:
            return
        mod = next((m for m in self.manager.list_mods()
                    if m.base_name == base_name), None)
        if mod is None:
            return

        def on_save(selected: str):
            self._apply_character_choice(mod, selected)

        self._ask_character(mod, "手动分类", "请选择该 Mod 的角色分类：", on_save)
```

- [ ] **Step 3: 全量测试 + 语法 + diff 检查**

Run:
```
cd 'C:\Users\13195\zzmi-mod-manager'
& "C:\Users\13195\.local\bin\python.exe" -m unittest discover -s tests -v
& "C:\Users\13195\.local\bin\python.exe" -m py_compile zzmi_mod_manager_gui.py
git diff --check
```
Expected: 全部测试 PASS；`py_compile` 无输出；`git diff --check` 无输出。

- [ ] **Step 4: 提交**

```bash
git add zzmi_mod_manager_gui.py tests/test_auto_classify.py docs/superpowers/specs/2026-12-03-manual-character-classification-design.md
git commit -m "feat: add right-click manual character classification"
```
