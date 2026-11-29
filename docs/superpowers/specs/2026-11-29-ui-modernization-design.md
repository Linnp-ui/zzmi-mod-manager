# 界面现代化 — 设计 spec

日期：2026-11-29
状态：已批准（对话中逐节确认）
范围：仅 `zzmi_mod_manager_gui.py` + `tests/`。不改 README、exe、vbs、`zzmi_mod_manager_simple.py`，不引入新依赖。

## 背景与目标

现有界面是 Tk 默认灰白主题 + SimSun 宋体 + 方括号状态标签 + 凹陷状态栏，整体像旧版 Windows 软件。目标是把以下四处整体翻新为统一的浅色现代风格：

1. 字体与配色（宋体 → Segoe UI，默认灰 → 浅灰/白/蓝强调色）
2. 列表样式与密度（方括号 → 彩色状态点，组头灰底，间距舒展）
3. 布局与详情面板（主次分明，预览与快捷键区改成卡片）
4. 弹窗 / 按钮 / 状态栏（同套字体配色，去掉凹陷边框）

非目标（YAGNI，本次不做）：深色模式切换、真正圆角自绘控件、重排业务功能、换 GUI 框架、批量操作、列宽拖拽持久化。

## 决策

- 视觉方向：**浅色现代（方案 A）**，界面语言保持中文。
- 实现路径：**样式翻新 + 列表换 `ttk.Treeview`**（方案 1）。不用 Canvas 自绘，不做纯字体配色微调。
- 约束：只用 Python 标准库；保持桌面/开始菜单快捷方式 → `start_gui_hidden.vbs` → 仓库脚本的链路不变。

## 1. 主题与配色

模块级常量（新增，供 GUI 与提醒框共用）：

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
```

新增 `_configure_styles()`，在 `ModManagerGUI.__init__` 中 `_create_widgets()` 之前调用：

- `ttk.Style().theme_use("clam")`（跨平台可用、允许改元素颜色）。
- 配置 `TFrame` / `TLabelframe` / `TLabelframe.Label` / `TLabel` / `TButton` / `Accent.TButton` / `TEntry` / `Treeview` / `Vertical.TScrollbar` 的字体、背景、前景、边框、padding。
- `Accent.TButton` 用于「刷新」：蓝底白字；「统计」用普通 `TButton`。
- 不修改任何业务逻辑函数。

## 2. 列表：`tk.Listbox` → `ttk.Treeview`

结构（扁平，不启用树形折叠）：

- 控件：`ttk.Treeview(list_frame, columns=("name", "char"), show="tree headings", selectmode="browse", height=...)`。
- `#0` 列宽约 24，只放状态圆点图；「名称」列显示 `mod.display_name`；「角色」列右对齐显示 `mod.character or "未分类/其他"`，用 `muted` 色。
- 状态圆点：两个程序生成的 8×8 `tk.PhotoImage`（绿 `#10b981` / 灰 `#9ca3af`），在 `__init__` 里生成并保留引用，通过 `insert(..., image=...)` 挂在 `#0` 列。这样圆点有色而文字仍是主文字色。
- 行 iid：
  - mod 行 = `mod.name`（与现有 `mod_row_index` / `mod_row_name` 的键一致）。
  - 组头行 = `"group:" + 分组名`（`★ 收藏` / 角色名），用 tag `group` 设灰底、加粗、次文字色；组头不可操作。

API 映射（保持现有行为）：

| 旧 Listbox | 新 Treeview |
| --- | --- |
| `insert(END, text)` | `insert("", END, iid=..., image=..., values=(...), tags=(...))` |
| `delete(0, END)` | `delete(*get_children())` |
| `size()` | `len(get_children())` |
| `curselection()` | `selection()` |
| `selection_set/clear(row)` | `selection_set/remove(iid)` + `focus(iid)` |
| `see(row)` | `see(iid)` |
| `nearest(event.y)` | `identify_row(event.y)`（返回 `""` 表示空白） |
| `yview()` / `yview_moveto()` | 同名，语义相同 |

