# -*- coding: utf-8 -*-
"""사주날씨 v0.5.2 — 두 사람 궁합 화면(관계 모드 3탭 · 4영역 막대 · 역지사지 · 충돌/화해 · 5년 타임라인).

v0.5.1의 `pair_cards`(핵심 카드 4종)는 그대로 두고, 그 위에 화면용 계산 블록을 **같은 계산 영수증**에서
파생한다. 새 입력·새 추정은 없다.

- 4영역 막대(`talk` 대화 / `pace` 속도 / `reality` 현실·돈 / `emotion` 감정):
  두 사람의 조후 점수(`temp_score`, `hum_score`) · 두 축의 부호 관계(보완/동조/중립) · 온도·습도 단계만으로
  0~100 참고 지표를 만든다. **관계 총점·순위·결혼/이별 판단은 없다** — 영역마다 "잘 통하는지"를 보는 참고 눈금일 뿐이다.
  공식(정수, 반올림은 half-up으로 JS와 동일):
    close(gap, full) = 1 - min(gap, full) / full
    rel(c, s, n)     = 보완 c / 동조 s / 중립 n
    talk    = 44 + 22·close(dT) + 12·rel(t,1,.7,.45) + 14·rel(h,1,.65,.3) + (6 if 같은 온도단계)
    pace    = 40 + 34·close(dT) + 12·rel(t,1,.8,.4) + (10 if 같은 온도단계) - (8 if 온도단계 2칸 차)
    reality = 42 + 28·close(dH) + 16·rel(h,1,.75,.35) + 8·(둘 다 건조 1 / 둘 다 습함 .5 / 엇갈림 .6) + (6 if 같은 습도단계)
    emotion = 40 + 20·rel(t,1,.5,.25) + 20·rel(h,1,.55,.25) + 12·close(dT,10) + 8·close(dH,10)
  단계: high ≥ 68 / mid ≥ 48 / low < 48 (단계마다 문구·조언이 다르다).
- 관계 모드 3탭(`couple` 연인·부부 / `friend` 친구·동료 / `family` 가족):
  영역 지표와 겹침 스펙트럼, 역지사지는 **같은 값**이고 상황·조언 문장만 모드별로 바뀐다.
- 역지사지: 별명별 "상대 눈에 보이는 모습"(`SEEN`) 한 문장.
- 충돌 장면 ↔ 화해 한마디: 모드별 장면 틀 + 두 사람 별명의 반응(`pair.react`),
  화해 한마디는 모드별 한마디 + 기운이 더 진한 쪽의 처방(`pair.calm_do`, `pair.calm_hold`).
- 타임라인: `yearly_timeline` 앞 5개 해(2026~2030)의 두 사람 기운 방향과 "함께할 것".
- 문구는 전부 고정 코드(LLM 없음). `web/index.html` 의 `<script id="saju-pair-chem-data">` 가 이 표의
  `export_table()` 그대로이며 테스트가 일치를 검사한다.
"""
import math

from .climate_alias import classify, hum_level, temp_level
from .interpret import _ko_josa
from .pair_timing import relation_of
from .weather_text import ALIASES, PAIR_NOTE_2027, PAIR_YEAR_FOCUS

CHEM_VERSION = "0.5.2"
MODE_ORDER = ("couple", "friend", "family")
MODE_LABEL = {"couple": "연인·부부", "friend": "친구·동료", "family": "가족"}
MODE_TAGLINE = {
    "couple": "가까운 사이일수록 날씨의 결이 또렷하게 보여요.",
    "friend": "같이 오래 어울릴수록 보이는 결이에요.",
    "family": "한솥밥 먹는 사이의 날씨 차이를 나란히 봐요.",
}
AREA_ORDER = ("talk", "pace", "reality", "emotion")
AREA_TITLE = {"talk": "대화", "pace": "속도", "reality": "현실/돈", "emotion": "감정"}
AREA_WORDS = {
    "talk": {"high": "말이 잘 통해요", "mid": "천천히 맞춰요", "low": "듣는 방식이 달라요"},
    "pace": {"high": "걸음이 잘 맞아요", "mid": "속도를 조절해요", "low": "템포 차이가 커요"},
    "reality": {"high": "현실 감각이 비슷해요", "mid": "역할을 나누면 좋아요", "low": "쓰는 결이 달라요"},
    "emotion": {"high": "감정이 잘 오가요", "mid": "온도를 맞춰 가요", "low": "표현이 다를 뿐이에요"},
}
LEVEL_HIGH = 68
LEVEL_MID = 48

