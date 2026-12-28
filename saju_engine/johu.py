# -*- coding: utf-8 -*-
"""조후(調候) — 궁통보감 120칸 lookup, 한난조습 점수, 3장(§3) 후보 분기 조건."""
import re

from .climate_correction import compute_climate_correction
from .constants import (
    BRANCHES, BRANCH_CLIMATE, BRANCH_ELEMENT, ELEM_HUM_DELTA, ELEM_TEMP_DELTA, HIDDEN_STEMS,
    HUM_KO, JOHU_RELIEF_DISCOUNT, LIFE_STAGE, MONTH_BRANCH_WEIGHT, MONTH_CLIMATE_BASE, ROLE_WEIGHT,
    SOIL_HUM_DELTA, SOIL_TEMP_DELTA, STEM_HUM_DELTA, STEMS, STEM_ELEMENT, TEMP_KO, YANGREN, GENERATES,
    ten_god, ten_god_group,
)
from .data_johu_table import JOHU_TABLE, SENSITIVE_CELLS


def visible_stems(pillars_block: dict) -> list:
    return [pillars_block[p]["stem"] for p in ("year", "month", "day", "hour") if pillars_block.get(p)]


def pillar_names(pillars_block: dict) -> list:
    return [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]


def lookup_johu(pillars_block: dict) -> dict:
    day_stem = pillars_block["day_master"]["stem"]
    month_branch = pillars_block["month"]["branch"]
    key = day_stem + month_branch
    cell = JOHU_TABLE[key]
    letters = cell["need_letters"]
    names = pillar_names(pillars_block)
    occ = {}
    for L in letters:
        vis = [p for p in names if pillars_block[p]["stem"] == L]
        hid = []
        for p in names:
            b = pillars_block[p]["branch"]
            if any(s == L for s, _, _ in HIDDEN_STEMS[b]):
                hid.append(f"{p}:{b}")
        occ[L] = {
            "visible": bool(vis), "hidden": bool(hid), "present": bool(vis or hid),
            "visible_positions": vis, "hidden_positions": hid,
            "element": STEM_ELEMENT[L],
        }
    sup_letters = []
    for ch in cell["support_raw"]:
        if ch in STEMS and ch not in sup_letters:
            sup_letters.append(ch)
    res = {
        "cell_key": key,
        "day_stem": day_stem,
        "month_branch": month_branch,
        "need_raw": cell["need_raw"],
        "need_letters": letters,
        "need_elements": [STEM_ELEMENT[x] for x in letters],
        "support_raw": cell["support_raw"],
        "support_letters": sup_letters,
        "note_raw": cell["note_raw"],
        "presence": occ,
        "primary_letter": letters[0] if letters else None,
        "primary_present": occ[letters[0]]["present"] if letters else False,
        "has_conditional_note": cell["has_conditional_note"],
        "sensitive_cell": bool(cell["sensitive_cell"]),
        "sensitive_no": cell["sensitive_no"],
        "sensitive_detail": SENSITIVE_CELLS.get(key),
        "basis": "궁통보감 120조후 기준표(2026년 12월 검수·교정본)의 원문을 먼저 따른다. 옛 판본끼리 표기가 갈리는 14칸은 두 표기를 함께 적는다.",
    }
    return res


def temp_label(x: float) -> str:
    if x <= -4.0:
        return "極寒"
    if x <= -2.2:
        return "寒"
    if x <= -0.8:
        return "偏寒"
    if x < 0.8:
        return "中和"
    if x < 2.2:
        return "偏暖"
    if x < 4.0:
        return "暖"
    return "燥熱"


def hum_label(x: float) -> str:
    if x <= -4.0:
        return "過燥"
    if x <= -2.0:
        return "燥"
    if x <= -0.6:
        return "偏燥"
    if x < 0.6:
        return "中和"
    if x < 2.0:
        return "偏濕"
    if x < 4.0:
        return "濕"
    return "過濕"


