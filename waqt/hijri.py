"""Tabular (arithmetic) Islamic calendar.

Pakistan fixes Hijri months by local moon sighting (Ruet-e-Hilal Committee),
so the real date can differ from the tabular one by a day or two. Results from
this module are flagged as approximate; pass an offset in days when the local
sighting is known.
"""

from __future__ import annotations

import math
from datetime import date

_EPOCH = 1948440  # Julian day number of 1 Muharram AH 1 (civil epoch, Friday 16 July 622)
_ORD_TO_JDN = 1721425


def to_jdn(year: int, month: int, day: int) -> int:
    return (day + math.ceil(29.5 * (month - 1)) + (year - 1) * 354
            + (3 + 11 * year) // 30 + _EPOCH - 1)


def to_gregorian(year: int, month: int, day: int, offset_days: int = 0) -> date:
    return date.fromordinal(to_jdn(year, month, day) - _ORD_TO_JDN + offset_days)


def from_gregorian(d: date) -> tuple[int, int, int]:
    jdn = d.toordinal() + _ORD_TO_JDN
    year = (30 * (jdn - _EPOCH) + 10646) // 10631
    month = min(12, math.ceil((jdn - (29 + to_jdn(year, 1, 1))) / 29.5) + 1)
    day = jdn - to_jdn(year, month, 1) + 1
    return year, month, day
