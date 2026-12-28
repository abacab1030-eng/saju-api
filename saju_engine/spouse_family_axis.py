# -*- coding: utf-8 -*-
"""사주날씨 v0.5.5.6 — 배우자·가정 축(配偶·家庭) 원국 풀이.

원국(사주 여덟 글자) 영수증에서 다음 네 가지를 직접 읽어 인연의 결 · 다가오는 시기 · 가정 축을
담담하게 풀어낸다. 고정 코드 · LLM 없음 · 같은 영수증 → 항상 같은 문장.

  1) 일지(日支) = 배우자궁 — 본기·지장간 십성, 배우자성 안착(궁성득위) 여부
  2) 배우자성 = 남명 재성(정재·편재) / 여명 관성(정관·편관) — 성별 미상이면 두 갈래 병기
  3) 합충 = 삼합·삼회·육합·충(+ 고지충) + 형·해·반합 '참고 표지'(기존 엔진 주 판정에서 배제된 표지)
  4) 월지 흐름 = 계절·지점·사령(司令)·왕상휴수사(旺相休囚死)·월지와 배우자성의 생극
  + 다가오는 시기 = 지금/다음 대운과 향후 10년 세운(간지)이 일지·배우자성을 건드리는 자리
  + 가정 축 = 부모·가업 자리(월지) · 배우자궁(일지) · 자녀·말년 자리(시지)의 합충과 가정 안 기운

원칙
- 참고용 전통 명리 해석이다. 결혼 여부·배우자의 유무·시기·결과를 단정하지 않는다.
- 공포 조장·비하 표현(이혼수·상극이라 망한다 등) 금지. 정확도·적중률·차별화 주장 금지.
- 기존 계산 규칙(조후·억부·격국·합충 판정)은 일절 건드리지 않고 영수증에 이미 있는 값만 읽는다.
  형·해는 기존 엔진이 주 판정에서 배제한 표지이므로 이 모듈에서도 '참고 표지'로만 적는다.
- 성별 미상·시간 모름(3주)·자정/절기 경계·영수증 결손 시에도 안전한 폴백 문단을 돌려준다.
"""
from datetime import date

from . import calendar_kr as ck
from .constants import (
    BRANCH_CLIMATE, BRANCH_ELEMENT, CHONG, CONTROLS, GENERATES, HIDDEN_MAIN,
    SANHE, SANHUI, SIX_HE, STEM_ELEMENT, ten_god,
)
from .daeun import daeun_at
from . import josa as _josa

MODULE_VERSION = "v0.5.5.6"
REFERENCE_DATE = date(2026, 12, 28)
TIMING_START_YEAR = 2027
TIMING_YEARS = 10          # 2027 ~ 2036
TIMING_MAX_ROWS = 6

SECTION_ID = "spouse_family"
SECTION_NO = "六"
SECTION_TITLE = "배우자·가정 자리"
SECTION_SUBTITLE = "나의 자리(일지·배우자 자리) · 배우자 기운 · 맞물림·부딪힘 · 태어난 달의 흐름 — 참고용 전통 해석"

_POS_KO = {"year": "연지", "month": "월지", "day": "일지", "hour": "시지"}
_POS_GAN_KO = {"year": "연간", "month": "월간", "day": "일간", "hour": "시간"}
_POS_LONG = {
    "year": "뿌리 자리(연지)", "month": "태어난 달 자리(월지 · 부모·가업)",
    "day": "나의 자리(일지 · 배우자 자리)", "hour": "꿈·앞날 자리(시지 · 자녀·말년)",
}
_SEASON_KO = {"春": "봄", "夏": "여름", "秋": "가을", "冬": "겨울", "四季": "사계(토)"}
_HANJA_READ = {
    "甲": "갑", "乙": "을", "丙": "병", "丁": "정", "戊": "무", "己": "기", "庚": "경", "辛": "신", "壬": "임", "癸": "계",
    "子": "자", "丑": "축", "寅": "인", "卯": "묘", "辰": "진", "巳": "사", "午": "오", "未": "미", "申": "신", "酉": "유", "戌": "술", "亥": "해",
    "木": "목", "火": "화", "土": "토", "金": "금", "水": "수",
}

# 십성 그룹
_TG_GROUP = {
    "비견": "비겁", "겁재": "비겁", "식신": "식상", "상관": "식상",
    "정재": "재성", "편재": "재성", "정관": "관성", "편관": "관성",
    "정인": "인성", "편인": "인성",
}
_GROUP_ORDER = ("비겁", "식상", "재성", "관성", "인성")

# 배우자성: 남명 재성, 여명 관성. 성별 미상은 두 갈래 병기.
_GROUP_ELEMENTS_POOL = {"재성": ("정재", "편재"), "관성": ("정관", "편관")}

# 배우자궁(일지) 본기 십성 그룹별 결 — 담백한 한 줄
_PALACE_GROUP_GLOSS = {
    "비겁": "동료 같은 결 — 각자 자기 자리가 뚜렷하고 어깨를 맞대어 함께 서는 동반자다.",
    "식상": "내가 말과 재주로 꺼내 주는 결 — 대화가 통하고 내가 먼저 챙겨 주는 자리다.",
    "재성": "현실을 함께 셈하는 결 — 살림과 숫자에 밝고 손에 쥐는 것이 분명한 자리다.",
    "관성": "기준과 책임이 가정 안에 서는 결 — 약속을 다잡고 방향을 세우는 자리다.",
    "인성": "나를 감싸고 채워 주는 결 — 기대어 쉴 곳을 만들어 주는 자리다.",
}

# 旺相休囚死 — 계절별 오행 기세(전통 통용표)
_WANG_TABLE = {
    "春": {"木": "旺", "火": "相", "水": "休", "金": "囚", "土": "死"},
    "夏": {"火": "旺", "土": "相", "木": "休", "水": "囚", "金": "死"},
    "秋": {"金": "旺", "水": "相", "土": "休", "火": "囚", "木": "死"},
    "冬": {"水": "旺", "木": "相", "金": "休", "土": "囚", "火": "死"},
    "四季": {"土": "旺", "金": "相", "火": "休", "木": "囚", "水": "死"},
}
_WANG_ORDER = ("旺", "相", "休", "囚", "死")
_WANG_GLOSS = {
    "旺": "계절의 기세가 정면에 선 자리 — 인연의 별이 제철을 만나 또렷하다",
    "相": "계절이 뒤를 받쳐 주는 자리 — 힘이 한 박자 늦게 차오르지만 오래 간다",
    "休": "물러나 쉬는 자리 — 앞에 나서기보다 때를 기다리며 힘을 모은다",
    "囚": "가둬 두고 가다듬는 자리 — 안으로 삭이며 무게를 다진다",
    "死": "기운이 잦아든 자리 — 운에서 불을 지펴야 제 모습이 드러난다",
}

# 참고 표지(기존 엔진 주 판정 배제 — 이 모듈에서도 참고로만 적는다)
_SAMHYEONG = (("寅", "巳", "申"), ("丑", "戌", "未"))
_SANGHYEONG = {"子", "卯"}
_JAHYEONG = {"辰", "午", "酉", "亥"}
_HAE_PAIRS = ("子未", "丑午", "寅巳", "卯辰", "申亥", "酉戌")

