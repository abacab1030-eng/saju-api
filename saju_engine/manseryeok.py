# -*- coding: utf-8 -*-
"""사주날씨 v0.5.5.8 — 독립 '만세력 방' — 한글 중심으로 쉽게 읽는 여덟 글자.

원칙
- 기존 계산 엔진(조후·억부·격국·합충 판정)은 건드리지 않고 영수증 값만 읽는다.
- 한자 도배 표 금지. 한글 이름과 쉬운 뜻을 앞세우고, 한자는 괄호 안에 보조로만 둔다.
- 오행 색·계절·날씨·띠(3D 자산 키)를 함께 내려 화면에서 시각화한다.
- 절입·대운·세운·월운은 문장으로 풀어 읽는다.
- 깨진 영수증·시간 모름(3주)에서도 예외 없이 안전한 폴백을 돌려준다.
"""
from datetime import date

from . import calendar_kr as ck
from .constants import BRANCH_ELEMENT, BRANCH_SEASON, HIDDEN_MAIN, STEM_ELEMENT, STEM_YINYANG, ten_god
from .daeun import daeun_at
from .cumulative import climate_contribution
from .constants import LAYER_SCALE

MODULE_VERSION = "v0.5.5.8"
REFERENCE_DATE = date(2026, 12, 28)
SEUN_YEARS = (2026, 2027, 2028, 2029, 2030)
WOLUN_YEAR = 2027

STEM_EASY = {
    "甲": {"ko": "갑", "name": "푸른 나무", "short": "큰 나무", "key": "곧게 뻗어 위로 자라는 기운", "picture": "하늘을 향해 쭉 뻗은 큰 나무"},
    "乙": {"ko": "을", "name": "덩굴과 풀", "short": "덩굴", "key": "부드럽게 감고 올라가는 기운", "picture": "바람에 흔들리며도 끈질기게 자라는 덩굴"},
    "丙": {"ko": "병", "name": "햇살", "short": "해", "key": "환하게 세상을 비추는 기운", "picture": "아침부터 환하게 주변을 밝히는 해"},
    "丁": {"ko": "정", "name": "등불", "short": "등불", "key": "한곳을 오래 밝히는 기운", "picture": "어둠 속 한자리를 따뜻하게 비추는 등불"},
    "戊": {"ko": "무", "name": "큰 산", "short": "산", "key": "묵직하게 자리를 지키는 기운", "picture": "좀처럼 흔들리지 않는 큰 산"},
    "己": {"ko": "기", "name": "밭흙", "short": "밭", "key": "다듬고 길러 내는 기운", "picture": "씨앗을 품고 가꾸는 기름진 밭"},
    "庚": {"ko": "경", "name": "단단한 쇠", "short": "쇠", "key": "과감하게 다잡고 베어 내는 기운", "picture": "불에 달궈 단단해진 쇠"},
    "辛": {"ko": "신", "name": "보석", "short": "보석", "key": "곱고 섬세하게 빛나는 기운", "picture": "빛을 받으면 고운 결이 살아나는 보석"},
    "壬": {"ko": "임", "name": "큰 바다", "short": "바다", "key": "넓게 흐르고 품는 기운", "picture": "멀리까지 이어지는 큰 바다"},
    "癸": {"ko": "계", "name": "이슬비", "short": "이슬비", "key": "조용히 스며드는 기운", "picture": "가만히 내려앉아 싹을 적시는 이슬비"},
}