def _need_relief(pillars_block: dict, johu_lookup: dict = None) -> dict:
    """120조후 필요 글자 생존(투간·통근) 할인 계수 — 0..1.

    필요 글자가 원국에 겉으로 드러났거나(투간) 뿌리를 내리고 있으면(통근)
    그 글자가 원국 스스로의 '약'이 되어 극단 라벨을 덜어 준다.
    strength = 투간 0.5 + 통근 0.5×역할가중(정기 1.0·중기 0.6·여기 0.4).
    """
    if johu_lookup is None:
        try:
            johu_lookup = lookup_johu(pillars_block)
        except Exception:  # noqa: BLE001 — 표 밖 입력 방어
            johu_lookup = {}
    letters = johu_lookup.get("need_letters") or []
    pres = johu_lookup.get("presence") or {}
    items = []
    num = 0.0
    den = 0.0
    for i, letter in enumerate(letters):
        w = 1.0 if i == 0 else 0.6
        occ = pres.get(letter) or {}
        vis = bool(occ.get("visible"))
        best_role = 0.0
        for hp in (occ.get("hidden_positions") or []):
            if ":" not in str(hp):
                continue
            b = str(hp).split(":", 1)[1]
            for s, role, _ in HIDDEN_STEMS.get(b, []):
                if s == letter:
                    best_role = max(best_role, ROLE_WEIGHT.get(role, 0.4))
        strength = (0.5 if vis else 0.0) + (0.5 * best_role if best_role else 0.0)
        strength = max(0.0, min(1.0, round(strength, 2)))
        num += w * strength
        den += w
        items.append({"letter": letter, "weight": w, "visible": vis, "rooted": bool(best_role),
                      "root_weight": round(best_role, 2), "strength": strength})
    raw = round(num / den, 3) if den else 0.0
    factor = round(1.0 - JOHU_RELIEF_DISCOUNT * raw, 3)
    return {"raw": raw, "factor": factor, "discount": JOHU_RELIEF_DISCOUNT, "letters": items}


def temp_ko(label) -> str:
    """한자 온도 라벨(極寒 등) → 쉬운 말(한겨울처럼 아주 차가움). 표시 전용."""
    return TEMP_KO.get(str(label or ""), str(label or ""))


def hum_ko(label) -> str:
    """한자 습도 라벨(過濕 등) → 쉬운 말(장마처럼 물기 많음). 표시 전역."""
    return HUM_KO.get(str(label or ""), str(label or ""))


def state_label_ko(temp_label_value, hum_label_value) -> str:
    """'온도는 … · 습도는 …' 쉬운 상태 문장."""
    return "온도는 %s · 습도는 %s" % (temp_ko(temp_label_value), hum_ko(hum_label_value))


