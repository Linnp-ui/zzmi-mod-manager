#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ZZMI Mod Manager GUI - Graphical User Interface
基于Tkinter的图形化Mod管理界面 for XXMI Launcher
"""

import os
import sys
import json
import shutil
import datetime
import math
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
import configparser
import ctypes
import io
import re
import urllib.request
from collections import Counter

# Fix encoding issues on Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False

try:
    from PIL import ImageGrab
except ImportError:
    ImageGrab = None


STARTUP_REMINDER_TEXT = "修改 mod 前请关闭 XXMI Launcher，避免文件锁导致重命名失败。"
REMINDER_SETTINGS_KEY = "show_startup_reminder"
SCREENSHOT_CONFIRM_SETTINGS_KEY = "show_screenshot_confirm"
ALWAYS_ON_TOP_SETTINGS_KEY = "always_on_top"
REMINDER_APP_NAME = "ZZMI Mod Manager"
APP_USER_MODEL_ID = "ZZMI.ModManager"
FAVORITE_SETTINGS_KEY = "favorite_mods"
CHARACTERS_SETTINGS_KEY = "characters"
CHARACTER_OVERRIDES_KEY = "character_overrides"
HASH_CHARACTERS_KEY = "hash_characters"
UNCLASSIFIED = "未分类/其他"
INI_VOTE_MIN = 3
INI_VOTE_RATIO = 0.8
HASH_MATCH_MIN = 2
GAMEBANANA_CATEGORIES_URL = "https://gamebanana.com/apiv11/ModCategory/30305/SubCategories"
SUNBRINGER_SUBCATEGORIES_URL = "https://gamebanana.com/apiv11/ModCategory/52084/SubCategories"
CHARACTER_FETCH_TIMEOUT = 10
CHARACTER_USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")

COLORS = {
    "bg": "#f5f6f8",
    "surface": "#ffffff",
    "border": "#e5e7eb",
    "divider": "#cbd5e1",
    "heading_bg": "#eef1f5",
    "group_bg": "#dbeafe",
    "group_text": "#1d4ed8",
    "text": "#1f2937",
    "muted": "#6b7280",
    "accent": "#2563eb",
    "success": "#10b981",
    "disabled": "#9ca3af",
}
FONT_BODY = ("Segoe UI", 11)
FONT_TITLE = ("Segoe UI", 11, "bold")
FONT_SMALL = ("Segoe UI", 10)
FONT_MONO = ("Consolas", 11)
PREVIEW_BOX_WIDTH = 40
PREVIEW_IMAGE_WIDTH = 320

_CAPSULE_IMAGES = []

# 9x16 抗锯齿胶囊滑块（普通/悬停/按下），内嵌以免打包后缺图片
_CAPSULE_PNG = {
    "normal": "iVBORw0KGgoAAAANSUhEUgAAAAkAAAAQCAYAAADESFVDAAAAkUlEQVR42mMoLi5maF//mr199ff29lXfn7av+vYHTIP4QHGQPEPD6o9c7Su/bO9c9/8/UMH/9pWfwTSYDxQHyTO0r/zaDhH4/AuI/wEl/kPoz78g4l/bgYo+vwHq/ItQAMNAPkT8DcgkiBUoCuAKQSb9Z8A0AUPhPwb8CiCY/oqIcjhxQUBUYBKOFqIimJikAgDXW6+2PMCCuQAAAABJRU5ErkJggg==",
    "active": "iVBORw0KGgoAAAANSUhEUgAAAAkAAAAQCAYAAADESFVDAAAAiUlEQVR42mMoLi5maJ/1mr153tv25vlvnjbPe/MHQr9tB4mD5Bka5j7map73anvLos//m+e9BuKXYBrCf7UdJM/QNPdVO1hg7stfQAX/gBL/wTSQDxIHyTM0z331BmjFX4QCGAbxgeJAeQZUCeyYAdMEdPzyH7Em0VkR1RxOTGASFS1ERTAxSQUAsv6hxEbaXCIAAAAASUVORK5CYII=",
    "pressed": "iVBORw0KGgoAAAANSUhEUgAAAAkAAAAQCAYAAADESFVDAAAAk0lEQVR42mMoLi5maJ91nb15+tX2lmlXnzZPu/oHTAP5IHGQPEPD3KtczdMub2+Zeft/y7Qr/5unXQLTID5IHCTPAGS0gwWmXvoFVPAPyP8PpoF8qMJ2huapl98Ajf+LUADDl/6BxYHyQJOu/EeVRMdX/oOs+4df0eV/DAQUgPEAKCLG4cQEAXGBSUS0EBXBxCQVAKa7kUg0RgAAAAAAAElFTkSuQmCC",
}


def _install_capsule_scrollbar(style):
    """两端圆角的图片滑块，九宫格拉伸后仍保持胶囊形。"""
    r = 4

    def thumb(state):
        img = tk.PhotoImage(master=style.master, data=_CAPSULE_PNG[state],
                            format="png")
        _CAPSULE_IMAGES.append(img)
        return img.name

    # 名字必须以小写 thumb 结尾，Tk 靠这个后缀定位滑块
    style.element_create("Capsule.Vertical.thumb", "image",
                         thumb("normal"), ("active", thumb("active")),
                         ("pressed", thumb("pressed")),
                         border=(r, r, r, r), sticky="nswe")
    style.layout("Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Capsule.Vertical.thumb", {"expand": "1", "sticky": "nswe"}),
        ]})
    ])


def _configure_styles(style) -> None:
    """统一 ttk 控件皮肤；传入 style 便于无 Tk 环境下测试。"""
    style.theme_use("clam")
    style.configure("TFrame", background=COLORS["bg"])
    style.configure("TPanedwindow", background=COLORS["divider"])
    style.configure("TLabelframe", background=COLORS["bg"], bordercolor=COLORS["border"])
    style.configure("TLabelframe.Label", background=COLORS["bg"],
                    foreground=COLORS["muted"], font=FONT_SMALL)
    style.configure("TLabel", background=COLORS["bg"],
                    foreground=COLORS["text"], font=FONT_BODY)
    style.configure("TButton", background=COLORS["surface"],
                    foreground=COLORS["text"], font=FONT_BODY, padding=(10, 4))
    style.configure("Accent.TButton", background=COLORS["accent"],
                    foreground="#ffffff", font=FONT_BODY, padding=(10, 4))
    style.map("Accent.TButton",
              background=[("active", "#1d4ed8"), ("pressed", "#1e40af")],
              foreground=[("active", "#ffffff"), ("pressed", "#ffffff")])
    style.configure("TEntry", fieldbackground=COLORS["surface"],
                    foreground=COLORS["text"], font=FONT_BODY)
    style.configure("Treeview", background=COLORS["surface"],
                    fieldbackground=COLORS["surface"], foreground=COLORS["text"],
                    font=FONT_BODY, rowheight=24, borderwidth=0)
    # 名称与状态点整行垂直居中（默认 Item 布局把图片贴在文字上方）
    style.layout("Item", [
        ("Treeitem.indicator", {"side": "left"}),
        ("Treeitem.image", {"side": "left", "sticky": ""}),
        ("Treeitem.text", {"side": "left", "sticky": ""}),
    ])
    style.configure("Treeview.Heading", background=COLORS["heading_bg"],
                    foreground=COLORS["muted"], font=FONT_SMALL, relief="flat")
    # 槽边框与槽同色，避免启用/禁用状态下边框深浅不同导致视觉宽度不一致
    style.configure("Vertical.TScrollbar", troughcolor="#eef1f5",
                    bordercolor="#eef1f5", width=9)
    _install_capsule_scrollbar(style)


def _make_status_dots() -> Tuple[object, object]:
    """生成绿色/灰色圆点图，供 Treeview #0 列使用。"""
    def dot(color):
        image = tk.PhotoImage(width=12, height=12)
        image.put(color, (3, 3, 9, 9))
        return image

    return dot(COLORS["success"]), dot(COLORS["disabled"])


def settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / REMINDER_APP_NAME / "settings.json"
    return Path.home() / "AppData" / "Roaming" / REMINDER_APP_NAME / "settings.json"


if sys.platform == "win32":
    class _Guid(ctypes.Structure):
        _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                    ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]

    class _PropertyKey(ctypes.Structure):
        _fields_ = [("fmtid", _Guid), ("pid", ctypes.c_ulong)]

    class _PropVariant(ctypes.Structure):
        _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort),
                    ("r2", ctypes.c_ushort), ("r3", ctypes.c_ushort),
                    ("value1", ctypes.c_void_p), ("value2", ctypes.c_ulonglong)]

    _APP_MODEL_FMTID = _Guid(
        0x9F4C2855, 0x9F79, 0x4B39,
        (ctypes.c_ubyte * 8)(0xA8, 0xD0, 0xE1, 0xD4, 0x2D, 0xE1, 0xD5, 0xF3))
    _APP_RELAUNCH_ICON_KEY = _PropertyKey(_APP_MODEL_FMTID, 3)
    _APP_USER_MODEL_KEY = _PropertyKey(_APP_MODEL_FMTID, 5)
    _IID_PROPERTY_STORE = _Guid(
        0x886D8EEB, 0x8CF2, 0x4446,
        (ctypes.c_ubyte * 8)(0x8D, 0x02, 0xCD, 0xBA, 0x1D, 0xBD, 0xCF, 0x99))


def set_window_app_id(window, app_id: str = APP_USER_MODEL_ID,
                      icon_path: Optional[str] = None) -> None:
    """窗口级 AppUserModelID + 任务栏图标资源；未给图标资源时任务栏回退到 python.exe。"""
    if sys.platform != "win32":
        return
    try:
        frame = window.wm_frame()
        hwnd = int(frame, 16) if isinstance(frame, str) else int(frame)
        ctypes.windll.ole32.CoInitialize(None)
        store = ctypes.c_void_p()
        hr = ctypes.windll.shell32.SHGetPropertyStoreForWindow(
            hwnd, ctypes.byref(_IID_PROPERTY_STORE), ctypes.byref(store))
        if hr != 0 or not store.value:
            return
        vtable = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0],
                             ctypes.POINTER(ctypes.c_void_p))
        set_value = ctypes.WINFUNCTYPE(
            ctypes.HRESULT, ctypes.c_void_p, ctypes.POINTER(_PropertyKey),
            ctypes.POINTER(_PropVariant))(vtable[6])
        commit = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p)(vtable[7])
        def put(key, text):
            holder = ctypes.c_wchar_p(text)
            value = _PropVariant()
            value.vt = 31  # VT_LPWSTR
            value.value1 = ctypes.cast(holder, ctypes.c_void_p).value
            return set_value(store, ctypes.byref(key), ctypes.byref(value))

        # 文档要求先设图标/名称等属性，最后设 ID 触发任务栏刷新
        if icon_path:
            put(_APP_RELAUNCH_ICON_KEY, icon_path + ",0")
        put(_APP_USER_MODEL_KEY, app_id)
        commit(store)
    except Exception:
        pass


def set_window_icon(window) -> None:
    """与桌面快捷方式同款：沿用 XXMI Launcher 默认主题的窗口图标。"""
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    icon = base / "XXMI Launcher" / "Themes" / "Default" / "window-icon.ico"
    set_window_app_id(window, icon_path=str(icon))
    try:
        window.iconbitmap(str(icon))
    except Exception:
        pass


def set_app_user_model_id(app_id: str = APP_USER_MODEL_ID) -> None:
    """显式指定任务栏分组 AppID，避免回退到 python.exe 的图标。"""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


def _read_settings(path_override: Optional[Path] = None) -> dict:
    try:
        path = Path(path_override) if path_override is not None else settings_path()
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_settings(path_override: Optional[Path], data: dict) -> None:
    path = Path(path_override) if path_override is not None else settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def startup_reminder_enabled(path_override: Optional[Path] = None) -> bool:
    try:
        return _read_settings(path_override).get(REMINDER_SETTINGS_KEY, True) is not False
    except Exception:
        return True


def set_startup_reminder_enabled(enabled: bool, path_override: Optional[Path] = None) -> None:
    data = _read_settings(path_override)
    data[REMINDER_SETTINGS_KEY] = bool(enabled)
    _write_settings(path_override, data)


def screenshot_confirm_enabled(path_override: Optional[Path] = None) -> bool:
    try:
        return _read_settings(path_override).get(SCREENSHOT_CONFIRM_SETTINGS_KEY, True) is not False
    except Exception:
        return True


def set_screenshot_confirm_enabled(enabled: bool, path_override: Optional[Path] = None) -> None:
    data = _read_settings(path_override)
    data[SCREENSHOT_CONFIRM_SETTINGS_KEY] = bool(enabled)
    _write_settings(path_override, data)


def always_on_top_enabled(path_override: Optional[Path] = None) -> bool:
    try:
        return _read_settings(path_override).get(ALWAYS_ON_TOP_SETTINGS_KEY, False) is True
    except Exception:
        return False


def set_always_on_top_enabled(enabled: bool, path_override: Optional[Path] = None) -> None:
    data = _read_settings(path_override)
    data[ALWAYS_ON_TOP_SETTINGS_KEY] = bool(enabled)
    _write_settings(path_override, data)


def foreground_window_handle() -> int:
    """当前前台窗口句柄；非 Windows 返回 0。"""
    if sys.platform != "win32":
        return 0
    return int(ctypes.windll.user32.GetForegroundWindow())


def _favorites_from_data(data: dict) -> Set[str]:
    value = data.get(FAVORITE_SETTINGS_KEY, [])
    if not isinstance(value, list):
        return set()
    return {name for name in value if isinstance(name, str)}


def favorite_mods(path_override: Optional[Path] = None) -> Set[str]:
    try:
        return _favorites_from_data(_read_settings(path_override))
    except Exception:
        return set()


def set_mod_favorite(name: str, favorite: bool, path_override: Optional[Path] = None) -> None:
    data = _read_settings(path_override)
    current = _favorites_from_data(data)
    if favorite:
        current.add(name)
    else:
        current.discard(name)
    data[FAVORITE_SETTINGS_KEY] = sorted(current)
    _write_settings(path_override, data)


_character_aliases_cache: Optional[List[Tuple[str, str]]] = None


def _alias_variants(name: str) -> List[str]:
    """官方角色名的匹配别名：全名、去空格拼接、首词、末词，均小写。"""
    raw = name.strip()
    if not raw:
        return []
    words = raw.split()
    variants = {raw.lower(), raw.replace(" ", "").lower(), words[0].lower(), words[-1].lower()}
    return [v for v in variants if v]


