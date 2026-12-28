# -*- coding: utf-8 -*-
"""사주날씨 v0.5.5.8 — '2027년 신년운세'(2027 丁未) 개인화 카드 + 12띠별 운세.

- 개인화: '2027년 내 날씨' 요약 카드 한 장 + 12절기 월운(월별 흐름)에서
  좋은 달 · 주의할 달을 구분하고 무협지 톤 문단으로 풀어낸다.
- 12띠별: 2027 丁未년과 열두 띠(연지)의 합·충·삼합·참고 표지를 바탕으로
  띠마다 따로 읽는 신년운세. 기존 12지 3D 자산(webp·loop mp4)을 재활용한다.
- 비회원도 바로 열람(정적 표), 과장·공포·정확도 주장 금지.
"""
from datetime import date

from . import calendar_kr as ck
from .constants import BRANCH_ELEMENT, BRANCH_SEASON, HIDDEN_MAIN, LAYER_SCALE, STEM_ELEMENT, ten_god
from .cumulative import climate_contribution
from .daeun import daeun_at
from .flow_narrative import (
    _BRANCH_ANIMAL, _BRANCH_IMG, _BRANCH_ZODIAC, _ELEM_COLOR, _ELEM_KO,
    _season_of_branch, _pair_marks, _relations_period, _signals_text, _signals_fact, _scene_for, _sg,
    build_flow_narratives,
)
from .johu import hum_label, temp_label, temp_ko, hum_ko
from .johu_chain import direction_score, layer_connection
from .pair_timing import temp_shift_for_year
from .weather_text import ALIASES
from .constants import MONTH_CLIMATE_BASE, TEMP_KO_ATTR, HUM_KO_ATTR
from . import josa as _josa

MODULE_VERSION = "v0.5.5.8"
REFERENCE_DATE = date(2026, 12, 28)
YEAR = 2027
GANZHI = "丁未"
GAN = "丁"
ZHI = "未"

_ZODIAC_ORDER = ("rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig")
_ZODIAC_META = (
    ("rat", "子", "쥐띠", "쥐"), ("ox", "丑", "소띠", "소"), ("tiger", "寅", "호랑이띠", "호랑이"),
    ("rabbit", "卯", "토끼띠", "토끼"), ("dragon", "辰", "용띠", "용"), ("snake", "巳", "뱀띠", "뱀"),
    ("horse", "午", "말띠", "말"), ("goat", "未", "양띠", "양"), ("monkey", "申", "원숭이띠", "원숭이"),
    ("rooster", "酉", "닭띠", "닭"), ("dog", "戌", "개띠", "개"), ("pig", "亥", "돼지띠", "돼지"),
)
_ZODIAC_BRANCH = {k: b for k, b, _, _ in _ZODIAC_META}

