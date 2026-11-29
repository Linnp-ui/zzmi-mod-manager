# 搜索 + 收藏 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 给 Mod 列表加快搜（显示名/角色，实时过滤）和右键收藏（顶部★分组），并保证写设置时不互相覆盖。

**Architecture:** 单文件扩展 `zzmi_mod_manager_gui.py`：配置层读-合并-写同一份 `settings.json`；纯函数 `mod_matches_query` / `grouped_mods` 负责过滤分组；`ModManagerGUI` 只做接线（搜索框、右键菜单、状态栏）。不改 CLI、README、exe/vbs。

**Tech Stack:** Python 3.8+ 标准库（tkinter / json / unittest.mock）。

**Worktree:** `C:\Users\13195\zzmi-mod-manager\.worktrees\feature-search-favorites`，分支 `feature/search-favorites`，base `b68bfb7`。

**测试命令（所有任务统一）:**
```powershell
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
```
> `LM_LICENSE_FILE` 在本机长 49169 字符，`patch.dict` 恢复时会抛 `ValueError: environment variable is longer than 32767 characters` —— 属环境问题，命令前必须清空。测试输出里的 `Error: no XXMI ...` 来自 `test_gui_fallback`，不是失败。

---

### Task 1: 配置层——读合并写 + 收藏读写

**Files:**
- Modify `zzmi_mod_manager_gui.py`（常量、设置函数区、typing import）
- Modify `tests/test_startup_reminder.py`（3 处 `reminder_settings_path` → `settings_path`）
- Create `tests/test_search_favorites.py`

- [ ] **Step 1: 写失败测试**

创建 `tests/test_search_favorites.py`：

```python
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import zzmi_mod_manager_gui as gui


class SettingsMergeTest(unittest.TestCase):
    def test_favorites_default_empty_when_file_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(gui.favorite_mods(Path(d) / "settings.json"), set())

    def test_favorites_default_empty_when_json_bad(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            p.write_text("{bad", encoding="utf-8")
            self.assertEqual(gui.favorite_mods(p), set())

    def test_set_favorite_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            gui.set_mod_favorite("foo", True, p)
            self.assertEqual(gui.favorite_mods(p), {"foo"})
            gui.set_mod_favorite("foo", False, p)
            self.assertEqual(gui.favorite_mods(p), set())

    def test_set_reminder_preserves_favorites(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            gui.set_mod_favorite("foo", True, p)
            gui.set_startup_reminder_enabled(False, p)
            self.assertEqual(gui.favorite_mods(p), {"foo"})
            self.assertFalse(gui.startup_reminder_enabled(p))

    def test_set_favorite_preserves_reminder(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            gui.set_startup_reminder_enabled(False, p)
            gui.set_mod_favorite("bar", True, p)
            self.assertFalse(gui.startup_reminder_enabled(p))
            self.assertEqual(gui.favorite_mods(p), {"bar"})

    def test_non_list_favorites_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "settings.json"
            p.write_text(json.dumps({"favorite_mods": "foo"}), encoding="utf-8")
            self.assertEqual(gui.favorite_mods(p), set())
```

- [ ] **Step 2: 跑测试看 RED**

Run: `$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest tests.test_search_favorites -v`
Expected: 6 个 `AttributeError: module 'zzmi_mod_manager_gui' has no attribute 'favorite_mods'`（或 `set_mod_favorite`）

- [ ] **Step 3: 实现配置层**

`zzmi_mod_manager_gui.py` 第 15 行：`from typing import Dict, List, Optional, Tuple` → `from typing import Dict, List, Optional, Set, Tuple`

第 36 行常量下新增一行：`FAVORITE_SETTINGS_KEY = "favorite_mods"`

把第 39–65 行的三个函数整体替换为：

