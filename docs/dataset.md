# Dataset: CORD v2 snapshot and split

ReceiptLens develops and evaluates receipt extraction on **CORD v2**. This page pins the exact dataset version, records how it is split into `dev` and `test`, and states how the test split stays sealed. The decision to fetch the data with a checksummed script instead of committing it to the repository is recorded in [ADR-0005](adr/0005-dataset-fetch-instead-of-repo-snapshot.md).

**Status (M1):** the version, split and checksums are fixed here. Nothing has been downloaded into the repository. The fetch script that verifies these checksums is planned (task 1.5 in [tasks.md](../openspec/changes/m1-receipt-ledger-requirements/tasks.md)).

## Source and version

| Item | Value |
|------|-------|
| Dataset | CORD v2 (Consolidated Receipt Dataset) |
| Original project | https://github.com/clovaai/cord |
| Distribution used | Hugging Face dataset `naver-clova-ix/cord-v2` |
| Pinned revision | `7f0115a4b758a71d6473b8d085751692da2fef98` |
| Format | Parquet files; each row has `image` (receipt photo) and `ground_truth` (JSON string with the labels) |
| Total download size | 2,307,284,272 bytes (≈ 2.3 GB) |
| License | Creative Commons Attribution 4.0 International (CC BY 4.0) |

Always fetch by the pinned revision, never by "latest", so every team member and the CI runner use identical data.

## Attribution

CC BY 4.0 requires attribution wherever the data or results derived from it are published:

> Park, S., Shin, S., Lee, B., Lee, J., Surh, J., Seo, M., Lee, H. *CORD: A Consolidated Receipt Dataset for Post-OCR Parsing.* Workshop on Document Intelligence, NeurIPS 2019. Data: https://github.com/clovaai/cord, licensed CC BY 4.0.

## Files and checksums

SHA-256 values are the ones Hugging Face publishes for the pinned revision. The fetch script must verify every downloaded file against this table and stop on any mismatch.

| File | CORD split | Receipts | Bytes | SHA-256 |
|------|-----------|---------:|------:|---------|
| `data/train-00000-of-00004-b4aaeceff1d90ecb.parquet` | train | 800 (4 files) | 490,224,630 | `da3994eee1bf9bd3c57f0d53a72c3a6812c8696c5ba26245987949ddf73483cc` |
| `data/train-00001-of-00004-7dbbe248962764c5.parquet` | train | | 441,418,432 | `cce4def16a0d6a6c75f80be712f7494c56c318a8829b712f5c62650155c9e58e` |
| `data/train-00002-of-00004-688fe1305a55e5cc.parquet` | train | | 443,802,181 | `591e2db8fe8b1d364b054f46e8c375b7f00e72578914ba46a573b6858162cab2` |
| `data/train-00003-of-00004-2d0cd200555ed7fd.parquet` | train | | 455,555,434 | `1ffd9de8d6fbcee7630fd4cdfedff05b9b7fabc0fae4fc17557c5fe7cf178748` |
| `data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet` | validation | 100 | 242,080,800 | `0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15` |
| `data/test-00000-of-00001-9c204eb3f4e11791.parquet` | test | 100 | 234,202,795 | `51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7` |

## Split: dev and test

We keep CORD's own split and do not reshuffle it. ReceiptLens does not train a model (the VLM is used through an API), so the CORD train split is used for development rather than training.

| Project split | CORD split(s) | Receipts | Used for |
|---------------|---------------|---------:|----------|
| `dev` | train + validation | 900 | Prompt development, error analysis, calibrating draft thresholds and the arithmetic tolerance (M2) |
| `test` | test | 100 | One scored evaluation with frozen settings; sealed until then |

Within `dev`, the team may keep `validation` (100) as a held-out check for threshold calibration, so that thresholds are not tuned on the same receipts used to write prompts.

## Sealing the test split

- `test` stays sealed until **W6** and is scored **once**, with model, prompts, settings and thresholds frozen beforehand (course rule; see [verifiability.md](verifiability.md), section 6).
- The fetch script downloads only the `dev` files by default. The test file is fetched only by an explicit, separate step used for the one scored run.
- No development script, notebook or prompt experiment reads the test file. Any accidental use is recorded in the journal and reported with the results.

## Known limitations of the labels

- **Masked fields:** CORD masks the merchant name and receipt identifiers. This is why duplicate detection and the merchant field are out of scope ([ADR-0001](adr/0001-exclude-duplicate-detection-from-auto-post.md), [ADR-0002](adr/0002-merchant-not-used.md)).
- **Fields the project extracts but CORD may not label:** the receipt date and currency are required by the completeness gate, but CORD's labels focus on menu items, subtotal, tax, service, discount and total. Confirm the label schema on first download; fields CORD does not label are scored with independently human-verified fixtures, as described in [verifiability.md](verifiability.md), section 6.
- **Domain skew:** CORD receipts are mostly Indonesian food and drink purchases in IDR. This is why the default base currency is IDR, and why categorization quality on CORD is a secondary metric (see the design's risks).

## Where downloaded data goes

When the fetch script exists, it writes the files to a local `data/cord-v2/` folder at the repository root. That folder is listed in `.gitignore` and is never committed.