# 2027 丁未년 — 열두 띠(연지)별 관계와 서사
_REL = {
    "午": {"kind": "육합", "label": "午와 未가 짝을 이룸(六合)", "title": "손을 맞잡고 함께 웃는 해",
          "headline": "말띠 — 2027년은 손을 맞잡고 함께 웃는 해",
          "keywords": ["인연의 손길", "함께 꽃피움", "따뜻한 동행"],
          "paragraphs": [
              "2027년 정미년, 붉은 등불(丁)이 따뜻한 흙(未) 위에 오른다. 말띠의 지지 午(말)는 이 해의 未(양)와 육합(두 글자가 짝을 이룸)으로 손을 맞잡으니, 바람이 한 방향으로 불며 사람과 일이 함께 모이는 기운이 돈다.",
              "등불 아래 사람들이 모여 앉아 차를 나누듯, 말띠에게 2027년은 곁의 사람과 마음을 맞춰 함께 웃는 해다. 혼자 달리던 말이 고삐를 늦추고 동료를 기다릴 때 더 멀리 간다.",
              "작은 약속을 지키고 고마운 말을 먼저 건네면, 손잡은 인연이 한 해 내내 든든한 등불이 되어 준다. 다만 함께하는 자리에서 내 고삐만 당기지 않도록 한 박자 쉬어 가는 지혜가 필요하다.",
          ],
          "advice": "좋은 인연이 보이면 먼저 손을 내밀고, 함께할 일정은 한 걸음 천천히 맞춰 보세요."},
    "亥": {"kind": "삼합", "label": "亥·卯·未가 모여 木 기운 완성(三合 木局)", "title": "씨앗이 나무로 자라는 해",
          "headline": "돼지띠 — 2027년은 씨앗이 나무로 자라는 해",
          "keywords": ["함께 힘 모음", "새로 자람", "넉넉한 마음"],
          "paragraphs": [
              "2027년 정미년, 따뜻한 흙(未)이 봄나무의 씨앗을 품는다. 돼지띠의 亥는 卯·未와 삼합 木局(세 글자가 모여 봄나무 기운을 이룸)을 이루어, 겨울 물이 봄나무를 적시듯 잠들어 있던 결이 함께 깨어나는 해다.",
              "강호의 여러 길이 하나의 큰 숲으로 모이듯, 돼지띠에게 2027년은 평소의 넉넉함이 실속으로 이어지는 해다. 미뤄 둔 공부나 새 프로젝트가 있으면 두려워 말고 한 걸음 내디뎌 보라.",
              "나무는 물을 나누어도 마르지 않는다. 동료에게 먼저 베풀고 함께 계획을 세우면 그 힘이 열 배로 돌아온다. 다만 씨앗은 천천히 자라니, 하루아침에 다 이루려 하지 않는 여유가 필요하다.",
          ],
          "advice": "배우고 싶었던 것 하나를 시작하고, 동료와 함께하는 자리로 힘을 모아 보세요."},
    "卯": {"kind": "삼합", "label": "亥·卯·未가 모여 木 기운 완성(三合 木局)", "title": "꽃이 만발하는 해",
          "headline": "토끼띠 — 2027년은 꽃이 만발하는 해",
          "keywords": ["재능이 피어남", "따뜻한 관계", "성장의 타이밍"],
          "paragraphs": [
              "2027년 정미년, 따뜻한 흙(未) 위에 등불(丁)이 어른거린다. 토끼띠의 卯는 亥·未와 삼합 木局(세 글자가 모여 봄나무 기운을 이룸)을 이루어, 봄 이름표가 꽃을 피우듯 숨어 있던 재능이 겉으로 드러나는 해다.",
              "토끼가 풀숲을 폴짝 뛰듯 가벼운 발걸음으로 새 기회를 찾아가라. 꽃이 피는 해에는 나눔이 향을 더하니, 동료와 함께하는 자리에서 먼저 미소 짓는 이가 복을 얻는다.",
              "다만 꽃이 많이 피면 벌나비도 많이 모인다. 지나치게 일정을 채우기보다 둘러보고 고르는 여유를 남겨야 고운 열매가 맺힌다.",
          ],
          "advice": "잘하는 것을 남 앞에서 한 번 펼쳐 보이고, 일정은 너무 빽빽하지 않게 남겨 두세요."},
    "丑": {"kind": "충", "label": "丑과 未가 맞부딪힘(沖)", "title": "판이 뒤집혀 새 길이 열리는 해",
          "headline": "소띠 — 2027년은 판이 뒤집혀 새 길이 열리는 해",
          "keywords": ["새 판", "자리 옮김", "내공 다지기"],
          "paragraphs": [
              "2027년 정미년, 따뜻한 흙(未)이 소띠의 터전 丑과 부딪히며 丑未 沖(맞부딪힘)을 이룬다. 골방의 문이 열리고 새 바람이 들이치듯, 익숙한 터전이 흔들리고 다른 자리가 눈에 들어오는 해다.",
              "소는 느리지만 한 번 정한 길을 끝까지 간다. 이 해의 부딪힘은 길을 잃으라는 뜻이 아니라, 묵은 짐을 내려 놓고 새 길을 열어 보라는 신호다.",
              "변화가 보일 때 바로 뛰어들기보다 한 달쯤 지켜보며 내공을 다져라. 단단한 중심이 있으면 바람이 불어도 집은 무너지지 않고 오히려 창을 새로 낼 수 있다.",
          ],
          "advice": "큰 결정은 하루 묻어 두고 보고, 지키고 싶은 중심 한 가지를 먼저 정해 두세요."},
    "戌": {"kind": "형", "label": "丑·戌·未가 서로 갈림(三刑 참고)", "title": "작은 매듭을 풀면 실속이 커지는 해",
          "headline": "개띠 — 2027년은 작은 매듭을 풀면 실속이 커지는 해",
          "keywords": ["매듭 정리", "실속", "차분한 정돈"],
          "paragraphs": [
              "2027년 정미년, 따뜻한 흙(未)이 개띠의 戌과 한 지붕 아래 丑戌未 三刑(세 글자가 서로 갈림, 참고) 표지로 얽힌다. 작은 실타래가 서로 얽히듯, 해 오던 일의 매듭이 하나씩 드러나는 해다.",
              "산등성이에 앉은 개가 먼 들을 지켜보듯, 이 해에는 흥분보다 차분한 눈이 빛이 난다. 미뤄 둔 서류, 말로 못다 한 이야기, 정리하지 못한 약속을 하나씩 풀면 마음의 방이 넓어진다.",
              "얽힘은 끝이 아니라 새 매듭의 시작이다. 서두르지 말고 한 가지씩 순서대로 풀면, 어느새 실속이 두둑해지는 해가 된다.",
          ],
          "advice": "작은 일부터 목록으로 적어 하나씩 매듭짓고, 감정이 올라올 때는 하루 쉬어 가세요."},
    "子": {"kind": "해", "label": "子와 未가 은근히 걸림(害 참고)", "title": "작은 오해를 말로 풀면 더 가까워지는 해",
          "headline": "쥐띠 — 2027년은 작은 오해를 말로 풀면 더 가까워지는 해",
          "keywords": ["말로 풀기", "지혜", "가까워짐"],
          "paragraphs": [
              "2027년 정미년, 따뜻한 흙(未)이 쥐띠의 子와 子未 害(은근히 걸림, 참고) 표지로 스친다. 안개가 살짝 낀 듯 작은 오해가 생길 수 있지만, 해가 뜨면 안개는 금세 걷히는 법이다.",
              "곳간을 살피는 쥐처럼 영리한 눈으로 분위기를 먼저 읽되, 짐작만으로 결론 내리지 말라. 궁금한 것은 직접 묻고, 서운한 것은 짧게 말로 풀면 오히려 더 가까워진다.",
              "작은 물길이 모여 큰 바다가 되듯, 하루 한 번의 다정한 말이 이 해의 복을 키운다.",
          ],
          "advice": "짐작하지 말고 물어보고, 고마운 말은 그날 바로 전해 보세요."},
    "未": {"kind": "same", "label": "未와 未, 같은 자리", "title": "자기 자리를 단단히 다지는 해",
          "headline": "양띠 — 2027년은 자기 자리를 단단히 다지는 해",
          "keywords": ["내공", "자기 자리", "차분한 성장"],
          "paragraphs": [
              "2027년 정미년은 양띠의 해와 같은 未 자리가 겹치는 해다. 따뜻한 흙 위에 다시 따뜻한 흙이 쌓이니, 자기 자리를 더 단단히 다지고 내실을 키우기 좋은 흐름이다.",
              "초원에서 한가롭게 풀을 뜯는 양처럼 서두르지 말고, 해 오던 일을 꾸준히 이어 가라. 화려한 변화보다 조용한 성장이 오래 남는다.",
              "다만 편안한 자리에만 머물면 발이 무거워질 수 있으니, 한 달에 한 번은 새로운 바람을 맞아 보라.",
          ],
          "advice": "꾸준히 해 온 일을 한 번 점검하고, 작은 새 시도 하나를 곁들여 보세요."},
    "寅": {"kind": "neutral", "label": "寅木(인목) — 등불을 밝히는 봄나무", "title": "등불을 밝히는 봄나무의 해",
          "headline": "호랑이띠 — 2027년은 등불을 밝히는 봄나무의 해",
          "keywords": ["용기", "시작", "불을 지핌"],
          "paragraphs": [
              "2027년 정미년, 붉은 등불(丁)이 따뜻한 흙(未) 위에 오른다. 호랑이의 寅은 봄나무의 기운으로 그 불을 지피는 장작이 되니, 새로운 시작에 용기가 솟는 해다.",
              "숲속을 가르는 호랑이처럼 앞장서고 싶은 마음이 들지만, 불은 장작이 고르게 놓여야 오래 탄다. 동료와 역할을 나누고 천천히 불을 키워라.",
              "작은 시작 하나를 오래 이어 가면, 봄나무가 숲을 이루듯 한 해의 판이 넓어진다.",
          ],
          "advice": "배우고 싶었던 것을 시작하고, 혼자보다 여럿이 하는 일에 힘을 실어 보세요."},
    "辰": {"kind": "neutral", "label": "辰土(진토) — 구름을 머금은 젖은 흙", "title": "구름을 머금은 젖은 흙의 해",
          "headline": "용띠 — 2027년은 구름을 머금은 젖은 흙의 해",
          "keywords": ["큰 그림", "기회", "유연한 흐름"],
          "paragraphs": [
              "2027년 정미년, 따뜻한 흙(未) 위에 등불이 오르니 용띠의 辰이 머금은 물기가 고운 김이 되어 피어오른다. 구름 사이를 오르는 용처럼 큰 그림을 그리기 좋은 해다.",
              "강호의 판이 넓어지고 새로운 길이 보일 때, 욕심내어 모든 길을 한꺼번에 잡으려 하지 말라. 한두 가지에 집중하면 오히려 큰 성과가 따라온다.",
              "물을 품은 흙은 씨앗을 잘 키운다. 지난해의 경험을 바탕으로 새 판을 차분히 키워 보라.",
          ],
          "advice": "큰 목표 하나를 고르고, 작은 실행을 매주 하나씩 이어 가세요."},
    "巳": {"kind": "neutral", "label": "巳火 — 불씨가 더 밝아지는 자리", "title": "불씨가 더 밝아지는 해",
          "headline": "뱀띠 — 2027년은 불씨가 더 밝아지는 해",
          "keywords": ["집중", "표현", "열정"],
          "paragraphs": [
              "2027년 정미년, 붉은 등불(丁)이 뱀띠의 巳火와 만나 불씨가 한층 밝아진다. 풀숲을 조용히 지나가는 뱀처럼, 겉은 차분해도 안쪽에서는 뜨거운 집중이 오래 이어지는 해다.",
              "하고 싶은 일이 생기면 한곳에 깊이 파고들어 결과물로 남겨 보라. 불은 한곳에 모일 때 가장 환하다.",
              "다만 불씨가 넘치면 주변이 바쁠 수 있으니, 하루 한 번은 호흡을 고르고 쉬어 가라.",
          ],
          "advice": "집중할 일 하나를 정해 시간을 정해 두고, 틈틈이 몸을 쉬게 해 주세요."},
    "申": {"kind": "neutral", "label": "申金 — 등불 아래 보석을 다듬는 자리", "title": "등불 아래 보석을 다듬는 해",
          "headline": "원숭이띠 — 2027년은 등불 아래 보석을 다듬는 해",
          "keywords": ["재치", "실력", "다듬기"],
          "paragraphs": [
              "2027년 정미년, 붉은 등불(丁)이 원숭이의 申金을 비춘다. 불이 쇠를 다루듯, 재치와 실력이 빛을 받아 곱게 다듬어지는 해다.",
              "나뭇가지 사이를 오가는 원숭이처럼 상황을 빠르게 읽는 지혜가 있다. 다만 이리저리 옮겨 다니기보다 한 가지 재주를 깊이 다듬어라.",
              "등불 아래 보석은 스스로 빛을 내지 않아도 주변이 밝아진다. 실력을 차곡차곡 쌓으면 사람들이 먼저 알아본다.",
          ],
          "advice": "잘하는 재주 하나를 골라 연습을 이어 가고, 배운 것은 동료와 나눠 보세요."},
    "酉": {"kind": "neutral", "label": "酉金 — 맑은 서리 아래 보석", "title": "맑은 서리 아래 보석이 빛나는 해",
          "headline": "닭띠 — 2027년은 맑은 서리 아래 보석이 빛나는 해",
          "keywords": ["반듯함", "꼼꼼함", "인정"],
          "paragraphs": [
              "2027년 정미년, 붉은 등불(丁)이 닭띠의 酉金을 비춘다. 서리 내린 보석이 햇살에 맑게 반짝이듯, 꼼꼼하고 반듯한 결이 사람들에게 인정받기 좋은 해다.",
              "새벽을 알리는 닭처럼 먼저 일어나 길을 열 수 있지만, 모든 일을 완벽하게 하려 하면 지칠 수 있다. 중요한 한 가지에 힘을 모아라.",
              "고운 빛은 함께 나눌 때 더 환해진다. 동료의 좋은 점을 먼저 알아봐 주면 귀한 인연이 따른다.",
          ],
          "advice": "꼼꼼함을 살려 중요한 일 하나를 끝까지 마무리하고, 칭찬 한마디를 먼저 건네세요."},
}