# 자리별 六合 해석
_HE_GLOSS = {
    "year": "먼 곳·바깥 자리와 이어져 인연이 바깥 활동에서 맺어지는 쪽",
    "month": "부모·가업 자리와 이어져 가정과 배우자가 같은 방향으로 손을 잡는 쪽",
    "hour": "자녀·말년 자리와 이어져 후대를 함께 챙기며 이어지는 쪽",
}
_CHONG_GLOSS = {
    "year": "바깥 자리와 부딪혀 생활 반경이 넓어지는 자극",
    "month": "가정의 자리와 부딪혀 판을 옮기거나 터전을 바꾸는 자극",
    "hour": "자녀·말년 자리와 부딪혀 뒷자리의 리듬이 바뀌는 자극",
}

# 금지 문구(공포 조장·단정·정확도 주장) — 문단·표에 절대 넣지 않는다(테스트에서도 검사)
FORBIDDEN_TERMS = (
    "이혼", "이별수", "상극이라", "망한다", "파탄", "사별", "천벌", "액운", "불행해진다",
    "적중률", "정확도", "확률", "유일한", "차별화", "보장한다", "틀림없이", "반드시 일어난다",
)


# ---------------------------------------------------------------- 기본 헬퍼
from .josa import has_batchim as _has_batchim, eun as _eun, eul as _eul, i as _i_ga, gwa as _gwa, ro as _ro  # v0.5.5.10


def _s(v, default="—"):
    if v is None:
        return default
    t = str(v).strip()
    return t if t else default


def _tg_group(tg):
    return _TG_GROUP.get(tg or "", "")


def _gender_of(receipt):
    g = str((receipt.get("input") or {}).get("gender") or "").strip().upper()
    return g if g in ("M", "F") else "U"


def _groups_for(gender):
    if gender == "M":
        return ("재성",)
    if gender == "F":
        return ("관성",)
    return ("재성", "관성")


def _stars_for(groups):
    out = []
    for g in groups:
        out.extend(_GROUP_ELEMENTS_POOL[g])
    return tuple(out)


def _group_label(gender):
    if gender == "M":
        return "재물 기운(정재·편재)"
    if gender == "F":
        return "책임·자리 기운(정관·편관)"
    return "재성·관성(성별 미상 — 두 갈래 병기)"


def _group_element(dm_element, group):
    """일간 오행 기준 배우자성 오행 — 재성은 내가 극하는 오행, 관성은 나를 극하는 오행."""
    if group == "재성":
        return CONTROLS[dm_element]
    for k, v in CONTROLS.items():
        if v == dm_element:
            return k
    return dm_element


def _season_key(month_branch):
    if month_branch in ("辰", "戌", "丑", "未"):
        return "四季"
    return BRANCH_CLIMATE.get(month_branch, {}).get("season", "春")


# ---------------------------------------------------------------- 합충·참고 표지
def _pair_marks(a, b):
    """두 지지 사이의 참고 관계(육합·충·형·해·반합). 三合/三會 局은 _tri_completion 이 따로 본다."""
    out = []
    if not a or not b:
        return out
    if a == b:
        if a in _JAHYEONG:
            out.append({"kind": "형", "label": "자형(같은 글자끼리 제 발에 걸림, 참고)", "pair": a + a})
        return out
    key = a + b if (a + b) in SIX_HE else ((b + a) if (b + a) in SIX_HE else None)
    if key:
        out.append({"kind": "육합", "label": "육합(두 글자가 짝을 이룸)", "pair": key, "element": SIX_HE[key]})
    if (a + b) in CHONG or (b + a) in CHONG:
        out.append({"kind": "충", "label": "충(맞부딪힘)", "pair": a + b if (a + b) in CHONG else b + a})
    if {a, b} == _SANGHYEONG:
        out.append({"kind": "형", "label": "상형(두 글자가 서로 갈림, 참고)", "pair": a + b})
    for tri in _SAMHYEONG:
        if a in tri and b in tri:
            out.append({"kind": "형", "label": "삼형(세 글자가 서로 갈림, 참고)", "pair": "".join(ch for ch in tri if ch in (a, b))})
    if (a + b) in _HAE_PAIRS or (b + a) in _HAE_PAIRS:
        out.append({"kind": "해", "label": "해(은근히 걸림, 참고)", "pair": a + b if (a + b) in _HAE_PAIRS else b + a})
    for tri, el in SANHE.items():
        if a in tri and b in tri:
            out.append({"kind": "반합", "label": "삼합 부분(세 글자 중 둘이 손잡음, 반합)", "pair": "".join(ch for ch in tri if ch in (a, b)), "element": el})
    seen = set()
    uniq = []
    for m in out:
        k = (m["kind"], m.get("label"), m.get("pair"))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(m)
    return uniq


def _tri_completion(branch, natal_set):
    """운지(또는 새 지지) 하나가 원국 지지와 三合·三會를 완성하는지."""
    out = []
    if not branch:
        return out
    for tri, el in SANHE.items():
        if branch in tri and all(ch in (natal_set | {branch}) for ch in tri) and not all(ch in natal_set for ch in tri):
            out.append({"kind": "삼합", "label": "삼합(세 글자가 다 모여 %s 방향 완성)" % el, "letters": tri, "element": el})
    for tri, el in SANHUI.items():
        if branch in tri and all(ch in (natal_set | {branch}) for ch in tri) and not all(ch in natal_set for ch in tri):
            out.append({"kind": "삼회", "label": "삼회(세 글자가 한 방향으로 모임, %s 방향 완성)" % el, "letters": tri, "element": el})
    return out


def _natal_pillars(receipt):
    pil = receipt.get("pillars") or {}
    out = []
    for p in ("year", "month", "day", "hour"):
        item = pil.get(p)
        if isinstance(item, dict) and item.get("branch") and item.get("stem"):
            out.append((p, item))
    return out


