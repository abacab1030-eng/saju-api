# -*- coding: utf-8 -*-
"""v0.2-core 겉/속 오행·십성 결핍·과다 플래그(element_flags).

`NO_OFFICIAL_SURFACE`, `NO_SEAL_SURFACE`, `NO_ROOT`, `WEALTH_EXCESS` 등 명세서 요구 플래그를
표면(겉 천간)과 지장간 포함(속)으로 나누어 산출한다. 모든 개수는 기계적 집계이며 가치 판정을 하지 않는다.

집계 범위
- surface(겉): 일간을 제외한 연·월·시 천간 글자 (십성 그룹 기준)
- hidden(속): 4지지(3주 3지지)의 지장간 글자 출현 수 (역할 구분 없이 1글자=1)
- total: surface + hidden
- 비겁 그룹은 일간 본원을 제외한 비견·겁재만 센다.
"""
from .constants import BRANCH_ELEMENT, ELEMENTS, HIDDEN_STEMS, STEM_ELEMENT, ten_god, ten_god_group
from .flag_notes import FLAG_INTERPRETATION_NOTES, INTERPRETATION_RULE, notes_for

GROUPS = ("인성", "비겁", "식상", "재성", "관성")
GROUP_KEY = {"인": "인성", "비겁": "비겁", "식상": "식상", "재": "재성", "관살": "관성"}
GROUP_FLAG_PREFIX = {
    "관성": "OFFICIAL",
    "인성": "SEAL",
    "식상": "OUTPUT",
    "재성": "WEALTH",
    "비겁": "PEER",
}
EXCESS_THRESHOLD = {"인성": 3, "비겁": 3, "식상": 3, "재성": 3, "관성": 3}
SANGWAN_EXCESS_THRESHOLD = 2
ELEMENT_EXCESS_THRESHOLD = 4
ROLE_STANDARD = {"정기": "본기", "중기": "중기", "여기": "여기"}


def _names(pillars_block: dict) -> list:
    return [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]