```python
def settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / REMINDER_APP_NAME / "settings.json"
    return Path.home() / "AppData" / "Roaming" / REMINDER_APP_NAME / "settings.json"


def _read_settings(path_override: Optional[Path] = None) -> dict:
    path = Path(path_override) if path_override is not None else settings_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_settings(path_override: Optional[Path], data: dict) -> None:
    path = Path(path_override) if path_override is not None else settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def startup_reminder_enabled(path_override: Optional[Path] = None) -> bool:
    return _read_settings(path_override).get(REMINDER_SETTINGS_KEY, True) is not False


def set_startup_reminder_enabled(enabled: bool, path_override: Optional[Path] = None) -> None:
    data = _read_settings(path_override)
    data[REMINDER_SETTINGS_KEY] = bool(enabled)
    _write_settings(path_override, data)


def favorite_mods(path_override: Optional[Path] = None) -> Set[str]:
    value = _read_settings(path_override).get(FAVORITE_SETTINGS_KEY, [])
    if not isinstance(value, list):
        return set()
    return {name for name in value if isinstance(name, str)}


def set_mod_favorite(name: str, favorite: bool, path_override: Optional[Path] = None) -> None:
    data = _read_settings(path_override)
    current = favorite_mods(path_override)
    if favorite:
        current.add(name)
    else:
        current.discard(name)
    data[FAVORITE_SETTINGS_KEY] = sorted(current)
    _write_settings(path_override, data)
```

`tests/test_startup_reminder.py`：把 3 处 `gui.reminder_settings_path` 改成 `gui.settings_path`（第 49、68、70 行），必须改，否则 patch 的是不存在的属性。

- [ ] **Step 4: 跑全套测试看 GREEN**

Run: 统一测试命令
Expected: 27 tests OK（原 21 + 新 6）

- [ ] **Step 5: 提交**

```bash
git add zzmi_mod_manager_gui.py tests/test_search_favorites.py tests/test_startup_reminder.py
git commit -m "feat: share settings.json between reminder and favorites"
```

---

### Task 2: 纯函数——匹配与分组 + Mod.base_name

**Files:**
- Modify `zzmi_mod_manager_gui.py`（`mod_base_name`、纯函数、`Mod.__init__`）
- Modify `tests/test_search_favorites.py`

- [ ] **Step 1: 写失败测试**

追加到 `tests/test_search_favorites.py`：

```python
class SearchGroupingTest(unittest.TestCase):
    def make_mod(self, name, character="Role", base_name=None):
        return SimpleNamespace(
            display_name=name,
            character=character,
            base_name=base_name if base_name is not None else name,
        )

    def test_mod_base_name_strips_disabled_prefix(self):
        self.assertEqual(gui.mod_base_name("DISABLED_foo"), "foo")
        self.assertEqual(gui.mod_base_name("foo"), "foo")

    def test_matches_query_is_case_insensitive_on_name_and_character(self):
        mod = self.make_mod("Alice Outfit", "Vivian")
        self.assertTrue(gui.mod_matches_query(mod, "alice"))
        self.assertTrue(gui.mod_matches_query(mod, "VIVIAN"))
        self.assertTrue(gui.mod_matches_query(mod, "  Alice  "))
        self.assertTrue(gui.mod_matches_query(mod, ""))
        self.assertFalse(gui.mod_matches_query(mod, "nope"))

    def test_grouping_puts_favorites_first_without_duplicates(self):
        fav = self.make_mod("Fav", "Vivian", "fav")
        same_role = self.make_mod("Plain", "Vivian", "plain")
        other = self.make_mod("Other", "未分类/其他", "other")
        groups = gui.grouped_mods([other, same_role, fav], {"fav"}, "")
        self.assertEqual([c for c, _ in groups], ["★ 收藏", "Vivian", "未分类/其他"])
        self.assertEqual(groups[0][1], [fav])
        self.assertEqual(groups[1][1], [same_role])
        self.assertEqual(groups[2][1], [other])

    def test_grouping_filters_before_grouping(self):
        fav = self.make_mod("Fav", "Vivian", "fav")
        plain = self.make_mod("Plain", "Vivian", "plain")
        groups = gui.grouped_mods([fav, plain], {"fav"}, "fav")
        self.assertEqual(groups, [("★ 收藏", [fav])])

    def test_grouping_no_match_or_empty_favorites(self):
        mods = [self.make_mod("Plain", "Vivian", "plain")]
        self.assertEqual(gui.grouped_mods(mods, set(), ""), [("Vivian", mods)])
        self.assertEqual(gui.grouped_mods(mods, set(), "zzz"), [])
```