# 모드 × 영역 × 단계: 생활 장면(scene) + 해볼 것(advice) 2줄
AREA_LINES = {
    "couple": {
        "talk": {
            "high": {"scene": "둘만의 대화가 길어져도 이야깃거리가 끊기지 않아요.", "advice": "오늘 고마웠던 일 한 가지를 자기 전에 말로 전해 보세요."},
            "mid": {"scene": "하고 싶은 말은 많은데 표현의 온도가 조금씩 달라요.", "advice": "바로 답하기 전에 '그래서 어떻게 느꼈어?' 한 번만 물어보세요."},
            "low": {"scene": "같은 말도 서로 다르게 받아들이는 날이 있어요.", "advice": "추측 대신 '나는 이렇게 들었어'라고 한 줄로 말해 보세요."},
        },
        "pace": {
            "high": {"scene": "약속을 잡으면 둘 다 비슷한 속도로 움직여 편해요.", "advice": "이 속도를 살려 주말 계획도 미리 함께 정해 보세요."},
            "mid": {"scene": "한 사람이 앞서고 다른 사람이 맞추는 장면이 자주 나와요.", "advice": "일정은 두 사람이 한 번에 하나씩만 정해 보세요."},
            "low": {"scene": "급한 사람과 천천히 가는 사람이 만나면 답답할 수 있어요.", "advice": "결정 전에 서로 10분만 생각할 시간을 주세요."},
        },
        "reality": {
            "high": {"scene": "돈을 쓰는 기준이 비슷해 큰 지출에서도 말이 잘 맞아요.", "advice": "한 달에 한 번 함께 쓴 돈을 투명하게 나눠 확인해 보세요."},
            "mid": {"scene": "아끼는 곳과 쓰는 곳이 달라 가끔 서운함이 쌓여요.", "advice": "큰 지출은 미리 금액과 이유를 함께 적어 두세요."},
            "low": {"scene": "한 사람은 모으고 다른 사람은 쓰려 해 부딪히기 쉬워요.", "advice": "생활비 통장과 각자 용돈 통장을 나눠 보세요."},
        },
        "emotion": {
            "high": {"scene": "기분이 좋을 때도 힘들 때도 서로에게 먼저 말하게 돼요.", "advice": "서운함이 쌓이기 전에 오늘의 기분을 한 줄씩 나눠 보세요."},
            "mid": {"scene": "감정 표현의 크기가 달라 한쪽은 차갑다고 느낄 수 있어요.", "advice": "고맙고 반가운 마음은 평소에 한 번 더 말해 보세요."},
            "low": {"scene": "마음이 상해도 겉으로 잘 드러나지 않아 오해가 생겨요.", "advice": "다투기보다 먼저 '나 지금 조금 속상해'라고 꺼내 보세요."},
        },
    },
    "friend": {
        "talk": {
            "high": {"scene": "오랜만에 만나도 어제 이어 온 듯 이야기가 통하는 사이예요.", "advice": "새로 시작하는 일이 있으면 제일 먼저 털어놓아 보세요."},
            "mid": {"scene": "관심사는 달라도 상대 이야기를 함께 들어주는 편이에요.", "advice": "상대 이야기에 궁금한 걸 하나씩만 더 물어보세요."},
            "low": {"scene": "같이 있어도 대화보다 각자 할 일을 하는 시간이 많을 수 있어요.", "advice": "만날 때 짧게라도 근황을 나누는 시간을 먼저 잡아 보세요."},
        },
        "pace": {
            "high": {"scene": "약속도 여행 계획도 비슷한 속도로 맞춰 움직여요.", "advice": "같이 해 보고 싶은 일을 이번 달 안에 하나 정해 보세요."},
            "mid": {"scene": "한 사람은 바로 떠나자 하고 다른 사람은 계획부터 세워요.", "advice": "결정할 때 둘 다 좋다고 말한 것만 진행해 보세요."},
            "low": {"scene": "연락 주기가 달라 한쪽이 서운해할 때가 있어요.", "advice": "연락은 답장이 늦어도 괜찮다고 미리 말해 두세요."},
        },
        "reality": {
            "high": {"scene": "더치페이든 한턱이든 돈 문제로 어색해지는 일이 드물어요.", "advice": "큰 지출이 생기면 미리 얼마씩 낼지 정해 두세요."},
            "mid": {"scene": "누가 더 많이 내는지 말로 안 해 서운함이 남을 수 있어요.", "advice": "계산할 때 금액을 먼저 말로 확인해 보세요."},
            "low": {"scene": "한 사람은 아끼고 다른 사람은 함께 쓰는 쪽이라 엇갈려요.", "advice": "모임 예산을 정하고 그 안에서 고르는 편이 좋아요."},
        },
        "emotion": {
            "high": {"scene": "힘든 일이 생기면 먼저 찾게 되는 편한 사이예요.", "advice": "고맙다는 말을 아낌없이 자주 해 보세요."},
            "mid": {"scene": "기분이 안 좋을 때 보여 주는 방식이 서로 달라요.", "advice": "'요즘 어때?' 하고 한 번 더 건네 보세요."},
            "low": {"scene": "애정 표현을 잘 안 해 쌓아 두면 흔들리기 쉬워요.", "advice": "먼저 안부를 물어보는 쪽이 되어 보세요."},
        },
    },
    "family": {
        "talk": {
            "high": {"scene": "밥상에서 오늘 있었던 일을 편하게 나누는 사이예요.", "advice": "궁금한 일이 있으면 짐작 대신 직접 물어보세요."},
            "mid": {"scene": "세대마다 말하는 방식이 달라 같게 들리지 않을 때가 있어요.", "advice": "조언하기 전에 '네 생각은 어때?'를 먼저 물어보세요."},
            "low": {"scene": "속마음을 아끼다 보면 같은 말이 자주 엇갈려요.", "advice": "싫고 좋은 것을 짧게라도 말로 설명해 보세요."},
        },
        "pace": {
            "high": {"scene": "집안일을 나누는 속도가 비슷해 서로 부담이 적어요.", "advice": "지금 잘 나누고 있는 일을 그대로 나눠 맡아 보세요."},
            "mid": {"scene": "한 사람은 빨리 끝내고 다른 사람은 꼼꼼히 챙겨요.", "advice": "집안일은 역할과 마감을 함께 정해 보세요."},
            "low": {"scene": "기다리는 쪽과 재촉하는 쪽이 번갈아 생겨요.", "advice": "일정을 정할 때 서로 지킬 수 있는 날짜로만 잡아 보세요."},
        },
        "reality": {
            "high": {"scene": "생활비와 큰 지출을 보는 눈이 비슷해 편해요.", "advice": "한 달 살림 기록을 함께 한 번씩 확인해 보세요."},
            "mid": {"scene": "쓰는 기준이 달라 한쪽이 더 아낀다고 느낄 수 있어요.", "advice": "큰 지출은 두 사람이 함께 확인한 뒤 결정해 보세요."},
            "low": {"scene": "쓸 사람과 아낄 사람이 달라 다툼이 되기 쉬워요.", "advice": "역할과 한도를 미리 정하고 서로 확인해 보세요."},
        },
        "emotion": {
            "high": {"scene": "마음이 힘들 때 서로가 먼저 알아차려 주는 집이에요.", "advice": "고맙다는 말이 아쉬우면 오늘 한 번 말로 전해 보세요."},
            "mid": {"scene": "걱정을 표현하는 방식이 달라 차갑게 들릴 때가 있어요.", "advice": "걱정할 때는 '내가 걱정돼서'를 먼저 붙여 보세요."},
            "low": {"scene": "감정을 참는 쪽이 오래 참다 서운해질 수 있어요.", "advice": "잠깐 시간을 내어 마음을 말로 꺼내 보세요."},
        },
    },
}

