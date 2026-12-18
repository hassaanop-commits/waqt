"""Word lists for Urdu-script and Roman Urdu temporal expressions.

All keys are in normalized form (see :func:`waqt.text.normalize`): lowercase,
ASCII digits, Urdu letter forms (ک ی ہ), diacritics removed.
"""

from __future__ import annotations


def _expand(table: dict[str, tuple[str, ...]]) -> dict[str, str]:
    out: dict[str, str] = {}
    for value, forms in table.items():
        for f in forms:
            out[f] = value
    return out


# Deictic day words. kal / parson / tarson are bidirectional: the sign is
# decided by tense (see waqt.tense).
DAYREL = {
    **{w: 0 for w in ("aaj", "aj", "ajj", "aaj", "آج", "today")},
    **{w: 1 for w in ("kal", "kl", "kall", "کل")},
    **{w: 2 for w in ("parson", "parso", "parsun", "parsoon", "parsun", "پرسوں", "پرسو")},
    **{w: 3 for w in ("tarson", "tarso", "ترسوں")},
}
ENGLISH_DAYREL = {"tomorrow": 1, "yesterday": -1, "tmrw": 1, "tmw": 1}

NUMBERS = {
    **{w: 1 for w in ("ek", "aik", "ik", "ایک", "one")},
    **{w: 2 for w in ("do", "dou", "دو", "two")},
    **{w: 3 for w in ("teen", "tin", "تین", "three")},
    **{w: 4 for w in ("char", "chaar", "چار", "four")},
    **{w: 5 for w in ("panch", "paanch", "panj", "پانچ", "five")},
    **{w: 6 for w in ("che", "chay", "chhe", "chhay", "chhey", "چھ", "چھے", "six")},
    **{w: 7 for w in ("saat", "sat", "سات", "seven")},
    **{w: 8 for w in ("aath", "ath", "aat", "آٹھ", "eight")},
    **{w: 9 for w in ("nau", "nao", "نو", "nine")},
    **{w: 10 for w in ("das", "dus", "دس", "ten")},
    **{w: 11 for w in ("gyarah", "gyara", "giyara", "gyaarah", "گیارہ", "eleven")},
    **{w: 12 for w in ("barah", "bara", "baara", "baarah", "بارہ", "twelve")},
    **{w: 15 for w in ("pandrah", "pandra", "پندرہ")},
    **{w: 20 for w in ("bees", "بیس")},
    **{w: 30 for w in ("tees", "تیس")},
}

# Clock fractions: value is (kind, amount).
#   ("add", 0.25)  sawa 5   -> 5:15
#   ("add", 0.5)   saadhe 5 -> 5:30
#   ("sub", 0.25)  paune 6  -> 5:45
#   ("abs", 1.5)   dedh     -> 1:30 (stands alone)
FRACTIONS = {
    **{w: ("add", 0.25) for w in ("sawa", "sava", "swa", "سوا")},
    **{w: ("add", 0.5) for w in ("sadhe", "saadhe", "sarhe", "saarhe", "sadhay", "saade", "saday", "ساڑھے")},
    **{w: ("sub", 0.25) for w in ("paune", "pone", "pauney", "ponay", "paunay", "پونے")},
    **{w: ("abs", 1.5) for w in ("dedh", "derh", "dairh", "dedh", "ڈیڑھ")},
    **{w: ("abs", 2.5) for w in ("dhai", "dhaai", "adhai", "arhai", "ڈھائی", "اڑھائی")},
    **{w: ("abs", 0.5) for w in ("aadha", "aadhe", "adha", "adhe", "آدھا", "آدھے", "half")},
}

BAJE = {"baje", "baj", "bajay", "bajey", "bje", "bjy", "bajy", "bajhay", "bajai", "baja", "bja", "bajke",
        "بجے", "بجا", "بج", "oclock"}

AMPM = {"am": "am", "pm": "pm", "a.m": "am", "p.m": "pm"}

