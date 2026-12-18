"""Command line interface: waqt parse | kal | prayer | eval."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from datetime import date, datetime

from . import prayer
from .parser import Parser

# Gold labels used in benchmark files, and the reading each one corresponds to.
LABELS = {"yesterday": "past", "tomorrow": "future", "nowadays": "nowadays", "indefinite": "indefinite",
          "total": "total", "other": "other"}


def _parser(a) -> Parser:
    now = datetime.fromisoformat(a.now) if getattr(a, "now", None) else None
    return Parser(now=now, city=a.city, default_direction="past" if a.past_default else "future",
                  hijri_offset=a.hijri_offset)


def _lines(text: str | None) -> list[str]:
    if text in (None, "-"):
        return [l.rstrip("\n") for l in sys.stdin if l.strip()]
    return [text]


def cmd_parse(a) -> int:
    p = _parser(a)
    for line in _lines(a.text):
        matches = p.parse(line)
        if a.json:
            print(json.dumps({"text": line, "matches": [m.as_dict() for m in matches]}, ensure_ascii=False))
            continue
        print(line)
        if not matches:
            print("  (no date or time found)")
        for m in matches:
            extra = f"  [{m.direction} via '{m.cue}']" if m.cue else ""
            rng = f" .. {m.end_value}" if m.end_value else ""
            flags = f"  flags: {', '.join(m.flags)}" if m.flags else ""
            print(f"  {m.text!r:32} -> {m.value}{rng} ({m.grain}){extra}{flags}")
    return 0


def cmd_kal(a) -> int:
    p = _parser(a)
    for line in _lines(a.text):
        rs = p.readings(line)
        if a.json:
            print(json.dumps({"text": line, "readings": [r.__dict__ for r in rs]}, ensure_ascii=False))
            continue
        print(line)
        for r in rs:
            cue = f"  (cue: {r.cue}, {r.cue_kind})" if r.cue else ""
            off = f" {r.offset:+d} day" if r.offset is not None else ""
            print(f"  {r.word!r:10} -> {r.reading}{off}{cue}")
    return 0


def cmd_prayer(a) -> int:
    d = date.fromisoformat(a.date) if a.date else date.today()
    t = prayer.times(d, a.city)
    print(f"{a.city.title()} {d.isoformat()} (Karachi method, Hanafi Asr, UTC+5)")
    for k, v in t.items():
        print(f"  {k:8} {v.strftime('%H:%M')}")
    return 0


def evaluate(rows: list[dict], p: Parser) -> dict:
    """Score the reading of the first kal/parson word in each row against its gold label."""
    confusion: Counter = Counter()
    for row in rows:
        rs = [r for r in p.readings(row["text"]) if r.reading != "today"]
        got = rs[0].reading if rs else "none"
        confusion[(row["label"], got)] += 1
    n = sum(confusion.values())
    correct = sum(c for (gold, got), c in confusion.items() if LABELS.get(gold) == got)
    day_rows = [(g, got, c) for (g, got), c in confusion.items() if g in ("yesterday", "tomorrow")]
    day_n = sum(c for _, _, c in day_rows)
    day_ok = sum(c for g, got, c in day_rows if LABELS[g] == got)
    day_unres = sum(c for g, got, c in day_rows if got == "unresolved")
    return {"rows": n, "correct": correct, "accuracy": correct / n if n else 0.0,
            "day_rows": day_n, "day_correct": day_ok, "day_unresolved": day_unres,
            "confusion": {f"{g}->{got}": c for (g, got), c in sorted(confusion.items())}}


def cmd_eval(a) -> int:
    with open(a.file, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    res = evaluate(rows, _parser(a))
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    print(f"rows: {res['rows']}  correct: {res['correct']}  accuracy: {res['accuracy']:.1%}")
    print(f"yesterday/tomorrow rows: {res['day_rows']}  correct: {res['day_correct']}  "
          f"unresolved: {res['day_unresolved']}")
    for k, v in res["confusion"].items():
        print(f"  {k:28} {v}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="waqt", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--now", help="reference time, ISO 8601 (default: current local time)")
        sp.add_argument("--city", default="lahore", help=f"for prayer times: {', '.join(prayer.CITIES)}")
        sp.add_argument("--past-default", action="store_true",
                        help="read kal/parson as past when no tense cue is found (default: future)")
        sp.add_argument("--hijri-offset", type=int, default=0, help="days to add to tabular Hijri dates")
        sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("parse", help="find and resolve date/time expressions")
    sp.add_argument("text", nargs="?", help="text, or - to read lines from stdin")
    common(sp)
    sp.set_defaults(fn=cmd_parse)
    sp = sub.add_parser("kal", help="show how each aaj/kal/parson/tarson is read")
    sp.add_argument("text", nargs="?")
    common(sp)
    sp.set_defaults(fn=cmd_kal)
    sp = sub.add_parser("prayer", help="prayer times used for 'asr ke baad' style anchors")
    sp.add_argument("--city", default="lahore")
    sp.add_argument("--date")
    sp.set_defaults(fn=cmd_prayer)
    sp = sub.add_parser("eval", help="score kal readings against a labelled TSV (label, text)")
    sp.add_argument("file")
    common(sp)
    sp.set_defaults(fn=cmd_eval)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