_REL_TITLES = {
    "寅": "등불을 밝히는 봄나무의 해", "辰": "구름을 머금은 젖은 흙의 해", "巳": "불씨가 더 밝아지는 해",
    "申": "등불 아래 보석을 다듬는 해", "酉": "맑은 서리 아래 보석이 빛나는 해",
}

_ELEM_ADV = {
    "木": "새로 시작하는 일 하나를 꾸준히 이어 가 보세요.",
    "火": "하고 싶은 일을 한곳에 모아 반짝이게 표현해 보세요.",
    "土": "해 오던 일을 차분히 정리하며 내실을 다져 보세요.",
    "金": "잘하는 재주를 곱게 다듬고 주변과 나누어 보세요.",
    "水": "흐름을 읽고 유연하게 길을 찾아가 보세요.",
}


def _month_list_2027():
    out = []
    for m in range(2, 13):
        w = ck.jieqi_month_window(YEAR, m)
        out.append(w)
    out.append(ck.jieqi_month_window(YEAR + 1, 1))
    return out


def _month_label(w, num):
    return "%d번째 달 · %s(%s)" % (num, w.get("jieqi_name") or "", w.get("branch") or "")


def _month_climate_gain_2027():
    """2027 12개 절기 월의 조후 방향(해소 + / 심화 −) 점수 — 띠 공통.

    합·충·형·해는 쓰지 않는다(F-04). 그 달의 계절 기준선(월지)과 월운 간지의 온도·습도 변화를 비교해
    더운 달에 서늘한 기운이 오면 해소(+), 더운 달에 뜨거운 기운이 오면 심화(−)로 본다.
    """
    wins = _month_list_2027()
    gz_y = ck.seun_ganzhi(YEAR)
    out = []
    for i, w in enumerate(wins):
        br = w.get("branch") or ""
        mgz = ck.wolun_ganzhi(gz_y[0], br)
        c = climate_contribution(mgz, LAYER_SCALE["월운"])
        base = MONTH_CLIMATE_BASE.get(br, {"temp": 0.0, "hum": 0.0})
        bt, bh = float(base["temp"]), float(base["hum"])
        # 기준선이 뜨거운 쪽(+)이면 서늘한 변화·촉촉한(열을 덜어 주는) 변화를 해소로, 건조한 쪽(+)이면 촉촉한 변화를 해소로 본다.
        gain_t = -c["temp_delta"] * (1.0 if bt >= 0.8 else (-1.0 if bt <= -0.8 else 0.0))
        gain_h = c["hum_delta"] * (1.0 if bh >= 0.5 else (-1.0 if bh <= -0.5 else 0.0))
        gain = round(gain_t + gain_h, 2)
        out.append({"num": i + 1, "branch": br, "ganzhi": mgz, "gain": gain,
                    "temp_delta": c["temp_delta"], "hum_delta": c["hum_delta"]})
    return out


