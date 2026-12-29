# Human-verified date and currency sample

CORD v2 has no date or currency labels ([datasheet §5](../../datasheet.md#5-labels-provenance-and-gaps)). This sample gives the auto-post precision claim (C1) an independent label for these two posted fields.

## How to label

1. Export the images (they stay out of git): `python -m eval.harness export-images --split dev`. They go to `data/images/`.
2. Open `data/images/dev-NNN.jpg` and fill row `NNN` in [dev.csv](dev.csv):
   - `date`: the **printed** transaction date as `YYYY-MM-DD`, or `not_present` if no date is printed. Do not guess a year or a day that is not printed. If the date is ambiguous (e.g. `03/04/19`), write it in the Notes table below and use the reading the receipt's format supports.
   - `currency`: the ISO code if a currency is **printed** (`Rp` → `IDR`), or `not_present` if none is printed. Prices without any marker are `not_present`.
3. Leave a row blank if you have not looked at it. Blank rows are unscorable, not wrong.
4. Commit with your name in the message. If two people label, use `dev-<name>.csv` each, then adjudicate into `dev.csv`.

Labeller: _TBD_ · Date: _TBD_

## Notes on hard cases

| Row | Issue | Decision |
|---|---|---|
