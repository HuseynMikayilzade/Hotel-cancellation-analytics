"""Verify that every deck/chart font in C:\\Windows\\Fonts contains the Azerbaijani letters, 'Nº' and '€'.

Usage:  python scripts/check_fonts.py   (exit code 1 if any glyph is missing)
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hotel_analytics import config  # noqa: E402

FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"


def check_fonts() -> dict:
    result: dict = {"glyphs": config.REQUIRED_GLYPHS, "fonts": {}, "ok": True}
    for family, files in config.FONT_FILES.items():
        for fname in files:
            path = FONT_DIR / fname
            if not path.exists():
                result["fonts"][fname] = {"family": family, "found": False, "missing": None}
                result["ok"] = False
                continue
            cmap = TTFont(path, lazy=True).getBestCmap()
            missing = [f"U+{ord(c):04X}" for c in config.REQUIRED_GLYPHS if ord(c) not in cmap]
            result["fonts"][fname] = {"family": family, "found": True, "missing": missing}
            result["ok"] &= not missing
    return result


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Azerbaijani letters on a cp1252 console
    res = check_fonts()
    for fname, info in res["fonts"].items():
        status = "MISSING FILE" if not info["found"] else ("OK" if not info["missing"] else f"missing {info['missing']}")
        print(f"{info['family']:<20} {fname:<14} {status}")
    print("ALL OK" if res["ok"] else "FAILED")
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["ok"] else 1)
