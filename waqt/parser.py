"""Find and resolve Urdu / Roman Urdu date and time expressions."""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from . import hijri, prayer, tense
from . import lexicon as L
from .text import Token, tokenize

DATE_SLOT = {"day", "weekday", "date", "tareekh", "hijri", "period", "rel_day"}
TIME_SLOT = {"time", "prayer"}
BAJNE = {"bajne", "bajny", "bajnay", "بجنے"}
KAR = {"kar", "kr", "ke", "k", "کر", "کے"}
ORDINAL = {"st", "nd", "rd", "th"}
PRAYER_AT = {"waqt", "time", "وقت", "par", "pe", "پر", "پہ"}


@dataclass
class Part:
    kind: str
    i: int          # first token index
    j: int          # last token index
    data: dict


@dataclass
class Match:
    text: str
    start: int
    end: int
    value: str                      # ISO date or datetime
    grain: str                      # minute | part | prayer | day | week | month | year
    end_value: str | None = None    # for week / month / year ranges
    direction: str | None = None    # past / future, for kal, parson and bare weekdays
    cue: str | None = None          # token that decided the direction
    flags: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v not in (None, [])}


@dataclass
class Reading:
    """How one deictic word (aaj, kal, parson, tarson) was read."""
    word: str
    start: int
    end: int
    reading: str        # past | future | today | nowadays | indefinite | total | unresolved
    offset: int | None  # signed day offset when the reading is a day
    cue: str | None = None
    cue_kind: str | None = None


def _num(tok: Token) -> float | None:
    if tok.text.isdigit():
        return float(int(tok.text))
    if ":" in tok.text:
        return None
    return float(L.NUMBERS[tok.text]) if tok.text in L.NUMBERS else None


def _match_phrase(tokens: list[Token], i: int, table: dict) -> tuple[object, int] | None:
    best = None
    for key, val in table.items():
        n = len(key)
        if tuple(t.text for t in tokens[i:i + n]) == key and (best is None or n > best[1]):
            best = (val, n)
    return best