def natal_climate(pillars_block: dict, johu_lookup: dict = None) -> dict:
    month_branch = pillars_block["month"]["branch"]
    base = MONTH_CLIMATE_BASE[month_branch]
    temp = base["temp"]
    hum = base["hum"]
    breakdown = [{"source": "월지 기준", "key": month_branch, "temp": base["temp"], "hum": base["hum"]}]
    for p in pillar_names(pillars_block):
        st = pillars_block[p]["stem"]
        el = STEM_ELEMENT[st]
        dt, dh = ELEM_TEMP_DELTA[el], ELEM_HUM_DELTA[el] + STEM_HUM_DELTA.get(st, 0.0)
        if dt or dh:
            temp += dt
            hum += dh
            breakdown.append({"source": "천간", "pillar": p, "key": st, "element": el, "temp": dt, "hum": round(dh, 3)})
    for p in pillar_names(pillars_block):
        b = pillars_block[p]["branch"]
        mult = MONTH_BRANCH_WEIGHT if p == "month" else 1.0
        bt = 0.0
        bh = 0.0
        role_break = []
        for hstem, role, _ in HIDDEN_STEMS[b]:
            el = STEM_ELEMENT[hstem]
            w = ROLE_WEIGHT[role] * mult
            dt, dh = ELEM_TEMP_DELTA[el] * w, ELEM_HUM_DELTA[el] * w
            bt += dt
            bh += dh
            if dt or dh:
                role_break.append({"stem": hstem, "role": role, "element": el, "temp": round(dt, 3), "hum": round(dh, 3)})
        soil_t = SOIL_TEMP_DELTA.get(b, 0.0) * mult
        soil_h = SOIL_HUM_DELTA.get(b, 0.0) * mult
        bt += soil_t
        bh += soil_h
        temp += bt
        hum += bh
        breakdown.append({"source": "지지", "pillar": p, "key": b, "branch_weight": mult,
                          "hidden": role_break, "soil_temp": soil_t, "soil_hum": soil_h,
                          "temp": round(bt, 3), "hum": round(bh, 3)})
    relief = _need_relief(pillars_block, johu_lookup)
    # 120조후 필요 글자가 살아 있을수록 극단 라벨이 풀리게(생존 할인) — 원국 기준선에만 적용
    raw_temp = round(temp, 3)
    raw_hum = round(hum, 3)
    temp = temp * relief["factor"]
    hum = hum * relief["factor"]
    additive_temp = round(temp, 2)
    additive_hum = round(hum, 2)
    additive_tl, additive_hl = temp_label(additive_temp), hum_label(additive_hum)
    additive_extreme = (additive_temp <= -4.0 or additive_temp >= 4.0 or additive_hum <= -4.0 or additive_hum >= 4.0)
    additive = {
        "temp_score": additive_temp, "hum_score": additive_hum,
        "temp_label": additive_tl, "hum_label": additive_hl,
        "state_label": f"온도 {additive_tl} · 습도 {additive_hl}",
        "extreme": additive_extreme,
        "pre_relief": {"temp_score": round(raw_temp, 2), "hum_score": round(raw_hum, 2), "factor": relief["factor"]},
    }
    # 계절·연속 조열(未午戌)/한습(子亥丑) 군집 보정 — 단순 덧셈 + 상한, 근거 전부 영수증 노출
    corr = compute_climate_correction(pillars_block, additive)
    temp = round(additive_temp + corr["totals"]["temp_delta"], 2)
    hum = round(additive_hum + corr["totals"]["hum_delta"], 2)
    tl, hl = temp_label(temp), hum_label(hum)
    extreme = (temp <= -4.0 or temp >= 4.0 or hum <= -4.0 or hum >= 4.0)
    neutral_axes = []
    if additive_tl == "中和" and tl != "中和":
        neutral_axes.append("temp")
    if additive_hl == "中和" and hl != "中和":
        neutral_axes.append("hum")
    corr["flags"]["ADDITIVE_NEUTRAL_OVERRIDDEN"] = bool(neutral_axes)
    corr["additive_v01"] = additive
    corr["corrected"] = {
        "temp_score": temp, "hum_score": hum, "temp_label": tl, "hum_label": hl,
        "state_label": f"온도 {tl} · 습도 {hl}", "extreme": extreme,
    }
    corr["neutral_overridden_axes"] = neutral_axes
    return {
        "temp_score": temp,
        "hum_score": hum,
        "temp_label": tl,
        "hum_label": hl,
        "state_label": f"온도 {tl} · 습도 {hl}",
        "state_label_ko": state_label_ko(tl, hl),
        "extreme": extreme,
        "johu_priority_filter": extreme,
        "breakdown": breakdown,
        "relief": relief,
        "additive_v01": additive,
        "correction": corr,
        "coefficients_version": "v0.5.5.8-core — 월지 편중 완화(지장간 1.0배·기준선 축소)·온도/습도 축 직교화·120조후 필요 글자 생존 할인 + 계절·군집 보정(상한). 가중치·보정 내역 전부 영수증 공개",
        "season_context": BRANCH_CLIMATE[month_branch],
        "soil_counts": {
            "濕土_辰丑": sum(1 for p in pillar_names(pillars_block) if pillars_block[p]["branch"] in ("辰", "丑")),
            "燥土_未戌": sum(1 for p in pillar_names(pillars_block) if pillars_block[p]["branch"] in ("未", "戌")),
        },
        "note": "월지 계절 기준선에 원국 실제 분포(천간·지장간·사계토)를 누적하되, 120조후 필요 글자 생존(투간·통근) 할인을 먼저 적용한 뒤 계절·연속 조열/한습 군집 보정항(correction)을 상한과 함께 더한다.",
    }


def _all_hidden(pillars_block: dict):
    out = []
    for p in pillar_names(pillars_block):
        b = pillars_block[p]["branch"]
        for s, role, _ in HIDDEN_STEMS[b]:
            out.append({"pillar": p, "branch": b, "stem": s, "role": role, "element": STEM_ELEMENT[s], "ten_god": ten_god(pillars_block["day_master"]["stem"], s)})
    return out