def _fetch_category_names(url: str, timeout: int) -> List[str]:
    request = urllib.request.Request(url, headers={"User-Agent": CHARACTER_USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, list):
        raise ValueError("角色分类返回格式错误")
    names = [item["_sName"] for item in data
             if isinstance(item, dict) and isinstance(item.get("_sName"), str)
             and item["_sName"].strip()]
    if not names:
        raise ValueError("角色分类列表为空")
    return names


def fetch_character_names(url: str = GAMEBANANA_CATEGORIES_URL,
                          timeout: int = CHARACTER_FETCH_TIMEOUT) -> List[str]:
    names = _fetch_category_names(url, timeout)
    try:
        names.extend(_fetch_category_names(SUNBRINGER_SUBCATEGORIES_URL, timeout))
    except Exception:
        pass  # 二级分类失败时保留顶层角色列表
    return list(dict.fromkeys(names))


def set_character_names(names: List[str]) -> None:
    global _character_aliases_cache
    data = _read_settings()
    data[CHARACTERS_SETTINGS_KEY] = list(names)
    _write_settings(None, data)
    _character_aliases_cache = None


def character_aliases() -> List[Tuple[str, str]]:
    """官方别名在前，硬编码别名兜底；结果缓存到模块级变量。"""
    global _character_aliases_cache
    if _character_aliases_cache is None:
        aliases: List[Tuple[str, str]] = []
        names = _read_settings().get(CHARACTERS_SETTINGS_KEY, [])
        if isinstance(names, list):
            for name in names:
                if isinstance(name, str) and name.strip():
                    for alias in _alias_variants(name):
                        aliases.append((alias, name.strip()))
        aliases.extend(Mod.CHARACTER_ALIASES)
        _character_aliases_cache = aliases
    return _character_aliases_cache


_CAMEL_TOKEN_RE = re.compile(r"[A-Z]+(?=[A-Z][a-z]|\d|$)|[A-Z][a-z]*|\d+")


def _camel_tokens(text: str) -> List[str]:
    """TextureOverrideMiyabiBody -> ['Miyabi', 'Body']。"""
    return [t for t in _CAMEL_TOKEN_RE.findall(text) if t]


def canonical_character(char: str, official_names: Optional[List[str]] = None) -> str:
    """硬编码短别名归一到官方全名，避免同一角色被拆成两个组。"""
    if official_names is None:
        value = _read_settings().get(CHARACTERS_SETTINGS_KEY, [])
        official_names = value if isinstance(value, list) else []
    name = (char or "").strip()
    for official in official_names:
        if not isinstance(official, str) or not official.strip():
            continue
        clean = official.strip()
        if clean.lower() == name.lower() or clean.lower().split()[0] == name.lower():
            return clean
    return name


def _aliases_from_names(names: List[str]) -> Dict[str, str]:
    """官方名优先，硬编码别名兜底；只保留精确 token 可命中的形式。"""
    aliases: Dict[str, str] = {}
    for name in names:
        if isinstance(name, str) and name.strip():
            for alias in _alias_variants(name):
                aliases.setdefault(alias, name.strip())
    for alias, char in Mod.CHARACTER_ALIASES:
        aliases.setdefault(alias.lower(), char)
    return aliases


def _ini_votes(mod: "Mod", official_names: Optional[List[str]] = None) -> Counter:
    """按 [TextureOverride<角色名>...] 段名前缀精确投票，避免子串误伤。"""
    if official_names is None:
        value = _read_settings().get(CHARACTERS_SETTINGS_KEY, [])
        official_names = value if isinstance(value, list) else []
    exact = _aliases_from_names(official_names)
    votes: Counter = Counter()
    for token in getattr(mod, "override_tokens", []):
        char = exact.get(token.strip().lower())
        if char:
            votes[canonical_character(char, official_names)] += 1
    return votes


def build_hash_table(mods: List["Mod"]) -> Dict[str, str]:
    """从已分类 mod 的 INI hash 学习映射；被多个角色共用的 hash 不采信。"""
    owners: Dict[str, set] = {}
    for mod in mods:
        char = getattr(mod, "character", "")
        if not char or char == UNCLASSIFIED:
            continue
        for h in getattr(mod, "ini_hashes", []):
            owners.setdefault(h, set()).add(char)
    return {h: next(iter(chars)) for h, chars in owners.items() if len(chars) == 1}


def classify_mods(mods: List["Mod"], path_override: Optional[Path] = None) -> List["Mod"]:
    """组合分类：人工覆盖 > hash > INI 段名投票 > 文件夹名；分类名统一为官方角色名。"""
    data = _read_settings(path_override)
    overrides = data.get(CHARACTER_OVERRIDES_KEY, {})
    if not isinstance(overrides, dict):
        overrides = {}
    official = data.get(CHARACTERS_SETTINGS_KEY, [])
    if not isinstance(official, list):
        official = []
    aliases = _aliases_from_names(official)

    def resolve(char: str) -> str:
        value = (char or "").strip()
        return aliases.get(value.lower(), canonical_character(value, official))

    overrides = {k: resolve(v) for k, v in overrides.items()}
    hash_table = data.get(HASH_CHARACTERS_KEY)
    if not isinstance(hash_table, dict):
        hash_table = build_hash_table(mods)
    hash_table = {h: resolve(c) for h, c in hash_table.items()}

    uncertain: List[Mod] = []
    for mod in mods:
        base = getattr(mod, "base_name", getattr(mod, "name", ""))
        if base in overrides:
            mod.character = overrides[base]
            continue
        if base.upper().startswith("OTHER_"):
            mod.character = UNCLASSIFIED
            continue
        matched: Counter = Counter()
        for h in getattr(mod, "ini_hashes", []):
            if h in hash_table:
                matched[hash_table[h]] += 1
        if matched and matched.most_common(1)[0][1] >= HASH_MATCH_MIN:
            mod.character = matched.most_common(1)[0][0]
            continue
        votes = _ini_votes(mod, official)
        if votes:
            top, count = votes.most_common(1)[0]
            if count >= INI_VOTE_MIN and count / sum(votes.values()) >= INI_VOTE_RATIO:
                mod.character = resolve(top)
                continue
        mod.character = resolve(mod.character)
        if not mod.character or mod.character == UNCLASSIFIED:
            uncertain.append(mod)

    if (data.get(CHARACTER_OVERRIDES_KEY) != overrides
            or data.get(HASH_CHARACTERS_KEY) != hash_table):
        data[CHARACTER_OVERRIDES_KEY] = overrides
        data[HASH_CHARACTERS_KEY] = hash_table
        _write_settings(path_override, data)
    return uncertain


def set_character_override(base_name: str, character: str,
                           path_override: Optional[Path] = None) -> None:
    data = _read_settings(path_override)
    overrides = data.get(CHARACTER_OVERRIDES_KEY, {})
    if not isinstance(overrides, dict):
        overrides = {}
    overrides[base_name] = character
    data[CHARACTER_OVERRIDES_KEY] = overrides
    _write_settings(path_override, data)


def show_startup_reminder(root: "tk.Tk") -> None:
    if not startup_reminder_enabled():
        return

    try:
        dialog = tk.Toplevel(root)
        set_window_icon(dialog)
        dialog.title("运行提醒")
        dialog.transient(root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS["bg"])

        tk.Label(dialog, text=STARTUP_REMINDER_TEXT, justify=tk.LEFT, wraplength=360, padx=12, pady=10,
                 font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["text"]).pack(fill=tk.X)

        dont_remind = tk.BooleanVar(master=dialog, value=False)
        tk.Checkbutton(dialog, text="以后不再提醒", variable=dont_remind,
                       font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["text"],
                       activebackground=COLORS["bg"], selectcolor=COLORS["surface"]).pack(anchor=tk.W, padx=12, pady=(0, 8))

        def on_ok():
            try:
                if dont_remind.get():
                    set_startup_reminder_enabled(False)
            finally:
                dialog.destroy()

        ttk.Button(dialog, text="知道了", style="Accent.TButton", command=on_ok).pack(pady=(0, 10))

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

        # 居中：先量真实尺寸再算坐标
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() - dialog.winfo_reqwidth()) // 2
        y = (dialog.winfo_screenheight() - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")
    except Exception:
        return

    dialog.wait_window(dialog)


def confirm_screenshot(root: "tk.Tk", message: str) -> bool:
    """截图确认框；勾选不再提醒后直接返回 True，不再弹窗。"""
    if not screenshot_confirm_enabled():
        return True

    result = {"ok": False}
    dialog = tk.Toplevel(root)
    dialog.title("截图为预览图")
    dialog.transient(root)
    dialog.grab_set()
    dialog.resizable(False, False)
    dialog.configure(bg=COLORS["bg"])

    tk.Label(dialog, text=message, justify=tk.LEFT, wraplength=360, padx=12, pady=10,
             font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["text"]).pack(fill=tk.X)
    dont_remind = tk.BooleanVar(master=dialog, value=False)
    tk.Checkbutton(dialog, text="以后不再提醒", variable=dont_remind,
                   font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["text"],
                   activebackground=COLORS["bg"], selectcolor=COLORS["surface"]
                   ).pack(anchor=tk.W, padx=12, pady=(0, 8))

    def on_ok():
        try:
            if dont_remind.get():
                set_screenshot_confirm_enabled(False)
        finally:
            result["ok"] = True
            dialog.destroy()

    buttons = ttk.Frame(dialog)
    buttons.pack(pady=(0, 10))
    ttk.Button(buttons, text="确定", style="Accent.TButton", command=on_ok).pack(side=tk.LEFT, padx=4)
    ttk.Button(buttons, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=4)
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

    dialog.update_idletasks()
    x = (dialog.winfo_screenwidth() - dialog.winfo_reqwidth()) // 2
    y = (dialog.winfo_screenheight() - dialog.winfo_reqheight()) // 2
    dialog.geometry(f"+{x}+{y}")
    dialog.wait_window(dialog)
    return result["ok"]


_ARROW_NAMES = ("vk_up", "vk_down", "vk_left", "vk_right")


def _is_arrow_key(key_text: str) -> bool:
    """方向键识别：VK 名称、0x25~0x28 十六进制码或箭头符号"""
    t = key_text.lower()
    if any(name in t for name in _ARROW_NAMES):
        return True
    if any(s in t for s in ("↑", "↓", "←", "→")):
        return True
    return re.search(r"\b0x2[5-8]\b", t) is not None


# 方向键显示为箭头符号，去掉 VK_/0x 前缀
_ARROW_TOKEN_RE = re.compile(
    r"\b(vk_up|vk_down|vk_left|vk_right|vk_lbutton|vk_rbutton|vk_mbutton|0x2[5-8])\b",
    re.IGNORECASE,
)
_ARROW_SYMBOLS = {
    "vk_up": "↑", "vk_down": "↓", "vk_left": "←", "vk_right": "→",
    "vk_lbutton": "左键", "vk_rbutton": "右键", "vk_mbutton": "中键",
    "0x25": "←", "0x26": "↑", "0x27": "→", "0x28": "↓",
}


def _symbolize_arrows(key_text: str) -> str:
    return _ARROW_TOKEN_RE.sub(lambda m: _ARROW_SYMBOLS[m.group(0).lower()], key_text)


# no_ 修饰键前缀（如 no_Shift）的条目不展示
_NO_MODIFIER_RE = re.compile(r"\bno_(?:shift|ctrl|alt|windows|modifiers)\b", re.IGNORECASE)


def _strip_no_modifiers(key_text: str) -> str:
    """展示时剔除 no_ 修饰键前缀（如 no_Shift），保留其余按键（含 "/" 这类菜单键）"""
    cleaned = _NO_MODIFIER_RE.sub(" ", key_text)
    return re.sub(r"\s+", " ", cleaned).strip()


class Mod:
    """Mod information"""

    PREVIEW_DIR_NAME = "preview"
    PREVIEW_EXTS = {".png", ".gif", ".ppm", ".pgm"}
    CHARACTER_ALIASES: List[Tuple[str, str]] = [
        ("万叶", "万叶"),
        ("wanye", "万叶"),
        ("wanyei", "万叶"),
        ("yixuan", "Yixuan"),
        ("yuxiang", "Yixuan"),
        ("yuxian", "Yixuan"),
        ("仪玄", "Yixuan"),
        ("仪泓", "Yixuan"),
        ("御泓", "Yixuan"),
        ("jane", "Jane Doe"),
        ("janedoe", "Jane Doe"),
        ("简", "Jane Doe"),
        ("roxy", "Roxy Ifrita Pryce"),
        ("roxyoutfitredesignmod", "Roxy Ifrita Pryce"),
        ("velina", "Velina Airgid"),
        ("velinalune", "Velina Airgid"),
        ("belle", "Belle"),
        ("bellebunny", "Belle"),
        ("nicole", "Nicole Demara"),
        ("nicolearia", "Nicole Demara"),
        ("phoenix", "Phoenix Reffaella"),
        ("phoenixmaid", "Phoenix Reffaella"),
        ("remielledan", "Remielle Dan"),
        ("remiel", "Remielle Dan"),
        ("sigrid", "Sigrid de L'Azur"),
        ("vivian", "Vivian Banshee"),
        ("yuzuha", "Yuzuha Ukinami"),
        ("eyelyn", "Evelyn Chevalier"),
        ("wilhelmina", "Evelyn Chevalier"),
        ("astrayao", "Astra Yao"),
        ("exeyao", "Astra Yao"),
        ("yeshunguang", "Ye Shunguang"),
        ("yeshunguangnsfwtogglerecolor_567ff", "Ye Shunguang"),
        ("promeia", "Promeia"),
        ("claret", "Claret Flint"),
        ("eldreda", "Eldreda"),
        ("rina", "Alexandrina Sebastiane"),
    ]

    def __init__(self, path: Path):
        self.path = path
        self.name = path.name
        self.base_name = mod_base_name(self.name)
        self.is_enabled = not self.name.startswith("DISABLED")
        self.display_name = self._get_display_name()
        self.character = self._detect_character()
        self.description = ""
        self.version = ""
        self.author = ""
        self.files: List[str] = []
        self.ini_files: List[str] = []
        self.file_count = 0
        self.total_size: int = 0
        self.preview_image_path: Optional[Path] = None
        self.toggle_keys: List[Dict[str, str]] = []
        self._scan_mod()
        self.preview_image_path = self._find_preview_image()
        self.toggle_keys = self._parse_toggle_keys()
        self.override_tokens: List[str] = []
        self.ini_hashes: List[str] = []
        self._parse_character_signals()

    def _get_display_name(self) -> str:
        if self.is_enabled:
            return self.name
        return self.name.replace("DISABLED", "").lstrip("_").strip()

    def _detect_character(self) -> str:
        texts = [self.name, self.display_name]
        lowered = [t.strip().lower() for t in texts if isinstance(t, str) and t.strip()]
        best_len = 0
        best_char = ""
        for alias, char in character_aliases():
            al = alias.strip().lower()
            if not al:
                continue
            for t in lowered:
                if al in t and len(al) > best_len:
                    best_len = len(al)
                    best_char = char
        return best_char if best_char else "未分类/其他"

    def _scan_mod(self):
        if not self.path.exists():
            return
        for item in self.path.rglob("*"):
            if item.is_file():
                rel_path = item.relative_to(self.path)
                self.files.append(str(rel_path))
                self.file_count += 1
                self.total_size += item.stat().st_size
                if item.suffix.lower() == ".ini":
                    self.ini_files.append(str(rel_path))
                    self._parse_ini(item)

    def _parse_ini(self, ini_path: Path):
        try:
            config = configparser.ConfigParser()
            config.read(ini_path, encoding='utf-8')
            if config.has_section('Constants'):
                if config.has_option('Constants', 'mod_name'):
                    self.display_name = config.get('Constants', 'mod_name')
                if config.has_option('Constants', 'mod_description'):
                    self.description = config.get('Constants', 'mod_description')
                if config.has_option('Constants', 'mod_version'):
                    self.version = config.get('Constants', 'mod_version')
                if config.has_option('Constants', 'mod_author'):
                    self.author = config.get('Constants', 'mod_author')
        except Exception:
            pass

    def _get_total_size(self) -> int:
        # 已在 _scan_mod 时缓存，避免重复遍历统计
        return self.total_size

    def get_size_display(self) -> str:
        size = self.total_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} GB"

    def _find_preview_image(self) -> Optional[Path]:
        preview_dir = self.path / self.PREVIEW_DIR_NAME
        if not preview_dir.exists() or not preview_dir.is_dir():
            return None
        candidates = sorted(
            [p for p in preview_dir.iterdir() if p.is_file()],
            key=lambda p: p.name.lower(),
        )
        for p in candidates:
            if p.suffix.lower() in self.PREVIEW_EXTS:
                return p
        return None

    def get_preview_status(self) -> Tuple[Optional[Path], str]:
        """Return (loadable_path_or_None, status_message)."""
        preview_dir = self.path / self.PREVIEW_DIR_NAME
        if not preview_dir.exists() or not preview_dir.is_dir():
            return None, "无预览图（请在 mod 内创建 preview/ 文件夹并放入 PNG/GIF）"
        candidates = sorted(
            [p for p in preview_dir.iterdir() if p.is_file()],
            key=lambda p: p.name.lower(),
        )
        if not candidates:
            return None, "无预览图（preview/ 文件夹为空）"
        for p in candidates:
            if p.suffix.lower() in self.PREVIEW_EXTS:
                return p, ""
        return None, "格式不支持预览，请使用 PNG/GIF"

    def _parse_toggle_keys(self) -> List[Dict[str, str]]:
        """Parse [Key*] sections from ini files for display-only toggle info."""
        results: List[Dict[str, str]] = []
        if not self.path.exists():
            return results
        ini_paths = sorted(self.path.rglob("*.ini"), key=lambda p: str(p).lower())
        for ini_path in ini_paths:
            try:
                text = ini_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            rel = str(ini_path.relative_to(self.path))
            results.extend(self._parse_toggle_keys_from_text(text, rel))
        return results

    def _parse_character_signals(self) -> None:
        """收集 INI 段名 token 与 hash，供自动分类使用。"""
        for rel in self.ini_files:
            try:
                text = (self.path / rel).read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            for section in re.findall(r"(?m)^\[TextureOverride([^\]]+)\]", text):
                self.override_tokens.extend(_camel_tokens(section))
            self.ini_hashes.extend(
                h.lower() for h in re.findall(r"(?im)^\s*hash\s*=\s*([0-9a-f]{8})", text)
            )

    def _parse_toggle_keys_from_text(self, text: str, source: str) -> List[Dict[str, str]]:
        entries: List[Dict[str, str]] = []
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1].strip()
                if section.lower().startswith("key"):
                    key_val = ""
                    back_val = ""
                    type_val = ""
                    cond_val = ""
                    vars_list: List[str] = []
                    j = i + 1
                    while j < len(lines):
                        s = lines[j].strip()
                        if s.startswith("[") and s.endswith("]"):
                            break
                        if not s or s.startswith(";") or s.startswith("#"):
                            j += 1
                            continue
                        if "=" in s:
                            left, right = s.split("=", 1)
                            lname = left.strip().lower()
                            rval = right.strip()
                            if lname == "key":
                                key_val = rval
                            elif lname == "back":
                                back_val = rval
                            elif lname == "type":
                                type_val = rval
                            elif lname == "condition":
                                cond_val = rval
                            elif left.strip().startswith("$") and rval:
                                vars_list.append(left.strip() + " = " + rval)
                        j += 1
                    if key_val or back_val or type_val or vars_list:
                        if back_val and key_val:
                            key_display = key_val + " / " + back_val
                        else:
                            key_display = key_val or back_val
                        entries.append({
                            "section": section,
                            "key": key_display,
                            "type": type_val,
                            "condition": cond_val,
                            "vars": "; ".join(vars_list),
                            "source": source,
                        })
                    i = j
                    continue
            i += 1
        return entries