def _monthly_for_zodiac(branch):
    """12띠별 좋은 달/주의할 달 — 합·충·형·해가 아니라 그 달의 조후 방향(해소/심화)으로 정한다."""
    wins = _month_list_2027()
    gains = {g["num"]: g["gain"] for g in _month_climate_gain_2027()}
    rows = []
    for i, w in enumerate(wins):
        br = w.get("branch") or ""
        rows.append({"num": i + 1, "label": "%s(%s)" % (w.get("jieqi_name") or "", br), "gain": gains.get(i + 1, 0.0)})
    good_rank = sorted(rows, key=lambda r: (-r["gain"], r["num"]))[:3]
    bad_rank = sorted(rows, key=lambda r: (r["gain"], r["num"]))[:3]
    good_nums = [r["num"] for r in good_rank]
    caution_nums = [r["num"] for r in bad_rank if r["num"] not in good_nums][:3]
    good = [r["label"] for r in sorted(good_rank, key=lambda r: r["num"])]
    caution = [r["label"] for r in rows if r["num"] in caution_nums]
    return good, caution


def _zodiac_paragraphs(key, branch, name, animal):
    rel = _REL.get(branch)
    be = BRANCH_ELEMENT.get(branch, "土")
    el_ko = _ELEM_KO.get(be, "")
    rel_box = rel if isinstance(rel, dict) and rel.get("paragraphs") else None
    if rel_box:
        title = rel_box["title"]
        paragraphs = list(rel_box["paragraphs"])
        keywords = list(rel_box.get("keywords") or [])
        advice = rel_box.get("advice") or _ELEM_ADV.get(be, "")
        relation_label = rel_box.get("label") or ""
    else:
        title = _REL_TITLES.get(branch, "등불 아래 자기 자리를 다지는 해")
        paragraphs = [
            "2027년 정미년, 붉은 등불(丁)이 따뜻한 흙(未) 위에 오른다. %s의 %s 기운이 그 등불을 받아 자기 색을 한 겹 더 입히는 해다." % (name, el_ko),
            "%s처럼 제 자리에서 제 몫을 다하는 결이빛을 발한다. 큰 변화를 서두르기보다 해 오던 일을 차분히 이어 가라." % animal,
            "등불은 바람이 불어도 심지가 고르면 꺼지지 않는다. 작은 습관 하나를 매일 지키면 한 해가 끝날 때 든든한 결실이 된다.",
        ]
        keywords = ["등불 아래 성장", "%s의 결" % el_ko, "꾸준함"]
        advice = _ELEM_ADV.get(be, "작은 습관 하나를 이어 가 보세요.")
        relation_label = "丁未년과 열두 띠의 기본 흐름"
    good, caution = _monthly_for_zodiac(branch)
    return {
        "key": key, "branch": branch, "name": name, "animal": animal,
        "img": "assets/zodiac/%s.webp" % key, "loop": "assets/zodiac/loop/%s.mp4" % key,
        "year": YEAR, "year_ganzhi": GANZHI, "relation": relation_label,
        "headline": "%s — 2027년은 %s" % (name, title), "title": title, "keywords": keywords,
        "paragraphs": paragraphs, "advice": advice,
        "good_months": good, "caution_months": caution,
        "color": _ELEM_COLOR.get(be, ("초록", "#2f9e44"))[0], "color_hex": _ELEM_COLOR.get(be, ("초록", "#2f9e44"))[1],
    }


