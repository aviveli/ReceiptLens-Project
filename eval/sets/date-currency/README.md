# Human-verified date and currency sample

CORD v2 has no date or currency labels ([datasheet §5](../../datasheet.md#5-labels-provenance-and-gaps)). This sample gives the auto-post precision claim (C1) an independent label for these two posted fields.

## How to label

1. Export the images (they stay out of git): `python -m eval.harness export-images --split dev`. They go to `data/images/`.
2. Open the matching receipt in `data/images/` (for example, `dev-000.png` for row `0`; the export uses `.png` or `.jpg`). Compare it with the [draft labels](dev-copilot.csv) and enter the values you verify, with any corrections, in [dev.csv](dev.csv):
   - `date`: the **printed** transaction date as `YYYY-MM-DD`, or `not_present` if no date is printed. Do not guess a year or a day that is not printed. If the date is ambiguous (e.g. `03/04/19`), write it in the Notes table below and use the reading the receipt's format supports.
   - `currency`: the ISO code if a currency is **printed** (`Rp` → `IDR`), or `not_present` if none is printed. Prices without any marker are `not_present`.
3. Leave a row blank if you have not looked at it. Blank rows are unscorable, not wrong.
4. Commit with your name in the message. If two people label, use `dev-<name>.csv` each, then adjudicate into `dev.csv`.

Labeller: _TBD_ · Date: _TBD_

[`dev-copilot.csv`](dev-copilot.csv) was prepared as an AI-assisted review copy. After review on 2026-12-29, its 100 currency values were transferred to `dev.csv`. The review copy is not a separate source of ground truth. Dates remain blank: the value or its absence was not verified. Most transaction-date text is obscured in the published images; do not infer a date or treat obscured text as proof of absence.

## Notes on hard cases

| Row | Issue | Decision |
|---|---|---|
| 25 | Date text is cut off at the bottom edge of the image. | Leave the date blank. |
| 41 | A stamp has a partial date-like mark but no readable transaction date. | Leave the date blank. |
| 29, 54–56, 76, 89, 93 | The draft left currency blank because nearby marks were unclear. | The review copy records `not_present`. |