def _natal_day_relations(receipt, day_branch, pillars4):
    """원국 영수증(interactions)에서 일지에 걸린 합충을 읽고, 형·해·자형은 참고 표지로 따로 계산."""
    inter = receipt.get("interactions") or {}
    events = []

    def other_positions_for(other_branch):
        return [p for p, pl in pillars4 if p != "day" and pl.get("branch") == other_branch]

    by_key = {}

    def _add(ev):
        k = (ev["kind"], ev.get("pair") or ev.get("letters"))
        if k in by_key:
            merged = list(dict.fromkeys((by_key[k].get("other_positions") or []) + (ev.get("other_positions") or [])))
            by_key[k]["other_positions"] = merged
        else:
            by_key[k] = ev

    for it in inter.get("육합") or []:
        pair = str(it.get("pair") or "")
        if len(pair) == 2 and day_branch in pair:
            other = pair[1] if pair[0] == day_branch else pair[0]
            pos = [p for p in ((it.get("positions") or {}).get(other) or []) if p != "day"] or other_positions_for(other)
            _add({"kind": "육합", "label": "육합(두 글자가 짝을 이룸)", "pair": pair, "element": it.get("element"),
                  "other": other, "other_positions": pos})
    for it in inter.get("충") or []:
        pair = str(it.get("pair") or "")
        if len(pair) == 2 and day_branch in pair:
            other = pair[1] if pair[0] == day_branch else pair[0]
            pos = [p for p in ((it.get("positions") or {}).get(other) or []) if p != "day"] or other_positions_for(other)
            _add({"kind": "충", "label": "충(맞부딪힘)", "pair": pair, "other": other,
                  "other_positions": pos, "goji": pair in ("辰戌", "丑未")})
    for key, kind in (("삼합", "삼합"), ("삼회", "삼회")):
        for it in inter.get(key) or []:
            letters = str(it.get("letters") or "")
            if day_branch in letters:
                others = [ch for ch in letters if ch != day_branch]
                _add({"kind": kind, "label": ("삼합(세 글자가 다 모여 %s 방향 완성)" % it.get("element")) if kind == "삼합" else ("삼회(세 글자가 한 방향으로 모임, %s 방향 완성)" % it.get("element")),
                      "letters": letters, "element": it.get("element"),
                      "other": "".join(others), "other_positions": [p for ch in others for p in other_positions_for(ch)]})
    for it in inter.get("반합_참고") or []:
        pair = str(it.get("pair") or "")
        if len(pair) == 2 and day_branch in pair:
            other = pair[1] if pair[0] == day_branch else pair[0]
            pos = [p for p in ((it.get("positions") or {}).get(other) or []) if p != "day"] or other_positions_for(other)
            _add({"kind": "반합", "label": "반합(참고)", "pair": pair, "element": it.get("element"),
                  "other": other, "other_positions": pos})
    events = list(by_key.values())

    # 형·해·자형 참고 표지 (기존 엔진 주 판정 배제 표지)
    marks = []
    for p, pl in pillars4:
        if p == "day":
            continue
        for m in _pair_marks(day_branch, pl.get("branch")):
            if m["kind"] in ("형", "해"):
                marks.append({"kind": m["kind"], "label": m["label"], "pair": m["pair"],
                              "other": pl.get("branch"), "other_pillar": p, "other_positions": [p]})
    return events, marks


def _other_natal_relations(receipt, day_branch):
    """일지와 무관한 원국 지지 간 합충 요약."""
    inter = receipt.get("interactions") or {}
    bits = []
    for it in inter.get("삼합") or []:
        if day_branch not in str(it.get("letters") or ""):
            bits.append("%s 삼합 %s 방향 완성(세 글자가 다 모임)" % (it.get("letters"), it.get("element")))
    for it in inter.get("삼회") or []:
        if day_branch not in str(it.get("letters") or ""):
            bits.append("%s 삼회 %s 방향 완성(세 글자가 한 방향으로 모임)" % (it.get("letters"), it.get("element")))
    for it in inter.get("육합") or []:
        pair = str(it.get("pair") or "")
        if len(pair) == 2 and day_branch not in pair:
            bits.append("%s 육합(%s, 두 글자가 짝을 이룸)" % (pair, it.get("element")))
    for it in inter.get("충") or []:
        pair = str(it.get("pair") or "")
        if len(pair) == 2 and day_branch not in pair:
            bits.append("%s 충(맞부딪힘)" % pair)
    return bits


# ---------------------------------------------------------------- 문장 조각
def _fmt_surface(items):
    return " · ".join("%s의 %s%s %s" % (_POS_GAN_KO.get(x.get("pillar"), x.get("pillar")), x.get("char"), _eun(x.get("char")), x.get("ten_god")) for x in items)


def _fmt_hidden(items):
    return " · ".join("%s %s 속 %s%s %s 기운으로 %s" % (_POS_KO.get(x.get("pillar"), x.get("pillar")), x.get("branch"), x.get("char"),
                                               _eun(x.get("char")), _s(x.get("role"), "지장간"), x.get("ten_god")) for x in items)


def _pos_names(positions):
    out = []
    for p in positions or []:
        if p in _POS_LONG and _POS_LONG[p] not in out:
            out.append(_POS_LONG[p])
    return " · ".join(out) if out else "다른 자리"


def _star_locations(group_counts, groups):
    stars = _stars_for(groups)
    surface, hidden = [], []
    for g in groups:
        block = group_counts.get(g) or {}
        for x in block.get("surface_chars") or []:
            if x.get("ten_god") in stars:
                surface.append({"pillar": x.get("pillar"), "char": x.get("char"), "ten_god": x.get("ten_god")})
        for x in block.get("hidden_chars") or []:
            if x.get("ten_god") in stars:
                hidden.append({"pillar": x.get("pillar"), "branch": x.get("branch"), "char": x.get("char"),
                               "role": x.get("role"), "ten_god": x.get("ten_god")})
    return surface, hidden


def _star_counts(surface, hidden, stars):
    counts = {s: 0 for s in stars}
    for x in surface + hidden:
        if x["ten_god"] in counts:
            counts[x["ten_god"]] += 1
    return counts


def _describe_group(gender, group, group_counts, dm):
    """한 배우자성 그룹(재성 또는 관성)의 글자 수·위치·정/편 결."""
    stars = _GROUP_ELEMENTS_POOL[group]
    block = group_counts.get(group) or {}
    surface, hidden = _star_locations(group_counts, (group,))
    counts = _star_counts(surface, hidden, stars)
    sc = int(block.get("surface_count") or len(surface))
    hc = int(block.get("hidden_count") or len(hidden))
    total = int(block.get("total") or (sc + hc))
    star_line = " · ".join("%s %d개" % (s, counts[s]) for s in stars)
    head = "%s은 %s로, 겉 천간에 %d개·지지 속 지장간에 %d개 — 모두 %d개다." % (group, star_line, sc, hc, total)
    bits = [head]
    if total == 0:
        bits.append("원국 여덟 글자에 %s%s 글자로는 보이지 않는다 — 인연의 별이 원국에 머물지 않고 운에서 들어오는 유형으로 읽는다." % (group, _i_ga(group)))
    elif sc > 0:
        bits.append("겉 천간에 드러나 있어 사람들에게 보이는 자리에서 인연의 결이 먼저 읽힌다.")
    else:
        bits.append("겉 천간에는 없고 지지 속에만 잠들어 있다 — 처음에는 속내를 잘 드러내지 않다가 가까워질수록 제 빛을 낸다.")
    locs = []
    if surface:
        locs.append("겉 하늘 글자(천간)에는 %s" % _fmt_surface(surface))
    if hidden:
        locs.append("땅 글자(지지) 속에는 %s" % _fmt_hidden(hidden))
    if locs:
        bits.append(". ".join(x.rstrip(".") for x in locs) + ".")
    jeong, pyeon = counts.get(stars[0], 0), counts.get(stars[1], 0)
    if jeong > 0 and pyeon > 0:
        bits.append("정(바른 쪽)과 편(치우친 쪽)이 함께 보인다 — 한 우물의 안정과 새 판을 넓히는 기세가 같이 있어, 마음이 어느 쪽으로 기울 때인지가 인연의 관건이 된다.")
    elif jeong > 0:
        bits.append("%s 한 갈래만 서 있어 한 결로 곧게 가는 인연을 택하는 편이다." % stars[0])
    elif pyeon > 0:
        bits.append("%s 한 갈래만 서 있어 틀에 갇히기보다 넓게 판을 벌리는 인연의 결이다." % stars[1])
    if total >= 3:
        bits.append("글자 수가 %d개로 넉넉하다 — 사람을 챙기고 인연이 드나드는 폭이 넓다. 중심을 정해 두지 않으면 기운이 여러 갈래로 흩어지기 쉬우니 한 사람에게 정하는 몫을 늘 되새기면 좋다." % total)
    elif total == 1:
        bits.append("글자 수가 하나로 모여 있어 인연의 결이 단출하고 또렷하다.")
    return {"text": " ".join(bits), "group": group, "surface": surface, "hidden": hidden, "counts": counts,
            "surface_count": sc, "hidden_count": hc, "total": total,
            "mixed": jeong > 0 and pyeon > 0}


