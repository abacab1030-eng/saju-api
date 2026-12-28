# -*- coding: utf-8 -*-
"""v0.2-core 조후(climate) 단순 덧셈 보정.

v0.1 `natal_climate`의 단순 덧셈 합산은 겨울 丑월 기준선(-3.4)과 여름·조열 군집(+방향)이
서로 상쇄되어 실제로는 뜨거운 원국이 `中和`로 오판되는 사례가 있었다(블라인드 2호:
`己未 丁丑 甲午 甲戌` — 未·午·戌 조열 3지지 + 丁 투출인데 v0.1 합산 -0.21/-0.10 = 中和).

이 모듈은 그 합산값 위에 **군집 보정항(단순 덧셈)** 만 추가한다. 모든 보정항은 코드·근거·가중치와
함께 영수증(`johu.natal_climate.correction`)에 그대로 노출된다. 판정 문턱 자체는 v0.1과 동일하다.
"""

HOT_BRANCHES = ("巳", "午", "未", "戌")
COLD_BRANCHES = ("亥", "子", "丑")
HOT_TRIO = ("未", "午", "戌")          # 연속 조열 3지지(명세서 §4-1 예시)
COLD_TRIO = ("子", "亥", "丑")         # 연속 한습 3지지(명세서 §4-1 예시)
HOT_STEMS = ("丙", "丁")
COLD_STEMS = ("壬", "癸")
WINTER_MONTHS = ("亥", "子", "丑")
SUMMER_MONTHS = ("巳", "午", "未")
SOIL_DRY = ("未", "戌")                # 燥土
SOIL_WET = ("辰", "丑")                # 濕土

POLICY_VERSION = "v0.5.5.8-core"
CLIMATE_CORRECTION_CAP = {"temp": 1.3, "hum": 0.0}   # 보정 합계 상한(v0.5.5.8-core — 온도 축에만 적용, 습도 축은 글자·사계토가 채움)

# 모든 보정 가중치(영수증에 그대로 공개) — v0.5.5.8-core: 월지 기준선 축소에 맞춰 조정 + 합계 상한
#   습도 보정은 작게(±0.3 상한) 두어 온도 축과 습도 축의 상관을 낮춘다.
CLIMATE_CORRECTION_WEIGHTS = {
    "HOT_TRIO_WIMOOSOOL": {"temp": 1.1, "hum": 0.0,
                           "label": "연속 조열 未·午·戌 3지지 군집"},
    "HOT_CLUSTER_3PLUS": {"temp": 0.7, "hum": 0.0,
                          "label": "조열 지지(巳·午·未·戌) 3자리 이상"},
    "HOT_FIRE_STEM": {"temp": 0.35, "hum": 0.0,
                      "label": "火 천간(丙·丁) 투출 + 조열 지지 2개 이상"},
    "HOT_SEASON_CONFLICT": {"temp": 0.45, "hum": 0.0,
                            "label": "겨울(亥·子·丑)월 + 조열 지지 2개 이상 — 계절 기준선과 군집 충돌"},
    "SOIL_DRY_EXCESS": {"temp": 0.15, "hum": 0.0,
                        "label": "燥土(未·戌) 2개 이상 + 濕土(辰·丑) 0개"},
    "COLD_TRIO_JAHOECHUK": {"temp": -1.1, "hum": 0.0,
                            "label": "연속 한습 子·亥·丑 3지지 군집"},
    "COLD_CLUSTER_3PLUS": {"temp": -0.7, "hum": 0.0,
                           "label": "한습 지지(亥·子·丑) 3자리 이상"},
    "COLD_WATER_STEM": {"temp": -0.35, "hum": 0.0,
                        "label": "水 천간(壬·癸) 투출 + 한습 지지 2개 이상"},
    "COLD_SEASON_CONFLICT": {"temp": -0.45, "hum": 0.0,
                             "label": "여름(巳·午·未)월 + 한습 지지 2개 이상 — 계절 기준선과 군집 충돌"},
    "SOIL_WET_EXCESS": {"temp": -0.15, "hum": 0.0,
                        "label": "濕土(辰·丑) 2개 이상 + 燥土(未·戌) 0개"},
}

DEFINITIONS = {
    "계절(월지)": "월지 계절 기준선은 v0.1 합산(v0.1_additive)에 이미 포함되어 있다. 보정항은 그 기준선과 원국 지지 군집이 충돌할 때(예: 겨울월인데 조열 군집) 추가한다.",
    "연속 조열": "지지에 巳·午·未·戌 계열이 몰린 정도. 未·午·戌 세 지지가 모두 있으면 HOT_TRIO_WIMOOSOOL, 아니면 3자리 이상일 때 HOT_CLUSTER_3PLUS.",
    "연속 한습": "지지에 亥·子·丑 계열이 몰린 정도. 子·亥·丑 세 지지가 모두 있으면 COLD_TRIO_JAHOECHUK, 아니면 3자리 이상일 때 COLD_CLUSTER_3PLUS.",
    "사계토": "辰·丑 = 濕土, 未·戌 = 燥土 분리. 한쪽 토만 2개 이상이고 반대 토가 없을 때 소보정.",
    "단순 덧셈": "보정 후 점수 = v0.1 합산 점수 + 보정항 합계. 라벨 문턱은 v0.1과 동일.",
    "목적": "단순 덧셈 합산이 中和로 수렴해 실제 뜨겁거나 찬 원국을 中和로 오판하는 것을 차단. 가치 판정·희망회로 문장은 생성하지 않는다.",
}


