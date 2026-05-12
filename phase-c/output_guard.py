"""phase-c/output_guard.py — re-export từ `phase_c_guard.output_guard`."""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from phase_c_guard.output_guard import check_output, batch_check_output

__all__ = ["check_output", "batch_check_output"]