def mod_base_name(name: str) -> str:
    """禁用文件夹名 → 基础名（收藏键，与启用/禁用同名逻辑）"""
    return name.replace("DISABLED", "").lstrip("_").strip()


def mod_matches_query(mod, query: str) -> bool:
    q = query.strip().lower()
    if not q:
        return True
    return q in mod.display_name.lower() or q in (mod.character or "").lower()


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


class ModManager:
    """ZZMI Mod Manager"""

    def __init__(self, xxmi_path: Optional[str] = None):
        if xxmi_path:
            self.xxmi_path = Path(xxmi_path)
        else:
            self.xxmi_path = self._find_xxmi_path()

        if not self.xxmi_path.exists():
            raise FileNotFoundError(f"XXMI Launcher not found: {self.xxmi_path}")

        self.mods_path = self.xxmi_path / "ZZMI" / "Mods"
        if not self.mods_path.exists():
            raise FileNotFoundError(f"ZZMI Mods not found: {self.mods_path}")

        self.mods: Dict[str, Mod] = {}
        self.refresh_mods()

    def _find_xxmi_path(self) -> Path:
        possible_paths = [
            Path.home() / "AppData" / "Roaming" / "XXMI Launcher",
            Path.home() / "AppData" / "Local" / "XXMI Launcher",
        ]
        for path in possible_paths:
            if path.exists() and (path / "ZZMI").exists():
                return path
        return Path.home() / "AppData" / "Roaming" / "XXMI Launcher"

    def refresh_mods(self):
        self.mods.clear()
        if not self.mods_path.exists():
            return
        for item in self.mods_path.iterdir():
            if item.is_dir():
                mod = Mod(item)
                self.mods[mod.name] = mod
        self.uncertain_mods = classify_mods(list(self.mods.values()))

    def list_mods(self) -> List[Mod]:
        return sorted(self.mods.values(), key=lambda m: m.display_name.lower())

    def get_mod(self, mod_name: str) -> Optional[Mod]:
        return self.mods.get(mod_name)

    def enable_mod(self, mod_name: str) -> bool:
        mod = self.get_mod(mod_name)
        if not mod:
            disabled_name = f"DISABLED_{mod_name}"
            mod = self.get_mod(disabled_name)
        if not mod or mod.is_enabled:
            return False

        new_name = mod.name.replace("DISABLED", "").lstrip("_").strip()
        if not new_name:
            new_name = mod.name.replace("DISABLED", "")

        try:
            mod.path.rename(self.mods_path / new_name)
            self.refresh_mods()
            return True
        except Exception:
            return False

    def disable_mod(self, mod_name: str) -> bool:
        mod = self.get_mod(mod_name)
        if not mod:
            disabled_name = f"DISABLED_{mod_name}"
            mod = self.get_mod(disabled_name)
        if not mod or not mod.is_enabled:
            return False

        try:
            mod.path.rename(self.mods_path / ("DISABLED_" + mod.name))
            self.refresh_mods()
            return True
        except Exception:
            return False

    def toggle_mod(self, mod_name: str) -> bool:
        mod = self.get_mod(mod_name)
        if not mod:
            disabled_name = f"DISABLED_{mod_name}"
            mod = self.get_mod(disabled_name)
        if not mod:
            return False

        if mod.is_enabled:
            return self.disable_mod(mod_name)
        else:
            return self.enable_mod(mod_name)

    def delete_mod(self, mod_name: str) -> bool:
        """永久删除 mod 文件夹（兼容禁用前缀），成功后刷新列表。"""
        mod = self.get_mod(mod_name)
        if not mod:
            disabled_name = f"DISABLED_{mod_name}"
            mod = self.get_mod(disabled_name)
        if not mod:
            return False

        try:
            shutil.rmtree(mod.path)
            self.refresh_mods()
            return True
        except Exception:
            return False

    def backup_mods(self) -> Tuple[bool, str]:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = self.xxmi_path / "Backups" / ("mods_backup_" + timestamp)
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(self.mods_path, backup_dir / "Mods", dirs_exist_ok=True)
            info = {
                "timestamp": datetime.datetime.now().isoformat(),
                "mods_count": len(self.mods),
                "enabled_count": sum(1 for m in self.mods.values() if m.is_enabled),
            }
            with open(backup_dir / "backup_info.json", 'w', encoding='utf-8') as f:
                json.dump(info, f, indent=2, ensure_ascii=False)
            return True, str(backup_dir)
        except Exception as e:
            return False, str(e)

    def get_statistics(self) -> dict:
        total = len(self.mods)
        enabled = sum(1 for m in self.mods.values() if m.is_enabled)
        total_size = sum(m.total_size for m in self.mods.values())
        return {
            "total": total,
            "enabled": enabled,
            "disabled": total - enabled,
            "size": self._format_size(total_size)
        }

    def _format_size(self, size: int) -> str:
        size_float = float(size)
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_float < 1024.0:
                return f"{size_float:.1f} {unit}"
            size_float /= 1024.0
        return f"{size_float:.1f} GB"


