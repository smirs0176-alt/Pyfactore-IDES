#!/usr/bin/env python3
"""Сборка PyFactor в EXE для Windows."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "pyfactor" / "assets"
ICON = ASSET_DIR / "icon.ico"
ENTRY = ROOT / "pyfactor" / "__main__.py"

if not ICON.exists():
    raise FileNotFoundError(f"Не найден файл иконки: {ICON}")
if not ENTRY.exists():
    raise FileNotFoundError(f"Не найден входной файл: {ENTRY}")

cmd = [
    sys.executable,
    "-m",
    "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onefile",
    "--windowed",
    "--name",
    "PyFactor",
    "--icon",
    str(ICON),
    "--add-data",
    f"{ASSET_DIR};pyfactor/assets",
    str(ENTRY),
]

print("[PyFactor Build]", " ".join(cmd))
subprocess.run(cmd, cwd=str(ROOT), check=True)
print("[PyFactor Build] Готово: dist\\PyFactor.exe")
