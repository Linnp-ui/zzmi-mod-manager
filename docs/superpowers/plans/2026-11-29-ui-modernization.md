# UI Modernization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 ZZMI Mod Manager 的宋体/默认灰白旧界面翻新为统一的浅色现代风格，同时保持所有 mod 操作行为不变。

**Architecture:** 只用标准库 Tkinter。新增模块级配色/字体常量与 `_configure_styles(style)`，统一 ttk 皮肤；把列表从 `tk.Listbox` 换成 `ttk.Treeview`（扁平结构，iid = mod 文件夹名），用程序生成的小圆点图实现"彩色状态点 + 深色文字"。其余业务逻辑（ModManager、搜索、收藏、提醒持久化）不改。

**Tech Stack:** Python 3.14（stdlib only: tkinter/ttk/pathlib/unittest），Windows，仓库 `C:\Users\13195\zzmi-mod-manager`。

**Prerequisites（在 main 上执行）：**

```bash
git -C C:\Users\13195\zzmi-mod-manager worktree add C:\Users\13195\zzmi-mod-manager\.worktrees\feature-ui-modernization -b feature/ui-modernization
```

所有任务都在该 worktree 内执行。测试命令统一为：

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
```

（清空 `LM_LICENSE_FILE` 是必须的，否则 `patch.dict` 恢复超长环境变量会抛 `ValueError`。）

---

### Task 1: 主题基础 + 启动提醒换肤

**Files:**
- Modify: `zzmi_mod_manager_gui.py:34-38`（常量区）、`:104-137`（`show_startup_reminder`）、`:557-579`（`__init__`）
- Test: `tests/test_ui_modernization.py`（新建）

- [ ] **Step 1: 写失败测试**

新建 `tests/test_ui_modernization.py`：

```python
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


class ThemeTest(unittest.TestCase):
    def test_palette_and_fonts_defined(self):
        self.assertEqual(gui.COLORS["accent"], "#2563eb")
        self.assertEqual(gui.COLORS["success"], "#10b981")
        self.assertEqual(gui.FONT_BODY, ("Segoe UI", 10))
        self.assertEqual(gui.FONT_MONO, ("Consolas", 10))

    def test_configure_styles_uses_clam_and_accent_button(self):
        style = MagicMock()
        gui._configure_styles(style)
        style.theme_use.assert_called_once_with("clam")
        kwargs = [call.kwargs for call in style.configure.call_args_list]
        self.assertTrue(any(kw.get("background") == gui.COLORS["accent"] for kw in kwargs))
        self.assertTrue(any(kw.get("font") == gui.FONT_BODY for kw in kwargs))

    def test_status_dots_are_green_and_gray(self):
        photos = []

        def make_photo(width, height):
            photo = MagicMock()
            photos.append(photo)
            return photo

        with patch.object(gui.tk, "PhotoImage", side_effect=make_photo):
            enabled, disabled = gui._make_status_dots()
        self.assertEqual(photos[0].put.call_args.args[0], gui.COLORS["success"])
        self.assertEqual(photos[1].put.call_args.args[0], gui.COLORS["disabled"])
```

- [ ] **Step 2: 运行测试确认 RED**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest tests.test_ui_modernization -v
```

Expected: FAIL（`AttributeError: module ... has no attribute 'COLORS'` 等 3 个错误）。

- [ ] **Step 3: 实现配色常量、样式函数、圆点图**

在 `zzmi_mod_manager_gui.py` 的 `FAVORITE_SETTINGS_KEY` 行之后插入：

