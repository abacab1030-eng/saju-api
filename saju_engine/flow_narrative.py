# -*- coding: utf-8 -*-
"""사주날씨 v0.5.5.8 — 대운·세운·월운 · 궁합 만남 해의 무협지 서사 풀이.

- 개인: 10대운 · 2026~2035 세운 · 2027년 12절기 월운의 합·충·형·해와 조후 흐름을
  웅장하고 실속 있는 무협지 톤의 풍성한 문단으로 풀이한다(요약체 금지).
- 궁합: 두 사람의 대운·세운이 함께 만나는 해의 합·충 흐름을 이야기로 풀고
  그 해의 3D 장면(계절·날씨·오행 색·띠)을 함께 내려 화면이 장면을 바꿀 수 있게 한다.
- 원칙: 기존 계산값(영수증)만 읽는다 · 같은 입력 → 같은 문장 · 과장·공포·정확도 주장 금지.
  합충은 참고 표지로만 말하고, 결과를 단정하지 않는다.
"""
from datetime import date

from . import calendar_kr as ck
from .climate_alias import classify
from .constants import (
    BRANCH_CLIMATE, BRANCH_ELEMENT, BRANCH_SEASON, CHONG, CONTROLS, GENERATES, HIDDEN_MAIN,
    LAYER_SCALE, SANHE, SANHUI, SIX_HE, STEM_ELEMENT, STEM_HE, ten_god,
)
from .cumulative import climate_contribution
from .daeun import daeun_at
from .johu import hum_label, temp_label, temp_ko, hum_ko, state_label_ko
from .johu_chain import direction_score, layer_connection
from .pair_timing import temp_shift_for_year
from .weather_text import ALIASES
from . import josa as _josa

MODULE_VERSION = "v0.5.5.8"
REFERENCE_DATE = date(2026, 12, 28)
SEUN_START_YEAR = 2026
SEUN_YEARS = 10
WOLUN_YEAR = 2027
DAEUN_MAX = 10

_POS_KO = {"year": "연지", "month": "월지", "day": "일지", "hour": "시지"}
_POS_LONG = {"year": "뿌리 자리", "month": "부모·사회 자리", "day": "나의 자리", "hour": "꿈·앞날 자리"}
_SEASON_KEY = {"春": "spring", "夏": "summer", "秋": "autumn", "冬": "winter"}

_STEM_IMG = {
    "甲": "푸른 큰 나무", "乙": "유연한 덩굴", "丙": "환한 태양", "丁": "한자리를 비추는 등불", "戊": "큰 산",
    "己": "기름진 밭", "庚": "불에 달군 단단한 쇠", "辛": "맑은 보석", "壬": "넓은 큰 강", "癸": "조용한 이슬비",
}
_BRANCH_IMG = {
    "子": "겨울 나루의 찬 물결", "丑": "얼어붙은 초원의 씨앗", "寅": "봄을 가르는 호랑이", "卯": "꽃 피는 숲의 바람",
    "辰": "구름을 머금은 용", "巳": "여름 풀숲의 불꽃", "午": "한낮을 질주하는 말", "未": "볕에 데운 언덕",
    "申": "가을 바람의 칼날", "酉": "서리 내린 보석", "戌": "저녁 산등성의 불빛", "亥": "첫겨울 큰 강물",
}
_BRANCH_KO = {"子": "자", "丑": "축", "寅": "인", "卯": "묘", "辰": "진", "巳": "사", "午": "오", "未": "미", "申": "신", "酉": "유", "戌": "술", "亥": "해"}
_BRANCH_ANIMAL = {"子": "쥐", "丑": "소", "寅": "호랑이", "卯": "토끼", "辰": "용", "巳": "뱀", "午": "말", "未": "양", "申": "원숭이", "酉": "닭", "戌": "개", "亥": "돼지"}
_BRANCH_ZODIAC = {"子": "rat", "丑": "ox", "寅": "tiger", "卯": "rabbit", "辰": "dragon", "巳": "snake", "午": "horse", "未": "goat", "申": "monkey", "酉": "rooster", "戌": "dog", "亥": "pig"}
_ELEM_COLOR = {
    "木": ("초록", "#2f9e44"), "火": ("빨강·주황", "#e8590c"), "土": ("노랑·베이지", "#a16207"),
    "金": ("흰색·은색", "#64748b"), "水": ("파랑·남색", "#1c7ed6"),
}
_ELEM_KO = {"木": "나무", "火": "불", "土": "흙", "金": "쇠", "水": "물"}

# 참고 표지(기존 엔진 주 판정에서 배제된 형·해 포함 — 이 서사에서도 '참고'로만 말한다)
_SAMHYEONG = (("寅", "巳", "申"), ("丑", "戌", "未"))
_SANGHYEONG = {"子", "卯"}
_JAHYEONG = {"辰", "午", "酉", "亥"}
_HAE_PAIRS = ("子未", "丑午", "寅巳", "卯辰", "申亥", "酉戌")

# 금지 문구 — 공포 조장·단정·정확도 주장
FORBIDDEN_TERMS = (
    "이혼", "이별수", "상극이라", "망한다", "파탄", "사별", "천벌", "액운", "불행해진다", "재앙",
    "적중률", "정확도", "정확률", "확률", "유일한", "차별화", "보장한다", "틀림없이", "반드시 일어난다",
    "끔찍", "저주", "죽는다", "불길하다",
)