def _relation_sentence(ev, day_branch):
    kind = ev.get("kind")
    other = ev.get("other") or ""
    opos = ev.get("other_positions") or []
    pos_txt = _pos_names(opos)
    if kind == "육합":
        gl = " ".join(_HE_GLOSS[p] for p in opos if p in _HE_GLOSS) or "서로 손을 잡고 한 방향으로 이어지는 쪽"
        return "나의 자리(일지) %s%s %s(%s)%s 육합(두 글자가 짝을 이룸, %s)으로 묶여 있다 — 배우자 자리가 그 자리와 손을 잡으니 %s." % (
            day_branch, _i_ga(day_branch), other, pos_txt, _gwa(other), _s(ev.get("element"), "合"), gl)
    if kind == "충":
        gl = " ".join(_CHONG_GLOSS[p] for p in opos if p in _CHONG_GLOSS) or "서로 다른 리듬이 맞부딪혀 판을 바꾸는 자극"
        txt = "나의 자리(일지) %s%s %s(%s)%s 충(맞부딪힘)한다 — 전통 해석은 맞부딪힘을 '변화·이동의 자극'으로 본다. %s%s 읽는다." % (
            day_branch, _i_ga(day_branch), other, pos_txt, _gwa(other), gl, _ro(gl))
        if ev.get("goji"):
            txt += " 네 창고 자리의 충(辰戌·丑未)은 몸이 강하고 조건이 갖춰질 때만 잠재된 결이 드러난다고 보는 신중한 해석이라 단정하지 않는다."
        return txt
    if kind == "삼합":
        return "나의 자리가 %s 삼합 %s 방향(세 글자가 다 모임)에 들어 한 방향의 기세가 크게 선다 — 가정·배우자 자리가 큰 흐름에 묶여 판이 커지는 결이다." % (
            _s(ev.get("letters")), _s(ev.get("element")))
    if kind == "삼회":
        return "나의 자리가 %s 삼회 %s 방향(세 글자가 한 방향으로 모임)에 들어 그 방향의 기운이 한쪽으로 모인다 — 가정의 색이 또렷해지는 결이다." % (
            _s(ev.get("letters")), _s(ev.get("element")))
    if kind == "반합":
        return "나의 자리가 %s 삼합 부분(세 글자 중 둘이 손잡음, 반합)으로 스치는 자리가 있다 — 세 글자가 다 모이지 않아 한 방향으로 완성됐다고 단정하지 않는다." % _s(ev.get("pair"))
    return ""


def _mark_sentence(m, day_branch):
    kind = m.get("kind")
    other = m.get("other") or ""
    pos_txt = _pos_names(m.get("other_positions") or [])
    if kind == "형":
        return "형(서로 갈리는 기운, 참고) 표지 — 나의 자리(일지) %s%s %s(%s)%s %s(%s). 전통 해석은 서로 맞대어 갈리는 결로 보지만, 기존 계산은 주 판정에서 빼고 참고로만 적는다." % (
            day_branch, _gwa(day_branch), other, pos_txt, _i_ga(other), _s(m.get("label"), "형 참고"), _s(m.get("pair")))
    if kind == "해":
        return "해(은근히 걸림, 참고) 표지 — 나의 자리(일지) %s%s %s(%s)%s %s로 스친다. 서운함이 속에 쌓이지 않게 말을 곧게 하는 편이 좋다는 전통의 참고 자리다." % (
            day_branch, _gwa(day_branch), other, pos_txt, _i_ga(other), _s(m.get("pair")))
    return ""


def _daeun_sentence(pillar, label, dm, day_branch, natal_set, stars):
    gz = pillar.get("ganzhi") or ""
    st, br = gz[0], gz[1]
    st_tg = ten_god(dm, st)
    mq = HIDDEN_MAIN.get(br, "")
    br_tg = ten_god(dm, mq) if mq else ""
    hit_st = st_tg in stars
    hit_br = br_tg in stars
    if hit_st and hit_br:
        star_txt = "천간과 지지가 모두 배우자성의 운으로 들어와 있다"
    elif hit_st or hit_br:
        star_txt = "배우자성의 운이 %s 쪽으로 들어와 있다" % ("천간" if hit_st else "지지")
    else:
        star_txt = "배우자성과 직접 겹치는 운은 아니다"
    rels = [m for m in _pair_marks(br, day_branch) if m["kind"] in ("육합", "충", "형", "해")]
    tri = _tri_completion(br, natal_set)
    rel_bits = []
    for m in rels:
        if m["kind"] == "육합":
            rel_bits.append("%s%s 육합(%s, 두 글자가 짝을 이룸)" % (br, _gwa(br), m.get("element")))
        elif m["kind"] == "충":
            rel_bits.append("%s%s 충(맞부딪힘)" % (br, _gwa(br)))
        elif m["kind"] == "형":
            rel_bits.append("%s%s %s" % (br, _gwa(br), m.get("label")))
        elif m["kind"] == "해":
            rel_bits.append("%s%s 해(은근히 걸림, 참고)" % (br, _gwa(br)))
    for t in tri:
        rel_bits.append(t["label"])
    if rel_bits:
        rel_txt = "지지 %s%s 일지 %s에 맞닿아 %s — 배우자궁을 직접 건드리는 구간이다" % (
            br, _eun(br), day_branch, ", ".join(rel_bits))
    else:
        rel_txt = "지지 %s%s 일지 %s%s 육합·충·형·해로 직접 부딪히는 자리는 없다 — 배우자궁을 흔들기보다 은은하게 지나가는 구간이다" % (
            br, _eun(br), day_branch, _gwa(day_branch))
    if label == "지금":
        head = "지금은 제%s번째 10년 흐름 %s(만 %s~%s세, %s~%s) 구간이다." % (
            _s(pillar.get("index")), gz, _s(pillar.get("start_age_man")), _s(pillar.get("end_age_man")),
            _s(pillar.get("start_date")), _s(pillar.get("end_date")))
    else:
        head = "다음은 제%s번째 10년 흐름 %s(만 %s~%s세, %s~%s)이며," % (
            _s(pillar.get("index")), gz, _s(pillar.get("start_age_man")), _s(pillar.get("end_age_man")),
            _s(pillar.get("start_date")), _s(pillar.get("end_date")))
    body = "천간 %s%s %s, 지지 %s 본기 %s%s %s — %s. %s." % (
        st, _eun(st), st_tg, br, mq, _eun(mq), br_tg, star_txt, rel_txt)
    return head + " " + body


