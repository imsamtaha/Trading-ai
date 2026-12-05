import argparse
from pathlib import Path
import sys

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
# Allow python scripts/verify_mt5.py from the repository root.
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env", override=False)

from app.execution.heartbeat import AtlasHeartbeat


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify the MT5 connection.")
    parser.add_argument("--status-only", action="store_true", help="Keep account details out of the startup output.")
    args = parser.parse_args()
    result = AtlasHeartbeat().heartbeat()
    print("ATLAS MT5 CONNECTION")
    print("=" * 40)
    print(f"Status: {result['status']}")
    if result["status"] == "connected":
        if not args.status_only:
            for key, value in result["account"].items():
                print(f"{key}: {value}")
        raise SystemExit(0)

    print(f"Error: {result.get('error')}")
    raise SystemExit(1)
