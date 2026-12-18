# waqt

Resolve Urdu and Roman Urdu date and time expressions (`kal shaam saadhe 5 baje`, `پرسوں`, `agle jumme`, `asr ke baad`, `25 tareekh`, `15 Ramzan`) to ISO 8601, with tense-aware disambiguation of words that mean both yesterday and tomorrow.

Pure Python, no dependencies, Python 3.10+.

## The problem

Pakistani customers, riders and staff write times the way they speak: *"kal shaam saadhe 5 baje tak deliver ho jayega?"*, *"parcel kal aaya tha"*, *"asr ke baad aa jao"*. Order bots, CRMs, call-centre tooling and LLM extraction pipelines need these as timestamps. Three things make this harder than in English:

1. **One word, two directions.** کل / *kal* means both *yesterday* and *tomorrow*; پرسوں / *parson* means both *the day before yesterday* and *the day after tomorrow*. Which one is meant "is generally clarified by the tense of the verb" ([Wiktionary, कल / کل](https://en.wiktionary.com/wiki/%E0%A4%95%E0%A4%B2); [Urdu relative-date table](https://en.wiktionary.org/wiki/%D8%A2%D8%AC)). A system that maps *kal* to tomorrow gets every complaint about yesterday's delivery wrong.
2. **The same spelling is often not a day at all.** *aaj kal* means "nowadays"; in Urdu script کل is also *kul*, "total" (*کل رقم*, *کل 44 وارداتوں*).
3. **Clock and calendar conventions that general parsers do not know**: *sawa / saadhe / paune / dedh / dhai* fractions, *shaam 7* meaning 19:00 and *raat 2* meaning 02:00 the next day, times anchored to prayers, day-first numeric dates, and Hijri dates fixed by local moon sighting.

General-purpose parsers do not cover this. [dateparser](https://github.com/scrapinghub/dateparser) (1.5.1, with `languages=["ur", "en"]`) found a date in 3 of the 14 example messages in [`examples/messages.txt`](examples/messages.txt), and all 3 were wrong: `05/01/2027` became 1 May (month first), `20 minute mein` ("in 20 minutes") became 20 minutes *ago*, and `کل رقم 4500 روپے` ("total Rs 4500") became the year 4500.

## How it works

1. **Normalize without losing offsets.** Urdu and Arabic-Indic digits become ASCII, Arabic letter forms (ك ي ه) become Urdu ones (ک ی ہ), and diacritics and zero-width joiners are dropped. Every token keeps its span in the original text.
2. **Find components.** Deictic days (*aaj, kal, parson, tarson*), weekdays with *agle / pichle / is / aane wale*, periods (*agle hafte*, *pichle mahine*), relative offsets (*2 din baad*, *aadhe ghante mein*), Gregorian dates (day first), *N tareekh*, Hijri dates and feasts, parts of the day, clock times with fractions, and prayer anchors. *hafta* is read as "week" after a modifier or number and as "Saturday" before *ko / wale*.
3. **Read deictic words.** *aaj kal* is "nowadays"; *kal ko* without a time is "someday"; Urdu-script کل followed by a noun such as رقم or by a number and a non-time noun is "total". Otherwise the direction comes from tense. Urdu is verb-final, so `waqt` takes the first verb group to the right of the word inside its clause (the nearest one to the left when the word ends the clause) and classifies it: future markers (*-ga/-gi/-ge*, گا/گی/گے, *hoga*), past auxiliaries (*tha/thi*, تھا/تھی), perfective participles (*aaya, hua, gaya*, آیا, ہوا), ergative *ne*, imperatives and subjunctives (*aa jana, bhej dein*, جائیں), *kal se* + progressive ("since yesterday"), *kal tak ... multavi* ("adjourned until tomorrow"), and a bare present copula (*kal chhutti hai*), which points forward. When no cue is found the word is reported as unresolved and the configured default is applied with a `direction_assumed` flag.
4. **Resolve.** Components next to each other (fillers such as *ko, ke, se, tak* allowed between them) form one expression. Hours are set by the part of the day (*subah, dopahar, shaam, raat*); a bare `3 baje` becomes 15:00 with a `meridiem_assumed` flag. Prayer anchors use solar-position formulas with the University of Islamic Sciences, Karachi convention (Fajr and Isha at 18°, Hanafi Asr). Hijri dates use the tabular calendar and are flagged as approximate. Every assumption is listed in `flags`.

## Results

### kal: yesterday or tomorrow, on real sentences

Two hand-labelled sets of real sentences containing *kal* / کل (details and licenses in [`benchmarks/README.md`](benchmarks/README.md)). Scores are for rows labelled yesterday or tomorrow. Reproduce with `python benchmarks/run_benchmarks.py`.

| Dataset | Rows (yesterday / tomorrow) | waqt, no default | waqt, default = future | always tomorrow | always yesterday | dateparser 1.5.1 |
|---|---|---|---|---|---|---|
| Roman Urdu comments (UCI Roman Urdu Data Set) | 95 (37 / 58) | 80.0% (14 unresolved) | 94.7% | 61.1% | 38.9% | 0.0% (no date found in 95) |
| Urdu-script news (UD Urdu-UDTB) | 70 (52 / 18) | 87.1% (3 unresolved) | 87.1% | 25.7% | 74.3% | 0.0% (no date found in 70) |

Non-day readings were all recognized: 28/28 *aaj kal* in the Roman Urdu set, and 2/2 آج کل plus 4/4 کل = total in the Urdu set.

How to read these numbers: the Roman Urdu set was read while the rules were written, so it is in-sample. The Urdu set was labelled after the first version of the rules was frozen; that version scored 50/76 over all labels. After inspecting errors on the 59 UD train-split sentences only (the largest fix was a tokenizer bug), the 17 dev and test sentences, whose errors were never inspected, score 14/17.

The "always" columns are what a bot that hard-codes one meaning gets. The best constant answer depends on the genre (comments talk about plans, news reports yesterday), which is why a fixed mapping fails in one of the two settings.

### Prayer times

`waqt prayer` matches HalalTrip's published Karachi-method timetable for Lahore on 1 December 2026 to the minute for all six times (Fajr 05:18, Sunrise 06:44, Zuhr 11:52, Asr 15:22, Maghrib 16:59, Isha 18:25) and matches 22 of 24 times over 9-10 November and 1-2 December 2026 (Zuhr on 9 and 10 November is one minute earlier than published) ([HalalTrip, Lahore](https://www.halaltrip.com/prayer-tools/prayer-times?city=-2767043)). This is covered by a test.

### Hijri dates

The tabular calendar against Pakistan's 2026 moon-sighting decisions:

| Event | Tabular | Pakistan (Ruet-e-Hilal) |
|---|---|---|
| 1 Ramzan 1447 | 18 Feb 2026 | 19 Feb 2026 ([Arab News](https://www.arabnews.pk/node/2636481)) |
| Eid ul Fitr, 1 Shawwal 1447 | 20 Mar 2026 | 21 Mar 2026 ([Dawn](https://www.dawn.com/news/1983722)) |
| Eid ul Adha, 10 Zil Hajj 1447 | 27 May 2026 | 27 May 2026 ([Daily Times](https://dailytimes.com.pk/?p=1495170)) |

Use `hijri_offset=1` (or `--hijri-offset 1`) when the local month started a day late.

## Install

```bash
pip install git+https://github.com/hassaanop-commits/waqt
```

## Usage

### Command line

```console
$ waqt parse "Bhai order kal shaam saadhe 5 baje tak deliver ho jayega?" --now 2026-12-18T11:00
Bhai order kal shaam saadhe 5 baje tak deliver ho jayega?
  'kal shaam saadhe 5 baje'        -> 2026-12-19T17:30:00 (minute)  [future via 'jayega']

$ waqt kal "Parcel kal aaya tha, kal dobara bhejenge" --now 2026-12-18T11:00
Parcel kal aaya tha, kal dobara bhejenge
  'kal'      -> past -1 day  (cue: tha, past-auxiliary)
  'kal'      -> future +1 day  (cue: bhejenge, future-marker)

$ waqt parse "کل شام پانچ بجے دکان پر آ جائیں" --now 2026-12-18T11:00 --json
{"text": "کل شام پانچ بجے دکان پر آ جائیں", "matches": [{"text": "کل شام پانچ بجے", "start": 0, "end": 15, "value": "2026-12-19T17:00:00", "grain": "minute", "direction": "future", "cue": "جائیں"}]}

$ waqt parse - --now 2026-12-18T11:00 --city karachi < examples/messages.txt
...
Asr ke baad aa jao, rate final kar lete hain
  'Asr ke baad'                    -> 2026-12-18T16:10:00 (prayer)  flags: date_assumed, after_asr
Meeting 05/01/2027 ko subah 10 baje hai
  '05/01/2027 ko subah 10 baje'    -> 2027-01-05T10:00:00 (minute)
Aaj kal sab kuch mehnga ho gaya hai
  (no date or time found)
کل رقم 4500 روپے بنتی ہے
  (no date or time found)
...

$ waqt prayer --city lahore --date 2026-12-18
Lahore 2026-12-18 (Karachi method, Hanafi Asr, UTC+5)
  fajr     05:29
  sunrise  06:56
  dhuhr    11:59
  asr      15:25
  maghrib  17:02
  isha     18:29

$ waqt eval benchmarks/ud_urdu_kal.tsv    # score readings against your own labelled TSV
```

Options: `--now` (reference time), `--city` (prayer anchors: karachi, lahore, islamabad, rawalpindi, faisalabad, multan, peshawar, quetta, hyderabad, sialkot), `--past-default` (read unresolved *kal* as yesterday, e.g. for complaint tickets), `--hijri-offset N`, `--json`.

### Library

```python
from datetime import datetime
from waqt import Parser, parse, readings

now = datetime(2026, 12, 18, 11, 0)
for m in parse("Agle jumme ko payment kar dunga, aur pichle mahine ka bill bhi", now=now):
    print(m.as_dict())
# {'text': 'Agle jumme', 'start': 0, 'end': 10, 'value': '2026-12-25', 'grain': 'day', 'flags': ['week_starts_monday']}
# {'text': 'pichle mahine', 'start': 37, 'end': 50, 'value': '2026-11-01', 'grain': 'month', 'end_value': '2026-11-30'}

parser = Parser(now=now, city="karachi", default_direction="past", hijri_offset=1)
parser.parse("kal maghrib ke baad")
readings("aaj kal sab busy hain")   # -> reading='nowadays'
```

`Match` fields: `text`, `start`, `end` (offsets into the input), `value` (ISO date or datetime), `grain` (`minute`, `part`, `prayer`, `day`, `week`, `month`, `year`), `end_value` for periods, `direction` and `cue` when tense decided the date, and `flags` for every assumption (`direction_assumed`, `meridiem_assumed`, `date_assumed`, `year_assumed`, `month_assumed`, `week_starts_monday`, `hijri_tabular_approx`, `after_<prayer>`).

## Limits

- **Rules, not a model.** Tense cues are word lists and suffix patterns. Headlines without a verb (*"PTI ka kal hartal ka elaan"*), sentences where the governing verb is far from *kal*, and figurative uses are the main error sources; inspect `direction_assumed` matches.
- **The benchmarks are small** (95 and 70 day-labelled rows) and labelled by one person; the Roman Urdu score is in-sample. Treat the numbers as indicative, not as a measured error rate for your traffic.
- **Roman Urdu spelling varies without limit.** Common variants are listed; unusual ones are missed.
- **Conventions are choices.** *agle jumme* is read as Friday of next week (Monday-start weeks) and *is jumme* as the coming Friday; speakers differ. Bare *3 baje* is read as 15:00 (hours 1-6 as PM, 7-11 as AM).
- **Habitual and recurring expressions** (*hafte ko shop band hoti hai*, "on Saturdays") resolve to the next occurrence; recurrence is not modelled.
- **Hijri dates are tabular**, a day or two off from local sighting until you set an offset. Prayer times are astronomical estimates; mosques add precautionary minutes.
- Times are naive local datetimes in Pakistan Standard Time (UTC+5); no time-zone conversion.

## References

- Pustejovsky, J. et al. (2005). *The Specification Language TimeML.* (TIMEX3 normalization of relative expressions against an anchor.)
- Lange, L., Strötgen, J., Adel, H., Klakow, D. (2023). *Multilingual Normalization of Temporal Expressions with Masked Language Models.* EACL. [arXiv:2205.10399](https://arxiv.org/abs/2205.10399)
- Sharf, Z. (2017). *Roman Urdu Data Set.* UCI Machine Learning Repository. [doi:10.24432/C58325](https://doi.org/10.24432/C58325)
- Universal Dependencies, [UD_Urdu-UDTB](https://github.com/UniversalDependencies/UD_Urdu-UDTB).
- Zarrabi-Jorshari, H. *PrayTimes.org: prayer times calculation* (solar declination, equation of time, Asr shadow ratio).
- [dateparser](https://github.com/scrapinghub/dateparser), the baseline used above.

## License

MIT for the code. The benchmark TSV files keep the licenses of their sources (CC BY 4.0 and CC BY-NC-SA 4.0); see [`benchmarks/README.md`](benchmarks/README.md).
