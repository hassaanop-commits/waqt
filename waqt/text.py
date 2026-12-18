"""Normalization and tokenization that keep offsets into the original text."""

from __future__ import annotations

import re
from dataclasses import dataclass

_DIGITS = {**{chr(0x06F0 + i): str(i) for i in range(10)}, **{chr(0x0660 + i): str(i) for i in range(10)}}
_LETTERS = {"ك": "ک", "ي": "ی", "ى": "ی", "ه": "ہ", "ۀ": "ہ", "ة": "ہ", "أ": "ا", "إ": "ا", "ٱ": "ا"}
_DROP = set(chr(c) for c in range(0x064B, 0x0653)) | {"\u0670", "\u200c", "\u200d", "\u200e", "\u200f", "\u0640"}

TOKEN_RE = re.compile(
    r"\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?(?!\d)"  # numeric dates (day first)
    r"|\d{1,2}:\d{2}"                               # clock times
    r"|\d+"
    r"|[a-z\u00c0-\u024f]+(?:\.[a-z](?![a-z]))?"    # latin words, a.m / p.m
    r"|[\u0600-\u060b\u060d-\u061a\u061c-\u061e\u0620-\u06d3\u06d5-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]+"
    r"|[.!?;۔؟\n]"
)
CLAUSE_BREAKS = {".", "!", "?", ";", "۔", "؟", "\n"}


@dataclass(frozen=True)
class Token:
    text: str      # normalized form
    start: int     # offset in the original string
    end: int

    @property
    def is_break(self) -> bool:
        return self.text in CLAUSE_BREAKS

    @property
    def is_urdu(self) -> bool:
        return bool(self.text) and "\u0600" <= self.text[0] <= "\u06ff"


def normalize(text: str) -> tuple[str, list[int]]:
    """Return (normalized text, map from normalized index to original index)."""
    out: list[str] = []
    index: list[int] = []
    for i, ch in enumerate(text):
        if ch in _DROP:
            continue
        ch = _DIGITS.get(ch, _LETTERS.get(ch, ch))
        for c in ch.lower():
            out.append(c)
            index.append(i)
    return "".join(out), index


def tokenize(text: str) -> list[Token]:
    norm, index = normalize(text)
    tokens = []
    for m in TOKEN_RE.finditer(norm):
        start = index[m.start()]
        end = index[m.end() - 1] + 1
        tokens.append(Token(m.group(), start, end))
    return tokens