def _s(v, default="—"):
    if v is None:
        return default
    t = str(v).strip()
    return t if t else default


def _f(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _sg(v):
    return "%+.2f" % _f(v)


from .josa import has_batchim as _has_batchim, eun as _eun, eul as _eul, i as _i_ga, gwa as _gwa  # v0.5.5.10


def _season_of_branch(br):
    s = BRANCH_SEASON.get(br or "", "春")
    return _SEASON_KEY.get(s, "spring")


def _season_ko(season_key):
    return {"spring": "봄", "summer": "여름", "autumn": "가을", "winter": "겨울"}.get(season_key, "봄")


def _pair_marks(a, b):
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
    seen, uniq = set(), []
    for m in out:
        k = (m["kind"], m.get("label"), m.get("pair"))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(m)
    return uniq


def _tri_completion(branch, natal_set):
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
    pil = (receipt or {}).get("pillars") or {}
    out = []
    for p in ("year", "month", "day", "hour"):
        item = pil.get(p)
        if isinstance(item, dict) and item.get("stem") and item.get("branch"):
            out.append((p, item))
    return out


def _relations_period(gz, natal):
    """운 간지(gz)와 원국 기둥 사이의 합·충·형·해·천간합 신호를 모은다."""
    if not gz or len(gz) < 2:
        return []
    st, br = gz[0], gz[1]
    natal_set = {pl.get("branch") for _, pl in natal if pl.get("branch")}
    signals = []
    for pos, pl in natal:
        nbr = pl.get("branch")
        for m in _pair_marks(br, nbr):
            signals.append({**m, "pos": pos, "other": nbr})
        nst = pl.get("stem")
        pair = st + nst
        if (pair) in STEM_HE or ((nst or "") + st) in STEM_HE:
            key = pair if pair in STEM_HE else (nst + st)
            signals.append({"kind": "천간합", "label": "천간합(하늘 글자끼리 손잡음, %s)" % STEM_HE[key], "pair": key, "pos": pos, "other": nst})
    for m in _tri_completion(br, natal_set):
        signals.append({**m, "pos": "", "other": ""})
    # 중복 정리
    seen, out = set(), []
    for s in signals:
        k = (s.get("kind"), s.get("label"), s.get("pair"), s.get("pos"))
        if k in seen:
            continue
        seen.add(k)
        out.append(s)
    return out


def _signals_text(signals):
    if not signals:
        return ""
    bits = []
    for s in signals[:6]:
        pos = s.get("pos")
        where = _POS_LONG.get(pos, pos) if pos else ""
        pair = s.get("pair") or ""
        if s["kind"] == "천간합":
            a1 = pair[0] if len(pair) >= 2 else pair
            a2 = pair[1] if len(pair) >= 2 else ""
            bits.append("%s에서 %s와 %s가 %s" % (where or "하늘 글자", a1, a2, s["label"]))
        else:
            el = "(%s)" % s.get("element") if s.get("element") else ""
            bits.append("%s에서 %s%s %s" % (where or "땅 글자", pair, el, s["label"]))
    return " · ".join(bits)


def _signals_fact(signals):
    return [("%s %s" % (_POS_LONG.get(s.get("pos"), "땅 글자"), s.get("label") or s.get("kind"))).strip() for s in signals[:8]]


def _scene_for(gz, cum_temp, cum_hum, extra=None):
    if not gz or len(gz) < 2:
        gz = "甲子"
    st, br = gz[0], gz[1]
    season = _season_of_branch(br)
    el = STEM_ELEMENT.get(st, "木")
    color, hexc = _ELEM_COLOR.get(el, ("초록", "#2f9e44"))
    try:
        cls = classify(_f(cum_temp), _f(cum_hum))
        aid = cls.get("climate_alias_id") or ""
        al = ALIASES.get(aid) or {}
        wx = al.get("icon") or "breeze"
        alias_name = al.get("name") or ""
    except Exception:  # noqa: BLE001
        aid, wx, alias_name = "", "breeze", ""
    scene = {
        "season": season, "season_ko": _season_ko(season), "wx": wx, "alias_id": aid, "alias_name": alias_name,
        "element": el, "element_ko": _ELEM_KO.get(el, ""), "color": color, "color_hex": hexc,
        "zodiac_key": _BRANCH_ZODIAC.get(br, "rat"), "zodiac_animal": _BRANCH_ANIMAL.get(br, ""),
        "label": "%s · %s · %s빛" % (_season_ko(season), alias_name or "날씨", _ELEM_KO.get(el, "")),
    }
    if extra:
        scene.update(extra)
    return scene


_TG_KO = {
    "비견": "나와 같은 동료 기운", "겁재": "함께 겨루는 경쟁 기운", "식신": "꾸준히 표현하는 기운",
    "상관": "재치 있게 톡 튀는 표현 기운", "편재": "기회를 크게 굴리는 재물 기운", "정재": "차곡차곡 챙기는 재물 기운",
    "편관": "나를 깨우치는 기운", "정관": "약속과 기준을 지키는 기운", "편인": "남다르게 파고드는 기운",
    "정인": "배우고 품어 주는 기운",
}


def _tg_easy(tg):
    k = _TG_KO.get(str(tg))
    return "%s(%s)" % (tg, k) if k else str(tg)


def _daeun_items(receipt):
    pil = receipt.get("pillars") or {}
    day = pil.get("day") or {}
    dm = day.get("stem") or "甲"
    natal = _natal_pillars(receipt)
    natal_set = {pl.get("branch") for _, pl in natal if pl.get("branch")}
    nc = (receipt.get("johu") or {}).get("natal_climate") or {}
    nt, nh = _f(nc.get("temp_score")), _f(nc.get("hum_score"))
    items = []
    pillars = ((receipt.get("daeun") or {}).get("pillars") or [])[:DAEUN_MAX]
    for p in pillars:
        gz = _s(p.get("ganzhi"), "")
        if len(gz) < 2:
            continue
        st, br = gz[0], gz[1]
        c = climate_contribution(gz, LAYER_SCALE["대운"])
        ct, ch = nt + _f(c.get("temp_delta")), nh + _f(c.get("hum_delta"))
        tlab, hlab = temp_ko(temp_label(ct)), hum_ko(hum_label(ch))
        _dirn = direction_score(nc, c)
        sg = _relations_period(gz, natal)
        sg_txt = _signals_text(sg)
        st_tg = ten_god(dm, st)
        br_tg = ten_god(dm, HIDDEN_MAIN.get(br, st))
        start_y = _s(str(p.get("start_date") or "")[:4], "—")
        end_y = _s(str(p.get("end_date") or "")[:4], "—")
        idx = p.get("index", len(items) + 1)
        warm = "불씨를 더하는" if _f(c.get("temp_delta")) > 0.25 else ("찬 물을 붓는" if _f(c.get("temp_delta")) < -0.25 else "온도를 고르게 다스리는")
        moist = "물기를 더하는" if _f(c.get("hum_delta")) > 0.25 else ("바람을 말리는" if _f(c.get("hum_delta")) < -0.25 else "습도를 고르게 다스리는")
        p1 = (
            "제%d번째 10년 흐름 %s%s 문이 열린다. %s의 기운이 %s 위에 내려앉아, %s년에서 %s년까지 만 %s세에서 %s세의 긴 여정을 이끈다. "
            "겉으로 서는 별은 %s이고, 그 안쪽에서는 %s 기운이 함께 숨 쉰다. 강호의 수레바퀴가 한 칸 크게 돌아가는 구간이다."
            % (idx, gz, _eun(gz), _STEM_IMG.get(st, st), _BRANCH_IMG.get(br, br), start_y, end_y,
               _s(p.get("start_age_man")), _s(p.get("end_age_man")), _tg_easy(st_tg), br_tg)
        )
        if sg_txt:
            p2 = (
                "이 10년 흐름의 글씨 %s가 타고난 여덟 글자의 네 기둥에 닿는 자리를 펼쳐 보면 — %s. "
                "맞물리는 자리에서는 사방의 바람이 한쪽으로 모여 등불이 환해지고, 부딪히는 자리에서는 검이 칼집을 벗어나듯 새 판을 열려는 기운이 돈다. "
                "어느 쪽이든 길고 짧음을 단정하지 않고, 그 자극이 어느 기둥에 닿았는지만 차분히 새겨 두자."
                % (gz, sg_txt)
            )
        else:
            p2 = (
                "이 10년 흐름의 글씨 %s는 타고난 여덟 글자의 네 기둥과 날카롭게 맞물리거나 부딪히는 자리가 드물다. "
                "바람이 조용히 지나가듯 판을 흔들지 않는 구간이니, 오히려 스스로의 내공을 쌓고 터를 다지기에 넉넉한 자리다. "
                "큰 파도가 없는 바다는 배를 정박하기에 좋지만, 닻을 내리지 않으면 흐름을 놓치기 쉽다."
                % gz
            )
        p3 = (
            "온도·습도의 눈으로 보면 이 10년 흐름은 온도 %s·습도 %s 변화를 더해 누적 %s %s · %s %s이 된다. "
            "타고난 여덟 글자의 %s에서 %s %s 기운을 부르고, 기울어진 쪽은 %s 쪽으로 다스리는 흐름이다. "
            "뜨거움과 습함의 셈을 곁들여 읽되, 이 값은 흐름의 방향을 보여 주는 온도·습도 균형(조후)의 참고 눈금이다."
            % (_sg(c.get("temp_delta")), _sg(c.get("hum_delta")), tlab, _sg(ct), hlab, _sg(ch),
               (nc.get("state_label_ko") or state_label_ko(nc.get("temp_label"), nc.get("hum_label")) or "타고난 여덟 글자 기후"), warm, _gwa(warm), moist)
        )
        p4 = (
            "그래서 이 구간의 결은 — %s의 기운을 타고 %s의 자리를 가다듬는 긴 호흡이다. "
            "기세가 좋을 때는 한 걸음 더 나아가되, 물러설 틈을 남겨 두라. "
            "운은 사람을 옭매는 족쇄가 아니라, 어떤 계절의 바람을 등에 짊어지고 걸을지 알려 주는 참고의 나침반이다."
            % (_STEM_IMG.get(st, st), _BRANCH_IMG.get(br, br))
        )
        items.append({
            "id": "daeun-%d" % idx, "kind": "daeun", "key": "daeun-%d" % idx, "index": idx,
            "title": "제%d번째 10년 흐름 %s" % (idx, gz), "subtitle": "%s~%s · 만 %s~%s세" % (start_y, end_y, _s(p.get("start_age_man")), _s(p.get("end_age_man"))),
            "ganzhi": gz, "period": "%s ~ %s" % (_s(p.get("start_date")), _s(p.get("end_date"))),
            "direction": _dirn["direction"], "direction_label": _dirn["label"], "benefit": _dirn["benefit"],
            "paragraphs": [p1, p2, p3, p4], "story": "\n\n".join([p1, p2, p3, p4]),
            "signals": _signals_fact(sg), "signal_text": sg_txt or "타고난 여덟 글자와 직접 걸린 맞물림·부딪힘(합충) 없음",
            "scene": _scene_for(gz, ct, ch), "quote": "파도는 멀리서 오고, 배는 지금 물결을 읽는다.",
        })
    return items


def _seun_items(receipt):
    pil = receipt.get("pillars") or {}
    day = pil.get("day") or {}
    dm = day.get("stem") or "甲"
    natal = _natal_pillars(receipt)
    natal_set = {pl.get("branch") for _, pl in natal if pl.get("branch")}
    nc = (receipt.get("johu") or {}).get("natal_climate") or {}
    nt, nh = _f(nc.get("temp_score")), _f(nc.get("hum_score"))
    items = []
    for y in range(SEUN_START_YEAR, SEUN_START_YEAR + SEUN_YEARS):
        gz = ck.seun_ganzhi(y)
        st, br = gz[0], gz[1]
        res = daeun_at(receipt.get("daeun") or {}, date(y, 7, 1))
        dgz = res["pillar"]["ganzhi"] if res.get("pillar") else None
        shift = temp_shift_for_year(dgz, gz)
        hshift = round(climate_contribution(gz, LAYER_SCALE["세운"])["hum_delta"]
                       + (climate_contribution(dgz, LAYER_SCALE["대운"])["hum_delta"] if dgz else 0.0), 2)
        ct, ch = nt + shift, nh + hshift
        tlab, hlab = temp_ko(temp_label(ct)), hum_ko(hum_label(ch))
        _contrib_y = {"temp_delta": round(climate_contribution(gz, LAYER_SCALE["세운"])["temp_delta"]
                                        + (climate_contribution(dgz, LAYER_SCALE["대운"])["temp_delta"] if dgz else 0.0), 2),
                      "hum_delta": hshift}
        _dirn = direction_score(nc, _contrib_y)
        sg = _relations_period(gz, natal)
        sg_txt = _signals_text(sg)
        dsg = _relations_period(dgz, natal) if dgz else []
        dsg_txt = _signals_text(dsg)
        st_tg = ten_god(dm, st)
        br_tg = ten_god(dm, HIDDEN_MAIN.get(br, st))
        direction = "불길을 더해 뜨거운 쪽으로 미는" if shift > 0.25 else ("서늘한 물바람을 불어넣는" if shift < -0.25 else "온도를 크게 흔들지 않는")
        p1 = (
            "%d년 %s%s 해가 뜬다. %s의 기운이 %s 위에서 뱃머리를 돌리고, 겉으로는 %s·안쪽으로는 %s 별이 올라선다. "
            "입춘의 바람과 함께 새 해의 판이 열리고, 이 한 해는 %s 10년 흐름의 긴 물길 위에 놓인 작은 돛단배 같다."
            % (y, gz, _eun(gz), _STEM_IMG.get(st, st), _BRANCH_IMG.get(br, br), _tg_easy(st_tg), _tg_easy(br_tg), dgz or "지나가는")
        )
        if sg_txt:
            p2 = (
                "해의 땅 글자(지지) %s가 타고난 여덟 글자의 기둥에 닿는 자리를 보면 — %s. "
                "합으로 맞물린 자리는 사람과 일이 손을 잡듯 흐름이 부드러워지고, 부딪힌 자리는 익숙한 판을 한 번 뒤집어 보라는 신호로 읽는다. "
                "형·해처럼 미세한 참고 표지는 바람의 잔결이니 지나치게 무겁게 여기지 말고, 큰 맞물림·부딪힘(합충)의 자리부터 보라."
                % (br, sg_txt)
            )
        else:
            p2 = (
                "해의 땅 글자(지지) %s는 타고난 여덟 글자의 네 기둥과 직접 맞물리거나 부딪히는 자리가 드물다. "
                "바람이 잔잔히 스쳐 지나가는 해이니, 새 일을 크게 벌이기보다 해 오던 일의 매듭을 다듬기에 좋다. "
                "잔잔한 물결일수록 배의 균형을 잡기 쉬운 법이다."
                % br
            )
        if dgz and dsg_txt:
            p3 = (
                "그 해의 10년 흐름 %s%s 타고난 여덟 글자와 맺은 자리(%s) 위로 새 해의 기운이 겹친다. "
                "온도·습도로는 온도 %s 변화로 누적 %s %s · 습도 %s 변화로 누적 %s %s — %s 흐름이다. "
                "10년 흐름이라는 큰 강에 이 한 해의 물줄기가 합류하며, 어느 방향으로 물결이 부풀어 오르는지 살피는 해다."
                % (dgz, _eun(dgz), dsg_txt, _sg(shift), tlab, _sg(ct), _sg(hshift), hlab, _sg(ch), direction)
            )
        else:
            p3 = (
                "이 해의 온도·습도는 온도 %s 변화(누적 %s %s) · 습도 %s 변화(누적 %s %s)로, %s 흐름이다. "
                "10년 흐름의 큰 물길이 어디쯤인지와 함께 보면 한 해의 바람이 어느 쪽으로 부는지 더 또렷해진다."
                % (_sg(shift), tlab, _sg(ct), _sg(hshift), hlab, _sg(ch), direction)
            )
        p4 = (
            "그래서 %d %s년의 결은 — %s의 기운을 안고 %s의 자리를 한 번 매듭짓는 해다. "
            "물이 들어오면 그릇을 키우고, 물이 빠지면 바닥을 고르라. 이 해 하나로 긴 인생을 재단하지 말고, 지금 걸어가는 길의 풍향으로만 기억하라."
            % (y, gz, _STEM_IMG.get(st, st), _BRANCH_IMG.get(br, br))
        )
        items.append({
            "id": "seun-%d" % y, "kind": "seun", "key": "seun-%d" % y, "year": y,
            "title": "%d년 %s" % (y, gz), "subtitle": "%s 기준 · 그 해 10년 흐름 %s" % (gz, dgz or "—"),
            "ganzhi": gz, "daeun_ganzhi": dgz, "period": "%d 입춘 ~ %d 입춘 전" % (y, y + 1),
            "direction": _dirn["direction"], "direction_label": _dirn["label"], "benefit": _dirn["benefit"],
            "paragraphs": [p1, p2, p3, p4], "story": "\n\n".join([p1, p2, p3, p4]),
            "signals": _signals_fact(sg), "signal_text": sg_txt or "타고난 여덟 글자와 직접 걸린 맞물림·부딪힘(합충) 없음",
            "scene": _scene_for(gz, ct, ch), "quote": "한 해의 바람은 지나가도, 그 바람에 배운 돛의 각도는 남는다.",
        })
    return items


def _wolun_items(receipt):
    pil = receipt.get("pillars") or {}
    day = pil.get("day") or {}
    dm = day.get("stem") or "甲"
    natal = _natal_pillars(receipt)
    nc = (receipt.get("johu") or {}).get("natal_climate") or {}
    nt, nh = _f(nc.get("temp_score")), _f(nc.get("hum_score"))
    gz_y = ck.seun_ganzhi(WOLUN_YEAR)
    res = daeun_at(receipt.get("daeun") or {}, date(WOLUN_YEAR, 7, 1))
    dgz = res["pillar"]["ganzhi"] if res.get("pillar") else None
    t_shift = temp_shift_for_year(dgz, gz_y)
    h_shift = round(climate_contribution(gz_y, LAYER_SCALE["세운"])["hum_delta"]
                    + (climate_contribution(dgz, LAYER_SCALE["대운"])["hum_delta"] if dgz else 0.0), 2)
    base_t, base_h = nt + t_shift, nh + h_shift
    wins = [ck.jieqi_month_window(WOLUN_YEAR, m) for m in range(2, 13)] + [ck.jieqi_month_window(WOLUN_YEAR + 1, 1)]
    johu_lookup = (receipt.get("johu") or {}).get("lookup") or {}
    items = []
    _jieq_names = [w.get("jieqi_name") for w in wins] + ["입춘"]
    for i, w in enumerate(wins):
        mgz = ck.wolun_ganzhi(gz_y[0], w["branch"])
        st, br = mgz[0], mgz[1]
        c = climate_contribution(mgz, LAYER_SCALE["월운"])
        ct, ch = base_t + _f(c.get("temp_delta")), base_h + _f(c.get("hum_delta"))
        sg = _relations_period(mgz, natal)
        sg_txt = _signals_text(sg)
        tlab, hlab = temp_ko(temp_label(ct)), hum_ko(hum_label(ch))
        st_tg = ten_god(dm, st)
        dirn = direction_score(nc, c)
        try:
            lc = layer_connection(mgz, LAYER_SCALE["월운"], pil, johu_lookup, nc)
        except Exception:  # noqa: BLE001
            lc = {"gap_fill": 0.0, "supply_score": 0.0, "connect_score": 0.0, "steps": []}
        gap_fill = _f(lc.get("gap_fill"))
        start_kst, end_kst = ck.jie_window_kst(w)
        start = start_kst.strftime("%Y-%m-%d %H:%M")
        end = end_kst.strftime("%Y-%m-%d %H:%M")
        p1 = (
            "%d년 %s절기 — %s부터 %s까지, %s월(%s월) %s%s 바람이 분다. %s의 기운이 %s 위에 내려와 한 달의 수레를 굴린다. "
            "겉 별은 %s, 마음속에는 %s의 결이 흐른다."
            % (WOLUN_YEAR, _s(w.get("jieqi_name")), start, end, _BRANCH_KO.get(str(w.get("branch")), _s(w.get("branch"))), _s(w.get("branch")), mgz, _eun(mgz), _STEM_IMG.get(st, st),
               _BRANCH_IMG.get(br, br), _tg_easy(st_tg), _BRANCH_ANIMAL.get(br, ""))
        )
        _end_word = ("해소" if dirn.get("direction") == "해소" else ("심화" if dirn.get("direction") == "심화" else "중립"))
        _supply_txt = ("필요한 글자가 들어와 흐름이 잘 이어진다(공급 %.2f)" % gap_fill) if gap_fill >= 0.5 else (
            "필요한 글자는 거의 들어오지 않아 스스로의 리듬을 지키는 달이다(공급 %.2f)" % gap_fill)
        p2 = (
            "이 달의 조후(온도·습도 균형) 흐름을 먼저 보면 — 원국의 온도·습도 기준선에서 이 달의 기운이 %s 쪽으로 작용한다(방향 %s, 기여 온도 %s·습도 %s). "
            "120조후 기준으로 %s. "
            "합충보다 이 온도·습도 방향과 필요한 글자의 공급을 먼저 읽고, 한 달의 강약을 정하라."
            % (_end_word, dirn.get("label") or "중립", _sg(c.get("temp_delta")), _sg(c.get("hum_delta")), _supply_txt)
        )
        if sg_txt:
            p3 = (
                "참고로 이 달의 글씨 %s가 원국에 닿는 자리는 — %s. "
                "맞물린 자리에서는 미뤄 둔 이야기가 풀리고, 부딪힌 자리에서는 말과 일정을 한 번 다잡으라는 참고 표지일 뿐, 좋고 나쁨을 정하는 점수가 아니다. "
                "맞물림과 부딪힘(합충)은 좋고 나쁨의 재판이 아니라 그 달의 바람결로 읽는다. "
                "한 달 흐름(월운)의 눈금으로는 온도 %s·습도 %s를 더해 누적 %s %s · %s %s이 된다."
                % (mgz, sg_txt, _sg(c.get("temp_delta")), _sg(c.get("hum_delta")), tlab, _sg(ct), hlab, _sg(ch))
            )
        else:
            p3 = (
                "참고로 이 달의 글씨 %s는 원국과 크게 부딪히거나 맞물리지 않는 참고 표지다. "
                "맞물림과 부딪힘(합충)은 좋고 나쁨의 재판이 아니라 그 달의 바람결로 읽는다. "
                "한 달 흐름(월운)의 눈금으로는 온도 %s·습도 %s를 더해 누적 %s %s · %s %s이 된다. "
                "잔잔한 바람이 불어오는 달이니, 해 오던 리듬을 그대로 이어 가며 작은 숙제를 하나씩 마무리하기 좋다."
                % (mgz, _sg(c.get("temp_delta")), _sg(c.get("hum_delta")), tlab, _sg(ct), hlab, _sg(ch))
            )
        items.append({
            "id": "wolun-%d" % (i + 1), "kind": "wolun", "key": "wolun-%d" % (i + 1), "num": i + 1,
            "title": "%s~%s (%s월) · %s" % (_s(w.get("jieqi_name")), _s(_jieq_names[i + 1]), _s(w.get("branch")), mgz),
            "subtitle": "%s ~ %s" % (start, end), "ganzhi": mgz, "jieqi": _s(w.get("jieqi_name")),
            "period": "%s ~ %s" % (start, end), "paragraphs": [p1, p2, p3], "story": "\n\n".join([p1, p2, p3]),
            "direction": dirn.get("direction"), "direction_label": dirn.get("label"), "benefit": dirn.get("benefit"),
            "gap_fill": gap_fill,
            "signals": _signals_fact(sg), "signal_text": sg_txt or "타고난 여덟 글자와 직접 걸린 맞물림·부딪힘(합충) 없음",
            "scene": _scene_for(mgz, ct, ch), "quote": "한 달의 바람도 계절을 만들고, 계절은 다시 한 해를 만든다.",
        })
    return items


def _fallback_flow():
    return {"module_version": MODULE_VERSION, "status": "fallback", "daeun": [], "seun": [], "wolun": [],
            "note": "흐름 서사를 만들 계산값이 부족해요. 입력값을 다시 확인해 주세요."}


def build_flow_narratives(receipt: dict) -> dict:
    try:
        if not isinstance(receipt, dict) or not isinstance(receipt.get("pillars"), dict) or not receipt["pillars"].get("day"):
            return _fallback_flow()
        return {
            "module_version": MODULE_VERSION, "status": "ok",
            "reference_date": REFERENCE_DATE.isoformat(), "wolun_year": WOLUN_YEAR,
            "daeun": _daeun_items(receipt), "seun": _seun_items(receipt), "wolun": _wolun_items(receipt),
            "note": "맞물림·부딪힘(합충)은 온도·습도 균형(조후)·기운 세기(억부)·짜인 틀(격국) 점수에 넣지 않은 구조 참고 표지이며, 무협지 톤의 참고용 이야기다. 시기를 단정하지 않는다.",
        }
    except Exception:  # noqa: BLE001
        return _fallback_flow()


# ---------------------------------------------------------------- 궁합: 두 사람의 대운·세운이 만나는 해
def _pillars_from_names(names):
    out = []
    pos = ("year", "month", "day", "hour")
    for i, n in enumerate(names or []):
        if isinstance(n, str) and len(n) >= 2 and n[0] != "—":
            out.append((pos[i] if i < 4 else "hour", {"stem": n[0], "branch": n[1], "ganzhi": n[:2]}))
    return out


def _daeun_for_year(side_ov, year):
    cur = side_ov.get("current") or {}
    cgz = cur.get("ganzhi")
    if not cgz:
        return None
    try:
        ref = date(year, 7, 1).isoformat()
    except Exception:  # noqa: BLE001
        ref = "%d-07-01" % year
    cur_start, cur_end = _s(cur.get("start_date"), ""), _s(cur.get("end_date"), "")
    if cur_start and cur_end and cur_start <= ref <= cur_end:
        return cgz
    for sw in side_ov.get("switches") or []:
        sd = _s(sw.get("switch_date"), "")
        if sd and ref >= sd and sw.get("ganzhi"):
            return sw.get("ganzhi")
    return cgz


def _cross_marks(a_gz, b_gz):
    """두 사람의 운 간지 사이 관계(지지 합충·천간합)."""
    out = []
    if not (a_gz and b_gz and len(a_gz) >= 2 and len(b_gz) >= 2):
        return out
    for m in _pair_marks(a_gz[1], b_gz[1]):
        out.append({"who": "A↔B", "label": m.get("label"), "kind": m.get("kind"), "pair": a_gz[1] + b_gz[1], "element": m.get("element")})
    pair = a_gz[0] + b_gz[0]
    if pair in STEM_HE:
        out.append({"who": "A↔B", "label": "천간합(하늘 글자끼리 손잡음, %s)" % STEM_HE[pair], "kind": "천간합", "pair": pair})
    return out


def build_pair_flow_narratives(receipt: dict) -> dict:
    try:
        return _build_pair(receipt)
    except Exception:  # noqa: BLE001
        return {"module_version": MODULE_VERSION, "status": "fallback", "items": [],
                "note": "두 사람의 흐름 서사를 만들 계산값이 부족해요."}


def _build_pair(receipt: dict) -> dict:
    if not isinstance(receipt, dict) or not receipt.get("ok"):
        return {"module_version": MODULE_VERSION, "status": "fallback", "items": [], "note": "궁합 영수증이 없어요."}
    details = receipt.get("yearly_timeline_detail") or []
    summaries = receipt.get("person_summaries") or {}
    ov = receipt.get("daeun_overlap") or {}
    if not details or not summaries.get("a") or not summaries.get("b"):
        return {"module_version": MODULE_VERSION, "status": "fallback", "items": [], "note": "연도별 흐름이 없어요."}
    pa = _pillars_from_names(summaries["a"].get("pillars"))
    pb = _pillars_from_names(summaries["b"].get("pillars"))
    try:
        ca = classify(_f(summaries["a"].get("temp_score")), _f(summaries["a"].get("hum_score")))
        cb = classify(_f(summaries["b"].get("temp_score")), _f(summaries["b"].get("hum_score")))
        ala = (ALIASES.get(ca.get("climate_alias_id")) or {}).get("name") or summaries["a"].get("climate_label") or "A"
        alb = (ALIASES.get(cb.get("climate_alias_id")) or {}).get("name") or summaries["b"].get("climate_label") or "B"
    except Exception:  # noqa: BLE001
        ala, alb = summaries["a"].get("climate_label") or "A", summaries["b"].get("climate_label") or "B"
    items = []
    for d in details:
        year = d.get("year")
        gz = _s(d.get("seun_ganzhi"), "")
        if not year or len(gz) < 2:
            continue
        st, br = gz[0], gz[1]
        a_dgz = _daeun_for_year(ov.get("a") or {}, year)
        b_dgz = _daeun_for_year(ov.get("b") or {}, year)
        sg_a = _relations_period(gz, pa)
        sg_b = _relations_period(gz, pb)
        sg_ad = _relations_period(a_dgz, pa) if a_dgz else []
        sg_bd = _relations_period(b_dgz, pb) if b_dgz else []
        sg_ad_b = _relations_period(a_dgz, pb) if a_dgz else []
        sg_bd_a = _relations_period(b_dgz, pa) if b_dgz else []
        sg_cross = _cross_marks(a_dgz, b_dgz) + _cross_marks(gz, a_dgz) + _cross_marks(gz, b_dgz)
        a_up = _f(d.get("a_temp_shift")) > 0.25
        a_down = _f(d.get("a_temp_shift")) < -0.25
        b_up = _f(d.get("b_temp_shift")) > 0.25
        b_down = _f(d.get("b_temp_shift")) < -0.25
        if a_up and b_up:
            flow_word, wx = "함께 불길이 오르는 해", "sun"
            flow_line = "두 사람의 온기가 나란히 타오르니, 함께 벌이는 판에 속도가 붙고 말도 마음도 뜨거워지기 쉽다. 다만 둘 다 앞만 보고 달리면 그늘이 마를 수 있으니, 중간에 한 번 쉬어 가는 지혜가 필요하다."
        elif a_down and b_down:
            flow_word, wx = "함께 물러서 쉬어 가는 해", "frost"
            flow_line = "두 사람의 불씨가 나란히 가라앉아, 밖으로 달리기보다 안을 돌보고 쉬어 가기 좋은 해다. 잠잠함을 답답하게 여기지 말고, 서로의 온기를 곁에서 확인하라."
        elif (a_up and b_down) or (a_down and b_up):
            flow_word, wx = "엇갈려 서로를 채우는 해", "breeze"
            flow_line = "한 사람의 불이 오르면 다른 사람의 물이 식혀 주는 해다. 속도가 달라 답답할 수 있으나, 그 차이가 그대로 그릇을 채우는 물길이 된다."
        else:
            flow_word, wx = "잔잔한 물결 위에 배를 띄우는 해", "breeze"
            flow_line = "두 사람의 기운이 크게 흔들리지 않아, 해 오던 리듬을 다듬고 약속을 지키기에 좋은 해다."
        season = _season_of_branch(br)
        el = STEM_ELEMENT.get(st, "木")
        color, hexc = _ELEM_COLOR.get(el, ("초록", "#2f9e44"))
        scene = {"season": season, "season_ko": _season_ko(season), "wx": wx, "element": el, "element_ko": _ELEM_KO.get(el, ""),
                 "color": color, "color_hex": hexc, "zodiac_key": _BRANCH_ZODIAC.get(br, "rat"),
                 "zodiac_animal": _BRANCH_ANIMAL.get(br, ""), "label": "%s · %s · %s빛" % (_season_ko(season), flow_word, _ELEM_KO.get(el, ""))}
        sga_txt = _signals_text(sg_a)
        sgb_txt = _signals_text(sg_b)
        sgd_txt = _signals_text(sg_ad + sg_ad_b)
        sgdb_txt = _signals_text(sg_bd + sg_bd_a)
        cross_txt = _signals_text(sg_cross)
        p1 = (
            "%d년 %s%s 해가 두 사람의 하늘 위로 함께 떠오른다. %s의 기운이 %s 위에 내려앉아, A는 %s의 결로, B는 %s의 결로 한 해를 걸어간다. "
            "강호의 두 검객이 같은 계절의 바람을 등에 지고 나란히 길을 나서는 장면이다."
            % (year, gz, _eun(gz), _STEM_IMG.get(st, st), _BRANCH_IMG.get(br, br), ala, alb)
        )
        p2 = (
            "A의 타고난 여덟 글자에 닿는 해의 자리는 — %s. B의 타고난 여덟 글자에 닿는 자리는 — %s. "
            "같은 해의 글씨라도 두 사람의 기둥에 닿는 자리는 서로 다르다. 한쪽은 손을 잡는 합으로, 다른 쪽은 판을 뒤집는 부딪힘으로 읽히니, "
            "두 사람이 같은 말을 들어도 다르게 반응하는 이유가 여기에 있다."
            % (sga_txt or "타고난 여덟 글자와 직접 걸린 맞물림·부딪힘(합충) 없음", sgb_txt or "타고난 여덟 글자와 직접 걸린 맞물림·부딪힘(합충) 없음")
        )
        p3 = (
            "10년 흐름과 한 해 흐름이 만나는 자리를 펼치면 — A의 10년 흐름 %s%s 타고난 여덟 글자와 %s, 그 흐름이 B의 기둥에 닿아 %s. B의 10년 흐름 %s%s 타고난 여덟 글자와 %s, 그 흐름이 A의 기둥에 닿아 %s. "
            "두 사람의 10년 흐름 사이에는 %s. "
            "이 모든 자리는 좋고 나쁨의 점수가 아니라, 두 사람이 어느 자리에서 손을 맞잡고 어느 자리에서 서로 다른 박자를 배우는지 알려 주는 참고 표지다."
            % (_s(a_dgz), _gwa(_s(a_dgz)), sgd_txt or "직접 걸린 맞물림·부딪힘 없음", "부딪힘·맞물림의 자극",
               _s(b_dgz), _gwa(_s(b_dgz)), sgdb_txt or "직접 걸린 맞물림·부딪힘 없음", "서로 다른 리듬",
               cross_txt or "크게 부딪히거나 얽히는 자리가 드물어 잔잔한 물결처럼 이어진다")
        )
        p4 = (
            "온도·습도의 눈으로는 A의 온도 변화 %s·B의 온도 변화 %s로, %s. %s "
            "그 해의 장면은 %s 계절, %s 날씨, %s빛, %s띠 — 두 사람이 어깨를 맞대고 걸을 계절의 풍경이다. "
            "이 해 하나로 인연의 길고 짧음을 재단하지 말고, 두 사람이 함께 어떤 바람을 맞으며 걸어갈지 곁눈으로 살피는 참고의 지도로 삼으라."
            % (_sg(d.get("a_temp_shift")), _sg(d.get("b_temp_shift")), flow_word, flow_line,
               _season_ko(season), {"sun": "햇살", "frost": "서리", "breeze": "산들바람"}.get(wx, "바람"),
               _ELEM_KO.get(el, ""), _BRANCH_ANIMAL.get(br, ""))
        )
        headline = "%d %s — %s" % (year, gz, flow_word)
        items.append({
            "id": "pair-%d" % year, "key": "pair-%d" % year, "year": year, "title": "%d년 %s" % (year, gz),
            "subtitle": "A 10년 흐름 %s · B 10년 흐름 %s" % (_s(a_dgz), _s(b_dgz)), "ganzhi": gz,
            "a_daeun": a_dgz, "b_daeun": b_dgz, "headline": headline, "flow_word": flow_word,
            "paragraphs": [p1, p2, p3, p4], "story": "\n\n".join([p1, p2, p3, p4]),
            "signals": [x for x in (_signals_fact(sg_a) + _signals_fact(sg_b) + [c.get("label") or c.get("kind") for c in sg_cross]) if x][:10],
            "signal_text": " / ".join(x for x in (sga_txt or "A 맞물림·부딪힘 없음", sgb_txt or "B 맞물림·부딪힘 없음", cross_txt or "10년 흐름 사이는 잔잔") if x),
            "scene": scene, "quote": "두 갑의 배가 같은 바람을 만나면, 물결은 두 배의 노를 위해 갈라진다.",
        })
    return _josa.fix_obj({"module_version": MODULE_VERSION, "status": "ok", "items": items,
            "note": "두 사람의 10년 흐름·한 해 흐름이 만나는 해의 맞물림·부딪힘과 온도·습도 흐름을 참고로 풀어 쓴 이야기다. 관계의 결과나 시기를 단정하지 않는다."})


__all__ = ["MODULE_VERSION", "FORBIDDEN_TERMS", "build_flow_narratives", "build_pair_flow_narratives", "SEUN_START_YEAR", "SEUN_YEARS", "WOLUN_YEAR"]