def _year_signal(year, gz, dgz, natal_set, day_branch, dm, stars):
    """세운 간지 하나가 일지(배우자궁)·배우자성을 건드리는지 → 신호 dict 또는 None."""
    st, br = gz[0], gz[1]
    st_tg = ten_god(dm, st)
    mq = HIDDEN_MAIN.get(br, "")
    br_tg = ten_god(dm, mq) if mq else ""
    star_bits = []
    if st_tg in stars:
        star_bits.append("천간 %s(%s)" % (st, st_tg))
    if br_tg in stars:
        star_bits.append("지지 %s 본기 %s(%s)" % (br, mq, br_tg))
    rels = _pair_marks(br, day_branch)
    tri = _tri_completion(br, natal_set)
    main_rel = [m for m in rels if m["kind"] in ("육합", "충")]
    soft = [m for m in rels if m["kind"] in ("형", "해", "반합")]
    if not (star_bits or main_rel or tri or soft):
        return None
    labels = []
    notes = []
    for m in main_rel:
        if m["kind"] == "육합":
            labels.append("일지 육합(짝을 이룸)")
            notes.append("세운 지지 %s%s 나의 자리(일지) %s%s 육합(두 글자가 짝을 이룸, %s)으로 묶여 인연의 끈이 이어지는 자리다." % (br, _i_ga(br), day_branch, _gwa(day_branch), _s(m.get("element"), "合")))
        elif m["kind"] == "충":
            labels.append("일지 충(맞부딪힘)")
            notes.append("세운 지지 %s%s 나의 자리(일지) %s%s 충(맞부딪힘)해 자리 옮김·판 바뀜의 자극이 생기는 해다." % (br, _i_ga(br), day_branch, _eul(day_branch)))
    for t in tri:
        labels.append(t["label"])
        notes.append("세운 지지 %s%s 원국과 함께 %s — 판이 커지는 해다." % (br, _i_ga(br), t["label"]))
    if star_bits:
        labels.append("배우자성 운")
        notes.append("일간 기준 %s로 배우자성의 기운이 들어오는 해다." % " · ".join(star_bits))
    for m in soft:
        if m["kind"] == "반합":
            labels.append("일지 삼합 부분(반합, 참고)")
            notes.append("일지와 %s가 삼합 부분(세 글자 중 둘이 손잡음, 반합)으로 스치지만 한 방향으로 완성됐다고 단정하지 않는다." % _s(m.get("pair")))
        elif m["kind"] == "형":
            labels.append("형 참고")
            notes.append("일지에 형 참고 표지(%s)가 스친다." % _s(m.get("label"), "형"))
        elif m["kind"] == "해":
            labels.append("해 참고")
            notes.append("일지에 해 참고 표지(%s)가 스친다." % _s(m.get("pair")))
    priority = 0 if (main_rel or tri) else (1 if star_bits else 2)
    return {
        "year": year, "ganzhi": gz, "daeun_ganzhi": dgz or "—",
        "signal": " · ".join(labels), "note": " ".join(notes) + " 시기를 단정하지 않는 참고 표지다.",
        "priority": priority,
    }


# ---------------------------------------------------------------- 메인 빌더
def _fallback_section(reason=""):
    p1 = "배우자·가정 자리 — 원국의 일지·배우자 기운·맞물림과 부딪힘·태어난 달의 흐름을 읽을 계산값이 충분하지 않아 이 문단은 유보한다."
    p2 = "이 문단은 참고용 전통 명리 해석이며, 결혼 여부·배우자의 유무·시기를 단정하지 않는다. 입력값을 다시 확인해 주세요."
    if reason:
        p2 = p2 + " (" + str(reason)[:80] + ")"
    return {
        "id": SECTION_ID, "no": SECTION_NO, "title": SECTION_TITLE, "subtitle": SECTION_SUBTITLE,
        "paragraphs": [p1, p2],
        "facts": [{"k": "안내", "v": "참고용 전통 해석 — 단정 없음"}, {"k": "버전", "v": MODULE_VERSION}],
        "rows": [],
        "module_version": MODULE_VERSION,
        "axis": {"version": MODULE_VERSION, "status": "fallback"},
    }


def build_spouse_family_axis(receipt: dict) -> dict:
    """영수증(receipt) 하나 → 고전방 '배우자·가정 축' 섹션 dict.

    반환: {"id","no","title","subtitle","paragraphs","facts","rows","module_version","axis"}
    실패해도 예외를 밖으로 내지 않고 _fallback_section()을 돌려준다(안전 폴백).
    """
    try:
        return _build(receipt)
    except Exception as exc:  # noqa: BLE001 — 어떤 결손에도 화면이 깨지지 않게
        return _fallback_section(type(exc).__name__)