```python
COLORS = {
    "bg": "#f5f6f8",
    "surface": "#ffffff",
    "border": "#e5e7eb",
    "group_bg": "#eef1f5",
    "text": "#1f2937",
    "muted": "#6b7280",
    "accent": "#2563eb",
    "success": "#10b981",
    "disabled": "#9ca3af",
}
FONT_BODY = ("Segoe UI", 10)
FONT_TITLE = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_MONO = ("Consolas", 10)


def _configure_styles(style) -> None:
    """统一 ttk 控件皮肤；传入 style 便于无 Tk 环境下测试。"""
    style.theme_use("clam")
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("TLabelframe", background=COLORS["bg"], bordercolor=COLORS["border"])
    style.configure("TLabelframe.Label", background=COLORS["bg"],
                    foreground=COLORS["muted"], font=FONT_SMALL)
    style.configure("TLabel", background=COLORS["bg"],
                    foreground=COLORS["text"], font=FONT_BODY)
    style.configure("TButton", background=COLORS["surface"],
                    foreground=COLORS["text"], font=FONT_BODY, padding=(10, 4))
    style.configure("Accent.TButton", background=COLORS["accent"],
                    foreground="#ffffff", font=FONT_BODY, padding=(10, 4))
    style.configure("TEntry", fieldbackground=COLORS["surface"],
                    foreground=COLORS["text"], font=FONT_BODY)
    style.configure("Treeview", background=COLORS["surface"],
                    fieldbackground=COLORS["surface"], foreground=COLORS["text"],
                    font=FONT_BODY, rowheight=24, borderwidth=0)
    style.configure("Treeview.Heading", background=COLORS["group_bg"],
                    foreground=COLORS["muted"], font=FONT_SMALL, relief="flat")
    style.configure("Vertical.TScrollbar", background=COLORS["border"],
                    troughcolor=COLORS["bg"])


def _make_status_dots() -> Tuple[object, object]:
    """生成绿色/灰色小圆点图，供 Treeview #0 列使用。"""
    def dot(color):
        image = tk.PhotoImage(width=8, height=8)
        image.put(color, (2, 2, 5, 5))
        return image

    return dot(COLORS["success"]), dot(COLORS["disabled"])
```

- [ ] **Step 4: 在 `__init__` 应用主题**

把 `ModManagerGUI.__init__` 中 `# 创建主框架` 之前插入：

```python
        # 统一皮肤（先于控件创建，ttk 样式才能生效）
        _configure_styles(ttk.Style())
```

- [ ] **Step 5: 启动提醒换肤（行为不变）**

在 `show_startup_reminder` 中：
1. `dialog.resizable(False, False)` 后加 `dialog.configure(bg=COLORS["bg"])`。
2. `tk.Label(...)` 调用加 `font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["text"]`。
3. `tk.Checkbutton(...)` 调用加 `font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["text"], activebackground=COLORS["bg"], selectcolor=COLORS["surface"]`。
4. `ttk.Button(dialog, text="知道了", command=on_ok)` 改为 `ttk.Button(dialog, text="知道了", style="Accent.TButton", command=on_ok)`。

不要改 `on_ok` 的 `try/finally`、居中逻辑、异常吞掉逻辑。

