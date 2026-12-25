"""Text normalization and tokenization for English and Persian/Arabic script.

The goal is practical keyword search that does not miss a memory just
because it was typed with Arabic ي/ك, a zero-width non-joiner (ZWNJ),
Persian digits, or different casing.
"""

from __future__ import annotations

import re
import unicodedata

# Arabic-script variants folded onto their Persian equivalents.
_CHAR_MAP = {
    "ي": "ی",  # Arabic yeh -> Persian yeh
    "ك": "ک",  # Arabic kaf -> Persian kaf
    "ة": "ه",  # teh marbuta -> heh
    "ؤ": "و",
    "إ": "ا",
    "أ": "ا",
    "آ": "ا",
    "ٱ": "ا",
    "‌": " ",  # ZWNJ -> space, so می‌رود matches می رود
    "ـ": "",  # tatweel (kashida) carries no meaning
}

# Persian (۰-۹) and Arabic-Indic (٠-٩) digits -> ASCII.
for _i in range(10):
    _CHAR_MAP[chr(0x06F0 + _i)] = str(_i)
    _CHAR_MAP[chr(0x0660 + _i)] = str(_i)

_TRANSLATE = str.maketrans(_CHAR_MAP)
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def normalize(text: str) -> str:
    """Fold case, Arabic/Persian variants, digits and diacritics."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(_TRANSLATE)
    # Strip combining marks (Arabic harakat, Latin accents stay readable
    # as their base letters, e.g. café -> cafe).
    text = "".join(
        ch for ch in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(ch)
    )
    return text.lower()


def tokenize(text: str) -> list[str]:
    """Normalized word tokens; punctuation and underscores separate."""
    return _TOKEN_RE.findall(normalize(text))
