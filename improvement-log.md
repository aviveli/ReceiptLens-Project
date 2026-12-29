# Improvement log

## 2026-12-29 - Date and currency blocked auto-posts

The [frozen dev run](eval/runs/pipeline-dev-2026-12-29-uncompiled/results.md) auto-posted **0/100** receipts. Every extraction lacked a date, so all 100 failed the completeness check. Of those, 91 also lacked a currency. The [reviewed dev labels](eval/sets/date-currency/README.md) record no printed currency on 91 receipts. Dates remain unverified: most date text is obscured, which does not prove that no date was printed.

The team [changed the posting rules](eval/contract-changes.md) so dates no longer affect eligibility. The pipeline still extracts dates; the independent OCR reader still checks totals when it finds them. The new USD 200 cap applies when either reader detects a currency, using an explicit conversion rate for non-USD amounts. If neither reader detects a currency, the cap does not apply. If the readers report different currencies, the receipt goes to review.

| Check on the same 100 dev receipts | Result |
| --- | ---: |
| Frozen live run, original rules | 0 auto-posts |
| Offline replay, date checks removed | 7 eligible |
| Offline replay, revised date and currency rules | 82 eligible |
| [Live rerun](eval/runs/pipeline-dev-2026-12-29-usd200/results.md), revised rules | 83 auto-posts |

The USD 200 cap did not apply to 76 of the 83 live auto-posts; the other seven passed it. Exact-total accuracy across the dev set stayed at 97/98 labeled totals. The higher posting rate passed C2, but full auto-post precision (C1) remains inconclusive because not all posted fields have independent labels.

## 2026-12-29 - Amount mismatches awaiting team triage

In the [live rerun](eval/runs/pipeline-dev-2026-12-29-usd200/items.jsonl), 71 of 83 auto-posts matched all amounts scored by CORD. The other 12 are below, in dev row order. A team member must compare the receipts with the labels and assign the first failure categories before any agent does. No categories or fixes have been assigned here.

The [scorer](eval/harness/scoring.py) compares line totals as a multiset, ignoring order and item names. For those rows, the table shows only unmatched amounts after removing the amounts both sides share. `None` means no posted value; `[]` means no unmatched amounts on that side. For the receipt images, see the [local export instructions](eval/sets/date-currency/README.md#how-to-label): row `3` is `dev-003.png`, and the other rows follow the same pattern.

| Dev row | Scored field | CORD reference | Posted |
| ---: | --- | ---: | ---: |
| 3 | Tax | `0` | `None` |
| 4 | Subtotal | `41000` | `None` |
| 37 | Unmatched line totals | `[]` | `[50000]` |
| 47 | Subtotal | `42000` | `None` |
| 48 | Tax | `5592` | `None` |
| 53 | Unmatched line totals | `[]` | `[0, 0]` |
| 69 | Tax; total | `15908`; `174983` | `15150`; `174225` |
| 71 | Unmatched line totals | `[]` | `[1000]` |
| 84 | Unmatched line totals | `[]` | `[4000]` |
| 91 | Unmatched line totals | `[]` | `[909]` |
| 92 | Tax | `2091` | `None` |
| 96 | Unmatched line totals | `[]` | `[13636]` |
