# -*- coding: utf-8 -*-
"""사주날씨 v0.5.5 — 현대방 8대 풀이 카드(깊이 보강) + 매거진 본문·부적 카드·캐릭터 대화 생성기.

원칙
- 고정 코드 · LLM 없음 · 같은 입력 → 항상 같은 문장.
- 현대방 본문: 한자 0개 · 명리 용어 0개(weather_text.FORBIDDEN_TERMS) · 단정 표현 0개.
- 모든 문장은 엔진 영수증의 실제 계산값(일간·일지·조후 온도/습도·지장간·십신 분포·
  통근·대운 구간·2027 정미년 세운·절기 월운)에서만 파생한다.
- 8대 카드: identity · personality · work_money · love · health · decade · year2027 · actions
"""
import math
from datetime import date

from . import calendar_kr as ck
from .climate_alias import classify
from .constants import BRANCHES, LAYER_SCALE, STEM_ELEMENT, STEMS
from .cumulative import climate_contribution
from .daeun import daeun_at
from .pair_timing import temp_shift_for_year
from .weather_text import ALIASES, ALIAS_ORDER, LIFE_CARD_ORDER

MODULE_VERSION = "v0.5.5.1"
REFERENCE_DATE = date(2026, 12, 26)
TARGET_YEAR = 2027

CARD_ORDER = ("identity", "personality", "work_money", "love", "health", "decade", "year2027", "actions")
CARD_TITLES = {
    "identity": "핵심 정체성",
    "personality": "성격 · 대인관계",
    "work_money": "일 · 돈 · 재물 스타일",
    "love": "연애 · 결혼 스타일",
    "health": "건강 · 컨디션 리듬",
    "decade": "10년마다 바뀌는 날씨 풍경",
    "year2027": "2027 정미년 흐름",
    "actions": "지금 당장 해볼 실천 3가지",
}

# 12지 띠 — BRANCHES 순서(子丑寅卯辰巳午未申酉戌亥)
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

SEASON_META = {
    "spring": {"name": "봄", "img": "assets/seasons/spring.webp"},
    "summer": {"name": "여름", "img": "assets/seasons/summer.webp"},
    "autumn": {"name": "가을", "img": "assets/seasons/autumn.webp"},
    "winter": {"name": "겨울", "img": "assets/seasons/winter.webp"},
}

# ---------------------------------------------------------------- 일간(10) — 현대 이미지
_DM = {
    "甲": {"person": "곧게 뻗은 큰 나무", "keyword": "곧은 추진력",
           "gift": "새로운 길을 열고 앞으로 밀고 나가는 힘이 있어요",
           "surface": "앞장서서 방향을 잡는 쪽이 앞서요"},
    "乙": {"person": "유연하게 감기는 덩굴", "keyword": "끈질긴 적응력",
           "gift": "주변을 타고 올라가듯 유연하게 길을 찾아요",
           "surface": "부드럽게 맞추다가도 끝까지 놓지 않아요"},
    "丙": {"person": "환하게 비추는 해", "keyword": "밝은 존재감",
           "gift": "드러나게 표현하고 사람들 앞에서 활기를 얻어요",
           "surface": "밝게 웃고 앞에 서는 쪽이 앞서요"},
    "丁": {"person": "한곳을 비추는 등불", "keyword": "깊은 집중",
           "gift": "겉은 차분해도 속의 열이 오래 남아요",
           "surface": "조용히 자기 자리에서 꾸준히 빛을 내요"},
    "戊": {"person": "묵직한 큰 산", "keyword": "든든한 중심",
           "gift": "중심을 잡고 사람을 넓게 감싸요",
           "surface": "쉽게 흔들리지 않는 든든함이 있어요"},
    "己": {"person": "다듬고 가꾸는 밭", "keyword": "꼼꼼한 살뜰함",
           "gift": "현실을 챙기고 주변을 세심하게 돌봐요",
           "surface": "하나하나 챙기고 다듬는 쪽이 앞서요"},
    "庚": {"person": "벼려지는 단단한 쇠", "keyword": "단호한 결단",
           "gift": "옳고 그름을 분명히 하고 바로잡으려 해요",
           "surface": "결정이 빠르고 말이 단호해요"},
    "辛": {"person": "맑고 섬세한 보석", "keyword": "섬세한 감각",
           "gift": "마무리를 다듬고 작은 차이를 잘 알아채요",
           "surface": "눈이 밝고 완성도를 따지는 쪽이 앞서요"},
    "壬": {"person": "넓게 흐르는 큰 강", "keyword": "큰 그림",
           "gift": "크게 보고 유연하게 움직여요",
           "surface": "시야가 넓고 흐름을 읽는 쪽이 앞서요"},
    "癸": {"person": "조용히 스며드는 이슬비", "keyword": "섬세한 관찰",
           "gift": "섬세하게 관찰하고 조용히 파고들어요",
           "surface": "눈치가 빠르고 작은 변화를 먼저 알아채요"},
}

_TEMP_DESC = {"hot": "한여름처럼 뜨거운", "mid": "환절기처럼 고른", "cold": "한겨울처럼 차가운"}
_HUM_DESC = {"dry": "건조한", "balanced": "균형 잡힌", "wet": "촉촉한"}
_TEMP_LEVEL_KO = {"hot": "한여름 쪽", "mid": "환절기 근처", "cold": "한겨울 쪽"}
_HUM_LEVEL_KO = {"dry": "건조 쪽", "balanced": "균형 근처", "wet": "습한 쪽"}
_ELEMENT_KO = {"木": "나무", "火": "불", "土": "흙", "金": "쇠", "水": "물"}

# ---------------------------------------------------------------- 십성 → 현대 말(용어 금지)
_TG = {
    "비견": {"short": "나와 같은 동료 기운", "inside_word": "대등하게 서려는 마음", "inside": "내 뜻을 굽히지 않고 대등하게 서려는 마음"},
    "겁재": {"short": "함께 겨루는 경쟁 기운", "inside_word": "함께 겨루려는 마음", "inside": "물러서기보다 함께 겨루며 힘을 내려는 마음"},
    "식신": {"short": "천천히 꾸준히 표현하는 기운", "inside_word": "꾸준히 만들어 내려는 마음", "inside": "좋아하는 것을 오래 꾸준히 만들어 내려는 마음"},
    "상관": {"short": "재치 있게 톡 튀는 표현 기운", "inside_word": "재치 있게 표현하려는 마음", "inside": "보고 듣는 대로 재치 있게 쏟아 내려는 마음"},
    "정재": {"short": "차곡차곡 챙기는 현실 기운", "inside_word": "차곡차곡 챙기려는 마음", "inside": "꾸준히 모으고 안정적으로 챙기려는 마음"},
    "편재": {"short": "기회를 크게 굴리는 기운", "inside_word": "기회를 굴리려는 마음", "inside": "기회가 보이면 크게 움직여 결과를 챙기려는 마음"},
    "정관": {"short": "약속과 기준을 지키는 기운", "inside_word": "약속을 지키려는 마음", "inside": "질서와 약속을 지키며 신뢰를 쌓으려는 마음"},
    "편관": {"short": "강하게 밀어붙여 해내는 기운", "inside_word": "정면으로 밀고 나가려는 마음", "inside": "어려운 판을 정면으로 밀고 나가려는 마음"},
    "정인": {"short": "배우고 받아 주는 기운", "inside_word": "사람을 품으려는 마음", "inside": "이해하고 받아들이며 사람을 품으려는 마음"},
    "편인": {"short": "남다르게 파고드는 기운", "inside_word": "혼자 깊이 파고들려는 마음", "inside": "남들이 안 보는 각도에서 혼자 깊이 파고들려는 마음"},
}

