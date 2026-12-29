# Datasheet: ReceiptLens evaluation data (CORD v2)

Owner: _TBD_ · Reviewer: _TBD_ · Status: draft for the `m2-contract` tag

This datasheet names the distribution ReceiptLens is evaluated on. Background and reproduction steps are in [docs/dataset.md](../docs/dataset.md). Split and fetch decisions are in [ADR-0005](../docs/adr/0005-dataset-fetch-instead-of-repo-snapshot.md).

## 1. Motivation

- **Purpose:** measure receipt extraction quality, auto-post precision and rate, cost and latency of the ReceiptLens AI component, and compare it with the Tesseract + regex baseline.
- **Why CORD v2:** it is the only openly licensed receipt dataset with hierarchical line-item, subtotal, tax, service and total labels. These are the fields the arithmetic gate checks.
- **Not chosen for:** merchant, receipt ID, date or currency accuracy. CORD masks or does not label these fields (section 5).

## 2. Source and version

| Item | Value |
|---|---|
| Dataset | CORD v2, Park et al., NeurIPS Document Intelligence Workshop 2019 |
| Distribution | Hugging Face [`naver-clova-ix/cord-v2`](https://huggingface.co/datasets/naver-clova-ix/cord-v2) |
| Revision (version) | `7f0115a4b758a71d6473b8d085751692da2fef98` |
| License | CC BY 4.0 (attribution in [dataset.md](../docs/dataset.md#attribution)) |
| Format | Parquet; each row has `image` and `ground_truth` (JSON string, `gt_parse` holds the labels) |
| Hashes | SHA-256 per file, in the table below. Every script verifies the hash before reading. |

| File | Split | Receipts | SHA-256 |
|---|---|---:|---|
| `train-00000-of-00004-b4aaeceff1d90ecb.parquet` | train | 800 (4 files) | `da3994eee1bf9bd3c57f0d53a72c3a6812c8696c5ba26245987949ddf73483cc` |
| `train-00001-of-00004-7dbbe248962764c5.parquet` | train | | `cce4def16a0d6a6c75f80be712f7494c56c318a8829b712f5c62650155c9e58e` |
| `train-00002-of-00004-688fe1305a55e5cc.parquet` | train | | `591e2db8fe8b1d364b054f46e8c375b7f00e72578914ba46a573b6858162cab2` |
| `train-00003-of-00004-2d0cd200555ed7fd.parquet` | train | | `1ffd9de8d6fbcee7630fd4cdfedff05b9b7fabc0fae4fc17557c5fe7cf178748` |
| `validation-00000-of-00001-cc3c5779fe22e8ca.parquet` | validation | 100 | `0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15` |
| `test-00000-of-00001-9c204eb3f4e11791.parquet` | test | 100 | `51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7` |

## 3. Composition and sampling

- **Population represented:** photos and scans of printed receipts from Indonesian shops and restaurants, mostly food and drink, mostly priced in IDR.
- **Sampling by the publisher:** collected and annotated by NAVER Clova. The paper does not describe a random sample of any defined population. Treat the data as a convenience sample.
- **Time window:** collected before the 2019 publication. The exact collection dates are not published. Printed receipt dates, when visible, are the only time information.
- **Instance:** one receipt image plus its labels. No instance describes a person; merchant names and receipt identifiers are masked by the publisher.

## 4. Splits used by ReceiptLens

The upstream 800 / 100 / 100 split is kept without reshuffling ([ADR-0005](../docs/adr/0005-dataset-fetch-instead-of-repo-snapshot.md)).

| ReceiptLens split | CORD split | Receipts | Used for |
|---|---|---:|---|
| `train` | train | 800 | Prompt development, few-shot demonstrations for the optimizer, error analysis |
| `dev` | validation | 100 | Selection between programs, threshold checks, all reported `dev` numbers |
| `dev-slice` | validation rows 0, 5, …, 95 | 20 | Fast checks, model selection, CI regression slice |
| `test` | test | 100 | Scored **once** with the submitted program (rule 2). Sealed until then. |

Decided 2026-12-29: the team separated `train` and `dev` ([ADR-0005 amendment](../docs/adr/0005-dataset-fetch-instead-of-repo-snapshot.md#amendment-2026-12-29-m2-separate-train-and-dev)).

## 5. Labels: provenance and gaps

- **Provenance:** human annotators employed by the publisher drew boxes and typed field values. ReceiptLens has no information on inter-annotator agreement for CORD.
- **Label audit on `dev` (validation, 100 receipts):**

| ReceiptLens field | CORD label path | Receipts with a label |
|---|---|---:|
| Item name | `menu.nm` | 100 |
| Item quantity | `menu.cnt` | 94 |
| Item unit price | `menu.unitprice` | 31 |
| Item line amount | `menu.price` | 99 |
| Subtotal | `sub_total.subtotal_price` | 67 |
| Tax | `sub_total.tax_price` | 47 |
| Service charge | `sub_total.service_price` | 13 |
| Receipt-level discount | `sub_total.discount_price` | 6 |
| Total | `total.total_price` | 98 |
| Date, currency, merchant, receipt ID | none | 0 |

- **Missing labels:** a missing annotation is *unscorable*, not proof that the field is absent from the image ([scoring policy](../docs/dataset.md#scoring-policy-for-unlabelled-fields)).
- **Date and currency:** no CORD labels. ReceiptLens adds a separate human-verified sample ([`eval/sets/date-currency/`](sets/date-currency/README.md)): a team member inspects each image and records the printed value or `not_present`.
- **Expense category and auto-post vs. review:** no CORD labels. Two team members label them by rubric (`eval/judge/`), which gives the team-labelled dimension.
- **Train and test audits:** not run yet. They need the full fetch.

## 6. Known leakage and contamination risks

| Risk | Handling |
|---|---|
| Gold labels reaching the component | The harness passes only image bytes to the pipeline. `ground_truth` is read only by the scorer (rule 3). |
| Answer-bearing text inside the image | None known beyond what is printed on the receipt itself. |
| Model pre-training contamination | CORD has been public since 2019. A hosted VLM may have seen it, which would make scores optimistic. This cannot be ruled out, and it is reported as a threat to validity. |
| Baseline contamination | The Donut reference model was fine-tuned on CORD train. It is a reference, not the project baseline. |
| Prompt tuning on `dev` | Prompts and optimizer demonstrations come from `train` only. `dev` is used for selection. |
| Test exposure | No script reads `test` except the single scored run. |

## 7. Slices reported, and why

> **Proposed, to be confirmed by the team before the `m2-contract` tag.** The slices are computed from CORD labels only by the scorer, never shown to the component.

| Slice | Definition | Why it matters |
|---|---|---|
| `adjustments` vs `plain` | Has a tax, service or discount label, or not (48 / 52 on `dev`) | The arithmetic gate has more equations to close; the hook should matter most here |
| `no_subtotal` | No `sub_total.subtotal_price` label (33 of 100 on `dev`) | The gate replaces the subtotal by the line-total sum, a different code path |
| `long` vs `short` | More than 3 labelled items (16 of 100 on `dev`), or 3 or fewer | Longer receipts give more chances for a misread line. The first draft used > 8 items, but only 2 dev receipts qualify (median: 2 items) |

## 8. Distribution mismatch with production

Production users are expected to upload phone photos from many countries and currencies. CORD is Indonesian, IDR, mostly food and drink, often cleanly cropped. Category accuracy on CORD therefore measures mostly `Food & Dining` and `Groceries`. The amount threshold and currency gate only see IDR. These limits are reported as threats to validity in the evaluation report.
