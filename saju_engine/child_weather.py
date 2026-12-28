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
from .constants import BRANCH_CLIMATE, BRANCH_ELEMENT, CHONG, CONTROLS, GENERATES, HIDDEN_MAIN, SIX_HE, STEM_ELEMENT, ten_god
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
        pg = str((parent_receipt.get("input") or {}).get("gender") or "").upper()
        who = "아빠" if pg == "M" else ("엄마" if pg == "F" else "부모님")
        c_stem, p_stem = dc["stem"], dp["stem"]
        c_el, p_el = STEM_ELEMENT.get(c_stem, "木"), STEM_ELEMENT.get(p_stem, "木")
        cdm = CHILD_DM.get(c_stem, {"image": "반짝이는 아이", "trait": "고유한 기운", "gift": "자기만의 빛"})
        pdm = CHILD_DM.get(p_stem, {"image": "든든한 어른", "trait": "따뜻한 기운", "gift": "넉넉한 마음"})
        dt, dh = tp - tc, hp - hc
        # 온도 케미
        if dt >= 2.0:
            temp_line = "%s의 온기가 아이의 서늘한 곳에 햇살을 더해 주는 사이예요. 아이가 움츠러들 때 %s의 밝은 기운이 포근한 담요가 되어 줘요." % (who, who)
        elif dt <= -2.0:
            temp_line = "%s의 차분한 기운이 아이의 뜨거운 곳에 시원한 그늘이 되어 주는 사이예요. 아이가 신나게 달릴 때 곁에서 쉬어 갈 자리를 만들어 줘요." % who
        else:
            temp_line = "아이와 %s는 온도가 닮아 마음이 통하기 쉬워요. 기분이 좋을 때도 힘들 때도 서로의 표정을 금세 알아차릴 수 있어요." % who
        # 습도 케미
        if dh >= 2.0:
            hum_line = "%s의 촉촉한 정성이 아이의 메마른 마음에 이슬처럼 스며들어요. 말로 다정하게 안아 주는 시간이 큰 영양이 돼요." % who
        elif dh <= -2.0:
            hum_line = "%s의 맑고 건조한 정리가 아이의 넘치는 감정을 차분히 추슬러 주는 사이예요. 아이가 흔들릴 때 곁에서 호흡을 맞춰 주세요." % who
        else:
            hum_line = "아이와 %s는 감정의 온·습도도 비슷해서 함께 있을 때 편안함을 느껴요." % who
        # 오행 관계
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
        # 띠(연지) 관계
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
        good = _good_elements(child_receipt)
        acts = []
        for el in good[:2]:
            for a in ELEMENT_GOOD.get(el, {}).get("activities", [])[:1]:
                if a not in acts:
                    acts.append(a)
        headline = "%s처럼 포근한 %s와 %s처럼 반짝이는 아이 — 서로를 채우는 다정한 케미" % (
            pdm["image"], who, cdm["image"])
        paragraphs = [
            "%s의 날씨는 「%s」, 아이의 날씨는 「%s」예요. %s %s" % (who, al_p, al_c, temp_line, hum_line),
            "%s — %s %s" % (pdm["image"] + " 같은 기운을 가진 " + who, el_line, z_line),
            "함께 있을 때 서로의 빛이 더해지는 순간을 많이 만들어 주세요. 아이가 좋아하는 색과 활동을 %s의 손길로 함께해 보면 금방 마음이 통할 거예요." % who,
        ]
        return {
            "module_version": MODULE_VERSION, "status": "ok", "headline": headline, "parent_label": who,
            "child_alias": al_c, "parent_alias": al_p, "paragraphs": paragraphs,
            "facts": [
                {"k": "%s 날씨" % who, "v": al_p}, {"k": "아이 날씨", "v": al_c},
                {"k": "온도 차이", "v": "%+.2f" % dt}, {"k": "습도 차이", "v": "%+.2f" % dh},
                {"k": "띠", "v": "%s · %s" % (zc.get("name", "—"), zp.get("name", "—"))},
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


__all__ = ["MODULE_VERSION", "FORBIDDEN_TERMS", "build_child_weather", "build_parent_child_chemistry", "ZODIAC"]