# ---------------------------------------------------------------- 십성 그룹 5종
_GROUP = {
    "관성": {
        "type": "책임·기준형",
        "social": "주변에서는 맡은 일을 끝까지 책임지는 사람으로 보여요. 기준이 분명해 믿음이 가지만, 그만큼 부담을 혼자 짊어지기 쉬워요.",
        "work": "규칙과 절차가 분명한 자리에서 신뢰를 쌓고 사람을 이끄는 역할이 잘 맞아요",
        "action": ("기준 한 줄 적기", "오늘 꼭 지킬 기준 하나를 종이에 적어 두면 책임감이 부담으로 바뀌지 않아요"),
        "balance": "기준을 세우는 쪽은 강하지만 내 뜻을 내세우는 쪽은 약해, 쉬어 가는 날을 꼭 챙겨요",
    },
    "재성": {
        "type": "성과·관리형",
        "social": "주변에서는 눈에 보이는 결과로 말하는 사람으로 보여요. 챙길 것을 잘 챙기지만, 쓸 곳과 사람까지 계산하게 될 때가 있어요.",
        "work": "목표와 성과가 눈에 보이는 자리에서 빛나고, 자원을 관리하고 굴리는 역할이 잘 맞아요",
        "action": ("큰 지출은 하루 묻어 두기", "오늘 쓰고 싶은 큰 지출이 있으면 결제 전에 하루만 미뤄 두고 다시 보세요"),
        "balance": "결과를 챙기는 쪽은 강하지만 나를 돌보는 쪽은 뒤로 밀려, 쉬는 시간도 일정처럼 적어 두세요",
    },
    "식상": {
        "type": "표현·창작형",
        "social": "주변에서는 말과 재치로 분위기를 살리는 사람으로 보여요. 표현이 시원하지만, 말이 앞서 상대가 놀랄 때가 있어요.",
        "work": "내 생각과 감각을 말·글·결과물로 꺼내는 자리에서 힘이 나고, 가르치고 전하는 역할도 잘 맞아요",
        "action": ("생각 한 줄 꺼내 적기", "머릿속 생각 하나를 오늘 꼭 한 줄로 적어 말이나 글로 꺼내 보세요"),
        "balance": "표현하는 쪽은 강하지만 결과를 끝까지 챙기는 쪽이 약해, 마무리 한 칸을 정해 두세요",
    },
    "비겁": {
        "type": "주관·동료형",
        "social": "주변에서는 자기 색이 분명한 사람으로 보여요. 동료에게 의리가 있지만, 내 뜻을 굽히기 싫어 부딪힐 때가 있어요.",
        "work": "내 뜻을 세우고 함께 움직이는 자리에서 힘이 나고, 동료와 판을 키우는 역할이 잘 맞아요",
        "action": ("혼자 결정할 것 하나 정하기", "오늘은 남의 의견을 묻기 전에 내가 원하는 답을 먼저 한 줄 적어 보세요"),
        "balance": "내 뜻을 세우는 쪽은 강하지만 상대를 챙기는 쪽은 약해, 상대 말을 끝까지 들어 보세요",
    },
    "인성": {
        "type": "배움·정리형",
        "social": "주변에서는 생각이 깊고 차분한 사람으로 보여요. 잘 이해하고 품어 주지만, 속으로 오래 접어 두다 지칠 때가 있어요.",
        "work": "배우고 정리해 남에게 전하는 자리에서 힘이 나고, 기획·연구·상담 쪽이 잘 맞아요",
        "action": ("배운 것 하나 써 보기", "오늘 알게 된 것 하나를 바로 한 번 써 보거나 누군가에게 설명해 보세요"),
        "balance": "이해하고 받아들이는 쪽은 강하지만 표현하는 쪽은 약해, 고마운 말을 한 번 더 꺼내요",
    },
}

_STRENGTH_SENTENCE = {
    "신강": "스스로 에너지가 넉넉해 내 판단으로 밀고 나가는 편이에요.",
    "태강": "스스로 에너지가 넘쳐서 내 판단으로 밀고 나가는 편이에요.",
    "신약": "혼자 밀어붙이기보다 주변의 기운과 사람에게서 힘을 채워야 기운이 살아나요.",
    "태약": "주변의 기운과 사람에게서 힘을 채워야 기운이 살아나요.",
    "중화": "한쪽으로 기울지 않아 상황에 맞춰 균형을 잡아요.",
}
_STRENGTH_WORK = {
    "신강": "혼자 결정하고 밀고 가는 자리가 잘 맞아요.",
    "태강": "앞장서서 판을 끌고 가는 자리가 잘 맞아요.",
    "신약": "좋은 팀과 기댈 시스템 안에서 힘을 발휘해요.",
    "태약": "좋은 팀과 기댈 시스템 안에서 힘을 발휘해요.",
    "중화": "역할이 분명한 팀에서 균형을 잡아요.",
}

# ---------------------------------------------------------------- 연애(일지 본기 십성 → 배우자 자리)
_LOVE = {
    "정재": {"style": "현실 챙김형", "dating": "마음이 가면 현실적으로 챙겨 주며 천천히 가까워져요",
             "marriage": "살림과 약속을 꼼꼼히 챙기는 편안한 동반자가 돼요"},
    "편재": {"style": "기대감 큰 챙김형", "dating": "분위기와 기대감을 살려 시원하게 다가가요",
             "marriage": "함께 판을 키우고 돈벌이에도 감각을 보태는 동반자가 돼요"},
    "정관": {"style": "약속·책임형", "dating": "예의와 약속을 지키는 쪽으로 관계를 이어 가요",
             "marriage": "가정의 질서와 책임을 다하는 든든한 동반자가 돼요"},
    "편관": {"style": "끌어 주는 리더형", "dating": "주도적으로 이끌고 상대를 지켜 주려 해요",
             "marriage": "어려운 순간에 앞에 서서 판을 정리하는 동반자가 돼요"},
    "식신": {"style": "다정한 돌봄형", "dating": "편안하게 챙기고 꾸준하게 마음을 보여 줘요",
             "marriage": "집안 분위기를 부드럽게 만드는 다정한 동반자가 돼요"},
    "상관": {"style": "표현 넘치는 연인형", "dating": "호감을 재치 있게 표현하고 관계에 즐거움을 더해요",
             "marriage": "말과 센스로 살림에 활기를 불어넣는 동반자가 돼요"},
    "비견": {"style": "친구 같은 동반자형", "dating": "대등한 친구처럼 편하게 가까워져요",
             "marriage": "역할을 나누고 함께 결정하는 동료 같은 동반자가 돼요"},
    "겁재": {"style": "함께 부딪히는 동료형", "dating": "솔직하게 부딪히며 정을 쌓는 편이에요",
             "marriage": "힘든 일도 함께 맞서는 끈끈한 동반자가 돼요"},
    "정인": {"style": "품어 주는 이해형", "dating": "이해하고 받아 주며 안정감을 주는 쪽이에요",
             "marriage": "상대를 먼저 이해하고 감싸는 따뜻한 동반자가 돼요"},
    "편인": {"style": "특별한 감각형", "dating": "남들과 다른 감각으로 끌림을 느껴 천천히 다가가요",
             "marriage": "혼자만의 시간을 존중하면서 색다른 눈으로 살림을 채우는 동반자가 돼요"},
}