BRANCH_EASY = {
    "子": {"ko": "자", "animal": "쥐", "zodiac_key": "rat", "season": "겨울", "time": "밤 11시~새벽 1시", "key": "겨울의 찬 물 — 조용히 시작하는 지혜", "picture": "곳간을 살피는 영리한 쥐"},
    "丑": {"ko": "축", "animal": "소", "zodiac_key": "ox", "season": "늦겨울", "time": "새벽 1시~3시", "key": "얼어붙은 땅속의 씨앗 — 묵묵히 버티는 힘", "picture": "느리지만 끝까지 걷는 소"},
    "寅": {"ko": "인", "animal": "호랑이", "zodiac_key": "tiger", "season": "초봄", "time": "새벽 3시~5시", "key": "봄이 처음 트는 나무 — 용기와 시작", "picture": "숲속을 가르는 호랑이"},
    "卯": {"ko": "묘", "animal": "토끼", "zodiac_key": "rabbit", "season": "봄", "time": "아침 5시~7시", "key": "꽃이 피는 봄나무 — 부드러운 성장", "picture": "풀숲을 폴짝 뛰는 토끼"},
    "辰": {"ko": "진", "animal": "용", "zodiac_key": "dragon", "season": "늦봄", "time": "아침 7시~9시", "key": "구름을 모으는 젖은 흙 — 큰 꿈의 자리", "picture": "구름 사이를 오르는 용"},
    "巳": {"ko": "사", "animal": "뱀", "zodiac_key": "snake", "season": "초여름", "time": "오전 9시~11시", "key": "햇살이 오르는 불 — 깊이 파고드는 집중", "picture": "풀숲을 조용히 지나가는 뱀"},
    "午": {"ko": "오", "animal": "말", "zodiac_key": "horse", "season": "한여름", "time": "낮 11시~오후 1시", "key": "한낮의 뜨거운 해 — 거침없이 달리는 기운", "picture": "들판을 달리는 말"},
    "未": {"ko": "미", "animal": "양", "zodiac_key": "goat", "season": "늦여름", "time": "오후 1시~3시", "key": "볕에 데운 흙 — 포근하게 감싸는 마음", "picture": "초원에서 한가롭게 풀을 뜯는 양"},
    "申": {"ko": "신", "animal": "원숭이", "zodiac_key": "monkey", "season": "초가을", "time": "오후 3시~5시", "key": "가을의 단단한 쇠 — 재빠르게 상황을 읽는 지혜", "picture": "나뭇가지 사이를 오가는 원숭이"},
    "酉": {"ko": "유", "animal": "닭", "zodiac_key": "rooster", "season": "가을", "time": "오후 5시~7시", "key": "맑게 갠 가을 하늘 — 반듯하고 꼼꼼한 결", "picture": "새벽을 알리는 닭"},
    "戌": {"ko": "술", "animal": "개", "zodiac_key": "dog", "season": "늦가을", "time": "저녁 7시~9시", "key": "바람 마른 흙 — 지키고 돌보는 충직함", "picture": "집 앞을 지키는 개"},
    "亥": {"ko": "해", "animal": "돼지", "zodiac_key": "pig", "season": "초겨울", "time": "밤 9시~11시", "key": "첫겨울의 찬 물 — 넉넉하게 품는 마음", "picture": "복을 등에 진 돼지"},
}

ELEMENT_INFO = {
    "木": {"ko": "나무", "color": "초록", "hex": "#2f9e44", "soft": "#d8f5df", "icon": "🌳", "season": "봄", "key": "쑥쑥 자라는 기운"},
    "火": {"ko": "불", "color": "빨강·주황", "hex": "#e8590c", "soft": "#ffe3d1", "icon": "🔥", "season": "여름", "key": "환하게 피어오르는 기운"},
    "土": {"ko": "흙", "color": "노랑·베이지", "hex": "#a16207", "soft": "#f7e8c4", "icon": "⛰️", "season": "환절기", "key": "포근하게 지탱하는 기운"},
    "金": {"ko": "쇠", "color": "흰색·은색", "hex": "#64748b", "soft": "#e6ebf1", "icon": "🪙", "season": "가을", "key": "맑고 단단하게 다잡는 기운"},
    "水": {"ko": "물", "color": "파랑·남색", "hex": "#1c7ed6", "soft": "#d8ebff", "icon": "💧", "season": "겨울", "key": "깊고 넓게 흐르는 기운"},
}

PILLAR_INFO = {
    "year": {"label": "연주", "meaning": "뿌리 · 어린 시절", "easy": "집안과 어린 시절, 세상에 처음 내딛는 자리"},
    "month": {"label": "월주", "meaning": "부모 · 사회의 자리", "easy": "자라 온 환경과 사회에서 펼치는 자리"},
    "day": {"label": "일주", "meaning": "나 자신", "easy": "일간(나를 뜻하는 글자)은 나, 일지(태어난 날의 땅 글자)는 내 마음의 방 — 나를 가장 잘 보여 주는 자리"},
    "hour": {"label": "시주", "meaning": "꿈 · 앞날", "easy": "품고 있는 꿈과 앞으로 이어 갈 자리"},
}

