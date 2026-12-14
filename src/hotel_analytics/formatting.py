"""Azerbaijani number, date and suffix formatting.

Rules (Azerbaijani standard):
* decimal separator is a comma: ``0,87``; thousands separator is a (non-breaking) space: ``119 390``
* percent is attached to the number: ``37,1%``; case suffixes are attached with a hyphen: ``37%-i``
* month names are lowercase: ``yanvar``; ordinals use a hyphen: ``2017-ci``, ``3-cü``
* suffix vowels follow vowel harmony of the *pronounced* last word, e.g. ``20%`` is read
  "iyirmi faiz" so it takes ``-i``; ``2016`` is read "... altı" so it takes ``-da``.

The deck, the charts and the README use only these helpers for numbers.
"""

from __future__ import annotations

import re

NBSP = " "

MONTHS_AZ = [
    "yanvar", "fevral", "mart", "aprel", "may", "iyun",
    "iyul", "avqust", "sentyabr", "oktyabr", "noyabr", "dekabr",
]
_MONTHS_EN = [
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
]

# --------------------------------------------------------------------------- numbers


def fmt_int(n: float, sep: str = NBSP) -> str:
    """119390 -> '119 390' (non-breaking space by default)."""
    value = int(round(n))
    sign = "-" if value < 0 else ""
    return sign + f"{abs(value):,}".replace(",", sep)


def fmt_float(x: float, decimals: int = 2, sep: str = NBSP) -> str:
    """0.8712 -> '0,87'; 1234.5 -> '1 234,50'."""
    rounded = round(float(x), decimals)
    integer = int(abs(rounded))
    sign = "-" if rounded < 0 else ""
    text = sign + fmt_int(integer, sep=sep)
    if decimals > 0:
        frac = f"{abs(rounded):.{decimals}f}".split(".")[1]
        text += "," + frac
    return text


def fmt_pct(ratio: float, decimals: int = 1) -> str:
    """0.3704 -> '37,0%' (decimals=1) or '37%' (decimals=0). Input is a share, not a percent."""
    return fmt_float(ratio * 100, decimals) + "%"


def fmt_pp(diff: float, decimals: int = 1) -> str:
    """Difference of two shares in percentage points: 0.051 -> '5,1 faiz bəndi'."""
    return f"{fmt_float(diff * 100, decimals)} faiz bəndi"


def fmt_eur(x: float, decimals: int = 2) -> str:
    """Large sums as '4,25 mln €', smaller ones as '€4 250'."""
    if abs(x) >= 1_000_000:
        return f"{fmt_float(x / 1_000_000, decimals)}{NBSP}mln{NBSP}€"
    return f"€{fmt_int(x)}"


def fmt_eur_words(x: float, decimals: int = 2) -> str:
    """Spoken form for speaker notes: '4,25 milyon avro'."""
    if abs(x) >= 1_000_000:
        return f"{fmt_float(x / 1_000_000, decimals)} milyon avro"
    return f"{fmt_int(x)} avro"


# --------------------------------------------------------------------------- dates


def month_az(month: int | str, capitalize: bool = False) -> str:
    """1 / 'January' -> 'yanvar' (lowercase inside sentences, capitalised on request)."""
    if isinstance(month, str):
        idx = _MONTHS_EN.index(month.strip().lower())
    else:
        idx = int(month) - 1
    name = MONTHS_AZ[idx]
    return name.capitalize() if capitalize else name


# --------------------------------------------------------------------------- vowel harmony

_VOWELS = set("aıoueəiöü")
_BACK = set("aıou")
_H4 = {"a": "ı", "ı": "ı", "o": "u", "u": "u", "e": "i", "ə": "i", "i": "i", "ö": "ü", "ü": "ü"}

_NUMBER_WORDS = {
    0: "sıfır", 1: "bir", 2: "iki", 3: "üç", 4: "dörd", 5: "beş", 6: "altı", 7: "yeddi",
    8: "səkkiz", 9: "doqquz", 10: "on", 20: "iyirmi", 30: "otuz", 40: "qırx", 50: "əlli",
    60: "altmış", 70: "yetmiş", 80: "səksən", 90: "doxsan",
}
# How Latin capital letters are read aloud in Azerbaijani when an English acronym is spoken.
_LETTER_NAMES = {
    "A": "ey", "B": "bi", "C": "si", "D": "di", "E": "i", "F": "ef", "G": "ci", "H": "eyç",
    "I": "ay", "J": "cey", "K": "key", "L": "el", "M": "em", "N": "en", "O": "ou", "P": "pi",
    "Q": "kyu", "R": "ar", "S": "es", "T": "ti", "U": "yu", "V": "vi", "W": "dablyu",
    "X": "eks", "Y": "uay", "Z": "zi",
}