_TEMPO = {
    "hot": {"label": "빠른 불꽃형",
            "text": "호감이 오르면 바로 표현하는 편이라 시작이 빠르지만, 식는 것도 빨라요. 한 박자 쉬어 가면 오래가요."},
    "cold": {"label": "천천히 데우는 형",
             "text": "마음을 열기까지 시간이 걸리지만, 한번 열면 오래 곁에 둬요. 첫인상이 차가워 보이지 않게 한마디만 더 건네요."},
    "mid": {"label": "고른 온기형",
            "text": "고르게 온기를 유지해 편안한 사이를 만들어요. 큰 기복 없이 오래 이어 가는 쪽이에요."},
}
_EXPR = {
    "wet": "마음이 차오르면 표현도 촉촉해져 상대가 금세 알아채요.",
    "dry": "말보다 행동으로 챙기는 편이라, 가끔은 말로도 한 번 더 표현해 주세요.",
    "balanced": "표현과 챙김이 고르게 오가 편안한 거리감을 만들어요.",
}

# ---------------------------------------------------------------- 건강
_CARE_PAIR = {
    ("hot", "dry"): {"title": "열이 오르고 건조해지기 쉬워요",
                     "text": "수분이 부족하면 기운이 뚝 떨어져요. 물 한 잔과 서늘한 그늘 5분이 가장 좋은 회복이에요.",
                     "action": ("물 한 잔과 그늘 5분", "한 시간마다 물 한 잔을 마시고, 가장 덥다는 시간엔 서늘한 곳에서 5분 쉬어 보세요")},
    ("hot", "wet"): {"title": "더위와 눅눅함이 겹쳐 무거워지기 쉬워요",
                     "text": "더우면서 습하면 몸이 천천히 돌아가요. 환기를 자주 하고 미지근한 물을 챙겨 주세요.",
                     "action": ("환기와 미지근한 물", "하루 두 번 5분 환기하고, 차가운 음료보다 미지근한 물을 자주 마셔 보세요")},
    ("hot", "balanced"): {"title": "열이 잘 올라 체온 조절이 숙제예요",
                       "text": "기운이 뜨거운 쪽이라 한낮에 무리하면 저녁에 지쳐요. 강한 볕과 늦은 밤을 피해 주세요.",
                       "action": ("한낮 볕 피하고 밤잠 채우기", "가장 더운 시간엔 실내에 머물고, 잠들 시간을 저녁 11시 전으로 정해 보세요")},
    ("mid", "dry"): {"title": "환절기에 목과 피부가 건조해지기 쉬워요",
                     "text": "계절이 바뀔 때 몸이 마르기 쉬워요. 물과 보습을 자주 챙기고 가볍게 몸을 풀어 주세요.",
                     "action": ("물과 보습 자주 챙기기", "물을 한 시간에 한 번씩 마시고, 세안 뒤 보습을 바로 발라 보세요")},
    ("mid", "balanced"): {"title": "계절 변화에 무난하게 적응하는 편이에요",
                        "text": "큰 기복 없이 지내지만, 앉아 있는 시간이 길어지면 몸이 굳어요. 중간에 일어나 풀어 주세요.",
                        "action": ("한 시간에 한 번 일어나기", "알람을 맞춰 한 시간에 한 번 자리에서 일어나 1분 스트레칭해 보세요")},
    ("mid", "wet"): {"title": "환절기 습기에 몸이 무거워지기 쉬워요",
                     "text": "눅눅한 날이 이어지면 기운이 처져요. 환기와 가벼운 산책으로 몸을 돌려 주세요.",
                     "action": ("환기와 저녁 산책", "비가 그친 저녁 15분 산책하고 돌아와 창문을 활짝 열어 보세요")},
    ("cold", "dry"): {"title": "찬 기운에 몸이 굳고 마르기 쉬워요",
                      "text": "차고 건조한 기운에 목과 어깨가 뻣뻣해져요. 따뜻한 물과 스트레칭으로 몸을 녹여 주세요.",
                      "action": ("따뜻한 물과 목 스트레칭", "아침 저녁으로 따뜻한 물 한 잔을 마시고 고개를 천천히 돌려 목을 풀어 주세요")},
    ("cold", "balanced"): {"title": "찬 기운에 손발이 차가워지기 쉬워요",
                           "text": "몸이 잘 데워지지 않는 편이에요. 몸을 따뜻하게 하고 잠을 채워 기운을 보충해 주세요.",
                           "action": ("몸 따뜻하게·잠 채우기", "양말과 따뜻한 차를 챙기고, 잠들 시간을 정해 7시간 이상 자 보세요")},
    ("cold", "wet"): {"title": "차고 습한 기운에 기운이 가라앉기 쉬워요",
                      "text": "차고 눅눅하면 몸이 잘 안 움직여요. 온기와 환기, 따뜻한 국물과 가벼운 움직임이 잘 맞아요.",
                      "action": ("온기·환기·따뜻한 한 끼", "아침에 창문을 5분 열고 따뜻한 국물 한 그릇과 실내 걷기 10분을 해 보세요")},
}

_EL_CARE = {
    "木": "눈·목·옆구리 스트레칭",
    "火": "수면과 가슴 두근거림",
    "土": "식사 시간과 소화 리듬",
    "金": "호흡과 피부 보습",
    "水": "수분과 허리·하체를 따뜻하게",
}
_BORN_SEASON = {"春": "봄", "夏": "여름", "秋": "가을", "冬": "겨울"}

_RHYTHM = {
    "sun": "낮에 기운이 오르고 밤에 내려가요 — 중요한 일은 오전에, 회복은 밤에 두는 리듬이 잘 맞아요.",
    "rain": "몰아쳤다가 쉬는 파도형이에요 — 힘을 다 쓴 다음 날은 일정을 비워 두면 금세 돌아와요.",
    "cliff": "머리가 맑은 오전에 집중이 몰려요 — 오후엔 눈과 어깨를 풀어 주는 시간이 필요해요.",
    "snow": "한번 켜지면 오래 버티는 저속 연비형이에요 — 대신 굳기 전에 자주 움직여 주세요.",
    "fog": "기복이 크지 않은 잔잔형이에요 — 환기가 잘 되는 밝은 공간에서 컨디션이 올라가요.",
    "frost": "밤에 정신이 맑아지는 야행형이에요 — 잠들기 한 시간 전엔 화면을 끄고 방을 어둡게 해요.",
    "dust": "시작할 때 기운이 솟았다가 금세 흩어져요 — 중간에 쉬어 가며 마무리까지 챙겨요.",
    "sprout": "물과 기운이 잘 맞을 때 컨디션이 좋아요 — 습한 날과 건조한 날 모두 수분과 식사를 챙겨요.",
    "breeze": "회복이 빨라 무리해도 금세 돌아와요 — 그래도 자고 일어나는 시간은 일정하게 지켜요.",
}

