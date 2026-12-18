import csv
from datetime import date, datetime
from pathlib import Path

import pytest

from waqt import hijri, prayer, readings
from waqt.cli import evaluate, main
from waqt.parser import Parser
from waqt.text import tokenize

BENCH = Path(__file__).resolve().parent.parent / "benchmarks"


@pytest.mark.parametrize("text,reading,cue_kind", [
    ("kal karen gy", "future", "future-marker"),
    ("mene kal dekha tha tv par", "past", "past-auxiliary"),
    ("kal se wifi password mang rahi hay", "past", "since+progressive"),
    ("kal ja rahe hain", "future", "present-copula"),
    ("Kal se pakka", "unresolved", None),
    ("kal subha nao bajay se pehlay college jana hai", "future", "imperative/subjunctive"),
    ("سماعت کل تک کے لیے ملتوی کر دی", "future", "adjourned-until"),
    ("سپریم کورٹ نے بھی کل ریمارک کیا ہے", "past", "perfective"),
    ("کل رات زخموں سے جانبر نہ ہو سکا", "past", "perfective"),
    ("Dekhi thi kal", "past", "past-auxiliary"),
])
def test_readings(text, reading, cue_kind):
    r = [x for x in readings(text) if x.reading != "today"][0]
    assert r.reading == reading
    assert r.cue_kind == cue_kind


def test_reading_offsets():
    rs = readings("aaj nahi, parson aaunga")
    assert [(r.word, r.reading, r.offset) for r in rs] == [("aaj", "today", 0), ("parson", "future", 2)]


def test_tokenizer_splits_urdu_full_stop_and_maps_digits():
    toks = tokenize("وہ آئے تھے۔ کل ۵ بجے")
    assert [t.text for t in toks] == ["وہ", "آئے", "تھے", "۔", "کل", "5", "بجے"]


def test_hijri_roundtrip_and_known_dates():
    assert hijri.to_gregorian(1447, 9, 1) == date(2026, 2, 18)
    assert hijri.from_gregorian(date(2026, 12, 18)) == (1448, 7, 8)
    for ordinal in range(739000, 741000, 7):
        d = date.fromordinal(ordinal)
        assert hijri.to_gregorian(*hijri.from_gregorian(d)) == d


def test_prayer_times_match_published_karachi_method_lahore():
    # HalalTrip, University of Islamic Sciences Karachi method, Lahore, 1 Dec 2026:
    # Fajr 05:18, Sunrise 06:44, Zuhr 11:52, Asr 15:22, Maghrib 16:59, Isha 18:25
    t = {k: v.strftime("%H:%M") for k, v in prayer.times(date(2026, 12, 1), "lahore").items()}
    assert t == {"fajr": "05:18", "sunrise": "06:44", "dhuhr": "11:52", "asr": "15:22",
                 "maghrib": "16:59", "isha": "18:25"}


def test_unknown_city_gives_no_prayer_match():
    assert Parser(datetime(2026, 12, 18, 11), city="gotham").parse("asr ke baad") == []


def _rows(name):
    with open(BENCH / name, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def test_benchmarks_are_well_formed():
    labels = {"yesterday", "tomorrow", "nowadays", "indefinite", "total", "other"}
    for name, n in (("romanurdu_kal.tsv", 132), ("ud_urdu_kal.tsv", 76)):
        rows = _rows(name)
        assert len(rows) == n
        assert {r["label"] for r in rows} <= labels


def test_benchmark_scores_do_not_regress():
    p = Parser(datetime(2026, 12, 18, 12))
    assert evaluate(_rows("romanurdu_kal.tsv"), p)["correct"] >= 105
    assert evaluate(_rows("ud_urdu_kal.tsv"), p)["correct"] >= 67


def test_cli_parse_and_kal(capsys):
    assert main(["parse", "kal shaam 5 baje", "--now", "2026-12-18T11:00", "--json"]) == 0
    out = capsys.readouterr().out
    assert '"value": "2026-12-19T17:00:00"' in out
    assert main(["kal", "kal aaya tha", "--now", "2026-12-18T11:00"]) == 0
    assert "past -1 day" in capsys.readouterr().out
    assert main(["prayer", "--city", "karachi", "--date", "2026-12-18"]) == 0
    assert "maghrib  17:46" in capsys.readouterr().out
    assert main(["eval", str(BENCH / "ud_urdu_kal.tsv")]) == 0
    assert "rows: 76" in capsys.readouterr().out
