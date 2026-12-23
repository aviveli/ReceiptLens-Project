# CORD v2 dataset and dev baseline

ReceiptLens uses [CORD v2](https://github.com/clovaai/cord) to evaluate receipt extraction. This experiment uses the official `dev` split, which Hugging Face calls `validation`.

## Snapshot

| Item | Value |
| --- | --- |
| Distribution | [naver-clova-ix/cord-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) |
| Revision | [`7f0115a4b758a71d6473b8d085751692da2fef98`](https://huggingface.co/datasets/naver-clova-ix/cord-v2/tree/7f0115a4b758a71d6473b8d085751692da2fef98/data) |
| File | `validation-00000-of-00001-cc3c5779fe22e8ca.parquet` |
| Size | 242,080,800 bytes |
| SHA-256 | `0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15` |
| License | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

Upstream defines 800 train, 100 validation, and 100 test receipts. F2 downloaded and verified all 100 validation receipts. The scripts do not fetch or read train or test. Keep test sealed until the scored evaluation described in [verifiability.md](verifiability.md).

Attribution: Park et al., *CORD: A Consolidated Receipt Dataset for Post-OCR Parsing*, NeurIPS Document Intelligence Workshop, 2019.

## Reproduce the checks and baseline

Use Python 3.12. Create the environment outside the repository if the repository is in a synced folder. The following example uses PowerShell.

```powershell
$venv = Join-Path $env:LOCALAPPDATA 'ReceiptLens\baseline-venv'
py -3.12 -m venv $venv
$py = Join-Path $venv 'Scripts\python.exe'
& $py -m pip install -r .\eval\baseline\requirements.txt
& $py -m scripts.fetch_cord_v2
& $py -m scripts.run_cord_baseline --audit-only
& $py -m scripts.run_cord_baseline
& $py -m unittest discover -s .\tests -v
```

The fetch script stores the Parquet file in `%LOCALAPPDATA%\ReceiptLens\cord-v2` on Windows, or `~/.cache/ReceiptLens/cord-v2` elsewhere. If you specify `--directory`, use the same directory for both scripts. The fetch script checks the SHA-256 before it keeps a download and when it reuses a file. The baseline also verifies the dataset checksum before it reads the file. It verifies the pinned model weights against the publisher's SHA-256 before inference.

## Label audit

The Parquet `ground_truth` column contains JSON. The audit counts each label path in `gt_parse` once per receipt. A label path is present if it has a nonempty value. These are extraction labels, not ledger or review outcomes.

| ReceiptLens field | CORD label path | Receipts with a label |
| --- | --- | ---: |
| Item name | `menu.nm` | 100 |
| Item quantity | `menu.cnt` | 94 |
| Item unit price | `menu.unitprice` | 31 |
| Item line amount | `menu.price` | 99 |
| Subtotal | `sub_total.subtotal_price` | 67 |
| Tax | `sub_total.tax_price` | 47 |
| Service charge | `sub_total.service_price` | 13 |
| Receipt-level discount | `sub_total.discount_price` | 6 |
| Total | `total.total_price` | 98 |
| Receipt date, currency, merchant, receipt ID | No dedicated field | 0 |

CORD also labels sub-items, item discounts, and some payment amounts. `menu.num` is an item identifier, not a receipt ID. Amount text can contain a currency marker, but that text is not a dedicated currency label. A missing label does not prove the field is absent from the image. Do not use these labels alone to score full auto-post precision.

### Scoring policy for unlabelled fields

- Score CORD extraction fields only where the corresponding ground-truth label exists. A missing annotation is **unscorable**, not an absent-field label; do not count a prediction on an unlabelled field as correct or incorrect.
- Date and currency have no dedicated CORD labels. Do not report CORD date or currency accuracy. Build a separately identified, human-verified sample for these fields, with the printed value or explicit `not_present` recorded after inspecting each image.
- For any auto-post precision claim, independently verify every field that would be posted for each sampled receipt. A receipt with any unknown posted field is not evidence of correctness; report the number of fully verified receipts and the coverage separately.
- Normalize printed dates to ISO `YYYY-MM-DD` and compare date decisions using the evaluation time zone `Asia/Jakarta`. Normalize amounts with the documented decimal/currency rules before exact-match scoring. Freeze the mapping, matching rules and sample before evaluating the submitted program.

## Published baseline

[Donut](https://github.com/clovaai/donut) publishes **91.3%** for its 1280-pixel CORD v2 checkpoint. Its [evaluation example](https://github.com/clovaai/donut#test) reports **91.30%** normalized tree edit distance accuracy and **84.06%** field micro-F1 on 100 test receipts. The local runner uses the [publisher's Transformers conversion](https://huggingface.co/naver-clova-ix/donut-base-finetuned-cord-v2/tree/8003d433113256b4ce3a0f5bf604b29ff78a7451) and the publisher's [scoring definitions](https://github.com/clovaai/donut/blob/master/donut/util.py).

The fixed dev slice is every fifth validation row, starting at row 0 and ending at row 95 (20 receipts, zero-based). The tree metric measures how many edits separate the predicted and labeled receipt structures. Field micro-F1 counts exact field path and value matches across the slice. The run uses no prompt tuning or ReceiptLens repair.

| Metric | Published test (100 receipts) | Local dev (20 receipts) | Difference |
| --- | ---: | ---: | ---: |
| Normalized tree edit distance accuracy | 91.30% | 90.61% | −0.69 percentage points |
| Field micro-F1 | 84.06% | 86.75% | +2.69 percentage points |

See [the run record](../eval/runs/baseline-dev-2026-12-23/metrics.json) for the model fingerprint, package versions, label counts, and per-receipt scores. The local run used CPU and float32. It reproduced the benchmark procedure on dev, not the exact published test score. The smaller, different split and runtime can affect the scores. ReceiptLens did not access its test split.

### What the baseline shows

Donut is a published receipt-reading model from NAVER Clova, the team that released CORD. It reads a receipt image and outputs structured fields, such as item names, prices, subtotal, and total, without a separate OCR step. The checkpoint used here was fine-tuned on CORD, so it is a strong extraction reference.

F2 succeeds if the published procedure is reproduced and the difference from the published score is explained. It does not require an exact match. This run confirms that the dataset download, label parsing, and scoring code work. It also gives a reference for ReceiptLens extraction quality on the same slice and with the same scorer.

This baseline does not evaluate the ReceiptLens auto-post gates. Milestone 2 must measure auto-post precision and rate, compare the gates with simpler policies, and compare extraction with Tesseract and regex on shared fields.

### Field micro-F1

Field micro-F1 combines two measures:

- **Precision:** the share of fields that Donut returned that are correct.
- **Recall:** the share of labeled fields that Donut found correctly.

| Measure | Calculation | Result |
| --- | --- | ---: |
| Precision | 203 ÷ (203 + 29) | 87.5% |
| Recall | 203 ÷ (203 + 33) | 86.0% |
| F1 | 2 × 203 ÷ (2 × 203 + 29 + 33) | 86.75% |

Each field has equal weight. For example, an item name counts the same as the total. A field is correct only if its path and value exactly match the label. For example, `Rp 39.000` does not match `39.000`.

### Per-receipt results

The benchmark gives partial credit to each receipt. It does not mark receipts as passed or failed. In this table, a receipt is fully correct only if it has no wrong, extra, or missed fields.

| Row | Correct | Wrong or extra | Missed | Field F1 | Fully correct |
| ---: | ---: | ---: | ---: | ---: | :---: |
| 0 | 12 | 0 | 0 | 100% | Yes |
| 5 | 6 | 0 | 1 | 92% | No |
| 10 | 8 | 1 | 1 | 89% | No |
| 15 | 13 | 0 | 0 | 100% | Yes |
| 20 | 11 | 0 | 0 | 100% | Yes |
| 25 | 19 | 8 | 8 | 70% | No |
| 30 | 7 | 2 | 2 | 78% | No |
| 35 | 16 | 0 | 0 | 100% | Yes |
| 40 | 6 | 5 | 8 | 48% | No |
| 45 | 16 | 0 | 0 | 100% | Yes |
| 50 | 6 | 0 | 0 | 100% | Yes |
| 55 | 8 | 2 | 1 | 84% | No |
| 60 | 2 | 3 | 3 | 40% | No |
| 65 | 13 | 0 | 0 | 100% | Yes |
| 70 | 15 | 0 | 0 | 100% | Yes |
| 75 | 18 | 0 | 3 | 92% | No |
| 80 | 4 | 2 | 2 | 67% | No |
| 85 | 8 | 0 | 0 | 100% | Yes |
| 90 | 3 | 6 | 4 | 38% | No |
| 95 | 12 | 0 | 0 | 100% | Yes |

Donut read 10 of 20 receipts (50%) fully correctly. Therefore, 86.75% field F1 does not mean that 86.75% of receipts are ready to auto-post. ReceiptLens requires every posted field on an auto-posted receipt to be correct.

The run record stores only per-receipt counts, not predictions. It therefore cannot show whether Donut read the total correctly on each receipt. Save predictions in a later run to report total exact match per receipt.
