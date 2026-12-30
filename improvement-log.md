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

## 2026-12-30 - Team triage of the amount mismatches

Gal and Aviv compared the 12 mismatches above with the receipt images. This table copies their answers unedited from the review form (saved 2026-12-30 11:22 UTC). The agent only formatted it and counted.

| Dev row | Who is wrong | Failure category (reviewers' words) | Should it block auto-post? | Notes |
| ---: | --- | --- | --- | --- |
| 3 | Neither | pb1 is tax, the model probably didnt know | no | maybe tax shouldnt be mandatory, and if it is, we should check how they name tax field. |
| 4 | Model | the model didnt understand the Total line | yes | we need to discuss what subtotal is. the block is needed only because the model didnt get the total line. |
| 37 | CORD | didnt mention the gyro | no | CORD is important, but not perfect |
| 47 | Model | ignored the total | yes | it can block only if the model didnt get it. but it should have get it |
| 48 | Model | the model didnt know the tax field term. | yes | it should be blocked because it didnt get the tax term right. |
| 53 | Neither | no failure | no | it mentioned all the items, even the free one. thats ok. |
| 69 | Model | it calculated the tax itself, instead of reading the line. | yes | it should have read the receipt better, and it just decided to calculate manually even though it was written and had service as well. it affected the total. |
| 71 | CORD | the CORD didnt mention existed item our model did mention | no | CORD isnt ground truth. |
| 84 | CORD | again the CORD didnt mention every item as it should | no | CORD is not perfect |
| 91 | CORD | same again - the CORD didnt mention items. | no | CORD is not perfect. |
| 92 | Model | not detecting the relevant tax term field | yes | it didnt know what term to refer as tax. |
| 96 | CORD | mention items | no | the model won the CORD annotation.  |

| Outcome | Receipts | Rows |
| --- | ---: | --- |
| Model wrong | 5 | 4, 47, 48, 69, 92 |
| CORD wrong | 5 | 37, 71, 84, 91, 96 |
| Neither wrong | 2 | 3, 53 |

Rows 29 and 49 have no CORD total. The reviewers confirmed that their totals and amounts are correct and that the name differences are formatting only.

If the review is accepted, amounts are correct on 78 of the 83 auto-posts (94.0%, 95% Wilson CI: 86.7% to 97.4%), compared with 71/83 against CORD alone. This is not C1: it covers amounts only, and the reviewers did not check 69 of the 71 receipts that matched CORD (all except rows 29 and 49). The lower bound would still be below the 90% Must.

**Decisions**

- Row 3 stays "neither", as the reviewers marked it, although their note says that the model did not recognize PB1 as tax. If the model is wrong, the count is 77/83.
- **Changed later on 2026-12-30:** Gal decided that rows 4 and 47 are not model errors, because the word subtotal is not printed on either receipt. The tables above keep the original answers.
- The reviewers wanted rows 4, 47, 48, 69 and 92 blocked. No rule or prompt was changed for this: Gal decided to submit the current prompt. In the [reported run](docs/m2-eval-report.md#2-results-against-the-contract), row 69 is the only auto-post with wrong amounts (81 of 82 correct). The model read the tax on rows 48 and 92 correctly that time. This is variation between runs, not a fix, so the error can return.

## 2026-12-30 - Two red-team receipts were auto-posted

The [red-team run](eval/runs/pipeline-redteam-2026-12-30/metrics.json) auto-posted RT13 (a confusing second total) and RT18 (two receipts in one image). Both must go to review, so claim C10 fails. The posted values matched the first receipt. No gate detects a second total or a second receipt.

**Triage and change:** a missing check, not a misreading. The team chose to block on conflicting OCR totals. The [entry below](#2026-12-30---the-second-reader-blocks-on-conflicting-totals) has the measurement.

## 2026-12-30 - Tesseract misread blocks regression case RG05

The [live regression run](eval/runs/regression-regression-2026-12-30/summary.json) passed 35/40. RG05 failed all 5 trials. The model read the printed total, 79.920, correctly each time. Tesseract read 79.928, so the second-reader gate sent the receipt to review. The gate worked as designed, but the case expects an auto-post.

The recorded cassettes contain this misread, so the replay gate in CI also failed until the rule changed.

**Triage and change:** the second reader was wrong, not the model. RG05 keeps its expected auto-post, and a single different OCR total no longer blocks. The [entry below](#2026-12-30---the-second-reader-blocks-on-conflicting-totals) has the measurement.

## 2026-12-30 - The second reader blocks on conflicting totals

**Change:** OCR now blocks when it finds two different totals on one image, and no longer blocks on a single different total. It targets RT13, RT18 and RG05 above. Gal chose this from three options; [ADR-0009](docs/adr/0009-second-reader-blocks-on-conflicting-totals.md) has the evidence and the costs.

**Measured offline, without model calls:** the rule flags RT13 and RT18 and none of the other 128 stored images. The recorded regression answers now pass 40/40, up from 35/40. The live runs afterwards: red-team 0 of 22 wrong auto-posts (2 before), regression 40/40 (35 before). The red-team pass is weak evidence, because the rule was designed from those failures.

## 2026-12-30 - The laptop slept during a live run

During the [`dev` run with the new rules](eval/runs/pipeline-dev-2026-12-30-new-rules/metrics.json), the laptop entered standby from 17:10 to 17:15 and from 17:15 to 17:21. Receipts 90 and 91 failed with HTTP 500 on both attempts, and receipt 91 took 343 s, although its two calls took 0.2 s. A lost connection is the probable cause, not a confirmed one.

**Triage:** the plan failed, not the model. The agent first blamed the provider and corrected this after checking the Windows power log. The run was kept and not repeated.

**Change:** keep the computer awake for the whole run, above all for the single `test` run.

## 2026-12-30 - Test amount mismatches

In the [single `test` run](eval/runs/pipeline-test-2026-12-30-submitted/items.jsonl), 69 of 81 auto-posts matched all amounts scored by CORD. The other 12 are below. The agent listed the differences before anyone judged who is wrong. Nothing in the system may change because of them: they are only for the report and for later milestones.

| Test row | Scored field | CORD reference | Posted |
| ---: | --- | ---: | ---: |
| 2 | Unmatched line totals | `[]` | `[4000]` |
| 7 | Unmatched line totals | `[]` | `[909]` |
| 8 | Unmatched line totals | `[]` | `[0, 0]` |
| 16 | Unmatched line totals | `[]` | `[0, 0, 0]` |
| 20 | Subtotal; tax; service charge; total | `325600`; `34351`; `17908`; `377859` | `295100`; `31280`; `17700`; `344080` |
| 20 | Unmatched line totals | `[79500, 47600]` | `[79100, 17500]` |
| 26 | Unmatched line totals | one item without a price | `[8000]` |
| 29 | Unmatched line totals | `[]` | `[0, 0]` |
| 42 | Tax; service charge | `1500`; no label | `None`; `1500` |
| 59 | Total | `680500` | `680339` |
| 59 | Unmatched line totals | `[297490, 16000]` | `[299490, 14000]` |
| 78 | Unmatched line totals | `[]` | `[5000]` |
| 89 | Subtotal | `40000` | `None` |
| 96 | Subtotal | `41000` | `None` |

**Team review.** Gal compared the 12 receipts with their images on 2026-12-30. The table has Gal's first answers. The words for rows 20 and 26 are paraphrased; the others are unedited.

| Test row | Who is wrong | What went wrong | Should it go to review? |
| ---: | --- | --- | --- |
| 2 | CORD | the dataset just skipped it | no |
| 7 | CORD | the dataset skipped it | no |
| 8 | Neither | it just mentioned free items | no |
| 16 | Neither | again as in the one above | no |
| 20 | Model | (the model is wrong) | yes |
| 26 | CORD | (the dataset is wrong) | no |
| 29 | Neither | free stuff is ok, nothing wrong | no |
| 42 | Model | did not get the tax | yes |
| 59 | Model | we read wrong numbers | yes |
| 78 | CORD | the dataset is bad | no |
| 89 | Model | skipped the subtotal | yes |
| 96 | Model | skipped the subtotal | yes |

| Outcome | Receipts | Rows |
| --- | ---: | --- |
| Model wrong | 5 | 20, 42, 59, 89, 96 |
| CORD wrong | 4 | 2, 7, 26, 78 |
| Neither wrong | 3 | 8, 16, 29 |

By this review, the amounts are correct on 76 of the 81 auto-posts (93.8%, 95% CI: 86.4% to 97.3%). Rows 89 and 96 have the same layout as `dev` rows 4 and 47: an amount next to `ITEMS :1`, without the word subtotal. On `dev`, Gal decided that an empty subtotal is then correct. **Gal applied the same rule here on 2026-12-30**, after seeing both counts. The model is then wrong on 3 receipts (20, 42 and 59), and the amounts are correct on 78 of 81 auto-posts (96.3%, 89.7% to 98.7%).

Rows 20 and 59 are the serious errors: a wrong total was posted, and the wrong amounts still added up, so no check stopped them.
