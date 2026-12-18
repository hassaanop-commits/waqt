from datetime import datetime

import pytest

from waqt import Parser, parse

NOW = datetime(2026, 12, 18, 11, 0)  # Friday


def one(text, **kw):
    ms = parse(text, now=NOW, **kw)
    assert len(ms) == 1, ms
    return ms[0]


@pytest.mark.parametrize("text,value", [
    ("kal shaam saadhe 5 baje aa jana", "2026-12-19T17:30:00"),
    ("کل شام پانچ بجے آئیں گے", "2026-12-19T17:00:00"),
    ("parson subah 10 baje", "2026-12-20T10:00:00"),
    ("kal dopahar 2 bajay", "2026-12-19T14:00:00"),
    ("aaj raat 2 baje", "2026-12-19T02:00:00"),
    ("aaj raat 9 baje", "2026-12-18T21:00:00"),
    ("kal sawa 8 baje subah", "2026-12-19T08:15:00"),
    ("kal paune 6 baje shaam", "2026-12-19T17:45:00"),
    ("kal dedh baje", "2026-12-19T13:30:00"),
    ("kal dhai baje", "2026-12-19T14:30:00"),
    ("kal 5 baj kar 10 minute pe", "2026-12-19T17:10:00"),
    ("kal 5 bajne mein 10 minute", "2026-12-19T16:50:00"),
    ("kal 5:30 pm", "2026-12-19T17:30:00"),
    ("kal 9.30 baje", "2026-12-19T09:30:00"),
    ("کل صبح ۹ بجے", "2026-12-19T09:00:00"),
])
def test_day_plus_time(text, value):
    assert one(text).value == value


@pytest.mark.parametrize("text,value", [
    ("kal aaya tha", "2026-12-17"),
    ("kal aaunga", "2026-12-19"),
    ("kal delivery hogi", "2026-12-19"),
    ("parson mila tha", "2026-12-16"),
    ("tarson jayenge", "2026-12-21"),
    ("پرسوں ملاقات ہوئی تھی", "2026-12-16"),
    ("کل بارش ہو گئی", "2026-12-17"),
    ("kal chutti hai", "2026-12-19"),
])
def test_kal_direction(text, value):
    assert one(text).value == value


def test_kal_time_direction_uses_verb_after_expression():
    m = one("kal raat 2 baje phone aaya tha")
    assert m.value == "2026-12-18T02:00:00"
    assert m.direction == "past"


def test_unresolved_kal_uses_default_and_flags_it():
    m = one("kal 5 baje")
    assert m.value == "2026-12-19T17:00:00"
    assert "direction_assumed" in m.flags
    m = parse("kal", now=NOW, default_direction="past")[0]
    assert m.value == "2026-12-17"


@pytest.mark.parametrize("text", ["aaj kal sab busy hain", "آج کل مہنگائی ہے", "kal ko yeh na kehna",
                                  "کل رقم 5000 روپے", "کل 44 وارداتوں میں", "کل ہند کانگریس"])
def test_non_day_readings_produce_no_match(text):
    assert parse(text, now=NOW) == []


@pytest.mark.parametrize("text,value", [
    ("2 din baad", "2026-12-20"),
    ("3 din pehle", "2026-12-15"),
    ("do hafte baad", "2027-01-01"),
    ("ek mahine baad", "2027-01-18"),
    ("teen din mein", "2026-12-21"),
])
def test_relative_days(text, value):
    assert one(text).value == value


@pytest.mark.parametrize("text,value", [
    ("aadhe ghante mein pohnch jaunga", "2026-12-18T11:30:00"),
    ("2 ghante baad", "2026-12-18T13:00:00"),
    ("dedh ghante mein", "2026-12-18T12:30:00"),
    ("10 minute mein", "2026-12-18T11:10:00"),
])
def test_relative_time(text, value):
    assert one(text).value == value


@pytest.mark.parametrize("text,value", [
    ("is jumme", "2026-12-18"),
    ("agle jumme ko delivery hogi", "2026-12-25"),
    ("pichle itwar", "2026-12-13"),
    ("mangal ko aana", "2026-12-22"),
    ("mangal ko aaya tha", "2026-12-15"),
    ("hafte ko chutti hai", "2026-12-19"),
    ("اگلے پیر", "2026-12-21"),
    ("aane wale budh ko", "2026-12-23"),
])
def test_weekdays(text, value):
    assert one(text).value == value


def test_hafta_as_week_vs_saturday():
    m = one("agle hafte")
    assert (m.value, m.end_value, m.grain) == ("2026-12-21", "2026-12-27", "week")
    assert one("pichle mahine ka bill").value == "2026-11-01"
    assert one("pichle mahine ka bill").end_value == "2026-11-30"


@pytest.mark.parametrize("text,value", [
    ("15 December ko", "2027-12-15"),
    ("25 دسمبر", "2026-12-25"),
    ("15/12/2026", "2026-12-15"),
    ("05/12/2026", "2026-12-05"),  # day first, as written in Pakistan
    ("25 tareekh ko salary aayegi", "2026-12-25"),
    ("10 tareekh ko aayi thi", "2026-12-10"),
    ("5 tareekh ko aayegi", "2027-01-05"),
    ("December 31", "2026-12-31"),
    ("3 mai ko", "2027-05-03"),
])
def test_dates(text, value):
    assert one(text).value == value


def test_mai_without_number_is_not_may():
    assert parse("main ghar mai hun", now=NOW) == []


def test_hijri_dates_are_flagged_approximate():
    m = one("15 Ramzan ko")
    assert m.value == "2027-02-22"
    assert "hijri_tabular_approx" in m.flags
    assert one("1 Shawwal 1447").value == "2026-03-20"
    assert one("eid ul adha").value == "2027-05-17"
    assert Parser(NOW, hijri_offset=1).parse("1 Shawwal 1447")[0].value == "2026-03-21"


def test_prayer_anchor():
    m = one("asr ke baad aa jao")
    assert m.value == "2026-12-18T15:25:00"
    assert m.grain == "prayer" and "after_asr" in m.flags
    m = parse("kal maghrib ke baad", now=NOW, city="karachi")[0]
    assert m.value == "2026-12-19T17:47:00"


def test_time_only_rolls_to_tomorrow_when_passed():
    assert one("8 baje").value == "2026-12-19T08:00:00"
    assert one("shaam 7 baje").value == "2026-12-18T19:00:00"


def test_meridiem_assumption_flagged():
    m = one("3 baje aana")
    assert m.value == "2026-12-18T15:00:00" and "meridiem_assumed" in m.flags


def test_spans_point_into_original_text():
    text = "Bhai, کلِ شام ۵ بجے آ جانا"
    m = parse(text, now=NOW)[0]
    assert text[m.start:m.end] == m.text == "کلِ شام ۵ بجے"
    assert m.value == "2026-12-19T17:00:00"


def test_multiple_expressions():
    ms = parse("kal nahi ho sakta, parson shaam 6 baje aa jaunga", now=NOW)
    assert [m.value for m in ms] == ["2026-12-19", "2026-12-20T18:00:00"]
