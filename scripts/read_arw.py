#!/usr/bin/env python3
"""Phase 0 CLI wrapper. Implementation: ml-lab/raw_io/read_arw.py."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ML_LAB = ROOT / "ml-lab"
if str(ML_LAB) not in sys.path:
    sys.path.insert(0, str(ML_LAB))

from raw_io.read_arw import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