# ---------------------------------------------------------------- 2027 정미년
_HALF_ADVICE = {
    "warm": "기운이 오르는 때라 중요한 결정은 하루 묻어 두고, 한 달에 한 번은 일정을 비워 두세요.",
    "cool": "기운이 내려가는 때라 작은 루틴과 충분한 잠으로 체력을 미리 채워 두세요.",
    "calm": "잔잔한 때라 지금의 좋은 습관을 그대로 이어 가면 돼요.",
    "mixed": "오르내림이 섞여 있어 일정에 여유를 두고, 새 일은 하나씩만 벌여 보세요.",
}
_YEAR_DIR = {
    "warm": "타고난 결보다 따뜻함이 더해지는 해",
    "cool": "타고난 결보다 서늘함이 더해지는 해",
    "calm": "타고난 결과 비슷한 잔잔한 해",
}
_YEAR_ACTION = {
    "warm": ("2027엔 한 박자 쉬어 가기", "기운이 뜨거워지는 해라 큰 결정은 하루 묻어 두고, 한 달에 한 번 쉬는 주말을 미리 비워 두세요"),
    "cool": ("2027엔 온기 채우기", "기운이 서늘해지는 해라 아침 햇볕과 따뜻한 식사로 하루를 열어 보세요"),
    "calm": ("2027엔 리듬 지키기", "잔잔한 해라 지금 잘하고 있는 하루 리듬을 그대로 유지해 보세요"),
}
_STRENGTH_WORD = {"신강": "스스로 밀고 가는", "태강": "힘 넘치게 밀고 가는", "신약": "기운을 보충하며 가는", "태약": "기운을 보충하며 가는", "중화": "고르게 가는"}
_STRENGTH_GIFT = {"신강": "기운이 넉넉해", "태강": "기운이 넘쳐", "신약": "기운을 채워야 해서", "태약": "기운을 채워야 해서", "중화": "치우침이 없어"}


