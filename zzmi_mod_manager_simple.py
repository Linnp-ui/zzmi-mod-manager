#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI fallback: quick mod list for ZZMI Mod Manager.

Standalone stdlib-only counterpart used when the GUI cannot start.
Does not modify mods.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

DISABLED_PREFIX = "DISABLED"


def find_xxmi_path() -> Path:
    """Auto-detect XXMI Launcher like zzmi_mod_manager_gui.ModManager."""
    home = Path.home()
    for base in (
        home / "AppData" / "Roaming" / "XXMI Launcher",
        home / "AppData" / "Local" / "XXMI Launcher",
    ):
        if base.exists() and (base / "ZZMI").exists():
            return base
    return home / "AppData" / "Roaming" / "XXMI Launcher"


def list_mods(mods_path: Path) -> List[Path]:
    """Return mod directories sorted case-insensitively; skip non-directories."""
    if not mods_path.exists():
        return []
    return sorted((p for p in mods_path.iterdir() if p.is_dir()), key=lambda p: p.name.lower())


def main(xxmi_path: Optional[Path] = None) -> int:
    """Print a quick mod list. Returns 0 on success, 1 on error. Does not modify mods."""
    root = Path(xxmi_path) if xxmi_path is not None else find_xxmi_path()
    mods_path = root / "ZZMI" / "Mods"

    if not root.exists():
        print(f"Error: XXMI Launcher not found: {root}", file=sys.stderr)
        return 1
    if not mods_path.exists():
        print(f"Error: ZZMI Mods not found: {mods_path}", file=sys.stderr)
        return 1

    mods = list_mods(mods_path)
    enabled = sum(1 for p in mods if not p.name.startswith(DISABLED_PREFIX))
    disabled = len(mods) - enabled

    print(f"ZZMI Mods: {mods_path}")
    print(f"Total: {len(mods)} | Enabled: {enabled} | Disabled: {disabled}")
    for p in mods:
        status = "禁用" if p.name.startswith(DISABLED_PREFIX) else "启用"
        print(f"[{status}] {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