TEN_GOD_EASY = {
    "비견": "나와 같은 동료 기운", "겁재": "함께 겨루는 경쟁 기운",
    "식신": "꾸준히 표현하는 기운", "상관": "재치 있게 톡 튀는 표현 기운",
    "정재": "차곡차곡 챙기는 기운", "편재": "기회를 크게 굴리는 기운",
    "정관": "약속과 기준을 지키는 기운", "편관": "밀고 나가 해내는 기운",
    "정인": "배우고 품어 주는 기운", "편인": "남다르게 파고드는 기운",
}

_HAE = {"子": "쥐", "丑": "소", "寅": "호랑이", "卯": "토끼", "辰": "용", "巳": "뱀", "午": "말", "未": "양", "申": "원숭이", "酉": "닭", "戌": "개", "亥": "돼지"}


def _s(v, default="—"):
    if v is None:
        return default
    t = str(v).strip()
    return t if t else default


def _selected(receipt):
    tr = receipt.get("time_resolution") or {}
    sel = tr.get("selected")
    if isinstance(sel, dict):
        return sel
    cands = tr.get("candidates") or []
    if cands and isinstance(cands[0], dict):
        return cands[0]
    return None


from . import josa as _josa
from .josa import has_batchim as _has_batchim, eun as _eun, eul as _eul, i as _i_ga, gwa as _gwa, ro as _ro, ieyo as _ieyo  # v0.5.5.10


def _sentence_for_pillar(pos, p):
    if not isinstance(p, dict) or not p.get("stem") or not p.get("branch"):
        info = PILLAR_INFO[pos]
        return {
            "pos": pos, "pos_label": info["label"], "pos_meaning": info["meaning"], "pos_easy": info["easy"],
            "known": False, "ganzhi": "", "stem": "", "stem_ko": "", "stem_name": "", "stem_element": "",
            "stem_element_ko": "", "stem_element_color": "", "stem_element_hex": "", "stem_yinyang": "",
            "stem_easy": "", "stem_ten_god": "", "stem_ten_god_easy": "",
            "branch": "", "branch_ko": "", "branch_animal": "", "branch_zodiac_key": "",
            "branch_element": "", "branch_element_ko": "", "branch_element_color": "", "branch_element_hex": "",
            "branch_season": "", "branch_time": "", "branch_easy": "", "branch_picture": "",
            "pillar_sentence": "%s — 태어난 시간을 몰라 시주는 유보했어요. 나머지 세 기둥으로 읽어요." % info["label"] if pos == "hour" else
            "%s — 이 기둥의 계산값이 비어 있어 유보해요." % info["label"],
        }
    stem, branch = p["stem"], p["branch"]
    se = STEM_EASY.get(stem, {"ko": stem, "name": stem, "key": "", "picture": ""})
    be = BRANCH_EASY.get(branch, {"ko": branch, "animal": "", "zodiac_key": "", "season": "", "time": "", "key": "", "picture": ""})
    s_el = STEM_ELEMENT.get(stem, "")
    b_el = BRANCH_ELEMENT.get(branch, "")
    si = ELEMENT_INFO.get(s_el, {"ko": "", "color": "", "hex": ""})
    bi = ELEMENT_INFO.get(b_el, {"ko": "", "color": "", "hex": ""})
    info = PILLAR_INFO[pos]
    tg = p.get("stem_ten_god") or ten_god((p.get("stem") or "甲"), stem)
    tg_easy = TEN_GOD_EASY.get(tg, tg)
    gz = p.get("ganzhi") or (stem + branch)
    sentence = "%s %s(%s) — %s(%s)%s %s(%s)%s 만난 자리예요. %s. 겉 기운은 ‘%s(%s)’%s." % (
        info["label"], se["ko"] + be["ko"], gz, se["name"], se["ko"], _gwa(se["name"] + "(" + se["ko"] + ")"),
        be["animal"], be["ko"], _i_ga(be["animal"] + "(" + be["ko"] + ")"), info["easy"], tg_easy, tg, _ieyo(tg_easy + "(" + tg + ")"))
    if pos == "day":
        sentence += " 이 일간(나를 뜻하는 글자)이 바로 '나'예요 — %s." % se["picture"]
    return {
        "pos": pos, "pos_label": info["label"], "pos_meaning": info["meaning"], "pos_easy": info["easy"], "known": True,
        "ganzhi": gz, "stem": stem, "stem_ko": se["ko"], "stem_name": se["name"], "stem_element": s_el,
        "stem_element_ko": si["ko"], "stem_element_color": si["color"], "stem_element_hex": si["hex"],
        "stem_yinyang": STEM_YINYANG.get(stem, ""), "stem_easy": se["key"], "stem_ten_god": tg, "stem_ten_god_easy": tg_easy,
        "branch": branch, "branch_ko": be["ko"], "branch_animal": be["animal"], "branch_zodiac_key": be["zodiac_key"],
        "branch_element": b_el, "branch_element_ko": bi["ko"], "branch_element_color": bi["color"], "branch_element_hex": bi["hex"],
        "branch_season": be["season"], "branch_time": be["time"], "branch_easy": be["key"], "branch_picture": be["picture"],
        "pillar_sentence": sentence,
    }


