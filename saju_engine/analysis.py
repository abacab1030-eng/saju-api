# -*- coding: utf-8 -*-
"""출구 구조 · 반대 무게추 1줄 · 경고 플래그 (모두 원국 영수증 근거만 사용)."""
from .constants import (
    BRANCHES, BRANCH_ELEMENT, CONTROLS, ELEMENTS, GENERATES, GENERATED_BY, HIDDEN_STEMS, HIDDEN_MAIN,
    LIFE_STAGE, ROLE_WEIGHT, STEMS, STEM_ELEMENT, ten_god, ten_god_group,
)


def _presence_index(pillars_block: dict) -> dict:
    """글자별 원국 실재 위치(천간·지장간) 인덱스."""
    names = [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]
    idx = {}
    for p in names:
        if p != "day":  # 일간은 판정 주체이므로 출구·반대 무게추 근거에서 제외
            st = pillars_block[p]["stem"]
            idx.setdefault(st, []).append({"pillar": p, "source": "천간", "role": None, "branch": None, "weight": 2.0})
        b = pillars_block[p]["branch"]
        mult = 1.3 if p == "month" else 1.0
        for hstem, role, _ in HIDDEN_STEMS[b]:
            idx.setdefault(hstem, []).append({
                "pillar": p, "source": "지장간", "role": role, "branch": b,
                "weight": round(ROLE_WEIGHT[role] * mult, 3),
            })
    return idx


def _element_weight(presence: dict) -> dict:
    w = {e: 0.0 for e in ELEMENTS}
    for letter, locs in presence.items():
        el = STEM_ELEMENT[letter]
        for loc in locs:
            w[el] += loc["weight"]
    return {k: round(v, 2) for k, v in w.items()}


def _representative_letter(presence: dict, element: str):
    """해당 오행으로 원국에 있는 글자 중 가장 강한 것(가중치 우선, 동률은 STEMS 순)."""
    best = None
    for letter in STEMS:
        if STEM_ELEMENT[letter] != element or letter not in presence:
            continue
        w = sum(l["weight"] for l in presence[letter])
        cand = (w, -STEMS.index(letter), letter)
        if best is None or cand > best:
            best = cand
    return best[2] if best else None


def _describe_locations(letter: str, locs: list) -> str:
    parts = []
    ko = {"year": "연", "month": "월", "day": "일", "hour": "시"}
    for l in locs:
        if l["source"] == "천간":
            parts.append(f"{ko[l['pillar']]}간 {letter}")
        else:
            is_life = LIFE_STAGE.get(letter, {}).get("장생") == l["branch"]
            extra = "·長生 지지" if is_life else ""
            parts.append(f"{l['branch']} 속 {letter}({l['role']}{extra})")
    return ", ".join(parts)