- [ ] **Step 2: 跑测试看 RED**

Run: `$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest tests.test_search_favorites -v`
Expected: 5 个 `AttributeError`（`mod_base_name` / `mod_matches_query` / `grouped_mods` 不存在）

- [ ] **Step 3: 实现纯函数**

在 `zzmi_mod_manager_gui.py` 的 `class Mod` 结束后、`class ModManager` 开始前插入（`Mod` 必须先定义，注解才不会 NameError）：

```python
def mod_base_name(name: str) -> str:
    """禁用文件夹名 → 基础名（收藏键，与启用/禁用同名逻辑）"""
    return name.replace("DISABLED", "").lstrip("_").strip()


def mod_matches_query(mod, query: str) -> bool:
    q = query.strip().lower()
    if not q:
        return True
    return q in mod.display_name.lower() or q in mod.character.lower()


def grouped_mods(mods: List[Mod], favorites: Set[str], query: str = "") -> List[Tuple[str, List[Mod]]]:
    """返回 [(分组名, mods)]：★收藏在最前且不与角色组重复。"""
    matched = [m for m in mods if mod_matches_query(m, query)]
    starred = [m for m in matched if m.base_name in favorites]
    rest = [m for m in matched if m.base_name not in favorites]
    groups: Dict[str, List[Mod]] = {}
    for mod in rest:
        groups.setdefault(mod.character or "未分类/其他", []).append(mod)
    result: List[Tuple[str, List[Mod]]] = []
    if starred:
        result.append(("★ 收藏", starred))
    for char in sorted(groups, key=lambda c: (1 if c == "未分类/其他" else 0, c)):
        result.append((char, groups[char]))
    return result
```

> 注：必须放在 `class Mod` 之后，因为 `grouped_mods` 的注解引用 `Mod`。

`Mod.__init__` 中 `self.name = path.name` 后新增一行：

```python
        self.base_name = mod_base_name(self.name)
```

- [ ] **Step 4: 跑测试看 GREEN**

Run: 统一测试命令
Expected: 32 tests OK（27 + 5）

- [ ] **Step 5: 提交**

```bash
git add zzmi_mod_manager_gui.py tests/test_search_favorites.py
git commit -m "feat: add search filter and favorite grouping helpers"
```

---

### Task 3: GUI 接线——搜索框、右键菜单、状态栏

**Files:**
- Modify `zzmi_mod_manager_gui.py`（`ModManagerGUI.__init__` / `_create_widgets` / `_refresh_list` / `_update_listbox`，新增 `_update_status` / `_set_favorite` / `_on_right_click`）
- Modify `tests/test_search_favorites.py`

- [ ] **Step 1: 写失败测试**

追加到 `tests/test_search_favorites.py`（顶部补 `from unittest.mock import MagicMock, patch`）：

