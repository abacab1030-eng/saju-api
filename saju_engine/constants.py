# -*- coding: utf-8 -*-
"""사주 계산 엔진 v0.3 공통 상수(기준 v0.2-core-r2 + 타이밍 궁합 모듈 pair_timing).

모든 표는 근거 문서(0-saju-engine-notes.md §15, 1-gungtong-120-johu-table.md,
2-hidden-stems-and-priority-rules.md, 3-daeun-curve-and-astro-tests.md)의 기본값을 따른다.
"""

ENGINE_VERSION = "v0.3"  # engine.ENGINE_VERSION 과 동일(참고용 상수)

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEM_INDEX = {s: i for i, s in enumerate(STEMS)}
BRANCH_INDEX = {b: i for i, b in enumerate(BRANCHES)}

STEM_ELEMENT = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
    "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水",
}
STEM_YINYANG = {s: ("陽" if i % 2 == 0 else "陰") for i, s in enumerate(STEMS)}
BRANCH_ELEMENT = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
    "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水",
}
BRANCH_YINYANG = {b: ("陽" if i % 2 == 0 else "陰") for i, b in enumerate(BRANCHES)}
BRANCH_ORDER_MONTH = "寅卯辰巳午未申酉戌亥子丑"  # 寅월부터

# 五行 생극
GENERATES = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}   # 我生
CONTROLS = {"木": "土", "火": "金", "土": "水", "金": "木", "水": "火"}    # 我克
GENERATED_BY = {v: k for k, v in GENERATES.items()}                      # 生我
CONTROLLED_BY = {v: k for k, v in CONTROLS.items()}                      # 克我

ELEMENTS = ("木", "火", "土", "金", "水")

# 지장간 · 월률분야 (현대 통설, 30일 기준). 午 = 丙10·己9·丁11 기본(§15 #1).
# 항목: (천간, 역할, 일수)
HIDDEN_STEMS = {
    "子": [("壬", "여기", 10), ("癸", "정기", 20)],
    "丑": [("癸", "여기", 9), ("辛", "중기", 3), ("己", "정기", 18)],
    "寅": [("戊", "여기", 7), ("丙", "중기", 7), ("甲", "정기", 16)],
    "卯": [("甲", "여기", 10), ("乙", "정기", 20)],
    "辰": [("乙", "여기", 9), ("癸", "중기", 3), ("戊", "정기", 18)],
    "巳": [("戊", "여기", 7), ("庚", "중기", 7), ("丙", "정기", 16)],
    "午": [("丙", "여기", 10), ("己", "중기", 9), ("丁", "정기", 11)],
    "未": [("丁", "여기", 9), ("乙", "중기", 3), ("己", "정기", 18)],
    "申": [("戊", "여기", 7), ("壬", "중기", 7), ("庚", "정기", 16)],
    "酉": [("庚", "여기", 10), ("辛", "정기", 20)],
    "戌": [("辛", "여기", 9), ("丁", "중기", 3), ("戊", "정기", 18)],
    "亥": [("戊", "여기", 7), ("甲", "중기", 7), ("壬", "정기", 16)],
}
HIDDEN_MAIN = {b: HIDDEN_STEMS[b][-1][0] for b in BRANCHES}

