# -*- coding: utf-8 -*-
"""격국(格局) 축 — 월령 기반 투간·사령·상신·성패 참고 판정."""
from .constants import (
    BRANCH_ELEMENT, CONTROLLED_BY, CONTROLS, GENERATES, GENERATED_BY, HIDDEN_STEMS, LIFE_STAGE,
    STEM_ELEMENT, YANGREN, ten_god, ten_god_group,
)

GROUP_OF_TG = {
    "비견": "비겁", "겁재": "비겁", "식신": "식상", "상관": "식상",
    "정재": "재", "편재": "재", "정관": "관살", "편관": "관살", "정인": "인", "편인": "인",
}

ROLE_RULES = {
    "정관": {"heeshin": [("재", "財生官"), ("인", "印護官")], "gisin": [("식상", "傷官破格")]},
    "편관": {"heeshin": [("식상", "食神制殺"), ("인", "印化殺")], "gisin": [("재", "財生殺")]},
    "정재": {"heeshin": [("식상", "食傷生財"), ("관살", "官護財")], "gisin": [("비겁", "比劫奪財")]},
    "편재": {"heeshin": [("식상", "食傷生財"), ("관살", "官護財")], "gisin": [("비겁", "比劫奪財")]},
    "정인": {"heeshin": [("관살", "官殺生印"), ("비겁", "比劫幫身")], "gisin": [("재", "財破印")]},
    "편인": {"heeshin": [("관살", "官殺生印"), ("비겁", "比劫幫身")], "gisin": [("재", "財破印"), ("식신", "梟神奪食")]},
    "식신": {"heeshin": [("재", "食神生財")], "gisin": [("편인", "梟神奪食")]},
    "상관": {"heeshin": [("재", "傷官生財"), ("인", "印")], "gisin": [("정관", "傷官見官")]},
    "건록": {"heeshin": [("관살", "官殺"), ("재", "財"), ("식상", "食傷")], "gisin": [("비겁", "比劫過旺")]},
    "양인": {"heeshin": [("관살", "七殺制刃"), ("재", "財")], "gisin": [("비겁", "比劫過旺")]},
}


def _group_elements(dm_el: str) -> dict:
    return {
        "비겁": [dm_el], "식상": [GENERATES[dm_el]], "재": [CONTROLS[dm_el]],
        "관살": [CONTROLLED_BY[dm_el]], "인": [GENERATED_BY[dm_el]],
    }


def _natal_chars(pillars_block: dict):
    names = [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]
    dm = pillars_block["day_master"]["stem"]
    vis = []
    for p in names:
        if p == "day":
            continue
        vis.append({"pillar": p, "char": pillars_block[p]["stem"], "element": STEM_ELEMENT[pillars_block[p]["stem"]], "ten_god": ten_god(dm, pillars_block[p]["stem"]), "source": "천간"})
    hid = []
    for p in names:
        b = pillars_block[p]["branch"]
        for s, role, _ in HIDDEN_STEMS[b]:
            hid.append({"pillar": p, "branch": b, "char": s, "role": role, "element": STEM_ELEMENT[s], "ten_god": ten_god(dm, s), "source": "지장간"})
    return vis, hid


