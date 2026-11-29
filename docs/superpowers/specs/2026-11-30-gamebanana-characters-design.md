# GameBanana 角色分类同步 — 设计 spec

日期：2026-11-30
状态：已批准（用户选「全部改用官方全名」+ 指示直接实现）
范围：仅 `zzmi_mod_manager_gui.py` + `tests/`。不改 README/exe/vbs。

## 背景与目标

现有角色识别靠硬编码别名表，新角色无法自动成组。GameBanana 提供公开接口：

`https://gamebanana.com/apiv11/ModCategory/30305/SubCategories`

返回 62 个角色对象，`_sName` 即官方角色全名（`Velina Airgid`、`Jane Doe`、`Ye Shunguang`、`Sunna`…）。目标是工具栏加按钮，点击拉取并缓存，之后用官方全名作为分类名和组名。

## 1. 接口与缓存

- 新增 `fetch_character_names(url, timeout) -> List[str]`：用 `urllib.request.urlopen` + `json.loads` 解析列表，提取非空 `_sName`；空列表或格式错误抛异常。超时 10 秒。请求必须带浏览器 `User-Agent`（`CHARACTER_USER_AGENT`），否则 GameBanana 返回 403。
- 缓存写入 `%APPDATA%\ZZMI Mod Manager\settings.json` 的 `characters` 键，沿用 `_read_settings` / `_write_settings` 的 read-merge-write + tmp/`os.replace`，不破坏 `favorite_mods` / `show_startup_reminder`。
- 模块级 `_character_aliases_cache`，启动只读本地缓存，不自动联网；按钮是唯一触发点。按钮成功后重置缓存并 `_refresh_list()`。

## 2. 识别规则

- 官方全名即分类名/组名：`Velina Airgid`、`Jane Doe`、`Ye Shunguang` 等。
- 每个官方名生成别名：全名小写、去空格拼接、第一个词，均小写。例如 `Astra Yao` → `astra yao` / `astrayao` / `astra`，都指向 `Astra Yao`。
- 官方别名列表放在硬编码 `Mod.CHARACTER_ALIASES` 之前；沿用现有「最长匹配优先、相同长度官方在前」逻辑，保证官方名覆盖旧短名。
- 硬编码表保留兜底，官方列表里没有的角色仍可识别。
- 匹配文本仍是文件夹名 + 显示名；不引入 INI 文件名等新来源。

## 3. 错误处理

| 场景 | 行为 |
| --- | --- |
| 网络失败/超时/坏 JSON/空列表 | 状态栏 `角色分类更新失败: <异常>`，缓存与现有分类不变 |
| 缓存写入失败 | 异常向上抛到按钮处理器，状态栏报错，内存缓存不变 |
| 缓存缺失/非列表/元素非字符串 | 忽略，退化为纯硬编码别名 |
| 无匹配角色 | 仍显示 `未分类/其他` |

## 4. 测试

- mock `urlopen`：成功解析/坏 JSON/空列表。
- 别名生成与优先级：`velina` → `Velina Airgid`，`astrayao` → `Astra Yao`，`yeshunguang` → `Ye Shunguang`。
- 缓存读写：保留收藏/提醒键；写后缓存失效重新加载。
- 按钮处理器：成功刷新并提示数量；失败只报错不刷新。
- 真实 Tk：在隔离 APPDATA 下拉取官方列表、刷新、确认组头显示官方全名；不触碰用户真实 settings.json。