class _Scanner:
    def __init__(self, tokens: list[Token]):
        self.t = tokens

    def tok(self, i: int) -> str:
        return self.t[i].text if 0 <= i < len(self.t) else ""

    # Each matcher returns a Part or None.
    def time(self, i: int) -> Part | None:
        w = self.tok(i)
        if w in L.FRACTIONS:
            kind, amount = L.FRACTIONS[w]
            if kind in ("add", "sub"):
                n = _num(self.t[i + 1]) if i + 1 < len(self.t) else None
                if n is not None and 1 <= n <= 12 and self.tok(i + 2) in L.BAJE:
                    h = n + amount if kind == "add" else n - amount
                    return Part("time", i, i + 2, {"h": int(h), "m": int(round((h % 1) * 60))})
            elif amount > 1 and self.tok(i + 1) in L.BAJE:
                return Part("time", i, i + 1, {"h": int(amount), "m": 30})
            return None
        if ":" in w or ("." in w and w.count(".") == 1 and len(w) <= 5):
            sep = ":" if ":" in w else "."
            h, m = (int(x) for x in w.split(sep))
            nxt = self.tok(i + 1)
            if sep == "." and nxt not in L.BAJE and nxt not in L.AMPM:
                return None
            if 0 <= h <= 23 and 0 <= m <= 59:
                end, ampm = i, None
                if nxt in L.AMPM:
                    end, ampm = i + 1, L.AMPM[nxt]
                elif nxt in L.BAJE:
                    end = i + 1
                return Part("time", i, end, {"h": h, "m": m, "ampm": ampm})
            return None
        n = _num(self.t[i])
        if n is None or not 0 <= n <= 23:
            return None
        nxt = self.tok(i + 1)
        if nxt in L.AMPM:
            return Part("time", i, i + 1, {"h": int(n), "m": 0, "ampm": L.AMPM[nxt]})
        if nxt in BAJNE and self.tok(i + 2) in L.WITHIN:
            m = _num(self.t[i + 3]) if i + 3 < len(self.t) else None
            if m is not None and self.tok(i + 4) in L.UNITS and L.UNITS[self.tok(i + 4)] == "minute":
                return Part("time", i, i + 4, {"h": int(n) - 1, "m": 60 - int(m)})
        if nxt in L.BAJE:
            end, m = i + 1, 0
            if self.tok(i + 2) in KAR or nxt == "bajke":
                k = i + 3 if self.tok(i + 2) in KAR else i + 2
                mm = _num(self.t[k]) if k < len(self.t) else None
                if mm is not None and L.UNITS.get(self.tok(k + 1)) == "minute":
                    end, m = k + 1, int(mm)
            return Part("time", i, end, {"h": int(n), "m": m})
        return None

    def rel(self, i: int) -> Part | None:
        n, k = 1.0, i
        w = self.tok(i)
        if w in L.FRACTIONS and L.FRACTIONS[w][0] == "abs":
            n, k = L.FRACTIONS[w][1], i + 1
        elif _num(self.t[i]) is not None and ":" not in w:
            n, k = _num(self.t[i]), i + 1
        unit = L.UNITS.get(self.tok(k)) or ("week" if self.tok(k) in L.HAFTA else None)
        if unit is None:
            return None
        d = self.tok(k + 1)
        sign = 1 if d in L.AFTER or d in L.WITHIN else -1 if d in L.BEFORE else 0
        if sign == 0:
            return None
        kind = "rel_time" if unit in ("hour", "minute") else "rel_day"
        return Part(kind, i, k + 1, {"n": n * sign, "unit": unit})

    def period_or_weekday(self, i: int) -> Part | None:
        w = self.tok(i)
        mod, k = None, i
        if w in L.MODIFIERS:
            mod, k = L.MODIFIERS[w], i + 1
        elif w in L.AANE and self.tok(i + 1) in L.WALE:
            mod, k = 1, i + 2
        x = self.tok(k)
        if mod is not None:
            if x in L.WEEKDAYS:
                return Part("weekday", i, k, {"wd": L.WEEKDAYS[x], "mod": mod})
            if x in L.HAFTA:
                return Part("period", i, k, {"unit": "week", "mod": mod})
            if L.UNITS.get(x) in ("month", "year"):
                return Part("period", i, k, {"unit": L.UNITS[x], "mod": mod})
            return None
        if w in L.WEEKDAYS:
            return Part("weekday", i, i, {"wd": L.WEEKDAYS[w], "mod": None})
        if w in L.HAFTA and self.tok(i + 1) in {"ko", "کو"} | L.WALE:
            return Part("weekday", i, i, {"wd": 5, "mod": None})
        return None

    def date(self, i: int) -> Part | None:
        w = self.tok(i)
        if w.count("/") + w.count("-") + w.count(".") >= 1 and w[0].isdigit() and ":" not in w:
            sep = "/" if "/" in w else "-" if "-" in w else "."
            bits = [int(b) for b in w.split(sep)]
            if len(bits) == 2 and sep == ".":
                return None
            d, m = bits[0], bits[1]
            y = bits[2] if len(bits) == 3 else None
            if y is not None and y < 100:
                y += 2000
            if 1 <= m <= 12 and 1 <= d <= 31:
                return Part("date", i, i, {"d": d, "m": m, "y": y})
            return None
        feast = _match_phrase(self.t, i, L.HIJRI_FEASTS)
        if feast:
            (hm, hd), n = feast
            return Part("hijri", i, i + n - 1, {"d": hd, "m": hm, "y": None})
        n = _num(self.t[i])
        if n is not None and w.isdigit() and 1 <= n <= 31:
            k = i + 1
            if self.tok(k) in ORDINAL:
                k += 1
            hm = _match_phrase(self.t, k, L.HIJRI_MONTHS)
            if hm:
                month, ln = hm
                y, end = self._year(k + ln, 1300, 1600)
                return Part("hijri", i, end if y else k + ln - 1, {"d": int(n), "m": month, "y": y})
            if self.tok(k) in L.MONTHS:
                y, end = self._year(k + 1, 1900, 2200)
                return Part("date", i, end if y else k, {"d": int(n), "m": L.MONTHS[self.tok(k)], "y": y})
            if self.tok(k) in L.TAREEKH:
                return Part("tareekh", i, k, {"d": int(n)})
        if w in L.MONTHS and w not in L.AMBIGUOUS_MONTHS:
            nxt = self.tok(i + 1)
            if nxt.isdigit() and 1 <= int(nxt) <= 31:
                k = i + 2 if self.tok(i + 2) not in ORDINAL else i + 3
                y, end = self._year(k, 1900, 2200)
                return Part("date", i, end if y else i + 1, {"d": int(nxt), "m": L.MONTHS[w], "y": y})
        return None

    def _year(self, k: int, lo: int, hi: int) -> tuple[int | None, int]:
        w = self.tok(k)
        if w.isdigit() and lo <= int(w) <= hi:
            return int(w), k
        return None, k

    def prayer(self, i: int) -> Part | None:
        w = self.tok(i)
        if w not in L.PRAYERS:
            return None
        k = i + 1
        if self.tok(k) in {"ke", "k", "کے", "ki", "کی"}:
            k += 1
        if self.tok(k) in L.AFTER:
            return Part("prayer", i, k, {"name": L.PRAYERS[w], "rel": "after"})
        if self.tok(k) in tense.SE and self.tok(k + 1) in L.BEFORE:
            return Part("prayer", i, k + 1, {"name": L.PRAYERS[w], "rel": "before"})
        if self.tok(k) in PRAYER_AT:
            return Part("prayer", i, k, {"name": L.PRAYERS[w], "rel": "at"})
        return Part("prayer", i, i, {"name": L.PRAYERS[w], "rel": "at"})

    def day(self, i: int) -> Part | None:
        w = self.tok(i)
        if w in L.ENGLISH_DAYREL:
            return Part("day", i, i, {"offset": L.ENGLISH_DAYREL[w], "bidir": False})
        if w not in L.DAYREL:
            return None
        reading = self.reading(i)
        if reading in ("nowadays", "indefinite", "total"):
            return Part("vague", i, i + 1 if reading == "nowadays" else i, {"reading": reading})
        return Part("day", i, i, {"offset": L.DAYREL[w], "bidir": L.DAYREL[w] != 0})

    def reading(self, i: int) -> str | None:
        """Non-day readings of a deictic word: nowadays, indefinite, total."""
        w, nxt, prev = self.tok(i), self.tok(i + 1), self.tok(i - 1)
        if L.DAYREL.get(w) == 0 and L.DAYREL.get(nxt) == 1:
            return "nowadays"
        if L.DAYREL.get(w) == 1 and L.DAYREL.get(prev) == 0:
            return "nowadays"
        if L.DAYREL.get(w) == 1 and nxt in {"ko", "کو"}:
            j = i + 2
            timey = j < len(self.t) and (self.tok(j) in L.PARTS or _num(self.t[j]) is not None)
            if not timey:
                return "indefinite"
        if w == "کل":
            if nxt in L.KUL_NOUNS:
                return "total"
            # کل + number + noun is "a total of"; کل + number + بجے / month is a day.
            if i + 1 < len(self.t) and _num(self.t[i + 1]) is not None and ":" not in nxt \
                    and nxt not in ("ایک", "ek", "aik"):  # ایک is also the article "a"
                after = self.tok(i + 2)
                timeish = after in L.BAJE or after in L.MONTHS or after in L.AMPM \
                    or after in L.TAREEKH or after in L.PARTS or after in BAJNE or after == ""
                if not timeish or after in L.CURRENCY_OR_COUNT:
                    return "total"
        return None


