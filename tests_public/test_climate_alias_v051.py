#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.1 조후 10종 별명 분류 — 경계값·매핑표·발산 방지 테스트.

실행: python3 -S tests_public/test_climate_alias_v051.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload  # noqa: E402
from saju_engine.climate_alias import (  # noqa: E402
    CLASSIFICATION_VERSION, alias_id_for, build_climate_alias, classify, has_boundary, hum_level, method_disputed,
    opposite_alias_id, temp_level,
)
from saju_engine.johu import hum_label, temp_label  # noqa: E402
from saju_engine.weather_text import ALIASES, ALIAS_ORDER  # noqa: E402

TEMP_EDGE = 0.8
HUM_EDGE = 0.6


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:220]) if (detail and not cond) else ""))

    # ---------- 1. 3×3 + 중립 매핑표 1:1 확인 ----------
    table = [
        # (temp, hum, temperature_level, humidity_level, alias_id, is_neutral)
        (5.94, -5.75, "hot", "dry", "tropical_desert", False),        # 한여름·건조 → 열대 사막형
        (1.00, 1.00, "hot", "wet", "sauna_squall", False),             # 한여름·습함 → 찜통 스콜형
        (0.80, 0.00, "hot", "balanced", "noon_sun", False),            # 한여름·균형 → 한낮 햇살형
        (0.00, -0.60, "mid", "dry", "spring_dust", False),            # 환절기(따뜻한 쪽)·건조 → 봄바람 황사형
        (-0.01, -0.60, "mid", "dry", "autumn_cliff", False),          # 환절기(서늘한 쪽)·건조 → 가을 벼랑형
        (-0.80, -0.60, "cold", "dry", "snowfield_glacier", False),    # 한겨울·건조 → 설원 빙하형
        (-0.80, 0.60, "cold", "wet", "winter_fog", False),            # 한겨울·습함 → 겨울 안개형
        (-0.80, 0.00, "cold", "balanced", "dawn_frost", False),       # 한겨울·균형 → 새벽 성에형
        (0.00, 0.60, "mid", "wet", "dew_sprout", False),              # 환절기·습함 → 이슬 머금은 새싹형
        (0.00, 0.00, "mid", "balanced", "greenhouse_breeze", True),   # 환절기·균형 → 온실 미풍형 (중립)
    ]
    for t, h, tl, hl, aid, neutral in table:
        c = classify(t, h)
        ok = (c["temperature_level"] == tl and c["humidity_level"] == hl and c["climate_alias_id"] == aid
              and c["is_neutral"] is neutral and c["alias"] == ALIASES[aid]["name"])
        check("매핑표 (%s, %s) → %s/%s %s" % (t, h, tl, hl, aid), ok, c)
    check("매핑표 10칸 별명 id 모두 다름", len({r[4] for r in table}) == 10 and set(r[4] for r in table) == set(ALIAS_ORDER))

    # ---------- 2. 10종 모두 도달 가능(작은 격자) ----------
    seen = set()
    grid = [round(-9 + i * 0.05, 2) for i in range(361)]
    for t in grid:
        for h in grid[::3]:
            seen.add(classify(t, h)["climate_alias_id"])
    check("격자 탐색에서 10종 모두 출현", seen == set(ALIAS_ORDER), sorted(set(ALIAS_ORDER) - seen))

    # ---------- 3. 축 독립(평균 금지) — 한 축을 고정하고 다른 축만 흔들어도 그 축 단계 불변 ----------
    indep_ok = True
    for t in (-5.0, -0.8, -0.79, 0.0, 0.79, 0.8, 4.5):
        for h in (-6.0, -0.6, 0.0, 0.6, 6.0):
            c = classify(t, h)
            if c["temperature_level"] != temp_level(t) or c["humidity_level"] != hum_level(h):
                indep_ok = False
    check("두 축 독립 산출(온도 단계는 온도만, 습도 단계는 습도만)", indep_ok)
    check("온도 단계는 습도에 따라 바뀌지 않음",
          len({classify(2.0, h)["temperature_level"] for h in (-9, -1, 0, 1, 9)}) == 1)
    check("습도 단계는 온도에 따라 바뀌지 않음",
          len({classify(t, -3.0)["humidity_level"] for t in (-9, -1, 0, 1, 9)}) == 1)

    # ---------- 4. 엔진 라벨 문턱과 정확히 같은가(전 격자 교차 검증) ----------
    HOT = {"偏暖", "暖", "燥熱"}
    COLD = {"偏寒", "寒", "極寒"}
    DRY = {"偏燥", "燥", "過燥"}
    WET = {"偏濕", "濕", "過濕"}
    label_ok = True
    for i in range(-1200, 1201):
        x = round(i * 0.01, 2)
        expect_t = "hot" if temp_label(x) in HOT else ("cold" if temp_label(x) in COLD else "mid")
        expect_h = "wet" if hum_label(x) in WET else ("dry" if hum_label(x) in DRY else "balanced")
        if temp_level(x) != expect_t or hum_level(x) != expect_h:
            label_ok = False
            print("   label mismatch at", x, temp_label(x), hum_label(x), temp_level(x), hum_level(x))
            break
    check("temp_label/hum_label 문턱과 단계 전환 지점 완전 일치(-12.00~+12.00, 0.01 간격)", label_ok)

    # ---------- 5. 경계 바로 아래 · 정확히 일치 · 바로 위 ----------
    temp_cases = [
        (-4.01, "cold"), (-4.00, "cold"), (-3.99, "cold"),
        (-2.21, "cold"), (-2.20, "cold"), (-2.19, "cold"),
        (-0.81, "cold"), (-0.80, "cold"), (-0.79, "mid"),
        (0.79, "mid"), (0.80, "hot"), (0.81, "hot"),
        (2.19, "hot"), (2.20, "hot"), (2.21, "hot"),
        (3.99, "hot"), (4.00, "hot"), (4.01, "hot"),
    ]
    t_ok = True
    for x, lvl in temp_cases:
        if temp_level(x) != lvl:
            t_ok = False
            print("   temp boundary fail", x, temp_level(x), lvl)
    check("온도 경계 ±0.01 (접기에서 中和·偏寒·偏暖 경계 포함 18점)", t_ok)

    hum_cases = [
        (-4.01, "dry"), (-4.00, "dry"), (-3.99, "dry"),
        (-2.01, "dry"), (-2.00, "dry"), (-1.99, "dry"),
        (-0.61, "dry"), (-0.60, "dry"), (-0.59, "balanced"),
        (0.59, "balanced"), (0.60, "wet"), (0.61, "wet"),
        (1.99, "wet"), (2.00, "wet"), (2.01, "wet"),
        (3.99, "wet"), (4.00, "wet"), (4.01, "wet"),
    ]
    h_ok = True
    for x, lvl in hum_cases:
        if hum_level(x) != lvl:
            h_ok = False
            print("   hum boundary fail", x, hum_level(x), lvl)
    check("습도 경계 ±0.01 (18점)", h_ok)

    # 경계 왕복 진동 방지: 2자리 반올림으로 문턱 부근 부동소수 잔차를 같은 값으로 접는다
    check("부동소수 잔차 접기(0.7999999·0.8000001 모두 0.80으로 접혀 hot)",
          temp_level(0.7999999) == temp_level(0.8000001) == temp_level(0.8) == "hot"
          and temp_level(0.794) == "mid" and hum_level(-0.5999999) == hum_level(-0.6000001) == "dry")
    check("동일 입력 반복 분류 결정론", all(classify(0.8, -0.6) == classify(0.8, -0.6) for _ in range(50)))

    # ---------- 6. 극단값 ----------
    for t, h, exp in [(99, -99, "tropical_desert"), (-99, 99, "winter_fog"), (99, 99, "sauna_squall"),
                      (-99, -99, "snowfield_glacier"), (9.99, 0, "noon_sun"), (-9.99, 0, "dawn_frost")]:
        check("극단값 (%s, %s) → %s" % (t, h, exp), classify(t, h)["climate_alias_id"] == exp, classify(t, h))

    # ---------- 7. 중립 4모서리 + 중립은 두 축 모두 균형 범위일 때만 ----------
    for t, h in [(0.79, 0.59), (0.79, -0.59), (-0.79, 0.59), (-0.79, -0.59), (0.0, 0.59), (0.0, -0.59)]:
        c = classify(t, h)
        check("중립 4모서리 (%s, %s) → 온실 미풍형" % (t, h),
              c["climate_alias_id"] == "greenhouse_breeze" and c["is_neutral"] is True, c)
    for t, h in [(0.80, 0.0), (-0.80, 0.0), (0.0, 0.60), (0.0, -0.60), (0.80, 0.60), (-0.80, -0.60)]:
        c = classify(t, h)
        check("중립 바로 밖 (%s, %s) → 중립 아님" % (t, h), c["is_neutral"] is False and c["climate_alias_id"] != "greenhouse_breeze", c)
    neutral_only = all((classify(t, h)["climate_alias_id"] == "greenhouse_breeze") == classify(t, h)["is_neutral"]
                       for t in grid[::2] for h in grid[::5])
    check("is_neutral True 는 온실 미풍형일 때만", neutral_only)

    # ---------- 8. 반대 계절 ----------
    pairs = [
        ((5.94, -5.75), "winter_fog"), ((-8.0, 5.0), "tropical_desert"),
        ((2.0, 0.0), "dawn_frost"), ((-2.0, 0.0), "noon_sun"),
        ((0.0, -3.0), "dew_sprout"), ((-0.1, -3.0), "dew_sprout"), ((0.1, -3.0), "dew_sprout"),
        ((2.0, 3.0), "snowfield_glacier"), ((-2.0, -3.0), "sauna_squall"),
    ]
    for (t, h), exp in pairs:
        check("반대 계절 (%s, %s) → %s" % (t, h, exp), opposite_alias_id(t, h) == exp, opposite_alias_id(t, h))
    neutral_opp = {opposite_alias_id(t, h) for t in (0.0, 0.5, -0.5) for h in (0.0, 0.3, -0.3)}
    check("중립의 반대 계절은 유효한 별명 id", neutral_opp <= set(ALIAS_ORDER) and "greenhouse_breeze" not in neutral_opp, neutral_opp)

    # ---------- 9. 계산법 갈림 · 경계 배지 ----------
    check("경계 플래그 없음·문턱 멀면 갈림 아님", method_disputed(5.94, -5.75, [])["disputed"] is False)
    check("LATE_JASI_BOUNDARY → 갈림", method_disputed(5.94, -5.75, ["LATE_JASI_BOUNDARY"])["disputed"] is True
          and method_disputed(5.94, -5.75, ["LATE_JASI_BOUNDARY"])["note"] == "계산법마다 의견이 갈려요")
    check("표 민감 칸(JOHU_SENSITIVE_CELL) → 갈림", method_disputed(5.94, -5.75, ["JOHU_SENSITIVE_CELL"])["disputed"] is True)
    check("온도 문턱 근접(0.70) → 갈림", method_disputed(0.70, 0.0, [])["disputed"] is True)
    check("온도 문턱 경계(0.80) → 갈림", method_disputed(0.80, 0.0, [])["disputed"] is True)
    check("습도 문턱 근접(0.50) → 갈림", method_disputed(0.0, 0.50, [])["disputed"] is True)
    check("문턱 바깥(0.40) → 갈림 아님", method_disputed(0.40, 0.30, [])["disputed"] is False)

    # ---------- 10. API 응답: 원국 / 대운 / 세운 분리 + classification_version ----------
    p = build_chart_payload({"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"})
    v = p["view"]
    ca = v["climateAlias"]
    check("classification_version == 0.5.1", ca["classification_version"] == "0.5.1" and p["climate_alias"]["classification_version"] == "0.5.1")
    check("원국·대운·세운 블록 분리", all(k in ca for k in ("natal", "daeun", "seun")))
    need = ("base_climate", "temperature_level", "humidity_level", "climate_alias_id")
    check("원국 항목 필드 4종", all(k in ca["natal"] for k in need), list(ca["natal"].keys()))
    check("대운 10개 · 항목마다 필드 4종", len(ca["daeun"]) == 10 and all(all(k in x for k in need) for x in ca["daeun"]))
    check("세운 10개 · 항목마다 필드 4종", len(ca["seun"]) == 10 and all(all(k in x for k in need) for x in ca["seun"]))
    check("대운 항목은 원국과 별도 base_climate(누적 점수)",
          ca["daeun"][0]["base_climate"]["temp_score"] != ca["natal"]["base_climate"]["temp_score"]
          and ca["daeun"][0]["temperature_level"] in ("hot", "mid", "cold"))
    check("대운 별명이 대운 누적 점수 분류와 일치",
          all(x["climate_alias_id"] == classify(x["base_climate"]["temp_score"], x["base_climate"]["hum_score"])["climate_alias_id"]
              for x in ca["daeun"]))
    check("세운 별명이 세운 누적 점수 분류와 일치",
          all(x["climate_alias_id"] == classify(x["base_climate"]["temp_score"], x["base_climate"]["hum_score"])["climate_alias_id"]
              for x in ca["seun"]))
    check("build_climate_alias 결정론",
          build_climate_alias(p["receipt"]) == ca)

    # 경계 차트(1985-03-15 00:25) — has_boundary True · 갈림 True
    pb = build_chart_payload({"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"})
    mb = pb["view"]["modern"]
    check("경계 차트: has_boundary True · 배지 문구 근거", mb["has_boundary"] is True)
    check("경계 차트: method_disputed True · dispute_note", mb["method_disputed"] is True and mb["dispute_note"] == "계산법마다 의견이 갈려요")
    check("경계 차트: 별명 새벽 성에형(한겨울·균형)", mb["climate"]["climate_alias_id"] == "dawn_frost", mb["climate"])
    check("has_boundary() 직접 확인", has_boundary(pb["receipt"]) is True and has_boundary(p["receipt"]) is False)

    # 시각 미상(3주) → has_boundary True
    pu = build_chart_payload({"birth_date": "1990-06-15", "birth_time": "unknown", "gender": "F", "location": "Seoul"})
    check("시각 미상: time_unknown True · has_boundary True",
          pu["view"]["modern"]["time_unknown"] is True and pu["view"]["modern"]["has_boundary"] is True)
    check("시각 미상: 별명 정상 분류", pu["view"]["modern"]["climate"]["climate_alias_id"] in ALIAS_ORDER)

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
