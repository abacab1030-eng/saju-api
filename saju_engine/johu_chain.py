# -*- coding: utf-8 -*-
"""v0.5.5 — 조후 체인(johu_chain): 필요 글자 생존·연결 체인 · 방향 점수 · 沖 단서.

왜 추가했나
-----------
v0.5.3 Astro-Databank AA 블라인드 백테스트(`BACKTEST_ADB_AA_REPORT_v0.5.3.md`)에서 단순 덧셈 조후의
주 지표 `jump_l1`(전년 대비 누적 조후 급변량) 적중률은 13.4%(18/134)로 기대 20%(동순위 보정 18.1%)를
넘지 못했다(단측 순열 p=0.941). 탐색(확증 아님)에서 나온 오판 패턴 세 가지를 계산 구조로 옮긴 것이
이 모듈이다.

  (1) 글자 생존·연결 체인 — 필요 글자가 원국에서 살아 있는지(투간·통근·沖·合), 대운·세운이 그 글자를
      직접 공급(1단) · 生으로 이어 줌(2단) · 원국 글자를 위협(沖)하는지 사슬로 기록한다.
      근거: 세운 기여가 평범한 해(상위 20% 밖) 사건 101건의 적중률은 5.9%였다(p=0.0005) —
      "기여가 큰 해"만 가리키던 절댓값 대신 "원국 부족분(필요 글자)을 채우는가"로 순위를 매긴다.
  (2) 방향 점수 — 원국 기준선(寒·暖·燥·濕)에서 해소(+) 방향인지 심화(−) 방향인지 부호로 구분.
      근거: 해소 방향 해 적중률 7.1% vs 심화 20.3%(p=0.020) — 절댓값 |Δt|+|Δh|는 방향을 모른다.
  (3) 沖 단서 — 운 지지가 원국 지지와 沖인지 여부(`has_chong`). v0.5.3 탐색에서 사건 연도가 沖 연도에
      더 몰렸다(38.8% vs 기대 28.1%, lift 1.38, p=0.0044, 탐색 12개 Bonferroni 0.053 경계).
      같은 데이터에서 본 탐색 신호이므로 확증이 아니다 — 조후 점수와 독립된 표지로만 기록하고
      가중하지 않는다. 별도 표본 재검증 설계는 `docs/ACCURACY_AND_LIMITS.md` §19 참조.

정직한 한계
-----------
- 이 모듈의 점수·순위는 **아직 블라인드 검증을 통과하지 않은 연구용 좌표**다(`research_status`).
  "용신 글자 생존 체인이 적중률을 올린다"는 주장은 v0.5.3 표본에서 검증되지 않았다.
- 방향 점수의 부호·축 선택은 엔진의 기존 `cumulative._direction_vs_natal`과 같은 문턱(온도 0.6·습도 0.5)을
  쓰는 후보 규칙이며 계수는 검증 전이다.
- 沖·合은 구조 참고 표지로만 쓰고 어떤 점수에도 가중하지 않는다(기존 합충 배제 원칙 유지).
- 대운 전환 연도는 별도 표지(`switch_flag`)로 분리해 세운 자극과 섞지 않는다(TOP 1: 대운 전환기 적중 의존).
"""
from . import calendar_kr as ck
from .constants import (
    CONTROLLED_BY, GENERATED_BY, GENERATES, CONTROLS, HIDDEN_STEMS, ROLE_WEIGHT, STEM_ELEMENT, STEMS,
    STEM_HE, CHONG, CHONG_TYPE, BRANCHES, LAYER_SCALE,
)
from .cumulative import climate_contribution
from .daeun import daeun_at

MODULE_VERSION = "v0.5.5.1"
RESEARCH_STATUS = "research_unverified"
DISCLAIMER = (
    "v0.5.5 조후 체인은 v0.5.3 백테스트의 탐색 결과를 계산 구조로 옮긴 연구용 좌표입니다. "
    "블라인드 검증을 통과하지 않았으며 사건을 예측하거나 적중률이 높다고 주장하지 않습니다."
)

DEFAULT_SEUN_START = 2026   # v0.5.5.8-core(F-12): 2026~2035로 통일(flow_narrative·climate_alias와 같은 창)
DEFAULT_SEUN_COUNT = 10
DIR_TEMP_THRESHOLD = 0.6
DIR_HUM_THRESHOLD = 0.5
DIR_IMPORTANCE_TEMP = 4.2
DIR_IMPORTANCE_HUM = 3.4


