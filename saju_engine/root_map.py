# -*- coding: utf-8 -*-
"""v0.2-core 통근(뿌리) 지도(root_map).

4천간(시지 미상 3주면 3천간) × 4지지(3지지) 매트릭스로, 각 천간이 어느 지지의
본기(정기)·중기·여기 지장간에 연결되는지(같은 글자 / 같은 오행)를 전부 펼친다.
무근 천간은 `NO_ROOT`(일간 완전 무근) / `NO_ROOT_VIRTUAL_STEM`(비일간 虛透),
약근(중기·여기·같은 오행)만 있으면 `LIGHT_ROOT_ONLY` 좌표를 남긴다.

연결 판정 규칙은 v0.1 `hidden_stems.tonggen` 과 동일하며, 이를 셀 단위로 분해한 것이다.
"""
from .constants import HIDDEN_MAIN, HIDDEN_STEMS, LIFE_STAGE, STEM_ELEMENT, STEMS, ten_god
from .flag_notes import INTERPRETATION_RULE, notes_for

ROLE_STANDARD = {"정기": "본기", "중기": "중기", "여기": "여기"}
KO_PILLAR = {"year": "연", "month": "월", "day": "일", "hour": "시"}
MATCH_ORDER = {"같은 글자": 0, "같은 오행": 1}
ROLE_ORDER = {"정기": 0, "중기": 1, "여기": 2}
STRENGTH_ORDER = {"重根": 0, "輕根": 1}


def _names(pillars_block: dict) -> list:
    return [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]


def _life_stage_for(stem: str, branch: str):
    ls = LIFE_STAGE.get(stem, {})
    if ls.get("장생") == branch:
        return "장생"
    if ls.get("건록") == branch:
        return "건록"
    if ls.get("제왕") == branch:
        return "제왕"
    return None


def _branch_matches(stem: str, branch: str) -> list:
    """v0.1 tonggen 과 같은 규칙으로 이 지지가 천간 stem 에게 주는 뿌리 목록."""
    el = STEM_ELEMENT[stem]
    out = []
    life = _life_stage_for(stem, branch)
    for hstem, hrole, _ in HIDDEN_STEMS[branch]:
        if hstem == stem:
            match, kind = "같은 글자", "same_letter"
            strength = "重根" if hrole == "정기" else "輕根"
        elif STEM_ELEMENT[hstem] == el:
            match, kind = "같은 오행", "same_element"
            strength = "重根" if (hrole == "정기" and HIDDEN_MAIN[branch] == hstem) else "輕根"
        else:
            continue
        if life:
            strength = "重根"
        out.append({
            "hidden_stem": hstem, "role": hrole, "role_standard": ROLE_STANDARD[hrole],
            "match": match, "match_kind": kind, "strength": strength,
            "life_stage": life,
        })
    return out


