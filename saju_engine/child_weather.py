# -*- coding: utf-8 -*-
"""사주날씨 v0.5.5.8 — 신규 '우리 아이 날씨' (따뜻한 동화 톤).

원칙
- 아이 사주이므로 무섭게 말하기 · 부정적 단정 · 공포 문구 절대 금지. 따뜻한 동화 톤만 쓴다.
- 기존 계산값(영수증)만 읽는다. 같은 입력 → 같은 문장. LLM 없음.
- 타고난 기질·기운, 띠·별자리, 재능·공부 결, 건강에서 조심할 계절, 또래 관계,
  부모-자녀 케미(선택), 아이에게 좋은 색·계절·활동을 담는다.
- 부모 생년월일을 넣지 않으면 기본 안내를 돌려준다.
- 깨진 영수증 · 시간 모름(3주) · 경계일에서도 안전한 폴백을 돌려준다.
"""
from datetime import date

from . import calendar_kr as ck
from .climate_alias import classify
from .constants import BRANCH_CLIMATE, BRANCH_ELEMENT, CHONG, CONTROLS, GENERATES, HIDDEN_MAIN, SIX_HE, STEM_ELEMENT, ten_god, ten_god_group
from .constellation import for_date as constellation_for_date, SIGNS as CONSTELLATION_SIGNS
from .weather_text import ALIASES
from . import josa as _josa

MODULE_VERSION = "v0.5.5.8"
REFERENCE_DATE = date(2026, 12, 28)

# 아이나 부모의 개인정보(주민등록번호·연락처)는 이 엔진의 입력 필드가 아니다.
FORBIDDEN_TERMS = (
    "겁" + "주기", "무서워", "공포", "재앙", "불행", "파탄", "이혼", "천벌", "액운", "저주", "죽는다",
    "상극이라", "망한다", "흉하다", "불길", "질병", "병약", "사고가 난다", "적중률", "정확도", "정확률",
    "차별화", "유일한", "보장한다", "틀림없이", "반드시 일어난다", "무협", "칼날", "칼집", "강호",
)

ZODIAC = (
    {"key": "rat", "branch": "子", "name": "쥐띠", "animal": "쥐", "img": "assets/zodiac/rat.webp", "loop": "assets/zodiac/loop/rat.mp4"},
    {"key": "ox", "branch": "丑", "name": "소띠", "animal": "소", "img": "assets/zodiac/ox.webp", "loop": "assets/zodiac/loop/ox.mp4"},
    {"key": "tiger", "branch": "寅", "name": "호랑이띠", "animal": "호랑이", "img": "assets/zodiac/tiger.webp", "loop": "assets/zodiac/loop/tiger.mp4"},
    {"key": "rabbit", "branch": "卯", "name": "토끼띠", "animal": "토끼", "img": "assets/zodiac/rabbit.webp", "loop": "assets/zodiac/loop/rabbit.mp4"},
    {"key": "dragon", "branch": "辰", "name": "용띠", "animal": "용", "img": "assets/zodiac/dragon.webp", "loop": "assets/zodiac/loop/dragon.mp4"},
    {"key": "snake", "branch": "巳", "name": "뱀띠", "animal": "뱀", "img": "assets/zodiac/snake.webp", "loop": "assets/zodiac/loop/snake.mp4"},
    {"key": "horse", "branch": "午", "name": "말띠", "animal": "말", "img": "assets/zodiac/horse.webp", "loop": "assets/zodiac/loop/horse.mp4"},
    {"key": "goat", "branch": "未", "name": "양띠", "animal": "양", "img": "assets/zodiac/goat.webp", "loop": "assets/zodiac/loop/goat.mp4"},
    {"key": "monkey", "branch": "申", "name": "원숭이띠", "animal": "원숭이", "img": "assets/zodiac/monkey.webp", "loop": "assets/zodiac/loop/monkey.mp4"},
    {"key": "rooster", "branch": "酉", "name": "닭띠", "animal": "닭", "img": "assets/zodiac/rooster.webp", "loop": "assets/zodiac/loop/rooster.mp4"},
    {"key": "dog", "branch": "戌", "name": "개띠", "animal": "개", "img": "assets/zodiac/dog.webp", "loop": "assets/zodiac/loop/dog.mp4"},
    {"key": "pig", "branch": "亥", "name": "돼지띠", "animal": "돼지", "img": "assets/zodiac/pig.webp", "loop": "assets/zodiac/loop/pig.mp4"},
)
ZODIAC_BY_BRANCH = {z["branch"]: z for z in ZODIAC}

CHILD_DM = {
    "甲": {"image": "씩씩하게 자라는 큰 나무", "trait": "제 키만큼 하늘을 향해 곧게 뻗는 기운", "gift": "새로운 길을 먼저 열어 보는 용기"},
    "乙": {"image": "부드럽게 감아 오르는 덩굴", "trait": "바람에 맞춰 유연하게 길을 찾는 기운", "gift": "주변과 잘 어울리며 끝까지 해내는 끈기"},
    "丙": {"image": "환하게 웃는 햇살", "trait": "주변을 밝고 따뜻하게 비추는 기운", "gift": "사람들 앞에서 빛을 나눠 주는 활기"},
    "丁": {"image": "잔잔히 빛나는 작은 등불", "trait": "한곳을 오래 따뜻하게 비추는 기운", "gift": "조용히 깊이 집중하는 마음"},
    "戊": {"image": "든든한 큰 산", "trait": "묵묵히 자리를 지키며 사람을 감싸는 기운", "gift": "흔들리지 않는 중심과 넉넉한 마음"},
    "己": {"image": "씨앗을 품은 기름진 밭", "trait": "하나하나 다정하게 가꾸고 돌보는 기운", "gift": "꼼꼼하게 챙기고 길러 내는 손길"},
    "庚": {"image": "반짝이는 단단한 쇠", "trait": "맞는 것과 틀린 것을 분명히 다잡는 기운", "gift": "과감하게 결정하고 바로잡는 힘"},
    "辛": {"image": "고운 빛의 보석", "trait": "작은 차이까지 곱게 알아채는 기운", "gift": "섬세한 감각과 반듯한 마무리"},
    "壬": {"image": "넓게 흐르는 큰 강", "trait": "크게 보고 유연하게 흐르는 기운", "gift": "시야가 넓고 흐름을 읽는 지혜"},
    "癸": {"image": "조용히 내려앉는 이슬비", "trait": "가만히 스며들어 작은 변화를 먼저 느끼는 기운", "gift": "섬세한 관찰과 다정한 공감"},
}

ELEMENT_GOOD = {
    "木": {"ko": "나무", "color": "초록", "hex": "#2f9e44", "season": "봄", "season_key": "spring",
           "activities": ["공원 산책하며 나뭇잎 관찰하기", "그림 그리기·텃밭 가꾸기"]},
    "火": {"ko": "불", "color": "주황·빨강", "hex": "#e8590c", "season": "여름", "season_key": "summer",
           "activities": ["노래 부르기·춤추기", "햇살 좋은 날 야외에서 신나게 놀기"]},
    "土": {"ko": "흙", "color": "노랑·베이지", "hex": "#a16207", "season": "환절기", "season_key": "between",
           "activities": ["흙놀이·블록 쌓기", "부모님과 함께 요리 돕기"]},
    "金": {"ko": "쇠", "color": "흰색·은색", "hex": "#64748b", "season": "가을", "season_key": "autumn",
           "activities": ["퍼즐·공예·악기 연주", "장난감과 책을 차곡차곡 정리하기"]},
    "水": {"ko": "물", "color": "파랑·남색", "hex": "#1c7ed6", "season": "겨울", "season_key": "winter",
           "activities": ["물놀이·수영", "그림책 읽고 이야기 나누기"]},
}

TEMPER_KO = {
    "極寒": "한겨울 아침처럼 차가운", "寒": "겨울 바람처럼 서늘한", "偏寒": "이른 봄 아침처럼 살짝 서늘한",
    "中和": "봄날처럼 고른", "偏暖": "늦봄 햇살처럼 살짝 따뜻한", "暖": "초여름처럼 따뜻한", "燥熱": "한여름 햇살처럼 뜨거운",
}
HUM_KO = {
    "過燥": "바람이 아주 메마른", "燥": "가을 바람처럼 메마른", "偏燥": "살짝 건조한", "中和": "알맞게 고른",
    "偏濕": "이슬이 살짝 맺힌 듯한", "濕": "비 온 뒤처럼 촉촉한", "過濕": "장마 뒤처럼 물기가 많은",
}

_GROUP_KO = {
    "식상": "표현하는 기운(식상)", "인성": "받아들이는 기운(인성)", "비겁": "동료·경쟁 기운(비겁)",
    "관성": "책임·자리 기운(관성)", "재성": "재물·결과 기운(재성)",
}