def structure_conditions(pillars_block: dict, hidden_block: dict, inter_block: dict, johu_lookup: dict) -> dict:
    """2-hidden-stems §3의 예외·분기 조건을 기계 판정(후보 규칙 v0.1)."""
    dm = pillars_block["day_master"]["stem"]
    dm_el = STEM_ELEMENT[dm]
    month = pillars_block["month"]["branch"]
    branches = [pillars_block[p]["branch"] for p in pillar_names(pillars_block)]
    stems_all = visible_stems(pillars_block)
    other_stems = [pillars_block[p]["stem"] for p in pillar_names(pillars_block) if p != "day"]
    hid = _all_hidden(pillars_block)
    hid_stems = {h["stem"] for h in hid}
    hid_els = {h["element"] for h in hid}
    visible_set = set(stems_all)
    fire_letters = {"丙", "丁"}
    water_letters = {"壬", "癸"}
    fire_roots = bool(hid_stems & fire_letters)
    water_roots = bool(hid_stems & water_letters)
    fire_stems_visible = bool(set(other_stems) & fire_letters)  # 透干 = 일간 제외 연·월·시 천간
    water_stems_visible = bool(set(other_stems) & water_letters)
    winter = month in ("亥", "子", "丑")
    summer = month in ("巳", "午", "未")
    sanhe = inter_block["삼합"]
    sanhui = inter_block["삼회"]
    fire_ju = any(x["element"] == "火" for x in sanhe + sanhui)
    water_ju = any(x["element"] == "水" for x in sanhe + sanhui)
    n_zaotu = sum(1 for b in branches if b in ("未", "戌"))
    n_shitu = sum(1 for b in branches if b in ("辰", "丑"))
    dm_root = hidden_block["tonggen"]["day"]["root_strength"]
    has_yin_bijie = any(h["ten_god"] in ("정인", "편인", "비견", "겁재") for h in hid) or any(
        ten_god(dm, s) in ("정인", "편인", "비견", "겁재") for s in other_stems)
    has_guansha = any(h["ten_god"] in ("정관", "편관") for h in hid) or any(ten_god(dm, s) in ("정관", "편관") for s in other_stems)
    all_earth_stems = all(STEM_ELEMENT[s] == "土" for s in stems_all) and all(b in ("辰", "戌", "丑", "未") for b in branches)
    jia_ji_he = ("甲" in stems_all and "己" in stems_all) and ("甲" in (dm, *other_stems)) and ("己" in (dm, *other_stems))
    ji_tonggen = False
    for p in pillar_names(pillars_block):
        b = pillars_block[p]["branch"]
        if any(STEM_ELEMENT[s] == "土" for s, _, _ in HIDDEN_STEMS[b]) and "己" in hid_stems:
            ji_tonggen = True

    matched = []

    def add(cid, title, cond, note, status="원문에 근거한 갈래(적천수·자평진전의 조건)"):
        if cond:
            matched.append({"id": cid, "title": title, "matched": True, "status": status, "note": note})

    add("W-01", "겨울생 + 火局 成局 3字 全備", winter and fire_ju,
        "원문과 충돌하는 후보 규칙 — v0.5.5.8-core부터 목표를 뒤집지 않고 표지(참고)로만 남긴다(120표 원문 유지)", "참고 표지(목표 전환 폐지)")
    add("W-02", "겨울생 + 火 天干 透 + 四支 火根 無", winter and fire_stems_visible and not fire_roots,
        "원문과 충돌하는 후보 규칙 — 조후 필터를 끄지 않고 표지(참고)로만 남긴다", "참고 표지(목표 전환 폐지)")
    add("W-03", "겨울생 + 未·戌 2개 이상 + 火 有根", winter and n_zaotu >= 2 and fire_roots,
        "원문과 충돌하는 후보 규칙 — 목표를 바꾸지 않고 표지(참고)로만 남긴다", "참고 표지(목표 전환 폐지)")
    add("W-04", "겨울생 + 日主 無根 + 印·比劫 全無", winter and dm_root.startswith("無") and not has_yin_bijie,
        "從殺·從勢 후보 — 조후는 所從之神 기준으로 재정의(丁·子 「無比印이면 棄命從殺」)", "원문에 근거한 갈래(적천수·자평진전의 조건)")
    add("W-05", "丑월 + 滿局 土", month == "丑" and all_earth_stems,
        "從兒·順局 후보 — 丑中 辛金을 財로 씀(적천수 順局)", "원문에 근거한 갈래(적천수·자평진전의 조건)")
    add("W-06", "丑월 + 甲己 合 + 己土 通根", month == "丑" and jia_ji_he and ji_tonggen,
        "化土格 후보(적천수 假化)", "원문에 근거한 갈래(적천수·자평진전의 조건)")
    add("W-07", "겨울 丙火 子월(또는 壬 子월 陽刃·戊 子월)", (dm == "丙" and month == "子") or (dm == "壬" and month == "子" and YANGREN.get("壬") == "子") or (dm == "戊" and month == "子"),
        "원전 자체 반례: 丙·子 「冬至一陽生…壬水為最, 戊土佐之」 — '겨울=火' 표 대입 금지", "원전 명시")
    add("S-01", "여름생 + 水局 成局 3字 全備", summer and water_ju,
        "원문과 충돌하는 후보 규칙 — 목표를 바꾸지 않고 표지(참고)로만 남긴다", "참고 표지(목표 전환 폐지)")
    add("S-02", "여름생 + 辰·丑 2개 이상", summer and n_shitu >= 2,
        "원문과 충돌하는 후보 규칙 — 목표를 바꾸지 않고 표지(참고)로만 남긴다", "참고 표지(목표 전환 폐지)")
    add("S-03", "여름생 + 水 天干 透 + 水根 無", summer and water_stems_visible and not water_roots,
        "원문과 충돌하는 후보 규칙 — 조후 필터를 끄지 않고 표지(참고)로만 남긴다", "참고 표지(목표 전환 폐지)")
    if month == "未":
        jie_u = None
        try:
            jie_u = hidden_block["month_saryeong"]["elapsed_days_since_jie"]
        except Exception:
            jie_u = None
        add("S-04", "未월 下半月(대서 이후, 三伏生寒)", jie_u is not None and jie_u >= 15.0,
            "未월 火 조후 강도 하향, 水·金 需要 상승(「六月三伏生寒, 丁火退氣」)", "원문 명시 + 절기 깊이 분기")
    add("S-05", "巳월 + 水 用(庚金 水源 후보)", month == "巳" and any(e == "水" for e in johu_lookup["need_elements"]),
        "巳中 庚金(「庚金寄生, 因賴戊母」)이 水源 후보 — 透出·巳酉丑 成局이면 발현", "원문에 근거한 갈래(적천수·자평진전의 조건)")
    add("S-06", "丁火 日主 午월 建祿", dm == "丁" and month == "午",
        "조후(甲)보다 격국(庚·壬) 우선 — 「時歸建祿, 不宜亂用甲木」", "원전 명시")
    if n_shitu:
        add("E-01", f"젖은 흙(濕土) 辰·丑 {n_shitu}개", True,
            "晦火·蓄水·生金 — 여름생이면 냉각, 겨울생이면 濕 가중(土 자체는 水를 制하지 못함)", "적천수 「조습(燥濕)」 편에 원문으로 적힌 조건")
    if n_zaotu:
        add("E-02", f"마른 흙(燥土) 未·戌 {n_zaotu}개", True,
            "助火·制水·晦火 불가 — 겨울생이면 暖기, 여름생이면 燥 가중", "적천수 「조습(燥濕)」 편에 원문으로 적힌 조건")
    add("E-06", "丑월 寒濕土", month == "丑",
        "濕土+寒土 — 丙火 解凍이 1순위(未월 燥火와 정반대 처방)", "원문 명시(궁통보감)")
    if month in ("辰", "戌", "丑", "未"):
        transp = [h for h in hid if h["branch"] == month and h["pillar"] == "month" and h["stem"] in set(other_stems)]
        add("E-03", "四庫月 藏干 透干 여부", bool(transp),
            "透干한 藏干이 있으면 格으로 取用(不透不會이면 只以土論) — 透干 목록: " + (", ".join(sorted({h['stem'] for h in transp})) or "없음"), "원전 명시(자평진전 16)")
    # 虛透
    xu_tou = [p for p in pillar_names(pillars_block) if p != "day" and hidden_block["tonggen"][p]["root_strength"].startswith("無根")]
    add("R-01", "天干 虛透(四支에 藏干 無)", bool(xu_tou),
        "무력한 虛透 천간 — 格·用으로 세지 않음: " + (", ".join(f"{pillars_block[p]['stem']}({p})" for p in xu_tou) or "없음"), "원전 명시(삼명통회 看命口訣)")
    add("X-04", "陽刃格 (월지 羊刃)", YANGREN.get(dm) == month,
        "陽刃喜見七煞 — 「煞無刃不顯, 刃無煞不威」, 財鄕 忌冲起", "원전 명시(삼명통회 論陽刃)")
    add("X-05", "건록격(태어난 달의 땅 글자가 스스로의 자리에 선 틀)", LIFE_STAGE[dm]["건록"] == month,
        "月令建祿 — 財官 우선, 身再旺 忌", "원전 명시(삼명통회 論建祿)")
    # 化氣格 후보: 일간이 월·시·연간과 五合하고 化神이 월지 五行과 같음
    hua = None
    he_pair = None
    for s in other_stems:
        pair = dm + s if dm + s in ("甲己", "乙庚", "丙辛", "丁壬", "戊癸") else (s + dm if s + dm in ("甲己", "乙庚", "丙辛", "丁壬", "戊癸") else None)
        if pair:
            hua = {"甲己": "土", "乙庚": "金", "丙辛": "水", "丁壬": "木", "戊癸": "火"}[pair]
            he_pair = pair
            break
    add("X-06", "化氣格 후보 (日干 五合 + 化神 月令 得氣)", bool(hua) and BRANCH_ELEMENT[month] == hua,
        f"합 {he_pair} → 化神 {hua}, 월지 {month}({BRANCH_ELEMENT[month]}) — 「化得真者只論化」 化神 기준 판정 후보", "원전 명시(적천수 化象)")
    add("X-01", "從格 후보 (日主 無根 + 印·比劫 無根)", dm_root.startswith("無") and not has_yin_bijie,
        "從財·從殺·從兒 후보 — 從神 기준으로 조후 재정의, 최종 확정 아님", "원문에 근거한 갈래(적천수·자평진전의 조건)")
    add("X-03", "專旺 후보 (方局 全備 또는 氣勢 專一)", (dm_el in [x["element"] for x in sanhui + sanhe]) and not has_guansha,
        "曲直·炎上·稼穡·從革·潤下 후보 — 「可順而不可逆」, 剋制 조후 글자는 忌", "원문에 근거한 갈래(적천수·자평진전의 조건)")
    # R-07 冬火·夏水 日主 有根
    add("R-07", "冬火·夏水 日主 + 有根", ((winter and dm_el == "火") or (summer and dm_el == "水")) and not dm_root.startswith("無"),
        "有根이면 弱으로 보지 않음 — 「見夏水冬火, 不問有無通根, 便為之弱」은 謬(자평진전 六)", "원전 명시")

    # v0.5.5.8-core: 조후 목표 전환(override) 폐지 — 120표 원문 목표를 그대로 쓰고,
    #   기존 전환 규칙은 충돌 표지(johu_flag)로만 남긴다.
    flag = None
    ids = {m["id"] for m in matched}
    _flag_notes = {
        "W-01": "겨울생 火局 成局 — 120표 원문(겨울=火)과 충돌하는 후보 규칙이지만 목표는 바꾸지 않는다(표지).",
        "W-02": "겨울생 火 透 無根 — 원문과 충돌하는 후보 규칙 표지. 조후 목표는 120표 원문 그대로.",
        "W-03": "겨울생 未·戌 2+ 火 有根 — 원문과 충돌하는 후보 규칙 표지. 목표는 바꾸지 않는다.",
        "S-01": "여름생 水局 成局 — 참고 표지. 조후 목표는 120표 원문 그대로.",
        "S-02": "여름생 辰·丑 2+ — 참고 표지. 조후 목표는 120표 원문 그대로.",
        "S-03": "여름생 水 透 無根 — 참고 표지. 조후 목표는 120표 원문 그대로.",
    }
    for _cid in ("W-01", "W-02", "W-03", "S-01", "S-02", "S-03"):
        if _cid in ids:
            flag = {"code": _cid, "note": _flag_notes[_cid], "policy": "표지 전용 — 목표 오행은 120표 원문(three_axes.johu.effective_target_elements) 하나로 통일"}
            break

    return {
        "matched": matched,
        "matched_ids": sorted({m["id"] for m in matched}),
        "johu_target_override": None,
        "johu_flag": flag,
        "johu_flag_policy": "v0.5.5.8-core — 120표 원문과 충돌하던 목표 전환(override)은 폐지하고 표지(johu_flag)로만 남긴다. 목표 오행은 three_axes.johu.effective_target_elements 한 곳에서만 읽는다.",
        "status_note": "분기·우선순위·문턱은 연구 후보이며 v0.1은 '조건 해당 플래그'만 표시한다(최종 확정 아님).",
        "facts_used": {
            "winter": winter, "summer": summer, "fire_ju": fire_ju, "water_ju": water_ju,
            "fire_stems_visible": fire_stems_visible, "fire_roots": fire_roots,
            "water_stems_visible": water_stems_visible, "water_roots": water_roots,
            "n_zaotu": n_zaotu, "n_shitu": n_shitu, "dm_root": dm_root, "has_yin_bijie": has_yin_bijie,
        },
    }