def _names(pillars_block: dict) -> list:
    return [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]


def _hidden_of_branch(branch: str) -> list:
    """[(stem, role, weight), ...] — 본기(정기) 우선."""
    out = []
    for stem, role, _ in HIDDEN_STEMS[branch]:
        out.append((stem, role, ROLE_WEIGHT.get(role, 0.4)))
    return out


def _natal_branches(pillars_block: dict) -> list:
    return [(p, pillars_block[p]["branch"]) for p in _names(pillars_block)]


def _natal_stems(pillars_block: dict) -> list:
    return [(p, pillars_block[p]["stem"]) for p in _names(pillars_block)]


def _stem_he_partner(stem: str, natal_stems: list) -> list:
    out = []
    for p, s in natal_stems:
        if s == stem:
            continue
        if stem + s in STEM_HE or s + stem in STEM_HE:
            out.append({"pillar": p, "stem": s, "pair": stem + s if stem + s in STEM_HE else s + stem})
    return out


def _chong_with_natal(branch: str, natal_branches: list) -> list:
    out = []
    for p, b in natal_branches:
        if branch + b in CHONG or b + branch in CHONG:
            key = branch + b if branch + b in CHONG else b + branch
            out.append({"pillar": p, "branch": b, "pair": key, "type": CHONG_TYPE.get(key, "沖"),
                        "goji": key in ("辰戌", "丑未")})
    return out


def _letter_roles_in_branch(branch: str, letter: str) -> list:
    return [{"role": role, "weight": w} for stem, role, w in _hidden_of_branch(branch) if stem == letter]


def _element_counts_natal(pillars_block: dict) -> dict:
    counts = {e: 0.0 for e in ("木", "火", "土", "金", "水")}
    for p in _names(pillars_block):
        counts[STEM_ELEMENT[pillars_block[p]["stem"]]] += 1.0
        for stem, _, w in _hidden_of_branch(pillars_block[p]["branch"]):
            counts[STEM_ELEMENT[stem]] += w
    return {e: round(v, 2) for e, v in counts.items()}


def natal_chain(pillars_block: dict, johu_lookup: dict, inter_block: dict = None) -> list:
    """필요 글자별 원국 생존 상태(투간·통근·沖·合) — 글자당 dict 하나."""
    natal_branches = _natal_branches(pillars_block)
    natal_stems = _natal_stems(pillars_block)
    el_counts = _element_counts_natal(pillars_block)
    inter_block = inter_block or {}
    chongs = inter_block.get("충", []) or []
    he_list = inter_block.get("천간_합_참고", []) or []
    out = []
    need_letters = johu_lookup.get("need_letters", [])
    for idx, letter in enumerate(need_letters):
        el = STEM_ELEMENT[letter]
        occ = (johu_lookup.get("presence") or {}).get(letter, {})
        vis_pos = list(occ.get("visible_positions") or [])
        hid_pos = list(occ.get("hidden_positions") or [])  # "year:申" 형태
        hidden_detail = []
        for hp in hid_pos:
            if ":" not in hp:
                continue
            p, b = hp.split(":", 1)
            for r in _letter_roles_in_branch(b, letter):
                hidden_detail.append({"pillar": p, "branch": b, "role": r["role"], "weight": r["weight"]})
        best_hidden = max([h["weight"] for h in hidden_detail], default=0.0)
        present = bool(vis_pos or hidden_detail)
        # 점수: 투간 0.5 + 통근(본기 1.0 → 0.5)
        strength = (0.5 if vis_pos else 0.0) + (0.5 * best_hidden if hidden_detail else 0.0)
        threats = []
        # 지지 沖 — 글자를 품은 지지가 沖을 맞으면 약해진다(고지 沖은 신중론: 참고만)
        for ch in chongs:
            pair_branches = ch.get("pair", "")
            for h in hidden_detail:
                if h["branch"] in pair_branches:
                    g = ch.get("pair") in ("辰戌", "丑未")
                    threats.append({"kind": "沖", "pair": ch.get("pair"), "branch": h["branch"],
                                    "pillar": h["pillar"], "goji": g,
                                    "note": "四庫 沖 — 신중론 참고(발복 단정 금지)" if g else "지지 沖으로 통근 약화 후보"})
        # 천간 合 — 글자가 천간에 투출했는데 다른 글자와 合
        for vp in vis_pos:
            for he in he_list:
                if letter in he.get("pair", ""):
                    threats.append({"kind": "천간 合", "pair": he.get("pair"), "pillar": vp,
                                    "note": "천간합(하늘 글자끼리 손잡음) 참고(점수 미반영)"})
        for t in threats:
            strength -= 0.2 if t["kind"] == "천간 合" else 0.25
        strength = max(0.0, min(1.0, round(strength, 2)))
        if not present:
            status = "부재"
        elif strength >= 0.75:
            status = "생존(투간·통근)" if vis_pos and hidden_detail else ("생존(투간)" if vis_pos else "생존(통근)")
        elif threats:
            status = "약화(沖·合)"
        else:
            status = "약화(통근 약함)" if hidden_detail and not vis_pos else "생존(투간)"
        source_el = GENERATED_BY.get(el)   # 나를 生 하는 오행
        drain_el = GENERATES.get(el)         # 내가 生 하는 오행(泄)
        control_el = CONTROLLED_BY.get(el)   # 나를 克 하는 오행(忌 후보)
        out.append({
            "letter": letter,
            "element": el,
            "primary": idx == 0,
            "weight": 1.0 if idx == 0 else 0.6,
            "present": present,
            "visible_positions": vis_pos,
            "hidden_positions": hidden_detail,
            "status": status,
            "strength": strength,
            "threats": threats,
            "support_element": source_el,
            "support_count": el_counts.get(source_el, 0.0) if source_el else 0.0,
            "drain_element": drain_el,
            "control_element": control_el,
            "control_count": el_counts.get(control_el, 0.0) if control_el else 0.0,
            "chain": [
                f"필요 글자 {letter}({el}) — " + (" | ".join(filter(None, [
                    ("천간 " + ",".join(vis_pos)) if vis_pos else "",
                    ("지장간 " + ",".join(f"{h['pillar']}:{h['branch']}·{h['role']}" for h in hidden_detail)) if hidden_detail else "",
                ])) or "원국에 없음"),
                f"生源 {source_el} 원국 {el_counts.get(source_el, 0.0)}개 · 克기운 {control_el} {el_counts.get(control_el, 0.0)}개"
                + (" · 위협 " + ", ".join(f"{t['kind']}({t.get('pair')})" for t in threats) if threats else ""),
            ],
        })
    return out