def build_zodiac_2027_all() -> dict:
    items = [_zodiac_paragraphs(k, b, n, a) for k, b, n, a in _ZODIAC_META]
    return {
        "module_version": MODULE_VERSION, "year": YEAR, "ganzhi": GANZHI,
        "title": "2027년 신년운세 · 띠별 운세",
        "subtitle": "2027 丁未년 — 붉은 등불이 따뜻한 흙 위에 오르는 해",
        "note": "띠(태어난 해) 기준의 참고용 신년운세예요. 점수나 좋고 나쁨을 단정하지 않아요.",
        "zodiac": items,
    }


def _fallback_summary():
    return {
        "module_version": MODULE_VERSION, "status": "fallback", "year": YEAR, "ganzhi": GANZHI,
        "title": "2027년 내 날씨", "headline": "2027 丁未 — 붉은 등불이 따뜻한 흙 위에 오르는 해",
        "one_line": "2027년의 흐름을 읽을 계산값이 부족해요. 생년월일을 다시 확인해 주세요.",
        "paragraphs": [], "good_months": [], "caution_months": [], "monthly": [],
        "keywords": ["2027 신년운세"], "scene": {"season": "summer", "wx": "sun", "label": "2027 丁未"},
    }


def build_newyear_2027(receipt: dict, flow: dict = None) -> dict:
    try:
        return _build(receipt, flow)
    except Exception:  # noqa: BLE001
        return _fallback_summary()