# 별명별 "상대 눈에 보이는 모습"
SEEN = {
    "tropical_desert": "열정이 빠르게 달아올라 그늘이 필요한 사람",
    "sauna_squall": "속 시원하게 쏟아붓고 금세 맑아지는 사람",
    "noon_sun": "먼저 분위기를 밝히고 앞장서는 사람",
    "autumn_cliff": "말은 서늘한데 속은 누구보다 또렷한 사람",
    "snowfield_glacier": "겉은 차가워도 한번 마음 주면 끝까지 가는 사람",
    "winter_fog": "생각이 깊어 혼자 오래 접어 두는 사람",
    "dawn_frost": "조용히 자기 리듬으로 오래 쌓아 가는 사람",
    "spring_dust": "시작은 누구보다 빠르지만 마무리 손이 필요한 사람",
    "dew_sprout": "분위기를 잘 흡수해 금세 자라는 사람",
    "greenhouse_breeze": "무던해 보여도 속에 회복 탄력이 있는 사람",
}
PERSPECTIVE_TEMPLATE = {"a_to_b": "A가 보는 B는 {seen}이에요.", "b_to_a": "B가 보는 A는 {seen}이에요."}

CONFLICT_FRAME = {
    "couple": "약속이 어긋난 저녁, A는 {ra}고 B는 {rb}기 쉬워요. 그 순간 먼저 서운해지기 쉬워요.",
    "friend": "모임 준비를 나누는 자리, A는 {ra}고 B는 {rb}기 쉬워요. 그 순간 먼저 지치기 쉬워요.",
    "family": "명절 준비를 나누는 자리, A는 {ra}고 B는 {rb}기 쉬워요. 그 순간 먼저 목소리가 높아지기 쉬워요.",
}
MAKEUP_QUOTE = {
    "couple": "오늘은 내가 서운했어",
    "friend": "나 그때 조금 아쉬웠어",
    "family": "그 이야기는 나중에 천천히 하자",
}
MAKEUP_TEMPLATE = "“{quote}” 한마디를 먼저 건네고 {calm_do}, {calm_hold}{josa} 잠시 미뤄요."

