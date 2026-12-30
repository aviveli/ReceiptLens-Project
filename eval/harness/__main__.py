"""ReceiptLens evaluation harness.

    python -m eval.harness run --system pipeline --split dev-slice
    python -m eval.harness run --system baseline --split dev
    python -m eval.harness compare eval/runs/<A> eval/runs/<B> --metric total_correct
    python -m eval.harness fetch --split train
    python -m eval.harness top-items --split train --n 150 > eval/config/item-category-map.csv
"""

import argparse
import hashlib
import json
import sys
from datetime import date, datetime
from pathlib import Path
from collections.abc import Mapping
from typing import Any

from eval.harness.cord import SPLITS, Row, fetch_split, load_rows
from eval.harness.run import (
    PromptRecorder,
    RunConfig,
    baseline_record,
    environment,
    new_run_dir,
    pipeline_record,
    progress,
    write_run,
)
from eval.harness.scoring import DateCurrencyLabel, load_date_currency
from eval.harness.stats import paired_bootstrap_diff
from scripts.fetch_cord_v2 import DEFAULT_DIR
from services.ai.contracts import ExpenseCategory
from services.ai.gates import PostingSettings

EVAL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_MAP = EVAL_DIR / "config" / "item-category-map.csv"
# Keep the upload time fixed for comparable evaluation records.
DEFAULT_UPLOAD_TIME = "2026-12-30T12:00:00+07:00"


class _MemorySpans:
    def __init__(self) -> None:
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

        self._exporter = InMemorySpanExporter()
        provider = TracerProvider()
        provider.add_span_processor(SimpleSpanProcessor(self._exporter))
        trace.set_tracer_provider(provider)
        self.returned_models: set[str] = set()

    def drain(self) -> list[Mapping[str, Any]]:
        spans: list[Mapping[str, Any]] = [dict(span.attributes or {}) for span in self._exporter.get_finished_spans()]
        self._exporter.clear()
        self.returned_models.update(str(s["gen_ai.response.model"]) for s in spans if "gen_ai.response.model" in s)
        return spans


def load_item_map(path: Path) -> dict[str, ExpenseCategory]:
    """Item Category Map from CSV (columns name,category; blank category = not mapped) or JSON {name: category}.

    Keys are normalized with the same function the categorizer uses, so a CSV row matches at runtime.
    """
    from services.ai.categorization import normalize_item_name

    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        pairs = list(json.loads(text).items())
    else:
        import csv

        pairs = [(line["name"], line["category"]) for line in csv.DictReader(text.splitlines()) if line["category"].strip()]
    return {normalize_item_name(name): ExpenseCategory(category.strip()) for name, category in pairs}


def _fetch(args: argparse.Namespace) -> int:
    if args.split == "test" and not args.confirm_test:
        sys.exit("Refusing to fetch test without --confirm-test.")
    for path in fetch_split(args.split, args.data_dir):
        print(f"Verified {path}")
    return 0


def _top_items(args: argparse.Namespace) -> int:
    """Print the most frequent item names of a split as a CSV for the team to categorize by hand."""
    import csv
    from collections import Counter

    from services.ai.categorization import normalize_item_name

    if args.split not in ("train",):
        sys.exit("Seed the Item Category Map from train only, so dev and test stay unseen.")
    rows, _ = load_rows(args.split, args.data_dir)
    counts = Counter(normalize_item_name(item.name) for row in rows for item in row.gold.items)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["name", "count", "category"])
    for name, count in counts.most_common(args.n):
        if name:
            writer.writerow([name, count, ""])
    return 0


def _export_images(args: argparse.Namespace) -> int:
    """Write the images of a split to a local folder for human labelling (never commit them)."""
    if args.split == "test":
        sys.exit("test images stay sealed.")
    args.out.mkdir(parents=True, exist_ok=True)
    rows, _ = load_rows(args.split, args.data_dir)
    for row in rows:
        suffix = ".png" if row.image.startswith(b"\x89PNG") else ".jpg"
        (args.out / f"{args.split}-{row.index:03d}{suffix}").write_bytes(row.image)
    print(f"Wrote images to {args.out}")
    return 0


def _date_currency(row: Row, labels: dict[int, DateCurrencyLabel]) -> DateCurrencyLabel | None:
    if row.meta:  # red-team items carry their printed date and currency
        return DateCurrencyLabel(date.fromisoformat(row.meta["date"]), row.meta["currency"])
    return labels.get(row.index)


