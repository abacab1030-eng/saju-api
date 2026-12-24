# -*- coding: utf-8 -*-
"""사주 계산 엔진 v0.3 — 사연 0% 순수 계산 엔진 + 타이밍 궁합 모듈.

공개 API:
    from saju_engine import calculate, calculate_json, calculate_hash, InputValidationError
    from saju_engine import calculate_pair_timing, pair_timing_json, pair_timing_hash

타이밍 궁합 심볼은 처음 접근할 때 지연 import 한다(python3 -m saju_engine.pair_timing 실행 시
runpy 중복 import 경고를 피하기 위함).
"""
from .engine import (
    ENGINE_BASE_VERSION, ENGINE_VERSION, SOURCES, calculate, calculate_hash, calculate_json,
    canonical_json, receipt_sha256,
)
from .validation import ALLOWED_FIELDS, InputValidationError, normalize_input

_PAIR_TIMING_SYMBOLS = ("calculate_pair_timing", "pair_timing_json", "pair_timing_hash", "CAUTION_NOTE")


def __getattr__(name):
    if name in _PAIR_TIMING_SYMBOLS:
        from . import pair_timing
        return getattr(pair_timing, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "ENGINE_VERSION", "ENGINE_BASE_VERSION", "SOURCES", "calculate", "calculate_json", "calculate_hash",
    "canonical_json", "receipt_sha256", "InputValidationError", "ALLOWED_FIELDS", "normalize_input",
    "calculate_pair_timing", "pair_timing_json", "pair_timing_hash", "CAUTION_NOTE",
]