def _scan(tokens: list[Token]) -> list[Part]:
    s = _Scanner(tokens)
    parts: list[Part] = []
    i = 0
    while i < len(tokens):
        if tokens[i].is_break:
            i += 1
            continue
        p = None
        for m in (s.date, s.time, s.rel, s.prayer, s.period_or_weekday, s.day):
            p = m(i)
            if p:
                break
        if p is None and tokens[i].text in L.PARTS:
            name, default = L.PARTS[tokens[i].text]
            p = Part("part", i, i, {"name": name, "default": default})
        if p is None and tokens[i].text == "سہ" and i + 1 < len(tokens) and tokens[i + 1].text == "پہر":
            p = Part("part", i, i + 1, {"name": "afternoon", "default": 16})
        if p:
            parts.append(p)
            i = p.j + 1
        else:
            i += 1
    return parts


def _slot(p: Part) -> str:
    if p.kind in DATE_SLOT:
        return "date"
    if p.kind in TIME_SLOT:
        return "time"
    return p.kind


def _group(tokens: list[Token], parts: list[Part]) -> list[list[Part]]:
    groups: list[list[Part]] = []
    for p in parts:
        if p.kind == "vague":
            groups.append([p])
            continue
        if groups and groups[-1][0].kind not in ("vague", "rel_time"):
            g = groups[-1]
            between = tokens[g[-1].j + 1:p.i]
            slots = {_slot(x) for x in g}
            if all(t.text in L.FILLERS for t in between) and len(between) <= 2 \
                    and _slot(p) not in slots and p.kind != "rel_time":
                g.append(p)
                continue
        groups.append([p])
    return groups


