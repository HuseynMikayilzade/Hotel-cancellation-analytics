"""Verify that every number on the slides, in the speaker notes and in the README comes from
reports/metrics.json or reports/cleaning_log.json.

Every number token is extracted and compared with the set of all values in the two JSON files,
formatted every way the project formats numbers (Azerbaijani helpers for the deck, plain English
formatting for the README). Structural tokens (slide numbers, '0,5' in the ROC-AUC definition,
small counts such as '3 model') are whitelisted explicitly.

Usage:  python scripts/check_numbers.py      (exit code 1 if an unexplained number is found)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pptx import Presentation  # noqa: E402

from hotel_analytics import config  # noqa: E402
from hotel_analytics.formatting import fmt_eur, fmt_float, fmt_int, fmt_pct  # noqa: E402

NUM_RE = re.compile(r"(?<![\w.,])\d{1,3}(?:[ \u00a0,]\d{3})+(?:\.\d+)?(?![\d,]\d)%?"  # 119 390 / 119,390
                    r"|(?<![\w.,])\d+(?:[.,]\d+)?(?!\d)%?")  # 2017 / 0,870 / 37,1%

# Tokens that are not data: slide numbers, definitions, citation, structural counts.
STATIC = {str(i) for i in range(0, 13)} | {f"0{i}" for i in range(1, 10)} | {
    "0,5", "0.5", "1/2", "2/2", "2019", "22", "41", "49", "4.0", "100%", "0%",
    "3.11", "3.14", "10.1016", "2020", "1920", "1080", "300", "16", "9",
}


def numeric_leaves(obj):
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and re.fullmatch(r"\d+", k):
                yield int(k)
            yield from numeric_leaves(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from numeric_leaves(v)
    elif isinstance(obj, str):
        for t in re.findall(r"\d+(?:\.\d+)?", obj):   # dates, '2017-08' etc.
            yield float(t) if "." in t else int(t)


def representations(v: float) -> set[str]:
    out: set[str] = set()
    sp = lambda s: s.replace(" ", " ")  # noqa: E731
    out.add(str(int(v)) if float(v).is_integer() else str(v))
    if abs(v) >= 1 or float(v).is_integer():
        out.add(sp(fmt_int(v)))
        out.add(f"{v:,.0f}")
    for d in (1, 2, 3):
        out.add(sp(fmt_float(v, d)))
        out.add(f"{v:.{d}f}")
    if abs(v) <= 1.5:
        for d in (0, 1):
            out.add(sp(fmt_pct(v, d)))
            out.add(f"{v * 100:.{d}f}%")
    if abs(v) >= 1000:
        out.add(sp(fmt_eur(v)).replace("€", "").replace(" mln ", "").strip())
        for d in (1, 2):
            out.add(sp(fmt_float(v / 1e6, d)))
            out.add(f"{v / 1e6:.{d}f}")
    return out


def allowed_tokens() -> set[str]:
    metrics = json.loads(config.METRICS_JSON.read_text(encoding="utf-8"))
    clog = json.loads(config.CLEANING_LOG_JSON.read_text(encoding="utf-8"))
    allowed = set(STATIC)
    for v in list(numeric_leaves(metrics)) + list(numeric_leaves(clog)):
        allowed |= representations(v)
    return allowed


def deck_texts(path: Path) -> list[tuple[str, str]]:
    prs = Presentation(path)
    out = []
    for i, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            if shape.has_text_frame:
                out.append((f"slide {i}", shape.text_frame.text))
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        out.append((f"slide {i} table", cell.text))
        if slide.has_notes_slide:
            out.append((f"slide {i} notes", slide.notes_slide.notes_text_frame.text))
    return out


def readme_texts(path: Path) -> list[tuple[str, str]]:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)          # code blocks (commands)
    text = re.sub(r"\]\([^)]*\)", "]", text)                    # link targets
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return [(f"README line {i}", line) for i, line in enumerate(text.splitlines(), start=1)]


def check() -> list[tuple[str, str, str]]:
    allowed = allowed_tokens()
    problems = []
    sources = deck_texts(config.DECK_PPTX)
    readme = ROOT / "README.md"
    if readme.exists():
        sources += readme_texts(readme)
    for where, text in sources:
        text = text.replace(" ", " ").replace("‑", "-")
        for tok in NUM_RE.findall(text):
            tok = tok.strip()
            if tok not in allowed:
                problems.append((where, tok, text.strip()[:90]))
    return problems


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Azerbaijani letters on a cp1252 console
    issues = check()
    if not issues:
        print("OK: every number in the deck, notes and README is traceable to metrics.json / cleaning_log.json")
        sys.exit(0)
    for where, tok, ctx in issues:
        print(f"{where:<22} {tok!r:<12} {ctx}")
    print(f"FAILED: {len(issues)} unexplained number(s)")
    sys.exit(1)