def _build(receipt: dict, flow: dict = None) -> dict:
    if not isinstance(receipt, dict) or not isinstance(receipt.get("pillars"), dict) or not receipt["pillars"].get("day"):
        return _fallback_summary()
    flow = flow if isinstance(flow, dict) and flow.get("status") == "ok" else build_flow_narratives(receipt)
    seun_items = flow.get("seun") or []
    wolun_items = flow.get("wolun") or []
    seun_2027 = next((x for x in seun_items if x.get("year") == YEAR), None)
    if not seun_2027:
        return _fallback_summary()
    pil = receipt.get("pillars") or {}
    dm = (pil.get("day") or {}).get("stem") or "甲"
    natal = [(p, pil.get(p)) for p in ("year", "month", "day", "hour") if isinstance(pil.get(p), dict)]
    nc = (receipt.get("johu") or {}).get("natal_climate") or {}
    johu_lookup = (receipt.get("johu") or {}).get("lookup") or {}
    nt, nh = float(nc.get("temp_score") or 0.0), float(nc.get("hum_score") or 0.0)
    d0 = abs(nt) + abs(nh)
    ta = receipt.get("three_axes") or {}
    # v0.5.5.8-core(F-03): 조후 목표 오행은 three_axes.johu.effective_target_elements 한 곳만 읽는다.
    need = set(((ta.get("johu") or {}).get("effective_target_elements") or (ta.get("johu") or {}).get("need_elements") or []))
    gz_y = ck.seun_ganzhi(YEAR)
    res = daeun_at(receipt.get("daeun") or {}, date(YEAR, 7, 1))
    dgz = res["pillar"]["ganzhi"] if res.get("pillar") else None
    t_shift = temp_shift_for_year(dgz, gz_y)
    h_shift = round(climate_contribution(gz_y, LAYER_SCALE["세운"])["hum_delta"]
                    + (climate_contribution(dgz, LAYER_SCALE["대운"])["hum_delta"] if dgz else 0.0), 2)
    base_t, base_h = nt + t_shift, nh + h_shift
    wins = _month_list_2027()
    rows = []
    for i, w in enumerate(wins):
        mgz = ck.wolun_ganzhi(gz_y[0], w["branch"])
        c = climate_contribution(mgz, LAYER_SCALE["월운"])
        ct, ch = base_t + float(c.get("temp_delta") or 0.0), base_h + float(c.get("hum_delta") or 0.0)
        improve = round(d0 - (abs(ct) + abs(ch)), 2)
        # F-04: 합·충·형·해 가중 제거 — 조후 방향(해소 +/심화 −)과 필요 글자 공급(투간·통근 반영)이 주인공
        if isinstance(pil, dict) and pil.get("day"):
            lc = layer_connection(mgz, LAYER_SCALE["월운"], pil, johu_lookup, nc)
            gap_fill = float(lc.get("gap_fill") or 0.0)
            direction = lc.get("direction") or {"benefit": 0.0, "direction": "중립", "label": "중립"}
        else:
            gap_fill = 0.0
            direction = direction_score(nc, c)
        benefit = float(direction.get("benefit") or 0.0)
        month_contrib = round(float(c.get("temp_delta") or 0.0) + float(c.get("hum_delta") or 0.0), 2)
        score = round(2.0 * benefit + 1.5 * gap_fill + 0.5 * month_contrib, 2)
        sigs = _relations_period(mgz, natal)  # 참고 표지로만 남긴다(점수 미반영)
        story_item = next((x for x in wolun_items if x.get("num") == i + 1), None)
        start_kst, end_kst = ck.jie_window_kst(w)
        rows.append({
            "num": i + 1, "jieqi": w.get("jieqi_name") or "", "month_branch": w.get("branch") or "",
            "ganzhi": mgz, "month_label": _month_label(w, i + 1),
            "period": "%s ~ %s" % (start_kst.strftime("%Y-%m-%d %H:%M"), end_kst.strftime("%Y-%m-%d %H:%M")),
            "score": score, "signals": _signals_fact(sigs),
            "signal_text": _signals_text(sigs) or "타고난 여덟 글자와 직접 걸린 맞물림·부딪힘(합충) 없음",
            "direction": direction.get("direction"), "direction_label": direction.get("label"),
            "benefit": benefit, "gap_fill": gap_fill, "improve": improve,
            "need_hit": sorted({el for el in (STEM_ELEMENT.get(mgz[0]), BRANCH_ELEMENT.get(mgz[1])) if el in need}),
            "need_supply": gap_fill,
            "temp_delta": c.get("temp_delta"), "hum_delta": c.get("hum_delta"),
            "temp_label": temp_ko(temp_label(ct)), "hum_label": hum_ko(hum_label(ch)),
            "story": story_item.get("story") if story_item else "",
            "paragraphs": story_item.get("paragraphs") if story_item else [],
            "scene": story_item.get("scene") if story_item else None,
        })
    # 좋은 달 / 주의할 달 — 점수 상위 3개, 하위 3개 (나머지는 잔잔한 달)
    ranked = sorted(rows, key=lambda r: (-r["score"], r["num"]))
    good_nums = {r["num"] for r in ranked[:3]}
    bad_ranked = sorted(rows, key=lambda r: (r["score"], r["num"]))
    caution_nums = {r["num"] for r in bad_ranked[:3]}
    both = good_nums & caution_nums
    if both:
        for n in list(both):
            r = next(x for x in rows if x["num"] == n)
            if r["score"] >= 0:
                caution_nums.discard(n)
            else:
                good_nums.discard(n)
    for r in rows:
        if r["num"] in good_nums:
            r["tone"], r["tone_label"] = "good", "좋은 달"
            _dir_txt = r.get("direction_label") or "해소 방향"
            r["reason"] = ("온도·습도 균형이 한 걸음 나아지는 달이에요 — %s. 필요한 기운이 들어와 새 일을 꺼내기 좋은 달이에요. "
                           "맞물림·부딪힘 표지는 참고로만 곁들여 읽어요." % _dir_txt)
        elif r["num"] in caution_nums:
            r["tone"], r["tone_label"] = "caution", "주의할 달"
            _dir_txt = r.get("direction_label") or "심화 방향"
            r["reason"] = ("한 박자 천천히 가면 좋은 달이에요 — %s. 큰 결정은 하루 묻어 두고, 일정에 여유를 남겨 보세요." % _dir_txt)
        else:
            r["tone"], r["tone_label"] = "calm", "잔잔한 달"
            r["reason"] = "잔잔한 흐름이 이어지는 달이에요. 해 오던 일을 꾸준히 이어 가기 좋아요."
    good_months = [{"num": r["num"], "jieqi": r["jieqi"], "month_branch": r["month_branch"], "label": r["month_label"]}
                   for r in rows if r["tone"] == "good"]
    caution_months = [{"num": r["num"], "jieqi": r["jieqi"], "month_branch": r["month_branch"], "label": r["month_label"]}
                      for r in rows if r["tone"] == "caution"]
    paragraphs = list(seun_2027.get("paragraphs") or [])
    # 요약 카드 한 장 — 첫 문단을 더해 한눈에 읽히게
    headline = "2027 丁未 — 붉은 등불이 따뜻한 흙 위에 오르는 해"
    _clim = (receipt.get("johu") or {}).get("natal_climate") or {}
    _t = TEMP_KO_ATTR.get(_clim.get("temp_label"), "고른")
    _h = HUM_KO_ATTR.get(_clim.get("hum_label"), "고른")
    one_line = "타고난 온도는 %s 쪽, 습도는 %s 쪽. 그 결 위에 2027년의 바람이 불어옵니다." % (_t, _h)
    return _josa.fix_obj({
        "module_version": MODULE_VERSION, "status": "ok", "year": YEAR, "ganzhi": GANZHI,
        "title": "2027년 내 날씨", "headline": headline, "one_line": one_line,
        "keywords": ["2027 신년운세", "토정비결", "띠별 운세"],
        "paragraphs": paragraphs,
        "good_months": good_months, "caution_months": caution_months, "monthly": rows,
        "scene": seun_2027.get("scene") or {"season": "summer", "wx": "sun", "label": "2027 丁未"},
        "caution": "참고용 전통 해석이에요. 한 해의 흐름을 단정하거나 미래를 예언하지 않아요.",
    })


__all__ = ["MODULE_VERSION", "YEAR", "GANZHI", "build_newyear_2027", "build_zodiac_2027_all"]
