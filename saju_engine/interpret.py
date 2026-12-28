# -*- coding: utf-8 -*-
"""고정 코드 한글 사주 풀이 (v0.5) — 엔진 영수증의 실제 계산값만으로 문장을 조립한다.

원칙
- LLM·외부 API·사연 입력 없음 (0원 무료, 결정론적).
- 모든 문장은 calculate() / calculate_pair_timing() 영수증의 수치
  (원국 · 일간 · 조후 온도/습도/용신 · 지장간 · 십신 · 대운 · 세운 2026 丙午 / 2027 丁未)에만 근거한다.
- 사연 짝짓기 · 과적합 · 단정적 예언 · 공포 마케팅 문구를 쓰지 않는다.
- 카드마다 근거 1줄(`evidence`)을 함께 반환한다.

공개 API
    build_interpretation(receipt, reference_date=None) -> dict | None
    build_pair_summary(pair_receipt) -> str
"""
from datetime import date

from . import calendar_kr as ck
from .constants import BRANCH_CLIMATE, HIDDEN_MAIN, LAYER_SCALE, STEM_ELEMENT, ten_god
from .cumulative import climate_contribution
from .daeun import daeun_at
from .johu import temp_ko as _tko, hum_ko as _hko, state_label_ko as _state_ko

MODULE_VERSION = "v0.5"
REFERENCE_DATE = date(2026, 12, 25)   # v0.5 기준일 — "현재 대운" 판정에 쓴다(같은 입력 → 항상 같은 문장)
SEUN_YEARS = (2026, 2027)

PILLAR_KO = {"year": "연", "month": "월", "day": "일", "hour": "시"}
PILLAR_LOC_KO = {"year": "연간", "month": "월간", "day": "일간", "hour": "시주 천간"}

# 한자 글자의 한국식 읽기(조사 이/가 · 은/는 선택용)
_HANJA_READING = {
    "甲": "갑", "乙": "을", "丙": "병", "丁": "정", "戊": "무", "己": "기", "庚": "경", "辛": "신", "壬": "임", "癸": "계",
    "子": "자", "丑": "축", "寅": "인", "卯": "묘", "辰": "진", "巳": "사", "午": "오", "未": "미", "申": "신", "酉": "유", "戌": "술", "亥": "해",
}


def _josa(word, cons_form, vowel_form):
    """받침 유무에 맞는 조사를 고른다(한자는 한국식 읽기 기준)."""
    w = str(word or "")
    if not w:
        return vowel_form
    r = _HANJA_READING.get(w[-1], w[-1])
    has_batchim = "가" <= r <= "힣" and (ord(r) - 0xAC00) % 28 != 0
    return cons_form if has_batchim else vowel_form

GROUP_ORDER = ("관성", "재성", "식상", "비겁", "인성")

TEMP_HOT = ("燥熱", "暖", "偏暖")
TEMP_COLD = ("極寒", "寒", "偏寒")
HUM_DRY = ("過燥", "燥", "偏燥")
HUM_WET = ("過濕", "濕", "偏濕")

_DM_TEXT = {
    "甲": "甲木(갑목) 일간(나를 뜻하는 글자)은 굵은 나무처럼 곧게 뻗어 나가려는 기운으로, 새 일을 열고 앞으로 밀고 가는 쪽에 강점이 있는 편입니다.",
    "乙": "乙木(을목) 일간(나를 뜻하는 글자)은 덩굴·풀잎처럼 유연하게 주변을 타고 올라가는 기운으로, 상황에 맞춰 적응하고 끈질기게 이어 가는 쪽에 강점이 있는 편입니다.",
    "丙": "丙火(병화) 일간(나를 뜻하는 글자)은 해처럼 밝게 퍼지는 기운으로, 드러나서 표현하고 사람들 앞에서 활기를 얻는 쪽에 강점이 있는 편입니다.",
    "丁": "丁火(정화) 일간(나를 뜻하는 글자)은 촛불·등불처럼 한곳을 밝히는 기운으로, 겉은 차분해도 속의 열이 오래 남고 한 가지에 집중이 깊은 편입니다.",
    "戊": "戊土(무토) 일간(나를 뜻하는 글자)은 큰 산·큰 흙처럼 버티는 기운으로, 중심을 잡고 사람을 감싸는 쪽에 강점이 있는 편입니다.",
    "己": "己土(기토) 일간(나를 뜻하는 글자)은 기름진 밭흙처럼 다듬고 가꾸는 기운으로, 현실을 챙기고 주변을 살피는 쪽에 강점이 있는 편입니다.",
    "庚": "庚金(경금) 일간(나를 뜻하는 글자)은 벼려지지 않은 쇠처럼 단단하고 결단하는 기운으로, 옳고 그름을 분명히 하고 바로잡으려는 힘이 있는 편입니다.",
    "辛": "辛金(신금) 일간(나를 뜻하는 글자)은 보석·작은 칼처럼 맑고 날카로운 기운으로, 감각이 섬세하고 마무리를 다듬는 쪽에 강점이 있는 편입니다.",
    "壬": "壬水(임수) 일간(나를 뜻하는 글자)은 큰 강·바다처럼 넓게 흐르는 기운으로, 크게 보고 유연하게 움직이는 쪽에 강점이 있는 편입니다.",
    "癸": "癸水(계수) 일간(나를 뜻하는 글자)은 비·이슬처럼 스며드는 기운으로, 섬세하게 관찰하고 조용히 파고드는 쪽에 강점이 있는 편입니다.",
}

_GROUP_TOP_PHRASE = {
    "관성": "책임·규범·직함을 뜻하는 관성이 두드러져 맡은 일을 기준과 절차대로 챙기는 편으로 읽힙니다.",
    "재성": "현실·성과·관리를 뜻하는 재성이 두드러져 눈에 보이는 결과와 성과를 챙기는 편으로 읽힙니다.",
    "식상": "표현·생산을 뜻하는 식상이 두드러져 생각을 말·글·결과물로 꺼내 놓을 때 힘이 납니다.",
    "비겁": "자기 주관과 동료를 뜻하는 비겁이 두드러져 내 뜻을 세우고 함께 움직일 때 힘이 납니다.",
    "인성": "배움과 받아들이기를 뜻하는 인성이 두드러져 이해하고 정리해 두는 쪽이 편합니다.",
}

_STRENGTH_PHRASE = {
    "태약": "혼자 밀어붙이기보다 기운을 보충해 주는 환경과 사람 곁에서 힘이 나는 구조입니다.",
    "신약": "혼자 밀어붙이기보다 기운을 보충해 주는 환경과 사람 곁에서 힘이 나는 구조입니다.",
    "중화": "한쪽으로 기울지 않아 변수에 맞춰 균형을 잡는 구조입니다.",
    "신강": "스스로 에너지가 넉넉해 자기 판단으로 밀고 가는 구조입니다.",
    "태강": "스스로 에너지가 넉넉해 자기 판단으로 밀고 가는 구조입니다.",
}

