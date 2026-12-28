# -*- coding: utf-8 -*-
"""지지·천간 구조 상호작용 — 반합 불인정, 형·해 배제, 고지 충 신중론."""
from itertools import combinations

from .constants import (
    BANHAP, BRANCHES, CHONG, CHONG_TYPE, HIDDEN_STEMS, SANHE, SANHUI, SIX_HE, STEM_HE, STEMS,
    BRANCH_ELEMENT, STEM_ELEMENT, HIDDEN_MAIN,
)

_POS_KO = {"year": "연지", "month": "월지", "day": "일지", "hour": "시지"}


def _pair_key(a: str, b: str) -> str:
    for k in (a + b, b + a):
        if k in SIX_HE or k in BANHAP or k in CHONG:
            return k
    # 三合 부분
    for tri in SANHE:
        if a in tri and b in tri:
            return "".join(ch for ch in tri if ch in (a, b))
    return a + b


def branch_interactions(branch_positions: list) -> dict:
    """branch_positions: [(pillar, branch), ...]"""
    letters = [b for _, b in branch_positions]
    uniq = set(letters)
    pos_of = {}
    for p, b in branch_positions:
        pos_of.setdefault(b, []).append(p)

    sanhe = []
    for tri, elem in SANHE.items():
        if all(ch in uniq for ch in tri):
            sanhe.append({"局": "三合", "letters": tri, "element": elem, "positions": {ch: pos_of[ch] for ch in tri},
                          "basis": "三字 全備 — 局 성립(고전 기준)"})
    sanhui = []
    for tri, elem in SANHUI.items():
        if all(ch in uniq for ch in tri):
            sanhui.append({"局": "三會", "letters": tri, "element": elem, "positions": {ch: pos_of[ch] for ch in tri},
                           "basis": "一方 三物 全備 — 方局 성립"})

    liuhe = []
    for a, b in combinations(letters, 2):
        key = a + b if a + b in SIX_HE else (b + a if b + a in SIX_HE else None)
        if key:
            liuhe.append({"pair": key, "element": SIX_HE[key], "positions": {a: pos_of[a], b: pos_of[b]},
                          "note": "육합(두 글자가 짝을 이룸) — 구조 참고 표지(점수 미반영), 합화는 태어난 달의 기운을 받았는지 따로 본다"})

    chong = []
    goji_chong = []
    for a, b in combinations(letters, 2):
        key = a + b if a + b in CHONG else (b + a if b + a in CHONG else None)
        if key:
            item = {"pair": key, "type": CHONG_TYPE.get(key, "沖"), "positions": {a: pos_of[a], b: pos_of[b]}}
            chong.append(item)
            if key in ("辰戌", "丑未"):
                goji_chong.append(item)

    # 반합: 三合 2글자만 — 판정 불인정, 보조 참고 플래그로만 분리
    banhap_ref = []
    for a, b in combinations(letters, 2):
        if a == b:
            continue
        for tri, elem in SANHE.items():
            if a in tri and b in tri:
                if not all(ch in uniq for ch in tri):
                    key = "".join(ch for ch in tri if ch in (a, b))
                    kind = BANHAP.get(key, ("", ""))[1] or "三合 部分"
                    banhap_ref.append({"pair": key, "element": elem, "kind": kind, "positions": {a: pos_of[a], b: pos_of[b]},
                                       "accepted_as_局": False, "note": "세 글자가 다 모여야 한 방향으로 인정(세 글자 중 둘만으로는 모임으로 보지 않음)"})

    return {
        "삼합": sanhe,
        "삼회": sanhui,
        "육합": liuhe,
        "충": chong,
        "고지충": goji_chong,
        "반합_참고": banhap_ref,
        "반합_판정_불인정": True,
        "형_해": {"배제": True, "note": "형(서로 갈림)·해(은근히 걸림)는 주 판정에서 빼고 참고로만 적는다(임철초 기준) — 계산 목록에서 제외"},
        "고지충_신중론": {
            "mode": "신중한 해석이 기본(자평진전·임철초 기준)",
            "rule": "네 창고 자리의 충(辰戌·丑未)은 무조건 '열려 발복'이 아니라, 몸이 강하고 기쁜 기운이 창고에 있으며 맞물림이 없고 그 달을 다스리는 기운이 아닐 때에만 잠재된 결이 드러난다고 보아 참고로 곁들인다",
            "pairs": goji_chong,
        },
        "판정_반영": "합·충·반합은 구조 참고 표지로만 보여 주고 온도·습도·기운 세기·짜인 틀 점수에는 반영하지 않는다(살·충·합 배제 원칙).",
    }


def stem_interactions(stems: list) -> list:
    """천간 五合 참고 플래그(점수 미반영). 중복 pair는 1회만."""
    out = []
    seen = set()
    for a, b in combinations(stems, 2):
        key = a + b if a + b in STEM_HE else (b + a if b + a in STEM_HE else None)
        if key and key not in seen:
            seen.add(key)
            out.append({"pair": key, "element": STEM_HE[key], "note": "하늘 글자 합 참고 표지(점수 미반영)"})
    return out


