# Benchmarks

Two sets of real sentences containing kal / کل, each hand-labelled with the
meaning of the first occurrence: `yesterday`, `tomorrow`, `nowadays` (aaj kal),
`total` (Urdu-script کل read as kul), `indefinite` (kal ko, film titles, "the
yesteryear"), or `other` (unclear or not temporal). Labels were written by the
author by reading each sentence; they were not produced by the tool.

| File | Source | Rows | License of the text |
|---|---|---|---|
| `romanurdu_kal.tsv` | All 132 comments containing the word `kal` in the Roman Urdu Data Set (Sharf, 2017, UCI ML Repository, [doi:10.24432/C58325](https://doi.org/10.24432/C58325)); `row` is the 0-based row in the CSV | 132 | CC BY 4.0 |
| `ud_urdu_kal.tsv` | All 76 sentences containing the token `کل` in [UD_Urdu-UDTB](https://github.com/UniversalDependencies/UD_Urdu-UDTB) (train, dev and test); `row` is the sentence id | 76 | CC BY-NC-SA 4.0 (non-commercial) |

The MIT license of this repository covers the code only; the two TSV files keep
the licenses of their sources.

How the rules relate to the data, so the numbers can be read correctly:

* `romanurdu_kal.tsv` was read while the tense rules were written: it is
  development data and its score is in-sample.
* `ud_urdu_kal.tsv` was labelled after the first version of the rules was
  frozen. That version scored 50/76. Errors on the 59 train-split sentences
  were then inspected; the fixes were general (a tokenizer bug that glued the
  Urdu full stop ۔ to the last verb, "ho gaya" groups, adjourned-until-kal,
  number + noun after کل = total). The 17 dev and test sentences were not
  inspected for errors: they score 14/17 with the current rules.

Run `python benchmarks/run_benchmarks.py` to reproduce the README table.
