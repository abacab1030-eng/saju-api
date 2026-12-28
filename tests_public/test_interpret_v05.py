#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5 고정 코드 한글 사주 풀이(interpret.py) 공개 검증 테스트.

가상 명식 3가지(극단 조열 · 극단 한습 · 균형형)로
- `/api/calculate` 응답의 interpretation 7필드가 모두 생성되고
- 각 카드가 3~5문장 범위(건강은 2~4문장 + 의료 진단 아님 주석)이며
- 세 명식의 문구가 서로 다른 계산값에 맞게 다르게 나오는지
확인한다. 사연·비명리 입력 없이 명리 필드만 쓴다.

실행: python3 -S tests_public/test_interpret_v05.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload, build_pair_payload  # noqa: E402
from saju_engine import calculate  # noqa: E402
from saju_engine.interpret import build_interpretation, build_pair_summary  # noqa: E402

CHARTS = {
    "조열": {"birth_date": "1990-06-15", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
    "한습": {"birth_date": "1988-12-20", "birth_time": "22:00", "gender": "M", "location": "Seoul"},
    "균형": {"birth_date": "1999-11-10", "birth_time": "18:00", "gender": "F", "location": "Seoul"},
}

CARD_KEYS = ("personality", "career_wealth", "health", "relationship", "timing")

# 과도한 단정 · 공포 마케팅에서 쓰기 쉬운 표현 — 풀이 문구에 없어야 한다
FORBIDDEN = ("반드시", "무조건", "지옥", "망한다", "죽", "재물 부족", "큰일", "재앙", "절대", "불행")


def _sent(text):
    return len(re.findall(r"\.(?=\s|$)", text or ""))


def _none_strings(o):
    """문장 값 안에 'None' 글자가 들어간 곳이 있으면 반환."""
    bad = []

    def walk(x, path):
        if isinstance(x, str):
            if "None" in x or "undefined" in x:
                bad.append(path)
        elif isinstance(x, dict):
            for k, v in x.items():
                walk(v, path + "." + str(k))
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, path + "[%d]" % i)

    walk(o, "")
    return bad


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:200]) if (detail and not cond) else ""))

    results = {}
    for name, inp in CHARTS.items():
        p = build_chart_payload(dict(inp))
        it = p.get("interpretation") or {}
        results[name] = it

        check(name + ": ok=True · interpretation 존재", p.get("ok") is True and isinstance(it, dict), p.get("ok"))
        check(name + ": 7필드 존재", all(k in it for k in ("headline",) + CARD_KEYS + ("summary_bullets",)), list(it.keys()))
        check(name + ": headline 한 줄 · 요약 3줄", isinstance(it.get("headline"), str) and "\n" not in it.get("headline", "")
              and isinstance(it.get("summary_bullets"), list) and len(it.get("summary_bullets")) == 3, it.get("headline"))
        counts = {k: _sent(it.get(k)) for k in CARD_KEYS}
        check(name + ": 성격 3~5문장", 3 <= counts["personality"] <= 5, counts)
        check(name + ": 일·재물 3~5문장", 3 <= counts["career_wealth"] <= 5, counts)
        check(name + ": 건강 2~4문장 + 주석", 3 <= counts["health"] <= 5 and "의료 진단이 아닙니다" in it.get("health", ""), counts)
        check(name + ": 관계 2~4문장 + 궁합 탭 연결", 3 <= counts["relationship"] <= 4 and "두 사람 궁합" in it.get("relationship", ""), counts)
        check(name + ": 대운·2026/2027 3~5문장", 3 <= counts["timing"] <= 5, counts)
        check(name + ": 절기 날짜 표기(입춘 2026-02-04 · 2027-02-04 KST)",
              "2026-02-04" in it.get("timing", "") and "2027-02-04" in it.get("timing", "")
              and "丙午" in it.get("timing", "") and "丁未" in it.get("timing", ""), it.get("timing"))
        ev = it.get("evidence") or {}
        check(name + ": 카드 근거 1줄 5개", all(isinstance(ev.get(k), str) and len(ev.get(k, "")) > 5 for k in CARD_KEYS), list(ev.keys()))
        blob = json.dumps(it, ensure_ascii=False)
        check(name + ": None·undefined 미노출", not _none_strings(it), _none_strings(it))
        check(name + ": 금지 표현(단정·공포) 0건", not any(w in blob for w in FORBIDDEN),
              [w for w in FORBIDDEN if w in blob])

        # 같은 입력 두 번 → 완전 동일 (결정론)
        it2 = build_interpretation(calculate(dict(inp)))
        check(name + ": 결정론(2회 동일)", json.dumps(it, sort_keys=True, ensure_ascii=False) == json.dumps(it2, sort_keys=True, ensure_ascii=False))

    # 세 명식이 서로 다른 조후·십신·대운 수치에 맞게 다르게 생성됐는지
    check("3명식 headline 서로 다름", len({results[n]["headline"] for n in CHARTS}) == 3,
          [results[n]["headline"] for n in CHARTS])
    for k in CARD_KEYS:
        check("3명식 %s 서로 다름" % k, len({results[n][k] for n in CHARTS}) == 3, k)
    check("3명식 summary_bullets 서로 다름", len({tuple(results[n]["summary_bullets"]) for n in CHARTS}) == 3)

    # 조후 라벨·수치가 각 풀이에 실제로 박혀 있는지(근거 일치)
    check("조열: 초여름처럼 따뜻함·고름 수치 일치", "+3.02" in results["조열"]["health"] and "초여름처럼 따뜻함" in results["조열"]["headline"], results["조열"]["headline"])
    check("한습: 한겨울처럼 아주 차가움·고름 수치 일치", "-4.25" in results["한습"]["health"] and "한겨울처럼 아주 차가움" in results["한습"]["headline"], results["한습"]["headline"])
    check("균형: 고름·살짝 촉촉함 수치 일치", "+1.08" in results["균형"]["health"] and "고름·살짝 촉촉함" in results["균형"]["headline"], results["균형"]["headline"])

    # 시각 미상(unknown_time) · 음력 · 윤달 · 해외 출생지
    edge_cases = {
        "unknown_time": {"birth_date": "1990-06-15", "birth_time": "unknown", "gender": "F", "location": "Seoul"},
        "음력": {"birth_date": "lunar:1990-05-23", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
        "윤달": {"birth_date": "lunar-leap:1990-05-23", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
        "해외": {"birth_date": "1990-06-15", "birth_time": "14:30", "gender": "M",
               "utc_offset_minutes": -300, "dst_minutes": 60, "longitude_deg": -74.006, "latitude_deg": 40.7128,
               "timezone": "America/New_York"},
    }
    for name, inp in edge_cases.items():
        p = build_chart_payload(dict(inp))
        it = p.get("interpretation") or {}
        v = p.get("view") or {}
        check(name + ": ok=True · interpretation 정상", p.get("ok") is True and isinstance(it, dict)
              and all(k in it for k in ("headline",) + CARD_KEYS), p.get("ok"))
        check(name + ": 카드마다 None 없음 · 문장 비어 있지 않음",
              not _none_strings(it) and all(isinstance(it.get(k), str) and len(it.get(k, "")) > 20 for k in CARD_KEYS),
              _none_strings(it))
        check(name + ": view 문자열에 None·undefined 없음", not _none_strings(v), _none_strings(v))
        check(name + ": 원국 4칸 모두 표시 글자", len(v.get("pillars") or []) == 4 and all(isinstance(x, str) and x for x in v.get("pillars") or []), v.get("pillars"))
    unk_it = build_chart_payload(dict(edge_cases["unknown_time"])).get("interpretation") or {}
    check("unknown_time: 3주 기준 문구", "3주" in unk_it.get("headline", "") and "(시주를 뺀 3주 기준 임시 계산)" in unk_it.get("health", ""), unk_it.get("headline"))

    # pair_summary
    pair = build_pair_payload({
        "person_a": {"birth_date": "1985-03-15", "birth_time": "10:00", "gender": "F", "location": "Seoul"},
        "person_b": {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
        "start_year": 2026, "years": 5,
    })
    ps = pair.get("pair_summary", "")
    check("pair_summary: 4~5문장", 4 <= _sent(ps) <= 5, _sent(ps))
    check("pair_summary: 온도·습도 관계·흐름·연도 포함", ("서로 채워 줌" in ps or "같은 방향" in ps or "가운데" in ps) and "10년 흐름" in ps and "2026 丙午" in ps and "2027 丁未" in ps, ps[:120])
    check("pair_summary: None 없음", not _none_strings(ps), "")
    pair_unk = build_pair_payload({
        "person_a": {"birth_date": "1985-03-15", "birth_time": "unknown", "gender": "F", "location": "Seoul"},
        "person_b": {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
        "start_year": 2026, "years": 5,
    })
    check("pair_summary: 시각 미상 상대도 정상", pair_unk.get("ok") is True and isinstance(pair_unk.get("pair_summary"), str)
          and len(pair_unk.get("pair_summary", "")) > 20 and not _none_strings(pair_unk.get("pair_summary", "")), pair_unk.get("pair_summary"))

    # 비정상 영수증은 None (예외 없이)
    check("비정상 영수증 → None", build_interpretation({"ok": False}) is None and build_pair_summary({"ok": False}) == "")

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