def compute_exit_structure(pillars_block: dict, hidden_block: dict, johu_lookup: dict,
                           conditions: dict, eokbu_res: dict, gyeok_res: dict) -> dict:
    presence = _presence_index(pillars_block)
    johu_flag = conditions.get("johu_flag") or {}
    need_letters = list(johu_lookup["need_letters"])
    need_elements = [STEM_ELEMENT[l] for l in need_letters]
    # v0.5.5.8-core: 조후 목표 전환(override) 폐지 — 120표 원문 필요 글자만 출구로 본다.
    target_override_els = []

    paths = []
    used_letters = set()
    used_elements = set()

    def add_path(letter, role):
        if letter in used_letters:
            return
        locs = presence.get(letter, [])
        if not locs:
            return
        w = round(sum(l["weight"] for l in locs), 2)
        paths.append({
            "letter": letter, "element": STEM_ELEMENT[letter], "role": role,
            "locations": [{"pillar": l["pillar"], "source": l["source"], "role": l["role"], "branch": l["branch"]} for l in locs],
            "description": _describe_locations(letter, locs),
            "presence_weight": w,
            "visible": any(l["source"] == "천간" for l in locs),
            "only_hidden": all(l["source"] == "지장간" for l in locs),
        })
        used_letters.add(letter)
        used_elements.add(STEM_ELEMENT[letter])

    for L in need_letters:
        add_path(L, "조후 필요 글자(궁통보감)")
    for E in target_override_els:
        if E not in used_elements:
            rep = _representative_letter(presence, E)
            if rep:
                add_path(rep, "조후 목표 전환(참고)")
    for E in eokbu_res["yong_elements"]:
        if E not in used_elements:
            rep = _representative_letter(presence, E)
            if rep:
                add_path(rep, "억부 용신 오행")

    # 通關 다리: 가장 강한 오행(또는 忌神)과 조후 필요 오행 사이를 잇는 生의 중간 오행
    ew = _element_weight(presence)
    needed_el = target_override_els[0] if target_override_els else (need_elements[0] if need_elements else None)
    dom_candidates = [e for e in ew if e != needed_el and (CONTROLS[e] == needed_el or e in (eokbu_res["gisin_elements"] or []))]
    dom_el = max(dom_candidates, key=lambda e: ew[e]) if dom_candidates else max((e for e in ew if e != needed_el), key=lambda e: ew[e], default=None)
    bridge_el = None
    if needed_el and dom_el and GENERATES[GENERATES[dom_el]] == needed_el:
        bridge_el = GENERATES[dom_el]
    bridge_present = False
    bridge_letters = []
    if bridge_el:
        bridge_letters = [l for l in STEMS if STEM_ELEMENT[l] == bridge_el and l in presence]
        bridge_present = bool(bridge_letters)

    exit_count = len(paths)
    only_hidden_single = exit_count == 1 and paths[0]["only_hidden"]
    if exit_count == 0:
        stype = "출구 없음(분산·한 줄 다리·외통수 미성립)"
        fragility = "최상(균형 출구 부재 — 별도 경고)"
    elif bridge_present and exit_count <= 2:
        stype = "한 줄 다리형"
        fragility = "중간(다리가 막히면 전체 순환 흔들림)"
    elif exit_count == 1:
        stype = "외통수형(숨은 글자 1곳)" if only_hidden_single else "외통수형"
        fragility = "높음(출구 1곳 의존 — 대운·세운이 그 출구를 건드릴 때만 크게 전환)"
    elif exit_count >= 3:
        stype = "분산형"
        fragility = "낮음(출구 여러 곳 — 한쪽 막혀도 우회 가능)"
    else:
        stype = "분산형(2출구)"
        fragility = "중간(출구 2곳)"

    return {
        "type": stype,
        "exit_count": exit_count,
        "exits": paths,
        "bridge": {
            "element": bridge_el, "present": bridge_present,
            "letters": bridge_letters,
            "from_dominant": dom_el, "needed_element": needed_el,
            "note": "通關 다리 = 旺한 오행과 조후 필요 오행 사이를 生으로 잇는 중간 오행" if bridge_el else "이 구조에서는 通關 다리 성립 조건이 뚜렷하지 않음",
        },
        "fragility": fragility,
        "element_weights": ew,
        "definitions": {
            "분산형": "온도·균형을 잡아 주는 출구가 여러 곳에 퍼져 한쪽이 막혀도 다른 길로 돌아갈 수 있음",
            "한 줄 다리형": "극단 기운 사이를 특정 오행·글자(다리)가 이어 줌 — 다리 살아 있으면 집중력 크고, 막히면 전체 순환 흔들림",
            "외통수형": "균형 출구가 단 1곳(또는 숨은 글자 1곳)뿐 — 운·외부 조건이 정확히 그 출구를 건드릴 때만 크게 전환",
        },
        "basis": "v0.1 규칙(후보): 조후 필요 글자·목표 전환 오행·억부 용신 오행이 원국(겉+속)에 실재하는 경로 수 + 通關 다리 유무. 최종 확정 아님.",
    }


