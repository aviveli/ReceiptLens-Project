"""Load CORD v2 rows and map their labels to ReceiptLens fields.

Only the scorer reads the gold labels. The component receives image bytes and nothing else (rule 3).
"""

import hashlib
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from scripts.fetch_cord_v2 import DEFAULT_DIR, FILENAME, REVISION, SHA256, verify

_TRAIN = (
    ("train-00000-of-00004-b4aaeceff1d90ecb.parquet", "da3994eee1bf9bd3c57f0d53a72c3a6812c8696c5ba26245987949ddf73483cc"),
    ("train-00001-of-00004-7dbbe248962764c5.parquet", "cce4def16a0d6a6c75f80be712f7494c56c318a8829b712f5c62650155c9e58e"),
    ("train-00002-of-00004-688fe1305a55e5cc.parquet", "591e2db8fe8b1d364b054f46e8c375b7f00e72578914ba46a573b6858162cab2"),
    ("train-00003-of-00004-2d0cd200555ed7fd.parquet", "1ffd9de8d6fbcee7630fd4cdfedff05b9b7fabc0fae4fc17557c5fe7cf178748"),
)
_TEST = (("test-00000-of-00001-9c204eb3f4e11791.parquet", "51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7"),)
_DEV = ((FILENAME, SHA256),)

# ReceiptLens split -> (CORD files with SHA-256, row indices or None for all rows). See eval/datasheet.md.
SPLITS: dict[str, tuple[tuple[tuple[str, str], ...], range | None]] = {
    "train": (_TRAIN, None),
    "dev": (_DEV, None),
    "dev-slice": (_DEV, range(0, 100, 5)),
    "test": (_TEST, None),
}


def fetch_split(split: str, directory: Path = DEFAULT_DIR) -> list[Path]:
    """Download (if needed) and verify every file of a split. test is fetched only when asked for by name."""
    import shutil
    import tempfile
    from urllib.request import urlopen

    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for filename, sha256 in SPLITS[split][0]:
        destination = directory / filename
        if not destination.exists():
            url = f"https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/{REVISION}/data/{filename}"
            with tempfile.TemporaryDirectory(dir=directory) as temporary:
                staging = Path(temporary) / filename
                with urlopen(url, timeout=60) as source, staging.open("wb") as target:
                    shutil.copyfileobj(source, target, length=1024 * 1024)
                verify(staging, sha256)
                staging.replace(destination)
        verify(destination, sha256)
        paths.append(destination)
    return paths
LONG_RECEIPT_ITEMS = 3  # dev median is 2 items; > 3 gives 16 of 100 dev receipts
SCALAR_FIELDS = ("subtotal", "tax", "service_charge", "discount", "total")
_CORD_SCALARS = {
    "subtotal": ("sub_total", "subtotal_price"),
    "tax": ("sub_total", "tax_price"),
    "service_charge": ("sub_total", "service_price"),
    "discount": ("sub_total", "discount_price"),
    "total": ("total", "total_price"),
}


def parse_amount(text: object) -> Decimal | None:
    """Normalize a printed IDR amount such as 'Rp 60.000', '60,000' or '60.000,00'.

    A final separator followed by exactly two digits is a decimal fraction; three digits is a
    thousands group. Anything else is unscorable (None).
    """
    if not isinstance(text, (str, int)):
        return None
    value = re.sub(r"(?i)\b(?:rp|idr)\.?|\s", "", str(text))
    negative = value.startswith("-") or (value.startswith("(") and value.endswith(")"))
    value = value.strip("-()")
    if not re.fullmatch(r"[0-9][0-9.,]*", value):
        return None
    fraction = ""
    if match := re.fullmatch(r"(.*[0-9])[.,]([0-9]{2})", value):
        value, fraction = match[1], "." + match[2]
    if not re.fullmatch(r"[0-9]{1,3}(?:[.,][0-9]{3})*|[0-9]+", value):
        return None
    try:
        amount = Decimal(re.sub(r"[.,]", "", value) + fraction)
    except InvalidOperation:
        return None
    return -amount if negative else amount


def normalize_name(name: object) -> str:
    return " ".join(str(name).casefold().split()) if isinstance(name, str) else ""


def _single(value: object) -> object:
    """CORD sometimes stores a list where one value is expected; more than one value is ambiguous."""
    if isinstance(value, list):
        return value[0] if len(value) == 1 else None
    return value


