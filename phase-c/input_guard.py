"""
phase-c/input_guard.py — Lab PDF deliverable wrapper.

Kết hợp PII redaction + topic/injection validation (gọi code trong `phase_c_guard/`).
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from phase_c_guard.pii_redactor import redact_pii
from phase_c_guard.topic_validator import validate_input


def sanitize_input(text: str) -> dict:
    """PII redact rồi trả thêm topic/injection validation."""
    pii = redact_pii(text)
    topic = validate_input(pii["redacted_text"])
    return {"pii": pii, "topic": topic}


__all__ = ["sanitize_input", "redact_pii", "validate_input"]