_TENGOD_DAY_BRANCH_PHRASE = {
    "비견": "관계에서 대등한 동료 같은 감각을 중시하는 편으로 읽힙니다.",
    "겁재": "관계에서 대등한 동료 같은 감각을 중시하는 편으로 읽힙니다.",
    "식신": "관계에서 감정과 생각을 표현하는 쪽이 앞서는 편으로 읽힙니다.",
    "상관": "관계에서 감정과 생각을 표현하는 쪽이 앞서는 편으로 읽힙니다.",
    "정재": "관계에서 현실적으로 챙기고 맞춰 주는 쪽이 앞서는 편으로 읽힙니다.",
    "편재": "관계에서 현실적으로 챙기고 맞춰 주는 쪽이 앞서는 편으로 읽힙니다.",
    "정관": "관계에서 책임과 기준을 중시하는 편으로 읽힙니다.",
    "편관": "관계에서 책임과 기준을 중시하는 편으로 읽힙니다.",
    "정인": "관계에서 이해하고 받아 주는 쪽이 앞서는 편으로 읽힙니다.",
    "편인": "관계에서 이해하고 받아 주는 쪽이 앞서는 편으로 읽힙니다.",
}

_ELEMENT_KO = {"木": "나무", "火": "불", "土": "흙", "金": "쇠", "水": "물"}


