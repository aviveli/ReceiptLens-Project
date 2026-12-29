# ADR-0005: Fetch CORD v2 with a checksummed script instead of committing it

- **Status:** Accepted
- **Date:** 2026-12-08
- **Milestone:** M1

The M1 decision below records the planned full split and fetch process. The
current baseline fetches only the validation file to an external cache; train
and test fetching remains unimplemented. See [dataset.md](../dataset.md) for
the current behavior and test-sealing rules.

## Context

The course requires the project dataset to be either snapshot into the repository or fetched with a checksummed script, together with a fixed `dev` / `test` split, with `test` sealed until W6.

CORD v2 at the pinned Hugging Face revision is about 2.3 GB, in six Parquet files of 234–490 MB each, because the receipt images are embedded in the files.

Options considered:

1. **Commit the files to the repository:** GitHub rejects files over 100 MB, so this is not possible with plain Git.
2. **Commit the files with Git LFS:** possible, but 2.3 GB exceeds the free LFS storage and bandwidth quota, and every clone (including CI) would pull the images.
3. **Pin the version and fetch it with a checksummed script:** the repository stores only the source, the pinned revision, the split definition and the SHA-256 of every file.

## Decision

We use **option 3**:

1. Use the Hugging Face distribution `naver-clova-ix/cord-v2`, pinned to revision `7f0115a4b758a71d6473b8d085751692da2fef98`.
2. Record every file's size and SHA-256 in [dataset.md](../dataset.md). The fetch script verifies each file and fails on any mismatch.
3. Keep CORD's own split: `dev` = train + validation (900 receipts), `test` = test (100 receipts).
4. The fetch script downloads `dev` only by default; `test` is fetched by a separate, explicit step for the single scored run.
5. Downloaded files go to a local, git-ignored `data/cord-v2/` folder.

## Consequences

- **Positive:** The repository stays small, and every member and the CI runner can prove they use identical data.
- **Positive:** The test split is harder to read by accident because it is not downloaded by default.
- **Negative:** The first setup needs a 2.3 GB download and network access to Hugging Face.
- **Negative:** The project depends on the pinned revision remaining available on Hugging Face.

## Revisit when

The pinned revision becomes unavailable, or CI download time becomes a problem. Then consider caching the verified files in CI or mirroring them, and record the change in a new ADR.

## Amendment (2026-12-29, M2): separate `train` and `dev`

Milestone 2 asks for three roles: develop on `train`, select on `dev`, score `test` once. Point 3 above merged CORD train and validation into one 900-receipt `dev`. The team changed the mapping:

| ReceiptLens split | CORD split | Receipts |
|---|---|---:|
| `train` | train | 800 |
| `dev` | validation | 100 |
| `test` | test | 100 |

Reason: if the optimizer took its demonstrations from the same receipts used to select and report, the `dev` numbers would be optimistic. A full `dev` run on 900 receipts would also cost about nine times more for no gain in the selection decision. The agent recommended this mapping; the team accepted it. The fetch and checksum rules above are unchanged. See [eval/datasheet.md](../../eval/datasheet.md#4-splits-used-by-receiptlens).