def compute_gyeokguk(pillars_block: dict, hidden_block: dict) -> dict:
    dm = pillars_block["day_master"]["stem"]
    dm_el = STEM_ELEMENT[dm]
    month_branch = pillars_block["month"]["branch"]
    month_hidden = HIDDEN_STEMS[month_branch]
    other_stems = [pillars_block[p]["stem"] for p in ("year", "month", "hour") if pillars_block.get(p)]
    commander = hidden_block["month_saryeong"]["commander"]
    role_rank = {"정기": 3, "중기": 2, "여기": 1}

    transparent = [{"stem": s, "role": r, "ten_god": ten_god(dm, s), "rank": role_rank[r]} for s, r, _ in month_hidden if s in other_stems]
    transparent.sort(key=lambda x: (-x["rank"], 0 if x["stem"] == commander else 1))

    transparent_any = [{"stem": s, "role": r, "ten_god": ten_god(dm, s)} for s, r, _ in month_hidden if s in other_stems]

    main_qi = month_hidden[-1][0]
    main_tg = ten_god(dm, main_qi)

    if LIFE_STAGE[dm]["건록"] == month_branch:
        geuk_tg = "비견" if False else ten_god(dm, main_qi)
        geuk_key = "건록"
        name = "건록격"
        chosen = {"stem": main_qi, "role": "정기", "ten_god": geuk_tg, "basis": "월지가 일간의 祿(建祿)"}
    elif YANGREN.get(dm) == month_branch:
        geuk_key = "양인"
        geuk_tg = ten_god(dm, main_qi)
        name = "양인격"
        chosen = {"stem": main_qi, "role": "정기", "ten_god": geuk_tg, "basis": "월지가 일간의 羊刃(陽刃)"}
    elif month_branch in ("辰", "戌", "丑", "未"):
        if transparent:
            t = transparent[0]
            geuk_tg = t["ten_god"]
            geuk_key = geuk_tg
            name = f"잡기{geuk_tg}격"
            chosen = {"stem": t["stem"], "role": t["role"], "ten_god": geuk_tg, "basis": "四庫月 藏干 透干 取用"}
        else:
            geuk_tg = main_tg
            geuk_key = geuk_tg
            name = "잡기격(只以土論)"
            chosen = {"stem": main_qi, "role": "정기", "ten_god": geuk_tg, "basis": "透干·會支 없음 — 只以土論(藏干 微弱)"}
    else:
        if transparent:
            # 사령 천간이 투간했으면 우선, 아니면 역할 순
            cand = [t for t in transparent if t["stem"] == commander]
            t = cand[0] if cand else transparent[0]
            geuk_tg = t["ten_god"]
            geuk_key = geuk_tg
            name = f"{geuk_tg}격"
            chosen = {"stem": t["stem"], "role": t["role"], "ten_god": geuk_tg, "basis": "월지 藏干 透干 取用" + ("(사령 천간)" if t["stem"] == commander else "")}
        else:
            geuk_tg = main_tg
            geuk_key = geuk_tg
            name = f"{geuk_tg}격"
            chosen = {"stem": main_qi, "role": "정기", "ten_god": geuk_tg, "basis": "월지 本氣(透干 없음 — 本氣 기준)"}

    # v0.5.5.8-core(F-06): 월지가 日干의 건록/양인이 아닌데 透干 비견·겁재를 건록격·양인격으로 개명하지 않는다.
    #   建祿格은 月令이 日主의 祿(庚이면 申)인 경우뿐 — 아니면 透干 그대로 비견격·겁재격(월겁격)으로 두고
    #   本氣 기준 격국을 함께 병기한다.
    main_basis_name = ("잡기" + main_tg + "격") if month_branch in ("辰", "戌", "丑", "未") else (main_tg + "격")
    if geuk_key not in ROLE_RULES:
        if geuk_tg == "비견":
            geuk_key, name = "비견", "비견격(透干 비견 · 건록 아님)"
        elif geuk_tg == "겁재":
            geuk_key, name = "겁재", "겁재격(월겁격 · 透干 겁재)"

    rules = ROLE_RULES.get(geuk_key)
    if rules is None:
        rules = ROLE_RULES.get("건록" if geuk_tg == "비견" else "양인", {"heeshin": [], "gisin": []})
    grp_els = _group_elements(dm_el)
    vis, hid = _natal_chars(pillars_block)
    all_chars = vis + hid

    def group_presence(group: str, tg_filter=None):
        els = grp_els[group]
        ev = []
        for c in all_chars:
            if c["element"] not in els:
                continue
            if tg_filter and c["ten_god"] != tg_filter:
                continue
            ev.append({"char": c["char"], "pillar": c["pillar"], "source": c["source"], "ten_god": c["ten_god"], "role": c.get("role", "")})
        strong = any(e["source"] == "천간" or e.get("role") in ("정기", "중기") for e in ev)
        return {"group": group, "present": bool(ev), "strong": strong, "evidence": ev[:10], "count": len(ev)}

    heeshin = []
    for grp, why in rules.get("heeshin", []):
        p = group_presence(grp)
        heeshin.append({"group": grp, "elements": grp_els[grp], "role": why, **p})
    gisin = []
    for spec in rules.get("gisin", []):
        grp, why = spec
        if grp in ("편인", "정관", "식신"):
            base_grp = GROUP_OF_TG[grp]
            p = group_presence(base_grp, tg_filter=grp)
        else:
            base_grp = grp
            p = group_presence(base_grp)
        p["group"] = grp
        gisin.append({"elements": grp_els[base_grp], "role": why, **p})

    heeshin_present = any(h["present"] for h in heeshin)
    gisin_present = any(g["present"] for g in gisin)
    if gisin_present and not heeshin_present:
        assessment = "破格要素 우세 — 상신(相神) 미출현, 격이 견디기 어려운 구조(참고 판정)"
    elif gisin_present and heeshin_present:
        assessment = "成格·破格 요소 공존 — 상신 작동 여부·운에서의 제어에 따라 갈림(참고 판정)"
    elif heeshin_present and not gisin_present:
        assessment = "成格 요소 충족 — 상신 존재, 忌神 뚜렷이 없음(참고 판정)"
    else:
        assessment = "상신·기신 모두 뚜렷이 출현하지 않음 — 중립(참고 판정)"

    return {
        "structure_name": name,
        "geuk_key": geuk_key,
        "geuk_ten_god": geuk_tg,
        "chosen": chosen,
        "month_branch": month_branch,
        "month_role": BRANCH_ELEMENT[month_branch],
        "commander": commander,
        "main_qi_structure": main_basis_name,
        "name_note": ("월지가 일간의 건록·양인이 아니므로 透干 비견·겁재를 건록격·양인격으로 부르지 않는다 — 透干 이름과 本氣 기준 격국(%s)을 함께 병기" % main_basis_name) if geuk_key in ("비견", "겁재") else "",
        "transparent": transparent_any,
        "transparent_chosen": chosen["stem"] if chosen["basis"].startswith("월지 藏干 透干") or chosen["basis"].startswith("四庫月") else None,
        "heeshin": heeshin,
        "gisin": gisin,
        "heeshin_present": heeshin_present,
        "gisin_present": gisin_present,
        "success_factors": assessment,
        "basis": "자평진전 월령 用神(투간·사령) 기준. v0.1은 구조·상신·忌 존재 여부까지만 기계 판정하며 성패 최종 확정은 블라인드 채점 대상.",
    }


