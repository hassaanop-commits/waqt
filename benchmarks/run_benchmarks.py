"""Reproduce the kal-resolution table in the README.

    python benchmarks/run_benchmarks.py

dateparser is optional; install it to include that baseline (pip install dateparser).
"""

from __future__ import annotations

import csv
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from waqt import Parser  # noqa: E402

FILES = {"Roman Urdu (UCI comments)": "romanurdu_kal.tsv", "Urdu script (UD Urdu-UDTB news)": "ud_urdu_kal.tsv"}
GOLD = {"yesterday": "past", "tomorrow": "future", "nowadays": "nowadays", "total": "total",
        "indefinite": "indefinite", "other": "other"}
KAL = re.compile(r"(?i)(?<![^\W\d_])(kal|کل)(?![^\W\d_])")
BASE = datetime(2026, 12, 18, 12, 0)


def waqt_reading(p: Parser, text: str) -> str:
    rs = [r for r in p.readings(text) if r.reading != "today"]
    return rs[0].reading if rs else "none"


def dateparser_reading(text: str) -> str:
    try:
        from dateparser.search import search_dates
    except ImportError:
        return "n/a"
    found = search_dates(text, languages=["ur", "en"], settings={"RELATIVE_BASE": BASE}) or []
    for frag, dt in found:
        if KAL.search(frag):
            return "past" if dt.date() < BASE.date() else "future" if dt.date() > BASE.date() else "today"
    return "none"


def main() -> None:
    p = Parser(now=BASE)
    print("| Dataset | Rows (yesterday / tomorrow) | waqt, no default | waqt, default=future "
          "| always tomorrow | always yesterday | dateparser 1.x |")
    print("|---|---|---|---|---|---|---|")
    for name, fname in FILES.items():
        with open(ROOT / fname, encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f, delimiter="\t") if r["label"] in ("yesterday", "tomorrow")]
        n = len(rows)
        gold = [GOLD[r["label"]] for r in rows]
        w = [waqt_reading(p, r["text"]) for r in rows]
        wd = ["future" if x == "unresolved" else x for x in w]
        dp = [dateparser_reading(r["text"]) for r in rows]
        y = sum(g == "past" for g in gold)

        def acc(pred):
            return f"{sum(a == b for a, b in zip(pred, gold)) / n:.1%}"

        dp_cell = "n/a" if dp and dp[0] == "n/a" else f"{acc(dp)} ({sum(x == 'none' for x in dp)} no date)"
        print(f"| {name} | {n} ({y} / {n - y}) | {acc(w)} ({w.count('unresolved')} unresolved) | {acc(wd)} "
              f"| {acc(['future'] * n)} | {acc(['past'] * n)} | {dp_cell} |")

    print()
    print("Non-day readings (aaj kal = nowadays, Urdu-script کل = total):")
    for name, fname in FILES.items():
        with open(ROOT / fname, encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f, delimiter="\t") if r["label"] in ("nowadays", "total")]
        ok = sum(waqt_reading(p, r["text"]) == GOLD[r["label"]] for r in rows)
        print(f"  {name}: {ok}/{len(rows)}")


if __name__ == "__main__":
    main()
