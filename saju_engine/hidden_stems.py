# -*- coding: utf-8 -*-
"""지장간 · 월률분야(사령) · 투간 · 통근 산출."""
from datetime import datetime

from .constants import (
    BRANCHES, HIDDEN_STEMS, HIDDEN_MAIN, HIDDEN_SENSITIVITY, LIFE_STAGE,
    STEMS, STEM_ELEMENT, ROLE_ORDER, ten_god,
)


def saryeong(month_branch: str, elapsed_days: float) -> dict:
    """월지 사령(司令) — 절입 후 경과 일수로 결정(현대 통설 30일 표)."""
    hidden = HIDDEN_STEMS[month_branch]
    total = sum(d for _, _, d in hidden)
    # 사령 구간
    cum = 0
    segments = []
    commander = hidden[-1][0]
    commander_role = hidden[-1][1]
    for stem, role, days in hidden:
        seg = {"stem": stem, "role": role, "from_day": round(cum, 2), "to_day": round(cum + days, 2)}
        segments.append(seg)
        if cum <= elapsed_days < cum + days:
            commander, commander_role = stem, role
        cum += days
    if elapsed_days < 0:
        commander, commander_role = hidden[0][0], hidden[0][1]
    if elapsed_days >= total:
        commander, commander_role = hidden[-1][0], hidden[-1][1]
    return {
        "month_branch": month_branch,
        "elapsed_days_since_jie": round(elapsed_days, 2),
        "table": "현대 통설(30일 기준): 생지 7·7·16 / 왕지 10·20(午만 丙10·己9·丁11) / 고지 9·3·18",
        "segments": segments,
        "total_days": total,
        "commander": commander,
        "commander_role": commander_role,
        "note": "일수 비례를 곧이곧대로 믿기보다 겉으로 드러났는지(투간)·뿌리내렸는지(통근)를 먼저 본다. 사령·일수는 태어난 달의 땅 글자(월지)에만 적용.",
    }


def _pillar_names(pillars_block: dict):
    return ["year", "month", "day", "hour"]