def synthesize_three_axes(johu_lookup: dict, johu_climate: dict, conditions: dict, eokbu_res: dict, gyeok_res: dict) -> dict:
    """조후·억부·격국 3축을 합치지 않고 분리 표시 + 충돌 여부·갈린 이유 병기.

    v0.5.5.8-core: 조후 목표는 항상 궁통보감 120표 원문(johu_lookup.need_elements) 하나로 통일한다.
    (120표 원문과 충돌하던 override는 폐지하고 johu_flag 표지로만 남긴다.)
    """
    johu_els = list(johu_lookup["need_elements"])
    flag = conditions.get("johu_flag")
    johu_target = johu_els
    eokbu_yong = list(eokbu_res["yong_elements"])
    gyeok_heeshin_groups = [h["group"] for h in gyeok_res["heeshin"]]
    gyeok_els = []
    for h in gyeok_res["heeshin"]:
        for e in h["elements"]:
            if e not in gyeok_els:
                gyeok_els.append(e)

    def inter(a, b):
        return [x for x in a if x in b]

    j_e = inter(johu_target, eokbu_yong)
    j_g = inter(johu_target, gyeok_els)
    e_g = inter(eokbu_yong, gyeok_els)

    if johu_climate["extreme"]:
        conflict_level = "온도·습도 극단 — 조후 균형을 첫 번째 기준으로 먼저 본다"
        resolution = "기준을 세우는 순서: 외격 검사 → 극단 한난조습이면 조후 1순위 → 월령 격국 → 억부. 세 기준은 합치지 않고 나란히 적는다."
    elif j_e or j_g or e_g:
        conflict_level = "부분 일치(견해 겹침 있음)"
        resolution = "기준을 세우는 순서(격국 → 억부)로 참고하되 세 기준 병기·갈린 이유 기록. 우선순위는 아직 연구안이며 검증용 명식으로 채점 예정."
    else:
        conflict_level = "세 기준이 서로 어긋남(교집합 없음)"
        resolution = "충돌 기록 + 갈린 이유 명시 + 양쪽 출처 병기. 한쪽으로 흐리지 않는다."

    return {
        "johu": {
            "axis": "조후(궁통보감)",
            "need_letters": johu_lookup["need_letters"],
            "need_elements": johu_els,
            "effective_target_elements": johu_target,
            "target_override": None,
            "johu_flag": flag,
            "climate_state": johu_climate["state_label"],
            "extreme_filter": johu_climate["johu_priority_filter"],
            "primary_present": johu_lookup["primary_present"],
            "reason": f"일간 {johu_lookup['day_stem']} · 월지 {johu_lookup['month_branch']} 칸: {johu_lookup['need_raw']}"
                      + (f" (참고 표지 {flag['code']} — 목표는 원문 그대로)" if flag else ""),
            "source": "궁통보감 120조후 기준표(원문 우선)",
        },
        "eokbu": {
            "axis": "억부(적천수)",
            "strength": eokbu_res["strength"],
            "support_ratio": eokbu_res["support_ratio"],
            "yong_elements": eokbu_yong,
            "primary_yong_element": eokbu_res.get("primary_yong_element"),
            "reason": "나를 받쳐 주는 땅 글자 힘(지지도) %.1f%%(%s), 달의 기운을 받았는지(득령)는 %s, 뿌리(통근)는 %s" % (
                eokbu_res["support_ratio"] * 100, eokbu_res["strength"],
                "예" if eokbu_res["deukryeong"] else "아니요",
                {"重根": "굵은 뿌리", "輕根": "가는 뿌리", "無根": "뿌리 없음"}.get(eokbu_res["root"]["root_strength"], eokbu_res["root"]["root_strength"])),
            "source": "적천수 억부·통근 輕重",
        },
        "gyeokguk": {
            "axis": "격국(자평진전)",
            "structure": gyeok_res["structure_name"],
            "main_qi_structure": gyeok_res.get("main_qi_structure"),
            "name_note": gyeok_res.get("name_note") or "",
            "heeshin_groups": gyeok_heeshin_groups,
            "heeshin_elements": gyeok_els,
            "gisin_present": gyeok_res["gisin_present"],
            "reason": f"월지 {gyeok_res['month_branch']} · 사령 {gyeok_res['commander']} · {gyeok_res['chosen']['basis']} → {gyeok_res['structure_name']}",
            "source": "자평진전 월령 用神",
        },
        "agreement": {
            "johu∩eokbu": j_e, "johu∩gyeokguk": j_g, "eokbu∩gyeokguk": e_g,
        },
        "conflict_level": conflict_level,
        "resolution_rule": resolution,
        "axes_not_merged": True,
        "priority_ladder_status": "기준을 세우는 순서는 아직 연구안 — 검증용 명식 10~20개를 가려 채점한 뒤 확정 예정",
    }