def _jieol_info(receipt, selected):
    tr = receipt.get("time_resolution") or {}
    bflags = [f for f in (tr.get("boundary_flags") or []) if isinstance(f, dict)]
    codes = [f.get("code") for f in bflags if f.get("code")]
    terms_today = tr.get("terms_on_birth_date") or []
    sel = selected if isinstance(selected, dict) else {}
    nj = sel.get("nearest_jie") if isinstance(sel.get("nearest_jie"), dict) else None
    jie_name = sel.get("jie_name") or (nj or {}).get("name") or "—"
    jie_utc = sel.get("jie_start_utc") or (nj or {}).get("utc") or ""
    if not jie_utc and terms_today:
        t0 = terms_today[0]
        jie_name = t0.get("name") or jie_name
        jie_utc = t0.get("utc") or ""
    if nj and nj.get("utc") and not sel.get("jie_start_utc"):
        jie_utc = nj.get("utc")
    jie_txt = ck.utc_str_to_kst_label(jie_utc, "%Y-%m-%d %H:%M") or _s(jie_utc, "")[:16]
    side = (nj or {}).get("side") or ""
    dist_days = None
    if isinstance((nj or {}).get("distance_minutes"), (int, float)):
        dist_days = round(abs(float(nj["distance_minutes"])) / 1440.0, 1)
    if jie_name != "—" and jie_txt:
        if side == "prev":
            when = "태어나기 전에 지난 절입"
        elif side == "next":
            when = "태어난 뒤에 찾아오는 다음 절입"
        else:
            when = "가까운 절입"
        _jn = jie_name
        _has_batchim = bool(_jn) and "가" <= _jn[-1] <= "힣" and ((ord(_jn[-1]) - 0xAC00) % 28) != 0
        base = "%s%s %s에 있었어요(%s)." % (_jn, "은" if _has_batchim else "는", jie_txt, when)
        if dist_days is not None:
            base += " 태어난 때와 약 %s일 떨어져 있어요." % dist_days
    elif jie_name != "—":
        base = "이번 달을 여는 절기는 %s예요. 절기 경계에서는 한 시간 차이로 월주가 바뀔 수 있어요." % jie_name
    else:
        base = "태어난 때 가까이의 절입 정보를 찾지 못했어요. 절기 경계에서는 한 시간 차이로 월주가 바뀔 수 있어요."
    boundary_sentences = []
    code_map = {
        "LATE_JASI_BOUNDARY": "자정(子시) 경계에 가까워 0시 환일과 23시 환일 두 가지로 읽을 수 있어요.",
        "SOLAR_TERM_BOUNDARY_1MIN": "절입 시각까지 1분 안쪽이라 절기 경계에 걸쳐 있어요.",
        "SOLAR_TERM_BOUNDARY_3MIN": "절입 시각까지 3분 안쪽이라 절기 경계에 걸쳐 있어요.",
        "AMBIGUOUS_LOCAL_TIME": "그날 시계 시각이 한 번 흐려졌던 날(서머타임 전환 등)이라 한 시간 앞뒤를 함께 봐야 해요.",
        "TIME_UNKNOWN_3PILLAR": "태어난 시간을 몰라 시주를 뺀 세 기둥으로 읽었어요.",
    }
    for c in codes:
        if c in code_map and code_map[c] not in boundary_sentences:
            boundary_sentences.append(code_map[c])
    boundary_note = " ".join(boundary_sentences)
    return {
        "jie_name": _s(jie_name), "jie_time": jie_txt or "—", "distance_days": dist_days,
        "sentence": base, "boundary_flags": codes, "boundary_note": boundary_note,
    }