- [ ] **Step 6: 运行测试确认 GREEN**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
```

Expected: 45 tests OK（原 42 + 3 新）。

- [ ] **Step 7: 提交**

```bash
git add zzmi_mod_manager_gui.py tests/test_ui_modernization.py
git commit -m "feat: add light theme foundation and restyle reminder"
```

---

### Task 2: Listbox → Treeview 全量替换（含事件接线）

**Files:**
- Modify: `zzmi_mod_manager_gui.py:581-668`（`_create_widgets`）、`:670-790`（列表/选择/右键相关方法）
- Test: `tests/test_search_favorites.py:131-222`（`GuiWiringTest`）

- [ ] **Step 1: 更新测试到 Treeview API（RED）**

把 `tests/test_search_favorites.py` 中 `GuiWiringTest` 整体替换为：

```python
class GuiWiringTest(unittest.TestCase):
    def make_gui(self):
        gui_obj = object.__new__(gui.ModManagerGUI)
        gui_obj.favorites = set()
        gui_obj.selected_mod = None
        gui_obj.mod_row_index = {}
        gui_obj.mod_row_name = {}
        gui_obj.mod_tree = MagicMock()
        gui_obj.mod_tree.yview.return_value = (0.0, 1.0)
        gui_obj.mod_tree.get_children.return_value = []
        gui_obj.mod_tree.identify_row.return_value = ""
        gui_obj.dot_enabled = MagicMock()
        gui_obj.dot_disabled = MagicMock()
        gui_obj.manager = MagicMock()
        gui_obj.status_var = MagicMock()
        gui_obj.search_var = MagicMock()
        gui_obj.search_var.get.return_value = ""
        gui_obj.root = MagicMock()
        gui_obj.context_menu = MagicMock()
        gui_obj._menu_target = None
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
        obj.mod_tree.identify_row.return_value = "DISABLED_foo"
        obj.mod_row_name["DISABLED_foo"] = "DISABLED_foo"
        mod = SimpleNamespace(base_name="foo")
        obj.manager.get_mod.return_value = mod
        obj._select_mod_by_name = MagicMock()
        event = SimpleNamespace(y=40, x_root=100, y_root=200)
        obj._on_right_click(event)
        obj._select_mod_by_name.assert_called_once_with("DISABLED_foo")
        obj.context_menu.entryconfigure.assert_called_once_with(0, label="★ 收藏")
        obj.context_menu.tk_popup.assert_called_once_with(100, 200, 0)
        self.assertEqual(obj._menu_target, "foo")

    def test_right_click_header_opens_nothing(self):
        obj = self.make_gui()
        obj.mod_tree.identify_row.return_value = ""
        obj._on_right_click(SimpleNamespace(y=5, x_root=1, y_root=2))
        obj.context_menu.entryconfigure.assert_not_called()
        obj.context_menu.tk_popup.assert_not_called()

    def test_right_click_group_header_opens_nothing(self):
        obj = self.make_gui()
        obj.mod_tree.identify_row.return_value = "group:Vivian"
        obj._on_right_click(SimpleNamespace(y=5, x_root=1, y_root=2))
        obj.context_menu.entryconfigure.assert_not_called()
        obj.context_menu.tk_popup.assert_not_called()

    def test_favorite_menu_toggles_already_favorite_mod(self):
        obj = self.make_gui()
        obj.favorites = {"foo"}
        obj.mod_tree.identify_row.return_value = "DISABLED_foo"
        obj.mod_row_name["DISABLED_foo"] = "DISABLED_foo"
        obj.manager.get_mod.return_value = SimpleNamespace(base_name="foo")
        obj._select_mod_by_name = MagicMock()
        obj._update_listbox = MagicMock()
        obj._on_right_click(SimpleNamespace(y=40, x_root=100, y_root=200))
        obj.context_menu.entryconfigure.assert_called_once_with(0, label="★ 取消收藏")
        with patch.object(gui, "set_mod_favorite") as save:
            obj._on_favorite_menu()
        save.assert_called_once_with("foo", False)
        self.assertEqual(obj.favorites, set())

    def test_update_listbox_renders_favorites_group_first(self):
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
        self.assertEqual(inserts[0]["iid"], "group:★ 收藏")
        self.assertEqual(inserts[0]["values"], ("★ 收藏 (1)", ""))
        self.assertEqual(inserts[0]["tags"], ("group",))
        self.assertEqual(inserts[1]["iid"], "fav")
        self.assertEqual(inserts[1]["image"], obj.dot_enabled)
        self.assertEqual(inserts[1]["values"], ("Alice", "Vivian"))
        self.assertEqual(inserts[2]["iid"], "group:Vivian")
        self.assertEqual(inserts[3]["iid"], "plain")
        self.assertEqual(inserts[3]["image"], obj.dot_disabled)
        self.assertEqual(obj.mod_row_name["fav"], "fav")
```

- [ ] **Step 2: 运行测试确认 RED**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest tests.test_search_favorites.GuiWiringTest -v
```

Expected: 6 FAIL（旧实现仍用 `mod_listbox` / `nearest` / 旧 insert 格式）。

- [ ] **Step 3: 替换 `_create_widgets` 中的列表控件**

把 `_create_widgets` 中从 `# 左侧模块列表` 到 `self.context_menu.add_command(...)` 整段替换为：