def number_tail_word(n: int) -> str:
    """The last word heard when the integer is read aloud (2017 -> 'yeddi', 1000 -> 'min')."""
    n = abs(int(n))
    if n == 0:
        return "sıfır"
    if n % 10:
        return _NUMBER_WORDS[n % 10]
    if n % 100:
        return _NUMBER_WORDS[n % 100]
    if n % 1_000:
        return "yüz"
    if n % 1_000_000:
        return "min"
    if n % 1_000_000_000:
        return "milyon"
    return "milyard"


_NUMBER_RE = re.compile(r"^-?[\d\s ]+(,\d+)?$")


def pronounced_tail(token: str) -> str:
    """Approximate the last pronounced word of a token, used to choose suffix vowels."""
    t = token.strip()
    if t.endswith("%"):
        return "faiz"
    if t.endswith("€") or t.lower().endswith("avro"):
        return "avro"
    if t.endswith("mln"):
        return "milyon"
    if _NUMBER_RE.match(t):
        if "," in t:
            return number_tail_word(int(t.split(",")[1]))
        return number_tail_word(int(re.sub(r"[^\d]", "", t)))
    last = re.split(r"[\s\-/]+", t)[-1]
    if last.isupper() and last.isalpha():
        return _LETTER_NAMES[last[-1]]
    if last and last[-1].isdigit():
        return number_tail_word(int(re.findall(r"\d+", last)[-1]))
    return last.lower()


def _last_vowel(word: str) -> str:
    for ch in reversed(word):
        if ch in _VOWELS:
            return ch
    return "ə"


def _ends_with_vowel(word: str) -> bool:
    return bool(word) and word[-1] in _VOWELS


def suffix_for(token: str, case: str, tail: str | None = None) -> str:
    """Return only the suffix (without hyphen) for ``token`` in the given grammatical case.

    case: 'acc' (təsirlik), 'gen' (yiyəlik), 'dat' (yönlük), 'loc' (yerlik), 'abl' (çıxışlıq),
          'poss' (3rd-person possessive), 'ins' (birgəlik, -la/-lə), 'ord' (ordinal, numbers only),
          'poss_acc' / 'poss_dat' / 'poss_loc' / 'poss_abl' / 'poss_gen': possessive + case, written
          in the customary short form after digits, e.g. "ləğvlərin 20%-ni" (= iyirmi faizini).
    ``tail`` overrides the pronounced last word when the default guess is wrong.
    """
    word = (tail or pronounced_tail(token)).lower()
    v = _last_vowel(word)
    h4 = _H4[v]
    h2 = "a" if v in _BACK else "ə"
    vowel_end = _ends_with_vowel(word)
    if case == "acc":
        return ("n" if vowel_end else "") + h4
    if case == "gen":
        return ("n" if vowel_end else "") + h4 + "n"
    if case == "poss":
        return ("s" if vowel_end else "") + h4
    if case == "dat":
        return ("y" if vowel_end else "") + h2
    if case == "loc":
        return "d" + h2
    if case == "abl":
        return "d" + h2 + "n"
    if case == "ins":
        return ("y" if vowel_end else "") + "l" + h2
    if case == "ord":
        return "c" + h4
    if case.startswith("poss_"):
        # the possessive vowel (h4) becomes the stem's last vowel; the case follows a pronominal n
        pv = h4
        ph2 = "a" if pv in _BACK else "ə"
        rest = {"acc": "n" + _H4[pv], "gen": "n" + _H4[pv] + "n", "dat": "n" + ph2,
                "loc": "nd" + ph2, "abl": "nd" + ph2 + "n"}
        if case[5:] in rest:
            return rest[case[5:]]
    raise ValueError(f"unknown case: {case}")


def suffix(token: str, case: str, tail: str | None = None) -> str:
    """'20%' + 'poss' -> '20%-i'; 'XGBoost' + 'gen' -> 'XGBoost-un'."""
    return f"{token}-{suffix_for(token, case, tail)}"


def ordinal(n: int) -> str:
    """2017 -> '2017-ci', 3 -> '3-cü', 6 -> '6-cı', 9 -> '9-cu'."""
    return suffix(str(int(n)), "ord")


def year_range(start: int, end: int) -> str:
    """'2015-2017-ci illər'."""
    return f"{int(start)}-{ordinal(end)} illər"