```python
class GuiWiringTest(unittest.TestCase):
    def make_gui(self):
        gui_obj = object.__new__(gui.ModManagerGUI)
        gui_obj.favorites = set()
        gui_obj.selected_mod = None
        gui_obj.mod_row_index = {}
        gui_obj.mod_row_name = {}
        gui_obj.mod_listbox = MagicMock()
        gui_obj.mod_listbox.yview.return_value = (0.0, 1.0)
        gui_obj.manager = MagicMock()
        gui_obj.status_var = MagicMock()
        gui_obj.search_var = MagicMock()
        gui_obj.search_var.get.return_value = ""
        gui_obj.root = MagicMock()
        gui_obj._update_detail_panel = MagicMock()
        return gui_obj

    def test_set_favorite_success_updates_memory_and_list(self):
        obj = self.make_gui()
        obj._update_listbox = MagicMock()
        with patch.object(gui, "set_mod_favorite") as save:
            obj._set_favorite("foo", True)
        save.assert_called_once_with("foo", True)
        self.assertEqual(obj.favorites, {"foo"})
        obj._update_listbox.assert_called_once_with()
        with patch.object(gui, "set_mod_favorite") as save:
            obj._set_favorite("foo", False)
        self.assertEqual(obj.favorites, set())

    def test_set_favorite_write_failure_keeps_state_and_reports(self):
        obj = self.make_gui()
        obj._update_listbox = MagicMock()
        with patch.object(gui, "set_mod_favorite", side_effect=OSError("read-only")):
            obj._set_favorite("foo", True)
        self.assertEqual(obj.favorites, set())
        obj._update_listbox.assert_not_called()
        obj.status_var.set.assert_called_once_with("收藏保存失败: read-only")

    def test_right_click_mod_shows_toggle_menu(self):
        obj = self.make_gui()
        obj.mod_listbox.nearest.return_value = 3
        obj.mod_row_name[3] = "DISABLED_foo"
        mod = SimpleNamespace(base_name="foo")
        obj.manager.get_mod.return_value = mod
        obj._select_mod_by_name = MagicMock()
        event = SimpleNamespace(y=40, x_root=100, y_root=200)
        with patch.object(gui.tk, "Menu") as menu_cls:
            menu = menu_cls.return_value
            obj._on_right_click(event)
        obj._select_mod_by_name.assert_called_once_with("DISABLED_foo")
        menu.add_command.assert_called_once()
        self.assertEqual(menu.add_command.call_args.kwargs["label"], "★ 收藏")
        menu.post.assert_called_once_with(100, 200)

    def test_right_click_header_opens_nothing(self):
        obj = self.make_gui()
        obj.mod_listbox.nearest.return_value = 0
        with patch.object(gui.tk, "Menu") as menu_cls:
            obj._on_right_click(SimpleNamespace(y=5, x_root=1, y_root=2))
        menu_cls.assert_not_called()

    def test_update_listbox_renders_favorites_group_first(self):
        obj = self.make_gui()
        obj.favorites = {"fav"}
        obj.search_var.get.return_value = ""
        fav = SimpleNamespace(name="fav", display_name="Alice", character="Vivian", is_enabled=True,
                              base_name="fav")
        plain = SimpleNamespace(name="plain", display_name="Plain", character="Vivian", is_enabled=False,
                                base_name="plain")
        obj.manager.list_mods.return_value = [plain, fav]
        inserts = []
        obj.mod_listbox.insert.side_effect = lambda end, text: inserts.append(text)
        obj._update_listbox()
        self.assertEqual(inserts[0], "── ★ 收藏 (1) ──")
        self.assertEqual(inserts[1], "[启用] Alice")
        self.assertEqual(inserts[2], "── Vivian (1) ──")
        self.assertEqual(inserts[3], "[禁用] Plain")
```

- [ ] **Step 2: 跑测试看 RED**

Run: `$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest tests.test_search_favorites -v`
Expected: 5 个 `AttributeError`（`_set_favorite` / `_on_right_click` 等不存在）

- [ ] **Step 3: 接线**

`ModManagerGUI.__init__`（约 495 行）：`self.mod_row_name: Dict[int, str] = {}` 后新增：

```python
        self.favorites: Set[str] = favorite_mods()
```

`_create_widgets`（约 527–532 行）：工具栏按钮之后新增搜索控件：

```python
        ttk.Label(toolbar, text="搜索").pack(side=tk.RIGHT, padx=2)
        self.search_var = tk.StringVar(value="")
        search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=24)
        search_entry.pack(side=tk.RIGHT)
        search_entry.bind('<KeyRelease>', lambda event: self._on_search_changed())
```

绑定区（约 551–553 行）新增右键绑定：

```python
        self.mod_listbox.bind('<Button-3>', self._on_right_click)
```

把 `_refresh_list`（约 593–598 行）整体替换为：

```python
    def _refresh_list(self):
        """刷新mod列表"""
        self.manager.refresh_mods()
        self._update_listbox()
        self._update_status()
```

新增 `_update_status`（紧接 `_refresh_list` 后）：

```python
    def _update_status(self):
        stats = self.manager.get_statistics()
        query = self.search_var.get().strip()
        if query:
            shown = sum(len(items) for _, items in
                        grouped_mods(self.manager.list_mods(), self.favorites, query))
            self.status_var.set(f"匹配: {shown} / 总计: {stats['total']}")
        else:
            self.status_var.set("总计: " + str(stats['total']) + " | 启用: " + str(stats['enabled']) + " | 禁用: " + str(stats['disabled']))
```

