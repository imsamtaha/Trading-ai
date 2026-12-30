"""Test bootstrap for the private API package.

The repository-wide pytest run starts at the repository root, while the
private API's importable `app` package lives under runtime/private-api.
Make that package root explicit before test modules import app.*.
"""
from __future__ import annotations

import sys
from pathlib import Path

PRIVATE_API_ROOT = str(Path(__file__).resolve().parents[1])
if PRIVATE_API_ROOT not in sys.path:
    sys.path.insert(0, PRIVATE_API_ROOT)