# 표 민감 지지(고전 표에 따라 글자/일수가 달라지는 지지) — 2-hidden-stems §1-2·§1-5
HIDDEN_SENSITIVITY = {
    "子": {"sensitive": True, "issue": "연해자평 藏遁歌는 癸 1글자(壬 없음)", "table_default": "壬10·癸20", "alt": "연해: 癸만"},
    "丑": {"sensitive": True, "issue": "고지 중기: 현대 辛 vs 삼명통회 庚(金庫)", "table_default": "癸9·辛3·己18", "alt": "삼명: 癸7·庚5·己18"},
    "寅": {"sensitive": False, "issue": "삼명통회는 여기를 艮土로 표기(글자는 戊와 동일) — 표기 차이", "table_default": "戊7·丙7·甲16", "alt": "삼명: 艮土5·丙5·甲20"},
    "卯": {"sensitive": True, "issue": "연해자평은 乙 1글자(甲 없음)", "table_default": "甲10·乙20", "alt": "연해: 乙만"},
    "辰": {"sensitive": True, "issue": "고지 중기: 현대 癸 vs 삼명통회 壬(水庫)", "table_default": "乙9·癸3·戊18", "alt": "삼명: 乙7·壬5·戊18"},
    "巳": {"sensitive": False, "issue": "글자는 같고 일수만 7·7·16 vs 7·5·18", "table_default": "戊7·庚7·丙16", "alt": "삼명: 戊7·庚5·丙18"},
    "午": {"sensitive": True, "issue": "연해는 丙 없음, 삼명은 己 없음; 일수 이설 丙9·己10·丁11", "table_default": "丙10·己9·丁11", "alt": "이설: 丙9·己10·丁11 / 연해: 丁·己 / 삼명: 丙7·丁23"},
    "未": {"sensitive": True, "issue": "고지 중기: 현대 乙 vs 삼명통회 甲(木庫)", "table_default": "丁9·乙3·己18", "alt": "삼명: 丁7·甲5·己18"},
    "申": {"sensitive": False, "issue": "삼명통회는 여기를 坤土로 표기(글자는 戊와 동일) — 표기 차이", "table_default": "戊7·壬7·庚16", "alt": "삼명: 坤土5·壬5·庚20"},
    "酉": {"sensitive": True, "issue": "연해자평은 辛 1글자(庚 없음)", "table_default": "庚10·辛20", "alt": "연해: 辛만"},
    "戌": {"sensitive": True, "issue": "고지 중기: 현대 丁 vs 삼명통회 丙(火庫)", "table_default": "辛9·丁3·戊18", "alt": "삼명: 辛7·丙5·戊18"},
    "亥": {"sensitive": True, "issue": "연해자평은 戊 없음(壬·甲)", "table_default": "戊7·甲7·壬16", "alt": "연해: 壬·甲만"},
}
ROLE_ORDER = {"여기": 0, "중기": 1, "정기": 2}

# 12단계 중 엔진이 쓰는 지점(장생·건록·제왕·묘)
LIFE_STAGE = {
    "甲": {"장생": "亥", "건록": "寅", "제왕": "卯", "묘": "未"},
    "乙": {"장생": "午", "건록": "卯", "제왕": "寅", "묘": "戌"},
    "丙": {"장생": "寅", "건록": "巳", "제왕": "午", "묘": "戌"},
    "丁": {"장생": "酉", "건록": "午", "제왕": "巳", "묘": "丑"},
    "戊": {"장생": "寅", "건록": "巳", "제왕": "午", "묘": "戌"},
    "己": {"장생": "酉", "건록": "午", "제왕": "巳", "묘": "丑"},
    "庚": {"장생": "巳", "건록": "申", "제왕": "酉", "묘": "丑"},
    "辛": {"장생": "子", "건록": "酉", "제왕": "申", "묘": "辰"},
    "壬": {"장생": "申", "건록": "亥", "제왕": "子", "묘": "辰"},
    "癸": {"장생": "卯", "건록": "子", "제왕": "亥", "묘": "未"},
}
YANGREN = {"甲": "卯", "丙": "午", "戊": "午", "庚": "酉", "壬": "子"}  # 양간 羊刃 (X-04)