```python
        # 左侧模块列表
        list_frame = ttk.LabelFrame(content_pane, text="Mod 列表", padding=6)
        content_pane.add(list_frame, weight=3)

        self.mod_tree = ttk.Treeview(
            list_frame,
            columns=("name", "char"),
            show="tree headings",
            selectmode="browse",
        )
        self.mod_tree.heading("name", text="名称")
        self.mod_tree.heading("char", text="角色")
        self.mod_tree.column("#0", width=24, minwidth=24, stretch=False)
        self.mod_tree.column("name", width=220, minwidth=140, stretch=True)
        self.mod_tree.column("char", width=90, minwidth=70, stretch=False, anchor="e")
        self.mod_tree.tag_configure("group", background=COLORS["group_bg"],
                                    foreground=COLORS["muted"], font=FONT_TITLE)
        self.mod_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL,
                                  command=self.mod_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.mod_tree.config(yscrollcommand=scrollbar.set)

        self.mod_tree.bind("<<TreeviewSelect>>", self._on_select)
        self.mod_tree.bind("<Double-Button-1>", self._on_double_click)
        self.mod_tree.bind("<Button-3>", self._on_right_click)

        self.dot_enabled, self.dot_disabled = _make_status_dots()

        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="★ 收藏", command=self._on_favorite_menu)
```

注意：类里不再有 `self.mod_listbox`；所有旧引用必须在本任务内一并改完。

- [ ] **Step 4: 重写 `_update_listbox`**

整段替换为：

```python
    def _update_listbox(self):
        """更新列表（按角色分组，组头行不可操作）"""
        yview = self.mod_tree.yview()
        for iid in self.mod_tree.get_children():
            self.mod_tree.delete(iid)
        self.mod_row_index.clear()
        self.mod_row_name.clear()

        query = self.search_var.get() if hasattr(self, "search_var") else ""
        mods = self.manager.list_mods()
        groups = grouped_mods(mods, self.favorites, query)

        for char, mods_in_group in groups:
            group_iid = "group:" + char
            self.mod_tree.insert(
                "", tk.END, iid=group_iid,
                values=(char + " (" + str(len(mods_in_group)) + ")", ""),
                tags=("group",),
            )
            for mod in mods_in_group:
                iid = mod.name
                self.mod_tree.insert(
                    "", tk.END, iid=iid,
                    image=self.dot_enabled if mod.is_enabled else self.dot_disabled,
                    values=(mod.display_name, mod.character or "未分类/其他"),
                )
                self.mod_row_index[mod.name] = iid
                self.mod_row_name[iid] = mod.name

        # 保持滚动位置（重建列表后视图会回到顶部）
        if yview[0] > 0:
            self.mod_tree.yview_moveto(yview[0])

        # 保持选择并刷新详情面板（切换状态会重命名文件夹，按 display_name 兜底定位）
        target = None
        if self.selected_mod:
            target = self.manager.get_mod(self.selected_mod.name)
            if target is None:
                dn = self.selected_mod.display_name
                target = next((m for m in mods if m.display_name == dn), None)
        if target is not None:
            self._select_mod_by_name(target.name)
        else:
            self.selected_mod = None
            self._update_detail_panel(None)
```

- [ ] **Step 5: 改选择/右键/双击相关方法**

`_select_mod_by_name`：

```python
    def _select_mod_by_name(self, mod_name: str):
        """根据名称选择 mod"""
        for mod in self.manager.list_mods():
            if mod.name == mod_name:
                row = self.mod_row_index.get(mod_name)
                if row is not None and self.mod_tree.exists(row):
                    current = self.mod_tree.selection()
                    if current:
                        self.mod_tree.selection_remove(*current)
                    self.mod_tree.selection_set(row)
                    self.mod_tree.focus(row)
                    self.mod_tree.see(row)
                    self.selected_mod = mod
                    self._update_detail_panel(mod)
                    return
        self.selected_mod = None
        self._update_detail_panel(None)
```

`_get_selected_mod_or_none`：

```python
    def _get_selected_mod_or_none(self) -> Optional[Mod]:
        """根据当前选中行解析 mod（组头返回 None）"""
        selection = self.mod_tree.selection()
        if not selection:
            return None
        mod_name = self.mod_row_name.get(selection[0])
        if not mod_name:
            return None
        return self.manager.get_mod(mod_name)
```

