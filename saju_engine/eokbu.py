# -*- coding: utf-8 -*-
"""억부(抑扶) 축 — 일간 체급(신강/신약) 기계 판정 v0.1 (후보 문턱 공개)."""
from .constants import (
    CONTROLLED_BY, CONTROLS, GENERATED_BY, GENERATES, HIDDEN_STEMS, ROLE_WEIGHT,
    STEM_ELEMENT, STEM_YINYANG, STEMS, ten_god, ten_god_group,
)

STEM_WEIGHT = 1.0
POSITION_BRANCH_WEIGHT = {"year": 1.0, "month": 2.0, "day": 1.3, "hour": 1.1}
THRESHOLDS = {"태강": 0.68, "신강": 0.54, "중화_하한": 0.46, "신약_하한": 0.32}


def compute_eokbu(pillars_block: dict, hidden_block: dict, johu_lookup: dict) -> dict:
    dm = pillars_block["day_master"]["stem"]
    dm_el = STEM_ELEMENT[dm]
    support_els = [dm_el, GENERATED_BY[dm_el]]          # 비겁·인
    drain_els = [GENERATES[dm_el], CONTROLS[dm_el], CONTROLLED_BY[dm_el]]  # 식상·재·관살
    names = [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]

    support = 0.0
    drain = 0.0
    breakdown = []

    for p in names:
        if p == "day":
            continue
        st = pillars_block[p]["stem"]
        el = STEM_ELEMENT[st]
        side = "지지" if False else ("비겁·인(扶)" if el in support_els else "식상·재·관살(抑)")
        w = STEM_WEIGHT
        if el in support_els:
            support += w
        else:
            drain += w
        breakdown.append({"kind": "천간", "pillar": p, "char": st, "element": el, "ten_god": ten_god(dm, st),
                          "side": side, "weight": w})

    for p in names:
        b = pillars_block[p]["branch"]
        pw = POSITION_BRANCH_WEIGHT[p]
        for hstem, role, _ in HIDDEN_STEMS[b]:
            el = STEM_ELEMENT[hstem]
            w = round(ROLE_WEIGHT[role] * pw, 3)
            if el in support_els:
                support += w
            else:
                drain += w
            breakdown.append({"kind": "지지 지장간", "pillar": p, "branch": b, "char": hstem, "role": role,
                              "element": el, "ten_god": ten_god(dm, hstem),
                              "side": "비겁·인(扶)" if el in support_els else "식상·재·관살(抑)", "weight": w})

    total = support + drain
    ratio = support / total if total else 0.0
    if ratio >= THRESHOLDS["태강"]:
        strength = "태강"
    elif ratio >= THRESHOLDS["신강"]:
        strength = "신강"
    elif ratio > THRESHOLDS["중화_하한"]:
        strength = "중화"
    elif ratio > THRESHOLDS["신약_하한"]:
        strength = "신약"
    else:
        strength = "태약"

    month_branch = pillars_block["month"]["branch"]
    commander = hidden_block["month_saryeong"]["commander"]
    deukryeong = (STEM_ELEMENT[hidden_block["by_pillar"]["month"]["main_qi"]] in support_els) or (STEM_ELEMENT[commander] in support_els)
    day_tg = hidden_block["tonggen"]["day"]
    heavy_roots = [r for r in day_tg["roots"] if r["strength"] == "重根"]
    light_roots = [r for r in day_tg["roots"] if r["strength"] == "輕根"]

    if strength in ("신강", "태강"):
        yong_els = [GENERATES[dm_el], CONTROLS[dm_el], CONTROLLED_BY[dm_el]]
        heeshin = yong_els
        gisin = [dm_el, GENERATED_BY[dm_el]]
        yong_note = "신강 — 넘치면 덜고(洩·傷·財·官殺) 약화 방향"
    elif strength in ("신약", "태약"):
        yong_els = [GENERATED_BY[dm_el], dm_el]
        heeshin = yong_els
        gisin = [GENERATES[dm_el], CONTROLS[dm_el], CONTROLLED_BY[dm_el]]
        yong_note = "신약 — 모자라면 돕는다(印·比劫) 보강 방향"
    else:
        yong_els = list(johu_lookup["need_elements"])
        heeshin = yong_els
        gisin = []
        yong_note = "중화 — 억부 단독 용신 생략, 조후 필요 오행을 참고로 병기"

    notes = []
    same_el_other_stems = [p for p in names if p != "day" and STEM_ELEMENT[pillars_block[p]["stem"]] == dm_el]
    if len(same_el_other_stems) >= 2 and len(heavy_roots) <= 1:
        notes.append({"id": "R-02", "text": "干多不如根重 — 같은 오행 천간이 여러 개라도 지지 重根 1개가 이긴다(자평진전 六)."})
    if deukryeong:
        notes.append({"id": "득령", "text": f"월지 {month_branch} 본기/사령({commander})이 일간을 돕는 방향 — 得令."})
    else:
        notes.append({"id": "실령", "text": f"월지 {month_branch} 본기/사령({commander})이 일간을 돕지 않음 — 失令(단, 통근 여부 우선)."})
    if len(same_el_other_stems) >= 1 or heavy_roots:
        pass

    # v0.5.5.8-core(F-14): 신강 3오행 나열의 변별력 보강 — 원국에 실제로 있는 오행을 앞세워 대표 용신 1개를 함께 낸다.
    _present_els = {STEM_ELEMENT[pillars_block[p]["stem"]] for p in names}
    for p in names:
        for _s_, _role, _d_ in HIDDEN_STEMS[pillars_block[p]["branch"]]:
            _present_els.add(STEM_ELEMENT[_s_])
    primary_yong = next((e for e in yong_els if e in _present_els), yong_els[0] if yong_els else None)
    return {
        "primary_yong_element": primary_yong,
        "day_master": dm,
        "day_master_element": dm_el,
        "support_weight": round(support, 2),
        "drain_weight": round(drain, 2),
        "total_weight": round(total, 2),
        "support_ratio": round(ratio, 4),
        "score_100": round(ratio * 100, 1),
        "strength": strength,
        "deukryeong": deukryeong,
        "root": {
            "root_strength": day_tg["root_strength"],
            "heavy_root_count": len(heavy_roots),
            "light_root_count": len(light_roots),
            "roots": day_tg["roots"],
        },
        "yong_elements": yong_els,
        "heeshin_elements": heeshin,
        "gisin_elements": gisin,
        "yong_note": yong_note,
        "notes": notes,
        "breakdown": breakdown,
        "thresholds": THRESHOLDS,
        "basis": "v0.1 기계 판정(천간 1.0·지지 지장간 역할가중×자리 가중: 월 2.0·일 1.3·시 1.1·연 1.0). 문턱은 후보값이며 영수증에 공개.",
        "strength_definitions": {
            "태강": "support_ratio ≥ 0.68", "신강": "≥ 0.54", "중화": "0.46 < ratio < 0.54",
            "신약": "0.32 < ratio ≤ 0.46", "태약": "≤ 0.32",
        },
    }