# 12지지 계절·한난조습 태그 (3-daeun-curve §1-1)
BRANCH_CLIMATE = {
    "寅": {"season": "春", "position": "초봄", "tag": "餘寒", "jieqi_range": "입춘~경칩"},
    "卯": {"season": "春", "position": "한봄", "tag": "暖", "jieqi_range": "경칩~청명"},
    "辰": {"season": "春", "position": "늦봄", "tag": "濕暖", "jieqi_range": "청명~입하", "soil": "濕土"},
    "巳": {"season": "夏", "position": "초여름", "tag": "熱", "jieqi_range": "입하~망종"},
    "午": {"season": "夏", "position": "한여름", "tag": "燥熱", "jieqi_range": "망종~소서"},
    "未": {"season": "夏", "position": "늦여름", "tag": "燥熱(三伏生寒)", "jieqi_range": "소서~입추", "soil": "燥土"},
    "申": {"season": "秋", "position": "초가을", "tag": "涼燥", "jieqi_range": "입추~백로"},
    "酉": {"season": "秋", "position": "한가을", "tag": "涼燥", "jieqi_range": "백로~한로"},
    "戌": {"season": "秋", "position": "늦가을", "tag": "燥寒", "jieqi_range": "한로~입동", "soil": "燥土"},
    "亥": {"season": "冬", "position": "초겨울", "tag": "寒濕", "jieqi_range": "입동~대설"},
    "子": {"season": "冬", "position": "한겨울", "tag": "極寒", "jieqi_range": "대설~소한"},
    "丑": {"season": "冬", "position": "늦겨울", "tag": "寒濕", "jieqi_range": "소한~입춘", "soil": "濕土"},
}
SEASON_BLOCKS = {"春": ["寅", "卯", "辰"], "夏": ["巳", "午", "未"], "秋": ["申", "酉", "戌"], "冬": ["亥", "子", "丑"]}
BRANCH_SEASON = {b: s for s, bs in SEASON_BLOCKS.items() for b in bs}
OPPOSITE_SEASON = {"春": "秋", "夏": "冬", "秋": "春", "冬": "夏"}
# 반대 계절을 만났을 때의 조후 방향 (3-daeun-curve §1-1)
OPPOSITE_SEASON_DIRECTION = {
    "夏": "해소 방향(寒)", "冬": "해소 방향(暖)", "秋": "해소 방향(溫)",
    "春": "거스르는 방향(溫→涼燥)",
}

# 六合 · 三合 · 三會 · 沖 · 半合
SIX_HE = {"子丑": "土", "寅亥": "木", "卯戌": "火", "辰酉": "金", "巳申": "水", "午未": "土"}
SANHE = {"申子辰": "水", "亥卯未": "木", "寅午戌": "火", "巳酉丑": "金"}
SANHUI = {"寅卯辰": "木", "巳午未": "火", "申酉戌": "金", "亥子丑": "水"}
CHONG = {"子午", "丑未", "寅申", "卯酉", "辰戌", "巳亥"}
CHONG_TYPE = {
    "寅申": "生地沖(兩敗俱傷)", "巳亥": "生地沖(兩敗俱傷·沖而必破)",
    "子午": "旺地沖(强弱에 따라 拔/發)", "卯酉": "旺地沖(强弱에 따라 拔/發)",
    "辰戌": "四庫沖(고지 충 — 신중론)", "丑未": "四庫沖(고지 충 — 신중론)",
}
BANHAP = {
    "申子": ("水", "生支半合"), "子辰": ("水", "旺支半合"),
    "寅午": ("火", "生支半合"), "午戌": ("火", "旺支半合"),
    "亥卯": ("木", "生支半合"), "卯未": ("木", "旺支半合"),
    "巳酉": ("金", "生支半合"), "酉丑": ("金", "旺支半合"),
}
STEM_HE = {"甲己": "土", "乙庚": "金", "丙辛": "水", "丁壬": "木", "戊癸": "火"}

