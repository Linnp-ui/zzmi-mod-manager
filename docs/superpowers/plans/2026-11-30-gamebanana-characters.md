# GameBanana Characters Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 加「角色分类」按钮，从 GameBanana API 拉取官方角色全名并缓存，用它替换现有短分类名。

**Architecture:** 标准库 `urllib.request` 拉取 JSON，名字缓存进现有 `settings.json` 的 `characters` 键；模块级别名缓存把官方名展开成多个匹配别名，插在硬编码别名前；`Mod._detect_character` 沿用最长匹配逻辑。按钮成功后刷新列表。

**Tech Stack:** Python 3.14 stdlib (urllib/json/tkinter/unittest)，Windows。

Test command：`$env:LM_LICENSE_FILE=''; C:\Users\13195\.local\bin\python.exe -m unittest discover -s tests -t . -v`

---

### Task 1: 拉取/缓存/别名生成 + 单元测试

**Files:**
- Modify: `zzmi_mod_manager_gui.py`（import urllib、常量、模块级函数、`Mod._detect_character`）
- Test: `tests/test_character_categories.py`（新建）

- [ ] **Step 1: 写失败测试**

```python
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import zzmi_mod_manager_gui as gui


def fake_response(payload: bytes):
    response = MagicMock()
    response.__enter__.return_value.read.return_value = payload
    return response


class CharacterFetchTest(unittest.TestCase):
    def test_fetch_parses_names_from_api(self):
        payload = json.dumps([{"_sName": "Velina Airgid"}, {"_sName": "Sunna"},
                              {"_sName": ""}, {"_x": "no name"}]).encode("utf-8")
        with patch.object(gui.urllib.request, "urlopen", return_value=fake_response(payload)) as call:
            names = gui.fetch_character_names()
        self.assertEqual(names, ["Velina Airgid", "Sunna"])
        self.assertEqual(call.call_args.args[0], gui.GAMEBANANA_CATEGORIES_URL)
        self.assertEqual(call.call_args.kwargs["timeout"], gui.CHARACTER_FETCH_TIMEOUT)

    def test_fetch_rejects_bad_json_and_empty_list(self):
        with patch.object(gui.urllib.request, "urlopen", return_value=fake_response(b"{bad")):
            with self.assertRaises(ValueError):
                gui.fetch_character_names()
        with patch.object(gui.urllib.request, "urlopen",
                          return_value=fake_response(json.dumps([]).encode("utf-8"))):
            with self.assertRaises(ValueError):
                gui.fetch_character_names()


class CharacterAliasTest(unittest.TestCase):
    def setUp(self):
        self.old_cache = gui._character_aliases_cache
        gui._character_aliases_cache = None

    def tearDown(self):
        gui._character_aliases_cache = self.old_cache

    def test_alias_variants(self):
        self.assertEqual(set(gui._alias_variants("Astra Yao")),
                         {"astra yao", "astrayao", "astra"})

    def test_official_names_win_over_fallback_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"characters": ["Astra Yao", "Ye Shunguang", "Velina Airgid"]}),
                            encoding="utf-8")
            with patch.object(gui, "settings_path", return_value=path):
                mod = object.__new__(gui.Mod)
                for folder, expected in [
                    ("astrayao_all-in-one_", "Astra Yao"),
                    ("yeshunguang_nsfw", "Ye Shunguang"),
                    ("velina_lune_bride_fix", "Velina Airgid"),
                ]:
                    mod.name = folder
                    mod.display_name = folder
                    self.assertEqual(mod._detect_character(), expected)

    def test_fallback_alias_works_without_cache(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(gui, "settings_path", return_value=Path(d) / "settings.json"):
                mod = object.__new__(gui.Mod)
                mod.name = "wanye_outfit"
                mod.display_name = "wanye_outfit"
                self.assertEqual(mod._detect_character(), "万叶")


class CharacterCacheTest(unittest.TestCase):
    def setUp(self):
        self.old_cache = gui._character_aliases_cache
        gui._character_aliases_cache = None

    def tearDown(self):
        gui._character_aliases_cache = self.old_cache

    def test_set_character_names_preserves_other_settings_and_resets_cache(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"favorite_mods": ["foo"],
                                        "show_startup_reminder": False}), encoding="utf-8")
            with patch.object(gui, "settings_path", return_value=path):
                gui.character_aliases()
                gui.set_character_names(["Sunna"])
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["characters"], ["Sunna"])
            self.assertEqual(data["favorite_mods"], ["foo"])
            self.assertFalse(data["show_startup_reminder"])
            self.assertIsNone(gui._character_aliases_cache)
```

