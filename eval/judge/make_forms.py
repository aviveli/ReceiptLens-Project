"""Build the self-contained HTML forms for rubric drafting and human labelling (#23, #24).

    python -m eval.judge.make_forms draft  <out.html>   # 20 real outputs, everything shown, for drafting the rubric
    python -m eval.judge.make_forms round1 <out.html>   # the 30 blind receipts
    python -m eval.judge.make_forms round2 <out.html>   # the remaining 50 receipts
    python -m eval.judge.make_forms draft-labels <out.html>   # label the 20 drafting receipts, after rubric v2
    python -m eval.judge.make_forms recheck <out.html>   # decision only, second pass on 40 random receipts

The forms embed the receipt images, so never commit them (dataset images stay out of git).
Labelling forms hide the model's category and decision. The labels themselves are written by people.
"""

import base64
import html
import io
import json
import random
import sys
from pathlib import Path

from services.ai.contracts import ExpenseCategory

SEED = 20261230
RUN = Path("eval/runs/pipeline-dev-2026-12-29-usd200")
IMAGES = Path("data/images")
CATEGORIES = [c.value for c in ExpenseCategory] + ["UNCATEGORIZED"]
DECISIONS = ("auto_post", "review")
# Rows shown with CORD values in the 2026-12-29 mismatch review. Kept out of the blind round so that
# neither labeller has already studied the receipt (see improvement-log.md).
REVIEWED = frozenset({
    3, 4, 37, 47, 48, 53, 69, 71, 84, 91, 92, 96, 29, 49,
    23, 25, 30, 35, 39, 45, 51, 56, 57, 58, 59, 63, 65, 70, 75, 76, 83, 86, 89,
})


def sample() -> dict[str, list[int]]:
    rng = random.Random(SEED)
    round1 = sorted(rng.sample([r for r in range(100) if r not in REVIEWED], 30))
    draft = sorted(rng.sample([r for r in range(100) if r not in round1], 20))
    return {"round1": round1, "draft": draft, "round2": [r for r in range(100) if r not in round1 and r not in draft]}


def recheck_sample() -> list[int]:
    """40 of the 100 dev receipts, drawn without looking at the labels or at which receipts are known to be wrong."""
    return sorted(random.Random(SEED + 1).sample(range(100), 40))


def _image(row: int) -> str:
    from PIL import Image

    image = Image.open(IMAGES / f"dev-{row:03d}.png").convert("RGB")
    image.thumbnail((1800, 1800))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=85, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def _fmt(value: object) -> str:
    return "—" if value is None else html.escape(str(value))


def _extraction(post: dict | None) -> str:
    if post is None:
        return "<p><i>The model returned no valid extraction.</i></p>"
    scalars = "".join(
        f"<tr><td>{name}</td><td>{_fmt(post[name])}</td></tr>"
        for name in ("subtotal", "tax", "service_charge", "discount", "total", "date", "currency")
    )
    items = "".join(
        f"<tr><td>{_fmt(i['name'])}</td><td>{_fmt(i['quantity'])}</td><td>{_fmt(i['unit_price'])}</td><td>{_fmt(i['line_total'])}</td></tr>"
        for i in post["line_items"]
    )
    return (
        f"<table><tr><th>Field</th><th>Extracted</th></tr>{scalars}</table>"
        f"<table><tr><th>Item</th><th>Qty</th><th>Unit price</th><th>Line total</th></tr>{items}</table>"
    )