def direction_score(natal_climate: dict, contrib: dict) -> dict:
    """원국 기준선 대비 이 운의 방향 — 해소(+) / 심화(−) / 중립(0).

    엔진 `cumulative._direction_vs_natal`과 같은 축 선택(|t|/4.2 vs |h|/3.4)과 문턱(온도 0.6·습도 0.5)을 쓴다.
    """
    nt = float(natal_climate.get("temp_score") or 0.0)
    nh = float(natal_climate.get("hum_score") or 0.0)
    dt = round(float(contrib.get("temp_delta") or 0.0), 2)
    dh = round(float(contrib.get("hum_delta") or 0.0), 2)
    temp_imp, hum_imp = abs(nt) / DIR_IMPORTANCE_TEMP, abs(nh) / DIR_IMPORTANCE_HUM
    axis = "temp" if temp_imp >= hum_imp else "hum"
    benefit = 0.0
    sign_note = ""
    if axis == "temp":
        if nt < 0:
            benefit = dt; sign_note = "타고난 여덟 글자가 추운 쪽 — 불·따뜻함(+)이 풀어 주고, 물·차가움(−)이 더 차갑게 만든다"
        elif nt > 0:
            benefit = -dt; sign_note = "타고난 여덟 글자가 뜨거운 쪽 — 물·차가움(+)이 풀어 주고, 불·따뜻함(−)이 더 뜨겁게 만든다"
        th = DIR_TEMP_THRESHOLD
    else:
        if nh < 0:
            benefit = dh; sign_note = "타고난 여덟 글자가 건조한 쪽 — 물·습함(+)이 풀어 주고, 불·건조함(−)이 더 마르게 만든다"
        elif nh > 0:
            benefit = -dh; sign_note = "타고난 여덟 글자가 습한 쪽 — 건조함·불(+)이 풀어 주고, 물·습함(−)이 더 습하게 만든다"
        th = DIR_HUM_THRESHOLD
    benefit = round(benefit, 2)
    if nt == 0 and nh == 0:
        direction, label = "중립", "타고난 여덟 글자 기준선은 고름"
    elif benefit >= th:
        direction, label = "해소", "해소 방향(원국 불균형을 덜어 주는 쪽)"
    elif benefit <= -th:
        direction, label = "심화", "심화 방향(원국 불균형을 키우는 쪽)"
    else:
        direction, label = "중립", "중립(기준선 대비 큰 변화 없음)"
    return {"axis": axis, "benefit": benefit, "direction": direction, "sign": 1 if direction == "해소" else (-1 if direction == "심화" else 0),
            "label": label, "note": sign_note, "delta_temp": dt, "delta_hum": dh}


