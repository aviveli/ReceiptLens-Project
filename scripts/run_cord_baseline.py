"""Audit the CORD v2 dev labels and score Donut on a fixed dev slice."""

import argparse
import json
import platform
import sys
from collections import Counter
from importlib.metadata import version
from io import BytesIO
from pathlib import Path

from .fetch_cord_v2 import DEFAULT_DIR, FILENAME, REVISION, SHA256, verify

MODEL = "naver-clova-ix/donut-base-finetuned-cord-v2"
MODEL_REVISION = "8003d433113256b4ce3a0f5bf604b29ff78a7451"
MODEL_SHA256 = "31b78e3d3891072de8e2bf3553b71782242a1f3b589b914ec2b03feff7b14c54"
PROMPT = "<s_cord-v2>"
DEV_COUNT = 100
SLICE = range(0, DEV_COUNT, 5)


def normalize(value):
    if not value:
        return []
    if isinstance(value, dict):
        ordered = sorted(value, key=lambda key: (len(key), key))
        return {key: child for key in ordered if (child := normalize(value[key]))}
    if isinstance(value, list):
        if all(isinstance(child, dict) for child in value):
            return [item for child in value if (item := normalize(child))]
        return [str(child).strip() for child in value if type(child) in (str, int, float) and str(child).strip()]
    return [str(value).strip()]


def fields(value, path=""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from fields(child, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for child in value:
            yield from fields(child, path)
    else:
        yield path, value


def score(prediction, truth):
    predicted = Counter(fields(normalize(prediction)))
    expected = Counter(fields(normalize(truth)))
    tp = sum((predicted & expected).values())
    return {"tp": tp, "fp": predicted.total() - tp, "fn": expected.total() - tp}


def tree_accuracy(prediction, truth):
    from zss import Node, distance

    def tree(value, name=""):
        node = Node((False, name))
        if isinstance(value, dict):
            for key, child in value.items():
                node.addkid(tree(child, key))
        elif isinstance(value, list) and all(isinstance(child, dict) for child in value):
            for child in value:
                node.addkid(tree(child, "<subtree>"))
        else:
            for text in value:
                node.addkid(Node((True, text)))
        return node

    def change_cost(before, after):
        before_leaf, left = before.label
        after_leaf, right = after.label
        if before_leaf != after_leaf:
            return 1 + len(left if before_leaf else right)
        if not before_leaf:
            return int(left != right)
        previous = list(range(len(right) + 1))
        for i, a in enumerate(left, 1):
            current = [i]
            for j, b in enumerate(right, 1):
                current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (a != b)))
            previous = current
        return previous[-1]

    def node_cost(node):
        leaf, text = node.label
        return len(text) if leaf else 1

    expected = tree(normalize(truth))
    edits = distance(tree(normalize(prediction)), expected, Node.get_children, node_cost, node_cost, change_cost)
    size = distance(tree({}), expected, Node.get_children, node_cost, node_cost, change_cost)
    return max(0.0, 1 - edits / size) if size else float(edits == 0)


def label_counts(truths):
    counts = Counter()
    for truth in truths:
        counts.update({path for path, text in fields(normalize(truth)) if text})
    return dict(sorted(counts.items()))


def predict_images(parquet, device):
    import torch
    from huggingface_hub import hf_hub_download
    from PIL import Image
    from transformers import DonutProcessor, VisionEncoderDecoderModel

    dtype = torch.float16 if device == "cuda" else torch.float32
    checkpoint = hf_hub_download(MODEL, "pytorch_model.bin", revision=MODEL_REVISION)
    verify(Path(checkpoint), MODEL_SHA256)
    processor = DonutProcessor.from_pretrained(MODEL, revision=MODEL_REVISION, use_fast=False)
    model = VisionEncoderDecoderModel.from_pretrained(
        MODEL, revision=MODEL_REVISION, dtype=dtype, use_safetensors=False
    ).to(device).eval()
    tokenizer = processor.tokenizer
    prompt = tokenizer(PROMPT, add_special_tokens=False, return_tensors="pt").input_ids.to(device)

    offset = 0
    for batch in parquet.iter_batches(batch_size=5, columns=["image"]):
        for index in SLICE:
            if not offset <= index < offset + batch.num_rows:
                continue
            image_bytes = batch.column(0)[index - offset].as_py()["bytes"]
            with Image.open(BytesIO(image_bytes)) as image:
                pixels = processor(image.convert("RGB"), return_tensors="pt").pixel_values
            with torch.inference_mode():
                output = model.generate(
                    pixels.to(device=device, dtype=dtype),
                    decoder_input_ids=prompt,
                    max_length=model.decoder.config.max_position_embeddings,
                    pad_token_id=tokenizer.pad_token_id,
                    eos_token_id=tokenizer.eos_token_id,
                    bad_words_ids=[[tokenizer.unk_token_id]],
                    do_sample=False,
                    num_beams=1,
                    use_cache=True,
                )
            tokens = tokenizer.decode(output[0, prompt.shape[1]:])
            tokens = tokens.replace(tokenizer.eos_token, "").replace(tokenizer.pad_token, "")
            yield index, processor.token2json(tokens)
        offset += batch.num_rows


def run(path, device, audit_only):
    verify(path, SHA256)
    import pyarrow.parquet as pq

    parquet = pq.ParquetFile(path)
    truths = [
        json.loads(row)["gt_parse"]
        for row in parquet.read(columns=["ground_truth"]).column(0).to_pylist()
    ]
    if len(truths) != DEV_COUNT or not all(isinstance(truth, dict) for truth in truths):
        raise ValueError("Expected 100 dev rows with gt_parse objects")
    result = {
        "dataset_revision": REVISION,
        "dataset_sha256": SHA256,
        "upstream_split": "validation",
        "dev_receipts": len(truths),
        "receipts_with_label": label_counts(truths),
    }
    if audit_only:
        return result

    rows = []
    for index, prediction in predict_images(parquet, device):
        truth = truths[index]
        rows.append({"row": index, **score(prediction, truth), "tree_accuracy": tree_accuracy(prediction, truth)})
        print(f"Scored validation row {index}", file=sys.stderr, flush=True)
    if [row["row"] for row in rows] != list(SLICE):
        raise ValueError("Baseline did not score the full fixed slice")
    tp, fp, fn = (sum(row[key] for row in rows) for key in ("tp", "fp", "fn"))
    result["baseline"] = {
        "model": MODEL,
        "model_revision": MODEL_REVISION,
        "model_sha256": MODEL_SHA256,
        "prompt": PROMPT,
        "device": device,
        "dtype": "float16" if device == "cuda" else "float32",
        "python": platform.python_version(),
        "packages": {
            name: version(name)
            for name in (
                "torch", "torchvision", "transformers", "sentencepiece", "huggingface-hub", "pyarrow", "pillow", "zss"
            )
        },
        "tree_accuracy": sum(row["tree_accuracy"] for row in rows) / len(rows),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "micro_f1": 2 * tp / (2 * tp + fp + fn),
        "rows": rows,
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.directory / FILENAME, args.device, args.audit_only), indent=2))


if __name__ == "__main__":
    main()