YEAR_WORDS = {"up": "따뜻해지는 해", "down": "서늘해지는 해", "calm": "잔잔한 해"}
TIMELINE_NOTE = PAIR_NOTE_2027 + " 막대는 그해 기운이 어느 쪽으로 움직이는지만 보여 줘요. 좋고 나쁨의 순위가 아니에요."
CAUTION_NOTE = "네 영역 막대는 두 사람의 온도·습도 결을 비교한 참고 지표예요. 누가 더 낫다고 매기거나 미래를 단정하지 않아요."

TITLES = {
    "overlap": "두 사람 온도·습도 겹쳐 보기",
    "chem": "네 가지 케미",
    "persp": "역지사지",
    "clash": "충돌 장면 ↔ 화해 한마디",
    "timeline": "2026~2030 두 사람의 흐름",
    "persp_a": "A가 보는 B",
    "persp_b": "B가 보는 A",
    "conflict": "충돌 장면",
    "makeup": "화해 한마디",
    "a_short": "A",
    "b_short": "B",
}

_LEVEL_RANK = {"cold": 0, "mid": 1, "hot": 2}
_DIR_UP = 0.25  # pair_timing.SHIFT_NEUTRAL_THRESHOLD 와 같다


def _round2(x):
    return round(float(x) + (1e-9 if float(x) >= 0 else -1e-9), 2)


def _clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, v))


def _close(gap, full=8.0):
    g = min(max(float(gap), 0.0), full)
    return 1.0 - g / full


def _rel_score(rel, comp, same, neutral):
    s = str(rel or "")
    if "보완" in s:
        return comp
    if "동조" in s:
        return same
    return neutral


def _pct(v):
    """0~100 정수 — half-up (JS Math.floor(v + 0.5) 와 같다)."""
    return int(math.floor(_clamp(v) + 0.5))


def area_level(pct):
    if pct >= LEVEL_HIGH:
        return "high"
    if pct >= LEVEL_MID:
        return "mid"
    return "low"