新增 `_on_search_changed`（紧接 `_update_status` 后）：

```python
    def _on_search_changed(self):
        self._update_listbox()
        self._update_status()
```

`_update_listbox`（约 600–654 行）：把 `mods = self.manager.list_mods()` 到 `for char in sorted(group_order, key=group_sort_key): ... insert_mod_line(mod)` 整段（609–637 行）替换为：

```python
        query = self.search_var.get() if hasattr(self, "search_var") else ""
        mods = self.manager.list_mods()
        groups = grouped_mods(mods, self.favorites, query)

        def insert_group_header(char: str, mods_in_group: List[Mod]) -> None:
            self.mod_listbox.insert(tk.END, "── " + char + " (" + str(len(mods_in_group)) + ") ──")

        def insert_mod_line(mod: Mod) -> int:
            row = self.mod_listbox.size()
            status = "启用" if mod.is_enabled else "禁用"
            self.mod_listbox.insert(tk.END, "[" + status + "] " + mod.display_name)
            self.mod_row_index[mod.name] = row
            self.mod_row_name[row] = mod.name
            return row

        for char, mods_in_group in groups:
            insert_group_header(char, mods_in_group)
            for mod in mods_in_group:
                insert_mod_line(mod)
```

> yview 滚动保持、选择保持逻辑（644–654 行）完全不动。

新增 `_set_favorite` 与 `_on_right_click`（放在 `_get_selected_mod_or_none` 之后）：

```python
    def _set_favorite(self, base_name: str, favorite: bool):
        try:
            set_mod_favorite(base_name, favorite)
        except Exception as e:
            self.status_var.set("收藏保存失败: " + str(e))
            return
        if favorite:
            self.favorites.add(base_name)
        else:
            self.favorites.discard(base_name)
        self._update_listbox()

    def _on_right_click(self, event):
        row = self.mod_listbox.nearest(event.y)
        mod_name = self.mod_row_name.get(row) if row >= 0 else None
        if not mod_name:
            return  # 组头/空白：不弹菜单
        mod = self.manager.get_mod(mod_name)
        if mod is None:
            return
        self._select_mod_by_name(mod_name)
        is_favorite = mod.base_name in self.favorites
        label = "★ 取消收藏" if is_favorite else "★ 收藏"
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label=label, command=lambda: self._set_favorite(mod.base_name, not is_favorite))
        menu.post(event.x_root, event.y_root)
```

- [ ] **Step 4: 跑测试看 GREEN**

Run: 统一测试命令
Expected: 37 tests OK（32 + 5）

- [ ] **Step 5: 提交**

```bash
git add zzmi_mod_manager_gui.py tests/test_search_favorites.py
git commit -m "feat: wire search box and right-click favorites into GUI"
```

---

### Task 4: 整体验证（不提交）

**Files:** 只读验证

- [ ] **Step 1: 语法与测试**

```powershell
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m py_compile zzmi_mod_manager_gui.py zzmi_mod_manager_simple.py tests\test_search_favorites.py tests\test_startup_reminder.py
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
```
Expected: `py_compile` 无输出；37 tests OK

- [ ] **Step 2: 工作树与 diff 检查**

```bash
git diff --check
git status --short
```
Expected: 无输出（工作树干净，diff 无空白错误）

- [ ] **Step 3: 真实 GUI 冒烟（可选，20 秒）**

启动 `& "C:\Users\13195\.local\bin\python.exe" "zzmi_mod_manager_gui.py"`，确认搜索框可见、输入字符列表实时变化、右键 mod 行弹菜单；关闭进程。**不要**用 mock 测试替代这一步的可见性检查。

---

## 自审结论（写计划时已完成）

- Spec 各节 → Task 映射：配置数据 → Task 1；搜索过滤/分组 → Task 2+3；右键收藏 → Task 3；错误处理 → Task 1/3 测试；验收 → Task 4。无遗漏。
- 无 TBD / TODO / "类似 Task N" 占位。
- 类型/命名一致：`settings_path()` 函数 + 参数统一 `path_override`；`favorite_mods` / `set_mod_favorite` / `mod_base_name` / `mod_matches_query` / `grouped_mods` / `Mod.base_name` 全程同名。