def build_hidden_analysis(pillars_block: dict, utc_primary: datetime, jie_start_utc, time_known: bool) -> dict:
    day_stem = pillars_block["day_master"]["stem"]
    names = [p for p in _pillar_names(pillars_block) if pillars_block.get(p)]
    branches = {p: pillars_block[p]["branch"] for p in names}
    stems = {p: pillars_block[p]["stem"] for p in names}

    if jie_start_utc is not None:
        elapsed = (utc_primary - jie_start_utc).total_seconds() / 86400.0
    else:
        elapsed = 0.0
    sr = saryeong(branches["month"], elapsed)
    if not time_known:
        sr["elapsed_days_uncertainty"] = "±0.5일(시간 미상) — 사령 천간이 경계 부근이면 조건부"
        sr["elapsed_range"] = [round(elapsed - 0.5, 2), round(elapsed + 0.5, 2)]
        lo = saryeong(branches["month"], elapsed - 0.5)["commander"]
        hi = saryeong(branches["month"], elapsed + 0.5)["commander"]
        sr["commander_candidates_by_time_range"] = sorted(set([lo, hi]), key=lambda s: STEMS.index(s))
        sr["commander_conditional"] = lo != hi

    # 지지별 지장간
    by_pillar = {}
    for p in names:
        b = branches[p]
        items = []
        for stem, role, days in HIDDEN_STEMS[b]:
            item = {
                "stem": stem, "element": STEM_ELEMENT[stem], "role": role, "ten_god": ten_god(day_stem, stem),
                "days": days if p == "month" else None,
                "days_applies": p == "month",
            }
            items.append(item)
        by_pillar[p] = {
            "branch": b, "branch_element": pillars_block[p]["branch_element"],
            "hidden": items, "main_qi": HIDDEN_MAIN[b],
            "sensitivity": HIDDEN_SENSITIVITY[b],
        }

    # 투간(透干): 지장간 글자가 다른 천간(연·월·시)에 드러남
    potential = []
    touchgan_list = []
    for p in names:
        b = branches[p]
        for stem, role, days in HIDDEN_STEMS[b]:
            transp = [q for q in ("year", "month", "hour") if q in stems and stems[q] == stem]
            same_dm = stems["day"] == stem
            status = "투간(顯)" if transp else "암장(伏)"
            item = {
                "pillar": p, "branch": b, "stem": stem, "role": role,
                "ten_god": ten_god(day_stem, stem), "status": status,
                "transparent_in": transp, "same_as_day_master": same_dm,
                "days": days if p == "month" else None,
                "saryeong_here": (p == "month" and sr["commander"] == stem),
                "awakening_waiting": (status == "암장(伏)"),
            }
            if p == "hour":
                item["note"] = "시지 숨은 글자도 잠재 인자로 명시(엔진 노트 §8) — 절대 버리지 않음"
            potential.append(item)
            if transp:
                touchgan_list.append({"pillar": p, "branch": b, "stem": stem, "role": role,
                                      "transparent_in": transp, "ten_god": ten_god(day_stem, stem)})

    # 통근(通根): 천간이 지지 지장간 같은 글자/오행을 받침
    tonggen = {}
    for p in names:
        st = stems[p]
        el = STEM_ELEMENT[st]
        roots = []
        for q in names:
            b = branches[q]
            for hstem, hrole, _ in HIDDEN_STEMS[b]:
                if hstem == st:
                    roots.append({"pillar": q, "branch": b, "hidden_stem": hstem, "role": hrole, "kind": "같은 글자", "strength": "重根" if hrole == "정기" else "輕根"})
                elif STEM_ELEMENT[hstem] == el:
                    roots.append({"pillar": q, "branch": b, "hidden_stem": hstem, "role": hrole, "kind": "같은 오행", "strength": "重根" if hrole == "정기" and HIDDEN_MAIN[b] == hstem else "輕根"})
        # 장생·건록·제왕 지지 보강 표시
        for r in roots:
            ls = LIFE_STAGE[st]
            if r["branch"] == ls["장생"]:
                r["life_stage"] = "장생"
                r["strength"] = "重根"
            elif r["branch"] == ls["건록"]:
                r["life_stage"] = "건록"
                r["strength"] = "重根"
            elif r["branch"] == ls["제왕"]:
                r["life_stage"] = "제왕"
                r["strength"] = "重根"
        if any(r["strength"] == "重根" for r in roots):
            root_strength = "重根"
        elif roots:
            root_strength = "輕根"
        else:
            root_strength = "無根(虛透)" if p != "day" else "無根"
        tonggen[p] = {"stem": st, "element": el, "ten_god": ten_god(day_stem, st) if p != "day" else "일간",
                      "roots": roots, "root_strength": root_strength}

    sensitive_branches = []
    for p in names:
        info = HIDDEN_SENSITIVITY[branches[p]]
        if info["sensitive"]:
            sensitive_branches.append({"pillar": p, "branch": branches[p], "issue": info["issue"],
                                       "table_default": info["table_default"], "alt": info["alt"]})

    return {
        "table": "현대 통설(30일 기준), 午 = 丙10·己9·丁11 기본",
        "table_sensitivity_rule": "3표(현대·연해·삼명)가 글자부터 다른 지지는 '표 민감 칸'으로 표시 — 어느 표를 쓰면 잠재 인자에서 빠지거나 들어오는지 병기(§1-5)",
        "by_pillar": by_pillar,
        "month_saryeong": sr,
        "touchgan": touchgan_list,
        "tonggen": tonggen,
        "potential_factors": potential,
        "sensitive_branches": sensitive_branches,
        "potential_count": len(potential),
        "hidden_awake_count": sum(1 for x in potential if x["status"] == "투간(顯)"),
        "hidden_waiting_count": sum(1 for x in potential if x["status"] == "암장(伏)"),
    }