# 조후(한난조습) 점수 v0.1 계수 — v0.2-core는 climate_correction 보정항을 더한다. 숨김 없이 영수증에 공개되는 후보 문턱
MONTH_CLIMATE_BASE = {
    "寅": {"temp": -1.8, "hum": -0.4},
    "卯": {"temp": -0.4, "hum": -0.4},
    "辰": {"temp": 0.4, "hum": 2.2},
    "巳": {"temp": 2.4, "hum": -1.4},
    "午": {"temp": 4.2, "hum": -3.2},
    "未": {"temp": 3.6, "hum": -3.0},
    "申": {"temp": 0.4, "hum": -1.2},
    "酉": {"temp": -0.4, "hum": -1.4},
    "戌": {"temp": -0.8, "hum": -2.0},
    "亥": {"temp": -2.6, "hum": 2.2},
    "子": {"temp": -4.2, "hum": 3.4},
    "丑": {"temp": -3.4, "hum": 2.8},
}
ELEM_TEMP_DELTA = {"火": 0.9, "水": -0.9, "木": 0.25, "金": -0.25, "土": 0.0}
ELEM_HUM_DELTA = {"火": -0.85, "水": 0.9, "木": 0.1, "金": -0.15, "土": 0.0}
SOIL_TEMP_DELTA = {"辰": -0.35, "丑": -0.35, "未": 0.35, "戌": 0.35}
SOIL_HUM_DELTA = {"辰": 0.8, "丑": 0.8, "未": -0.8, "戌": -0.8}
ROLE_WEIGHT = {"여기": 0.4, "중기": 0.6, "정기": 1.0}
MONTH_BRANCH_WEIGHT = 1.3
LAYER_SCALE = {"대운": 1.0, "세운": 0.7, "월운": 0.7}
CLIMATE_COEFFICIENTS_DOC = {
    "월지_기준": MONTH_CLIMATE_BASE,
    "오행_온도": ELEM_TEMP_DELTA,
    "오행_습도": ELEM_HUM_DELTA,
    "사계토_온도": SOIL_TEMP_DELTA,
    "사계토_습도": SOIL_HUM_DELTA,
    "지장간_역할_가중": ROLE_WEIGHT,
    "월지_가중": MONTH_BRANCH_WEIGHT,
    "레이어_스케일": LAYER_SCALE,
    "문턱_온도": "≤-4 極寒, ≤-2.2 寒, ≤-0.8 偏寒, <0.8 中和, <2.2 偏暖, <4 暖, ≥4 燥熱",
    "문턱_습도": "≤-4 過燥, ≤-2.0 燥, ≤-0.6 偏燥, <0.6 中和, <2.0 偏濕, <4 濕, ≥4 過濕",
    "주의": "v0.1 기계 판정용 후보 계수·문턱이며 블라인드 채점으로 보정할 대상. 판정 근거는 영수증에 모두 노출.",
}


def ten_god(day_stem: str, other_stem: str) -> str:
    """일간 기준 십성(十神)."""
    dm_e = STEM_ELEMENT[day_stem]
    o_e = STEM_ELEMENT[other_stem]
    same = STEM_YINYANG[day_stem] == STEM_YINYANG[other_stem]
    if o_e == dm_e:
        return "비견" if same else "겁재"
    if GENERATES[dm_e] == o_e:
        return "식신" if same else "상관"
    if CONTROLS[dm_e] == o_e:
        return "편재" if same else "정재"
    if CONTROLS[o_e] == dm_e:
        return "편관" if same else "정관"
    # 생아(生我)
    return "편인" if same else "정인"


def ten_god_group(tg: str) -> str:
    """십성을 5그룹(비겁·식상·재·관살·인)으로 묶음."""
    return {
        "비견": "비겁", "겁재": "비겁",
        "식신": "식상", "상관": "식상",
        "정재": "재", "편재": "재",
        "정관": "관살", "편관": "관살",
        "정인": "인", "편인": "인",
    }[tg]


def element_of_ganzhi(gz: str):
    return STEM_ELEMENT[gz[0]], BRANCH_ELEMENT[gz[1]]


def ganzhi_of_index(idx: int) -> str:
    idx %= 60
    return STEMS[idx % 10] + BRANCHES[idx % 12]


def ganzhi_index(gz: str) -> int:
    """육십갑자 인덱스(0=甲子). 유효하지 않으면 -1."""
    s, b = gz[0], gz[1]
    if s not in STEM_INDEX or b not in BRANCH_INDEX:
        return -1
    si, bi = STEM_INDEX[s], BRANCH_INDEX[b]
    for i in range(60):
        if i % 10 == si and i % 12 == bi:
            return i
    return -1


def pillar_ganzhi_index(year: int) -> int:
    """입춘 기준 사주 연도(서기) → 세운/연주 간지 인덱스 (1984=甲子)."""
    return (year - 1984) % 60