# Parts of the day. Value: (name, default hour when no clock time is given).
PARTS = {
    **{w: ("morning", 9) for w in ("subah", "subha", "subh", "sobah", "subuh", "صبح", "morning")},
    **{w: ("noon", 13) for w in ("dopahar", "dopehar", "dopehr", "duphair", "dophar", "dupehar",
                                 "dopaher", "دوپہر", "noon", "afternoon")},
    **{w: ("afternoon", 16) for w in ("sehpahar", "sehpehar", "سہ پہر", "سہپہر")},
    **{w: ("evening", 18) for w in ("sham", "shaam", "شام", "evening")},
    **{w: ("night", 21) for w in ("raat", "rat", "rath", "رات", "night", "tonight")},
}

PRAYERS = {
    **{w: "fajr" for w in ("fajr", "fajar", "فجر")},
    **{w: "dhuhr" for w in ("zuhr", "zohar", "zuhar", "zohr", "dhuhr", "ظہر")},
    **{w: "asr" for w in ("asr", "asar", "عصر")},
    **{w: "maghrib" for w in ("maghrib", "magrib", "maghrb", "مغرب")},
    **{w: "isha" for w in ("isha", "esha", "ishaa", "عشاء", "عشا")},
}

WEEKDAYS = {
    **{w: 0 for w in ("pir", "peer", "somwar", "somvar", "monday", "mon", "پیر", "سوموار")},
    **{w: 1 for w in ("mangal", "mangalwar", "tuesday", "tue", "منگل")},
    **{w: 2 for w in ("budh", "budhwar", "wednesday", "بدھ")},
    **{w: 3 for w in ("jumerat", "jumeraat", "jumairat", "jumeraat", "thursday", "thu", "جمعرات")},
    **{w: 4 for w in ("juma", "jumma", "jumah", "jumuah", "jumme", "jume", "jummah", "jumay",
                      "friday", "fri", "جمعہ", "جمعے")},
    **{w: 5 for w in ("saturday", "sanichar", "سنیچر")},
    **{w: 6 for w in ("itwar", "itwaar", "ittwar", "itvar", "sunday", "اتوار")},
}
# "hafta" is both Saturday and "week"; handled in the parser.
HAFTA = {"hafta", "hafte", "haftay", "hafty", "ہفتہ", "ہفتے"}

MODIFIERS = {
    **{w: 1 for w in ("agla", "agle", "aglay", "agli", "agly", "اگلا", "اگلے", "اگلی", "next")},
    **{w: -1 for w in ("pichla", "pichle", "pichlay", "pichli", "pichly", "guzishta", "guzashta",
                       "پچھلا", "پچھلے", "پچھلی", "گزشتہ", "last", "previous")},
    **{w: 0 for w in ("is", "iss", "اس", "this")},
}
AANE = {"aane", "anay", "aanay", "ane", "آنے"}
WALE = {"wale", "walay", "wali", "wala", "waly", "والے", "والی", "والا"}

UNITS = {
    **{w: "day" for w in ("din", "dino", "dinon", "دن", "دنوں", "day", "days")},
    **{w: "week" for w in ("hafton", "ہفتوں", "week", "weeks")},
    **{w: "month" for w in ("mahina", "mahine", "mahinay", "maheena", "maheene", "mahiny",
                            "مہینہ", "مہینے", "مہینوں", "month", "months")},
    **{w: "year" for w in ("saal", "sal", "سال", "year", "years")},
    **{w: "hour" for w in ("ghanta", "ghante", "ghanty", "ghantay", "گھنٹہ", "گھنٹے", "گھنٹوں",
                           "hour", "hours", "hr", "hrs")},
    **{w: "minute" for w in ("minute", "minutes", "minat", "mint", "min", "mins", "منٹ")},
}

AFTER = {"baad", "bad", "bd", "بعد", "later"}
WITHIN = {"mein", "main", "mn", "me", "mai", "men", "میں", "in"}
BEFORE = {"pehle", "pehlay", "pehly", "phly", "pahle", "پہلے", "ago"}

MONTHS = {
    **{w: 1 for w in ("january", "jan", "جنوری")},
    **{w: 2 for w in ("february", "feb", "فروری")},
    **{w: 3 for w in ("march", "mar", "مارچ")},
    **{w: 4 for w in ("april", "apr", "اپریل")},
    **{w: 5 for w in ("may", "mai", "مئی")},
    **{w: 6 for w in ("june", "jun", "جون")},
    **{w: 7 for w in ("july", "jul", "جولائی")},
    **{w: 8 for w in ("august", "aug", "اگست")},
    **{w: 9 for w in ("september", "sep", "sept", "ستمبر")},
    **{w: 10 for w in ("october", "oct", "اکتوبر")},
    **{w: 11 for w in ("november", "nov", "نومبر")},
    **{w: 12 for w in ("december", "dec", "دسمبر")},
}
# Month tokens that are ordinary words unless a day number precedes them.
AMBIGUOUS_MONTHS = {"mai", "may", "mar"}