def _f(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _clamp01(x):
    return max(0.0, min(1.0, x))


def _saju_year(ganzhi, solar_year):
    for y in (solar_year, solar_year - 1):
        if ck.seun_ganzhi(y) == ganzhi:
            return y
    return solar_year


def _season_for(temp_level, temp_score):
    if temp_level == "hot":
        return "summer"
    if temp_level == "cold":
        return "winter"
    return "spring" if _f(temp_score) >= 0 else "autumn"


def _group_counts(receipt):
    gc = receipt["element_flags"]["group_counts"]
    out = {}
    for g in ("관성", "재성", "식상", "비겁", "인성"):
        c = gc.get(g) or {}
        out[g] = {"s": int(c.get("surface_count") or 0), "h": int(c.get("hidden_count") or 0), "t": int(c.get("total") or 0),
                  "chars": [x.get("char") for x in (c.get("surface_chars") or []) if isinstance(x, dict)]}
    return out


def _five_counts(receipt):
    fc = receipt["element_flags"]["five_elements"]["counts"]
    out = {}
    for el in ("木", "火", "土", "金", "水"):
        out[el] = int((fc.get(el) or {}).get("total") or 0)
    return out


def _top_bottom(counts):
    top = max(counts.items(), key=lambda kv: (kv[1], -list(counts).index(kv[0])))
    low = min(counts.items(), key=lambda kv: (kv[1], list(counts).index(kv[0])))
    return top, low


def _fmt_md(dt):
    return "%d월 %d일" % (dt.month, dt.day)


def _richardson(a, b):
    """0.5 반올림 (파이썬 round 의 짝수 반올림과 JS Math.round 차이를 피한다)."""
    return math.floor(a + b + 0.5) if (a + b) >= 0 else -math.floor(-(a + b) + 0.5)


def _round2(x):
    v = _f(x)
    return math.floor(v * 100 + 0.5) / 100 if v >= 0 else -math.floor(-v * 100 + 0.5) / 100


# ---------------------------------------------------------------- 카드 1: 핵심 정체성
def _card_identity(receipt, modern, dm, aid):
    a = ALIASES[aid]
    yr = receipt["pillars"]["year"]
    z = ZODIAC_BY_BRANCH.get(yr["branch"]) or ZODIAC[0]
    solar_year = int(str(receipt["input"]["solar_date"])[:4])
    syear = _saju_year(yr["ganzhi"], solar_year)
    cls = modern["climate"]
    season_id = _season_for(cls["temperature_level"], receipt["johu"]["natal_climate"]["temp_score"])
    season = SEASON_META[season_id]
    core0 = a["core"][0]
    if core0.endswith("기운"):
        core0 = core0[:-2].strip()
    one_line = "%s, %s 같은 사람" % (core0, dm["person"])
    big_line = "%s — %s%s 무기" % (dm["person"], a["strengths"][0], _josa(a["strengths"][0], "이", "가"))
    lines = [
        "%s처럼 %s." % (dm["person"], dm["gift"]),
        "온도는 %s 쪽, 습도는 %s 쪽이라 %s." % (_TEMP_DESC[cls["temperature_level"]], _HUM_DESC[cls["humidity_level"]], a["mood"].rstrip(".")),
        a["core"][2].rstrip(".") + ".",
    ]
    return {
        "id": "identity", "no": 1, "title": CARD_TITLES["identity"],
        "nickname": a["name"], "one_line": one_line, "big_line": big_line, "lines": lines,
        "keywords": [a["strengths"][0], a["strengths"][1], dm["keyword"]],
        "zodiac": {"key": z["key"], "name": z["name"], "animal": z["animal"],
                   "img": z["img"], "saju_year": syear, "year_label": "%d년생" % syear},
        "season": {"id": season_id, "name": season["name"], "img": season["img"]},
        "day_master_word": dm["person"],
        "tip": {"label": "한 가지만 다스리면", "text": "조심할 점은 %s예요 — 그 부분만 살짝 다스려 보세요." % a["caution"]},
    }


def _josa(word, cons_form, vowel_form):
    w = str(word or "")
    if not w:
        return vowel_form
    c = ord(w[-1])
    if 0xAC00 <= c <= 0xD7A3 and (c - 0xAC00) % 28 != 0:
        return cons_form
    return vowel_form


# ---------------------------------------------------------------- 카드 2: 성격·대인관계
def _card_personality(receipt, dm, aid, groups, strength):
    a = ALIASES[aid]
    hs = receipt["hidden_stems"]["by_pillar"]["day"]["hidden"]
    main_tg = hs[-1]["ten_god"]
    second_tg = hs[-2]["ten_god"] if len(hs) >= 2 else None
    outside = "%s처럼 %s. %s" % (dm["person"], dm["surface"], _STRENGTH_SENTENCE.get(strength, _STRENGTH_SENTENCE["중화"]))
    inside = "겉은 %s 모습이지만, 속에는 %s." % (dm["surface"].split("쪽이")[0].strip(), _TG[main_tg]["inside"])
    if second_tg and second_tg != main_tg:
        inside += " 그 아래 %s도 숨어 있어요." % _TG[second_tg]["short"]
    top, low = _top_bottom({g: groups[g]["t"] for g in groups})
    g_top = _GROUP[top[0]]
    g_low = _GROUP[low[0]]
    social = "%s 가장 많은 쪽은 %s(글자 %d개), 가장 적은 쪽은 %s(%d개)예요. %s." % (
        g_top["social"], g_top["type"], top[1], g_low["type"], low[1], g_low["balance"])
    big_line = "%s 겉모습 · %s 속마음" % (
        {"신강": "스스로 밀고 가는", "태강": "힘 넘치게 밀고 가는", "신약": "기운 채우며 가는", "태약": "기운 채우며 가는", "중화": "고르게 가는"}.get(strength, "고르게 가는"),
        _TG[main_tg]["inside_word"])
    adv = {"신강": "넉넉해 먼저 다가가요", "태강": "넘쳐 먼저 다가가요", "신약": "약해 천천히 다가가요",
           "태약": "약해 천천히 다가가요", "중화": "고르게 다가가요"}.get(strength, "고르게 다가가요")
    lines = [
        "%s 기운이 %s." % (dm["person"], adv),
        "가장 많은 쪽은 %s(%d개), 가장 적은 쪽은 %s(%d개)예요." % (g_top["type"], top[1], g_low["type"], low[1]),
        "그래서 %s의 장점과 %s의 빈칸을 함께 챙기면 좋아요." % (g_top["type"], g_low["type"]),
    ]
    return {
        "id": "personality", "no": 2, "title": CARD_TITLES["personality"], "big_line": big_line, "lines": lines,
        "panels": [
            {"tag": "겉모습", "text": outside},
            {"tag": "속마음", "text": inside},
        ],
        "blocks": [{"tag": "대인관계", "text": social}],
        "tip": {"label": "오늘 해볼 것", "text": g_top["action"][1]},
    }


# ---------------------------------------------------------------- 카드 3: 일·돈
def _card_work_money(receipt, dm, aid, groups, strength, cls):
    a = ALIASES[aid]
    counts = {g: groups[g]["t"] for g in groups}
    top, low = _top_bottom(counts)
    g_top = _GROUP[top[0]]
    work = "%s 기운이 가장 강해(글자 %d개) %s. %s" % (g_top["type"], top[1], g_top["work"], _STRENGTH_WORK.get(strength, _STRENGTH_WORK["중화"]))
    wc = groups["재성"]["t"]
    cat = "many" if wc >= 3 else ("some" if wc >= 1 else "none")
    wealth = {
        "many": "돈을 보는 눈이 밝고 기회를 잘 알아채요. 다만 씀씀이도 커지기 쉬워 한도를 정해 두면 좋아요.",
        "some": "돈은 필요한 곳에 정확히 쓰는 편이에요. 큰 지출 앞에서 한 번 더 따져 보면 새는 돈을 막아요.",
        "none": "돈은 쫓기보다 필요한 곳에 알맞게 쓰는 스타일이에요. 들어오는 흐름을 일정하게 만드는 설계가 도움이 돼요.",
    }[cat]
    hl = cls["humidity_level"]
    style = {"dry": "모아 키우는 형", "wet": "굴리며 버는 형", "balanced": "들이고 내는 균형형"}[hl]
    tl = cls["temperature_level"]
    spend = {"hot": "벌 때 확 몰아치고 쓸 때도 과감한 편이에요.",
             "mid": "필요할 때 알맞게 쓰는 쪽이에요.",
             "cold": "한번 정한 지출은 아끼고 지키는 편이에요."}[tl]
    money = "%s %s" % (spend, wealth)
    big_line = "%s — %s" % (g_top["type"], style)
    lines = [
        "%s 기운이 가장 많고 %s 기운이 가장 적어, 힘이 %s 쪽으로 쏠려요." % (g_top["type"], _GROUP[low[0]]["type"], g_top["type"]),
        "%s" % a["life"]["work"]["scene"].rstrip(".") + ".",
        "%s" % a["life"]["money"]["conclusion"].rstrip(".") + ".",
    ]
    return {
        "id": "work_money", "no": 3, "title": CARD_TITLES["work_money"], "big_line": big_line, "lines": lines,
        "blocks": [
            {"tag": "일", "text": work},
            {"tag": "돈", "text": money},
        ],
        "tag": {"label": "재물 스타일", "text": style},
        "tip": {"label": "오늘 해볼 것", "text": a["life"]["money"]["try"]},
    }


# ---------------------------------------------------------------- 카드 4: 연애·결혼
def _card_love(receipt, dm, aid, groups, cls):
    a = ALIASES[aid]
    day = receipt["pillars"]["day"]
    tg = day["branch_main_qi_ten_god"]
    lv = _LOVE.get(tg, _LOVE["정재"])
    tempo = _TEMPO[cls["temperature_level"]]
    expr = _EXPR[cls["humidity_level"]]
    if groups["관성"]["t"] >= 3:
        care = "책임과 약속을 중요하게 여겨, 만나면 진지하게 오래 가는 쪽을 원해요."
    elif groups["비겁"]["t"] >= 3:
        care = "친구 같은 동반자를 원해, 편하게 놀 수 있는 사람에게 마음이 가요."
    elif groups["인성"]["t"] >= 3:
        care = "이해받고 싶은 마음이 커서, 내 이야기를 끝까지 들어 주는 사람에게 끌려요."
    else:
        care = "함께 맞춰 가는 편안함을 중시해, 무리하지 않는 거리감이 잘 맞아요."
    dating = "%s. %s" % (lv["dating"], tempo["text"])
    marriage = "%s. %s %s" % (lv["marriage"], care, expr)
    big_line = "%s · %s" % (lv["style"], tempo["label"])
    lines = [
        "태어난 날 자리에는 %s이 살아 %s." % (_TG[tg]["short"], lv["dating"]),
        tempo["text"],
        expr,
    ]
    return {
        "id": "love", "no": 4, "title": CARD_TITLES["love"], "big_line": big_line, "lines": lines,
        "blocks": [
            {"tag": "연애", "text": dating},
            {"tag": "결혼", "text": marriage},
        ],
        "tag": {"label": "연애 템포", "text": tempo["label"]},
        "tip": {"label": "오늘 해볼 것", "text": a["life"]["love"]["try"]},
    }


# ---------------------------------------------------------------- 카드 5: 건강·리듬
def _card_health(receipt, aid, cls):
    a = ALIASES[aid]
    tl, hl = cls["temperature_level"], cls["humidity_level"]
    care = _CARE_PAIR[(tl, hl)]
    five = _five_counts(receipt)
    low_el = min(five.items(), key=lambda kv: (kv[1], list(five).index(kv[0])))[0]
    high_el = max(five.items(), key=lambda kv: (kv[1], -list(five).index(kv[0])))[0]
    month = receipt["pillars"]["month"]
    born_season = _BORN_SEASON.get(month.get("branch_season") or "", "계절")
    rhythm = _RHYTHM.get(a["icon"], _RHYTHM["breeze"])
    blocks = [
        {"tag": "컨디션 리듬", "text": rhythm},
        {"tag": "챙길 곳", "text": "%s 기운이 가장 적어 %s을 특히 챙겨 주세요. %s 기운은 이미 넉넉해, %s 쪽으로 기울지 않게 균형을 잡아요." % (
            _ELEMENT_KO[low_el], _EL_CARE[low_el], _ELEMENT_KO[high_el], _ELEMENT_KO[high_el])},
        {"tag": "계절 배경", "text": "%s에 태어나 그 계절 기운 위에 지금의 기후가 얹혀 있어요." % born_season},
    ]
    big_line = care["title"]
    lines = [
        "태어난 계절은 %s — %s" % (born_season, care["text"]),
        "가장 많은 기운은 %s %d개, 가장 적은 기운은 %s %d개예요." % (_ELEMENT_KO[high_el], five[high_el], _ELEMENT_KO[low_el], five[low_el]),
        a["life"]["body"]["conclusion"].rstrip(".") + ".",
    ]
    return {
        "id": "health", "no": 5, "title": CARD_TITLES["health"], "big_line": big_line, "lines": lines,
        "blocks": blocks,
        "note": "건강 참고용이에요. 불편한 곳이 있으면 의료 전문가와 상담하세요.",
        "tip": {"label": "오늘 해볼 것", "text": a["life"]["body"]["try"]},
    }


# ---------------------------------------------------------------- 카드 6: 10년 풍경
def _card_decade(modern, ref_date=REFERENCE_DATE):
    bands = modern["daeun_bands"]
    iso = ref_date.isoformat()
    now_i = -1
    for i, b in enumerate(bands):
        if b["start_date"] <= iso <= b["end_date"]:
            now_i = i
    if now_i < 0:
        now_i = 0
    nb = bands[now_i]
    nxt = bands[now_i + 1] if now_i + 1 < len(bands) else None
    counts = {}
    for b in bands:
        counts[b["alias"]] = counts.get(b["alias"], 0) + 1
    most = max(counts.items(), key=lambda kv: (kv[1], -list(counts).index(kv[0])))
    cur = {
        "index": nb["index"], "alias": nb["alias"], "mood": nb["mood"],
        "strengths": list(nb["strengths"]), "caution": nb["caution"],
        "start_date": nb["start_date"], "end_date": nb["end_date"],
        "start_age_man": nb["start_age_man"], "end_age_man": nb["end_age_man"],
    }
    next_obj = None
    if nxt:
        next_obj = {
            "index": nxt["index"], "alias": nxt["alias"], "mood": nxt["mood"],
            "strengths": list(nxt["strengths"]), "caution": nxt["caution"],
            "start_date": nxt["start_date"], "end_date": nxt["end_date"],
            "start_age_man": nxt["start_age_man"], "end_age_man": nxt["end_age_man"],
        }
    big_line = "지금은 %d번째 10년 — '%s' 흐름이 이어지는 구간" % (nb["index"], nb["alias"])
    lines = [
        "만 %d~%d세(%s~%s) 구간이에요. %s." % (nb["start_age_man"], nb["end_age_man"], nb["start_date"][:4], nb["end_date"][:4], nb["mood"].rstrip(".")),
        ((nb.get("diff_next") or ("다음 10년은 '%s' 날씨예요" % nxt["alias"])).rstrip(".") + ".") if nxt else "이 흐름이 마지막 구간이라 다음 변화가 없어요.",
        "열 구간 가운데 '%s' 날씨가 %d번으로 가장 자주 찾아와요." % (most[0], most[1]),
    ]
    return {
        "id": "decade", "no": 6, "title": CARD_TITLES["decade"], "big_line": big_line, "lines": lines,
        "current": cur, "next": next_obj,
        "arc_summary": "평생의 흐름 지도는 %d가지 흐름으로 이어져요 — 가장 오래 머무는 흐름은 '%s'." % (len(counts), most[0]),
        "link_label": "10년 풍경 파노라마에서 자세히 보기",
        "tip": {"label": "이 10년의 한 줄", "text": "강점은 %s, 조심할 것은 %s." % (" · ".join(nb["strengths"]), nb["caution"])},
    }


# ---------------------------------------------------------------- 카드 7: 2027 정미년
def _year_shifts(receipt, year=TARGET_YEAR):
    natal = receipt["johu"]["natal_climate"]
    nt, nh = _f(natal["temp_score"]), _f(natal["hum_score"])
    gz = ck.seun_ganzhi(year)
    res = daeun_at(receipt["daeun"], date(year, 7, 1))
    dgz = res["pillar"]["ganzhi"] if res.get("pillar") else None
    t_shift = temp_shift_for_year(dgz, gz)
    h_shift = _round2(climate_contribution(gz, LAYER_SCALE["세운"])["hum_delta"]
                      + (climate_contribution(dgz, LAYER_SCALE["대운"])["hum_delta"] if dgz else 0.0))
    return nt, nh, gz, dgz, t_shift, h_shift


def _month_windows(year=TARGET_YEAR):
    """정미년의 12절기 월 — 입춘(2월)부터 다음 해 1월(丑월)까지."""
    wins = [ck.jieqi_month_window(year, m) for m in range(2, 13)]
    wins.append(ck.jieqi_month_window(year + 1, 1))
    return wins


def _card_year2027(receipt):
    natal = receipt["johu"]["natal_climate"]
    nt, nh, gz, dgz, t_shift, h_shift = _year_shifts(receipt)
    base_t, base_h = _round2(nt + t_shift), _round2(nh + h_shift)
    wins = _month_windows()
    months = []
    for i, w in enumerate(wins):
        mgz = ck.wolun_ganzhi(gz[0], w["branch"])
        c = climate_contribution(mgz, LAYER_SCALE["월운"])
        mt = _round2(base_t + c["temp_delta"])
        mh = _round2(base_h + c["hum_delta"])
        cls = classify(mt, mh)
        am = ALIASES[cls["climate_alias_id"]]
        d = mt - base_t
        tone = "warm" if d > 0.25 else ("cool" if d < -0.25 else "calm")
        season_id = ("spring", "spring", "spring", "summer", "summer", "summer",
                     "autumn", "autumn", "autumn", "winter", "winter", "winter")[i]
        start_dt, end_dt = w["start_utc"], w["end_utc"]
        months.append({
            "num": i + 1, "branch_key": ZODIAC[i % 12]["key"], "jieqi": w["jieqi_name"],
            "from": start_dt.date().isoformat(), "to": end_dt.date().isoformat(),
            "from_label": _fmt_md(start_dt), "to_label": _fmt_md(end_dt),
            "label": "%s ~ %s" % (_fmt_md(start_dt), _fmt_md(end_dt)),
            "season": season_id, "tone": tone,
            "tone_word": {"warm": "따뜻해지는 달", "cool": "서늘해지는 달", "calm": "잔잔한 달"}[tone],
            "alias": am["name"], "alias_id": cls["climate_alias_id"],
            "delta": _round2(mt - base_t),
            "text": "%s — %s." % (am["name"], am["core"][0].rstrip(".")),
            "advice": am["core"][2].rstrip(".") + ".",
        })

    def _summarize(items, label):
        tone_n = {"warm": 0, "cool": 0, "calm": 0}
        alias_n = {}
        for m in items:
            tone_n[m["tone"]] += 1
            alias_n[m["alias"]] = alias_n.get(m["alias"], 0) + 1
        dom_alias = max(alias_n.items(), key=lambda kv: (kv[1], -list(alias_n).index(kv[0])))[0]
        dom_tone = max(tone_n.items(), key=lambda kv: (kv[1], -list(tone_n).index(kv[0])))[0]
        mixed = (tone_n["warm"] > 0 and tone_n["cool"] > 0)
        adv_key = "mixed" if mixed and abs(tone_n["warm"] - tone_n["cool"]) <= 1 else dom_tone
        if tone_n["warm"] == tone_n["cool"] == 0:
            adv_key = "calm"
        return {
            "tone": dom_tone, "alias": dom_alias,
            "alias_count": alias_n[dom_alias],
            "tone_counts": dict(tone_n), "variety": len(alias_n),
            "text": "기운이 오르는 달 %d개, 내려가는 달 %d개, 잔잔한 달 %d개가 지나가고, '%s' 날씨가 %d번 찾아와요." % (
                tone_n["warm"], tone_n["cool"], tone_n["calm"], dom_alias, alias_n[dom_alias]),
            "advice": _HALF_ADVICE[adv_key],
        }

    halves = []
    for hid, lab, idxs in (("h1", "상반기", list(range(0, 6))), ("h2", "하반기", list(range(6, 12)))):
        s = _summarize([months[i] for i in idxs], lab)
        to_lab = months[idxs[-1]]["to_label"]
        if months[idxs[-1]]["to"][:4] != months[idxs[0]]["from"][:4]:
            to_lab = "%s년 %s" % (months[idxs[-1]]["to"][:4], to_lab)
        halves.append({
            "id": hid, "label": lab,
            "range": "%s ~ %s" % (months[idxs[0]]["from_label"], to_lab),
            "from": months[idxs[0]]["from"], "to": months[idxs[-1]]["to"],
            "alias": s["alias"], "alias_count": s["alias_count"], "tone": s["tone"],
            "headline": "'%s' 날씨가 가장 자주 찾아와요" % s["alias"],
            "text": s["text"], "advice": s["advice"], "variety": s["variety"],
            "months": [m["label"] for m in (months[i] for i in idxs)],
        })

    seasons = []
    for sid, sname, idxs in (("spring", "봄", [0, 1, 2]), ("summer", "여름", [3, 4, 5]),
                             ("autumn", "가을", [6, 7, 8]), ("winter", "겨울", [9, 10, 11])):
        s = _summarize([months[i] for i in idxs], sname)
        dom = ALIASES[[m for m in months if m["alias"] == s["alias"]][0]["alias_id"]]
        s_to = months[idxs[-1]]["from_label"] if sid != "winter" else "%s년 %s" % (months[idxs[-1]]["from"][:4], months[idxs[-1]]["from_label"])
        seasons.append({
            "id": sid, "name": sname,
            "range": "%s ~ %s" % (months[idxs[0]]["from_label"], s_to),
            "alias": s["alias"], "alias_id": dom["id"], "tone": s["tone"],
            "text": s["text"],
            "advice": dom["core"][2].rstrip(".") + ".",
        })

    if t_shift > 0.25:
        dir_key = "warm"
    elif t_shift < -0.25:
        dir_key = "cool"
    else:
        dir_key = "calm"
    ichun_dt = ck.term_at(TARGET_YEAR, 3)
    year_label = "%d %s년" % (TARGET_YEAR, "정미")
    big_line = "%s — %s" % (year_label, _YEAR_DIR[dir_key])
    day_stem = receipt["pillars"]["day"]["stem"]
    from .constants import HIDDEN_STEMS, ten_god
    tg_year_stem = ten_god(day_stem, gz[0])
    tg_year_branch = ten_god(day_stem, HIDDEN_STEMS[gz[1]][-1][0])
    _res27 = daeun_at(receipt["daeun"], date(TARGET_YEAR, 7, 1))
    _dn27 = _res27["pillar"]["index"] if _res27.get("pillar") else 1
    lines = [
        "입춘 %d월 %d일 %02d:%02d부터 새 해 기운이 열려요." % (ichun_dt.month, ichun_dt.day, ichun_dt.hour, ichun_dt.minute),
        "2027년 기운은 당신에게 '%s'%s '%s'%s 들어와요. 2027년은 %d번째 10년 구간 위에서 흐르는 해예요." % (
            _TG[tg_year_stem]["short"], _josa(_TG[tg_year_stem]["short"], "과", "와"),
            _TG[tg_year_branch]["short"], _josa(_TG[tg_year_branch]["short"], "으로", "로"), _dn27),
        "상반기는 '%s', 하반기는 '%s' 날씨가 중심이에요. 계절별 흐름은 아래 카드에서 이어져요." % (halves[0]["alias"], halves[1]["alias"]),
    ]
    return {
        "id": "year2027", "no": 7, "title": CARD_TITLES["year2027"], "big_line": big_line, "lines": lines,
        "year": TARGET_YEAR, "year_label": year_label,
        "ichun": ichun_dt.date().isoformat(),
        "ichun_label": "%d월 %d일 %02d:%02d" % (ichun_dt.month, ichun_dt.day, ichun_dt.hour, ichun_dt.minute),
        "direction": dir_key, "direction_label": _YEAR_DIR[dir_key],
        "tg_stem": _TG[tg_year_stem]["short"], "tg_branch": _TG[tg_year_branch]["short"],
        "decade_no": _dn27,
        "halves": halves, "seasons": seasons, "months": months,
        "tip": {"label": "준비 한 줄", "text": halves[0]["advice"]},
    }


# ---------------------------------------------------------------- 카드 8: 실천 3가지
def _card_actions(receipt, aid, cls, groups, dm):
    a = ALIASES[aid]
    care = _CARE_PAIR[(cls["temperature_level"], cls["humidity_level"])]
    top, low = _top_bottom({g: groups[g]["t"] for g in groups})
    g_top = _GROUP[top[0]]
    _, _, _, _, t_shift, _ = _year_shifts(receipt)
    if t_shift > 0.25:
        dir_key = "warm"
    elif t_shift < -0.25:
        dir_key = "cool"
    else:
        dir_key = "calm"
    ya = _YEAR_ACTION[dir_key]
    items = [
        {"no": 1, "tag": "오늘의 몸", "title": care["action"][0], "why": care["title"] + ".", "how": care["action"][1] + "."},
        {"no": 2, "tag": "오늘의 습관", "title": g_top["action"][0],
         "why": "가장 많은 쪽이 %s 기운(글자 %d개)이라 눈에 잘 띄는 실천이 효과가 커요." % (g_top["type"], top[1]),
         "how": g_top["action"][1] + "."},
        {"no": 3, "tag": "2027 준비", "title": ya[0], "why": _YEAR_DIR[dir_key] + "예요.", "how": ya[1] + "."},
    ]
    return {
        "id": "actions", "no": 8, "title": CARD_TITLES["actions"],
        "big_line": "오늘부터 바로 해볼 수 있는 세 가지",
        "lines": ["거창한 계획보다 작게 시작해 매일 반복하는 편이 잘 맞아요.",
                  "%s 기운을 살리는 쪽으로 골랐어요." % dm["person"]],
        "items": items,
    }


# ---------------------------------------------------------------- 공개 API
def build_modern_deep(receipt: dict, modern: dict = None, ref_date: date = REFERENCE_DATE) -> dict:
    """영수증(+build_modern 결과) → 현대방 8대 카드."""
    if modern is None:
        from .climate_alias import build_modern
        modern = build_modern(receipt)
    natal = receipt["johu"]["natal_climate"]
    cls = modern["climate"]
    aid = cls["climate_alias_id"]
    day_stem = receipt["pillars"]["day"]["stem"]
    dm = _DM[day_stem]
    groups = _group_counts(receipt)
    strength = (receipt.get("three_axes") or {}).get("eokbu", {}).get("strength") or receipt["root_map"]["day_master"].get("root_strength") or "중화"
    if strength not in _STRENGTH_SENTENCE:
        strength = "중화"
    cards = {
        "identity": _card_identity(receipt, modern, dm, aid),
        "personality": _card_personality(receipt, dm, aid, groups, strength),
        "work_money": _card_work_money(receipt, dm, aid, groups, strength, cls),
        "love": _card_love(receipt, dm, aid, groups, cls),
        "health": _card_health(receipt, aid, cls),
        "decade": _card_decade(modern, ref_date),
        "year2027": _card_year2027(receipt),
        "actions": _card_actions(receipt, aid, cls, groups, dm),
    }
    # ---- v0.5.4: 매거진 본문 · 부적 카드 · 캐릭터 대화 · 오늘의 한 장
    from .editorial_v054 import build_editorial, build_chat, build_daily, _TEMPO_CONFLICT, _EXPR_CONFLICT, _LOVE_NEED, _LOVE_CONFLICT
    day_p = receipt["pillars"]["day"]
    s_idx = list(STEMS).index(day_p["stem"])
    b_idx = list(BRANCHES).index(day_p["branch"])
    T = {
        "DM": _DM, "TG": _TG, "GROUP": _GROUP,
        "LOVE_OF": (lambda c, _tg=day_p.get("branch_main_qi_ten_god"): _LOVE.get(_tg, _LOVE["정재"])),
        "TEMPO": _TEMPO, "EXPR": _EXPR, "ELEMENT_KO": _ELEMENT_KO, "EL_CARE": _EL_CARE,
        "BORN_SEASON": _BORN_SEASON, "TEMP_LEVEL_KO": _TEMP_LEVEL_KO, "HUM_LEVEL_KO": _HUM_LEVEL_KO,
        "TEMP_LEVEL_LABEL": {"hot": "한여름", "mid": "환절기", "cold": "한겨울"},
        "HUM_LEVEL_LABEL": {"dry": "건조", "balanced": "균형", "wet": "습함"},
        "STRENGTH_SENTENCE": _STRENGTH_SENTENCE, "STRENGTH_WORK": _STRENGTH_WORK,
        "ANCHOR_NO": (lambda r, _s=s_idx, _b=b_idx: "%02d" % (((_s * 12 + _b) % 99) + 1)),
        "TEMPO_CONFLICT": _TEMPO_CONFLICT, "EXPR_CONFLICT": _EXPR_CONFLICT,
        "LOVE_NEED": _LOVE_NEED, "LOVE_CONFLICT": _LOVE_CONFLICT,
    }
    ed = build_editorial(receipt, modern, cards, T)
    for cid in CARD_ORDER:
        cards[cid]["editorial"] = ed["cards"][cid]
    talisman = ed["talisman"]
    from .constellation import for_date as _constellation_for_date
    _solar = (receipt.get("input") or {}).get("solar_date")
    talisman["constellation"] = _constellation_for_date(_solar)
    _zk = (talisman.get("zodiac") or {}).get("key")
    if _zk:
        talisman["zodiac"]["loop"] = "assets/zodiac/loop/%s.mp4" % _zk
        talisman["zodiac"]["poster"] = talisman["zodiac"].get("img")
    chat = build_chat(receipt, modern, cards, talisman, T)
    daily_cards = build_daily(receipt, modern, cards, talisman, T)
    return {
        "module_version": MODULE_VERSION,
        "reference_date": ref_date.isoformat(),
        "target_year": TARGET_YEAR,
        "card_order": list(CARD_ORDER),
        "card_titles": dict(CARD_TITLES),
        "cards": cards,
        "talisman": talisman,
        "chat": chat,
        "daily_cards": daily_cards,
        "zodiac_list": [{"key": z["key"], "name": z["name"], "animal": z["animal"], "img": z["img"]} for z in ZODIAC],
        "seasons": {k: dict(v) for k, v in SEASON_META.items()},
        "emperor": {"img": "assets/emperor.webp", "video": "assets/emperor-loop.mp4"},
        "ichun": "2027-02-04",
    }


def ichun_table(start_year: int = 1900, end_year: int = 2100) -> dict:
    """입춘 시각표(KST, 'YYYY-MM-DD HH:MM') — JS 띠 판정과의 일치 테스트용."""
    out = {}
    for y in range(start_year, end_year + 1):
        try:
            dt = ck.term_at(y, 3)
        except Exception:  # noqa: BLE001
            continue
        out[str(y)] = dt.strftime("%Y-%m-%d %H:%M")
    return out


def zodiac_for_birth(birth_date: str, birth_time: str = None, ichun: dict = None) -> dict:
    """입춘 기준 띠 판정(참고 구현 — JS zodiacForBirth 와 같은 규칙)."""
    table = ichun or ichun_table()
    y = int(str(birth_date)[:4])
    hm = birth_time if (birth_time and birth_time != "unknown") else "12:00"
    dt = "%s %s" % (birth_date, hm)
    ich = table.get(str(y)) or ("%d-02-04 00:00" % y)
    sy = y - 1 if dt < ich else y
    gz = ck.seun_ganzhi(sy)
    z = ZODIAC_BY_BRANCH[gz[1]]
    return {"saju_year": sy, "key": z["key"], "name": z["name"], "branch": z["branch"], "img": z["img"]}


def export_table() -> dict:
    """웹에서 쓰는 고정 표(카드 제목·12지·계절·입춘표)."""
    return {
        "module_version": MODULE_VERSION,
        "card_order": list(CARD_ORDER),
        "card_titles": dict(CARD_TITLES),
        "zodiac": [{"key": z["key"], "branch": z["branch"], "name": z["name"], "animal": z["animal"], "img": z["img"], "loop": z["loop"]} for z in ZODIAC],
        "seasons": {k: dict(v) for k, v in SEASON_META.items()},
        "emperor": {"img": "assets/emperor.webp", "video": "assets/emperor-loop.mp4"},
        "ichun": "2027-02-04",
        "target_year": TARGET_YEAR,
        "reference_date": REFERENCE_DATE.isoformat(),
        "constellations": __import__("saju_engine.constellation", fromlist=["export_table"]).export_table(),
    }


__all__ = ["MODULE_VERSION", "CARD_ORDER", "CARD_TITLES", "ZODIAC", "SEASON_META", "build_modern_deep",
           "export_table", "ichun_table", "zodiac_for_birth"]