def build_element_flags(pillars_block: dict, root_map: dict, climate_correction: dict) -> dict:
    names = _names(pillars_block)
    dm = pillars_block["day_master"]["stem"]

    group_counts = {g: {"surface_chars": [], "hidden_chars": [], "surface_count": 0, "hidden_count": 0, "total": 0}
                    for g in GROUPS}
    element_counts = {e: {"surface_stems": [], "branch_elements": [], "hidden_occurrences": [],
                          "surface_count": 0, "branch_count": 0, "hidden_count": 0, "total": 0}
                      for e in ELEMENTS}
    sangwan_count = 0

    for p in names:
        st = pillars_block[p]["stem"]
        el = STEM_ELEMENT[st]
        element_counts[el]["surface_stems"].append({"pillar": p, "char": st})
        if p != "day":
            tg = ten_god(dm, st)
            grp = GROUP_KEY[ten_god_group(tg)]
            group_counts[grp]["surface_chars"].append({"pillar": p, "char": st, "ten_god": tg})
            if tg == "상관":
                sangwan_count += 1
        b = pillars_block[p]["branch"]
        element_counts[BRANCH_ELEMENT[b]]["branch_elements"].append({"pillar": p, "branch": b})
        for hstem, hrole, _ in HIDDEN_STEMS[b]:
            h_el = STEM_ELEMENT[hstem]
            element_counts[h_el]["hidden_occurrences"].append(
                {"pillar": p, "branch": b, "char": hstem, "role": hrole, "role_standard": ROLE_STANDARD[hrole]})
            tg = ten_god(dm, hstem)
            grp = GROUP_KEY[ten_god_group(tg)]
            group_counts[grp]["hidden_chars"].append(
                {"pillar": p, "branch": b, "char": hstem, "role": hrole, "role_standard": ROLE_STANDARD[hrole], "ten_god": tg})
            if tg == "상관":
                sangwan_count += 1

    for g in GROUPS:
        gc = group_counts[g]
        gc["surface_count"] = len(gc["surface_chars"])
        gc["hidden_count"] = len(gc["hidden_chars"])
        gc["total"] = gc["surface_count"] + gc["hidden_count"]
    for e in ELEMENTS:
        ec = element_counts[e]
        ec["surface_count"] = len(ec["surface_stems"])
        ec["branch_count"] = len(ec["branch_elements"])
        ec["hidden_count"] = len(ec["hidden_occurrences"])
        ec["total"] = ec["surface_count"] + ec["hidden_count"]

    flags = {}
    definitions = {}
    for g in GROUPS:
        prefix = GROUP_FLAG_PREFIX[g]
        s_absent = group_counts[g]["surface_count"] == 0
        t_absent = group_counts[g]["total"] == 0
        flags[f"NO_{prefix}_SURFACE"] = s_absent
        flags[f"NO_{prefix}_TOTAL"] = t_absent
        definitions[f"NO_{prefix}_SURFACE"] = f"겉 천간(일간 제외 연·월·시)에 {g} 글자 0개"
        definitions[f"NO_{prefix}_TOTAL"] = f"원국 겉+속(지장간 포함)에 {g} 글자 0개"
        flags[f"{prefix}_EXCESS"] = group_counts[g]["total"] >= EXCESS_THRESHOLD[g]
        definitions[f"{prefix}_EXCESS"] = f"{g} 글자 {EXCESS_THRESHOLD[g]}개 이상(겉+속 글자 수)"
    flags["SANGWAN_EXCESS"] = sangwan_count >= SANGWAN_EXCESS_THRESHOLD
    definitions["SANGWAN_EXCESS"] = f"상관 글자 {SANGWAN_EXCESS_THRESHOLD}개 이상(겉+속 글자 수)"

    dm_root = root_map["day_master"]
    flags["NO_ROOT"] = dm_root["coordinate_code"] == "NO_ROOT"
    definitions["NO_ROOT"] = "일간이 어느 지지 지장간에도 같은 글자·같은 오행으로 연결되지 않음(완전 무근)"
    flags["LIGHT_ROOT_ONLY"] = dm_root["coordinate_code"] == "LIGHT_ROOT_ONLY"
    definitions["LIGHT_ROOT_ONLY"] = "일간에 중기·여기·같은 오행 약근만 있고 重根(본기·장생·건록·제왕) 연결이 없음"
    flags["NO_MAJOR_ROOT"] = not dm_root["has_major_root"]
    definitions["NO_MAJOR_ROOT"] = "일간에 重根 연결이 없음(NO_ROOT 또는 LIGHT_ROOT_ONLY)"
    flags["VIRTUAL_STEM_PRESENT"] = any(
        r["coordinate_code"] == "NO_ROOT_VIRTUAL_STEM" for r in root_map["stems"] if not r["is_day_master"])
    definitions["VIRTUAL_STEM_PRESENT"] = "일간 외 천간 중 지지 지장간에 전혀 연결되지 않은 虛透 천간이 있음"

    n_dry = sum(1 for p in names if pillars_block[p]["branch"] in ("未", "戌"))
    n_wet = sum(1 for p in names if pillars_block[p]["branch"] in ("辰", "丑"))
    flags["SOIL_DRY_EXCESS"] = n_dry >= 2 and n_wet == 0
    definitions["SOIL_DRY_EXCESS"] = "燥土(未·戌) 2개 이상이고 濕土(辰·丑) 0개"
    flags["SOIL_WET_EXCESS"] = n_wet >= 2 and n_dry == 0
    definitions["SOIL_WET_EXCESS"] = "濕土(辰·丑) 2개 이상이고 燥土(未·戌) 0개"

    cflags = climate_correction["flags"]
    flags["DRY_HOT_CLUSTER"] = bool(cflags["HOT_CLUSTER_PRESENT"])
    definitions["DRY_HOT_CLUSTER"] = "조열 지지(巳·午·未·戌) 2자리 이상 또는 未·午·戌 3지지 군집"
    flags["COLD_WET_CLUSTER"] = bool(cflags["COLD_CLUSTER_PRESENT"])
    definitions["COLD_WET_CLUSTER"] = "한습 지지(亥·子·丑) 2자리 이상 또는 子·亥·丑 3지지 군집"

    elem_absent_surface = [e for e in ELEMENTS if element_counts[e]["surface_count"] == 0]
    elem_absent_total = [e for e in ELEMENTS if element_counts[e]["total"] == 0]
    elem_excess = [e for e in ELEMENTS if element_counts[e]["total"] >= ELEMENT_EXCESS_THRESHOLD]

    active = [k for k, v in flags.items() if v]

    return {
        "scopes": {
            "surface": "겉 천간(일간 제외 연·월·시 천간) — 십성 그룹 기준",
            "hidden": "지장간 글자 출현 수(모든 역할 포함)",
            "total": "surface + hidden",
            "five_element_surface": "천간 4글자(일간 포함)",
            "five_element_branch": "지지 4글자의 본기 오행",
            "five_element_hidden": "지장간 글자 출현 수(본기 포함)",
        },
        "group_counts": group_counts,
        "sangwan_count": sangwan_count,
        "five_elements": {
            "counts": element_counts,
            "absent_surface_elements": elem_absent_surface,
            "absent_total_elements": elem_absent_total,
            "excess_total_elements": elem_excess,
            "excess_threshold": ELEMENT_EXCESS_THRESHOLD,
        },
        "flags": flags,
        "active_codes": active,
        "definitions": definitions,
        "active_caution_codes": [k for k in FLAG_INTERPRETATION_NOTES if flags.get(k)],
        "interpretation_notes": notes_for(),
        "interpretation_rule": INTERPRETATION_RULE,
        "root_flags_source": {
            "day_master_coordinate": dm_root["coordinate_code"],
            "day_master_root_strength": dm_root["root_strength"],
            "day_master_has_major_root": dm_root["has_major_root"],
        },
        "thresholds": {
            "group_excess": EXCESS_THRESHOLD,
            "sangwan_excess": SANGWAN_EXCESS_THRESHOLD,
            "element_excess_total": ELEMENT_EXCESS_THRESHOLD,
        },
        "basis": "v0.2-core 명세 §4-1 겉/속 오행 결핍·과다 플래그 — 글자 출현 수 기계 집계(일간 본원은 비겁 그룹에서 제외).",
        "note": "플래그는 사실 집계이며 가치 판정이나 사람말 단정 문장을 생성하지 않는다. NO_WEALTH_TOTAL·LIGHT_ROOT_ONLY는 interpretation_notes의 해석 주의 메모를 함께 읽는다.",
    }
