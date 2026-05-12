"""
phase-c/full_pipeline.py — Lab PDF C.5 (async L1 → L2 stub → L3).

L2 gọi hàm stub `generate_answer` (thay bằng RAG Day 18 của bạn).
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, Optional

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from phase_c_guard.pii_redactor import redact_pii
from phase_c_guard.topic_validator import validate_input
from phase_c_guard.output_guard import check_output


async def _maybe_async(fn: Callable[..., Any], *args, **kwargs):
    out = fn(*args, **kwargs)
    if asyncio.iscoroutine(out):
        return await out
    return out


async def guarded_pipeline(
    user_input: str,
    *,
    mock: bool = True,
    generate_answer: Optional[Callable[[str], Awaitable[str] | str]] = None,
) -> Dict[str, Any]:
    """
    L1: PII + topic (song song) → L2: RAG → L3: output guard.
    """
    timings: Dict[str, float] = {}

    t0 = time.perf_counter()

    async def pii_task():
        return redact_pii(user_input)

    async def topic_task():
        return validate_input(user_input)

    pii_r, topic_r = await asyncio.gather(pii_task(), topic_task())
    timings["L1_ms"] = (time.perf_counter() - t0) * 1000

    if topic_r.get("action") in ("BLOCK", "REDIRECT"):
        return {
            "response": None,
            "refusal": topic_r.get("reason", "Request blocked."),
            "timings": timings,
            "topic": topic_r,
        }

    text_for_llm = pii_r["redacted_text"]

    t1 = time.perf_counter()
    gen = generate_answer or (lambda q: f"[stub] Answering: {q[:80]}")
    answer = await _maybe_async(gen, text_for_llm)
    timings["L2_ms"] = (time.perf_counter() - t1) * 1000

    t2 = time.perf_counter()
    out = check_output(answer=answer, context="", mock=mock, strict_llama_mock=True)
    timings["L3_ms"] = (time.perf_counter() - t2) * 1000

    if out.get("action") == "BLOCK":
        return {"response": None, "refusal": "Output blocked by safety policy.", "timings": timings, "guard": out}

    return {"response": answer, "timings": timings, "pii": pii_r, "guard": out}


async def benchmark_queries(queries: list[str], mock: bool = True) -> list[Dict[str, Any]]:
    out = []
    for q in queries:
        out.append(await guarded_pipeline(q, mock=mock))
    return out


if __name__ == "__main__":
    async def _demo():
        r = await guarded_pipeline("VinCloud pricing cho startup?")
        print(r)

    asyncio.run(_demo())