`mod_row_index` / `mod_row_name` 的键类型由 int 行号改为 iid 字符串；其余逻辑（按名称定位、display_name 兜底、滚动位置保持、右键收藏）原样迁移，不改语义。

## 3. 布局与详情面板

- 顶部工具栏：左「↻ 刷新」(Accent) +「统计」，右侧「搜索」Label + Entry（`width=24` 不变）；改用统一 padding。
- 左侧 `LabelFrame` 标题「Mod 列表」，右侧「Mod 信息」；`PanedWindow` 权重保持 3:2。
- 详情面板重排：
  - 预览区：直接给现有 `preview_label` 设白底 + 1px 浅描边（`highlightthickness=1` / `highlightbackground`），去掉 `GROOVE`；不额外包一层 Frame；`_render_preview_image` 的缩放宽度上限保持 360。
  - 标题：`FONT_TITLE`；基本信息仍用单个 `Label` + `textvariable`，文本改为分行显示「状态 / 文件夹 / 角色分类 / 大小与文件数」四项，`_update_detail_panel` 里的文案组装相应调整，不新增控件。
  - 快捷键区：标题 + 现有 `ScrolledText` 直接设白底、`muted` 描边、`FONT_MONO`（去高亮边框），内容生成逻辑 `_format_toggle_keys_text` 不动。
- 状态栏：`ttk.Label`，扁平浅灰底 + `muted` 字，去掉 `relief=tk.SUNKEN`；文案逻辑不动。
- 启动提醒 `Toplevel`：沿用现有文案、`以后不再提醒` 持久化与 `try/finally: destroy()` 行为，仅把字体/按钮/标签换成同一套主题。

已知限制（接受，不额外投入）：

- Windows 原生右键菜单无法用 ttk 换肤，保持系统样式。
- `clam` 主题下按钮是方角；用 flat + padding 近似预览图的圆角感，不自绘圆角控件。
- 组头计数显示为 `★ 收藏 (1)` 文本，不做真正的胶囊徽标。

## 4. 行为兼容

必须保持不变（现有测试与真实 GUI 都可验证）：

- 双击 mod 切换启用/禁用，无确认弹窗；状态栏提示文案不变。
- 右键 mod 菜单 `★ 收藏` / `★ 取消收藏`；组头/空白不弹菜单；收藏写盘成功后才刷新。
- 收藏组置顶、无重复行、搜索实时按显示名 + 角色过滤。
- 刷新/过滤后滚动位置与选中项保持；选中变化更新详情面板。
- 启动提醒：关闭窗口不保存、`知道了` 才保存、写失败弹窗仍关闭。

## 5. 错误处理

| 场景 | 行为 |
| --- | --- |
| `settings.json` 读失败 | 提醒默认 true；收藏默认空集合（沿用现状） |
| 收藏写失败 | 状态栏 `收藏保存失败: <异常>`，内存与列表不变（沿用现状） |
| 预览图格式不支持 | 显示「格式不支持预览，请使用 PNG/GIF」（沿用现状） |
| `identify_row` 返回 `""`（空白） | 右键直接返回，不弹菜单（新 API 的必要保护） |
| Treeview 为空时选择/滚动 | `selection()` 空、`get_children()` 空，不抛异常 |

## 6. 测试

- 更新 `tests/test_search_favorites.py` 中依赖 `mod_listbox` API 的 mock 测试，改为 Treeview API（iid 字符串、`get_children`、`identify_row` 等）。
- 新增覆盖：
  - 状态圆点按 `is_enabled` 选绿/灰图；组头用 `group` tag。
  - 右键空白/组头不弹菜单；右键 mod 行弹菜单且目标为 `base_name`。
  - 搜索过滤后状态栏文案与 Treeview 行数一致。
  - 写失败时收藏内存不变（已有测试保留）。
- 验证命令：`$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t .`；`py_compile`；`git diff --check`。
- 视觉验证：真实启动 Tk，截图对比浅色主题、圆点列表、详情面板、提醒框；验证搜索/收藏功能未回归。截图存临时目录，不入库。
