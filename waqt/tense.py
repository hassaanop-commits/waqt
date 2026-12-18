"""Tense cues that decide whether kal / parson point back or forward.

Urdu uses one word for yesterday and tomorrow (کل, kal) and one for the day
before yesterday and the day after tomorrow (پرسوں, parson). The verb's tense
decides which is meant. Urdu is verb-final, so the first verb group to the
right of the word, inside its clause, is the one that usually governs it; when
there is none (the word ends the clause), the nearest group to the left is used.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .text import Token

PAST, FUTURE = "past", "future"

# Roman Urdu -----------------------------------------------------------------
_R_FUT_SEPARATE = {"ga", "gaa", "gi", "gee", "ge", "gay", "gy", "gey", "gin", "gain", "gyin", "gein", "gen"}
_R_FUT_SUFFIX = re.compile(r"^\w*?(?:[eiouy]{1,2}n?|an|n)(?:ga|gaa|gi|gee|ge|gay|gy|gey|gin|gain)$")
_R_FUT_EXCLUDE = {"jaga", "zindagi", "naraazgi", "ganga", "tange", "dange", "range", "change", "singing",
                  "begin", "login", "engine", "angel", "manga", "mangi",
                  "college", "privilege", "lounge", "orange", "strange", "arrange", "longi"}
_R_PAST_AUX = {"tha", "thi", "thay", "thy", "thee", "thein", "theen", "thai", "thain", "thin", "thhe"}
_R_PERFECTIVE = {
    "gaya", "gya", "gayi", "gai", "gaye", "gae", "gaey", "gye", "gyi", "aya", "aaya", "ayi", "aayi", "aai",
    "agaya", "aagaya", "agya", "kiya", "hua", "huwa", "hoa", "hova", "howa", "hui", "hoi", "hoe", "hue",
    "huay", "hohi", "hogya", "hogaya", "hogayi", "hogai", "hogyi", "hogye", "hovie", "saka", "saki", "mila", "mili", "diya", "dia", "liya", "lia", "dekha", "deka", "dekhi", "dekhe",
    "kaha", "bola", "boli", "maara", "mara", "mari", "laga", "lagi", "bheja", "bheji", "pohncha",
    "puhonch", "jeeta", "jeeti", "hara", "khaya", "piya", "suna", "suni", "socha", "likha", "lkha",
    "parha", "khela", "rcvd", "received", "sent", "went", "was", "were", "did", "came", "saw",
}
_R_ERGATIVE = {"ne", "ny", "nay", "mene", "maine", "mainay", "mainy", "usne", "usny", "isne", "isny",
               "unhone", "unhon", "unhonay", "hamne", "humne", "tumne"}
_R_PROGRESSIVE = {"raha", "rahe", "rahi", "rha", "rhy", "rhi", "rahay", "rae", "rhe", "ray"}
_R_PRESENT = {"hai", "ha", "hy", "h", "hain", "hn", "hen", "hun", "hoon", "hu", "ho", "hein"}
_R_FUT_FORMS = {
    "dijiye", "dijye", "dijy", "krdijy", "dain", "dein", "den", "lain", "lein", "len", "karain", "karen",
    "kren", "krein", "krain", "chalein", "chalo", "aao", "ao", "aana", "ana", "jao", "jana", "bhejo",
    "jaye", "jae", "jaaye", "jaey", "jayen", "jaen", "aaye", "aye", "sakte", "sakta", "sakti", "skty",
    "sakty", "skte", "will", "shall", "wali", "wala", "rehna", "rhna", "lagana", "karna",
    "krna", "likhna", "lkhna", "dena", "lena", "pehnna", "pehnnaa", "hogi", "hoga", "honge", "chalty",
    "chalte", "chaltay", "milte", "milty", "milenge",
}

# Urdu script ----------------------------------------------------------------
_U_FUT_SEPARATE = {"گا", "گی", "گے"}
_U_FUT_SUFFIX = re.compile(r"[وےںئ](?:گا|گی|گے)$")
_U_PAST_AUX = {"تھا", "تھی", "تھے", "تھیں"}
_U_PERFECTIVE = {"گیا", "گئی", "گئے", "آیا", "آئی", "ہوا", "ہوئی", "ہوئے", "ملا", "ملی", "ملے", "دیا",
                 "لیا", "دیکھا", "کہا", "بولا", "مارا", "لگا", "بھیجا", "پہنچا", "پہنچے", "جیتا", "ہارا",
                 "کھایا", "سنا", "لکھا", "پڑھا", "کھیلا", "کیں", "کئے", "کیے", "دی", "دیے", "سکا", "سکی"}
_U_ERGATIVE = {"نے"}
_U_PROGRESSIVE = {"رہا", "رہی", "رہے"}
_U_PRESENT = {"ہے", "ہیں", "ہوں", "ہو"}
_U_FUT_FORMS = {"جائے", "آئیے", "دیجئے", "دیجیے", "کیجئے", "کیجیے", "کریں", "دیں", "لیں", "چلیں", "آئیں",
                "جائیں", "سکتے", "سکتا", "سکتی", "والا", "والے", "والی", "ہوگا", "ہوگی", "ہوں گے"}

SE = {"se", "sy", "say", "سے"}


@dataclass(frozen=True)
class Cue:
    direction: str  # PAST or FUTURE
    kind: str       # future-marker, past-auxiliary, perfective, ergative, ...
    token: str
    index: int


def classify(tok: Token) -> tuple[str, str] | None:
    """Return (direction, kind) if the token carries tense, else None."""
    t = tok.text
    if t in _R_PAST_AUX or t in _U_PAST_AUX:
        return PAST, "past-auxiliary"
    if t in _R_FUT_SEPARATE or t in _U_FUT_SEPARATE:
        return FUTURE, "future-marker"
    if tok.is_urdu:
        if _U_FUT_SUFFIX.search(t):
            return FUTURE, "future-marker"
        if t in _U_FUT_FORMS:
            return FUTURE, "imperative/subjunctive"
        if t in _U_ERGATIVE:
            return PAST, "ergative"
        if t in _U_PERFECTIVE:
            return PAST, "perfective"
        return None
    if t in _R_FUT_FORMS:
        return FUTURE, "imperative/subjunctive"
    if t not in _R_FUT_EXCLUDE and len(t) > 3 and _R_FUT_SUFFIX.match(t):
        return FUTURE, "future-marker"
    if t in _R_ERGATIVE:
        return PAST, "ergative"
    if t in _R_PERFECTIVE:
        return PAST, "perfective"
    return None


_U_AUX_AFTER_KIYA = {"ہے", "ہیں", "تھا", "تھی", "تھے", "گیا", "گئی", "گئے", "جا", "جائے", "جاتا", "جاتی"}
ADJOURNED = {"ملتوی", "multavi", "multwi", "adjourned", "postponed", "adjourn"}
TAK = {"tak", "tk", "تک", "till", "until"}


def _classify_at(tokens: list[Token], j: int) -> tuple[str, str] | None:
    """classify() plus the few cues that need the next token."""
    if tokens[j].text == "کیا" and j + 1 < len(tokens) and tokens[j + 1].text in _U_AUX_AFTER_KIYA:
        return PAST, "perfective"
    return classify(tokens[j])


def _is_present(tok: Token) -> bool:
    return tok.text in _R_PRESENT or tok.text in _U_PRESENT


def _is_progressive(tok: Token) -> bool:
    return tok.text in _R_PROGRESSIVE or tok.text in _U_PROGRESSIVE


def _clause(tokens: list[Token], i: int) -> tuple[int, int]:
    lo = i
    while lo > 0 and not tokens[lo - 1].is_break:
        lo -= 1
    hi = i
    while hi + 1 < len(tokens) and not tokens[hi + 1].is_break:
        hi += 1
    return lo, hi


def _group(tokens: list[Token], start: int, hi: int) -> tuple[str, Cue] | None:
    """Classify the verb group that begins at `start`."""
    end = min(hi, start + 3)
    cues = []
    for j in range(start, end + 1):
        c = _classify_at(tokens, j)
        if c:
            cues.append(Cue(c[0], c[1], tokens[j].text, j))
    if not cues:
        return None
    for kind in ("future-marker", "past-auxiliary"):
        for c in cues:
            if c.kind == kind:
                return c.direction, c
    return cues[0].direction, cues[0]


def direction(tokens: list[Token], i: int, span_end: int | None = None) -> Cue | None:
    """Decide whether the deictic word at index i points to the past or the future.

    span_end is the index of the last token of the temporal expression that
    contains the word; the search to the right starts after it.
    """
    lo, hi = _clause(tokens, i)
    right_start = (span_end if span_end is not None else i) + 1
    since = right_start <= hi and tokens[right_start].text in SE
    # Right: the first verb group in the clause.
    if right_start <= hi and tokens[right_start].text in TAK and any(
            tokens[k].text in ADJOURNED for k in range(lo, hi + 1)):
        return Cue(FUTURE, "adjourned-until", tokens[right_start].text, right_start)
    for j in range(right_start, hi + 1):
        if _classify_at(tokens, j):
            res = _group(tokens, j, hi)
            if res:
                d, cue = res
                if cue.kind == "imperative/subjunctive" and since and any(
                        _is_progressive(tokens[k]) for k in range(j, min(hi, j + 3) + 1)):
                    return Cue(PAST, "since+progressive", cue.token, cue.index)
                return cue
        if _is_progressive(tokens[j]) and since:
            return Cue(PAST, "since+progressive", tokens[j].text, j)
        if _is_present(tokens[j]):
            # "ho gaya", "ho sakta": the copula-like token starts a verb group;
            # a bare present copula ("kal chhutti hai") points forward.
            for k in range(j + 1, min(hi, j + 3) + 1):
                if _classify_at(tokens, k):
                    res = _group(tokens, k, hi)
                    if res:
                        return res[1]
            return Cue(FUTURE, "present-copula", tokens[j].text, j)
    # Left: nearest verb group before the word.
    for j in range(i - 1, lo - 1, -1):
        c = _classify_at(tokens, j)
        if c:
            k = j
            while k - 1 >= lo and j - k < 3 and _classify_at(tokens, k - 1):
                k -= 1
            res = _group(tokens, k, j)
            if res:
                return res[1]
    return None
