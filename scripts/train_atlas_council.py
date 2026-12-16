from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.intelligence.auto_promotion import promote_council_profile
from app.intelligence.council_training import (
    AtlasCouncilTrainer,
    CouncilTrainingJournal,
    merge_training_examples,
    save_profile,
)
from app.intelligence.paper_memory import paper_setups, read_paper_archive


def main() -> int:
    parser = argparse.ArgumentParser(description="Train an ATLAS Council challenger from settled PAPER outcomes.")
    parser.add_argument("--journal", default="data/atlas_council_training.jsonl")
    parser.add_argument("--history-ledger", type=Path, help="Archived private ATLAS PAPER ledger JSON")
    parser.add_argument("--output", default="data/atlas_council_candidate_profile.json",
                        help="Challenger output; never the active profile by default")
    parser.add_argument("--active-profile", default="data/atlas_council_profile.json")
    parser.add_argument("--evaluation-report", type=Path,
                        help="Independent out-of-sample evaluation JSON required for promotion")
    parser.add_argument("--audit-log", default="data/audit_changelog.jsonl")
    parser.add_argument("--minimum-samples", type=int, default=100)
    parser.add_argument("--promote", action="store_true",
                        help="Promote only after all independent evaluation and risk gates pass")
    args = parser.parse_args()

    if args.promote and not args.evaluation_report:
        parser.error("--promote requires --evaluation-report from an independent out-of-sample evaluator")
    try:
        journal = CouncilTrainingJournal(args.journal)
        archive = paper_setups(
            read_paper_archive(args.history_ledger), before=datetime.now(timezone.utc),
        )
        examples = merge_training_examples(journal.load(), (setup.example for setup in archive))
        if not examples:
            raise ValueError("No settled PAPER examples with Council provenance")
        trainer = AtlasCouncilTrainer(minimum_samples=args.minimum_samples)
        candidate = trainer.fit(examples)
        candidate_path = save_profile(candidate, args.output)
        result = {
            "status": "CHALLENGER_SAVED",
            "training_environment": "PAPER",
            "broker_execution_allowed": False,
            "examples": candidate["total_examples"],
            "agents": len(candidate["agents"]),
            "candidate_profile": str(candidate_path),
            "active_profile_changed": False,
        }
        if args.promote:
            report = json.loads(args.evaluation_report.read_text(encoding="utf-8"))
            active_path = Path(args.active_profile)
            if not active_path.exists():
                raise ValueError("Active Council profile is missing; refusing automatic first-time promotion")
            current = json.loads(active_path.read_text(encoding="utf-8"))
            promotion = promote_council_profile(
                current, candidate, report,
                profile_path=active_path, audit_path=args.audit_log,
                minimum_samples=100, minimum_improvement=0.02,
            )
            result.update({
                "promotion": promotion,
                "active_profile_changed": promotion["status"] == "PROMOTED",
            })
    except (OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))

    print(json.dumps(result, separators=(",", ":"), allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
