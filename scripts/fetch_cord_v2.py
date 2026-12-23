"""Fetch and verify the CORD v2 development snapshot."""

import argparse
import hashlib
import os
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

REVISION = "7f0115a4b758a71d6473b8d085751692da2fef98"
FILENAME = "validation-00000-of-00001-cc3c5779fe22e8ca.parquet"
SHA256 = "0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15"
URL = f"https://huggingface.co/datasets/naver-clova-ix/cord-v2/resolve/{REVISION}/data/{FILENAME}"
DEFAULT_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache") / "ReceiptLens" / "cord-v2"


def verify(path, expected):
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != expected:
        raise ValueError(f"SHA-256 mismatch for {path}: expected {expected}, got {digest}")


def fetch(directory):
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / FILENAME
    if destination.exists():
        verify(destination, SHA256)
        return destination

    with tempfile.TemporaryDirectory(dir=directory) as temporary:
        staging = Path(temporary) / FILENAME
        with urlopen(URL, timeout=60) as source, staging.open("wb") as target:
            shutil.copyfileobj(source, target, length=1024 * 1024)
        verify(staging, SHA256)
        staging.replace(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIR)
    args = parser.parse_args()
    try:
        print(f"Verified {fetch(args.directory)}")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