def build_root_map(pillars_block: dict, hidden_block: dict) -> dict:
    names = _names(pillars_block)
    dm = pillars_block["day_master"]["stem"]
    stems_rows = []
    branch_columns = []

    for p in names:
        st = pillars_block[p]["stem"]
        el = STEM_ELEMENT[st]
        links = []
        all_matches = []
        connected_branches = []
        for q in names:
            b = pillars_block[q]["branch"]
            matches = _branch_matches(st, b)
            if matches:
                connected_branches.append(q)
                all_matches.extend({**m, "branch_pillar": q, "branch": b} for m in matches)
            primary = None
            if matches:
                best = sorted(matches, key=lambda m: (
                    STRENGTH_ORDER[m["strength"]], MATCH_ORDER[m["match"]], ROLE_ORDER[m["role"]],
                    STEMS.index(m["hidden_stem"]),
                ))[0]
                primary = dict(best)
            links.append({
                "branch_pillar": q, "branch": b,
                "connected": bool(matches),
                "matches": matches,
                "primary_match": primary,
                "roles_connected": sorted({ROLE_STANDARD[m["role"]] for m in matches}, key=lambda r: ({"본기": 0, "중기": 1, "여기": 2}[r])),
                "strength": (
                    "重根" if any(m["strength"] == "重根" for m in matches)
                    else ("輕根" if matches else None)
                ),
                "life_stage": _life_stage_for(st, b),
            })

        major = sum(1 for m in all_matches if m["strength"] == "重根")
        minor = sum(1 for m in all_matches if m["strength"] == "輕根")
        is_dm = (p == "day")
        if major > 0:
            strength = "重根"
            code = "ROOTED_MAJOR"
        elif minor > 0:
            strength = "輕根"
            code = "LIGHT_ROOT_ONLY"
        else:
            strength = "無根" if is_dm else "無根(虛透)"
            code = "NO_ROOT" if is_dm else "NO_ROOT_VIRTUAL_STEM"

        # v0.1 hidden.tonggen 과 같은 결론인지 대조(투명성 필드)
        v01_strength = hidden_block["tonggen"][p]["root_strength"]
        row = {
            "pillar": p,
            "pillar_ko": KO_PILLAR[p],
            "stem": st,
            "element": el,
            "ten_god": "일간" if is_dm else ten_god(dm, st),
            "is_day_master": is_dm,
            "links": links,
            "connected_branches": connected_branches,
            "connected_branch_count": len(connected_branches),
            "root_count": len(all_matches),
            "major_root_count": major,
            "minor_root_count": minor,
            "has_root": bool(all_matches),
            "has_major_root": major > 0,
            "root_strength": strength,
            "coordinate_code": code,
            "root_coordinates": [
                {
                    "branch_pillar": m["branch_pillar"], "branch": m["branch"],
                    "hidden_stem": m["hidden_stem"], "role": m["role"],
                    "role_standard": m["role_standard"], "match": m["match"],
                    "strength": m["strength"],
                }
                for m in all_matches
            ],
            "v01_tonggen_root_strength": v01_strength,
            "consistent_with_v01_tonggen": (v01_strength == strength),
        }
        stems_rows.append(row)

    for q in names:
        b = pillars_block[q]["branch"]
        hidden_col = []
        for hstem, hrole, _ in HIDDEN_STEMS[b]:
            h_el = STEM_ELEMENT[hstem]
            same_letter = [p for p in names if pillars_block[p]["stem"] == hstem]
            same_element = [p for p in names if pillars_block[p]["stem"] != hstem and STEM_ELEMENT[pillars_block[p]["stem"]] == h_el]
            root_cells = []
            for p in names:
                if _branch_matches(pillars_block[p]["stem"], b):
                    m = [x for x in _branch_matches(pillars_block[p]["stem"], b) if x["hidden_stem"] == hstem]
                    if m:
                        root_cells.append({
                            "stem_pillar": p, "stem": pillars_block[p]["stem"],
                            "match": m[0]["match"], "strength": m[0]["strength"],
                        })
            hidden_col.append({
                "stem": hstem, "element": h_el, "role": hrole, "role_standard": ROLE_STANDARD[hrole],
                "is_main_qi": HIDDEN_MAIN[b] == hstem,
                "same_letter_stem_pillars": same_letter,
                "same_element_stem_pillars": same_element,
                "connected_stem_cells": root_cells,
            })
        branch_columns.append({
            "pillar": q, "pillar_ko": KO_PILLAR[q], "branch": b, "branch_element": pillars_block[q]["branch_element"],
            "main_qi": HIDDEN_MAIN[b], "hidden": hidden_col,
        })

    no_root_coords = [
        {"code": r["coordinate_code"], "pillar": r["pillar"], "stem": r["stem"], "ten_god": r["ten_god"],
         "is_day_master": r["is_day_master"], "root_strength": r["root_strength"]}
        for r in stems_rows if r["coordinate_code"] in ("NO_ROOT", "NO_ROOT_VIRTUAL_STEM")
    ]
    light_root_coords = [
        {"code": r["coordinate_code"], "pillar": r["pillar"], "stem": r["stem"], "ten_god": r["ten_god"],
         "is_day_master": r["is_day_master"], "root_strength": r["root_strength"],
         "root_branches": [f"{c['branch_pillar']}:{c['branch']}" for c in r["root_coordinates"]]}
        for r in stems_rows if r["coordinate_code"] == "LIGHT_ROOT_ONLY"
    ]
    dm_row = next(r for r in stems_rows if r["is_day_master"])

    return {
        "table": "현대 통설 지장간(30일 기준, 午=丙10·己9·丁11). 역할 표기: 정기=본기(本氣), 중기, 여기.",
        "mode": pillars_block.get("mode"),
        "pillar_count": len(names),
        "stem_count": len(names),
        "branch_count": len(names),
        "stems": stems_rows,
        "branch_columns": branch_columns,
        "no_root_coordinates": no_root_coords,
        "light_root_only_coordinates": light_root_coords,
        "root_coordinates": [
            {"code": r["coordinate_code"], "pillar": r["pillar"], "stem": r["stem"],
             "root_branches": [f"{c['branch_pillar']}:{c['branch']}" for c in r["root_coordinates"]]}
            for r in stems_rows
        ],
        "day_master": {
            "pillar": "day", "stem": dm_row["stem"], "element": dm_row["element"],
            "root_strength": dm_row["root_strength"], "coordinate_code": dm_row["coordinate_code"],
            "has_root": dm_row["has_root"], "has_major_root": dm_row["has_major_root"],
            "no_root": dm_row["coordinate_code"] == "NO_ROOT",
            "light_root_only": dm_row["coordinate_code"] == "LIGHT_ROOT_ONLY",
            "root_count": dm_row["root_count"], "major_root_count": dm_row["major_root_count"],
            "connected_branches": dm_row["connected_branches"],
            "root_coordinates": dm_row["root_coordinates"],
        },
        "summary": {
            "stem_total": len(stems_rows),
            "rooted_stems": sum(1 for r in stems_rows if r["has_root"]),
            "major_rooted_stems": sum(1 for r in stems_rows if r["has_major_root"]),
            "light_root_only_stems": sum(1 for r in stems_rows if r["coordinate_code"] == "LIGHT_ROOT_ONLY"),
            "no_root_stems": sum(1 for r in stems_rows if r["coordinate_code"] in ("NO_ROOT", "NO_ROOT_VIRTUAL_STEM")),
            "day_master_no_root": dm_row["coordinate_code"] == "NO_ROOT",
            "day_master_light_root_only": dm_row["coordinate_code"] == "LIGHT_ROOT_ONLY",
            "all_consistent_with_v01_tonggen": all(r["consistent_with_v01_tonggen"] for r in stems_rows),
        },
        "definitions": {
            "ROOTED_MAJOR": "본기(정기)·장생·건록·제왕 등 重根 연결이 1개 이상",
            "LIGHT_ROOT_ONLY": "중기·여기·같은 오행 연결(輕根)만 있고 重根 연결은 없음",
            "NO_ROOT": "일간이 어느 지지 지장간에도 같은 글자·같은 오행으로 연결되지 않음",
            "NO_ROOT_VIRTUAL_STEM": "일간 외 천간이 지지 지장간에 전혀 연결되지 않음(虛透)",
        },
        "interpretation_notes": notes_for(["LIGHT_ROOT_ONLY"]),
        "interpretation_rule": INTERPRETATION_RULE,
        "basis": "v0.2-core 명세 §4-1 통근 지도 — 4천간(3주 3천간) × 4지지(3지지) 셀 단위 본기·중기·여기 연결. 판정 규칙은 v0.1 hidden_stems.tonggen 과 동일.",
    }