def build(mode: str, out: Path) -> None:
    records = {r["row"]: r for line in (RUN / "items.jsonl").read_text(encoding="utf-8").splitlines() if (r := json.loads(line))}
    recheck = mode == "recheck"
    rows = recheck_sample() if recheck else sample()[mode.removesuffix("-labels")]
    labelling = mode != "draft"
    cards = []
    for row in rows:
        record = records[row]
        if labelling:
            options = "".join(f'<option value="{html.escape(c)}">{html.escape(c)}</option>' for c in CATEGORIES)
            decisions = "".join(
                f'<label><input type="radio" name="decision-{row}" data-row="{row}" data-field="decision" value="{d}"> {d}</label> '
                for d in DECISIONS
            )
            category_field = "" if recheck else (
                f'<p><b>Category</b> <select data-row="{row}" data-field="category"><option value=""></option>{options}</select></p>'
            )
            side = (
                '<div class="form">' + category_field +
                f"<p><b>Decision</b> {decisions}</p>"
                f'<p><b>Notes</b><br><textarea rows="2" cols="60" data-row="{row}" data-field="notes"></textarea></p></div>'
            )
        else:
            decision = record["decision"]
            category = record.get("category") or {}
            side = (
                f"<p><b>Model category:</b> {_fmt(category.get('category'))} (source: {_fmt(category.get('source'))})<br>"
                f"<b>System decision:</b> {_fmt(decision['outcome'])}; reasons: {_fmt(', '.join(decision['reasons']) or 'none')}<br>"
                f"<b>Gates:</b> {_fmt(', '.join(f'{k}: {v}' for k, v in decision['gate_results'].items()))}</p>"
            )
        cards.append(
            f'<section id="r{row}"><h2>Dev row {row} <span class="status" id="s{row}"></span></h2><div class="grid">'
            f'<div class="zoomwrap"><img src="{_image(row)}" loading="lazy" title="Click to zoom" onclick="this.classList.toggle(\'big\')"></div>'
            f"<div>{side}<h3>Model extraction</h3>{_extraction(record['final_extraction'])}</div></div></section>"
        )

    nav = " · ".join(f'<a href="#r{r}">{r}</a>' for r in rows)
    if labelling:
        intro = (
            f"Label each receipt alone, using the committed rubric. No AI help and no discussion. "
            f"The model's category and decision are hidden on purpose. Rows: {len(rows)}."
        )
        if recheck:
            intro += (
                " <b>Question: did the model copy this receipt correctly?</b> Compare every value in the tables with the image "
                "(rubric v2, D1 to D7). If all are right, choose auto_post. If any amount is wrong, missing or in the wrong field, "
                "choose review and write which one in Notes. Do not look at your earlier labels."
            )
        header = (
            '<header><b>Labeller:</b> <input id="labeller" size="16"> &nbsp; <span id="progress"></span> &nbsp;'
            '<button id="download">Download CSV</button> <small>Answers are saved in this browser as you work.</small></header>'
        )
    else:
        intro = "Real outputs from the 2026-12-29 USD 200 dev rerun, for drafting rubric v1. These rows are not in the labelling rounds."
        header = ""
    script = "" if not labelling else f"""<script>
const KEY = "receiptlens-labels-{mode}", ROWS = {json.dumps(rows)}, NEEDED = {json.dumps(["decision"] if recheck else ["category", "decision"])};
const state = JSON.parse(localStorage.getItem(KEY) || '{{"labeller":"","rows":{{}}}}');
function refresh() {{
  let done = 0;
  ROWS.forEach(row => {{
    const r = state.rows[row] || {{}}, ok = NEEDED.every(k => r[k]), el = document.getElementById("s" + row);
    el.textContent = ok ? "✔ done" : "✘ to do"; el.className = "status " + (ok ? "done" : "todo"); done += !!ok;
  }});
  document.getElementById("progress").textContent = `${{done}}/${{ROWS.length}} done`;
}}
function save() {{ localStorage.setItem(KEY, JSON.stringify(state)); refresh(); }}
const labeller = document.getElementById("labeller");
labeller.value = state.labeller;
labeller.addEventListener("input", () => {{ state.labeller = labeller.value; save(); }});
document.querySelectorAll("[data-row]").forEach(el => {{
  const v = (state.rows[el.dataset.row] || {{}})[el.dataset.field];
  if (el.type === "radio") el.checked = v === el.value; else if (v) el.value = v;
  el.addEventListener(el.type === "radio" ? "change" : "input", () => {{
    (state.rows[el.dataset.row] ||= {{}})[el.dataset.field] = el.value; save();
  }});
}});
const csv = v => /[",\\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
document.getElementById("download").addEventListener("click", () => {{
  const name = state.labeller.trim();
  if (!name) {{ alert("Enter your name first."); return; }}
  const missing = ROWS.filter(r => !(state.rows[r] && NEEDED.every(k => state.rows[r][k])));
  if (missing.length && !confirm(`${{missing.length}} rows are not finished. Download anyway?`)) return;
  const date = new Date().toISOString().slice(0, 10);
  const lines = [`# labeller: ${{name}}, date: ${{date}}, round: {mode}`, "row,category,decision,notes"];
  ROWS.forEach(r => {{ const x = state.rows[r] || {{}}; lines.push([r, x.category || "", x.decision || "", csv(x.notes || "")].join(",")); }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\\n") + "\\n"], {{type: "text/csv"}}));
  a.download = `${{name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}}-{mode}.csv`; a.click();
}});
refresh();
</script>"""
    out.write_text(
        f"""<!doctype html><meta charset="utf-8"><title>ReceiptLens {mode}</title>
<style>body{{font-family:Segoe UI,sans-serif;margin:0 20px 80px}}.grid{{display:grid;grid-template-columns:minmax(300px,45%) 1fr;gap:24px}}
img{{width:100%;border:1px solid #ccc;cursor:zoom-in}}img.big{{width:220%;cursor:zoom-out}}.zoomwrap{{overflow:auto;max-height:92vh;position:sticky;top:50px;align-self:start}}
table{{border-collapse:collapse;margin-bottom:10px}}td,th{{border:1px solid #ccc;padding:3px 8px;text-align:left}}
section{{border-top:3px solid #444;padding-top:6px;margin-top:20px}}.form{{background:#eef4ff;padding:8px 12px;border-radius:6px}}.form label{{margin-right:12px}}
header{{position:sticky;top:0;background:#fff;border-bottom:1px solid #ccc;padding:8px 0;z-index:2}}.status.done{{color:green}}.status.todo{{color:#b00}}</style>
{header}<h1>ReceiptLens: {"blind labelling, " + mode if labelling else "rubric drafting outputs"}</h1><p>{intro} Click an image to zoom.</p><p>Rows: {nav}</p>{"".join(cards)}{script}""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("draft", "round1", "round2", "draft-labels", "recheck"):
        sys.exit(__doc__)
    build(sys.argv[1], Path(sys.argv[2]))