GROUP_CHILD = {
    "식상": {
        "title": "생각을 재미있게 표현하는 결",
        "paragraphs": [
            "하고 싶은 이야기를 말이나 그림, 몸짓으로 신나게 꺼내는 재능이 있어요. 새롭고 엉뚱한 생각이 반짝반짝 떠오르는 편이에요.",
            "재미있는 것을 찾으면 끝까지 몰두하니, 엄마 아빠가 '와, 이렇게 생각했구나!' 하고 함께 감탄해 주면 표현하는 힘이 더 쑥 자라요.",
        ],
        "tip": "자유롭게 그리기·만들기·발표할 수 있는 시간을 넉넉히 주고, 끝난 뒤 정리하는 한 가지 습관을 함께 만들어 보세요.",
    },
    "인성": {
        "title": "조용히 깊이 읽고 이해하는 결",
        "paragraphs": [
            "궁금한 것이 생기면 혼자 곰곰이 생각하고 깊이 파고드는 재능이 있어요. 책이나 이야기 속에서 새로운 세계를 발견하는 것을 좋아해요.",
            "머리로 잘 이해하는 만큼 마음속에 담아 두는 시간이 길어요. 오늘 느낀 것을 짧게라도 말로 꺼내 보게 해 주면 좋아요.",
        ],
        "tip": "좋아하는 주제의 책을 곁에 두고, 배운 것을 가족에게 한 가지씩 설명해 보는 시간을 만들어 주세요.",
    },
    "비겁": {
        "title": "자기 뜻이 또렷한 주관의 결",
        "paragraphs": [
            "내가 좋아하는 것과 싫은 것이 분명하고, 스스로 고른 길을 밀고 나가는 힘이 있어요. 친구와 어울려 함께 무언가를 해내는 것도 좋아해요.",
            "자기 뜻이 강한 만큼 양보가 어려울 때가 있어요. 차례를 정하거나 역할을 나누는 놀이를 함께하면 사회성이 더 단단해져요.",
        ],
        "tip": "혼자 결정해 볼 수 있는 작은 선택거리를 주고, 친구와 협동하는 놀이를 함께해 보세요.",
    },
    "관성": {
        "title": "약속과 규칙을 지키는 결",
        "paragraphs": [
            "정해진 규칙을 지키고 맡은 일을 끝까지 해내려는 책임감이 커요. 어른의 기대를 잘 알아채고 맞춰 주려는 다정한 마음도 있어요.",
            "잘하고 싶은 마음이 커서 실수를 걱정할 수 있어요. '틀려도 괜찮아, 다시 해 보자'는 말 한마디가 큰 힘이 돼요.",
        ],
        "tip": "작은 성취도 바로 알아봐 주고, 시도한 과정을 칭찬해 주세요.",
    },
    "재성": {
        "title": "현실을 야무지게 챙기는 결",
        "paragraphs": [
            "주변을 살피고 필요한 것을 챙기는 감각이 좋아요. 친구에게 나눠 주거나 함께 계획을 세우는 것을 잘해요.",
            "갖고 싶은 것이 생기면 눈이 반짝반짝해요. 작은 계획과 기다림을 놀이처럼 함께해 보면 스스로 조절하는 힘이 자라요.",
        ],
        "tip": "용돈이나 장난감을 함께 세어 보며 계획하고 나누는 경험을 만들어 주세요.",
    },
}

PEER_GROUP = {
    "비겁": "친구들과 어울려 노는 것을 좋아하고 자기 뜻도 또렷해요. 함께 놀 때 차례와 역할을 정하는 놀이를 하면 우정이 더 깊어져요.",
    "식상": "말과 재치로 친구를 웃게 하는 편이에요. 신나는 이야기가 많으니 친구가 말할 때도 끝까지 들어 주는 연습을 하면 더 좋아요.",
    "관성": "규칙을 지키고 앞장서려는 마음이 커서 친구들이 믿고 따르는 편이에요. 친구가 실수했을 때 다독여 주는 말 한마디를 함께 배워 보세요.",
    "인성": "한두 명과 깊게 친해지는 것을 좋아하고 속이 깊어요. 새로운 친구에게 먼저 '같이 놀래?' 하고 인사하는 용기를 북돋아 주세요.",
    "재성": "챙겨 주고 나누기를 좋아해 친구들에게 인기가 많아요. 내 물건과 친구 물건을 구분하며 함께 정리하는 놀이를 해 보세요.",
}

HEALTH_SEASON_CARE = {
    "summer": {"season": "여름", "title": "뜨거운 한여름", "care": "햇살이 강한 낮에는 시원한 그늘에서 짧게 쉬고, 물을 자주 한 모금씩 마셔요."},
    "winter": {"season": "겨울", "title": "차가운 한겨울", "care": "바람이 찬 날에는 따뜻하게 입고, 몸을 녹여 주는 따뜻한 음료와 실내 놀이를 챙겨 주세요."},
    "autumn": {"season": "가을", "title": "건조한 가을·환절기", "care": "공기가 메마른 날에는 물을 자주 마시고, 목과 피부가 건조하지 않게 가습과 보습을 챙겨 주세요."},
    "between": {"season": "환절기", "title": "아침저녁으로 서늘한 환절기", "care": "아침저녁 기온 차가 클 때는 얇은 옷을 하나 더 챙기고, 가볍게 몸을 풀어 주세요."},
    "spring": {"season": "봄", "title": "바람 부는 봄", "care": "바람이 부는 날에는 수분을 자주 챙기고, 가벼운 산책으로 몸을 천천히 깨워 주세요."},
    "monsoon": {"season": "장마·고습", "title": "눅눅하고 습한 장마철", "care": "비가 이어져 습한 날에는 창문을 자주 열어 환기하고, 몸이 무겁지 않게 가볍게 걷거나 미지근한 물을 챙겨 주세요."},
}


def _s(v, default=""):
    if v is None:
        return default
    t = str(v).strip()
    return t if t else default