def _daeun_easy(receipt):
    pil = receipt.get("pillars") or {}
    day = pil.get("day") or {}
    dm = day.get("stem") or "甲"
    out = []
    for p in ((receipt.get("daeun") or {}).get("pillars") or []):
        gz = _s(p.get("ganzhi"), "")
        if len(gz) < 2:
            continue
        st, br = gz[0], gz[1]
        se = STEM_EASY.get(st, {"ko": st, "name": st, "key": ""})
        be = BRANCH_EASY.get(br, {"ko": br, "animal": br, "season": "", "key": ""})
        tg = ten_god(dm, st)
        start_year = _s(str(p.get("start_date") or "")[:4], "")
        end_year = _s(str(p.get("end_date") or "")[:4], "")
        c = climate_contribution(gz, LAYER_SCALE["대운"])
        warm_cool = "따뜻한 쪽" if c["temp_delta"] > 0.25 else ("서늘한 쪽" if c["temp_delta"] < -0.25 else "고른 온도")
        moist = "촉촉한 쪽" if c["hum_delta"] > 0.25 else ("건조한 쪽" if c["hum_delta"] < -0.25 else "고른 습도")
        sent = "%d번째 큰 흐름 — %s(%s) · 만 %s~%s세(%s~%s). %s%s %s, %s%s %s. 이 구간의 기운은 %s%s 기울고 습도는 %s%s." % (
            p.get("index", len(out) + 1), se["ko"] + be["ko"], gz, _s(p.get("start_age_man")), _s(p.get("end_age_man")),
            start_year, end_year, se["name"], _eun(se["name"]), se["key"], be["animal"], _eun(be["animal"]), be["key"],
            warm_cool, _ro(warm_cool), moist, _ieyo(moist))
        out.append({
            "index": p.get("index", len(out) + 1), "ganzhi": gz, "gan_ko": se["ko"] + be["ko"],
            "period": "%s ~ %s" % (_s(p.get("start_date")), _s(p.get("end_date"))),
            "age": "만 %s~%s세" % (_s(p.get("start_age_man")), _s(p.get("end_age_man"))),
            "stem_name": se["name"], "branch_animal": be["animal"], "season": be.get("season") or "",
            "ten_god": tg, "sentence": sent,
        })
    return out


def _seun_easy(receipt):
    pil = receipt.get("pillars") or {}
    dm = (pil.get("day") or {}).get("stem") or "甲"
    out = []
    for y in SEUN_YEARS:
        gz = ck.seun_ganzhi(y)
        st, br = gz[0], gz[1]
        se = STEM_EASY.get(st, {"ko": st, "name": st, "key": ""})
        be = BRANCH_EASY.get(br, {"ko": br, "animal": br, "season": "", "key": ""})
        tg = ten_god(dm, st)
        sent = "%d년은 %s(%s) — %s(%s)%s %s(%s)%s 만나는 해예요. %s. 띠로는 %s띠. 겉 기운은 ‘%s(%s)’%s." % (
            y, se["ko"] + be["ko"], gz, se["name"], se["ko"], _gwa(se["name"] + "(" + se["ko"] + ")"),
            be["animal"], be["ko"], _i_ga(be["animal"] + "(" + be["ko"] + ")"), be["key"], be["animal"],
            TEN_GOD_EASY.get(tg, tg), tg, _ieyo(TEN_GOD_EASY.get(tg, tg) + "(" + tg + ")"))
        out.append({"year": y, "ganzhi": gz, "gan_ko": se["ko"] + be["ko"], "stem_name": se["name"],
                    "branch_animal": be["animal"], "zodiac_key": be.get("zodiac_key") or "",
                    "season": be.get("season") or "", "ten_god": tg, "sentence": sent})
    return out