def layer_interactions(ganzhi: str, natal_branches: list, natal_stems: list) -> dict:
    """대운·세운·월운 간지가 원국과 일으키는 구조 이벤트."""
    g_stem, g_branch = ganzhi[0], ganzhi[1]
    nb = set(natal_branches)
    events = []
    # 운지가 원국 2글자와 三合/三會 完成
    for tri, elem in SANHE.items():
        if g_branch in tri and all(ch in (nb | {g_branch}) for ch in tri) and not all(ch in nb for ch in tri):
            events.append({"type": "삼합 완성(세 글자가 다 모임)", "ganzhi": ganzhi, "letters": tri, "element": elem,
                           "note": "한 해·흐름의 땅 글자가 타고난 여덟 글자와 삼합을 완성 — 땅 속 글자가 겉으로 드러날 후보"})
    for tri, elem in SANHUI.items():
        if g_branch in tri and all(ch in (nb | {g_branch}) for ch in tri) and not all(ch in nb for ch in tri):
            events.append({"type": "會局(三會 全備)", "ganzhi": ganzhi, "letters": tri, "element": elem,
                           "note": "운지가 원국과 方局을 완성"})
    for ch in natal_branches:
        key = None
        if g_branch + ch in SIX_HE or ch + g_branch in SIX_HE:
            key = g_branch + ch if g_branch + ch in SIX_HE else ch + g_branch
            events.append({"type": "六合", "ganzhi": ganzhi, "pair": key, "element": SIX_HE[key], "note": "구조 참고 표지"})
        if g_branch + ch in CHONG or ch + g_branch in CHONG:
            key = g_branch + ch if g_branch + ch in CHONG else ch + g_branch
            ev = {"type": "沖", "ganzhi": ganzhi, "pair": key, "chong_type": CHONG_TYPE.get(key, "沖"), "note": "구조 참고 표지"}
            if key in ("辰戌", "丑未"):
                ev["note"] = "四庫 沖 — 신중론: 身旺·조건 충족 시에만 잠재 발현 참고(발복 단정 금지)"
                ev["goji_chung"] = True
            events.append(ev)
    for s in natal_stems:
        key = None
        if g_stem + s in STEM_HE or s + g_stem in STEM_HE:
            key = g_stem + s if g_stem + s in STEM_HE else s + g_stem
            events.append({"type": "천간 合", "ganzhi": ganzhi, "pair": key, "element": STEM_HE[key], "note": "구조 참고(점수 미반영)"})
    # 반합 참고
    banhap = []
    for ch in natal_branches:
        if ch == g_branch:
            continue
        for tri, elem in SANHE.items():
            if g_branch in tri and ch in tri and not all(x in (nb | {g_branch}) for x in tri):
                key = "".join(x for x in tri if x in (g_branch, ch))
                banhap.append({"pair": key, "element": elem, "accepted_as_局": False, "note": "반합은 한 판으로 인정하지 않음(참고 표지로만)"})
    return {"events": events, "반합_참고": banhap}


def awakened_hidden_stems(potential: list, ganzhi: str, natal_branches: list, johu_need_letters: list, eokbu_strong: bool) -> list:
    """운(대운·세운·월운)에서 원국 지장간이 깨어나는 트리거."""
    g_stem, g_branch = ganzhi[0], ganzhi[1]
    nb = set(natal_branches)
    nb_plus = nb | {g_branch}
    out = []
    seen = set()
    gz_elems = {STEM_ELEMENT[g_stem], BRANCH_ELEMENT[g_branch]}
    for item in potential:
        key = (item["pillar"], item["branch"], item["stem"])
        triggers = []
        # 透清: 운 천간이 지장간 글자와 같음
        if g_stem == item["stem"]:
            triggers.append({"trigger": "透清", "detail": f"운간 {g_stem} 透出 — 藏干이 顯으로 전환(자평진전 28, 力量 甚重)"})
        # 會局: 운지가 三合·三會 三字 全備 완성, 그 局에 이 지지가 포함
        for tri, elem in list(SANHE.items()) + list(SANHUI.items()):
            if g_branch in tri and item["branch"] in tri and all(ch in nb_plus for ch in tri) and not all(ch in nb for ch in tri):
                triggers.append({"trigger": "會局", "detail": f"{''.join(tri)} {elem}局 完成 — {item['branch']} 지장간 浮上 후보"})
        # 沖庫: 운지가 원국 四庫를 沖 (신중론)
        for ch in natal_branches:
            pair = g_branch + ch if g_branch + ch in CHONG else (ch + g_branch if ch + g_branch in CHONG else None)
            if pair in ("辰戌", "丑未"):
                if ch == item["branch"]:
                    if eokbu_strong:
                        triggers.append({"trigger": "沖庫(참고)", "detail": f"四庫 沖 {pair} — 身旺 조건 충족 시 잠재 발현 참고(신중론, 발복 단정 금지)"})
                    else:
                        triggers.append({"trigger": "沖庫(보류)", "detail": f"四庫 沖 {pair} — 身弱 등 조건 미충족, 신중론에 따라 開庫 판정 보류"})
        # 溫度: 조후 필요 글자/오행이 운에서 온도 조건을 맞춤
        if item["stem"] in johu_need_letters:
            if any(e in gz_elems for e in (STEM_ELEMENT[item["stem"]],)):
                triggers.append({"trigger": "溫度(조후 조건)", "detail": f"운의 오행 {sorted(gz_elems)}이 조후 필요 글자 {item['stem']}의 기운과 맞물림"})
        for t in triggers:
            if key + (t["trigger"],) in seen:
                continue
            seen.add(key + (t["trigger"],))
            out.append({"pillar": item["pillar"], "branch": item["branch"], "stem": item["stem"], "role": item["role"],
                        "ten_god": item["ten_god"], "trigger": t["trigger"], "detail": t["detail"]})
    return out
