"""Prayer times for anchoring "asr ke baad" style expressions.

Uses the standard solar-position formulas (as in PrayTimes.org) with the
University of Islamic Sciences, Karachi convention that is the norm in
Pakistan: Fajr and Isha at 18 degrees below the horizon, Asr by the Hanafi
shadow ratio (2). Mosques publish their own timetables and add precautionary
minutes, so treat results as approximate (typically within a few minutes).
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

# (latitude, longitude). Pakistan Standard Time is UTC+5 with no DST.
CITIES = {
    "karachi": (24.8607, 67.0011),
    "lahore": (31.5204, 74.3587),
    "islamabad": (33.6844, 73.0479),
    "rawalpindi": (33.5651, 73.0169),
    "faisalabad": (31.4504, 73.1350),
    "multan": (30.1575, 71.5249),
    "peshawar": (34.0151, 71.5249),
    "quetta": (30.1798, 66.9750),
    "hyderabad": (25.3960, 68.3578),
    "sialkot": (32.4945, 74.5229),
}
PKT_OFFSET = 5.0


def _d2r(x: float) -> float:
    return x * math.pi / 180


def _r2d(x: float) -> float:
    return x * 180 / math.pi


def _sun(jd: float) -> tuple[float, float]:
    """Return (declination in degrees, equation of time in hours)."""
    d = jd - 2451545.0
    g = (357.529 + 0.98560028 * d) % 360
    q = (280.459 + 0.98564736 * d) % 360
    lam = (q + 1.915 * math.sin(_d2r(g)) + 0.020 * math.sin(_d2r(2 * g))) % 360
    e = 23.439 - 0.00000036 * d
    ra = _r2d(math.atan2(math.cos(_d2r(e)) * math.sin(_d2r(lam)), math.cos(_d2r(lam)))) / 15
    ra %= 24
    decl = _r2d(math.asin(math.sin(_d2r(e)) * math.sin(_d2r(lam))))
    eqt = q / 15 - ra
    eqt = (eqt + 12) % 24 - 12
    return decl, eqt


def _hour_angle(angle: float, lat: float, decl: float) -> float:
    """Hours from solar noon until the sun reaches `angle` degrees below the horizon."""
    num = -math.sin(_d2r(angle)) - math.sin(_d2r(lat)) * math.sin(_d2r(decl))
    den = math.cos(_d2r(lat)) * math.cos(_d2r(decl))
    return _r2d(math.acos(max(-1.0, min(1.0, num / den)))) / 15


def times(day: date, city: str = "lahore", lat: float | None = None, lng: float | None = None,
          tz: float = PKT_OFFSET) -> dict[str, datetime]:
    if lat is None or lng is None:
        lat, lng = CITIES[city.lower()]
    jd = day.toordinal() + 1721424.5 - lng / 360 + 0.5  # local noon
    decl, eqt = _sun(jd)
    noon = 12 + tz - lng / 15 - eqt
    asr_angle = -_r2d(math.atan(1 / (2 + math.tan(_d2r(abs(lat - decl))))))
    hours = {
        "fajr": noon - _hour_angle(18, lat, decl),
        "sunrise": noon - _hour_angle(0.833, lat, decl),
        "dhuhr": noon,
        "asr": noon + _hour_angle(asr_angle, lat, decl),
        "maghrib": noon + _hour_angle(0.833, lat, decl),
        "isha": noon + _hour_angle(18, lat, decl),
    }
    base = datetime(day.year, day.month, day.day)
    return {k: base + timedelta(minutes=round(v * 60)) for k, v in hours.items()}