def _strength_opposite_evidence(pillars_block: dict, presence: dict, eokbu_res: dict):
    dm = pillars_block["day_master"]["stem"]
    dm_el = STEM_ELEMENT[dm]
    strength = eokbu_res["strength"]
    # 일간 자체는 presence에서 제외되어 있다(dm_el 반대 근거는 印·비겁·관살 등 주변 글자로만 찾는다).
    if strength in ("신강", "태강"):
        els = [GENERATES[dm_el], CONTROLS[dm_el], next(e for e in ELEMENTS if CONTROLS[e] == dm_el)]
        label = "신강 구도"
    elif strength in ("신약", "태약"):
        els = [GENERATED_BY[dm_el], dm_el]
        label = "신약 구도"
    else:
        return None
    best = None
    for e in els:
        rep = _representative_letter(presence, e)
        if rep:
            w = sum(l["weight"] for l in presence[rep])
            cand = (w, -STEMS.index(rep), rep, e)
            if best is None or cand > best:
                best = cand
    if best is None:
        return None
    letter = best[2]
    locs = presence[letter]
    return {"label": label, "letter": letter, "element": STEM_ELEMENT[letter],
            "description": _describe_locations(letter, locs)}


def compute_counterweight(pillars_block: dict, johu_lookup: dict, climate: dict, eokbu_res: dict) -> dict:
    presence = _presence_index(pillars_block)
    t, h = climate["temp_score"], climate["hum_score"]
    ti, hi = abs(t) / 4.2, abs(h) / 3.4
    if ti >= hi:
        direction = "寒" if t < 0 else ("暖" if t > 0 else "가운데")
        main_label = climate["temp_label"]
    else:
        direction = "濕" if h > 0 else "燥"
        main_label = climate["hum_label"]

    opposite_letters = []
    opposite_branches = []
    if direction == "寒":
        opposite_letters = ["丙", "丁"]
        opposite_branches = ["未", "戌"]
    elif direction == "暖":
        opposite_letters = ["壬", "癸"]
        opposite_branches = ["辰", "丑"]
    elif direction == "濕":
        opposite_branches = ["未", "戌"]
        opposite_letters = ["丙", "丁"]
    else:  # 燥
        opposite_letters = ["壬", "癸"]
        opposite_branches = ["辰", "丑"]

    candidates = []
    for L in opposite_letters:
        if L in presence:
            w = sum(l["weight"] for l in presence[L])
            # 長生 지지 가점 표현: branch가 그 글자의 장생이면 근거로 우선
            has_life = any(l["source"] == "지장간" and LIFE_STAGE.get(L, {}).get("장생") == l["branch"] for l in presence[L])
            candidates.append((w + (0.5 if has_life else 0), 0 if L in ("丙", "壬") else 1, L, presence[L], has_life))
    for b in opposite_branches:
        for p in ("year", "month", "day", "hour"):
            if pillars_block.get(p) and pillars_block[p]["branch"] == b:
                candidates.append((1.2, 5, None, [{"pillar": p, "source": "지지", "role": None, "branch": b, "weight": 1.2}], False))
    candidates.sort(key=lambda x: (-x[0], x[1]))

    climate_ev = None
    if candidates:
        w, _, L, locs, has_life = candidates[0]
        if L is not None:
            desc = _describe_locations(L, locs)
            if has_life and "長生 지지" not in desc:
                desc += "·長生 지지 생존"
            climate_ev = {"letter": L, "element": STEM_ELEMENT[L], "description": desc, "has_life_branch": has_life}
        else:
            b = locs[0]["branch"]
            climate_ev = {"letter": None, "element": BRANCH_ELEMENT[b], "description": f"{b}지지(사계토 반대 기운)", "has_life_branch": False}

    strength_ev = _strength_opposite_evidence(pillars_block, presence, eokbu_res)

    if climate_ev:
        cpart = f"원국이 {main_label} 쪽으로 기울어 보여도 {climate_ev['description']}도 반대 기운으로 살아 있고"
    else:
        cpart = f"원국에 {main_label} 반대 기운의 뚜렷한 근거가 없어 단정 금지(경계 표시)"
    if strength_ev:
        spart = f" {strength_ev['label']}에서도 {strength_ev['description']}도 반대 근거로 남아 있어 한쪽으로 단정할 수 없다."
    else:
        spart = " 억부는 중화권이라 힘의 기울기로 단정하지 않는다." if eokbu_res["strength"] == "중화" else "."
    line = cpart + spart

    return {
        "line": line,
        "main_direction": direction,
        "main_label": main_label,
        "climate_opposite_evidence": climate_ev,
        "strength_opposite_evidence": strength_ev,
        "basis": "원국(겉+속)에 실재하는 반대 방향 근거 1줄 의무 출력(§16 #3). 원국 밖 기억·추측 단어 미사용.",
    }


