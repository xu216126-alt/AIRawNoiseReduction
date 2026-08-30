#!/usr/bin/env python3
"""Phase 2 CLI: identity / Gaussian / optional AI on the same val patches."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ML_LAB = ROOT / "ml-lab"
if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from evaluation.compare import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