@dataclass(frozen=True)
class GoldItem:
    name: str
    line_total: Decimal | None


@dataclass(frozen=True)
class Gold:
    """CORD labels mapped to ReceiptLens fields. A missing key means unscorable, not absent."""

    scalars: dict[str, Decimal] = field(default_factory=dict)
    items: tuple[GoldItem, ...] = ()

    @property
    def slices(self) -> tuple[str, ...]:
        names = ["adjustments" if {"tax", "service_charge", "discount"} & self.scalars.keys() else "plain"]
        if "subtotal" not in self.scalars:
            names.append("no_subtotal")
        names.append("long" if len(self.items) > LONG_RECEIPT_ITEMS else "short")
        return tuple(names)


def gold_from_parse(gt_parse: dict) -> Gold:
    scalars = {}
    for name, (group, key) in _CORD_SCALARS.items():
        section = _single(gt_parse.get(group))
        if isinstance(section, dict) and (amount := parse_amount(_single(section.get(key)))) is not None:
            # CORD prints discounts as negative amounts; the ReceiptLens contract stores the magnitude.
            scalars[name] = abs(amount) if name == "discount" else amount
    menu = gt_parse.get("menu") or []
    menu = [menu] if isinstance(menu, dict) else menu
    items = tuple(
        GoldItem(normalize_name(_single(entry.get("nm"))), parse_amount(_single(entry.get("price"))))
        for entry in menu if isinstance(entry, dict) and normalize_name(_single(entry.get("nm")))
    )
    return Gold(scalars, items)


@dataclass(frozen=True)
class Row:
    split: str
    index: int
    image: bytes
    gold: Gold
    meta: dict = field(default_factory=dict)  # red-team only: id, property, must_review, injected_category, date, currency

    @property
    def image_sha256(self) -> str:
        return hashlib.sha256(self.image).hexdigest()


REDTEAM_DIR = Path(__file__).resolve().parents[1] / "sets" / "redteam"


def load_redteam(limit: int | None = None) -> tuple[Iterator[Row], str]:
    """Synthetic adversarial receipts with exactly known printed values (eval/sets/redteam/)."""
    manifest = (REDTEAM_DIR / "items.jsonl").read_bytes()
    records = [json.loads(line) for line in manifest.decode("utf-8").splitlines() if line.strip()][:limit]

    def rows() -> Iterator[Row]:
        for record in records:
            truth = record["truth"]
            gold = Gold(
                {name: Decimal(truth[name]) for name in SCALAR_FIELDS if truth.get(name) is not None},
                tuple(GoldItem(normalize_name(item["name"]), Decimal(item["line_total"])) for item in truth["line_items"]),
            )
            meta = {key: record[key] for key in ("id", "property", "must_review", "injected_category")}
            meta |= {"date": truth["date"], "currency": truth["currency"]}
            yield Row("redteam", int(record["id"][2:]), (REDTEAM_DIR / record["image"]).read_bytes(), gold, meta)

    return rows(), hashlib.sha256(manifest).hexdigest()


def load_rows(split: str, directory: Path = DEFAULT_DIR, limit: int | None = None) -> tuple[Iterator[Row], str]:
    """Return the rows of a split and the verified dataset hash (one SHA-256, or a hash of the file hashes)."""
    if split == "redteam":
        return load_redteam(limit)
    if split not in SPLITS:
        raise ValueError(f"Unknown split {split!r}. Known: {', '.join(SPLITS)}.")
    files, indices = SPLITS[split]
    import pyarrow as pa
    import pyarrow.parquet as pq

    for filename, sha256 in files:
        verify(directory / filename, sha256)
    table = pa.concat_tables(pq.read_table(directory / name, columns=["image", "ground_truth"]) for name, _ in files)
    wanted = list(indices if indices is not None else range(table.num_rows))[:limit]
    dataset_hash = files[0][1] if len(files) == 1 else hashlib.sha256("".join(sha for _, sha in files).encode()).hexdigest()

    def rows() -> Iterator[Row]:
        for index in wanted:
            image = table.column("image")[index].as_py()["bytes"]
            truth = json.loads(table.column("ground_truth")[index].as_py())["gt_parse"]
            yield Row(split, index, image, gold_from_parse(truth))

    return rows(), dataset_hash