def _f(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _sg(v):
    """부호 포함 소수 둘째 자리 — '+7.06'."""
    return "%+.2f" % _f(v)


def _term(year, no=3):
    """절기 시각(한국 표준시 KST naive). no=3 은 입춘. (v0.5.5.8-core: term_kst 단일 헬퍼)"""
    try:
        return ck.term_kst(year, no)
    except Exception:  # noqa: BLE001 — 절기 데이터 범위 밖이면 None
        return None


def _term_label(dt):
    if dt is None:
        return "—"
    return dt.strftime("%Y-%m-%d %H:%M")


def _seun_window(year):
    """세운 한 해의 절기 경계 — 입춘부터 다음 해 입춘 전까지."""
    start = _term(year, 3)
    end = _term(year + 1, 3)
    return {
        "year": year,
        "ganzhi": ck.seun_ganzhi(year),
        "start": _term_label(start),
        "end": _term_label(end),
    }


def _side_temp(label):
    if label in TEMP_HOT:
        return "hot"
    if label in TEMP_COLD:
        return "cold"
    return "neutral"


def _side_hum(label):
    if label in HUM_DRY:
        return "dry"
    if label in HUM_WET:
        return "wet"
    return "neutral"


def _flow_kind(status):
    s = str(status or "")
    if s.startswith("연결"):
        return "connected"
    if s.startswith("단절"):
        return "broken"
    return "weak"


def _find_link(links, a, b):
    for ln in links or []:
        if ln.get("from") == a and ln.get("to") == b:
            return ln.get("status")
    return None


def _shift_direction(temp_score, temp_label, shift):
    """세운 온도 변화(shift)가 원국 기울기에 어떤 방향인지 — 엔진 문턱(±0.25, ±0.8) 그대로."""
    if abs(shift) <= 0.25:
        return "변화가 거의 없는 중립 구간(±0.25 이내)"
    t = _f(temp_score)
    if t >= 2.2:
        return "원국의 %s 기울기를 더하는 방향" % temp_label
    if t <= -2.2:
        return "원국의 %s 기울기를 더하는 방향" % temp_label
    if 0.8 <= t < 2.2:
        if shift > 0:
            return "원국의 따뜻한 기울기를 더하는 방향"
        return "원국의 따뜻한 기울기를 덜어내는 방향"
    if -2.2 < t <= -0.8:
        if shift > 0:
            return "원국의 찬 기울기를 덜어내는 방향"
        return "원국의 찬 기울기를 더하는 방향"
    return "중화권에서 %s 쪽으로 이동하는 방향" % ("따뜻한" if shift > 0 else "서늘한")


def _group_totals(receipt):
    gc = ((receipt.get("element_flags") or {}).get("group_counts") or {})
    out = {}
    for g in ("인성", "비겁", "식상", "재성", "관성"):
        out[g] = int((gc.get(g) or {}).get("total") or 0)
    return out


def _top_bottom(totals):
    if not totals:
        return None, None
    vals = list(totals.values())
    if max(vals) == min(vals):
        return None, None
    top = max(GROUP_ORDER, key=lambda g: (totals.get(g, 0), -GROUP_ORDER.index(g)))
    low = min(GROUP_ORDER, key=lambda g: (totals.get(g, 0), GROUP_ORDER.index(g)))
    return top, low


def _climate_of(receipt):
    nc = (receipt.get("johu") or {}).get("natal_climate") or {}
    return {
        "temp": _f(nc.get("temp_score")),
        "hum": _f(nc.get("hum_score")),
        "tlabel": nc.get("temp_label") or "中和",
        "hlabel": nc.get("hum_label") or "中和",
        "extreme": bool(nc.get("extreme")),
        "provisional": bool(nc.get("provisional")),
    }


def _current_daeun(receipt, ref_date):
    daeun = receipt.get("daeun") or {}
    pillars = daeun.get("pillars") or []
    if not pillars:
        return None, None
    res = daeun_at(daeun, ref_date)
    cur = res.get("pillar")
    nxt = None
    if cur is not None:
        for p in pillars:
            if int(p.get("index", 0)) == int(cur.get("index", 0)) + 1:
                nxt = p
                break
    else:
        # 대운 전이면 첫 대운이 다음 대운
        try:
            first_start = date.fromisoformat(pillars[0]["start_date"])
            if ref_date < first_start:
                nxt = pillars[0]
        except Exception:  # noqa: BLE001
            nxt = None
    return cur, nxt


def _seun_detail(receipt, year, cur_daeun):
    gz = ck.seun_ganzhi(year)
    dgz = None
    if cur_daeun is not None:
        dgz = cur_daeun.get("ganzhi")
    if dgz is None:
        try:
            from .pair_timing import temp_shift_for_year  # 지연 import
            res = daeun_at(receipt.get("daeun") or {}, date(year, 7, 1))
            dgz = (res.get("pillar") or {}).get("ganzhi")
            shift = temp_shift_for_year(dgz, gz)
        except Exception:  # noqa: BLE001
            shift = 0.0
    else:
        from .pair_timing import temp_shift_for_year  # 지연 import
        shift = temp_shift_for_year(dgz, gz)
    return {"year": year, "ganzhi": gz, "daeun_ganzhi": dgz, "shift": round(_f(shift), 2),
            "window": _seun_window(year)}


def _safe_str(x):
    if x is None:
        return ""
    return str(x)


def build_interpretation(receipt, reference_date=None):
    """calculate() 영수증 → 한글 사주 풀이 dict (실패·비정상 영수증이면 None)."""
    if not isinstance(receipt, dict) or not receipt.get("ok"):
        return None
    ref = reference_date or REFERENCE_DATE

    pil = receipt.get("pillars") or {}
    dm = pil.get("day_master") or {}
    dm_stem = dm.get("stem") or ""
    dm_label = dm.get("label") or (dm_stem + (dm.get("element") or ""))

    year_p, month_p, day_p, hour_p = pil.get("year"), pil.get("month"), pil.get("day"), pil.get("hour")
    hour_known = isinstance(hour_p, dict)

    month_branch = (month_p or {}).get("branch") or ""
    month_tag = (month_p or {}).get("branch_climate_tag") or ""
    month_season = (month_p or {}).get("branch_season") or ""
    month_pos = (BRANCH_CLIMATE.get(month_branch) or {}).get("position") or ""

    cl = _climate_of(receipt)
    johu = receipt.get("johu") or {}
    lookup = johu.get("lookup") or {}
    need_raw = lookup.get("need_raw") or ""
    need_letters = lookup.get("need_letters") or []
    primary_letter = lookup.get("primary_letter") or (need_letters[0] if need_letters else "")
    presence = lookup.get("presence") or {}

    ta = receipt.get("three_axes") or {}
    eok = ta.get("eokbu") or {}
    gyk = ta.get("gyeokguk") or {}
    strength = eok.get("strength") or ""
    support_ratio = _f(eok.get("support_ratio")) * 100.0
    yong_elements = eok.get("yong_elements") or []
    structure = gyk.get("structure") or ""
    agreement = ta.get("agreement") or {}

    rm = ((receipt.get("root_map") or {}).get("day_master") or {})
    root_strength = rm.get("root_strength") or ""

    totals = _group_totals(receipt)
    top_g, low_g = _top_bottom(totals)

    cycle_links = (receipt.get("cycle_balance") or {}).get("links") or []
    flow_output_wealth = _find_link(cycle_links, "식상", "재성")
    flow_wealth_official = _find_link(cycle_links, "재성", "관성")

    flags = ((receipt.get("element_flags") or {}).get("flags") or {})
    five = ((receipt.get("element_flags") or {}).get("five_elements") or {})
    absent_total = five.get("absent_total_elements") or []

    hidden = receipt.get("hidden_stems") or {}
    touchgan = hidden.get("touchgan") or []
    commander = (hidden.get("month_saryeong") or {}).get("commander") or ""

    cur_d, next_d = _current_daeun(receipt, ref)
    seun26 = _seun_detail(receipt, SEUN_YEARS[0], cur_d)
    seun27 = _seun_detail(receipt, SEUN_YEARS[1], cur_d)

    provisional = cl["provisional"] or (not hour_known)

    # ================= headline =================
    dm_elem = dm.get("element") or STEM_ELEMENT.get(dm_stem, "")
    if cl["extreme"]:
        need_txt = ""
        if need_letters:
            need_txt = "·".join(need_letters)
        elif need_raw:
            need_txt = need_raw
        tail = "조후 균형 보완(%s)이 먼저인 사주" % need_txt if need_txt else "조후 균형이 먼저인 사주"
    else:
        side_t = _side_temp(cl["tlabel"])
        side_h = _side_hum(cl["hlabel"])
        if side_t == "hot" and side_h == "dry":
            tail = "더움·건조를 덜어내는 흐름이 핵심인 사주"
        elif side_t == "cold" and side_h == "wet":
            tail = "찬 기운과 습기를 덜어내는 흐름이 핵심인 사주"
        elif side_t == "neutral" and side_h == "neutral":
            tail = "온도·습도가 균형 잡혀 흐름을 고르게 쓰는 사주"
        else:
            tail = "%s 기운을 참고해 균형을 잡는 사주" % ("·".join(x for x in yong_elements) or "보완")
    headline = "%s 일간(나를 뜻하는 글자) · %s 여덟 글자(원국, %s·%s) — %s" % (
        dm_label, "%s·%s" % (_tko(cl["tlabel"]), _hko(cl["hlabel"])), cl["tlabel"], cl["hlabel"], tail)
    if provisional:
        headline += " (시각 미상 3주 기준)"

    # ================= personality =================
    p_sents = []
    p_sents.append(_DM_TEXT.get(dm_stem, "%s 일간의 기질을 읽습니다." % dm_label))
    p_sents.append(
        "태어난 달의 땅 글자(월지) %s(%s)%s '%s' 계절이라, 타고난 여덟 글자의 온도·습도 균형(조후)은 온도 %s %s · 습도 %s %s로 계산됩니다."
        % (month_branch or "—", month_pos or "—", _josa(month_branch, "이", "가"), month_tag or "—",
           _tko(cl["tlabel"]), _sg(cl["temp"]), _hko(cl["hlabel"]), _sg(cl["hum"]))
    )
    side_t = _side_temp(cl["tlabel"])
    side_h = _side_hum(cl["hlabel"])
    if cl["extreme"]:
        p_sents.append(
            "타고난 온도·습도가 한쪽으로 아주 치우친 구간(극단 한난조습)에 들어 있어, 주변 기후와 분위기에 기분이 따라 움직이기 쉬운 편입니다."
        )
    elif side_t == "neutral" and side_h == "neutral":
        p_sents.append("온도와 습도가 모두 고른 구간(중화권)이라 기질이 한쪽으로 크게 기울지 않는 편입니다.")
    else:
        t_txt = {"hot": "더운 쪽", "cold": "서늘한 쪽", "neutral": "고른 구간"}[side_t]
        h_txt = {"dry": "건조한 쪽", "wet": "습한 쪽", "neutral": "고른 구간"}[side_h]
        p_sents.append(
            "아주 치우친 구간은 아니고 온도는 %s(%s), 습도는 %s(%s)이라, 계절 변화에 흔들리는 폭이 크지 않은 편입니다."
            % (t_txt, cl["tlabel"], h_txt, cl["hlabel"])
        )
    if top_g and low_g:
        p_sents.append(
            "타고난 여덟 글자에 겉으로 드러난 글자(천간)와 땅 속에 숨은 글자(지장간)를 모두 세면 %s %d개가 가장 많고 %s %d개가 가장 적으며, %s"
            % (top_g, totals.get(top_g, 0), low_g, totals.get(low_g, 0), _GROUP_TOP_PHRASE.get(top_g, ""))
        )
    else:
        any_g = GROUP_ORDER[0]
        p_sents.append("타고난 여덟 글자의 열 가지 관계 기운(십신) 글자 수는 다섯 묶음이 모두 %d개로 고르게 퍼져 있습니다." % totals.get(any_g, 0))
    if touchgan:
        tg = touchgan[0] if isinstance(touchgan[0], dict) else {}
        where = (tg.get("transparent_in") or [])
        where_txt = "·".join(PILLAR_LOC_KO.get(w, w) for w in where) or "겉 천간"
        p_sents.append(
            "땅 속에 숨은 글자(지장간) %s 속 %s(%s)이 %s에 드러나(투출) %s 기운이 겉으로 보입니다."
            % (tg.get("branch") or "", tg.get("stem") or "", tg.get("role") or "",
               where_txt, tg.get("ten_god") or "")
        )
    p_sents.append(
        "땅 글자(지지)가 나를 받쳐 주는 힘(지지도) %s%%로 기운의 세기(억부)는 %s, 나를 뜻하는 글자(일간)의 뿌리(통근)는 %s이며 %s"
        % ("%.1f" % support_ratio, strength or "—", root_strength or "—",
           _STRENGTH_PHRASE.get(strength, "그 흐름을 큰 틀로 참고합니다."))
    )
    personality = " ".join(p_sents[:5])

    # ================= career_wealth =================
    c_sents = []
    gyk_phrase = "그 구조를 큰 틀로 참고합니다."
    if "관격" in structure:
        gyk_phrase = "규칙과 책임이 뚜렷한 일에서 기준을 세우고 챙기는 쪽이 강점으로 읽힙니다."
    elif "재격" in structure or "재" in structure:
        gyk_phrase = "현실적인 성과와 자원을 관리하는 쪽이 강점으로 읽힙니다."
    elif "인격" in structure or "인수격" in structure:
        gyk_phrase = "배움과 정리, 받아들인 것을 구조화하는 쪽이 강점으로 읽힙니다."
    elif "식신격" in structure or "상관격" in structure:
        gyk_phrase = "표현하고 만들어 내는 쪽이 강점으로 읽힙니다."
    elif "건록" in structure or "월겁" in structure or "양인" in structure:
        gyk_phrase = "스스로 주도권을 잡고 밀고 나가는 쪽이 강점으로 읽힙니다."
    c_sents.append(
        "태어난 달 기준으로 짜인 틀(격국)은 '%s'(월지 %s · 그 달을 다스리는 기운 사령 %s)이고, %s"
        % (structure or "—", month_branch or "—", commander or "—", gyk_phrase)
    )
    wealth_n = totals.get("재성", 0)
    wealth_excess_threshold = int((((receipt.get("element_flags") or {}).get("thresholds") or {}).get("group_excess") or {}).get("재성") or 3)
    if wealth_n == 0:
        wealth_txt = "재물 기운(재성)은 0개로 집계됐는데, 이는 재물의 유무·규모를 뜻하지 않으며 돈 자체보다 일의 기준과 의미가 앞서는 편으로만 읽습니다."
    elif wealth_n >= wealth_excess_threshold or flags.get("WEALTH_EXCESS"):
        wealth_txt = ("재물 기운(재성)은 많음 기준(%d개 이상)에 해당해 현실·성과·관리 쪽에 관심이 많이 쏠리는 구조입니다."
                      % wealth_excess_threshold)
    else:
        wealth_txt = "재물 기운(재성)은 많음·모자람 어느 쪽도 아닌 무난한 자리에 있습니다."
    c_sents.append(
        "열 가지 관계 기운(십신)의 글자 수(겉+속)는 책임·자리(관성) %d · 재물·결과(재성) %d · 표현(식상) %d · 동료·경쟁(비겁) %d · 받아들임·배움(인성) %d개이고, %s"
        % (totals.get("관성", 0), totals.get("재성", 0), totals.get("식상", 0),
           totals.get("비겁", 0), totals.get("인성", 0), wealth_txt)
    )
    f1 = _flow_kind(flow_output_wealth)
    f2 = _flow_kind(flow_wealth_official)
    f1_phrase = {
        "connected": "생각과 표현이 결과·소득으로 이어지는 통로가 열려 있고",
        "broken": "재능을 소득으로 바꾸는 통로는 의식적으로 만들어 가야 하고",
        "weak": "표현이 겉으로는 잘 드러나지 않고 속(지장간)에 기대어 이어지고",
    }[f1]
    f2_phrase = {
        "connected": "성과가 책임·자리로 이어지는 흐름도 연결되어 있습니다.",
        "broken": "성과를 조직·직함으로 잇는 흐름은 끊겨 있어 스스로 연결 고리를 만들어야 합니다.",
        "weak": "성과에서 책임·자리로 가는 흐름은 겉으로 약하고 속에 기대어 있습니다.",
    }[f2]
    c_sents.append(
        "기운이 돌아가는 길에서 표현→재물(식상→재성)은 '%s'로 %s, 재물→책임·자리(재성→관성)는 '%s'로 %s"
        % (flow_output_wealth or "—", f1_phrase, flow_wealth_official or "—", f2_phrase)
    )

    need_txt = need_raw or "·".join(need_letters)
    if primary_letter:
        pr = presence.get(primary_letter) or {}
        if pr.get("visible"):
            pres_txt = "겉 천간에 드러나 있어 필요 기운을 바로 쓸 수 있는 구조입니다."
        elif pr.get("hidden"):
            pres_txt = "겉 하늘 글자(천간)에는 없고 땅 속에 숨은 글자(지장간)에만 있어 필요 기운이 드러나기까지 시간이 걸리는 구조입니다."
        else:
            pres_txt = "타고난 여덟 글자에 글자로는 없어 그 기운을 환경과 선택으로 채우는 것이 과제로 남습니다."
        c_sents.append(
            "차고 더운 균형(조후)에 꼭 필요한 글자는 %s이고, 그중 %s%s %s"
            % (need_txt or "—", primary_letter, _josa(primary_letter, "은", "는"), pres_txt)
        )
    else:
        c_sents.append("차고 더운 균형(조후)에 꼭 필요한 글자는 %s입니다." % (need_txt or "—"))

    yong_txt = "·".join(yong_elements) if yong_elements else "—"
    agree_bits = []
    for k, label in (("johu∩eokbu", "조후·억부"), ("johu∩gyeokguk", "조후·격국"), ("eokbu∩gyeokguk", "억부·격국")):
        v = list(dict.fromkeys(agreement.get(k) or []))
        agree_bits.append("%s %s" % (label, "·".join(v) if v else "없음"))
    c_sents.append(
        "기운의 세기(억부) 기준으로 채워 줄 오행은 %s이고, 세 가지 기준(조후·억부·격국)이 겹치는 곳은 %s입니다 — 한쪽만 정답처럼 단정하지 않고 나란히 적어 읽습니다."
        % (yong_txt, ", ".join(agree_bits))
    )
    career_wealth = " ".join(c_sents[:5])

    # ================= health =================
    h_sents = []
    h_sents.append(
        "타고난 여덟 글자의 온도·습도 균형은 온도 %s %s · 습도 %s %s로 계산됐습니다%s."
        % (_tko(cl["tlabel"]), _sg(cl["temp"]), _hko(cl["hlabel"]), _sg(cl["hum"]),
           "(시주를 뺀 3주 기준 임시 계산)" if (provisional and not hour_known) else "")
    )
    if cl["extreme"]:
        h_sents.append("아주 치우친 구간(극단 한난조습)에 속해 계절 변화와 컨디션의 출렁임을 더 크게 타기 쉬운 편입니다.")
    else:
        h_sents.append("아주 치우친 구간은 아니어서 온도·습도에서 오는 부담은 비교적 크지 않은 편입니다.")
    advice = {
        ("hot", "dry"): "관리 포인트는 몸을 식히고 적셔 주는 쪽 — 수분, 휴식, 서늘한 환경처럼 열기와 건조함(熱·燥)을 덜어 주는 조건을 챙기는 것이 온도·습도 균형(조후)에 맞습니다.",
        ("hot", "wet"): "관리 포인트는 열과 습기를 함께 덜어 주는 쪽 — 통풍과 서늘한 휴식을 챙기는 것이 온도·습도 균형에 맞습니다.",
        ("cold", "dry"): "관리 포인트는 몸을 따뜻하게 하면서 마르지 않게 하는 쪽 — 온기와 수분을 함께 챙기는 것이 온도·습도 균형에 맞습니다.",
        ("cold", "wet"): "관리 포인트는 몸을 따뜻하게 하고 습기를 덜어 주는 쪽 — 온기, 환기, 건조한 환경을 챙기는 것이 온도·습도 균형에 맞습니다.",
        ("hot", "neutral"): "온도가 더운 쪽이라 몸을 식혀 주는 쪽(수분·휴식·서늘한 환경)을 신경 쓰는 것이 온도·습도 균형에 맞습니다.",
        ("cold", "neutral"): "온도가 서늘한 쪽이라 몸을 따뜻하게 하는 쪽(온기)을 신경 쓰는 것이 온도·습도 균형에 맞습니다.",
        ("neutral", "dry"): "습도가 건조한 쪽이라 적셔 주는 쪽(수분·가습)을 신경 쓰는 것이 온도·습도 균형에 맞습니다.",
        ("neutral", "wet"): "습도가 습한 쪽이라 습기를 덜어 주는 쪽(환기·건조한 환경)을 신경 쓰는 것이 온도·습도 균형에 맞습니다.",
        ("neutral", "neutral"): "온도·습도가 모두 고른 구간이라 한쪽으로 치우친 부담은 크지 않고 평소 리듬을 유지하는 것이 맞습니다.",
    }
    h_sents.append(advice.get((side_t, side_h), "온도·습도 균형을 살펴 계절에 맞게 쉬어 가는 것이 좋습니다."))
    if absent_total:
        absent_txt = ", ".join("%s(%s)" % (e, _ELEMENT_KO.get(e, e)) for e in absent_total)
        h_sents.append(
            "타고난 여덟 글자 집계에서 %s 기운이 0개입니다 — 온도·습도 참고용 사실일 뿐 건강 상태를 뜻하지는 않습니다."
            % absent_txt
        )
    else:
        h_sents.append("다섯 기운(오행)이 모두 타고난 여덟 글자에 글자로 남아 있습니다.")
    health = " ".join(h_sents[:4]) + " ※ 이 내용은 전통 해석의 온도·습도(조후) 이야기를 옮긴 참고이며, 의료 진단이 아닙니다."

    # ================= relationship =================
    r_sents = []
    day_branch = (day_p or {}).get("branch") or ""
    day_branch_tg = (day_p or {}).get("branch_main_qi_ten_god") or ""
    day_main_qi = (day_p or {}).get("branch_main_qi") or HIDDEN_MAIN.get(day_branch, "")
    r_sents.append(
        "전통적으로 태어난 날의 땅 글자(일지)를 배우자 자리로 보는데, 이 사주의 일지는 %s(%s)이고 그 속 주된 기운(본기)의 관계 이름이 '%s'이라서 %s"
        % (day_branch or "—", (day_p or {}).get("branch_element") or "—", day_branch_tg or "—",
           _TENGOD_DAY_BRANCH_PHRASE.get(day_branch_tg, "관계의 바탕을 일지의 오행으로 읽습니다."))
    )
    if cl["extreme"] and side_t == "hot":
        r_sents.append("타고난 온도·습도(조후)가 %s·%s 쪽이라 관계에서도 서로 숨 쉴 여백과 서늘한 휴식을 챙기는 것이 균형에 맞습니다."
                       % (_tko(cl["tlabel"]), _hko(cl["hlabel"])))
    elif cl["extreme"] and side_t == "cold":
        r_sents.append("타고난 온도·습도(조후)가 %s·%s 쪽이라 관계에서 따뜻한 말과 온기가 바탕이 될 때 균형이 잡힙니다."
                       % (_tko(cl["tlabel"]), _hko(cl["hlabel"])))
    elif cl["extreme"]:
        r_sents.append("타고난 온도·습도(조후)가 %s·%s 쪽이라 관계에서도 그 기울기를 덜어 주는 조건을 살피는 것이 좋습니다."
                       % (_tko(cl["tlabel"]), _hko(cl["hlabel"])))
    else:
        r_sents.append("타고난 온도·습도가 아주 치우친 편은 아니어서 관계에서 한쪽으로 크게 기울지 않는 편으로 읽힙니다.")
    rel_counts = "책임·자리(관성) %d · 동료·경쟁(비겁) %d · 받아들임(인성) %d개" % (totals.get("관성", 0), totals.get("비겁", 0), totals.get("인성", 0))
    if flags.get("OFFICIAL_EXCESS") or totals.get("관성", 0) >= 4:
        rel_note = "책임·자리 기운(관성)이 많아 상대에게 기준과 책임을 기대하는 쪽이 두드러집니다."
    elif flags.get("SEAL_EXCESS"):
        rel_note = "받아들이는 기운(인성)이 많아 상대를 이해하고 받아 주는 쪽이 두드러집니다."
    elif flags.get("PEER_EXCESS"):
        rel_note = "동료·경쟁 기운(비겁)이 많아 대등한 관계와 자기 주관을 중시하는 쪽이 두드러집니다."
    elif flags.get("OUTPUT_EXCESS") or totals.get("식상", 0) >= 3:
        rel_note = "표현하는 기운(식상)이 많아 감정 표현이 앞서는 쪽이 두드러집니다."
    else:
        rel_note = "다섯 관계 기운(십신)이 한쪽으로 쏠리지 않아 관계에서도 균형을 잡는 편입니다."
    r_sents.append("관계와 맞닿은 글자 수는 %s로, %s" % (rel_counts, rel_note))
    r_sents.append("두 사람 사이의 온도·습도 궁합과 흐름이 바뀌는 시기는 위쪽 '두 사람 궁합' 탭에서 이어서 볼 수 있습니다.")
    relationship = " ".join(r_sents[:4])

    # ================= timing =================
    t_sents = []
    if cur_d is not None:
        d_val = _f(climate_contribution(cur_d.get("ganzhi", ""), LAYER_SCALE["대운"]).get("temp_delta"))
        t_sents.append(
            "지금은 제%d번째 10년 흐름 %s 구간(만 %d~%d세, %s~%s)이고, 이 흐름의 땅 글자 %s%s '%s' 계절 기운이며 온도에 주는 변화는 %s입니다."
            % (int(cur_d.get("index", 0)), cur_d.get("ganzhi") or "—", int(cur_d.get("start_age_man", 0)),
               int(cur_d.get("end_age_man", 0)), cur_d.get("start_date") or "—", cur_d.get("end_date") or "—",
               cur_d.get("branch") or "—", _josa(cur_d.get("branch"), "은", "는"), cur_d.get("climate_tag") or "—", _sg(d_val))
        )
    else:
        pillars = (receipt.get("daeun") or {}).get("pillars") or []
        if pillars:
            p0 = pillars[0]
            t_sents.append(
                "기준일 %s에는 아직 10년 흐름 시작 전(첫 10년 흐름 %s, %s 시작, 만 %d세)입니다."
                % (ref.isoformat(), p0.get("ganzhi") or "—", p0.get("start_date") or "—",
                   int(p0.get("start_age_man", 0)))
            )
        else:
            t_sents.append("10년 흐름 정보가 없어 이 부분은 생략합니다.")
    if next_d is not None:
        t_sents.append(
            "다음 10년 흐름은 %s(%s 시작, 만 %d세)입니다."
            % (next_d.get("ganzhi") or "—", next_d.get("start_date") or "—", int(next_d.get("start_age_man", 0)))
        )
    for s in (seun26, seun27):
        gz = s["ganzhi"]
        tg_stem = ten_god(dm_stem, gz[0]) if dm_stem else "—"
        main_qi = HIDDEN_MAIN.get(gz[1], "")
        tg_branch = ten_god(dm_stem, main_qi) if (dm_stem and main_qi) else "—"
        w = s["window"]
        cum = cl["temp"] + s["shift"]
        t_sents.append(
            "%d년 %s는 절기상 입춘 %s부터 입춘 %s 전까지이고, 나를 뜻하는 글자(일간) 기준으로 하늘 글자(천간) %s%s '%s'·땅 글자(지지) %s의 주된 기운(본기) %s%s '%s'이며, 온도 변화 %s(누적 %s)로 %s입니다."
            % (s["year"], gz, w["start"], w["end"], gz[0], _josa(gz[0], "은", "는"), tg_stem,
               gz[1], main_qi or "—", _josa(main_qi, "은", "는"), tg_branch,
               _sg(s["shift"]), _sg(cum), _shift_direction(cl["temp"], cl["tlabel"], s["shift"]))
        )
    if len(t_sents) < 5:
        s26, s27 = seun26["shift"], seun27["shift"]
        sg26 = 0 if abs(s26) <= 0.25 else (1 if s26 > 0 else -1)
        sg27 = 0 if abs(s27) <= 0.25 else (1 if s27 > 0 else -1)
        if sg26 == 0 and sg27 == 0:
            t_sents.append("2026년과 2027년 모두 온도 변화가 중립 구간(±0.25 이내)에 머뭅니다.")
        elif sg26 == sg27:
            t_sents.append("2026년과 2027년이 같은 방향이라 이 온도 흐름이 2027년까지 이어집니다.")
        else:
            t_sents.append("2026년과 2027년은 온도 변화 방향이 달라 해마다 흐름이 바뀝니다.")
    timing = " ".join(t_sents[:5])

    # ================= summary_bullets =================
    need_bullet = need_txt or ("·".join(lookup.get("need_elements") or []) or "—")
    b1 = "%s 일간 · 타고난 여덟 글자 %s·%s — 조후 보완 %s" % (dm_label, _tko(cl["tlabel"]), _hko(cl["hlabel"]), need_bullet)
    if provisional:
        b1 += " (시각 미상 3주 기준)"
    b2 = "기운 세기(억부) %s(지지도 %s%%) · 짜인 틀(격국) %s · 뿌리(통근) %s" % (strength or "—", "%.1f" % support_ratio, structure or "—", root_strength or "—")
    if cur_d is not None:
        b3 = "제%d번째 10년 흐름 %s / 2026 丙午 %s · 2027 丁未 %s (온도 누적 %s → %s)" % (
            int(cur_d.get("index", 0)), cur_d.get("ganzhi") or "—",
            _sg(seun26["shift"]), _sg(seun27["shift"]),
            _sg(cl["temp"] + seun26["shift"]), _sg(cl["temp"] + seun27["shift"]))
    else:
        b3 = "2026 丙午 %s · 2027 丁未 %s (온도 누적 %s → %s)" % (
            _sg(seun26["shift"]), _sg(seun27["shift"]),
            _sg(cl["temp"] + seun26["shift"]), _sg(cl["temp"] + seun27["shift"]))
    summary_bullets = [b1, b2, b3]

    # ================= evidence (근거 1줄) =================
    evidence = {
        "personality": "일간 %s · 월지 %s(%s) · 조후 온도 %s %s / 습도 %s %s(%s·%s)%s · 십신 %s %d개 · 억부 %s %s%% · 통근 %s" % (
            dm_label, month_branch or "—", month_tag or "—", _tko(cl["tlabel"]), _sg(cl["temp"]), _hko(cl["hlabel"]), _sg(cl["hum"]),
            cl["tlabel"], cl["hlabel"], "·아주 치우침" if cl["extreme"] else "", top_g or "—", totals.get(top_g, 0) if top_g else 0,
            strength or "—", "%.1f" % support_ratio, root_strength or "—"),
        "career_wealth": "격국 %s(월지 %s 사령 %s) · 재성 %d개 · 순환 식상→재성 '%s'/재성→관성 '%s' · 조후 필요 %s · 억부 보완 %s" % (
            structure or "—", month_branch or "—", commander or "—", wealth_n,
            flow_output_wealth or "—", flow_wealth_official or "—", need_txt or "—", yong_txt),
        "health": "조후 온도 %s %s · 습도 %s %s(%s·%s)%s · 월지 %s '%s' · 없는 오행 %s" % (
            _tko(cl["tlabel"]), _sg(cl["temp"]), _hko(cl["hlabel"]), _sg(cl["hum"]),
            cl["tlabel"], cl["hlabel"], "·아주 치우침" if cl["extreme"] else "", month_branch or "—", month_tag or "—",
            ",".join(absent_total) if absent_total else "없음"),
        "relationship": "일지 %s(본기 %s·%s) · 관성 %d·비겁 %d·인성 %d · 조후 %s·%s(%s·%s)" % (
            day_branch or "—", day_main_qi or "—", day_branch_tg or "—",
            totals.get("관성", 0), totals.get("비겁", 0), totals.get("인성", 0),
            _tko(cl["tlabel"]), _hko(cl["hlabel"]), cl["tlabel"], cl["hlabel"]),
        "timing": "%s · 2026 丙午 %s~%s shift %s · 2027 丁未 %s~%s shift %s" % (
            ("대운 %s(%s~%s)" % (cur_d.get("ganzhi"), cur_d.get("start_date"), cur_d.get("end_date"))) if cur_d else "대운 전",
            seun26["window"]["start"], seun26["window"]["end"], _sg(seun26["shift"]),
            seun27["window"]["start"], seun27["window"]["end"], _sg(seun27["shift"])),
    }

    return {
        "module_version": MODULE_VERSION,
        "method": "고정 코드 규칙 조립 — 엔진 영수증 수치만 사용(LLM·외부 API 없음)",
        "reference_date": ref.isoformat(),
        "provisional": bool(provisional),
        "headline": headline,
        "personality": personality,
        "career_wealth": career_wealth,
        "health": health,
        "relationship": relationship,
        "timing": timing,
        "summary_bullets": summary_bullets,
        "evidence": evidence,
    }


def _relation_explain(temp_rel, hum_rel):
    def part(rel, axis):
        if "보완" in rel or "채워" in rel:
            if axis == "온도":
                return "온도는 한 사람이 더운 쪽이면 다른 사람은 서늘한 쪽이라 서로 빈 곳을 채워 주는 관계"
            return "습도도 한 사람이 건조한 쪽이면 다른 사람은 습한 쪽이라 서로 빈 곳을 채워 주는 관계"
        if "동조" in rel or "닮은" in rel:
            if axis == "온도":
                return "온도는 두 사람이 같은 방향(둘 다 더운 쪽 또는 둘 다 서늘한 쪽)이라 기운이 닮은 관계"
            return "습도도 두 사람이 같은 방향(둘 다 건조하거나 둘 다 습한 쪽)이라 기운이 닮은 관계"
        if axis == "온도":
            return "온도는 한쪽 점수가 가운데 구간(|점수| < 0.25)에 들어 어느 방향으로도 단정하지 않는 관계"
        return "습도도 한쪽 점수가 가운데 구간(|점수| < 0.25)에 들어 어느 방향으로도 단정하지 않는 관계"

    return part(temp_rel, "온도") + "이고, " + part(hum_rel, "습도") + "예요."


def build_pair_summary(pair_receipt):
    """calculate_pair_timing() 영수증 → 쉬운 한글 해석 (실패 시 빈 문자열).

    v0.5.5.8-core: 한자 명리 표지(極寒·濕, 보완(부호 반대), 교운일 등)를 쉬운 말로 풀어 쓴다.
    """
    if not isinstance(pair_receipt, dict) or not pair_receipt.get("ok"):
        return ""
    ps = pair_receipt.get("person_summaries") or {}
    a = ps.get("a") or {}
    b = ps.get("b") or {}
    cp = pair_receipt.get("climate_pair") or {}
    ov = pair_receipt.get("daeun_overlap") or {}

    def _who(name, p):
        tlab = p.get("temp_label") or ""
        hlab = p.get("hum_label") or ""
        if tlab and hlab:
            label = "%s, %s (%s·%s)" % (_tko(tlab), _hko(hlab), tlab, hlab)
        else:
            label = p.get("climate_label") or "—"
        mode = p.get("pillar_mode") or ""
        extra = " · 시각 미상 3주 기준" if mode.startswith("3주") else ""
        return "%s는 %s 기운(온도 %s, 습도 %s)%s" % (name, label, _sg(p.get("temp_score")), _sg(p.get("hum_score")), extra)

    def _rel_ko(rel, axis):
        if "보완" in rel or "채워" in rel:
            return "서로 채워 줌(반대 기운)"
        if "동조" in rel or "닮은" in rel:
            return "같은 방향(닮은 기운)"
        return "가운데"

    temp_rel_raw = cp.get("temp_relation") or "—"
    hum_rel_raw = cp.get("hum_relation") or "—"
    temp_rel = _rel_ko(temp_rel_raw, "온도")
    hum_rel = _rel_ko(hum_rel_raw, "습도")
    rel_sentence = _relation_explain(temp_rel_raw, hum_rel_raw)
    s1 = "%s, %s이고, 온도는 '%s'·습도는 '%s' 관계예요. %s" % (
        _who("A", a), _who("B", b), temp_rel, hum_rel, rel_sentence)

    oa = (ov.get("a") or {}).get("current") or {}
    ob = (ov.get("b") or {}).get("current") or {}
    nearest = ov.get("nearest_pair") or {}
    if nearest:
        within = bool(ov.get("within_18m_switch"))
        s2 = "지금 A는 %s 10년 흐름(%s~%s), B는 %s 10년 흐름(%s~%s)에 있고, 앞으로 %d년 안에 가장 가까운 '흐름이 바뀌는 날'은 %s일 차이라 18개월 기준 %s이에요." % (
            oa.get("ganzhi") or "—", oa.get("start_date") or "—", oa.get("end_date") or "—",
            ob.get("ganzhi") or "—", ob.get("start_date") or "—", ob.get("end_date") or "—",
            int(ov.get("window_years") or 10), nearest.get("gap_days", "—"), "이내" if within else "밖")
    else:
        s2 = "지금 A는 %s 10년 흐름(%s~%s), B는 %s 10년 흐름(%s~%s)에 있고, 앞으로 %d년 안에 두 사람의 흐름이 바뀌는 날을 나란히 놓고 비교할 짝은 없어요." % (
            oa.get("ganzhi") or "—", oa.get("start_date") or "—", oa.get("end_date") or "—",
            ob.get("ganzhi") or "—", ob.get("start_date") or "—", ob.get("end_date") or "—",
            int(ov.get("window_years") or 10))

    tl = pair_receipt.get("yearly_timeline") or []
    year_bits = []
    for row in tl[:2]:
        try:
            year, gz, ash, bsh, same = row[0], row[1], _f(row[4]), _f(row[5]), bool(row[6])
        except Exception:  # noqa: BLE001
            continue
        year_bits.append("%s %s에는 A %s·B %s로 %s" % (
            year, gz, _sg(ash), _sg(bsh), "같은 방향(닮은 기운)" if same else "다른 방향(엇갈린 기운)"))
    if year_bits:
        s3 = "%s이고, 점수나 좋고 나쁨을 단정하지 않고 온도·습도의 방향과 흐름이 바뀌는 시기, 해마다 움직이는 방향만 나란히 비교한 결과예요." % ", ".join(year_bits)
    else:
        s3 = "점수나 좋고 나쁨을 단정하지 않고 온도·습도의 방향과 흐름이 바뀌는 시기, 해마다 움직이는 방향만 나란히 비교한 결과예요."
    return " ".join(x for x in (s1, s2, s3) if x)


def _ko_josa(text, cons_form, vowel_form):
    """한글 받침 유무로 조사 선택(받침 있으면 cons_form, 없으면 vowel_form)."""
    s = str(text or "")
    if not s:
        return vowel_form
    ch = s[-1]
    if "가" <= ch <= "힣":
        return cons_form if (ord(ch) - 0xAC00) % 28 != 0 else vowel_form
    # 숫자·영문 등은 받침 판단 불가 → 받침 있는 쪽(을/이/은) 기본
    return cons_form


def _year_direction(shift):
    v = _f(shift)
    if v > 0.25:
        return "up"
    if v < -0.25:
        return "down"
    return "calm"


def _year_focus(a_shift, b_shift):
    from .weather_text import PAIR_YEAR_FOCUS
    da, db = _year_direction(a_shift), _year_direction(b_shift)
    if da == "up" and db == "up":
        return PAIR_YEAR_FOCUS["both_up"]
    if da == "down" and db == "down":
        return PAIR_YEAR_FOCUS["both_down"]
    if da == "calm" and db == "calm":
        return PAIR_YEAR_FOCUS["calm"]
    return PAIR_YEAR_FOCUS["mixed"]


def build_pair_cards(a_temp, a_hum, b_temp, b_hum, timeline, relations=None):
    """두 사람 궁합 핵심 카드 4종(고정 코드 문장) — 화면(JS)과 같은 규칙.

    입력은 두 사람의 조후 점수와 연도별 timeline([[year, gz, aDaeun, bDaeun, aShift, bShift, same], ...]).
    궁합 점수·결혼/이별 단정 없음.
    """
    from .weather_text import ALIASES, PAIR_CARD_TITLES, PAIR_NOTE_2027, PAIR_SITUATION
    ca = classify_pair_side(a_temp, a_hum)
    cb = classify_pair_side(b_temp, b_hum)
    pa, pb = ALIASES[ca["climate_alias_id"]]["pair"], ALIASES[cb["climate_alias_id"]]["pair"]

    # ① 우리가 끌리는 이유 — "A의 [특징]이 B에게 필요한 [필요]를 채워줘요"
    give_a, need_b = pa["give"], pb["need"]
    c1 = "A의 %s%s B에게 필요한 %s%s 채워줘요." % (
        give_a, _ko_josa(give_a, "이", "가"), need_b, _ko_josa(need_b, "을", "를"))
    rel = relations or {}
    rt, rh = str(rel.get("temp") or ""), str(rel.get("hum") or "")
    if ("보완" in rt or "채워" in rt) and ("보완" in rh or "채워" in rh):
        h1 = "온도와 습도가 서로 반대라 빈 곳을 잘 메워 줘요."
    elif ("동조" in rt or "닮은" in rt or "같은 방향" in rt) and ("동조" in rh or "닮은" in rh or "같은 방향" in rh):
        h1 = "온도와 습도 방향이 같아 같은 곳에서 함께 지치기 쉬워요."
    else:
        h1 = "한쪽은 채워 주고 한쪽은 배워 가는 사이에요."

    # ② 자주 부딪히는 순간 — "[상황]에서 A는 [반응]하고, B는 [반응]하기 쉬워요"
    sit = PAIR_SITUATION.get((ca["temperature_level"], cb["temperature_level"]), "작은 약속을 정하는 순간")
    c2 = "%s에서 A는 %s고, B는 %s기 쉬워요." % (sit, pa["react"], pb["react"])

    # ③ 화해하는 법 — 기운이 더 진한 쪽의 처방
    ia = abs(_f(a_temp)) / 4.2 + abs(_f(a_hum)) / 3.4
    ib = abs(_f(b_temp)) / 4.2 + abs(_f(b_hum)) / 3.4
    pick = pa if ia >= ib else pb
    c3 = "먼저 %s, %s%s 잠시 미루세요." % (pick["calm_do"], pick["calm_hold"], _ko_josa(pick["calm_hold"], "은", "는"))

    # ④ 올해와 내년의 우리 — timeline 첫 두 해(2026, 2027)
    bits = []
    for row in (timeline or [])[:2]:
        try:
            year = row[0]
            focus = _year_focus(row[4], row[5])
        except Exception:  # noqa: BLE001
            continue
        bits.append("%s년은 %s에 힘을 쓰기 좋아요." % (year, focus))
    if len(bits) == 2 and bits[0].split("년은 ", 1)[1] == bits[1].split("년은 ", 1)[1]:
        c4 = "%s년은 %s에 힘을 쓰기 좋아요. %s년도 같은 흐름이라 그 힘을 이어 가기 좋아요." % (
            (timeline or [])[0][0], _year_focus(timeline[0][4], timeline[0][5]), (timeline or [])[1][0])
    else:
        c4 = " ".join(bits) if bits else "올해와 내년은 함께하는 일의 리듬을 맞춰 보기 좋아요."

    return [
        {"id": "attraction", "title": PAIR_CARD_TITLES["attraction"], "body": c1, "hint": h1},
        {"id": "clash", "title": PAIR_CARD_TITLES["clash"], "body": c2, "hint": ""},
        {"id": "makeup", "title": PAIR_CARD_TITLES["makeup"], "body": c3, "hint": ""},
        {"id": "years", "title": PAIR_CARD_TITLES["years"], "body": c4, "hint": PAIR_NOTE_2027},
    ]


def classify_pair_side(temp_score, hum_score):
    from .climate_alias import classify
    return classify(temp_score, hum_score)


def build_pair_cards_from_receipt(pair_receipt):
    """calculate_pair_timing() 영수증 → pair_cards 4종."""
    if not isinstance(pair_receipt, dict) or not pair_receipt.get("ok"):
        return []
    ps = pair_receipt.get("person_summaries") or {}
    a, b = ps.get("a") or {}, ps.get("b") or {}
    cp = pair_receipt.get("climate_pair") or {}
    rel = {"temp": cp.get("temp_relation"), "hum": cp.get("hum_relation")}
    return build_pair_cards(a.get("temp_score"), a.get("hum_score"), b.get("temp_score"), b.get("hum_score"),
                            pair_receipt.get("yearly_timeline") or [], rel)


__all__ = ["MODULE_VERSION", "REFERENCE_DATE", "SEUN_YEARS", "build_interpretation", "build_pair_summary",
           "build_pair_cards", "build_pair_cards_from_receipt"]