def _hour(h: int, part: str | None, ampm: str | None, flags: list[str]) -> tuple[int, int]:
    """Return (24h hour, day carry)."""
    if ampm == "pm" and h < 12:
        return h + 12, 0
    if ampm == "am":
        return (0 if h == 12 else h), 0
    if h >= 13 or h == 0:
        return h, 0
    if part == "morning":
        return (0 if h == 12 else h), 0
    if part == "noon":
        return (h if h >= 11 else h + 12), 0
    if part in ("afternoon", "evening"):
        return (h if h == 12 else h + 12), 0
    if part == "night":
        if h == 12:
            return 0, 1
        if h <= 5:
            return h, 1
        return h + 12, 0
    if 7 <= h <= 11:
        flags.append("meridiem_assumed")
        return h, 0
    if h == 12:
        return 12, 0
    flags.append("meridiem_assumed")
    return h + 12, 0


def _add_months(d: date, n: int) -> date:
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


class Parser:
    def __init__(self, now: datetime | None = None, city: str = "lahore",
                 default_direction: str = tense.FUTURE, hijri_offset: int = 0):
        self.now = now or datetime.now()
        self.city = city
        self.default_direction = default_direction
        self.hijri_offset = hijri_offset

    # -- deictic readings -------------------------------------------------
    def readings(self, text: str) -> list[Reading]:
        tokens = tokenize(text)
        s = _Scanner(tokens)
        out = []
        for i, t in enumerate(tokens):
            if t.text not in L.DAYREL:
                continue
            base = L.DAYREL[t.text]
            r = s.reading(i)
            if r:
                out.append(Reading(t.text, t.start, t.end, r, None))
                continue
            if base == 0:
                out.append(Reading(t.text, t.start, t.end, "today", 0))
                continue
            cue = tense.direction(tokens, i)
            if cue is None:
                out.append(Reading(t.text, t.start, t.end, "unresolved", None))
            else:
                sign = -1 if cue.direction == tense.PAST else 1
                out.append(Reading(t.text, t.start, t.end, cue.direction, sign * base, cue.token, cue.kind))
        return out

    # -- full expressions -------------------------------------------------
    def parse(self, text: str) -> list[Match]:
        tokens = tokenize(text)
        out = []
        for g in _group(tokens, _scan(tokens)):
            if g[0].kind == "vague":
                continue
            m = self._resolve(text, tokens, g)
            if m:
                out.append(m)
        return out

    def _direction(self, tokens: list[Token], i: int, j: int, flags: list[str]) -> tense.Cue | None:
        cue = tense.direction(tokens, i, j)
        if cue is None:
            flags.append("direction_assumed")
        return cue

    def _resolve(self, text: str, tokens: list[Token], g: list[Part]) -> Match | None:
        flags: list[str] = []
        today = self.now.date()
        by = {p.kind: p for p in g}
        last = g[-1].j
        direction = cue_tok = None
        day: date | None = None
        grain, end_value = "day", None

        def pick_dir(p: Part) -> str:
            nonlocal direction, cue_tok
            cue = self._direction(tokens, p.i, last, flags)
            direction = cue.direction if cue else self.default_direction
            cue_tok = cue.token if cue else None
            return direction

        if "rel_time" in by:
            p = by["rel_time"]
            delta = timedelta(hours=p.data["n"]) if p.data["unit"] == "hour" else timedelta(minutes=p.data["n"])
            dt = self.now + delta
            return self._match(text, tokens, g, dt.replace(second=0, microsecond=0).isoformat(), "minute",
                               flags=flags)
        if "day" in by:
            p = by["day"]
            off = p.data["offset"]
            if p.data["bidir"]:
                off = -off if pick_dir(p) == tense.PAST else off
            day = today + timedelta(days=off)
        elif "weekday" in by:
            p = by["weekday"]
            wd, mod = p.data["wd"], p.data["mod"]
            if mod is None:
                if pick_dir(p) == tense.PAST:
                    day = today - timedelta(days=(today.weekday() - wd) % 7 or 7)
                else:
                    day = today + timedelta(days=(wd - today.weekday()) % 7 or 7)
            elif mod == 0:
                day = today + timedelta(days=(wd - today.weekday()) % 7)
            else:
                monday = today - timedelta(days=today.weekday())
                day = monday + timedelta(days=7 * mod + wd)
                flags.append("week_starts_monday")
        elif "period" in by:
            p = by["period"]
            unit, mod = p.data["unit"], p.data["mod"]
            if unit == "week":
                start = today - timedelta(days=today.weekday()) + timedelta(days=7 * mod)
                end = start + timedelta(days=6)
                flags.append("week_starts_monday")
            elif unit == "month":
                start = _add_months(today.replace(day=1), mod)
                end = _add_months(start, 1) - timedelta(days=1)
            else:
                start, end = date(today.year + mod, 1, 1), date(today.year + mod, 12, 31)
            return self._match(text, tokens, g, start.isoformat(), unit, end.isoformat(), flags=flags)
        elif "rel_day" in by:
            p = by["rel_day"]
            n, unit = p.data["n"], p.data["unit"]
            if unit == "day":
                day = today + timedelta(days=round(n))
            elif unit == "week":
                day = today + timedelta(days=round(7 * n))
            elif unit == "month":
                day = _add_months(today, round(n))
            else:
                day = _add_months(today, round(12 * n))
        elif "date" in by:
            p = by["date"]
            y = p.data["y"]
            try:
                if y is None:
                    flags.append("year_assumed")
                    day = date(today.year, p.data["m"], p.data["d"])
                    d = pick_dir(p)
                    if d == tense.FUTURE and day < today:
                        day = date(today.year + 1, p.data["m"], p.data["d"])
                    elif d == tense.PAST and day > today:
                        day = date(today.year - 1, p.data["m"], p.data["d"])
                else:
                    day = date(y, p.data["m"], p.data["d"])
            except ValueError:
                return None
        elif "tareekh" in by:
            p = by["tareekh"]
            d = p.data["d"]
            first = today.replace(day=1)
            step = -1 if pick_dir(p) == tense.PAST else 1
            month = first
            if (step == 1 and d < today.day) or (step == -1 and d > today.day):
                month = _add_months(first, step)
            if d > calendar.monthrange(month.year, month.month)[1]:
                return None
            day = month.replace(day=d)
            flags.append("month_assumed")
        elif "hijri" in by:
            p = by["hijri"]
            y = p.data["y"]
            if y is None:
                y = hijri.from_gregorian(today)[0]
                day = hijri.to_gregorian(y, p.data["m"], p.data["d"], self.hijri_offset)
                d = pick_dir(p)
                if d == tense.FUTURE and day < today:
                    day = hijri.to_gregorian(y + 1, p.data["m"], p.data["d"], self.hijri_offset)
                elif d == tense.PAST and day > today:
                    day = hijri.to_gregorian(y - 1, p.data["m"], p.data["d"], self.hijri_offset)
                flags.append("year_assumed")
            else:
                day = hijri.to_gregorian(y, p.data["m"], p.data["d"], self.hijri_offset)
            flags.append("hijri_tabular_approx")

        part = by.get("part")
        tm = by.get("time")
        pr = by.get("prayer")
        if tm or pr or part:
            if day is None:
                day = today
                flags.append("date_assumed")
            carry = 0
            if pr:
                if self.city.lower() not in prayer.CITIES:
                    flags.append("city_unknown")
                    return None
                t = prayer.times(day, self.city)[pr.data["name"]]
                h, m = t.hour, t.minute
                grain = "prayer"
                flags.append(f"{pr.data['rel']}_{pr.data['name']}")
            elif tm:
                h, carry = _hour(tm.data["h"], part.data["name"] if part else None, tm.data.get("ampm"), flags)
                m = tm.data["m"]
                grain = "minute"
            else:
                h, m, grain = part.data["default"], 0, "part"
            dt = datetime.combine(day + timedelta(days=carry), time(h % 24, m))
            if "date_assumed" in flags and dt < self.now:
                dt += timedelta(days=1)
            return self._match(text, tokens, g, dt.isoformat(), grain, direction=direction, cue=cue_tok,
                               flags=flags)
        if day is None:
            return None
        return self._match(text, tokens, g, day.isoformat(), grain, end_value, direction, cue_tok, flags)

    @staticmethod
    def _match(text, tokens, g, value, grain, end_value=None, direction=None, cue=None, flags=None) -> Match:
        start, end = tokens[g[0].i].start, tokens[g[-1].j].end
        return Match(text[start:end], start, end, value, grain, end_value, direction, cue, flags or [])


def parse(text: str, now: datetime | None = None, **kw) -> list[Match]:
    return Parser(now, **kw).parse(text)


def readings(text: str, **kw) -> list[Reading]:
    return Parser(**kw).readings(text)
