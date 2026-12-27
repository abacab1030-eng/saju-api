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

from api.view_builders import build_chart_payload, build_pair_payload  # noqa: E402
from saju_engine.validation import InputValidationError  # noqa: E402


def _in_range(text, lo, hi):
    if not isinstance(text, str) or not text.strip():
        return False
    n = len(re.findall(r"\.(?=\s|$)", text))
    return lo <= n <= hi

CASES = [
    {
        "name": "경계 샘플(1985-03-15 00:25 F Seoul)",
        "input": {"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"},
        "pillars": ["乙丑", "己卯", "壬子", "壬子"],
        "climateLabel": "極寒·過濕",
        "cell": "壬卯",
        "has_boundary": True,
        "corr": -32.08,
    },
    {
        "name": "일반 샘플(1992-07-14 14:20 M Seoul)",
        "input": {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
        "pillars": ["壬申", "丁未", "辛卯", "乙未"],
        "climateLabel": "燥熱·過燥",
        "cell": "辛未",
        "has_boundary": False,
        "corr": -32.08,
    },
]

ALLOWED_KEYS = ["climate_label", "created_at", "engine_version", "has_boundary", "user_ox"]  # v0.5.5.5 — sig 제거, 저장 허용 키 5개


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
        check(case["name"] + " 결정론적 sig 제거 — view에 sig 없음", "sig" not in v, list(v.keys())[-6:])
        check(case["name"] + " 경도보정 · 경계 플래그", abs(float(v["trueSolar"]["corr"]) - case["corr"]) < 1e-9 and (("LATE_JASI_BOUNDARY" in v["flags"]) is case["has_boundary"]), (v["trueSolar"]["corr"], v["flags"]))
        check(case["name"] + " 10대운 · 세운 10개", len(v["daeuns"]) == 10 and len(v["seuns"]) == 10, (len(v["daeuns"]), len(v["seuns"])))

        # v0.5 — 고정 코드 한글 풀이(interpretation) 필드
        it = p.get("interpretation")
        check(case["name"] + " interpretation 객체 7필드", isinstance(it, dict) and all(k in it for k in ("headline", "personality", "career_wealth", "health", "relationship", "timing", "summary_bullets")), None if not isinstance(it, dict) else list(it.keys()))
        if isinstance(it, dict):
            check(case["name"] + " headline·요약 3줄", isinstance(it.get("headline"), str) and len(it["headline"]) > 8 and isinstance(it.get("summary_bullets"), list) and len(it["summary_bullets"]) == 3, it.get("headline"))
            check(case["name"] + " 카드마다 근거 1줄", isinstance(it.get("evidence"), dict) and all(isinstance(it["evidence"].get(k), str) and it["evidence"][k].startswith("\uadfc\uac70") is False and len(it["evidence"][k]) > 5 for k in ("personality", "career_wealth", "health", "relationship", "timing")), list((it.get("evidence") or {}).keys()))
            check(case["name"] + " 문장 수 범위", _in_range(it.get("personality"), 3, 5) and _in_range(it.get("career_wealth"), 3, 5) and _in_range(it.get("health"), 2, 5) and _in_range(it.get("relationship"), 2, 5) and _in_range(it.get("timing"), 3, 5), (it.get("personality"), it.get("career_wealth")))
            check(case["name"] + " None·undefined 미노출", "None" not in json.dumps(it, ensure_ascii=False), "")
            check(case["name"] + " 의료 진단 아님 주석", "\uc758\ub8cc \uc9c4\ub2e8\uc774 \uc544\ub2d9\ub2c8\ub2e4" in it.get("health", ""), it.get("health"))
            check(case["name"] + " 두 사람 궁합 탭 연결", "\ub450 \uc0ac\ub78c \uad81\ud569" in it.get("relationship", ""), it.get("relationship"))
            check(case["name"] + " 절기 날짜 표기", "2026-02-03" in it.get("timing", "") and "2027-02-04" in it.get("timing", ""), it.get("timing"))

        # 결정론: 같은 입력 두 번 → 완전 동일
        p2 = build_chart_payload(dict(case["input"]))
        check(case["name"] + " 결정론(동일 입력 2회 동일)", json.dumps(p, sort_keys=True, ensure_ascii=False) == json.dumps(p2, sort_keys=True, ensure_ascii=False))

        # v0.5.5.5 — 결정론적 가명 해시(sig·chart_signature) 생성 중단: 응답 전체 어디에도 코드가 없어야 한다
        blob = json.dumps(p, ensure_ascii=False)
        check(case["name"] + " 응답 전체에 SJC- 코드 0건 · chart_signature 값 없음",
              "SJC-" not in blob and (p["receipt"]["stats_schema"].get("chart_signature") is None), p["receipt"]["stats_schema"].get("chart_signature"))
        check(case["name"] + " 비명리 필드(이름 등) 거부", _rejects_name(case["input"]))

    # v0.5 — 시각 미상(3주) 입력에서도 오류·None 없이 풀이가 생성된다
    unk_input = {"birth_date": "1990-06-15", "birth_time": "unknown", "gender": "F", "location": "Seoul"}
    pu = build_chart_payload(dict(unk_input))
    vu = pu.get("view") or {}
    iu = pu.get("interpretation") or {}
    check("시각 미상: ok=True · 시주 '—' 표시", pu.get("ok") is True and vu.get("pillars", [None] * 4)[3] == "\u2014" and vu.get("timeKnown") is False, vu.get("pillars"))
    check("시각 미상: 3주 표시 · provisional", "3\uc8fc" in (vu.get("mode") or "") and vu.get("provisional") is True, vu.get("mode"))
    check("시각 미상: interpretation 정상 생성 · None 없음", isinstance(iu, dict) and all(k in iu for k in ("headline", "personality", "career_wealth", "health", "relationship", "timing")) and "None" not in json.dumps(iu, ensure_ascii=False), iu.get("headline"))
    check("시각 미상: 3주 기준 문구", "3\uc8fc" in (iu.get("headline") or ""), iu.get("headline"))

    # v0.5 — 두 사람 타이밍 궁합 pair_summary (2~3문장)
    pair = build_pair_payload({
        "person_a": {"birth_date": "1985-03-15", "birth_time": "10:00", "gender": "F", "location": "Seoul"},
        "person_b": {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
        "start_year": 2026, "years": 5,
    })
    psum = pair.get("pair_summary")
    check("pair-timing: ok=True · pair_summary 존재", pair.get("ok") is True and isinstance(psum, str) and len(psum) > 20, None if not isinstance(psum, str) else psum[:80])
    check("pair-timing: 2~3문장", isinstance(psum, str) and 2 <= len(re.findall(r"\.(?=\s|$)", psum)) <= 3, None if not isinstance(psum, str) else len(re.findall(r"\.(?=\s|$)", psum)))
    check("pair-timing: 점수·길흉 단정 안내", isinstance(psum, str) and "길흉" in psum and "\ub2e8\uc815\ud558\uc9c0 \uc54a" in psum, psum)
    check("pair-timing: 기존 view 필드 유지", isinstance(pair.get("view"), dict) and all(k in pair["view"] for k in ("a", "b", "relations", "overlap", "timeline", "shared")), list((pair.get("view") or {}).keys()))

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