def _f(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _season_ko_of_branch(br):
    return {"春": "봄", "夏": "여름", "秋": "가을", "冬": "겨울"}.get(BRANCH_CLIMATE.get(br or "", {}).get("season", "春"), "봄")


def _zodiac_of(receipt):
    year = ((receipt.get("pillars") or {}).get("year") or {})
    br = year.get("branch")
    z = ZODIAC_BY_BRANCH.get(br)
    if z:
        return dict(z)
    # 폴백: 입춘 기준 연도 간지에서 찾기
    return dict(ZODIAC[0])


def _constellation_of(receipt):
    tr = receipt.get("time_resolution") or {}
    solar = ((tr.get("input") or {}).get("solar_date")) or ""
    if not solar:
        solar = str(((tr.get("calendar_conversion") or {}).get("solar_date")) or "")
    c = constellation_for_date(solar) if solar else None
    if not c:
        c = {"key": CONSTELLATION_SIGNS[0]["key"], "name": CONSTELLATION_SIGNS[0]["name"], "glyph": CONSTELLATION_SIGNS[0]["glyph"],
             "dates": CONSTELLATION_SIGNS[0]["dates"], "one_line": CONSTELLATION_SIGNS[0]["one_line"]}
    return {"key": c["key"], "name": c["name"], "glyph": c["glyph"], "dates": c["dates"], "one_line": c["one_line"],
            "img": "assets/constellation/%s.webp" % c["key"], "loop": "assets/constellation/%s.mp4" % c["key"]}


def _safe_groups(receipt):
    gc = ((receipt.get("element_flags") or {}).get("group_counts") or {})
    out = {}
    for g in ("비겁", "식상", "재성", "관성", "인성"):
        v = gc.get(g) or {}
        out[g] = int(v.get("total") or 0) if isinstance(v, dict) else 0
    return out


def _top_group(groups, order=("식상", "인성", "비겁", "관성", "재성")):
    if not groups:
        return "인성", 0
    best = max(order, key=lambda g: (groups.get(g, 0), -order.index(g)))
    return best, groups.get(best, 0)


def _good_elements(receipt):
    ta = receipt.get("three_axes") or {}
    johu = (ta.get("johu") or {}).get("need_elements") or []
    eok = (ta.get("eokbu") or {}).get("yong_elements") or []
    five = ((receipt.get("element_flags") or {}).get("five_elements", {}).get("counts") or {})
    lacking = [el for el in ("木", "火", "土", "金", "水") if int(((five.get(el) or {}).get("total") or 0) if isinstance(five.get(el), dict) else 0) == 0]
    out = []
    for el in list(johu) + list(eok) + list(lacking):
        if el in ELEMENT_GOOD and el not in out:
            out.append(el)
    if not out:
        out = ["木", "火"]
    return out[:3]


def _health_seasons(receipt, nc):
    t, h = _f(nc.get("temp_score")), _f(nc.get("hum_score"))
    tlab, hlab = _s(nc.get("temp_label")), _s(nc.get("hum_label"))
    keys = []
    if t >= 2.0 or tlab in ("燥熱", "暖"):
        keys.append("summer")
    elif t <= -2.0 or tlab in ("極寒", "寒"):
        keys.append("winter")
    if h <= -2.0 or hlab in ("過燥", "燥"):
        keys.append("autumn")
    elif h >= 2.0 or hlab in ("過濕", "濕"):
        keys.append("monsoon")   # v0.5.5.8-core(F-10): 과습은 더위(여름)가 아니라 장마·고습 케어로
    if not keys:
        if t > 0.25:
            keys.append("spring")
        else:
            keys.append("between")
    # 계절 중복 제거, 최대 2개
    uniq = []
    for k in keys:
        if k not in uniq:
            uniq.append(k)
    out = [HEALTH_SEASON_CARE[k] for k in uniq if k in HEALTH_SEASON_CARE][:2]
    return out


_TG_FOR_PARENT = {
    "비겁": "나란히 서서 함께 뛰는 동무 자리",
    "식상": "아이의 생각과 감정을 밖으로 꺼내 주는 표현 자리",
    "재": "아이가 손에 쥐고 해 보는 결실 자리",
    "관살": "아이를 바르게 이끄는 규칙과 울타리 자리",
    "인": "아이를 감싸고 채워 주는 보금자리",
}
_TG_FOR_CHILD = {
    "비겁": "함께 뛰며 힘을 보태 주는 동무",
    "식상": "아이의 재능을 활짝 펴게 해 주는 무대",
    "재": "아이가 챙길 것을 함께 세어 보는 손",
    "관살": "한 번 더 바르게 잡아 주는 이끄는 손",
    "인": "아이를 포근히 감싸는 담요",
}
_TALK_BY_GROUP = {
    "식상": "“오늘 재미있었던 걸 하나만 들려줄래?”처럼 아이가 꺼낸 이야기를 끝까지 들어 주는 대화가 잘 통해요.",
    "인성": "“그건 어떻게 알게 됐어?”처럼 궁금한 것을 함께 파고드는 대화가 아이의 생각을 더 깊게 해 줘요.",
    "비겁": "“네 생각은 어땠어?”처럼 아이의 뜻을 먼저 물어보고 차례를 함께 정하는 대화가 우정을 키워요.",
    "관성": "“어떻게 해 냈는지 들려줄래?”처럼 해낸 과정을 알아봐 주는 대화가 책임감을 북돋아 줘요.",
    "재성": "“오늘 챙긴 것 중에 제일 뿌듯한 건 뭐였어?”처럼 함께 세어 보는 대화가 야무진 감각을 자라게 해요.",
}
_SEASON_KO = {"春": "봄", "夏": "여름", "秋": "가을", "冬": "겨울"}


def _parent_label_of(receipt):
    pg = str((receipt.get("input") or {}).get("gender") or "").upper()
    return "아버지" if pg == "M" else ("어머니" if pg == "F" else "부모님")


def _daeun_pillar_now(receipt, ref_date=None):
    """지금(기준일)의 10년 흐름 기둥. 대운 전이면 첫 10년 흐름 기둥과 '전' 여부를 돌려준다."""
    dz = receipt.get("daeun") or {}
    pillars = dz.get("pillars") or []
    if not pillars:
        return None, "", False
    ref = ref_date or REFERENCE_DATE
    try:
        from .daeun import daeun_at
        res = daeun_at(dz, ref)
    except Exception:  # noqa: BLE001
        res = {"status": "", "pillar": None}
    p = res.get("pillar")
    if p is None:
        return pillars[0], str(res.get("status") or ""), False
    return p, str(res.get("status") or ""), True


def _next_daeun_of(receipt, pillar):
    pillars = (receipt.get("daeun") or {}).get("pillars") or []
    for i, p in enumerate(pillars):
        if p is pillar:
            return pillars[i + 1] if i + 1 < len(pillars) else None
    return None


def _element_relation_phrase(p_el, c_el, who="부모"):
    pk = ELEMENT_GOOD.get(p_el, {}).get("ko", "기운")
    ck_ = ELEMENT_GOOD.get(c_el, {}).get("ko", "기운")
    if p_el == c_el:
        return "두 사람 모두 %s 기운을 나눠 가진 닮은 결이에요" % pk
    if GENERATES.get(p_el) == c_el:
        return "%s의 %s 기운이 아이의 %s 기운을 키워 내는 생(生)의 흐름이에요" % (who, pk, ck_)
    if GENERATES.get(c_el) == p_el:
        return "아이의 %s 기운이 %s의 %s 기운을 북돋는 생(生)의 흐름이에요" % (ck_, who, pk)
    if CONTROLS.get(p_el) == c_el:
        return "%s의 %s 기운이 아이의 %s 기운을 다잡아 이끄는 극(克)의 흐름이에요" % (who, pk, ck_)
    return "아이의 %s 기운이 %s의 %s 기운을 다잡아 균형을 잡는 극(克)의 흐름이에요" % (ck_, who, pk)


def _season_pair_phrase(cs, ps, who=""):
    if not cs or not ps:
        return "태어난 계절의 결이 서로 다른 박자를 주고받아요"
    if cs == ps:
        return "두 사람 모두 %s철 태생이라 계절의 리듬이 닮아 있어요" % cs
    if {cs, ps} in ({"봄", "가을"}, {"여름", "겨울"}):
        return "아이는 %s철, %s는 %s철 태생으로 계절이 서로 마주 보아, 서로에게 부족한 계절의 기운을 채워 주는 짝이에요" % (cs, who or "부모", ps)
    return "아이는 %s철, %s는 %s철 태생이라 이웃한 계절처럼 자연스럽게 이어지는 사이예요" % (cs, who or "부모", ps)


def _build_parent_chem(child_receipt, parent_receipt):
    try:
        pil_c = child_receipt.get("pillars") or {}
        pil_p = parent_receipt.get("pillars") or {}
        dc, dp = (pil_c.get("day") or {}), (pil_p.get("day") or {})
        if not dc.get("stem") or not dp.get("stem"):
            return None
        nc_c = (child_receipt.get("johu") or {}).get("natal_climate") or {}
        nc_p = (parent_receipt.get("johu") or {}).get("natal_climate") or {}
        tc, hc = _f(nc_c.get("temp_score")), _f(nc_c.get("hum_score"))
        tp, hp = _f(nc_p.get("temp_score")), _f(nc_p.get("hum_score"))
        try:
            cls_c = classify(tc, hc)
            cls_p = classify(tp, hp)
            al_c = (ALIASES.get(cls_c.get("climate_alias_id")) or {}).get("name") or "아이 날씨"
            al_p = (ALIASES.get(cls_p.get("climate_alias_id")) or {}).get("name") or "부모 날씨"
        except Exception:  # noqa: BLE001
            al_c, al_p = "아이 날씨", "부모 날씨"
        who = _parent_label_of(parent_receipt)
        c_stem, p_stem = dc["stem"], dp["stem"]
        c_el, p_el = STEM_ELEMENT.get(c_stem, "木"), STEM_ELEMENT.get(p_stem, "木")
        cdm = CHILD_DM.get(c_stem, {"image": "반짝이는 아이", "trait": "고유한 기운", "gift": "자기만의 빛"})
        pdm = CHILD_DM.get(p_stem, {"image": "든든한 어른", "trait": "따뜻한 기운", "gift": "넉넉한 마음"})
        dt, dh = tp - tc, hp - hc

        # 1) 온도·습도
        if dt >= 2.0:
            temp_line = "%s의 온기가 아이의 서늘한 곳에 햇살을 더해 주는 사이예요. 아이가 움츠러들 때 %s의 밝은 기운이 포근한 담요가 되어 줘요." % (who, who)
        elif dt <= -2.0:
            temp_line = "%s의 차분한 기운이 아이의 뜨거운 곳에 시원한 그늘이 되어 주는 사이예요. 아이가 신나게 달릴 때 곁에서 쉬어 갈 자리를 만들어 줘요." % who
        else:
            temp_line = "아이와 %s는 온도가 닮아 마음이 통하기 쉬워요. 기분이 좋을 때도 힘들 때도 서로의 표정을 금세 알아차릴 수 있어요." % who
        if dh >= 2.0:
            hum_line = "%s의 촉촉한 정성이 아이의 메마른 마음에 이슬처럼 스며들어요. 말로 다정하게 안아 주는 시간이 큰 영양이 돼요." % who
        elif dh <= -2.0:
            hum_line = "%s의 맑고 건조한 정리가 아이의 넘치는 감정을 차분히 추슬러 주는 사이예요. 아이가 흔들릴 때 곁에서 호흡을 맞춰 주세요." % who
        else:
            hum_line = "아이와 %s는 감정의 온·습도도 비슷해서 함께 있을 때 편안함을 느껴요." % who
        p1 = "%s의 날씨는 「%s」, 아이의 날씨는 「%s」예요. 두 사람의 온도 차이는 %+.2f, 습도 차이는 %+.2f예요. %s %s" % (who, al_p, al_c, dt, dh, temp_line, hum_line)

        # 2) 오행 · 띠
        if p_el == c_el:
            el_line = "두 사람의 타고난 기운이 같은 %s — 닮은 점이 많아 거울을 보듯 서로를 이해하기 쉬워요." % ELEMENT_GOOD.get(c_el, {}).get("ko", "결")
        elif GENERATES.get(p_el) == c_el:
            el_line = "%s의 %s 기운이 아이의 %s 기운을 길러 주는 흐름이에요. %s가 곁에서 북돋아 줄 때 아이가 쑥쑥 자라요." % (
                who, ELEMENT_GOOD.get(p_el, {}).get("ko", ""), ELEMENT_GOOD.get(c_el, {}).get("ko", ""), who)
        elif GENERATES.get(c_el) == p_el:
            el_line = "아이의 %s 기운이 %s의 %s 기운을 북돋아 주는 흐름이에요. 아이가 웃을 때 집안에 새 기운이 돈다고 느낄 거예요." % (
                ELEMENT_GOOD.get(c_el, {}).get("ko", ""), who, ELEMENT_GOOD.get(p_el, {}).get("ko", ""))
        else:
            el_line = "%s의 %s 기운과 아이의 %s 기운은 서로 다른 박자를 가졌어요. 그 차이가 서로에게 새로운 리듬을 가르쳐 주는 사이예요." % (
                who, ELEMENT_GOOD.get(p_el, {}).get("ko", ""), ELEMENT_GOOD.get(c_el, {}).get("ko", ""))
        cb = ((pil_c.get("year") or {}).get("branch") or "")
        pb = ((pil_p.get("year") or {}).get("branch") or "")
        zc, zp = ZODIAC_BY_BRANCH.get(cb, {}), ZODIAC_BY_BRANCH.get(pb, {})
        z_line = "아이는 %s, %s는 %s예요." % (zc.get("name", "아이 띠"), who, zp.get("name", "부모 띠"))
        if cb and pb:
            pair = cb + pb if (cb + pb) in SIX_HE else ((pb + cb) if (pb + cb) in SIX_HE else None)
            if pair:
                z_line += " 두 띠가 육합(두 글자가 짝을 이룸)으로 손을 잡으니 함께 있으면 마음이 편안해지는 사이예요."
            elif (cb + pb) in CHONG or (pb + cb) in CHONG:
                z_line += " 두 띠는 서로 다른 박자로 달리지만, 그만큼 함께 놀면 아이의 세상이 넓어져요. 속도를 맞춰 가는 한 박자가 지혜예요."
            elif cb == pb:
                z_line += " 같은 띠끼리 만나 닮은 점이 많아 서로의 마음을 알기 쉬워요."
            else:
                z_line += " 서로 다른 띠의 기운이 만나 아이에게 새로운 시각을 선물해요."
        p2 = "%s — %s %s" % (pdm["image"] + " 같은 기운을 가진 " + who, el_line, z_line)

        # 3) 일간 생·극·십신 관계
        try:
            tg_pc = ten_god(p_stem, c_stem)          # 부모에게 아이는 어떤 자리인가
            tg_cp = ten_god(c_stem, p_stem)          # 아이에게 부모는 어떤 자리인가
            g_pc = ten_god_group(tg_pc)
            g_cp = ten_god_group(tg_cp)
            rel_line = _element_relation_phrase(p_el, c_el, who)
            p3 = ("%s의 일간 %s(%s)과 아이의 일간 %s(%s)은 %s. 아이에게 %s는 %s(십신 %s)이고, %s에게 아이는 %s(십신 %s)예요." % (
                who, p_stem, ELEMENT_GOOD.get(p_el, {}).get("ko", ""), c_stem, ELEMENT_GOOD.get(c_el, {}).get("ko", ""),
                rel_line, who, _TG_FOR_CHILD.get(g_cp, "다정한 자리"), tg_cp, who, _TG_FOR_PARENT.get(g_pc, "다정한 자리"), tg_pc))
        except Exception:  # noqa: BLE001
            p3 = "%s의 일간 %s과 아이의 일간 %s은 서로 다른 결을 주고받으며 균형을 잡아 가는 사이예요." % (who, p_stem, c_stem)

        # 4) 월지 계절 · 기질 맞물림
        c_mb = ((pil_c.get("month") or {}).get("branch") or "")
        p_mb = ((pil_p.get("month") or {}).get("branch") or "")
        cs = _SEASON_KO.get(BRANCH_CLIMATE.get(c_mb, {}).get("season", ""), "")
        ps = _SEASON_KO.get(BRANCH_CLIMATE.get(p_mb, {}).get("season", ""), "")
        if cs and ps:
            p4 = ("아이는 %s 계절의 땅 글자 %s 자리에서 태어나 %s을 타고났고, %s는 %s 계절의 %s 자리에서 태어나 %s을 타고났어요. %s. %s의 %s 같은 기운과 아이의 %s 같은 기운이 만나 함께 있으면 서로의 계절을 채워 줘요." % (
                cs, c_mb, cdm["trait"], who, ps, p_mb, pdm["trait"],
                _season_pair_phrase(cs, ps, who), who, pdm["image"], cdm["image"]))
        else:
            p4 = "아이는 %s을, %s는 %s을 타고나 서로 다른 계절의 결을 주고받아요." % (cdm["trait"], who, pdm["trait"])

        # 5) 아이 재능 결 ↔ 부모 기운의 받침
        c_groups = _safe_groups(child_receipt)
        p_groups = _safe_groups(parent_receipt)
        cg, cgn = _top_group(c_groups)
        pg, pgn = _top_group(p_groups)
        c_talent = GROUP_CHILD.get(cg, GROUP_CHILD["인성"])["title"]
        try:
            if GENERATES.get(p_el) == c_el or p_el == c_el:
                back_line = "%s의 %s 기운이 아이의 재능을 뒤에서 든든히 받쳐 주는 받침이 되어 줘요." % (who, ELEMENT_GOOD.get(p_el, {}).get("ko", ""))
            elif GENERATES.get(c_el) == p_el:
                back_line = "아이의 재능 기운이 %s의 기운을 북돋아, %s가 아이를 볼 때면 뿌듯함을 느끼기 쉬워요." % (who, who)
            else:
                back_line = "%s의 %s 기운은 아이의 재능과 다른 결이라, 아이가 미처 못 보는 곳을 곁에서 짚어 주는 받침이 되어 줘요." % (who, ELEMENT_GOOD.get(p_el, {}).get("ko", ""))
        except Exception:  # noqa: BLE001
            back_line = "%s의 기운이 아이의 재능을 곁에서 받쳐 주는 받침이 되어 줘요." % who
        p5 = ("아이에게 가장 많은 결은 %s이고, 그 결은 「%s」으로 나타나요. %s의 타고난 결은 「%s」예요. %s" % (
            _GROUP_KO.get(cg, cg), c_talent, who, GROUP_CHILD.get(pg, GROUP_CHILD["인성"])["title"], back_line))

        # 6) 대운 시기 손발
        c_now, c_stat, c_started = _daeun_pillar_now(child_receipt)
        p_now, p_stat, p_started = _daeun_pillar_now(parent_receipt)
        try:
            if c_now and p_now:
                c_next = _next_daeun_of(child_receipt, c_now)
                if c_started:
                    daeun_line = "아이의 10년 흐름은 지금 「%s」(%s~%s)이고, %s의 10년 흐름은 「%s」(%s~%s)예요." % (
                        c_now.get("ganzhi"), c_now.get("start_date"), c_now.get("end_date"),
                        who, p_now.get("ganzhi"), p_now.get("start_date"), p_now.get("end_date"))
                else:
                    daeun_line = "아이는 아직 첫 10년 흐름 「%s」(%s~%s)을 기다리는 때이고, %s의 10년 흐름은 지금 「%s」(%s~%s)예요." % (
                        c_now.get("ganzhi"), c_now.get("start_date"), c_now.get("end_date"),
                        who, p_now.get("ganzhi"), p_now.get("start_date"), p_now.get("end_date"))
                if c_next:
                    daeun_line += " 아이가 %s년에 「%s」로 넘어가는 시기에는 %s의 「%s」 흐름이 손발이 되어 주기 좋아요. 아이가 새로운 걸음을 뗄 때 곁에서 벗이 되어 주세요." % (
                        str(c_next.get("start_date") or "")[:4], c_next.get("ganzhi"), who, p_now.get("ganzhi"))
                else:
                    daeun_line += " 아이가 새 걸음을 뗄 때 %s의 「%s」 흐름이 손발이 되어 주기 좋아요." % (who, p_now.get("ganzhi"))
                p6 = daeun_line
            else:
                p6 = "아이와 %s가 함께 보낼 10년 흐름의 시기는 서로의 걸음에 맞춰 손발이 되어 주기 좋은 때예요." % who
        except Exception:  # noqa: BLE001
            p6 = "아이와 %s가 함께 보낼 10년 흐름의 시기는 서로의 걸음에 맞춰 손발이 되어 주기 좋은 때예요." % who

        # 7) 구체적 놀이 · 대화 조언
        good = _good_elements(child_receipt)
        acts = []
        for el in good[:2]:
            for a in ELEMENT_GOOD.get(el, {}).get("activities", [])[:1]:
                if a not in acts:
                    acts.append(a)
        act_line = ("함께 놀 때는 %s를 해 보세요." % "하고 ".join("'%s'" % a for a in acts)) if acts else "함께 놀 때는 아이가 좋아하는 놀이를 골라 같이 해 보세요."
        talk = _TALK_BY_GROUP.get(cg, _TALK_BY_GROUP["인성"])
        p7 = ("%s와의 대화는 %s %s 이런 작은 시간이 %s와 아이 사이를 더 가깝게 해 줘요." % (
            who, talk, act_line, who))

        # 8) 마무리
        p8 = "함께 있을 때 서로의 빛이 더해지는 순간을 많이 만들어 주세요. 아이가 좋아하는 색과 활동을 %s의 손길로 함께해 보면 금방 마음이 통할 거예요." % who

        headline = "%s처럼 포근한 %s와 %s처럼 반짝이는 아이 — 서로를 채우는 다정한 케미" % (
            pdm["image"], who, cdm["image"])
        paragraphs = [p1, p2, p3, p4, p5, p6, p7, p8]
        return {
            "module_version": MODULE_VERSION, "status": "ok", "headline": headline, "parent_label": who,
            "child_alias": al_c, "parent_alias": al_p, "paragraphs": paragraphs,
            "facts": [
                {"k": "%s 날씨" % who, "v": al_p}, {"k": "아이 날씨", "v": al_c},
                {"k": "온도 차이", "v": "%+.2f" % dt}, {"k": "습도 차이", "v": "%+.2f" % dh},
                {"k": "띠", "v": "%s · %s" % (zc.get("name", "—"), zp.get("name", "—"))},
                {"k": "일간 관계", "v": "%s %s ↔ 아이 %s" % (who, p_stem, c_stem)},
            ],
            "actions": acts,
            "scene": {"season": "spring" if tc >= -0.8 and tc < 2.2 else ("summer" if tc >= 2.2 else "winter"),
                      "wx": "sun" if tc >= 0.8 else ("snow" if tc <= -0.8 else "breeze"),
                      "label": "따뜻한 동화 풍경"},
            "caution": "참고용 전통 해석이에요. 부모와 아이의 관계를 점수로 매기거나 미래를 단정하지 않아요.",
        }
    except Exception:  # noqa: BLE001
        return None

def _fallback_weather(reason=""):
    return {
        "module_version": MODULE_VERSION, "status": "fallback",
        "headline": "아이의 타고난 날씨를 반짝반짝 읽어 볼게요",
        "weather_name": "", "weather_subtitle": "", "weather_icon": "sun",
        "climate": {"temp_score": 0.0, "hum_score": 0.0, "temp_label": "", "hum_label": "", "temp_ko": "고른", "hum_ko": "고른"},
        "zodiac": dict(ZODIAC[0]), "constellation": {"key": CONSTELLATION_SIGNS[0]["key"], "name": CONSTELLATION_SIGNS[0]["name"],
            "glyph": CONSTELLATION_SIGNS[0]["glyph"], "dates": CONSTELLATION_SIGNS[0]["dates"], "one_line": CONSTELLATION_SIGNS[0]["one_line"],
            "img": "assets/constellation/%s.webp" % CONSTELLATION_SIGNS[0]["key"], "loop": "assets/constellation/%s.mp4" % CONSTELLATION_SIGNS[0]["key"]},
        "temperament": {"title": "타고난 기질·기운", "paragraphs": ["아이의 타고난 결을 읽을 계산값이 충분하지 않아요. 생년월일과 태어난 시간을 다시 확인해 주세요."]},
        "talent_study": {"title": "재능·공부 결", "paragraphs": ["입력값을 다시 확인하면 아이의 재능과 공부 결을 따뜻하게 풀어 드릴게요."], "tip": ""},
        "health_seasons": {"title": "건강에서 조심할 계절", "seasons": [], "paragraph": "입력값을 다시 확인해 주세요."},
        "peer_relationships": {"title": "또래 관계", "paragraphs": ["입력값을 다시 확인해 주세요."], "tip": ""},
        "parent_chemistry_default": {"title": "부모-자녀 케미", "paragraphs": ["부모 생년월일을 넣으면 부모와 아이의 케미를 보여 드려요."], "tip": ""},
        "good_things": {"colors": [], "seasons": [], "activities": []},
        "closing": "아이는 언제나 자기만의 속도로 반짝반짝 자라요.",
        "caution": "이 이야기는 아이의 타고난 결을 따뜻하게 읽는 참고용 동화예요. 아이를 판단하거나 미래를 정하지 않아요.",
        "privacy": "입력한 정보는 내 기기에만 저장되며(삭제 가능), 주민등록번호·연락처는 받지 않아요.",
        "reason": reason,
    }


def build_child_weather(receipt: dict) -> dict:
    try:
        return _build(receipt)
    except Exception:  # noqa: BLE001
        return _fallback_weather("exception")


def _build(receipt: dict) -> dict:
    if not isinstance(receipt, dict):
        return _fallback_weather("not_dict")
    pil = receipt.get("pillars") or {}
    day = pil.get("day") or {}
    if not isinstance(day, dict) or not day.get("stem") or not day.get("branch"):
        return _fallback_weather("missing_day")
    dm = day["stem"]
    cdm = CHILD_DM.get(dm, {"image": "반짝이는 아이", "trait": "고유한 기운", "gift": "자기만의 빛"})
    nc = (receipt.get("johu") or {}).get("natal_climate") or {}
    t, h = _f(nc.get("temp_score")), _f(nc.get("hum_score"))
    tlab, hlab = _s(nc.get("temp_label")), _s(nc.get("hum_label"))
    t_ko = TEMPER_KO.get(tlab, "고른")
    h_ko = HUM_KO.get(hlab, "고른")
    try:
        cls = classify(t, h)
        aid = cls.get("climate_alias_id") or "greenhouse_breeze"
        al = ALIASES.get(aid) or ALIASES.get("greenhouse_breeze") or {}
    except Exception:  # noqa: BLE001
        aid, al = "greenhouse_breeze", {}
    wname = al.get("name") or "온실 미풍형"
    wsub = al.get("subtitle") or "고르게 흐르는 고운 결"
    wicon = al.get("icon") or "breeze"
    wcore = al.get("core") or ["아이만의 고운 날씨"]
    month_br = ((pil.get("month") or {}).get("branch") or "")
    month_season = _season_ko_of_branch(month_br)
    zodiac = _zodiac_of(receipt)
    constellation = _constellation_of(receipt)
    groups = _safe_groups(receipt)
    top_g, top_n = _top_group(groups, order=("식상", "인성", "비겁", "관성", "재성"))
    tg_info = GROUP_CHILD.get(top_g, GROUP_CHILD["인성"])
    good_els = _good_elements(receipt)
    good_colors = [{"element": el, "name": ELEMENT_GOOD[el]["color"], "hex": ELEMENT_GOOD[el]["hex"], "ko": ELEMENT_GOOD[el]["ko"]} for el in good_els]
    good_seasons = []
    for el in good_els:
        s = {"key": ELEMENT_GOOD[el]["season_key"], "name": ELEMENT_GOOD[el]["season"], "element": ELEMENT_GOOD[el]["ko"]}
        if s["key"] not in [x["key"] for x in good_seasons]:
            good_seasons.append(s)
    good_acts = []
    for el in good_els:
        for a in ELEMENT_GOOD[el]["activities"]:
            if a not in good_acts:
                good_acts.append(a)
    good_acts = good_acts[:5]
    # 기질 문단
    temper = [
        "아이는 %s처럼 %s을 타고났어요. 태어난 계절은 %s이고, 타고난 온도는 %s 쪽, 습도는 %s 쪽이에요." % (
            cdm["image"], cdm["trait"], month_season, t_ko, h_ko),
        "그래서 사주 날씨로는 「%s」 — %s. %s, %s." % (wname, wsub, wcore[0] if wcore else "아이만의 고운 날씨", wcore[1] if len(wcore) > 1 else "천천히 피어나는 결"),
        "아이의 가장 큰 선물은 %s예요. 이 기운을 북돋아 주는 색은 %s, 계절은 %s예요." % (
            cdm["gift"], "·".join([c["name"] for c in good_colors[:2]]) or "고운 색", "·".join([s["name"] for s in good_seasons[:2]]) or "고른 계절"),
    ]
    # 재능·공부 결
    talent = {
        "title": "재능·공부 결",
        "top_group": _GROUP_KO.get(top_g, top_g), "top_count": top_n,
        "paragraphs": list(tg_info["paragraphs"]),
        "tip": tg_info["tip"],
        "facts": [{"k": "가장 많은 결", "v": "%s %d글자" % (_GROUP_KO.get(top_g, top_g), top_n)}],
    }
    # 건강에서 조심할 계절
    seasons = _health_seasons(receipt, nc)
    health = {
        "title": "건강에서 조심할 계절",
        "seasons": seasons,
        "paragraph": ("아이의 날씨는 ‘%s·%s’ 결이에요. 아프다는 뜻이 아니라, %s에 조금 더 살펴 주면 좋다는 생활 참고예요. "
                      "몸이 불편하면 소아과 전문의와 상담해 주세요." % (
                          t_ko, h_ko, "·".join([s["season"] for s in seasons]) or "환절기")),
    }
    # 또래 관계
    social_order = ("비겁", "식상", "관성", "인성", "재성")
    peer_g, peer_n = _top_group(groups, order=social_order)
    peer_line = PEER_GROUP.get(peer_g, PEER_GROUP["인성"])
    peer = {
        "title": "또래 관계",
        "paragraphs": [
            "또래 관계에서는 %s의 결이 가장 두드러져요. %s" % (_GROUP_KO.get(peer_g, peer_g), peer_line),
            "친구와 어울리는 시간을 충분히 주고, 감정을 말로 표현하는 법을 함께 연습해 주세요.",
        ],
        "tip": "함께 놀 때 차례를 정하거나 역할을 나누는 놀이를 해 보세요.",
        "top_group": _GROUP_KO.get(peer_g, peer_g), "top_count": peer_n,
    }
    default_parent = {
        "title": "부모-자녀 케미",
        "paragraphs": [
            "부모 생년월일을 넣으면 부모와 아이의 온도·습도, 타고난 기운의 색, 띠가 어떻게 어울리는지 따뜻한 이야기로 보여 드려요.",
            "지금은 아이 혼자의 타고난 결만 담았어요. 위의 '부모 생년월일 넣기 · 눌러서 펼치기' 버튼을 누르면 부모 입력칸이 열려요.",
        ],
        "tip": "부모님의 생년월일을 넣으면 아이와의 다정한 케미를 함께 풀어 드려요.",
    }
    closing = "아이는 %s처럼 자기만의 속도로 반짝반짝 자라요. 오늘도 아이의 작은 빛을 한 번 더 알아봐 주세요." % cdm["image"]
    return _josa.fix_obj({
        "module_version": MODULE_VERSION, "status": "ok",
        "headline": "「%s」 %s" % (wname, wsub),
        "weather_name": wname, "weather_subtitle": wsub, "weather_icon": wicon, "weather_alias_id": aid,
        "climate": {"temp_score": t, "hum_score": h, "temp_label": tlab, "hum_label": hlab, "temp_ko": t_ko, "hum_ko": h_ko,
                    "state_label": _s(nc.get("state_label_ko"), _s(nc.get("state_label")))},
        "zodiac": zodiac, "constellation": constellation,
        "temperament": {"title": "타고난 기질·기운", "paragraphs": temper,
                        "facts": [{"k": "태어난 계절", "v": month_season}, {"k": "온도", "v": t_ko}, {"k": "습도", "v": h_ko}]},
        "talent_study": talent, "health_seasons": health, "peer_relationships": peer,
        "parent_chemistry_default": default_parent,
        "good_things": {"colors": good_colors, "seasons": good_seasons, "activities": good_acts},
        "closing": closing,
        "caution": "이 이야기는 아이의 타고난 결을 따뜻하게 읽는 참고용 동화예요. 아이를 판단하거나 미래를 정하지 않아요.",
        "privacy": "입력한 정보는 내 기기에만 저장되며(삭제 가능), 주민등록번호·연락처는 받지 않아요.",
        "scene": {"season": {"봄": "spring", "여름": "summer", "가을": "autumn", "겨울": "winter"}.get(month_season, "spring"), "wx": wicon,
                  "label": "%s · %s" % (month_season, wname)},
    })


def build_parent_child_chemistry(child_receipt: dict, parent_receipt: dict) -> dict:
    try:
        if not isinstance(child_receipt, dict) or not isinstance(parent_receipt, dict):
            return None
        out = _build_parent_chem(child_receipt, parent_receipt)
        return out
    except Exception:  # noqa: BLE001
        return None


# ============================================================================
# v0.5.5.13 — 「우리 가족 날씨」 (부모 두 명 + 아이, 3인) — 문단 9개 + 향후 5년 무협지 톤 서사
# ============================================================================
FAMILY_MODULE_VERSION = "v0.5.5.13"
FAMILY_YEARS = (2027, 2028, 2029, 2030, 2031)
_TG_KO_SHORT = {
    "비견": "비견(나란히 선 동무 기운)", "겁재": "겁재(함께 겨루는 경쟁 기운)",
    "식신": "식신(꾸준히 표현하는 기운)", "상관": "상관(재치 있게 톡 튀는 표현 기운)",
    "편재": "편재(넓게 굴려 보는 재물 기운)", "정재": "정재(차곡차곡 챙기는 재물 기운)",
    "편관": "편관(밀고 나가게 하는 기운)", "정관": "정관(반듯한 자리·규칙 기운)",
    "편인": "편인(남다른 눈으로 파고드는 기운)", "정인": "정인(포근히 받아들이는 기운)",
}


def _sg1(v):
    try:
        return "%+.2f" % float(v)
    except (TypeError, ValueError):
        return "0.00"


def _family_member(receipt, role, label):
    pil = receipt.get("pillars") or {}
    day = pil.get("day") or {}
    dm = day.get("stem") or "甲"
    el = STEM_ELEMENT.get(dm, "木")
    eg = ELEMENT_GOOD.get(el, {})
    nc = (receipt.get("johu") or {}).get("natal_climate") or {}
    t, h = _f(nc.get("temp_score")), _f(nc.get("hum_score"))
    tlab, hlab = _s(nc.get("temp_label")), _s(nc.get("hum_label"))
    try:
        cls = classify(t, h)
        aid = cls.get("climate_alias_id") or "greenhouse_breeze"
        al = (ALIASES.get(aid) or {}).get("name") or "고른 날씨"
    except Exception:  # noqa: BLE001
        aid, al = "greenhouse_breeze", "고른 날씨"
    year_br = (pil.get("year") or {}).get("branch") or ""
    z = ZODIAC_BY_BRANCH.get(year_br, {})
    month_br = (pil.get("month") or {}).get("branch") or ""
    season = _SEASON_KO.get(BRANCH_CLIMATE.get(month_br, {}).get("season", ""), "")
    groups = _safe_groups(receipt)
    tg, tgn = _top_group(groups)
    good = _good_elements(receipt)
    dae_now, _st, dae_started = _daeun_pillar_now(receipt)
    gz_line = " ".join(str((pil.get(k) or {}).get("ganzhi") or "") for k in ("year", "month", "day", "hour")).strip()
    return {
        "role": role, "label": label,
        "day_stem": dm, "day_element": el, "element_ko": eg.get("ko", ""), "color": eg.get("color", ""), "hex": eg.get("hex", "#888"),
        "temp_score": round(t, 2), "hum_score": round(h, 2), "temp_label": tlab, "hum_label": hlab,
        "temp_ko": TEMPER_KO.get(tlab, "고른"), "hum_ko": HUM_KO.get(hlab, "고른"),
        "weather_name": al, "weather_alias_id": aid,
        "zodiac": {"key": z.get("key", ""), "name": z.get("name", "—"), "img": z.get("img", "")},
        "year_branch": year_br, "month_branch": month_br, "month_season": season,
        "eight": gz_line,
        "top_group": tg, "top_group_ko": _GROUP_KO.get(tg, tg),
        "good_elements": list(good),
        "daeun_now": (dae_now or {}).get("ganzhi", ""), "daeun_period": ("%s~%s" % (dae_now.get("start_date"), dae_now.get("end_date"))) if dae_now else "",
        "daeun_started": bool(dae_started),
        "pillars_obj": pil,
    }


def _fam_pair_sentence(a, b):
    """a·b 두 사람의 일간 생·극 + 십신 관계 문장(동화 톤)."""
    a_el, b_el = a["day_element"], b["day_element"]
    a_st, b_st = a["day_stem"], b["day_stem"]
    try:
        rel = _element_relation_phrase(b_el, a_el, b["label"])
        tg_ab = ten_god(a_st, b_st)   # a에게 b는?
        tg_ba = ten_god(b_st, a_st)
        return "%s의 일간 %s(%s)과 %s의 일간 %s(%s)은 %s. %s에게 %s는 %s이고, %s에게 %s는 %s예요." % (
            a["label"], a_st, _ELEM_KO_NAME.get(a_el, a["element_ko"]), b["label"], b_st, _ELEM_KO_NAME.get(b_el, b["element_ko"]),
            rel, a["label"], b["label"], _TG_KO_SHORT.get(tg_ab, tg_ab), b["label"], a["label"], _TG_KO_SHORT.get(tg_ba, tg_ba))
    except Exception:  # noqa: BLE001
        return "%s의 일간 %s과 %s의 일간 %s은 서로 다른 결을 주고받으며 균형을 잡아요." % (a["label"], a_st, b["label"], b_st)


_ELEM_KO_NAME = {"木": "나무", "火": "불", "土": "흙", "金": "쇠", "水": "물"}


def _family_member_line(m):
    return "%s — 「%s」, 온도 %s(%s) · 습도 %s(%s), 기운 색 %s(%s), 띠 %s, 태어난 계절 %s" % (
        m["label"], m["weather_name"], _sg1(m["temp_score"]), m["temp_ko"], _sg1(m["hum_score"]), m["hum_ko"],
        m["color"], m["element_ko"], m["zodiac"]["name"], m["month_season"] or "—")


def _branch_pair(a_br, b_br):
    if not a_br or not b_br:
        return ""
    if (a_br + b_br) in SIX_HE or (b_br + a_br) in SIX_HE:
        return "육합(두 글자가 짝을 이룸)"
    if (a_br + b_br) in CHONG or (b_br + a_br) in CHONG:
        return "충(마주 보는 자리)"
    if a_br == b_br:
        return "같은 글자"
    return ""


def build_family_weather(child_receipt, mother_receipt, father_receipt):
    """부모 두 명 + 아이 3인 「우리 가족 날씨」 — 문단 9개(표·5년 서사·근거 포함)."""
    try:
        if not all(isinstance(r, dict) for r in (child_receipt, mother_receipt, father_receipt)):
            return None
        if not (child_receipt.get("pillars") or {}).get("day", {}).get("stem"):
            return None
        if not (mother_receipt.get("pillars") or {}).get("day", {}).get("stem"):
            return None
        if not (father_receipt.get("pillars") or {}).get("day", {}).get("stem"):
            return None
        child = _family_member(child_receipt, "child", "아이")
        mother = _family_member(mother_receipt, "mother", "어머니")
        father = _family_member(father_receipt, "father", "아버지")
        members = [child, mother, father]
        by_role = {m["role"]: m for m in members}

        # ---------- 一) 가족 원국 나란히 ----------
        warm = max(members, key=lambda m: m["temp_score"])
        cool = min(members, key=lambda m: m["temp_score"])
        wet = max(members, key=lambda m: m["hum_score"])
        dry = min(members, key=lambda m: m["hum_score"])
        zodiac_notes = []
        for i in range(3):
            for j in range(i + 1, 3):
                rel = _branch_pair(members[i]["year_branch"], members[j]["year_branch"])
                if rel:
                    zodiac_notes.append("%s(%s)와 %s(%s)는 띠가 %s예요" % (
                        members[i]["label"], members[i]["zodiac"]["name"], members[j]["label"], members[j]["zodiac"]["name"], rel))
        s1 = {
            "id": "jeonguk", "no": "一", "title": "가족 원국 나란히", "subtitle": "온도·습도·기운 색·띠",
            "paragraphs": [
                "세 사람의 타고난 날씨를 한 줄씩 펼쳐 놓았어요. 아래 목록에서 각자의 온도·습도·기운 색·띠를 나란히 볼 수 있어요.",
                "세 사람 중 온도가 가장 따뜻한 쪽은 %s(%s), 가장 서늘한 쪽은 %s(%s)이고, 습도가 가장 촉촉한 쪽은 %s(%s), 가장 메마른 쪽은 %s(%s)예요. %s" % (
                    warm["label"], _sg1(warm["temp_score"]), cool["label"], _sg1(cool["temp_score"]),
                    wet["label"], _sg1(wet["hum_score"]), dry["label"], _sg1(dry["hum_score"]),
                    (" · ".join(zodiac_notes) + ".") if zodiac_notes else "세 사람의 띠는 서로 다른 리듬을 가졌어요."),
            ],
            "facts": [{"k": m["label"], "v": (_family_member_line(m)[len(m["label"]) + 3:] if _family_member_line(m).startswith(m["label"] + " — ") else _family_member_line(m))} for m in members],
        }

        # ---------- 二) 세 사람 일간 생·극·십신 ----------
        s2 = {
            "id": "sipsin", "no": "二", "title": "세 사람 일간 생·극·십신", "subtitle": "하늘 글자끼리 서로 어떤 기운을 주고받나",
            "paragraphs": [
                "세 사람의 중심 글자(일간)를 나란히 놓고 보았어요. " + _fam_pair_sentence(child, mother) + " ",
                _fam_pair_sentence(child, father) + " " + _fam_pair_sentence(mother, father),
            ],
            "facts": [
                {"k": "%s ↔ %s" % (child["label"], mother["label"]), "v": "%s(%s) × %s(%s)" % (child["day_stem"], child["element_ko"], mother["day_stem"], mother["element_ko"])},
                {"k": "%s ↔ %s" % (child["label"], father["label"]), "v": "%s(%s) × %s(%s)" % (child["day_stem"], child["element_ko"], father["day_stem"], father["element_ko"])},
                {"k": "%s ↔ %s" % (mother["label"], father["label"]), "v": "%s(%s) × %s(%s)" % (mother["day_stem"], mother["element_ko"], father["day_stem"], father["element_ko"])},
            ],
        }

        # ---------- 三) 집안의 날씨 — 채워 주는 곳 ----------
        fills = []
        for giver, recv in ((mother, child), (father, child), (mother, father), (father, mother), (child, mother), (child, father)):
            if giver["temp_score"] - recv["temp_score"] >= 1.2:
                fills.append("%s의 온기가 %s의 서늘한 곳을 데워 줘요" % (giver["label"], recv["label"]))
            elif recv["temp_score"] - giver["temp_score"] >= 1.2:
                fills.append("%s의 차분한 그늘이 %s의 뜨거운 곳을 식혀 줘요" % (giver["label"], recv["label"]))
            if giver["hum_score"] - recv["hum_score"] >= 1.2:
                fills.append("%s의 촉촉한 정성이 %s의 메마른 기운을 적셔 줘요" % (giver["label"], recv["label"]))
            elif recv["hum_score"] - giver["hum_score"] >= 1.2:
                fills.append("%s의 맑은 정리가 %s의 넘치는 습기를 추슬러 줘요" % (giver["label"], recv["label"]))
            if GENERATES.get(giver["day_element"]) == recv["day_element"]:
                fills.append("%s의 %s 기운이 %s의 %s 기운을 키워 주는 생(生)의 흐름이에요" % (
                    giver["label"], giver["element_ko"], recv["label"], recv["element_ko"]))
        # 중복 제거
        uniq_fills = []
        for f in fills:
            if f not in uniq_fills:
                uniq_fills.append(f)
        if uniq_fills:
            fill_paras = [
                "한 지붕 아래에서 서로의 빈 곳을 채워 주는 자리를 %d가지 찾았어요. 아래 목록에서 누가 누구의 어떤 곳을 채우는지 하나씩 살펴보세요." % len(uniq_fills[:5]),
                "이런 자리에서는 받는 사람이 아니라 주는 사람이 먼저 힘을 썼을 수 있어요. 채워 주는 쪽에게도 고맙다는 말 한 마디를 꼭 건네 보세요.",
            ]
        else:
            fill_paras = [
                "세 사람의 온도와 습도가 고르게 퍼져 있어 한 사람이 크게 채워 줄 필요가 없는 편안한 집이에요. 각자 자신의 결을 지키면서도 함께 있을 때 온기가 모자라지 않은 구조예요.",
                "고른 집안일수록 서로에게 기대는 연습을 조금씩 해 보면 좋아요. 작은 부탁 하나를 매일 어머니·아버지·아이 모두에게 돌아가며 해 보세요.",
            ]
        s3 = {
            "id": "fill", "no": "三", "title": "집안의 날씨 — 채워 주는 곳", "subtitle": "누구의 무엇이 누구의 빈 곳을 채우나",
            "paragraphs": fill_paras,
            "facts": [{"k": "%d" % (i + 1), "v": f} for i, f in enumerate(uniq_fills[:5])],
        }

        # ---------- 四) 집안의 날씨 — 부딪히기 쉬운 곳 ----------
        bumps = []
        for a, b in ((child, mother), (child, father), (mother, father)):
            gaps = []
            if abs(a["temp_score"] - b["temp_score"]) >= 2.0:
                gaps.append("온도 차이 %.2f" % abs(a["temp_score"] - b["temp_score"]))
            if abs(a["hum_score"] - b["hum_score"]) >= 2.0:
                gaps.append("습도 차이 %.2f" % abs(a["hum_score"] - b["hum_score"]))
            if CONTROLS.get(a["day_element"]) == b["day_element"] or CONTROLS.get(b["day_element"]) == a["day_element"]:
                gaps.append("서로 다잡는 기운(극)")
            zrel = _branch_pair(a["year_branch"], b["year_branch"])
            if zrel == "충(마주 보는 자리)":
                gaps.append("띠가 마주 보는 자리(충)")
            if gaps:
                bumps.append("%s와 %s는 %s이 있어요. 서로의 속도를 맞추는 한 박자가 지혜예요" % (a["label"], b["label"], ", ".join(gaps)))
        if not bumps:
            bumps.append("크게 부딪히는 자리는 드물어요. 다만 온도가 비슷한 사람끼리는 같은 곳에서 함께 지치기 쉬우니, 쉬어 가는 시간을 따로 만들어 주세요")
        s4 = {
            "id": "clash", "no": "四", "title": "집안의 날씨 — 부딪히기 쉬운 곳", "subtitle": "다른 박자를 알아 가는 신호",
            "paragraphs": [
                "부딪힘은 나쁜 것이 아니라 서로 다른 박자를 알아 가는 신호예요. 세 사람 사이에서 박자가 어긋나기 쉬운 자리는 %d가지예요. 아래 목록에서 이유와 함께 하나씩 살펴보세요." % len(bumps[:3]),
                "말이 높아지려는 순간에는 '지금 내 쪽 날씨는 이래' 하고 자기 기분을 먼저 한 줄로 말해 보세요. 상대를 탓하기 전에 내 온도부터 알려 주면 부딪힘이 한결 부드러워져요.",
            ],
            "facts": [{"k": "%d" % (i + 1), "v": b} for i, b in enumerate(bumps[:3])],
        }

        # ---------- 五) 향후 5년 대운·세운 겹침 (2027~2031, 연도별 무협지 톤 서사) ----------
        try:
            from .flow_narrative import build_flow_narratives
            flows = {
                "child": build_flow_narratives(child_receipt),
                "mother": build_flow_narratives(mother_receipt),
                "father": build_flow_narratives(father_receipt),
            }
        except Exception:  # noqa: BLE001
            flows = {}
        year_items = []
        for y in FAMILY_YEARS:
            gz = ck.seun_ganzhi(y)
            per = {}
            for m in members:
                fl = flows.get(m["role"]) or {}
                it = None
                for x in (fl.get("seun") or []):
                    if x.get("year") == y:
                        it = x
                        break
                per[m["role"]] = it
            daeuns = {m["role"]: m["daeun_now"] for m in members}
            absent = [m for m in members if not daeuns.get(m["role"])]
            intro = ("강호의 달력이 %d년 %s로 넘어간다. 아이의 물길은 「%s」, 어머니의 물길은 「%s」, 아버지의 물길은 「%s」 위에 있고, 이 해의 세운 %s가 그 위로 바람을 보낸다." % (
                y, gz, daeuns["child"] or "—", daeuns["mother"] or "—", daeuns["father"] or "—", gz))
            paras = [intro]
            mem_out = []
            for m in members:
                it = per.get(m["role"])
                if it:
                    first = (it.get("paragraphs") or [""])[0]
                else:
                    first = "%s의 이 해 세운은 %s이고 10년 흐름은 「%s」예요." % (m["label"], gz, daeuns.get(m["role"]) or "—")
                paras.append("%s 자리에서는 — %s" % (m["label"], first))
                mem_out.append({
                    "role": m["role"], "label": m["label"], "seun": gz,
                    "daeun": daeuns.get(m["role"]) or "", "daeun_period": m["daeun_period"] or "",
                    "ten_god": ten_god(m["day_stem"], gz[0]) if gz else "",
                    "direction": (it or {}).get("direction") or "",
                    "direction_label": (it or {}).get("direction_label") or "",
                    "signal_text": (it or {}).get("signal_text") or "",
                })
            dirs = [(per.get(m["role"]) or {}).get("direction") for m in members]
            dlabels = [(per.get(m["role"]) or {}).get("direction_label") or "" for m in members]
            if all(d == dirs[0] and d for d in dirs):
                together = "세 사람의 바람이 같은 쪽으로 불어요. 한 해의 기운이 한 방향으로 모이니, 가족이 같은 목표를 정해 함께 걸어가기 좋은 때예요."
            elif all(d for d in dirs) and len(set(dirs)) == 2:
                together = "세 사람의 바람이 두 갈래로 나뉘어요. 서로 다른 방향을 가리키는 해일수록 각자의 결을 존중하고 역할을 나눠 맡으면 좋아요."
            else:
                together = "세 사람의 바람이 저마다 다른 쪽으로 불어요. 자기 길을 가되 저녁 한 끼는 함께 나누는 시간이 가족을 묶어 주는 닻이 돼요."
            if any(dlabels):
                together += " (" + " · ".join("%s %s" % (m["label"], dl or "고른 흐름") for m, dl in zip(members, dlabels)) + ")"
            paras.append("세 사람을 한데 놓으면 — " + together)
            year_items.append({
                "year": y, "ganzhi": gz,
                "title": "%d년 %s — 세 사람의 바람이 한 지붕에서 만나는 해" % (y, gz),
                "subtitle": "아이 「%s」 · 어머니 「%s」 · 아버지 「%s」의 물길 위에서" % (daeuns["child"] or "—", daeuns["mother"] or "—", daeuns["father"] or "—"),
                "paragraphs": paras,
                "members": mem_out,
                "signal_text": " / ".join("%s: %s" % (x["label"], x["signal_text"]) for x in mem_out if x["signal_text"]),
            })
        s5 = {
            "id": "years", "no": "五", "title": "향후 5년 대운·세운 겹침", "subtitle": "2027년부터 해마다 세 사람의 바람을 무협지 톤으로",
            "paragraphs": [
                "2027년 丁未부터 2031년 辛亥까지 다섯 해를 세 사람의 10년 흐름(대운)과 그 해 흐름(세운)을 겹쳐 펼쳐 보았어요. 해마다 세 사람 각자의 바람을 무협지 톤으로 적었어요.",
                "흐름은 방향을 보여 주는 참고 나침반이에요. 어느 해가 좋고 나쁘다고 단정하지 않아요.",
            ],
            "years": year_items,
            "facts": [],
        }

        # ---------- 六) 맞는 색·활동 ----------
        color_map = {}
        act_list = []
        for m in members:
            for el in m["good_elements"]:
                eg = ELEMENT_GOOD.get(el, {})
                if eg and eg["color"] not in color_map:
                    color_map[eg["color"]] = {"name": eg["color"], "hex": eg["hex"], "ko": eg["ko"], "role": m["label"], "element": el}
            for el in m["good_elements"][:2]:
                for a in ELEMENT_GOOD.get(el, {}).get("activities", []):
                    if a not in act_list:
                        act_list.append(a)
        colors = list(color_map.values())
        s6 = {
            "id": "colors", "no": "六", "title": "가족에게 맞는 색·활동", "subtitle": "세 사람이 함께 쓰면 좋은 기운의 색과 놀이",
            "paragraphs": [
                "세 사람에게 필요한 기운의 색을 모으면 %s예요. 거실 쿠션·식탁 매트·아이 방 소품처럼 눈에 자주 닿는 곳에 하나씩 둬 보세요." % (
                    ", ".join("%s(%s)" % (c["name"], c["ko"]) for c in colors[:5]) or "고운 색"),
                "함께 해 보기 좋은 놀이는 %s예요. 온 가족이 한 가지씩 돌아가며 골라 주말에 한 번씩 해 보세요." % (
                    ", ".join("'%s'" % a for a in act_list[:5]) or "산책과 그림 그리기"),
            ],
            "facts": [{"k": c["name"], "v": "%s · %s의 %s 기운" % (c["ko"], c["role"], c["element"])} for c in colors],
            "colors": colors, "activities": act_list[:8],
        }

        # ---------- 七) 가족 대화법 ----------
        talk_lines = []
        for m in members:
            t = _TALK_BY_GROUP.get(m["top_group"], _TALK_BY_GROUP["인성"])
            talk_lines.append("%s와는 — %s" % (m["label"], t))
        s7 = {
            "id": "talk", "no": "七", "title": "가족 대화법", "subtitle": "세 사람의 결에 맞춘 말 한마디",
            "paragraphs": [
                "같은 말도 기운의 결에 따라 다르게 닿아요. 세 사람에게 각각 잘 통하는 대화의 첫마디를 적어 두었어요.",
                " / ".join(talk_lines),
                "오늘 저녁 식탁에서 세 사람이 한 사람씩 오늘의 기분을 한 줄로 말해 보는 시간을 가져 보세요. 한 줄이면 충분해요.",
            ],
            "facts": [{"k": m["label"], "v": m["top_group_ko"]} for m in members],
        }

        # ---------- 八) 조심할 시기 ----------
        cautions = []
        try:
            cnc = (child_receipt.get("johu") or {}).get("natal_climate") or {}
            hseasons = _health_seasons(child_receipt, cnc)
            if hseasons:
                cautions.append("아이는 %s에 조금 더 살펴 주면 좋아요" % "·".join(s.get("season", "") for s in hseasons if s.get("season")))
        except Exception:  # noqa: BLE001
            pass
        for m in members:
            day_br = ((m["pillars_obj"].get("day") or {}).get("branch") or "")
            yr_br = m["year_branch"]
            hit_years = []
            for y in FAMILY_YEARS:
                sy = ck.seun_ganzhi(y)[1]
                if (sy + day_br in CHONG) or (day_br + sy in CHONG) or (sy + yr_br in CHONG) or (yr_br + sy in CHONG):
                    hit_years.append("%d년" % y)
            if hit_years:
                cautions.append("%s는 %s에 바람이 세게 부는 자리(세운과 마주 봄)라 일정을 조금 넉넉히 잡아 두면 좋아요" % (m["label"], ", ".join(hit_years)))
        if not cautions:
            cautions.append("세 사람 모두 크게 치우친 시기는 없어요. 환절기에는 일정을 조금 여유 있게 잡아 주세요")
        s8 = {
            "id": "caution", "no": "八", "title": "조심할 시기", "subtitle": "조금 더 살펴 주면 좋은 계절·해",
            "paragraphs": [
                "아래 목록은 나쁜 일이 생긴다는 뜻이 아니라, 생활에서 조금 더 챙겨 주면 좋다는 참고예요. 해당되는 계절·해에는 일정을 조금 여유 있게 잡아 주세요.",
                "몸이 불편하면 소아과·가정의학과 전문의와 상담해 주세요. 이 이야기는 진단이 아니에요.",
            ],
            "facts": [{"k": "%d" % (i + 1), "v": c} for i, c in enumerate(cautions)],
        }

        # ---------- 九) 근거 표 ----------
        rows = [
            ["타고난 여덟 글자"] + [m["eight"] or "—" for m in members],
            ["일간"] + ["%s(%s·%s)" % (m["day_stem"], m["day_element"], m["element_ko"]) for m in members],
            ["월지·계절"] + ["%s · %s" % (m["month_branch"] or "—", m["month_season"] or "—") for m in members],
            ["온도 점수"] + ["%s (%s)" % (_sg1(m["temp_score"]), m["temp_ko"]) for m in members],
            ["습도 점수"] + ["%s (%s)" % (_sg1(m["hum_score"]), m["hum_ko"]) for m in members],
            ["기운 색"] + ["%s (%s)" % (m["color"], m["element_ko"]) for m in members],
            ["띠"] + [m["zodiac"]["name"] for m in members],
            ["가장 많은 결"] + [m["top_group_ko"] for m in members],
            ["지금 10년 흐름"] + ["%s (%s)" % (m["daeun_now"] or "—", m["daeun_period"] or "—") for m in members],
            ["2027년 세운"] + ["%s · %s" % (ck.seun_ganzhi(2027), ten_god(m["day_stem"], ck.seun_ganzhi(2027)[0])) for m in members],
        ]
        s9 = {
            "id": "basis", "no": "九", "title": "근거 표", "subtitle": "세 사람의 계산 영수증 값 그대로",
            "paragraphs": ["이 표의 숫자는 모두 엔진이 계산한 영수증 값 그대로예요. 같은 입력이면 같은 문장과 같은 표가 나와요."],
            "table": {"columns": ["구분", "아이", "어머니", "아버지"], "rows": rows},
        }

        sections = [s1, s2, s3, s4, s5, s6, s7, s8, s9]
        out_members = [{k: v for k, v in m.items() if k not in ("pillars_obj", "good_elements")} for m in members]
        headline = "한 지붕 아래 세 사람의 날씨 — %s, %s, %s" % (mother["weather_name"], father["weather_name"], child["weather_name"])
        return _josa.fix_obj({
            "module_version": FAMILY_MODULE_VERSION, "status": "ok",
            "title": "우리 가족 날씨", "headline": headline,
            "summary": "아이 「%s」, 어머니 「%s」, 아버지 「%s」 — 세 사람의 온도·습도·기운·띠와 일간 생·극·십신, 향후 5년 대운·세운 겹침까지 한눈에 흐름을 잡을 수 있게 정리했어요." % (
                child["weather_name"], mother["weather_name"], father["weather_name"]),
            "members": out_members,
            "sections": sections,
            "years": year_items,
            "care": {"colors": colors, "activities": act_list[:8], "talk": talk_lines, "caution_periods": cautions},
            "basis_table": s9["table"],
            "caution": "참고용 전통 해석이에요. 가족의 관계와 미래를 점수로 매기거나 단정하지 않아요.",
        })
    except Exception:  # noqa: BLE001
        return None

__all__ = ["MODULE_VERSION", "FAMILY_MODULE_VERSION", "FORBIDDEN_TERMS", "build_child_weather", "build_parent_child_chemistry", "build_family_weather", "ZODIAC"]