def area_percentages(a_temp, a_hum, b_temp, b_hum):
    """4영역 참고 지표(0~100 정수). 총점·순위 없음 — 두 사람의 기온·습도 결만 비교한다."""
    ta, ha, tb, hb = _round2(a_temp), _round2(a_hum), _round2(b_temp), _round2(b_hum)
    d_t = abs(ta - tb)
    d_h = abs(ha - hb)
    la, lb = temp_level(ta), temp_level(tb)
    ha_l, hb_l = hum_level(ha), hum_level(hb)
    ldiff = abs(_LEVEL_RANK[la] - _LEVEL_RANK[lb])
    same_t = 1 if la == lb else 0
    same_h = 1 if ha_l == hb_l else 0
    t_rel = relation_of(ta, tb)
    h_rel = relation_of(ha, hb)
    hum_tone = 1.0 if (ha <= 0 and hb <= 0) else (0.5 if (ha >= 0 and hb >= 0) else 0.6)
    talk = 44 + 22 * _close(d_t) + 12 * _rel_score(t_rel, 1.0, 0.7, 0.45) + 14 * _rel_score(h_rel, 1.0, 0.65, 0.3) + 6 * same_t
    pace = 40 + 34 * _close(d_t) + 12 * _rel_score(t_rel, 1.0, 0.8, 0.4) + 10 * same_t - 8 * (1 if ldiff == 2 else 0)
    reality = 42 + 28 * _close(d_h) + 16 * _rel_score(h_rel, 1.0, 0.75, 0.35) + 8 * hum_tone + 6 * same_h
    emotion = 40 + 20 * _rel_score(t_rel, 1.0, 0.5, 0.25) + 20 * _rel_score(h_rel, 1.0, 0.55, 0.25) + 12 * _close(d_t, 10.0) + 8 * _close(d_h, 10.0)
    return {"talk": _pct(talk), "pace": _pct(pace), "reality": _pct(reality), "emotion": _pct(emotion)}


def _pos(score):
    """스펙트럼 위치 0~1 (천분율 half-up) — 현대방 온도·습도 바와 같은 식: clamp01((score + 8) / 16)."""
    x = _clamp((float(score) + 8.0) / 16.0, 0.0, 1.0)
    return math.floor(x * 1000.0 + 0.5) / 1000.0


def _year_dir(shift):
    v = float(shift or 0.0)
    if v > _DIR_UP:
        return "up"
    if v < -_DIR_UP:
        return "down"
    return "calm"


def _year_focus(a_dir, b_dir):
    if a_dir == "up" and b_dir == "up":
        return PAIR_YEAR_FOCUS["both_up"]
    if a_dir == "down" and b_dir == "down":
        return PAIR_YEAR_FOCUS["both_down"]
    if a_dir == "calm" and b_dir == "calm":
        return PAIR_YEAR_FOCUS["calm"]
    return PAIR_YEAR_FOCUS["mixed"]


def build_timeline(rows, years=5):
    out = []
    for row in (rows or [])[:years]:
        try:
            year = int(row[0])
            a_shift = _round2(row[4])
            b_shift = _round2(row[5])
        except Exception:  # noqa: BLE001
            continue
        a_dir, b_dir = _year_dir(a_shift), _year_dir(b_shift)
        out.append({
            "year": year,
            "a_shift": a_shift, "b_shift": b_shift,
            "a_dir": a_dir, "b_dir": b_dir,
            "a_word": YEAR_WORDS[a_dir], "b_word": YEAR_WORDS[b_dir],
            "a_bar": _pct(min(abs(a_shift) / 4.0, 1.0) * 100.0),
            "b_bar": _pct(min(abs(b_shift) / 4.0, 1.0) * 100.0),
            "same": bool(row[6]) if len(row) > 6 else (a_dir == b_dir),
            "focus": _year_focus(a_dir, b_dir),
        })
    return out