def compute_warnings(pillars_block: dict, hidden_block: dict, johu_lookup: dict, climate: dict,
                     conditions: dict, eokbu_res: dict, gyeok_res: dict, time_known: bool) -> dict:
    dm = pillars_block["day_master"]["stem"]
    dm_el = STEM_ELEMENT[dm]
    names = [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]
    all_chars = []
    for p in names:
        st = pillars_block[p]["stem"]
        all_chars.append({"char": st, "pillar": p, "source": "천간", "ten_god": ten_god(dm, st) if p != "day" else "일간", "element": STEM_ELEMENT[st]})
        b = pillars_block[p]["branch"]
        for hstem, role, _ in HIDDEN_STEMS[b]:
            all_chars.append({"char": hstem, "pillar": p, "source": "지장간", "branch": b, "role": role, "ten_god": ten_god(dm, hstem), "element": STEM_ELEMENT[hstem]})

    siksang = [c for c in all_chars if c["ten_god"] in ("식신", "상관")]
    siksin = [c for c in siksang if c["ten_god"] == "식신"]
    jae = [c for c in all_chars if c["ten_god"] in ("정재", "편재")]
    flow_exists = bool(siksang) and bool(jae)

    # 결단·실행 축은 '천간에 드러난' 글자로 본다(연·월·시 천간; 일간 제외).
    # 문서 §16 #5: 관성·丙·甲·조후 필요 글자가 원국에 비어 있으면 경고.
    other_visible = [c for c in all_chars if c["source"] == "천간" and c["pillar"] != "day"]
    guansal_visible = [c for c in other_visible if c["ten_god"] in ("정관", "편관")]
    visible_stems = {c["char"] for c in other_visible}
    johu_letters = set(johu_lookup["need_letters"])
    decision_reasons = []
    if guansal_visible:
        decision_reasons.append(f"관성 천간 투출({', '.join(sorted({c['char'] for c in guansal_visible}))})")
    if "丙" in visible_stems:
        decision_reasons.append("천간 丙火 투출")
    if "甲" in visible_stems:
        decision_reasons.append("천간 甲木 투출")
    need_visible = sorted(johu_letters & visible_stems)
    if need_visible:
        decision_reasons.append(f"조후 필요 글자 천간 투출({', '.join(need_visible)})")
    decision_axis_present = bool(decision_reasons)
    hidden_only_axis = [c for c in all_chars if c["source"] == "지장간" and c["pillar"] != "day" and (c["ten_god"] in ("정관", "편관") or c["char"] in ("丙", "甲") or c["char"] in johu_letters)]

    triggered = []
    checked = []
    # 핵심 경고 1: 食神生財 결단 축 결핍
    code = "SIKSIN_SAENGJAE_DECISION_AXIS_DEFICIENT"
    if flow_exists and not decision_axis_present:
        triggered.append({
            "code": code, "label": "식신생재 결단 축 결핍 — 계산 과다 · 관망 지연",
            "message": "食神·食傷 → 財 흐름은 있으나 원국에 결단·실행 축(관성·丙·甲·조후 필요 글자)이 비어 있다. '실행력 있는 수완'으로 자동 미화하지 말고 계산 과다·관망 지연 경고 플래그를 유지한다.",
            "evidence": {
                "식상": [f"{c['pillar']} {c.get('branch','')} {c['char']}({c['source']}, {c['ten_god']})".strip() for c in siksang[:8]],
                "재": [f"{c['pillar']} {c.get('branch','')} {c['char']}({c['source']}, {c['ten_god']})".strip() for c in jae[:8]],
                "결단_축_부재_확인": ["관성 천간 투출 없음", "천간 丙 없음", "천간 甲 없음", "조후 필요 글자 천간 투출 없음"],
                "지장간에만 있는 축(천간 투출 아님)": [f"{c['pillar']} {c.get('branch','')} 속 {c['char']}({c['ten_god']})".strip() for c in hidden_only_axis[:8]],
            },
            "rule_source": "엔진 노트 §16 #5 (블라인드 1호 2012~2013 오답 교정)",
        })
        checked.append({"code": code, "triggered": True})
    else:
        reason = "식상→재 흐름 없음" if not flow_exists else f"결단 축 존재: {', '.join(decision_reasons)}"
        checked.append({"code": code, "triggered": False, "reason": reason})

    # 추가 구조 경고(정보): 조후 필요 글자 전부 부재
    johu_absent_all = not any(johu_lookup["presence"][L]["present"] for L in johu_lookup["need_letters"])
    if johu_absent_all:
        triggered.append({
            "code": "JOHU_NEED_LETTERS_ALL_ABSENT",
            "label": "조후 필요 글자 전부 부재",
            "message": f"궁통보감 {johu_lookup['cell_key']}칸의 필요 글자({', '.join(johu_lookup['need_letters'])})가 원국 겉·속 어디에도 없다 — 조후 보완이 운(대운·세운·월운) 의존.",
            "rule_source": "궁통보감 120조후 기준표 lookup + 원국 잠금 목록",
        })
    else:
        checked.append({"code": "JOHU_NEED_LETTERS_ALL_ABSENT", "triggered": False,
                        "reason": "조후 필요 글자 중 " + ", ".join(L for L in johu_lookup["need_letters"] if johu_lookup["presence"][L]["present"]) + " 존재"})

    if climate["extreme"]:
        triggered.append({
            "code": "JOHU_EXTREME_SURVIVAL_FILTER",
            "label": "극단 한난조습 — 조후 1순위 생존 필터",
            "message": f"원국 한난조습이 극단({climate['state_label']}) — 3축 중 조후를 1순위 생존 필터로 배치(§3-6 후보안 A).",
            "rule_source": "엔진 노트 §1·§15, hidden-stems §3-6",
        })

    if time_known:
        checked.append({"code": "UNKNOWN_TIME_3PILLAR", "triggered": False, "reason": "시각 있음(4주)"})
    else:
        triggered.append({
            "code": "UNKNOWN_TIME_3PILLAR",
            "label": "시지 미상 — 3주(확정/조건부/유보) 과대 해석 금지",
            "message": "시지 미상이므로 시주 궁성·전체 오행·신강신약·조후 최종 확정은 유보. '최고 정점'·'결정적 전환' 같은 강한 단정 금지(§16 #4).",
            "rule_source": "엔진 노트 §4·§16 #4",
        })

    return {
        "triggered": triggered,
        "checked": checked,
        "decision_axis_summary": {
            "siksin_saengjae_flow": flow_exists,
            "decision_axis_present": decision_axis_present,
            "decision_reasons": decision_reasons,
            "식신_count": len(siksin), "식상_count": len(siksang), "재_count": len(jae),
        },
        "ruleset_notes": {
            "교운기_임의_가중치": "폐기 — 교운기에 ×1.5 등 임의 점수 배지 없음. 원국·대운·세운·월운 기운 교차로만 판정(§16 #6).",
            "반합_불인정": True,
            "형·해_배제": True,
            "고지_충_신중론": True,
        },
    }