def _wolun_easy(receipt):
    pil = receipt.get("pillars") or {}
    dm = (pil.get("day") or {}).get("stem") or "甲"
    out = []
    gz_y = ck.seun_ganzhi(WOLUN_YEAR)
    for m in range(2, 13):
        w = ck.jieqi_month_window(WOLUN_YEAR, m)
        out.append(_wolun_row(w, gz_y, dm, len(out) + 1))
    w1 = ck.jieqi_month_window(WOLUN_YEAR + 1, 1)
    out.append(_wolun_row(w1, gz_y, dm, len(out) + 1))
    return out


def _wolun_row(w, gz_y, dm, num):
    gz = ck.wolun_ganzhi(gz_y[0], w["branch"])
    st, br = gz[0], gz[1]
    se = STEM_EASY.get(st, {"ko": st, "name": st, "key": ""})
    be = BRANCH_EASY.get(br, {"ko": br, "animal": br, "season": "", "key": ""})
    tg = ten_god(dm, st)
    start_kst, end_kst = ck.jie_window_kst(w)
    start = start_kst.strftime("%Y-%m-%d %H:%M")
    end = end_kst.strftime("%Y-%m-%d %H:%M")
    sent = "%d번째 달 — %s 무렵부터 %s 무렵까지(%s월, %s %s). 기운이 %s 쪽으로 흐르고, 겉 별은 ‘%s(%s)’%s." % (
        num, start or "절입", end or "다음 절입", be["ko"], se["ko"] + be["ko"], gz,
        ("따뜻한" if be.get("season") in ("봄", "초봄", "여름", "한여름", "늦여름", "초여름") else "서늘한"),
        TEN_GOD_EASY.get(tg, tg), tg, _ieyo(TEN_GOD_EASY.get(tg, tg) + "(" + tg + ")"))
    return {"num": num, "jieqi": _s(w.get("jieqi_name")), "month_branch": _s(w.get("branch")),
            "ganzhi": gz, "gan_ko": se["ko"] + be["ko"], "period": "%s ~ %s" % (start, end),
            "stem_name": se["name"], "branch_animal": be["animal"], "season": be.get("season") or "",
            "ten_god": tg, "sentence": sent}


def _fallback():
    return {
        "module_version": MODULE_VERSION, "status": "fallback",
        "title": "만세력 — 쉽게 읽는 여덟 글자",
        "summary": "여덟 글자를 읽을 계산값이 충분하지 않아 이번에는 쉬운 풀이를 만들지 못했어요. 입력값을 다시 확인해 주세요.",
        "day_master": {}, "pillars": [], "five_elements": {"counts": [], "dominant": "", "lacking": [], "sentence": ""},
        "jijeol": {"jie_name": "—", "jie_time": "—", "distance_days": None, "sentence": "절입 정보를 찾지 못했어요.", "boundary_flags": [], "boundary_note": ""},
        "daeun": [], "seun": [], "wolun": [],
        "scene": {"season": "spring", "wx": "breeze", "label": "봄바람", "alias_name": ""},
        "basic_link": {"label": "사주 기초 — 무협 우화", "note": "여덟 글자를 처음 읽는 분께"},
    }


def build_manseryeok(receipt: dict) -> dict:
    try:
        return _build(receipt)
    except Exception:  # noqa: BLE001 — 어떤 결손에도 화면이 깨지지 않게
        return _fallback()