`_on_right_click` 完整替换为：

```python
    def _on_right_click(self, event):
        iid = self.mod_tree.identify_row(event.y)
        mod_name = self.mod_row_name.get(iid) if iid else None
        if not mod_name:
            return  # 组头/空白：不弹菜单
        mod = self.manager.get_mod(mod_name)
        if mod is None:
            return
        self._select_mod_by_name(mod_name)
        self._menu_target = mod.base_name
        label = "★ 取消收藏" if mod.base_name in self.favorites else "★ 收藏"
        self.context_menu.entryconfigure(0, label=label)
        self.context_menu.tk_popup(event.x_root, event.y_root, 0)
```

`_on_select` 与 `_on_double_click` 方法体不用改（它们只调 `_get_selected_mod_or_none` / `_refresh_list`）。

- [ ] **Step 6: 运行测试确认 GREEN**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
```

Expected: 46 tests OK（45 + 1 新：`test_right_click_group_header_opens_nothing`；渲染测试改为新断言）。

- [ ] **Step 7: 语法与提交**

```bash
C:\Users\13195\.local\bin\python.exe -m py_compile zzmi_mod_manager_gui.py
git diff --check
git add zzmi_mod_manager_gui.py tests/test_search_favorites.py
git commit -m "feat: switch mod list to styled Treeview"
```

---

### Task 3: 工具栏 / 详情面板 / 状态栏视觉收尾

**Files:**
- Modify: `zzmi_mod_manager_gui.py:595-604`（工具栏）、`:633-665`（详情+状态栏）、`:792-809`（`_update_detail_panel`）
- Test: `tests/test_ui_modernization.py`

- [ ] **Step 1: 写失败测试**

追加到 `tests/test_ui_modernization.py`：

```python
class DetailPanelTest(unittest.TestCase):
    def test_basic_info_has_four_lines_with_role_fallback(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.info_title_var = MagicMock()
        obj.info_basic_var = MagicMock()
        obj._render_preview_image = MagicMock()
        obj._set_toggle_text = MagicMock()
        mod = SimpleNamespace(
            name="DISABLED_foo", display_name="Foo", is_enabled=False,
            character=None, get_size_display=lambda: "1.0 MB", file_count=3,
            get_preview_status=lambda: (None, "no preview"), toggle_keys=[],
        )
        obj._update_detail_panel(mod)
        text = obj.info_basic_var.set.call_args.args[0]
        self.assertEqual(text.splitlines(), [
            "状态: 禁用",
            "文件夹: DISABLED_foo",
            "角色分类: 未分类/其他",
            "大小: 1.0 MB | 文件数: 3",
        ])
```

同时在文件顶部 import 处补 `from types import SimpleNamespace`（放在 `from pathlib import Path` 之后）。

- [ ] **Step 2: 运行测试确认 RED**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest tests.test_ui_modernization.DetailPanelTest -v
```

Expected: FAIL（实际是 3 行且角色显示 `未分类/其他`/格式不同）。

- [ ] **Step 3: 统一控件字体常量**

把 `_create_widgets` 开头的字体块（`self.list_font` 到 `self.title_font` 五行）替换为：

```python
        self.status_font = FONT_SMALL
        self.info_font = FONT_BODY
        self.title_font = FONT_TITLE
```

`list_font` / `button_font` 已无引用（列表已换成 Treeview，由 style 统一设字体），直接删掉。

- [ ] **Step 4: 工具栏按钮换肤**

把 `_create_widgets` 中工具栏两行改为：

```python
        ttk.Button(toolbar, text="↻ 刷新", style="Accent.TButton",
                   command=self._refresh_list).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="统计",
                   command=self._show_stats).pack(side=tk.LEFT, padx=2)
```

- [ ] **Step 5: 详情面板与状态栏换肤**

1. `preview_label` 构造时加 `bg=COLORS["surface"], highlightthickness=1, highlightbackground=COLORS["border"]`，去掉 `relief=tk.GROOVE`。
2. `info_basic_var` 那个 `ttk.Label(...)` 加 `foreground=COLORS["muted"]`。
3. `toggle_text` 构造改为：

```python
        self.toggle_text = scrolledtext.ScrolledText(
            detail_frame, font=FONT_MONO, wrap=tk.WORD, height=12,
            bg=COLORS["surface"], fg=COLORS["text"],
            highlightthickness=1, highlightbackground=COLORS["border"],
        )
```

4. 状态栏去掉 `relief=tk.SUNKEN`，改为：

```python
        status_bar = ttk.Label(main_frame, textvariable=self.status_var,
                               anchor=tk.W, font=FONT_SMALL)
```

- [ ] **Step 6: 基本信息改为四行**

把 `_update_detail_panel` 中的 `basic = ...` 改为：

```python
        basic = (
            "状态: " + status
            + "\n文件夹: " + mod.name
            + "\n角色分类: " + (mod.character or "未分类/其他")
            + "\n大小: " + mod.get_size_display() + " | 文件数: " + str(mod.file_count)
        )
```

- [ ] **Step 7: 运行测试确认 GREEN**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
```

Expected: 47 tests OK。

- [ ] **Step 8: 提交**

```bash
C:\Users\13195\.local\bin\python.exe -m py_compile zzmi_mod_manager_gui.py
git diff --check
git add zzmi_mod_manager_gui.py tests/test_ui_modernization.py
git commit -m "feat: polish toolbar, detail panel and status bar"
```

---

### Task 4: 整体验证（不改代码）

**Files:** 无（只验证）

- [ ] **Step 1: 全量测试 + 语法 + diff**

```bash
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m py_compile zzmi_mod_manager_gui.py zzmi_mod_manager_simple.py
$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v
git diff --check
git status --short
```

Expected: `Ran 47 tests ... OK`，无 diff 错误，工作树干净。

- [ ] **Step 2: 真实 Tk 启动 + 截图**

启动 worktree 里的脚本，确认提醒框与主窗口都出现，截图存 `%TEMP%`（不入库）：

```powershell
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
$p = Start-Process 'C:\Users\13195\.local\bin\python.exe' -ArgumentList '"C:\Users\13195\zzmi-mod-manager\.worktrees\feature-ui-modernization\zzmi_mod_manager_gui.py"' -PassThru
Start-Sleep -Seconds 4
$bmp = New-Object System.Drawing.Bitmap([System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width, [System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Height)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen(0,0,0,0,$bmp.Size)
$bmp.Save("$env:TEMP\zzmi_ui_modernized.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
$p | Stop-Process -Force
```

Expected: 截图显示浅色背景、Segoe UI 字体、蓝色「↻ 刷新」按钮、绿色/灰色状态圆点、灰底组头、扁平状态栏。

- [ ] **Step 3: 功能冒烟（真实 GUI）**

在启动的窗口里验证：搜索框输入 `velina` → 列表仅剩 Velina 组且状态栏 `匹配: n / 总计: m`；右键 mod → `★ 收藏` 菜单；双击 mod → 状态栏提示启用/禁用；提醒框「知道了」可关闭。做完撤销测试产生的收藏并删除 `%APPDATA%\ZZMI Mod Manager\settings.json`（若测试期间新建）。

- [ ] **Step 4: 最终 review 交接**

把 `git diff <base>..HEAD` 交给两个独立 reviewer（spec 合规 + 代码质量），通过后用 finishing-a-development-branch 合并。

---

## Spec 覆盖自检

| Spec 章节 | 对应任务 |
| --- | --- |
| 1 主题与配色 | Task 1（常量 + `_configure_styles` + 应用） |
| 2 列表 Treeview + 圆点 + iid/API 映射 | Task 1（圆点图）+ Task 2（控件/渲染/事件） |
| 3 布局与详情面板（含提醒框限制说明） | Task 1（提醒）+ Task 2（列表布局）+ Task 3（工具栏/详情/状态栏） |
| 4 行为兼容 | Task 2 测试 + Task 4 冒烟 |
| 5 错误处理 | Task 2（`identify_row` 空值保护）+ 现有测试保留 |
| 6 测试 | 各任务 TDD 步骤 + Task 4 |