def _pillar_names(pillars_block: dict) -> list:
    return [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]


def compute_climate_correction(pillars_block: dict, additive: dict) -> dict:
    """v0.1 합산 결과(additive) 위에 군집 보정항을 계산한다.

    additive: {"temp_score", "hum_score", "temp_label", "hum_label", "extreme"}
    반환: {"applied", "policy_version", "terms", "totals", "corrected_score_unrounded",
           "flags", "facts_used", "weights_table", "definitions", "reason_summary"}
    """
    names = _pillar_names(pillars_block)
    branches = [pillars_block[p]["branch"] for p in names]
    other_stems = [pillars_block[p]["stem"] for p in names if p != "day"]
    month_branch = pillars_block["month"]["branch"]
    branch_set = set(branches)

    hot_positions = [b for b in branches if b in HOT_BRANCHES]
    cold_positions = [b for b in branches if b in COLD_BRANCHES]
    n_dry_soil = sum(1 for b in branches if b in SOIL_DRY)
    n_wet_soil = sum(1 for b in branches if b in SOIL_WET)
    fire_stems = [s for s in other_stems if s in HOT_STEMS]
    water_stems = [s for s in other_stems if s in COLD_STEMS]

    hits = []  # (code, evidence dict)

    # ---- 조열(熱·燥) 군집 ----
    if all(x in branch_set for x in HOT_TRIO):
        hits.append(("HOT_TRIO_WIMOOSOOL", {
            "matched_branches": [x for x in HOT_TRIO if x in branch_set],
            "positions": [f"{p}:{pillars_block[p]['branch']}" for p in names if pillars_block[p]["branch"] in HOT_TRIO],
        }))
    elif len(hot_positions) >= 3:
        hits.append(("HOT_CLUSTER_3PLUS", {
            "hot_positions": len(hot_positions),
            "positions": [f"{p}:{pillars_block[p]['branch']}" for p in names if pillars_block[p]["branch"] in HOT_BRANCHES],
        }))
    if len(hot_positions) >= 2 and fire_stems:
        hits.append(("HOT_FIRE_STEM", {
            "fire_stems_visible": fire_stems,
            "hot_positions": len(hot_positions),
        }))
    if month_branch in WINTER_MONTHS and len(hot_positions) >= 2:
        hits.append(("HOT_SEASON_CONFLICT", {
            "month_branch": month_branch, "month_season": "冬",
            "hot_positions": len(hot_positions),
        }))
    if n_dry_soil >= 2 and n_wet_soil == 0:
        hits.append(("SOIL_DRY_EXCESS", {"dry_soil": n_dry_soil, "wet_soil": n_wet_soil}))

    # ---- 한습(寒·濕) 군집 ----
    if all(x in branch_set for x in COLD_TRIO):
        hits.append(("COLD_TRIO_JAHOECHUK", {
            "matched_branches": [x for x in COLD_TRIO if x in branch_set],
            "positions": [f"{p}:{pillars_block[p]['branch']}" for p in names if pillars_block[p]["branch"] in COLD_TRIO],
        }))
    elif len(cold_positions) >= 3:
        hits.append(("COLD_CLUSTER_3PLUS", {
            "cold_positions": len(cold_positions),
            "positions": [f"{p}:{pillars_block[p]['branch']}" for p in names if pillars_block[p]["branch"] in COLD_BRANCHES],
        }))
    if len(cold_positions) >= 2 and water_stems:
        hits.append(("COLD_WATER_STEM", {
            "water_stems_visible": water_stems,
            "cold_positions": len(cold_positions),
        }))
    if month_branch in SUMMER_MONTHS and len(cold_positions) >= 2:
        hits.append(("COLD_SEASON_CONFLICT", {
            "month_branch": month_branch, "month_season": "夏",
            "cold_positions": len(cold_positions),
        }))
    if n_wet_soil >= 2 and n_dry_soil == 0:
        hits.append(("SOIL_WET_EXCESS", {"wet_soil": n_wet_soil, "dry_soil": n_dry_soil}))

    terms = []
    temp_delta = 0.0
    hum_delta = 0.0
    for code, ev in hits:
        w = CLIMATE_CORRECTION_WEIGHTS[code]
        temp_delta += w["temp"]
        hum_delta += w["hum"]
        terms.append({
            "code": code, "label": w["label"],
            "temp_delta": w["temp"], "hum_delta": w["hum"],
            "evidence": ev,
        })
    temp_delta = round(max(-CLIMATE_CORRECTION_CAP["temp"], min(CLIMATE_CORRECTION_CAP["temp"], temp_delta)), 2)
    hum_delta = round(max(-CLIMATE_CORRECTION_CAP["hum"], min(CLIMATE_CORRECTION_CAP["hum"], hum_delta)), 2)
    # 상한에 걸리면 항목별 표시값을 비례 축소해 합계와 맞춘다(영수증 합계 일치)
    raw_t = round(sum(t["temp_delta"] for t in terms), 2)
    raw_h = round(sum(t["hum_delta"] for t in terms), 2)
    scale_t = (temp_delta / raw_t) if raw_t and abs(raw_t) > abs(temp_delta) + 1e-9 else 1.0
    scale_h = (hum_delta / raw_h) if raw_h and abs(raw_h) > abs(hum_delta) + 1e-9 else 1.0
    if scale_t != 1.0 or scale_h != 1.0:
        for t in terms:
            t["temp_delta"] = round(t["temp_delta"] * scale_t, 3)
            t["hum_delta"] = round(t["hum_delta"] * scale_h, 3)
            t["capped"] = True

    corrected_temp = round(additive["temp_score"] + temp_delta, 2)
    corrected_hum = round(additive["hum_score"] + hum_delta, 2)

    flags = {
        "HOT_CLUSTER_PRESENT": bool(len(hot_positions) >= 2 or all(x in branch_set for x in HOT_TRIO)),
        "COLD_CLUSTER_PRESENT": bool(len(cold_positions) >= 2 or all(x in branch_set for x in COLD_TRIO)),
        "SEASON_CONFLICT": any(t["code"] in ("HOT_SEASON_CONFLICT", "COLD_SEASON_CONFLICT") for t in terms),
        "MIXED_HOT_COLD_CLUSTER": bool(len(hot_positions) >= 2 and len(cold_positions) >= 2),
        "ADDITIVE_NEUTRAL_OVERRIDDEN": False,  # 라벨 계산 후 johu.natal_climate가 채움
    }

    applied = bool(terms)
    neutral_note = ""
    if applied:
        neutral_note = ("v0.1 단순 덧셈 " + f"{additive['temp_label']}·{additive['hum_label']}"
                        + f"({additive['temp_score']:+.2f}/{additive['hum_score']:+.2f}) 에 보정항 "
                        + f"{len(terms)}건({temp_delta:+.2f}/{hum_delta:+.2f}) 적용 → "
                        + f"{corrected_temp:+.2f}/{corrected_hum:+.2f}")
    else:
        neutral_note = ("보정항 없음 — 계절·연속 조열/한습 군집 조건(3지지 군집, 2지지+천간 투출, 계절 충돌, 사계토 편중) "
                        "해당 없음. v0.1 합산값 유지.")

    return {
        "applied": applied,
        "policy_version": POLICY_VERSION,
        "status": "보정 적용" if applied else "보정 없음(v0.1 합산 유지)",
        "terms": terms,
        "totals": {"temp_delta": temp_delta, "hum_delta": hum_delta, "term_count": len(terms)},
        "corrected_score_unrounded": {"temp_score": corrected_temp, "hum_score": corrected_hum},
        "flags": flags,
        "facts_used": {
            "month_branch": month_branch,
            "hot_branches": list(HOT_BRANCHES),
            "cold_branches": list(COLD_BRANCHES),
            "hot_trio": list(HOT_TRIO),
            "cold_trio": list(COLD_TRIO),
            "branches": [f"{p}:{pillars_block[p]['branch']}" for p in names],
            "other_visible_stems": other_stems,
            "hot_positions": [f"{p}:{pillars_block[p]['branch']}" for p in names if pillars_block[p]["branch"] in HOT_BRANCHES],
            "cold_positions": [f"{p}:{pillars_block[p]['branch']}" for p in names if pillars_block[p]["branch"] in COLD_BRANCHES],
            "hot_count": len(hot_positions),
            "cold_count": len(cold_positions),
            "fire_stems_visible": fire_stems,
            "water_stems_visible": water_stems,
            "dry_soil_count": n_dry_soil,
            "wet_soil_count": n_wet_soil,
        },
        "weights_table": {k: dict(v) for k, v in CLIMATE_CORRECTION_WEIGHTS.items()},
        "definitions": DEFINITIONS,
        "reason_summary": neutral_note,
        "note": "보정은 단순 덧셈(합산)이며 라벨 문턱은 v0.1과 동일. 계수는 v0.2-core 후보값으로 영수증에 전부 공개.",
    }