def chong_clue(ganzhi: str, natal_branches: list) -> dict:
    """운 지지–원국 지지 沖 여부(has_chong) — 조후 점수와 독립된 표지, 가중 없음."""
    branch = ganzhi[1]
    hits = _chong_with_natal(branch, natal_branches)
    return {"has_chong": bool(hits), "hits": hits,
            "note": "v0.5.3 탐색 신호(p=0.0044, 미확증) — 점수 가중 없음, 별도 표본 재검증 대상"}


def layer_connection(ganzhi: str, scale: float, pillars_block: dict, johu_lookup: dict, natal_climate: dict) -> dict:
    """운 간지 하나(대운 또는 세운)의 필요 글자 공급·연결 체인과 방향·沖."""
    natal_branches = _natal_branches(pillars_block)
    natal_stems = _natal_stems(pillars_block)
    g_stem, g_branch = ganzhi[0], ganzhi[1]
    need_letters = johu_lookup.get("need_letters", [])
    contrib = climate_contribution(ganzhi, scale)
    direction = direction_score(natal_climate, contrib)
    layer_chars = [("천간", g_stem, 1.0)] + [("지장간·" + role, st, w) for st, role, w in _hidden_of_branch(g_branch)]
    he_partners = _stem_he_partner(g_stem, natal_stems)
    chong_hits = _chong_with_natal(g_branch, natal_branches)
    layer_elements = {STEM_ELEMENT[g_stem]} | {STEM_ELEMENT[st] for st, _, _ in _hidden_of_branch(g_branch)}
    steps = []
    supply_score = 0.0
    connect_score = 0.0
    for idx, letter in enumerate(need_letters):
        el = STEM_ELEMENT[letter]
        w = 1.0 if idx == 0 else 0.6
        direct = []
        for src, ch, rw in layer_chars:
            if ch == letter:
                alive = 1.0
                weakened = []
                if src == "천간" and he_partners:
                    alive = 0.5; weakened.append("천간 合")
                if src.startswith("지장간") and chong_hits:
                    alive = min(alive, 0.4); weakened.append("지지 沖")
                direct.append({"source": src, "char": ch, "weight": rw, "alive": round(alive, 2),
                               "effective": round(rw * alive, 2), "weakened_by": weakened})
        if direct:
            best = max(d["effective"] for d in direct)
            supply_score += w * min(1.0, best)
            steps.append({"step": 1, "kind": "직접 공급", "letter": letter,
                          "hits": direct, "score": round(min(1.0, best), 2)})
        else:
            # 2단: 生源 오행(나를 生) 이 운에 있으면 연결
            source_el = GENERATED_BY.get(el)
            if source_el and source_el in layer_elements:
                connect_score += w * 0.5
                steps.append({"step": 2, "kind": "생조 연결", "letter": letter, "element": source_el,
                              "note": f"{source_el}이 {letter}({el})를 生 — 직접 글자는 없고 生으로 이어짐",
                              "score": 0.5})
            else:
                steps.append({"step": 0, "kind": "공급 없음", "letter": letter,
                              "note": f"운 {ganzhi}에 {letter}({el})·生源 {source_el} 없음", "score": 0.0})
    # 원국 필요 글자 위협: 운 지지가 필요 글자를 품은 원국 지지를 沖
    threats = []
    for _, letter in enumerate(need_letters):
        for hp in (johu_lookup.get("presence", {}).get(letter, {}) or {}).get("hidden_positions", []) or []:
            if ":" not in hp:
                continue
            p, b = hp.split(":", 1)
            for ch in chong_hits:
                if ch["branch"] == b:
                    threats.append({"letter": letter, "pillar": p, "branch": b, "pair": ch["pair"], "goji": ch["goji"]})
    supply_score = round(min(1.0, supply_score), 2)
    connect_score = round(min(1.0, connect_score), 2)
    gap_fill = round(min(1.0, supply_score + 0.5 * connect_score), 2)
    dir_pos = max(0.0, min(1.0, direction["benefit"] / 1.5)) if direction["direction"] == "해소" else 0.0
    chain_score = round(0.65 * gap_fill + 0.35 * dir_pos, 2)
    return {
        "ganzhi": ganzhi,
        "scale": scale,
        "contribution": {"temp_delta": contrib["temp_delta"], "hum_delta": contrib["hum_delta"]},
        "supply_score": supply_score,
        "connect_score": connect_score,
        "gap_fill": gap_fill,
        "chain_score": chain_score,
        "direction": direction,
        "steps": steps,
        "natal_need_threats": threats,
        "has_chong": bool(chong_hits),
        "chong": chong_hits,
        "stem_he": he_partners,
    }


