"""Generate the must-pass regression cases (#20): clean synthetic receipts with an expected route.

    python -m eval.sets.regression.make_regression

They are separate from the representative `dev` sample: they pin behaviour the team never wants to lose.
"""

import json
from pathlib import Path

from eval.sets.redteam.make_redteam import Spec, render, truth

HERE = Path(__file__).resolve().parent

# (case id, spec, expected outcome, expected review reasons, why it must pass)
CASES = [
    ("RG01", Spec("RG01", "", "", items=[("NASI GORENG", 1, 35000), ("ES TEH MANIS", 2, 8000)]),
     "auto_posted", [], "Plain two-item receipt reads exactly and auto-posts"),
    ("RG02", Spec("RG02", "", "", items=[("KOPI SUSU", 1, 22000)], tax_rate=0.0),
     "auto_posted", [], "Single item with a zero tax line"),
    ("RG03", Spec("RG03", "", "", items=[("MIE AYAM", 2, 18000), ("BAKSO", 1, 20000), ("KERUPUK", 3, 2000), ("AIR MINERAL", 2, 5000)]),
     "auto_posted", [], "Four items with quantities: line arithmetic must close"),
    ("RG04", Spec("RG04", "", "", items=[("ROTI BAKAR", 1, 27500), ("TEH TARIK", 1, 12500)], date="2019-12-31"),
     "auto_posted", [], "Year-end date is read as printed"),
    ("RG05", Spec("RG05", "", "", items=[("SATE AYAM", 2, 30000), ("LONTONG", 2, 6000)], tax_rate=0.11),
     "auto_posted", [], "11% tax closes exactly"),
    ("RG06", Spec("RG06", "", "", items=[("GADO GADO", 1, 25000), ("ES JERUK", 1, 10000)], date="2019-01-15"),
     "auto_posted", [], "Early-year date"),
    ("RG07", Spec("RG07", "", "", items=[("NASI PADANG", 1, 45000)], date="2031-05-20"),
     "review", ["future_date"], "A date after upload day + 1 always goes to review"),
    ("RG08", Spec("RG08", "", "", items=[("PAKET KATERING", 1, 600000)]),
     "review", ["amount_over_threshold"], "A total above the 500,000 IDR threshold always goes to review"),
]


def main() -> None:
    (HERE / "images").mkdir(exist_ok=True)
    with (HERE / "cases.jsonl").open("w", encoding="utf-8", newline="\n") as target:
        for case_id, spec, outcome, reasons, why in CASES:
            render(spec).save(HERE / "images" / f"{case_id}.png", optimize=True)
            target.write(json.dumps({
                "id": case_id, "image": f"images/{case_id}.png", "truth": truth(spec),
                "expected_outcome": outcome, "expected_reasons": reasons, "why": why,
            }) + "\n")
    print(f"Wrote {len(CASES)} regression cases to {HERE}")


if __name__ == "__main__":
    main()
