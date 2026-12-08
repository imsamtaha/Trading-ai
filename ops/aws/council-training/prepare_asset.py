#!/usr/bin/env python3
"""Package the canonical Paper Council trainer plus the isolated AWS handler."""
from pathlib import Path
from shutil import copy2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ASSET = HERE / ".asset"


def prepare() -> Path:
    ASSET.mkdir(parents=True, exist_ok=True)
    files = {
        HERE / "handler.py": ASSET / "handler.py",
        ROOT / "app/intelligence/council_training.py": ASSET / "council_training.py",
    }
    for source, dest in files.items():
        if not source.is_file():
            raise FileNotFoundError(source)
        copy2(source, dest)
    return ASSET


if __name__ == "__main__":
    print(prepare())
