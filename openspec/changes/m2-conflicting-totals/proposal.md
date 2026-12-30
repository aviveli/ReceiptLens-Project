# Proposal

## Why

The red-team run auto-posted a receipt with a second, confusing total (RT13) and an image with two receipts (RT18). In both, the OCR reader saw two different totals, but reported "not found", so nothing blocked the receipt. In regression case RG05 the opposite happened: OCR misread one digit and blocked a correct extraction. See [ADR-0009](../../../docs/adr/0009-second-reader-blocks-on-conflicting-totals.md).

## What Changes

- The second-reader gate fails if OCR finds two or more different totals on the image.
- A single OCR total that differs from the VLM total no longer blocks. The value is still stored, and the gate is not applicable.
- Unchanged: two different detected currencies still fail the gate, and missing values still do not block.

## Impact

- Specs: auto-post-decision, "Second-reader agreement gate"; receipt-extraction, "Independent second reader".
- Code: `services/ai/ocr.py`, `services/ai/extraction.py`, `services/ai/gates.py`.
- Archive order: archive `m1-receipt-ledger-requirements` first, because this change modifies its requirements.