# Hijri months as token sequences (longest match wins).
HIJRI_MONTHS: dict[tuple[str, ...], int] = {}
for _num, _forms in {
    1: ("muharram", "muharam", "محرم"),
    2: ("safar", "صفر"),
    3: ("rabi ul awwal", "rabi ul awal", "rabiul awwal", "rabiul awal", "ربیع الاول"),
    4: ("rabi us sani", "rabi ul sani", "rabi us saani", "rabi ul akhir", "ربیع الثانی", "ربیع الآخر"),
    5: ("jamadi ul awwal", "jamadi ul awal", "jumada al ula", "جمادی الاول", "جمادی الاولی"),
    6: ("jamadi us sani", "jamadi ul sani", "jamadi ul akhir", "jumada al akhirah", "جمادی الثانی"),
    7: ("rajab", "رجب"),
    8: ("shaban", "shabaan", "شعبان"),
    9: ("ramzan", "ramazan", "ramadan", "ramzaan", "رمضان"),
    10: ("shawwal", "shawal", "شوال"),
    11: ("ziqad", "zilqad", "zil qad", "zul qadah", "ذوالقعدہ", "ذیقعد", "ذی قعدہ"),
    12: ("zilhaj", "zil hajj", "zilhajj", "zil haj", "zul hijjah", "ذوالحجہ", "ذی الحجہ"),
}.items():
    for _f in _forms:
        HIJRI_MONTHS[tuple(_f.split())] = _num

# Named days fixed in the Hijri calendar: (month, day).
HIJRI_FEASTS: dict[tuple[str, ...], tuple[int, int]] = {}
for _md, _forms in {
    (10, 1): ("eid ul fitr", "eid ul fitar", "eid ul fiter", "choti eid", "meethi eid", "عید الفطر",
              "میٹھی عید", "چھوٹی عید"),
    (12, 10): ("eid ul adha", "eid ul azha", "bakra eid", "bakri eid", "bari eid", "badi eid",
               "عید الاضحی", "بقرہ عید", "بڑی عید"),
    (9, 1): ("pehla roza", "پہلا روزہ"),
    (3, 12): ("eid milad un nabi", "12 rabi ul awwal", "عید میلاد النبی"),
    (1, 10): ("ashura", "ashoora", "عاشورہ"),
}.items():
    for _f in _forms:
        HIJRI_FEASTS[tuple(_f.split())] = _md

TAREEKH = {"tareekh", "tarikh", "tareek", "tarik", "تاریخ", "tareekh", "tareekhko"}

# Words that may sit between parts of one expression without breaking it.
FILLERS = {"ko", "ke", "ki", "ka", "k", "se", "sy", "say", "tak", "tk", "wale", "walay", "wali",
           "din", "at", "on", "the", "of", "by", "hi", "he", "bhi", "b", "to", "tou",
           "کو", "کے", "کی", "کا", "سے", "تک", "والے", "والی", "ہی", "بھی", "تو", "دن"}

# After Urdu-script کل these nouns mean "kul" (total), not a day.
KUL_NOUNS = {"رقم", "تعداد", "آبادی", "لاگت", "بل", "قیمت", "وزن", "مالیت", "ملا", "اثاثے", "اخراجات",
             "آمدنی", "نشستیں", "ووٹ", "ووٹوں", "حجم", "کاروبار", "پیداوار", "منافع", "سرمایہ",
             "جماعتی", "ہند", "پاکستان", "وقتی", "مدت", "رقبہ", "خرچ", "مجموعہ"}
CURRENCY_OR_COUNT = {"روپے", "روپیہ", "rs", "rupay", "rupees", "افراد", "لوگ", "کلو", "ارب", "کروڑ",
                     "لاکھ", "ہزار", "فیصد", "ملین", "بلین", "ڈالر", "پوائنٹس", "رنز", "ووٹ", "سیٹیں"}
