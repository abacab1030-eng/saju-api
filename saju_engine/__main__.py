# -*- coding: utf-8 -*-
"""CLI: python -m saju_engine '<JSON 입력>'  또는 표준입력으로 JSON을 받아 영수증 출력.

person_a/person_b 가 있는 타이밍 궁합 입력은 자동으로 pair_timing.calculate_pair_timing 으로 보낸다.
"""
import json
import sys

from .engine import calculate_json
from .pair_timing import pair_timing_json
from .validation import InputValidationError


def main():
    if len(sys.argv) > 1:
        raw = sys.argv[1]
    else:
        raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except Exception as e:
        print(json.dumps({"ok": False, "error": {"code": "INVALID_JSON", "message": str(e)}}, ensure_ascii=False))
        sys.exit(2)
    try:
        if isinstance(data, dict) and ("person_a" in data or "person_b" in data) and "birth_date" not in data:
            out = pair_timing_json(data, indent=2)
        else:
            out = calculate_json(data, indent=2)
        print(out)
    except InputValidationError as e:
        print(json.dumps(e.to_dict(), ensure_ascii=False, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