def _regression(args: argparse.Namespace) -> int:
    """Run the must-pass cases; exit 1 only on fail (inconclusive is reported, never retried)."""
    import os

    from eval.harness import regression as rg

    cases = rg.load_cases()
    upload_time = datetime.fromisoformat(DEFAULT_UPLOAD_TIME)
    results: dict[str, list[dict[str, Any]]] = {}
    path: Path | None = None
    if args.mode == "replay":
        for case in cases:
            cassette = rg.CASSETTE_DIR / f"{case.id}.json"
            if not cassette.exists():
                continue
            results[case.id] = []
            for data in json.loads(cassette.read_text(encoding="utf-8")):
                tape = rg.Tape(data)
                try:
                    trial = rg.run_trial(case, rg.ReplayExtractor(tape), rg.ReplayReader(tape), rg.ReplayClassifier(tape), upload_time)
                except (LookupError, AssertionError) as error:
                    trial = {"outcome": "error", "reasons": [], "problems": [str(error)]}
                results[case.id].append(trial)
    else:
        env = environment()
        if env["git_dirty"] and not args.allow_dirty:
            sys.exit("Commit first, so the live regression run names its program version.")
        from services.ai.ocr import TesseractReader
        from services.ai.vlm import DEFAULT_MODEL, LiteLLMCategoryClassifier, LiteLLMReceiptExtractor

        model = args.model or DEFAULT_MODEL
        extractor, classifier, reader = LiteLLMReceiptExtractor(model), LiteLLMCategoryClassifier(model), TesseractReader()
        tapes: dict[str, list[dict[str, Any]]] = {}
        for case in cases:
            results[case.id], tapes[case.id] = [], []
            for _ in range(args.n):
                tape = rg.Tape()
                results[case.id].append(rg.run_trial(
                    case, rg.RecordingExtractor(extractor, tape), rg.RecordingReader(reader, tape),
                    rg.RecordingClassifier(classifier, tape), upload_time,
                ))
                tapes[case.id].append(tape.data)
                progress(f"{case.id}: {results[case.id][-1]['problems'] or 'pass'}")
        if args.record:
            rg.CASSETTE_DIR.mkdir(exist_ok=True)
            for case_id, data in tapes.items():
                (rg.CASSETTE_DIR / f"{case_id}.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
        config = RunConfig(system="regression", split="regression", dataset_sha256="", upload_time=DEFAULT_UPLOAD_TIME, model=model)
        path = new_run_dir(config)
        (path / "results.json").write_text(json.dumps({"env": env, "n": args.n, "results": results}, indent=2), encoding="utf-8")
    summary = rg.gate(results, mode=args.mode)
    report = rg.markdown(summary, results)
    print(report)
    if step_summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(step_summary, "a", encoding="utf-8") as target:
            target.write(report)
    if path is not None:
        (path / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    if summary["verdict"] == "inconclusive":
        print("::warning::Regression gate inconclusive (no cassettes or too few trials). Not retried.")
    return 1 if summary["verdict"] == "fail" else 0


def _kappa(args: argparse.Namespace) -> int:
    from eval.harness.agreement import compare, read_labels

    result = compare(read_labels(args.file_a, args.column), read_labels(args.file_b, args.column), args.first)
    print(json.dumps({"column": args.column, "file_a": str(args.file_a), "file_b": str(args.file_b), **result}, indent=2))
    return 0


def _run(args: argparse.Namespace) -> int:
    if args.split == "test" and not args.confirm_test:
        sys.exit("Refusing to score test without --confirm-test. Test is scored once, after the prediction entry.")
    env = environment()
    if env["git_dirty"] and not args.allow_dirty:
        sys.exit("services/ or eval/harness has uncommitted changes. Commit first, so the run names its program version.")
    rows, dataset_sha = load_rows(args.split, args.data_dir, args.limit)
    labels = load_date_currency(EVAL_DIR / "sets" / "date-currency" / f"{args.split}.csv")
    config = RunConfig(
        system=args.system, split=args.split, dataset_sha256=dataset_sha, upload_time=args.upload_time,
        label=args.label, max_retries=args.max_retries,
    )
    upload_time = datetime.fromisoformat(args.upload_time)

    from services.ai.ocr import TesseractReader

    baseline = TesseractReader()
    records = []
    spans = None
    if args.system == "pipeline":
        from litellm import completion

        from services.ai.vlm import DEFAULT_MODEL, LiteLLMCategoryClassifier, LiteLLMReceiptExtractor

        spans = _MemorySpans()
        prompts = PromptRecorder(completion)
        model = args.model or DEFAULT_MODEL
        category_model = args.category_model or model
        config.model, config.category_model = model, category_model
        map_text = args.map.read_text(encoding="utf-8") if args.map.exists() else ""
        config.item_category_map = str(args.map.relative_to(EVAL_DIR.parent)) if args.map.is_relative_to(EVAL_DIR.parent) else str(args.map)
        config.item_category_map_sha256 = hashlib.sha256(map_text.encode()).hexdigest()
        item_map = load_item_map(args.map)
        demos = []
        if args.program is not None:
            from eval.harness.optimize import load_demos

            demos = load_demos(args.program, load_rows("train", args.data_dir)[0])
            config.program = args.program.as_posix()
            config.program_sha256 = hashlib.sha256(args.program.read_bytes()).hexdigest()
        extractor = LiteLLMReceiptExtractor(model, demos=demos, complete=prompts)
        classifier = LiteLLMCategoryClassifier(category_model, complete=prompts)
        settings = PostingSettings()
        config.posting = {
            "amount_threshold_usd": settings.amount_threshold_usd,
            "currency_units_per_usd": dict(settings.currency_units_per_usd),
            "skip_amount_cap_if_currency_unknown": True,
        }
        for row in rows:
            records.append(pipeline_record(
                row, extractor=extractor, baseline=baseline, classifier=classifier, item_category_map=item_map,
                settings=settings, upload_time=upload_time, config=config, spans=spans, prompts=prompts,
                date_currency=_date_currency(row, labels),
            ))
            progress(f"row {row.index}: {records[-1]['decision']['outcome']} total_correct={records[-1]['score']['total_correct']}")
    else:
        for row in rows:
            records.append(baseline_record(row, baseline=baseline, date_currency=_date_currency(row, labels)))
            progress(f"row {row.index}: total_correct={records[-1]['score']['total_correct']}")

    path = new_run_dir(config)
    metrics = write_run(path, config, records, spans.returned_models if spans else set(), env)
    print(json.dumps({"run": str(path), "total_exact_match": metrics["total_exact_match"]}, indent=2))
    return 0


def spans_cost(spans: list[Mapping[str, Any]]) -> float:
    """Billed cost of the calls, including answers that failed validation. Exits if a call that used tokens has no price."""
    if any("receiptlens.model.cost_usd" not in span and "gen_ai.usage.output_tokens" in span for span in spans):
        sys.exit("The provider cost is unknown, so the spending cap cannot be enforced. Stopped.")
    return sum(float(span.get("receiptlens.model.cost_usd", 0.0)) for span in spans)


def _optimize(args: argparse.Namespace) -> int:
    env = environment()
    if env["git_dirty"] and not args.allow_dirty:
        sys.exit("Commit first, so the compiled program names its source version.")
    if args.out.exists():
        sys.exit(f"{args.out} already exists. Choose another name, so the earlier program is kept.")
    from eval.harness.optimize import optimize
    from services.ai.vlm import DEFAULT_MODEL, LiteLLMReceiptExtractor

    rows, dataset_sha = load_rows("train", args.data_dir)
    model = args.model or DEFAULT_MODEL
    spans = _MemorySpans()

    program = optimize(
        rows, LiteLLMReceiptExtractor(model), lambda: spans_cost(spans.drain()), max_demos=args.max_demos, candidates=args.candidates,
        seed=args.seed, max_cost_usd=args.max_cost,
    )
    if not program["demos"]:
        sys.exit(f"No demo passed the metric (cost USD {program['optimization_cost_usd']:.4f}). Nothing was written.")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps({"model": model, "dataset_sha256": dataset_sha, "environment": env, **program}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"program": str(args.out), "demo_rows": [demo["row"] for demo in program["demos"]],
                      "cost_usd": program["optimization_cost_usd"]}, indent=2))
    return 0