def build_pair_chemistry(pair_receipt: dict) -> dict:
    """`calculate_pair_timing()` 영수증 → 궁합 화면용 계산 블록(모드 3 · 4영역 · 겹침 · 역지사지 · 5년)."""
    if not isinstance(pair_receipt, dict) or not pair_receipt.get("ok"):
        return {}
    ps = pair_receipt.get("person_summaries") or {}
    a, b = ps.get("a") or {}, ps.get("b") or {}
    ta, ha = _round2(a.get("temp_score", 0.0)), _round2(a.get("hum_score", 0.0))
    tb, hb = _round2(b.get("temp_score", 0.0)), _round2(b.get("hum_score", 0.0))
    ca, cb = classify(ta, ha), classify(tb, hb)
    aid, bid = ca["climate_alias_id"], cb["climate_alias_id"]
    pa, pb = ALIASES[aid]["pair"], ALIASES[bid]["pair"]
    pcts = area_percentages(ta, ha, tb, hb)
    cp = pair_receipt.get("climate_pair") or {}
    t_rel = cp.get("temp_relation") or relation_of(ta, tb)
    h_rel = cp.get("hum_relation") or relation_of(ha, hb)

    ia = abs(ta) / 4.2 + abs(ha) / 3.4
    ib = abs(tb) / 4.2 + abs(hb) / 3.4
    pick = pa if ia >= ib else pb

    modes = {}
    for mode in MODE_ORDER:
        areas = []
        for area in AREA_ORDER:
            pct = pcts[area]
            level = area_level(pct)
            lines = AREA_LINES[mode][area][level]
            areas.append({
                "id": area, "title": AREA_TITLE[area], "pct": pct, "level": level,
                "word": AREA_WORDS[area][level], "lines": [lines["scene"], lines["advice"]],
            })
        quote = MAKEUP_QUOTE[mode]
        modes[mode] = {
            "label": MODE_LABEL[mode],
            "tagline": MODE_TAGLINE[mode],
            "areas": areas,
            "conflict": {"tag": TITLES["conflict"],
                         "text": CONFLICT_FRAME[mode].format(ra=pa["react"], rb=pb["react"])},
            "makeup": {"tag": TITLES["makeup"], "quote": quote,
                       "text": MAKEUP_TEMPLATE.format(quote=quote, calm_do=pick["calm_do"],
                                                     calm_hold=pick["calm_hold"],
                                                     josa=_ko_josa(pick["calm_hold"], "은", "는"))},
        }

    return {
        "version": CHEM_VERSION,
        "mode_order": list(MODE_ORDER),
        "area_order": list(AREA_ORDER),
        "area_titles": dict(AREA_TITLE),
        "modes": modes,
        "perspective": {
            "a_to_b": {"tag": TITLES["persp_a"], "alias": ALIASES[bid]["name"],
                       "text": PERSPECTIVE_TEMPLATE["a_to_b"].format(seen=SEEN[bid])},
            "b_to_a": {"tag": TITLES["persp_b"], "alias": ALIASES[aid]["name"],
                       "text": PERSPECTIVE_TEMPLATE["b_to_a"].format(seen=SEEN[aid])},
        },
        "overlap": {
            "temp": {"a": _pos(ta), "b": _pos(tb)},
            "hum": {"a": _pos(ha), "b": _pos(hb)},
            "relations": {"temp": t_rel, "hum": h_rel},
            "a": {"alias": ALIASES[aid]["name"], "climate_alias_id": aid,
                  "temperature_level": ca["temperature_level"], "humidity_level": ca["humidity_level"]},
            "b": {"alias": ALIASES[bid]["name"], "climate_alias_id": bid,
                  "temperature_level": cb["temperature_level"], "humidity_level": cb["humidity_level"]},
        },
        "timeline": build_timeline(pair_receipt.get("yearly_timeline") or [], 5),
        "timeline_note": TIMELINE_NOTE,
        "caution_note": CAUTION_NOTE,
        "titles": dict(TITLES),
    }


def export_table() -> dict:
    """웹 페이지에 그대로 심는 문구·규칙 표(`saju-pair-chem-data`)."""
    return {
        "version": CHEM_VERSION,
        "mode_order": list(MODE_ORDER),
        "mode_label": dict(MODE_LABEL),
        "mode_tagline": dict(MODE_TAGLINE),
        "area_order": list(AREA_ORDER),
        "area_title": dict(AREA_TITLE),
        "area_words": AREA_WORDS,
        "area_lines": AREA_LINES,
        "level_high": LEVEL_HIGH,
        "level_mid": LEVEL_MID,
        "seen": dict(SEEN),
        "perspective": dict(PERSPECTIVE_TEMPLATE),
        "conflict_frame": dict(CONFLICT_FRAME),
        "makeup_quote": dict(MAKEUP_QUOTE),
        "makeup_template": MAKEUP_TEMPLATE,
        "year_words": dict(YEAR_WORDS),
        "titles": dict(TITLES),
        "timeline_note": TIMELINE_NOTE,
        "caution_note": CAUTION_NOTE,
    }


__all__ = ["CHEM_VERSION", "area_percentages", "area_level", "build_timeline", "build_pair_chemistry", "export_table",
           "MODE_ORDER", "AREA_ORDER", "AREA_LINES", "SEEN"]
