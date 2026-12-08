#!/usr/bin/env python3
"""Inspect frozen PAPER Council research without changing weights or sending orders."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.intelligence.council_quality_review import review_paper_quality


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--directory", type=Path,
        default=Path(os.getenv("ATLAS_PAPER_QUALITY_DIR", ".runtime/research/paper-quality")),
        help="Private experiment directory. NEVER pass a broker credential file.",
    )
    args = parser.parse_args()
    report = review_paper_quality(args.directory)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return 2 if report["status"] == "INVALID_EVIDENCE" else (
        1 if report["status"] in {"UNAVAILABLE", "STALE_EVIDENCE"} else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())
