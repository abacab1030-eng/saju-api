#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""공개용 익명 스모크 테스트 — 화면 데모에 들어 있는 익명 샘플 입력 2건만 사용한다.

실행: python3 -S tests_public/test_public_smoke.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload  # noqa: E402
from saju_engine.validation import InputValidationError  # noqa: E402

CASES = [
    {
        "name": "경계 샘플(1985-03-15 00:25 F Seoul)",
        "input": {"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"},
        "pillars": ["乙丑", "己卯", "壬子", "壬子"],
        "sig": "SJC-53E81A95CFB0B273",
        "climateLabel": "極寒·過濕",
        "cell": "壬卯",
        "has_boundary": True,
        "corr": -32.08,
    },
    {
        "name": "일반 샘플(1992-07-14 14:20 M Seoul)",
        "input": {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
        "pillars": ["壬申", "丁未", "辛卯", "乙未"],
        "sig": "SJC-7E65122350F7FC37",
        "climateLabel": "燥熱·過燥",
        "cell": "辛未",
        "has_boundary": False,
        "corr": -32.08,
    },
]

ALLOWED_KEYS = ["climate_label", "created_at", "engine_version", "has_boundary", "sig", "user_ox"]  # web/firestore.rules 허용 키 6개


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:160]) if (detail and not cond) else ""))

    for case in CASES:
        p = build_chart_payload(dict(case["input"]))
        v = p["view"]
        check(case["name"] + " ok=True · engine_version v0.3", p.get("ok") is True and p.get("engine_version") == "v0.3", p.get("engine_version"))
        check(case["name"] + " 원국 4주", v["pillars"] == case["pillars"], v["pillars"])
        check(case["name"] + " 기후 라벨·120조후 칸", v["climateLabel"] == case["climateLabel"] and v["cell"] == case["cell"], (v["climateLabel"], v["cell"]))
        check(case["name"] + " 영수증 시그니처 SJC-", v["sig"] == case["sig"], v["sig"])
        check(case["name"] + " 경도보정 · 경계 플래그", abs(float(v["trueSolar"]["corr"]) - case["corr"]) < 1e-9 and (("LATE_JASI_BOUNDARY" in v["flags"]) is case["has_boundary"]), (v["trueSolar"]["corr"], v["flags"]))
        check(case["name"] + " 10대운 · 세운 10개", len(v["daeuns"]) == 10 and len(v["seuns"]) == 10, (len(v["daeuns"]), len(v["seuns"])))

        # 결정론: 같은 입력 두 번 → 완전 동일
        p2 = build_chart_payload(dict(case["input"]))
        check(case["name"] + " 결정론(동일 입력 2회 동일)", json.dumps(p, sort_keys=True, ensure_ascii=False) == json.dumps(p2, sort_keys=True, ensure_ascii=False))

        # 익명 시그니처 형식 (O/X 저장 문서의 sig 필드와 같은 형식)
        check(case["name"] + " 익명 시그니처 형식 SJC- + 16 hex", re.match(r"^SJC-[0-9A-F]{16}$", v["sig"]) is not None, v["sig"])
        check(case["name"] + " 비명리 필드(이름 등) 거부", _rejects_name(case["input"]))

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


def _rejects_name(base):
    bad = dict(base)
    bad["name"] = "테스트"
    try:
        build_chart_payload(bad)
    except InputValidationError as e:
        return e.to_dict().get("error", {}).get("code") == "UNKNOWN_FIELD_REJECTED"
    return False


if __name__ == "__main__":
    sys.exit(main())