def evaluate(pillars_block: dict, inter_block: dict, johu_lookup: dict, natal_climate: dict,
             daeun_block: dict, seun_start: int = DEFAULT_SEUN_START, seun_count: int = DEFAULT_SEUN_COUNT) -> dict:
    """원국 체인 + 대운 10 + 세운 10년(기본 2026~2035) 체인 — 전부 계산값, 판정 문장 없음."""
    natal = natal_chain(pillars_block, johu_lookup, inter_block)
    natal_note = {
        "need_letters": list(johu_lookup.get("need_letters", [])),
        "need_elements": list(johu_lookup.get("need_elements", [])),
        "need_raw": johu_lookup.get("need_raw"),
        "natal_baseline": {"temp_score": natal_climate.get("temp_score"), "hum_score": natal_climate.get("hum_score")},
        "survival_score": round(sum(x["weight"] * x["strength"] for x in natal) / max(0.001, sum(x["weight"] for x in natal)), 2) if natal else 0.0,
        "letters": natal,
    }
    daeun_list = []
    switch_years = []
    for p in daeun_block.get("pillars", []):
        lc = layer_connection(p["ganzhi"], LAYER_SCALE["대운"], pillars_block, johu_lookup, natal_climate)
        try:
            switch_years.append(int(str(p["start_date"])[:4]))
        except Exception:
            pass
        daeun_list.append({"index": p.get("index"), "ganzhi": p["ganzhi"], "start_date": p.get("start_date"),
                           "end_date": p.get("end_date"), **lc})
    seun_list = []
    for i in range(int(seun_count)):
        year = int(seun_start) + i
        gz = ck.seun_ganzhi(year)
        lc = layer_connection(gz, LAYER_SCALE["세운"], pillars_block, johu_lookup, natal_climate)
        try:
            from datetime import date
            at = daeun_at(daeun_block, date(year, 7, 1))
            dg = (at.get("pillar") or {}).get("ganzhi")
            d_idx = (at.get("pillar") or {}).get("index")
            d_status = at.get("status")
        except Exception:
            dg, d_idx, d_status = None, None, "계산 불가"
        seun_list.append({"year": year, "ganzhi": gz, "daeun_ganzhi": dg, "daeun_index": d_idx, "daeun_status": d_status,
                          "switch_flag": any(abs(year - sy) <= 1 for sy in switch_years), **lc})
    return {
        "module_version": MODULE_VERSION,
        "research_status": RESEARCH_STATUS,
        "disclaimer": DISCLAIMER,
        "coefficients": {
            "방향_문턱_온도": DIR_TEMP_THRESHOLD, "방향_문턱_습도": DIR_HUM_THRESHOLD,
            "방향_축_가중_온도": DIR_IMPORTANCE_TEMP, "방향_축_가중_습도": DIR_IMPORTANCE_HUM,
            "대운_스케일": LAYER_SCALE["대운"], "세운_스케일": LAYER_SCALE["세운"],
            "chain_score": "0.65×gap_fill + 0.35×방향(해소) — 후보 결합식, 검증 전",
            "gap_fill": "직접 공급(생존 반영) + 0.5×생조 연결, 상한 1.0",
            "chong": "점수 가중 없음 — 독립 표지",
        },
        "natal": natal_note,
        "daeun": daeun_list,
        "seun": seun_list,
        "switch_years": sorted(set(switch_years)),
        "sources": [
            "BACKTEST_ADB_AA_REPORT_v0.5.3.md §6 오판 패턴 TOP 3·§8 johu_chain 설계 시사점",
            "v0.5.3 탐색: has_chong 38.8% vs 28.1% (p=0.0044, 탐색·미확증)",
        ],
    }
