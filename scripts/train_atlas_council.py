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
    parser = argparse.ArgumentParser(
        description="Train an ATLAS Council challenger from settled PAPER outcomes."
    )
    parser.add_argument("--journal", default="data/atlas_council_training.jsonl")
    parser.add_argument("--history-ledger", type=Path, help="Archived private ATLAS PAPER ledger JSON")
    parser.add_argument(
        "--output",
        default="data/atlas_council_candidate_profile.json",
        help="Challenger output; must not be the active profile path",
    )
    parser.add_argument("--active-profile", default="data/atlas_council_profile.json")
    parser.add_argument("--evaluation-report", type=Path)
    parser.add_argument("--audit-log", default="data/audit_changelog.jsonl")
    parser.add_argument("--minimum-samples", type=int, default=5)
    parser.add_argument(
        "--promote",
        action="store_true",
        help="Explicitly request promotion after independent evaluation and risk gates",
    )
    args = parser.parse_args()

    candidate_path = Path(args.output)
    active_path = Path(args.active_profile)
    if candidate_path.resolve() == active_path.resolve():
        parser.error("--output must be separate from --active-profile; active profile overwrite is forbidden")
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

        current = None
        next_version = 2
        if active_path.exists():
            current = json.loads(active_path.read_text(encoding="utf-8"))
            if not isinstance(current, dict):
                raise ValueError("Active Council profile must be a JSON object")
            try:
                next_version = int(current.get("version", 1)) + 1
            except (TypeError, ValueError) as exc:
                raise ValueError("Active Council profile has an invalid version") from exc
        elif args.promote:
            raise ValueError("Active Council profile is missing; refusing first-time automatic promotion")

        trainer = AtlasCouncilTrainer(minimum_samples=args.minimum_samples)
        candidate = trainer.fit(examples, profile_version=next_version)
        saved_candidate = save_profile(candidate, candidate_path)

        result = {
            "status": "CHALLENGER_SAVED",
            "training_environment": "PAPER",
            "broker_execution_allowed": False,
            "examples": candidate["total_examples"],
            "agents": len(candidate["agents"]),
            "candidate_profile": str(saved_candidate),
            "candidate_version": candidate["version"],
            "active_profile_changed": False,
        }

        if args.promote:
            report = json.loads(args.evaluation_report.read_text(encoding="utf-8"))
            if not isinstance(report, dict):
                raise ValueError("Evaluation report must be a JSON object")
            promotion = promote_council_profile(
                current,
                candidate,
                report,
                profile_path=active_path,
                audit_path=args.audit_log,
                minimum_samples=100,
                minimum_improvement=0.02,
            )
            result["promotion"] = promotion
            result["active_profile_changed"] = promotion["status"] in {
                "PROMOTED",
                "PROMOTED_AUDIT_FINALIZATION_PENDING",
            }

    except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
        parser.error(str(exc))

    print(json.dumps(result, separators=(",", ":"), allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