def _build(receipt: dict) -> dict:
    if not isinstance(receipt, dict):
        return _fallback()
    pil = receipt.get("pillars")
    if not isinstance(pil, dict) or not isinstance(pil.get("day"), dict) or not pil["day"].get("stem"):
        return _fallback()
    selected = _selected(receipt)
    pillars = [_sentence_for_pillar(p, pil.get(p)) for p in ("year", "month", "day", "hour")]
    day = pil.get("day") or {}
    dm = day.get("stem") or "甲"
    se = STEM_EASY.get(dm, {"ko": dm, "name": dm, "key": "", "picture": ""})
    dm_el = STEM_ELEMENT.get(dm, "")
    dm_ei = ELEMENT_INFO.get(dm_el, {"ko": "", "color": "", "hex": ""})
    dm_info = {
        "stem": dm, "ko": se["ko"], "name": se["name"], "element": dm_el, "element_ko": dm_ei["ko"],
        "element_color": dm_ei["color"], "element_hex": dm_ei["hex"], "yinyang": STEM_YINYANG.get(dm, ""),
        "easy": se["key"], "picture": se["picture"],
        "ten_god_note": "태어난 날 기둥(일주)의 하늘 글자(천간)는 나 자신을 뜻해요. 이 글자의 색과 결이 이 사람의 바탕이에요.",
    }
    ef = (receipt.get("element_flags") or {}).get("five_elements", {}).get("counts") or {}
    counts = []
    for el in ("木", "火", "土", "金", "水"):
        cnt = ef.get(el) or {}
        total = int(cnt.get("total") or 0) if isinstance(cnt, dict) else 0
        ei = ELEMENT_INFO[el]
        counts.append({"element": el, "ko": ei["ko"], "color": ei["color"], "hex": ei["hex"], "soft": ei["soft"],
                       "icon": ei["icon"], "total": total, "surface": int(cnt.get("surface_count") or 0) if isinstance(cnt, dict) else 0,
                       "hidden": int(cnt.get("hidden_count") or 0) if isinstance(cnt, dict) else 0})
    total_n = sum(c["total"] for c in counts)
    dominant = max(counts, key=lambda c: c["total"]) if counts else None
    lacking = [c["ko"] for c in counts if c["total"] == 0]
    if dominant:
        five_sent = "여덟 글자(속 기운까지) %d글자 가운데 %s 기운이 %d개로 가장 많고, %s 기운이 가장 적어요." % (
            total_n, dominant["ko"], dominant["total"], min(counts, key=lambda c: c["total"])["ko"])
        if lacking:
            five_sent += " %s 기운은 타고난 여덟 글자에 보이지 않아 흐름에서 만나면 새롭게 채워져요." % "·".join(lacking)
        else:
            five_sent += " 다섯 기운이 모두 조금씩은 자리하고 있어요."
    else:
        five_sent = "다섯 기운(오행) 글자 수를 읽지 못했어요."
    five = {"counts": counts, "dominant": dominant["element"] if dominant else "", "dominant_ko": dominant["ko"] if dominant else "",
            "lacking": lacking, "sentence": five_sent}
    jijeol = _jieol_info(receipt, selected)
    daeun = _daeun_easy(receipt)
    seun = _seun_easy(receipt)
    wolun = _wolun_easy(receipt)
    # 장면 — 월지 계절 + 기후 별명
    mb = (pil.get("month") or {}).get("branch") or ""
    season = {"春": "spring", "夏": "summer", "秋": "autumn", "冬": "winter"}.get(BRANCH_SEASON.get(mb, ""), "spring")
    nc = (receipt.get("johu") or {}).get("natal_climate") or {}
    try:
        from .climate_alias import classify
        from .weather_text import ALIASES
        cls = classify(float(nc.get("temp_score") or 0), float(nc.get("hum_score") or 0))
        aid = cls.get("climate_alias_id")
        alias_name = (ALIASES.get(aid) or {}).get("name") or ""
        wx = (ALIASES.get(aid) or {}).get("icon") or "breeze"
    except Exception:  # noqa: BLE001
        aid, alias_name, wx = "", "", "breeze"
    scene = {"season": season, "wx": wx, "alias_id": aid, "alias_name": alias_name, "label": BRANCH_EASY.get(mb, {}).get("season", "") or "계절"}
    summary = "일간(나를 뜻하는 글자)은 %s(%s) — %s. %s 계절에 태어난 여덟 글자를 한 글자씩 쉽게 풀어 볼게요." % (
        se["ko"], dm, se["name"] + ", " + se["key"], BRANCH_EASY.get(mb, {}).get("season", "봄"))
    return _josa.fix_obj({
        "module_version": MODULE_VERSION, "status": "ok",
        "title": "만세력 — 쉽게 읽는 여덟 글자",
        "summary": summary, "day_master": dm_info, "pillars": pillars, "five_elements": five,
        "jijeol": jijeol, "daeun": daeun, "seun": seun, "wolun": wolun, "scene": scene,
        "basic_link": {"label": "사주 기초 — 무협 우화", "note": "여덟 글자를 처음 읽는 분께 — 조용한 서재 일곱 장"},
    })



__all__ = ["MODULE_VERSION", "build_manseryeok", "STEM_EASY", "BRANCH_EASY", "ELEMENT_INFO", "PILLAR_INFO"]