class ModManagerGUI:
    """GUI界面类"""

    def __init__(self, root: tk.Tk, manager: ModManager):
        self.root = root
        self.manager = manager
        self.selected_mod: Optional[Mod] = None
        self.preview_photo = None  # keep reference to avoid GC
        self.mod_row_index: Dict[str, str] = {}  # mod name -> tree iid
        self.mod_row_name: Dict[str, str] = {}  # tree iid -> mod name
        self.favorites: Set[str] = favorite_mods()
        self._menu_target: Optional[str] = None
        self._menu_mods: List[Mod] = []
        self.multi_select = False
        self._prompted_uncertain: Set[str] = set()
        self.always_on_top = always_on_top_enabled()

        # 窗口配置
        self.root.title("ZZMI Mod Manager")
        self.root.geometry("1100x840")
        self.root.minsize(900, 550)

        # 统一皮肤（先于控件创建，ttk 样式才能生效）
        _configure_styles(ttk.Style())

        # 创建主框架
        self._create_widgets()
        self._update_always_on_top()

        # 初始化数据
        self._refresh_list()
        self.root.after(0, self._prompt_uncertain_characters)

    def _create_widgets(self):
        """创建界面组件"""
        # 字体设置
        self.status_font = FONT_SMALL
        self.info_font = FONT_BODY
        self.title_font = FONT_TITLE

        # 主容器
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 顶部工具栏
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(toolbar, text="↻ 刷新", style="Accent.TButton",
                   command=self._refresh_list).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="更新角色分类",
                   command=self._update_characters).pack(side=tk.LEFT, padx=2)
        self.multi_select_btn = ttk.Button(toolbar, text="多选模式",
                                           command=self._toggle_multi_select)
        self.multi_select_btn.pack(side=tk.LEFT, padx=2)
        self.always_on_top_btn = ttk.Button(toolbar, command=self._toggle_always_on_top)
        self.always_on_top_btn.pack(side=tk.LEFT, padx=2)

        ttk.Label(toolbar, text="搜索").pack(side=tk.RIGHT, padx=2)
        self.search_var = tk.StringVar(value="")
        search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=24)
        search_entry.pack(side=tk.RIGHT)
        search_entry.bind('<KeyRelease>', lambda event: self._on_search_changed())

        # 中间区域：左列表 + 右详情面板
        content_pane = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        content_pane.pack(fill=tk.BOTH, expand=True, pady=5)

        # 左侧模块列表（无边框，右边界交给分割线）
        list_frame = ttk.Frame(content_pane, padding=6)
        content_pane.add(list_frame, weight=3)
        ttk.Label(list_frame, text="Mod 列表", font=FONT_SMALL,
                  foreground=COLORS["muted"]).pack(anchor=tk.W)

        self.mod_tree = ttk.Treeview(
            list_frame,
            show="tree",
            selectmode="extended",
        )
        self.mod_tree.heading("#0", text="名称")
        self.mod_tree.column("#0", width=330, minwidth=160, stretch=True)
        self.mod_tree.tag_configure("group", background=COLORS["group_bg"],
                                    foreground=COLORS["group_text"], font=FONT_TITLE)

        # 先让滚动条占位，列表缩窄时 Treeview（reqwidth 受列宽影响）才不会把它挤出去
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL,
                                  command=self.mod_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.mod_tree.config(yscrollcommand=scrollbar.set)
        self.mod_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.mod_tree.bind("<Button-1>", self._on_left_click)
        self.mod_tree.bind("<<TreeviewSelect>>", self._on_select)
        self.mod_tree.bind("<Double-Button-1>", self._on_double_click)
        self.mod_tree.bind("<Button-3>", self._on_right_click)

        self.dot_enabled, self.dot_disabled = _make_status_dots()

        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="★ 收藏", command=self._on_favorite_menu)
        self.context_menu.add_command(label="设置角色分类…", command=self._on_classify_menu)
        self.context_menu.add_command(label="删除 Mod", command=self._on_delete_menu)

        # 右侧详情面板（左侧留白，标题不贴分割线）
        detail_wrap = ttk.Frame(content_pane, padding=(6, 0, 0, 0))
        content_pane.add(detail_wrap, weight=2)
        detail_frame = ttk.Frame(detail_wrap, padding=8)
        detail_frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(detail_frame, text="Mod信息", font=self.title_font).pack(anchor=tk.W)

        # 预览图在左，文字描述在右
        detail_row = ttk.Frame(detail_frame)
        detail_row.pack(fill=tk.X, pady=(0, 8))

        preview_box = ttk.Frame(detail_row)
        preview_box.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        self.preview_label = tk.Label(
            preview_box,
            text="无预览图（请在 mod 内创建 preview/ 文件夹并放入 PNG/GIF）",
            font=self.info_font,
            width=PREVIEW_BOX_WIDTH,
            height=12,
            bg=COLORS["surface"], highlightthickness=1, highlightbackground=COLORS["border"],
            anchor=tk.CENTER,
            justify=tk.CENTER,
            wraplength=PREVIEW_IMAGE_WIDTH - 10,
        )
        self.preview_label.pack(side=tk.TOP)
        ttk.Button(preview_box, text="📷 截图为预览图",
                   command=self._on_screenshot_preview).pack(side=tk.BOTTOM, fill=tk.X)

        info_frame = ttk.Frame(detail_row)
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.info_title_var = tk.StringVar(value="未选择 Mod")
        ttk.Label(info_frame, textvariable=self.info_title_var, font=self.title_font).pack(anchor=tk.W)

        self.info_basic_var = tk.StringVar(value="")
        ttk.Label(info_frame, textvariable=self.info_basic_var, font=self.info_font, foreground=COLORS["muted"], wraplength=220, justify=tk.LEFT).pack(anchor=tk.W, pady=(2, 0))

        ttk.Label(detail_frame, text="服饰/部件切换按键（仅展示）", font=self.title_font).pack(anchor=tk.W)
        # 与 Mod 列表共用 ttk 胶囊滚动条，外观保持一致
        toggle_frame = ttk.Frame(detail_frame)
        toggle_frame.pack(fill=tk.BOTH, expand=True, pady=(4, 0))
        self.toggle_text = tk.Text(
            toggle_frame, font=FONT_MONO, wrap=tk.WORD, height=12,
            bg=COLORS["surface"], fg=COLORS["text"],
            highlightthickness=1, highlightbackground=COLORS["border"],
        )
        # 先让滚动条占位，详情面板缩窄时 Text 才不会把它挤成 1px
        toggle_scrollbar = ttk.Scrollbar(toggle_frame, orient=tk.VERTICAL,
                                         command=self.toggle_text.yview)
        toggle_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.toggle_text.config(yscrollcommand=toggle_scrollbar.set)
        self.toggle_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.toggle_text.insert("1.0", "未检测到切换按键配置")
        self.toggle_text.config(state="disabled")

        # 底部状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var,
                               anchor=tk.W, font=FONT_SMALL)
        status_bar.pack(fill=tk.X, pady=5)

        # 绑定关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _refresh_list(self):
        """刷新mod列表"""
        self.manager.refresh_mods()
        self._update_listbox()
        self._update_status()

    def _update_status(self):
        stats = self.manager.get_statistics()
        query = self.search_var.get().strip()
        if query:
            shown = sum(len(items) for _, items in
                        grouped_mods(self.manager.list_mods(), self.favorites, query))
            self.status_var.set(f"匹配: {shown} / 总计: {stats['total']}")
        else:
            self.status_var.set("总计: " + str(stats['total']) + " | 启用: " + str(stats['enabled']) + " | 禁用: " + str(stats['disabled']))

    def _on_search_changed(self):
        self._update_listbox()
        self._update_status()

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
                text=char + " (" + str(len(mods_in_group)) + ")",
                tags=("group",),
            )
            for mod in mods_in_group:
                iid = mod.name
                self.mod_tree.insert(
                    "", tk.END, iid=iid,
                    image=self.dot_enabled if mod.is_enabled else self.dot_disabled,
                    text=("★ " if mod.base_name in self.favorites else "") + mod.display_name,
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

    def _selected_mods(self) -> List[Mod]:
        mods = []
        for iid in self.mod_tree.selection():
            mod_name = self.mod_row_name.get(iid)
            mod = self.manager.get_mod(mod_name) if mod_name else None
            if mod is not None:
                mods.append(mod)
        return mods

    def _get_selected_mod_or_none(self) -> Optional[Mod]:
        """根据当前选中行解析 mod（组头返回 None）"""
        selection = self.mod_tree.selection()
        if not selection:
            return None
        mod_name = self.mod_row_name.get(selection[0])
        if not mod_name:
            return None
        return self.manager.get_mod(mod_name)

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

    def _on_favorite_menu(self):
        base_names = [m.base_name for m in getattr(self, "_menu_mods", [])]
        if not base_names:
            base_name = getattr(self, "_menu_target", None)
            if base_name is None:
                return
            self._set_favorite(base_name, base_name not in self.favorites)
            return
        add = any(b not in self.favorites for b in base_names)
        try:
            for b in base_names:
                set_mod_favorite(b, add)
        except Exception as e:
            self.status_var.set("收藏保存失败: " + str(e))
            return
        for b in base_names:
            if add:
                self.favorites.add(b)
            else:
                self.favorites.discard(b)
        self._update_listbox()

    def _on_classify_menu(self):
        mods = getattr(self, "_menu_mods", [])
        if not mods:
            base_name = getattr(self, "_menu_target", None)
            if base_name is None:
                return
            mods = [m for m in self.manager.list_mods() if m.base_name == base_name]
            if not mods:
                return
        if len(mods) == 1:
            def on_save(selected: str):
                self._apply_character_choice(mods[0], selected)
            prompt = "请选择该 Mod 的角色分类："
        else:
            def on_save(selected: str):
                self._apply_character_choice_batch(mods, selected)
            prompt = f"请选择这 {len(mods)} 个 Mod 的角色分类："
        self._ask_character(mods[0], "手动分类", prompt, on_save)

    def _delete_mods(self, mods: List[Mod]) -> None:
        """批量删除并刷新一次，结果写入状态栏。"""
        deleted = 0
        failed: List[str] = []
        for mod in mods:
            if self.manager.delete_mod(mod.name):
                deleted += 1
            else:
                failed.append(mod.display_name)
        self._refresh_list()
        if failed:
            self.status_var.set(f"已删除 {deleted} 项，失败: " + "、".join(failed))
        else:
            self.status_var.set(f"已删除 {deleted} 项")

    def _on_delete_menu(self):
        """右键菜单删除：先确认，再逐个删除（支持多选）。"""
        mods = list(getattr(self, "_menu_mods", []))
        if not mods:
            return
        names = "、".join(m.display_name for m in mods)
        dialog = tk.Toplevel(self.root)
        set_window_icon(dialog)
        dialog.title("删除 Mod")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS["bg"])
        tk.Label(dialog, text="确定要永久删除以下 Mod 吗？此操作不可恢复。",
                 font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["text"]).pack(
                     anchor=tk.W, padx=12, pady=(12, 4))
        tk.Label(dialog, text=names, font=FONT_TITLE, wraplength=360,
                 justify=tk.LEFT, bg=COLORS["bg"], fg=COLORS["text"]).pack(
                     anchor=tk.W, padx=12, pady=(0, 10))

        def on_ok():
            dialog.destroy()
            self._delete_mods(mods)

        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=(0, 10))
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="删除", style="Accent.TButton",
                   command=on_ok).pack(side=tk.LEFT, padx=4)
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() - dialog.winfo_reqwidth()) // 2
        y = (dialog.winfo_screenheight() - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")

    def _update_always_on_top(self):
        self.root.attributes("-topmost", self.always_on_top)
        self.always_on_top_btn.config(
            text="📌 取消置顶" if self.always_on_top else "📌 置顶")

    def _toggle_always_on_top(self):
        self.always_on_top = not self.always_on_top
        set_always_on_top_enabled(self.always_on_top)
        self._update_always_on_top()

    def _toggle_multi_select(self):
        self.multi_select = not self.multi_select
        selection = self.mod_tree.selection()
        if selection:
            self.mod_tree.selection_remove(*selection)
        self.selected_mod = None
        self._update_detail_panel(None)
        self.multi_select_btn.config(text="退出多选" if self.multi_select else "多选模式")
        self.status_var.set("多选模式：普通点击累加，Ctrl/Shift 范围选择"
                            if self.multi_select else "已退出多选")

    def _accumulate_selection(self, iid: str):
        selection = self.mod_tree.selection()
        if iid in selection:
            self.mod_tree.selection_remove(iid)
        else:
            self.mod_tree.selection_add(iid)

    def _on_left_click(self, event):
        """组头不参与选择；多选模式下普通点击累加，Ctrl/Shift 交给 Treeview。"""
        iid = self.mod_tree.identify_row(event.y)
        if iid and not self.mod_row_name.get(iid):
            return "break"
        if (getattr(self, "multi_select", False) and iid
                and not getattr(event, "state", 0) & 0x0005):
            self.root.after(0, lambda: self._accumulate_selection(iid))
            return "break"
        return None

    def _on_screenshot_preview(self):
        mod = getattr(self, "selected_mod", None)
        if mod is None:
            if hasattr(self, "status_var"):
                self.status_var.set("请先在左侧选择一个 Mod")
            return
        target = mod.path / mod.PREVIEW_DIR_NAME / "preview.png"
        message = ("确定后本窗口将隐藏，3 秒后截取当前活动窗口并保存为该 Mod 的预览图。\n"
                   "请在这段时间内切换到要截图的窗口。")
        if target.exists():
            message += "\n\n已有 preview.png，将被覆盖。"
        if not confirm_screenshot(self.root, message):
            return
        self.root.withdraw()
        self.root.after(3000, self._save_screenshot, mod, target)

    def _save_screenshot(self, mod, target):
        error = None
        try:
            if ImageGrab is None:
                raise RuntimeError("未安装 Pillow，无法截图")
            hwnd = foreground_window_handle()
            if not hwnd:
                raise RuntimeError("没有可截图的活动窗口")
            target.parent.mkdir(parents=True, exist_ok=True)
            ImageGrab.grab(window=hwnd).save(target)
        except Exception as e:
            error = e
        finally:
            self.root.deiconify()
        if error is not None:
            messagebox.showerror("截图失败", str(error))
        else:
            self._update_detail_panel(mod)

    def _on_right_click(self, event):
        iid = self.mod_tree.identify_row(event.y)
        mod_name = self.mod_row_name.get(iid) if iid else None
        if not mod_name:
            return  # 组头/空白：不弹菜单
        mod = self.manager.get_mod(mod_name)
        if mod is None:
            return
        selected = self._selected_mods()
        if not any(m.name == mod.name for m in selected):
            self._select_mod_by_name(mod_name)
            selected = [mod]
        self._menu_mods = selected
        self._menu_target = mod.base_name
        label = "★ 取消收藏" if all(m.base_name in self.favorites for m in selected) else "★ 收藏"
        self.context_menu.entryconfigure(0, label=label)
        self.context_menu.tk_popup(event.x_root, event.y_root, 0)

    def _update_detail_panel(self, mod: Optional[Mod]):
        """更新右侧详情面板"""
        if mod is None:
            self.info_title_var.set("未选择 Mod")
            self.info_basic_var.set("")
            self._render_preview_image(None, "无预览图（请在 mod 内创建 preview/ 文件夹并放入 PNG/GIF）")
            self._set_toggle_text("未检测到切换按键配置")
            return

        status = "启用" if mod.is_enabled else "禁用"
        self.info_title_var.set(mod.display_name)
        basic = (
            "状态: " + status
            + "\n文件夹: " + mod.name
            + "\n角色分类: " + (mod.character or "未分类/其他")
            + "\n大小: " + mod.get_size_display() + " | 文件数: " + str(mod.file_count)
        )
        self.info_basic_var.set(basic)

        path, msg = mod.get_preview_status()
        self._render_preview_image(path, msg)
        self._set_toggle_text(self._format_toggle_keys_text(mod))

    def _render_preview_image(self, image_path: Optional[Path], fallback_msg: str):
        """渲染预览图到面板，按展示区宽度等比缩放"""
        self.preview_photo = None
        if image_path is None:
            self.preview_label.config(image="", text=fallback_msg,
                                      width=PREVIEW_BOX_WIDTH, height=12)
            return
        try:
            photo = tk.PhotoImage(file=str(image_path))
            target_w = PREVIEW_IMAGE_WIDTH
            w, h = photo.width(), photo.height()
            if w > 0 and h > 0 and w != target_w:
                scale = target_w / w
                if scale > 1:
                    factor = max(1, round(scale))
                    photo = photo.zoom(factor, factor)
                else:
                    factor = max(1, round(1 / scale))
                    photo = photo.subsample(factor, factor)
            self.preview_photo = photo
            self.preview_label.config(image=self.preview_photo, text="", width=0, height=0)
        except Exception:
            self.preview_label.config(image="", text="格式不支持预览，请使用 PNG/GIF",
                                      width=PREVIEW_BOX_WIDTH, height=12)

    def _format_toggle_keys_text(self, mod: Mod) -> str:
        if not mod.toggle_keys:
            return "未检测到切换按键配置"
        # 相同 section+key+type 合并为一条，来源/条件/状态去重后列在一起
        merged: Dict[Tuple[str, str, str], Dict[str, List[str]]] = {}
        order: List[Tuple[str, str, str]] = []
        for item in mod.toggle_keys:
            # 展示时去掉 no_ 修饰键（如 no_Shift），方向键显示为箭头符号
            key_text = _symbolize_arrows(_strip_no_modifiers(item.get("key", "")))
            if not key_text:
                continue  # 没有按键的条目不展示
            k = (item.get("section", ""), key_text, item.get("type", ""))
            if k not in merged:
                merged[k] = {"source": []}
                order.append(k)
            for f in ("source",):
                v = item.get(f, "")
                if v and v not in merged[k][f]:
                    merged[k][f].append(v)

        # 含方向键的条目排后面（稳定排序，组内保持原顺序）
        order.sort(key=lambda k: 1 if _is_arrow_key(k[1]) else 0)

        lines = []
        for idx, k in enumerate(order, 1):
            section, key, typ = k
            entry = merged[k]
            header = str(idx) + ". [" + section + "]"
            if entry["source"]:
                header += " (" + "; ".join(entry["source"]) + ")"
            lines.append(header)
            if key:
                lines.append("   按键: " + key)
            lines.append("")
        return "\n".join(lines).strip()

    def _set_toggle_text(self, text: str):
        self.toggle_text.config(state="normal")
        self.toggle_text.delete("1.0", tk.END)
        self.toggle_text.insert("1.0", text)
        self.toggle_text.config(state="disabled")

    def _on_select(self, event):
        """单选显示详情，多选显示数量；组头忽略。"""
        selection = self.mod_tree.selection()
        headers = [iid for iid in selection if not self.mod_row_name.get(iid)]
        if headers:
            self.mod_tree.selection_remove(*headers)
            selection = self.mod_tree.selection()
        mods = self._selected_mods()
        if len(mods) > 1:
            self.selected_mod = None
            if hasattr(self, "info_title_var"):
                self._update_detail_panel(None)
                self.info_title_var.set(f"已选 {len(mods)} 项")
                self.info_basic_var.set("右键可批量设置角色分类/收藏；双击只切换一项")
            return
        mod = mods[0] if mods else None
        if mod is not None:
            self.selected_mod = mod
            self._update_detail_panel(mod)

    def _on_double_click(self, event):
        """双击切换状态 - 始终只作用于双击的那一项"""
        iid = self.mod_tree.identify_row(event.y)
        mod_name = self.mod_row_name.get(iid) if iid else None
        mod = self.manager.get_mod(mod_name) if mod_name else None
        if mod is None:
            return

        success = self.manager.toggle_mod(mod.name)
        if success:
            self._refresh_list()
            # 状态栏显示提示，不弹窗
            new_status = "启用" if not mod.is_enabled else "禁用"
            self.status_var.set("已" + new_status + ": " + mod.display_name)
        else:
            self.status_var.set("切换失败: " + mod.display_name)

    def _apply_character_choice(self, mod: "Mod", character: str) -> None:
        """保存一次性确认的角色分类并刷新列表。"""
        set_character_override(mod.base_name, character)
        mod.character = character
        self._refresh_list()
        self.status_var.set("已设置角色分类: " + mod.display_name + " -> " + character)

    def _apply_character_choice_batch(self, mods: List["Mod"], character: str) -> None:
        """批量保存角色分类，一次落盘并刷新。"""
        for mod in mods:
            set_character_override(mod.base_name, character)
            mod.character = character
        self._refresh_list()
        self.status_var.set(f"已设置角色分类: {len(mods)} 项 -> {character}")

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
        choices = [UNCLASSIFIED] + sorted(n.strip() for n in names
                                         if isinstance(n, str) and n.strip())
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

    def _update_characters(self):
        """从 GameBanana 拉取官方角色分类并缓存。"""
        try:
            names = fetch_character_names()
            set_character_names(names)
        except Exception as e:
            self.status_var.set("角色分类更新失败: " + str(e))
            return
        self._refresh_list()
        self.status_var.set("已更新角色分类: " + str(len(names)) + " 个角色")

    def _on_closing(self):
        """关闭窗口时的处理"""
        self.root.destroy()


def main():
    """主函数"""
    try:
        # 任务栏图标分组必须在窗口创建前指定
        set_app_user_model_id()

        # 创建主窗口（先 realize，否则 wm_frame() 拿到的是临时句柄）
        root = tk.Tk()
        root.update_idletasks()
        set_window_icon(root)

        # 创建管理器
        manager = ModManager()

        # 创建GUI
        app = ModManagerGUI(root, manager)

        # 启动后弹出启动提醒
        root.after(0, show_startup_reminder, root)

        # 启动主循环
        root.mainloop()

    except FileNotFoundError as e:
        # 在没有GUI的情况下显示错误
        print("Error: " + str(e))
        print("Please ensure XXMI Launcher is properly installed")
        # 回退到控制台模式（同进程调用，避免 PyInstaller exe 找不到脚本）
        from zzmi_mod_manager_simple import main as simple_main
        simple_main()
        sys.exit(1)
    except Exception as e:
        print("Error: " + str(e))
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()