def _build(receipt):
    pil = receipt.get("pillars") or {}
    pillars4 = _natal_pillars(receipt)
    if not pillars4 or not isinstance(pil.get("day"), dict):
        return _fallback_section("일주 계산값 없음")

    gender = _gender_of(receipt)
    groups = _groups_for(gender)
    stars = _stars_for(groups)
    day = pil["day"]
    dm = day.get("stem") or ""
    dm_el = STEM_ELEMENT.get(dm, "")
    db = day.get("branch") or ""
    hidden_stems = receipt.get("hidden_stems") or {}
    by_pillar = hidden_stems.get("by_pillar") or {}
    ef = receipt.get("element_flags") or {}
    gc = ef.get("group_counts") or {}
    inter = receipt.get("interactions") or {}
    natal_branches = [pl.get("branch") for _, pl in pillars4 if pl.get("branch")]
    natal_set = set(natal_branches)
    hour = pil.get("hour") if isinstance(pil.get("hour"), dict) else None
    time_known = hour is not None

    # ---- 1) 배우자궁(일지)
    day_main_qi = day.get("branch_main_qi") or HIDDEN_MAIN.get(db, "")
    day_main_tg = day.get("branch_main_qi_ten_god") or (ten_god(dm, day_main_qi) if day_main_qi else "")
    day_main_group = _tg_group(day_main_tg)
    day_hidden = ((by_pillar.get("day") or {}).get("hidden")) or []
    for h in day_hidden:
        if not h.get("ten_god") and h.get("stem"):
            h["ten_god"] = ten_god(dm, h["stem"])
    day_hidden_txt = " · ".join("%s(%s·%s)" % (h.get("stem"), _s(h.get("role"), "지장간"), _s(h.get("ten_god"), "—")) for h in day_hidden) or "없음"
    day_hidden_stars = [h for h in day_hidden if h.get("ten_god") in stars]
    on_palace = day_main_group in groups
    if on_palace:
        palace_gloss = "배우자 기운이 나의 자리(일지)의 주된 기운에 바로 앉았으니 '자리와 별이 제자리' — 인연의 별이 가정 안에 제자리를 잡은 결이다."
    else:
        palace_gloss = _PALACE_GROUP_GLOSS.get(day_main_group, "배우자궁의 결을 읽는다.")
        if day_hidden_stars:
            palace_gloss += " 더불어 지장간 속에 %s가 숨어 있어, 배우자궁 안에 인연의 별이 함께 깃든 자리다." % " · ".join(
                dict.fromkeys(x["ten_god"] for x in day_hidden_stars))
    p1 = ("인연의 결 — 배우자 자리(일지). 일지 %s%s 배우자 자리로 삼는다. 일간(나를 뜻하는 글자) %s 기준으로 일지의 주된 기운(본기) %s%s %s이고, 속에 숨은 글자(지장간)는 %s이다. %s"
          % (db, _eul(db), _s(day.get("stem"), "—"), day_main_qi, _eun(day_main_qi), _s(day_main_tg, "—"), day_hidden_txt, palace_gloss))

    # ---- 2) 배우자성
    if gender == "M":
        lead2 = "배우자 기운(배우자성) — 남자는 정재·편재라는 재물 기운을 배우자 기운으로 본다. 내가 거두고 챙기는 자리의 별이 곧 인연의 자리다."
    elif gender == "F":
        lead2 = "배우자 기운(배우자성) — 여자는 정관·편관이라는 책임·자리 기운을 배우자 기운으로 본다. 나를 다스리고 방향을 세우는 자리의 별이 곧 인연의 자리다."
    else:
        lead2 = "배우자 기운(배우자성) — 성별 정보가 없어 재물 기운(정재·편재)·책임·자리 기운(정관·편관) 두 갈래를 함께 놓고 읽는다. 남자는 재물 기운, 여자는 책임·자리 기운만 본다."
    group_desc = [_describe_group(gender, g, gc, dm) for g in groups]
    p2 = lead2 + " " + " ".join(d["text"] for d in group_desc)

    # ---- 3) 합충
    day_events, day_marks = _natal_day_relations(receipt, db, pillars4)
    rel_sents = []
    for ev in day_events:
        s = _relation_sentence(ev, db)
        if s:
            rel_sents.append(s)
    for m in day_marks:
        s = _mark_sentence(m, db)
        if s:
            rel_sents.append(s)
    if not rel_sents:
        rel_sents.append("일지에는 다른 지지와 육합·삼합·삼회·충·형·해가 직접 걸리지 않았다 — 배우자궁이 홀로 서서 자기 리듬으로 여무는 결로 읽는다.")
    extra = _other_natal_relations(receipt, db)
    if extra:
        rel_sents.append("그 밖의 자리에는 %s가 놓여 있다." % " · ".join(dict.fromkeys(extra)))
    stem_hes = []
    for it in inter.get("천간_합_참고") or []:
        pair = str(it.get("pair") or "")
        if len(pair) == 2 and dm in pair:
            other = pair[1] if pair[0] == dm else pair[0]
            tg_other = ten_god(dm, other)
            if tg_other in stars:
                stem_hes.append("하늘 글자로는 나를 뜻하는 글자(일간) %s%s %s%s 천간합(하늘 글자끼리 손잡음, %s)을 이룬다 — 상대가 일간 기준 %s로 배우자 기운에 든다. 인연의 끈이 겉 천간에서 직접 맺어지는 결이다." % (
                    dm, _i_ga(dm), other, _gwa(other), _s(it.get("element"), "合"), tg_other))
            else:
                stem_hes.append("하늘 글자로는 나를 뜻하는 글자(일간) %s%s %s%s 천간합(하늘 글자끼리 손잡음, %s)을 이룬다 — 상대는 일간 기준 %s로, 인연의 별과는 다른 자리와 묶인 결이다." % (
                    dm, _i_ga(dm), other, _gwa(other), _s(it.get("element"), "合"), tg_other))
    if not stem_hes:
        stem_hes.append("나를 뜻하는 글자(일간)가 다른 하늘 글자와 천간합으로 묶인 자리는 없다.")
    p3 = "맞물림과 부딪힘 — 배우자 자리에 걸린 끈과 자극. " + " ".join(rel_sents + stem_hes)

    # ---- 4) 월지 흐름
    month = pil.get("month") or {}
    mb = month.get("branch") or ""
    bc = BRANCH_CLIMATE.get(mb, {})
    skey = _season_key(mb)
    sko = _SEASON_KO.get(bc.get("season", ""), "계절")
    sary = hidden_stems.get("month_saryeong") or {}
    commander = sary.get("commander") or ""
    cmd_role = sary.get("commander_role") or ""
    cmd_tg = ten_god(dm, commander) if commander else ""
    wang = _WANG_TABLE.get(skey, _WANG_TABLE["春"])
    wang_txt = " · ".join(
        "%s %s" % (el, st) for st in _WANG_ORDER for el, v in wang.items() if v == st)
    need_elements = ((receipt.get("three_axes") or {}).get("johu") or {}).get("need_elements") or []
    month_el = BRANCH_ELEMENT.get(mb, "")
    spouse_el_lines = []
    spouse_elements_all = []
    for g in groups:
        el = _group_element(dm_el, g)
        spouse_elements_all.append(el)
        stt = wang.get(el, "—")
        gloss = _WANG_GLOSS.get(stt, "")
        if month_el == el:
            rel_txt = "태어난 달의 땅 글자(월지)와 같은 오행이라 계절의 기운이 인연의 결로 곧장 이어진다"
        elif GENERATES.get(month_el) == el:
            rel_txt = "월지가 배우자성을 낳아 주니 가정·환경이 인연을 밀어 주는 결이다"
        elif GENERATES.get(el) == month_el:
            rel_txt = "배우자성이 월지를 낳아 주니 내 인연이 환경을 채워 주는 결이다"
        elif CONTROLS.get(month_el) == el:
            rel_txt = "월지가 배우자성을 다스리니 환경의 기준이 인연을 붙잡는 결이다"
        elif CONTROLS.get(el) == month_el:
            rel_txt = "배우자성이 월지를 다스리니 인연이 환경의 방향을 잡는 결이다"
        else:
            rel_txt = "월지와 배우자성이 서로 다른 결로 나란히 선다"
        if gender == "U":
            spouse_el_lines.append("배우자성 %s의 오행 %s%s 계절의 %s 자리 — %s. 월지의 오행 %s%s %s 사이로는 %s." % (
                g, el, _eun(el), stt, gloss, month_el, _gwa(month_el), el, rel_txt))
        else:
            spouse_el_lines.append("배우자성의 오행 %s%s 계절의 %s 자리 — %s. 월지의 오행 %s%s 배우자성의 오행 %s 사이로는 %s." % (
                el, _eun(el), stt, gloss, month_el, _gwa(month_el), el, rel_txt))
    if need_elements:
        hit_need = [el for el in dict.fromkeys(spouse_elements_all) if el in need_elements]
        if hit_need:
            need_txt = "타고난 여덟 글자의 온도·습도 균형(조후)이 필요로 하는 오행(%s) 안에 배우자 기운(배우자성)이 들어 있다 — 계절의 균형을 채우는 자리라 인연이 숨통이 되는 면이 있다." % "·".join(dict.fromkeys(need_elements))
        else:
            need_txt = "타고난 여덟 글자의 온도·습도 균형(조후)이 부르는 오행(%s)에는 배우자 기운(배우자성)이 없어, 인연의 결은 조후와 다른 축에서 읽는다." % "·".join(dict.fromkeys(need_elements))
    else:
        need_txt = ""
    p4 = ("태어난 달의 땅 글자(월지) 흐름 — 월지 %s%s %s 계절의 %s 자리다. 태어난 달을 다스리는 기운(사령)은 %s(%s)이고 일간(나를 뜻하는 글자) %s 기준으로 %s이다. 이 달의 계절 기세는 %s에 놓인다. %s %s"
          % (mb, _eun(mb), sko, _s(bc.get("position"), "—"), _s(commander, "—"), _s(cmd_role, "—"),
             _s(dm, "—"), _s(cmd_tg, "—"), wang_txt, " ".join(spouse_el_lines), need_txt)).strip()

    # ---- 5) 다가오는 시기 (대운 + 향후 10년 세운)
    dz = receipt.get("daeun") or {}
    dpillars = dz.get("pillars") or []
    cur_res = daeun_at(dz, REFERENCE_DATE) if dpillars else {"pillar": None}
    cur = cur_res.get("pillar")
    timing_sents = []
    cur_meta = None
    if cur:
        timing_sents.append(_daeun_sentence(cur, "지금", dm, db, natal_set, stars))
        cur_meta = {"index": cur.get("index"), "ganzhi": cur.get("ganzhi"), "start_date": cur.get("start_date"),
                    "end_date": cur.get("end_date"), "start_age_man": cur.get("start_age_man"), "end_age_man": cur.get("end_age_man")}
        nxt = None
        for p in dpillars:
            if int(p.get("index") or 0) == int(cur.get("index") or 0) + 1:
                nxt = p
                break
        if nxt:
            timing_sents.append(_daeun_sentence(nxt, "다음", dm, db, natal_set, stars))
    else:
        timing_sents.append("지금은 첫 대운 전이라 대운 흐름을 비워 두고, 아래 세운의 자리만 읽는다.")
    next_meta = None
    if cur:
        for p in dpillars:
            if int(p.get("index") or 0) == int(cur.get("index") or 0) + 1:
                next_meta = {"index": p.get("index"), "ganzhi": p.get("ganzhi"), "start_date": p.get("start_date"),
                             "end_date": p.get("end_date"), "start_age_man": p.get("start_age_man"), "end_age_man": p.get("end_age_man")}
                break

    raw_rows = []
    for y in range(TIMING_START_YEAR, TIMING_START_YEAR + TIMING_YEARS):
        gz = ck.seun_ganzhi(y)
        dres = daeun_at(dz, date(y, 7, 1)) if dpillars else {"pillar": None}
        dgz = (dres.get("pillar") or {}).get("ganzhi") if dres.get("pillar") else None
        sig = _year_signal(y, gz, dgz, natal_set, db, dm, stars)
        if sig:
            raw_rows.append(sig)
    if len(raw_rows) > TIMING_MAX_ROWS:
        keep = sorted(raw_rows, key=lambda r: (r["priority"], r["year"]))[:TIMING_MAX_ROWS]
        raw_rows = sorted(keep, key=lambda r: r["year"])
    rows = [{"year": r["year"], "ganzhi": r["ganzhi"], "daeun_ganzhi": r["daeun_ganzhi"],
             "signal": r["signal"], "note": r["note"]} for r in raw_rows]
    if rows:
        years_txt = " · ".join("%d년" % r["year"] for r in rows)
        timing_sents.append("앞으로 10년(%d~%d) 가운데 세운이 일지나 배우자성을 건드리는 해는 %s이다(아래 표). 이런 해는 인연·가정의 판이 움직이기 쉬운 '때의 결'로 읽는 참고 표지이며, 결혼·이사 같은 일이 그 해에 일어난다고 단정하지 않는다." % (
            TIMING_START_YEAR, TIMING_START_YEAR + TIMING_YEARS - 1, years_txt))
    else:
        timing_sents.append("앞으로 10년(%d~%d) 동안 세운이 일지나 배우자성을 직접 건드리는 해는 드물다 — 조용한 흐름으로 읽는다." % (
            TIMING_START_YEAR, TIMING_START_YEAR + TIMING_YEARS - 1))
    p5 = "다가오는 시기 — " + " ".join(timing_sents)

    # ---- 6) 가정 축
    def _relations_with(pillar):
        evs = [e for e in day_events if pillar in (e.get("other_positions") or [])]
        mks = [m for m in day_marks if pillar in (m.get("other_positions") or [])]
        return evs, mks

    def _family_clause(pillar, name):
        evs, mks = _relations_with(pillar)
        parts = []
        for e in evs:
            if e["kind"] == "육합":
                parts.append("%s%s 六合(%s)" % (e.get("other"), _gwa(e.get("other")), _s(e.get("element"), "合")))
            elif e["kind"] == "충":
                parts.append("%s%s 沖" % (e.get("other"), _gwa(e.get("other"))))
            elif e["kind"] in ("삼합", "삼회"):
                parts.append("%s %s" % (e.get("letters"), e.get("label")))
            elif e["kind"] == "반합":
                parts.append("%s 반합(참고)" % e.get("pair"))
        for m in mks:
            if m["kind"] == "형":
                parts.append("%s %s" % (m.get("other"), _s(m.get("label"), "형 참고")))
            elif m["kind"] == "해":
                parts.append("%s 해 참고(%s)" % (m.get("other"), m.get("pair")))
        if not parts:
            return "%s%s 일지 %s 사이에는 직접 합충이 없어 각자 결을 지키며 담백하게 나란히 서 있다" % (name, _gwa(name), db)
        return "%s%s 일지 %s 사이에 %s 자리가 놓여 있다" % (name, _gwa(name), db, " · ".join(dict.fromkeys(parts)))

    fam_bits = [_family_clause("month", "부모·가업 자리인 태어난 달의 땅 글자(월지)")]
    if time_known:
        fam_bits.append(_family_clause("hour", "자녀·말년 자리인 시지(태어난 시각의 땅 글자)"))
    else:
        fam_bits.append("태어난 시간이 없어 자녀·말년 자리(시지)는 유보한다 — 태어난 달의 땅 글자(월지)와 일지 두 자리로만 가정 축을 읽는다")
    in_cnt = int((gc.get("인성") or {}).get("total") or 0)
    sh_cnt = int((gc.get("식상") or {}).get("total") or 0)
    fam_bits.append("가정 안에서 일간이 받는 기운은 받아들임·배움(인성) %d개(나를 감싸고 채워 주는 기운), 표현(식상) %d개(내가 쏟아내고 돌보는 기운)다" % (in_cnt, sh_cnt))
    if in_cnt > 0 and sh_cnt > 0:
        fam_bits.append("받는 기운과 내어 주는 기운이 함께 있어 주고받는 살림이 어울린다")
    elif in_cnt == 0 and sh_cnt == 0:
        fam_bits.append("받는 기운과 내어 주는 기운이 모두 원국에 글자로는 드러나지 않아, 살림의 온기는 운과 생활에서 채워 가는 쪽으로 읽는다")
    elif in_cnt == 0:
        fam_bits.append("인성이 글자로는 드러나지 않아 감싸 주는 기운은 내가 만들어 가는 쪽으로 읽는다")
    elif sh_cnt == 0:
        fam_bits.append("식상이 글자로는 드러나지 않아 돌보는 표현은 말보다 챙김으로 나오는 쪽으로 읽는다")
    p6 = "가정 축 — " + ". ".join(fam_bits) + "."

    # ---- 7) 안내·한계·폴백
    notes = []
    notes.append("이 문단은 타고난 여덟 글자의 일지·배우자 기운(배우자성)·맞물림·부딪힘(합충)·태어난 달의 땅 글자(월지) 흐름과 10년 흐름·한 해 흐름 간지가 맞닿는 자리만 읽어 엮은 참고용 전통 해석이다. 결혼 여부·배우자의 유무·인연의 시기와 결과를 단정하지 않으며, 맞고 틀림을 미리 장담하지도 않는다.")
    notes.append("맞물림·부딪힘은 온도·습도 균형(조후)·기운 세기(억부)·짜인 틀(격국) 점수에 넣지 않는 구조 참고 표지이고, 형·해는 전통 표기 참고로만 적었다.")
    if not time_known:
        notes.append("태어난 시간이 없어 시주를 뺀 3주(연·월·일) 기준으로 읽었다 — 시지가 더해지면 가정 축의 뒷자리가 달라질 수 있다.")
    bflags = []
    for b in ((receipt.get("time_resolution") or {}).get("boundary_flags") or []):
        if b.get("code") in ("LATE_JASI_BOUNDARY", "SOLAR_TERM_BOUNDARY_1MIN", "AMBIGUOUS_LOCAL_TIME"):
            bflags.append(b.get("code"))
    if bflags:
        notes.append("태어난 시각이 자정·절기 경계에 가까워 시지·일주가 갈릴 수 있다 — 기본 산출 원국 기준 참고 해석이니 경계 안내 배지와 함께 읽어 주세요.")
    if gender == "U":
        notes.append("성별 정보가 없어 배우자성을 재성·관성 두 갈래로 병기했다 — 성별을 알면 남명은 재성, 여명은 관성만 읽는다.")
    p7 = " ".join(notes)

    paragraphs = [p1, p2, p3, p4, p5, p6, p7]

    # ---- facts
    facts = [
        {"k": "배우자 자리(일지)", "v": "%s · 주된 기운(본기) %s(%s) · 땅 속 숨은 글자(지장간) %s" % (db, day_main_qi, _s(day_main_tg, "—"), day_hidden_txt)},
        {"k": "배우자성", "v": "%s — %s" % (_group_label(gender), " / ".join(
            "%s %d개(겉 %d·속 %d)" % (d["group"], d["total"], d["surface_count"], d["hidden_count"]) for d in group_desc))},
        {"k": "태어난 달의 땅 글자(월지) · 그 달을 다스리는 기운(사령)", "v": "%s(%s·%s) · 사령 %s(%s·%s)" % (_s(mb), sko, _s(bc.get("position"), "—"), _s(commander, "—"), _s(cmd_role, "—"), _s(cmd_tg, "—"))},
    ]
    if day_events or day_marks:
        ev_labels = []
        for e in day_events:
            ev_labels.append("%s %s" % (e.get("other"), e.get("label")))
        for m in day_marks:
            ev_labels.append("%s %s" % (m.get("other"), m.get("label")))
        facts.append({"k": "배우자 자리 맞물림·부딪힘(합충)", "v": " · ".join(dict.fromkeys(ev_labels))})
    else:
        facts.append({"k": "배우자 자리 맞물림·부딪힘(합충)", "v": "직접 걸린 맞물림·부딪힘 없음"})
    if cur_meta:
        facts.append({"k": "지금 10년 흐름", "v": "제%s번째 10년 흐름 %s (%s~%s)" % (cur_meta["index"], cur_meta["ganzhi"], cur_meta["start_date"], cur_meta["end_date"])})
    if next_meta:
        facts.append({"k": "다음 10년 흐름", "v": "제%s번째 10년 흐름 %s (%s~%s)" % (next_meta["index"], next_meta["ganzhi"], next_meta["start_date"], next_meta["end_date"])})
    facts.append({"k": "안내", "v": "참고용 전통 해석 — 단정 없음"})
    facts.append({"k": "버전", "v": "spouse_family_axis " + MODULE_VERSION})

    # ---- structured axis (테스트·검증용)
    spouse_star_axis = {
        "gender": gender, "group": "·".join(groups), "label": _group_label(gender),
        "stars": list(stars),
        "groups": {d["group"]: {"total": d["total"], "surface_count": d["surface_count"],
                                "hidden_count": d["hidden_count"], "counts": d["counts"], "mixed": d["mixed"],
                                "surface": d["surface"], "hidden": d["hidden"]} for d in group_desc},
    }
    rel_axis = {
        "day_events": [{"kind": e["kind"], "label": e["label"], "pair": e.get("pair") or e.get("letters"),
                        "other": e.get("other"), "other_positions": e.get("other_positions") or [],
                        "element": e.get("element")} for e in day_events],
        "reference_marks": [{"kind": m["kind"], "label": m["label"], "pair": m["pair"], "other": m.get("other"),
                             "other_pillar": m.get("other_pillar")} for m in day_marks],
        "stem_he": [it.get("pair") for it in (inter.get("천간_합_참고") or []) if dm in str(it.get("pair") or "")],
        "other_natal": extra,
    }
    month_axis = {
        "branch": mb, "season": bc.get("season"), "season_key": skey, "season_ko": sko,
        "position": bc.get("position"), "climate_tag": bc.get("climate_tag"),
        "saryeong": {"commander": commander, "role": cmd_role, "ten_god": cmd_tg},
        "month_element": month_el, "spouse_elements": list(dict.fromkeys(spouse_elements_all)),
        "wang_table": {"season": skey, "spouse_states": {g: wang.get(_group_element(dm_el, g)) for g in groups}},
        "need_elements": list(need_elements),
        "spouse_in_need": bool(set(spouse_elements_all) & set(need_elements)),
    }
    axis = {
        "version": MODULE_VERSION, "status": "ok", "gender": gender,
        "day_master": {"stem": dm, "element": dm_el},
        "spouse_palace": {
            "branch": db, "element": BRANCH_ELEMENT.get(db, ""), "main_qi": day_main_qi,
            "main_qi_ten_god": day_main_tg, "main_qi_group": day_main_group,
            "hidden": [{"stem": h.get("stem"), "role": h.get("role"), "ten_god": h.get("ten_god")} for h in day_hidden],
            "is_spouse_star_on_palace": bool(on_palace),
            "hidden_has_spouse_star": bool(day_hidden_stars),
        },
        "spouse_star": spouse_star_axis,
        "relations": rel_axis,
        "month_flow": month_axis,
        "timing": {
            "reference_date": REFERENCE_DATE.isoformat(),
            "start_year": TIMING_START_YEAR, "years": TIMING_YEARS,
            "current_daeun": cur_meta, "next_daeun": next_meta,
            "rows": rows,
        },
        "family": {"month_day": [e for e in rel_axis["day_events"] if "month" in (e.get("other_positions") or [])],
                   "day_hour": [e for e in rel_axis["day_events"] if "hour" in (e.get("other_positions") or [])] if time_known else [],
                   "hour_known": time_known,
                   "in_seong_total": in_cnt, "sik_sang_total": sh_cnt},
        "fallbacks": {"gender_unknown": gender == "U", "time_unknown": not time_known, "boundary_flags": bflags},
    }

    return _josa.fix_obj({
        "id": SECTION_ID, "no": SECTION_NO, "title": SECTION_TITLE, "subtitle": SECTION_SUBTITLE,
        "paragraphs": paragraphs, "facts": facts, "rows": rows,
        "module_version": MODULE_VERSION, "axis": axis,
    })


__all__ = ["MODULE_VERSION", "REFERENCE_DATE", "SECTION_ID", "FORBIDDEN_TERMS",
           "build_spouse_family_axis", "_fallback_section"]