def _load_items(run: Path) -> dict[int, dict[str, Any]]:
    with (run / "items.jsonl").open(encoding="utf-8") as source:
        return {record["row"]: record for record in map(json.loads, source)}


def _compare(args: argparse.Namespace) -> int:
    a, b = _load_items(args.run_a), _load_items(args.run_b)
    rows = sorted(row for row in a.keys() & b.keys() if a[row]["score"].get(args.metric) is not None and b[row]["score"].get(args.metric) is not None)
    first = [float(a[row]["score"][args.metric]) for row in rows]
    second = [float(b[row]["score"][args.metric]) for row in rows]
    only_b = sum(1 for x, y in zip(first, second) if y > x)
    only_a = sum(1 for x, y in zip(first, second) if x > y)
    result = {
        "metric": args.metric, "paired_items": len(rows),
        "mean_a": sum(first) / len(rows) if rows else None, "mean_b": sum(second) / len(rows) if rows else None,
        "diff_b_minus_a_ci95": paired_bootstrap_diff(first, second) if rows else None,
        "b_right_a_wrong": only_b, "a_right_b_wrong": only_a,
    }
    print(json.dumps(result, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m eval.harness", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="run a system on a split and write eval/runs/<name>/")
    run.add_argument("--system", choices=["pipeline", "baseline"], required=True)
    run.add_argument("--split", choices=[*SPLITS, "redteam"], required=True)
    run.add_argument("--limit", type=int)
    run.add_argument("--model", help="extraction model ID (default: services.ai.vlm.DEFAULT_MODEL)")
    run.add_argument("--category-model", help="category model ID (default: the extraction model)")
    run.add_argument("--map", type=Path, default=DEFAULT_MAP, help="Item Category Map, CSV (name,category) or JSON")
    run.add_argument("--max-retries", type=int, default=0, help="arithmetic retries; 0 since ADR-0012")
    run.add_argument("--upload-time", default=DEFAULT_UPLOAD_TIME)
    run.add_argument("--data-dir", type=Path, default=DEFAULT_DIR)
    run.add_argument("--program", type=Path, help="compiled program from `optimize` (default: uncompiled)")
    run.add_argument("--label", help="suffix for the run folder, e.g. uncompiled")
    run.add_argument("--allow-dirty", action="store_true", help="allow uncommitted changes (never for reported runs)")
    run.add_argument("--confirm-test", action="store_true")
    run.set_defaults(handler=_run)

    optimize = commands.add_parser("optimize", help="compile the extraction prompt on train with BootstrapFewShot (live, costs money)")
    optimize.add_argument("--out", type=Path, required=True)
    optimize.add_argument("--max-demos", type=int, default=2)
    optimize.add_argument("--candidates", type=int, default=40, help="train receipts to try at most")
    optimize.add_argument("--seed", type=int, default=0)
    optimize.add_argument("--max-cost", type=float, default=0.5, help="stop calling the model after this many USD")
    optimize.add_argument("--model")
    optimize.add_argument("--data-dir", type=Path, default=DEFAULT_DIR)
    optimize.add_argument("--allow-dirty", action="store_true", help="allow uncommitted changes (never for reported runs)")
    optimize.set_defaults(handler=_optimize)

    compare = commands.add_parser("compare", help="paired comparison of two runs on the same rows")
    compare.add_argument("run_a", type=Path)
    compare.add_argument("run_b", type=Path)
    compare.add_argument("--metric", default="total_correct")
    compare.set_defaults(handler=_compare)

    fetch = commands.add_parser("fetch", help="download and verify a CORD split")
    fetch.add_argument("--split", choices=list(SPLITS), required=True)
    fetch.add_argument("--data-dir", type=Path, default=DEFAULT_DIR)
    fetch.add_argument("--confirm-test", action="store_true")
    fetch.set_defaults(handler=_fetch)

    top = commands.add_parser("top-items", help="most frequent item names in train, as a CSV to categorize")
    top.add_argument("--split", default="train")
    top.add_argument("--n", type=int, default=150)
    top.add_argument("--data-dir", type=Path, default=DEFAULT_DIR)
    top.set_defaults(handler=_top_items)

    export = commands.add_parser("export-images", help="write split images to a git-ignored folder for labelling")
    export.add_argument("--split", choices=["train", "dev", "dev-slice"], required=True)
    export.add_argument("--out", type=Path, default=Path("data/images"))
    export.add_argument("--data-dir", type=Path, default=DEFAULT_DIR)
    export.set_defaults(handler=_export_images)

    regression = commands.add_parser("regression", help="must-pass regression gate (live, or replayed from cassettes)")
    regression.add_argument("--mode", choices=["live", "replay"], default="replay")
    regression.add_argument("--n", type=int, default=5, help="live trials per case")
    regression.add_argument("--record", action="store_true", help="save live answers as replay cassettes")
    regression.add_argument("--model")
    regression.add_argument("--allow-dirty", action="store_true")
    regression.set_defaults(handler=_regression)

    kappa = commands.add_parser("kappa", help="Cohen's kappa between two labellers' CSV files")
    kappa.add_argument("file_a", type=Path)
    kappa.add_argument("file_b", type=Path)
    kappa.add_argument("--column", default="category")
    kappa.add_argument("--first", type=int, help="compare only the first N shared rows (e.g. 30 for the blind round)")
    kappa.set_defaults(handler=_kappa)

    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