- [ ] **Step 2:** 运行 `python -m unittest tests.test_character_categories -v`，确认 6 个错误（缺函数/常量）。

- [ ] **Step 3: 实现**

在 import 区加 `import urllib.request`。常量区加：

```python
GAMEBANANA_CATEGORIES_URL = "https://gamebanana.com/apiv11/ModCategory/30305/SubCategories"
CHARACTER_FETCH_TIMEOUT = 10
CHARACTERS_SETTINGS_KEY = "characters"
```

在 `set_mod_favorite` 之后加：

```python
_character_aliases_cache: Optional[List[Tuple[str, str]]] = None


def _alias_variants(name: str) -> List[str]:
    """官方角色名的匹配别名：全名、去空格拼接、首词，均小写。"""
    raw = name.strip()
    if not raw:
        return []
    variants = {raw.lower(), raw.replace(" ", "").lower(), raw.split()[0].lower()}
    return [v for v in variants if v]


def fetch_character_names(url: str = GAMEBANANA_CATEGORIES_URL,
                          timeout: int = CHARACTER_FETCH_TIMEOUT) -> List[str]:
    with urllib.request.urlopen(url, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, list):
        raise ValueError("角色分类返回格式错误")
    names = [item["_sName"] for item in data
             if isinstance(item, dict) and isinstance(item.get("_sName"), str)
             and item["_sName"].strip()]
    if not names:
        raise ValueError("角色分类列表为空")
    return names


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
```

把 `Mod._detect_character` 中 `for alias, char in self.CHARACTER_ALIASES:` 改为 `for alias, char in character_aliases():`。

- [ ] **Step 4:** 运行测试确认 52+6=58 tests OK；`py_compile` / `git diff --check` 干净。

- [ ] **Step 5: 提交** `git add ... && git commit -m "feat: fetch and cache GameBanana character names"`

---

### Task 2: 工具栏按钮 + 真实 GUI 验证

**Files:**
- Modify: `zzmi_mod_manager_gui.py`（`_create_widgets` 工具栏、新增 `_update_characters`）
- Test: `tests/test_character_categories.py`（按钮处理器 mock 测试）

- [ ] **Step 1: 写失败测试**

追加：

```python
class CharacterButtonTest(unittest.TestCase):
    def make_gui(self):
        obj = object.__new__(gui.ModManagerGUI)
        obj.status_var = MagicMock()
        obj.manager = MagicMock()
        obj._refresh_list = MagicMock()
        return obj

    def test_update_characters_success_refreshes_and_reports(self):
        obj = self.make_gui()
        with patch.object(gui, "fetch_character_names", return_value=["Sunna", "Aria"]), \
             patch.object(gui, "set_character_names") as save:
            obj._update_characters()
        save.assert_called_once_with(["Sunna", "Aria"])
        obj._refresh_list.assert_called_once_with()
        obj.status_var.set.assert_called_once_with("已更新角色分类: 2 个角色")

    def test_update_characters_failure_keeps_state(self):
        obj = self.make_gui()
        with patch.object(gui, "fetch_character_names", side_effect=OSError("timeout")), \
             patch.object(gui, "set_character_names") as save:
            obj._update_characters()
        save.assert_not_called()
        obj._refresh_list.assert_not_called()
        obj.status_var.set.assert_called_once_with("角色分类更新失败: timeout")
```

- [ ] **Step 2:** 运行确认 RED。

- [ ] **Step 3: 实现按钮与处理器**

在 `_create_widgets` 工具栏「统计」按钮之后加：

```python
        ttk.Button(toolbar, text="角色分类",
                   command=self._update_characters).pack(side=tk.LEFT, padx=2)
```

在 `_show_stats` 之前加：

```python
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
```

- [ ] **Step 4:** 全量测试 60 tests OK；`py_compile` / `git diff --check` 干净。

- [ ] **Step 5: 真实 Tk 验证（隔离 APPDATA）**

临时脚本：把 `APPDATA` 设为临时目录，调用 `fetch_character_names()`（真实网络）→ `set_character_names()` → 创建 `ModManagerGUI` → 打印前几个组头，确认出现官方全名（如 `Astra Yao`、`Jane Doe`、`Velina Airgid`），且状态栏提示正常。脚本不入库，结束后删除临时目录。

- [ ] **Step 6: 提交** `git commit -m "feat: add character category sync button"`

---

## Spec coverage

| Spec 章节 | 任务 |
| --- | --- |
| 1 接口与缓存 | Task 1 |
| 2 识别规则 | Task 1（别名 + 优先级） |
| 3 错误处理 | Task 1（fetch/set）+ Task 2（按钮处理器） |
| 4 测试 | Task 1/2 TDD + Task 2 真实 Tk |
