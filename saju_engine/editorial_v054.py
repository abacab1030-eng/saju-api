# -*- coding: utf-8 -*-
"""사주날씨 v0.5.5.1 — 매거진형 깊이 본문(소설·무협지급 서사) · 부적 카드(앞: 12지 루프/일러스트 ↔ 뒤: 12별자리 3D 심볼) · 캐릭터 대화 · 오늘의 한 장.

원칙
- 고정 코드 · LLM 없음 · 같은 입력 → 항상 같은 문장.
- 모든 문장은 엔진 영수증과 v0.5.3 8대 카드의 실제 계산값에서만 파생한다.
- 현대방 본문 규칙: 한자 0개 · 명리 용어 0개(weather_text.FORBIDDEN_TERMS) · 단정 표현 0개.
- 추상적·시적 날씨 비유 대신 실제 돈 버는 방식·일·연애 갈등·조심 시점을 직설적으로 쓴다.
- v0.5.4.1: 캐릭터 대화(인사·질문 칩 8·답변 8)는 친근한 존댓말(~해요/~예요/~하세요) 100% 통일.
"""
from collections import Counter

from .weather_text import ALIASES
from . import josa as _josa

MODULE_VERSION = "v0.5.5.1"


def _josa(word, cons_form, vowel_form):
    w = str(word or "")
    if not w:
        return vowel_form
    c = ord(w[-1])
    if 0xAC00 <= c <= 0xD7A3 and (c - 0xAC00) % 28 != 0:
        return cons_form
    return vowel_form


def _eul(w):
    return _josa(w, "을", "를")


def _i(w):
    return _josa(w, "이", "가")


def _gwa(w):
    return _josa(w, "과", "와")


def _cut(s):
    return str(s or "").rstrip(".").strip()


def _nounify(try_text):
    t = _cut(try_text)
    for a, b in (("해 보세요", "하기"), ("보세요", "보기"), ("세요", "기")):
        if t.endswith(a):
            t = t[:-len(a)] + b
            break
    return t


def _join(items, sep=" · "):
    return sep.join(str(x) for x in (items or []) if x)


# ---------------------------------------------------------------- 십성 그룹 5종 — 직설 표현
_GROUP_POWER = {
    "관성": "맡은 일을 끝까지 해내고 약속을 지키는 힘",
    "재성": "현실을 숫자와 결과로 바꾸는 힘",
    "식상": "생각을 말과 결과물로 꺼내는 힘",
    "비겁": "내 뜻을 세우고 동료와 함께 밀어붙이는 힘",
    "인성": "오래 배우고 정리해서 사람을 품는 힘",
}
_GROUP_RISK = {
    "관성": "책임을 혼자 떠안고 지치는 것",
    "재성": "결과와 계산에 매달려 주변을 피곤하게 만드는 것",
    "식상": "말이 먼저 나가 상대를 놀라게 하는 것",
    "비겁": "고집을 굽히지 않아 부딪히는 것",
    "인성": "생각만 오래 하다 실행이 늦어지는 것",
}
_GROUP_GAP = {
    "관성": "약속과 기준을 스스로 정해 두지 않으면 일정이 흐트러지기 쉬워요",
    "재성": "돈과 결과를 챙기는 눈이 약해 노력에 비해 남는 것이 적을 수 있어요",
    "식상": "배운 것을 밖으로 꺼내는 연습이 없으면 재능이 안에서만 맴돌아요",
    "비겁": "남에게 맞추기만 하다 정작 내 몫을 못 챙기기 쉬워요",
    "인성": "쉬며 채우는 시간을 놓치면 마음이 먼저 지쳐요",
}

# ---------------------------------------------------------------- 오행 — 많을 때
_ELEMENT_HIGH = {
    "木": "나무 기운이 많은 편이라 고집과 조급함이 앞서지 않게 속도를 늦춰요",
    "火": "불 기운이 많은 편이라 열이 오르면 쉬지 않고 몰아붙이기 쉬워요",
    "土": "흙 기운이 많은 편이라 생각이 무겁게 가라앉거나 소화가 더뎌지기 쉬워요",
    "金": "쇠 기운이 많은 편이라 긴장을 놓지 못해 몸과 마음이 굳기 쉬워요",
    "水": "물 기운이 많은 편이라 생각이 많아지고 몸이 차갑게 가라앉기 쉬워요",
}

# ---------------------------------------------------------------- 돈
_WEALTH = {
    "many": "돈이 들어오는 문이 여러 개 열리기 쉬워요. 기회가 보이면 크게 움직이지만 들어온 만큼 씀씀이도 커지니, 생활비 통장과 투자 통장을 나눠 두는 게 좋아요.",
    "some": "돈은 필요한 곳에 정확히 쓰는 편이고 한 번 잡으면 오래 들고 가요. 큰 지출 앞에서 하루만 더 따져 보면 새는 돈을 막을 수 있어요.",
    "none": "돈을 쫓기보다 필요한 만큼 벌어 알맞게 쓰는 편이에요. 수입이 들쭉날쭉하지 않게 저축을 자동으로 빠지게 해 두면 마음이 놓여요.",
}
_SPEND = {
    "hot": "벌 때는 한 번에 크게 몰아치고 쓸 때도 과감한 편이에요",
    "mid": "필요할 때 알맞게 쓰고, 큰돈은 한 번 생각한 뒤 움직여요",
    "cold": "한번 정한 지출은 아끼고 지키는 편이에요",
}

# ---------------------------------------------------------------- 연애 갈등
_TEMPO_CONFLICT = {
    "hot": "호감을 느끼면 바로 밀어붙여서, 상대가 속도를 맞추기 전에 지칠 수 있어요",
    "cold": "마음을 바로 표현하지 않아 상대가 '관심이 없는 건가' 하고 오해하기 쉬워요",
    "mid": "편안함에 기대어 표현을 아끼면 상대가 서운함을 쌓기 쉬워요",
}
_EXPR_CONFLICT = {
    "wet": "감정이 차오를 때는 표현도 같이 커지니, 화가 나면 한 박자 쉬었다 말해요",
    "dry": "말보다 행동으로 챙기다 보니 상대가 사랑한다는 말을 못 들어 서운할 수 있어요",
    "balanced": "표현과 챙김이 고르지만, 고마운 말은 한 번 더 해야 상대에게 닿아요",
}
_TEMPO_HEAD = {
    "hot": "호감이 오르면 바로 표현하는 편이에요",
    "cold": "마음을 열기까지 시간이 걸리지만 한번 열면 오래 곁에 둬요",
    "mid": "고른 온기로 편안한 사이를 만들어요",
}
_LOVE_NEED = {
    "관성": "책임과 약속을 중요하게 여겨, 만나면 진지하게 오래 가는 쪽을 원해요.",
    "비겁": "친구 같은 동반자를 원해, 편하게 놀 수 있는 사람에게 마음이 가요.",
    "인성": "이해받고 싶은 마음이 커서, 내 이야기를 끝까지 들어 주는 사람에게 끌려요.",
    "기타": "함께 맞춰 가는 편안함을 중시해, 무리하지 않는 거리감이 잘 맞아요.",
}
_LOVE_CONFLICT = {
    "관성": "약속과 책임을 앞세우다 지쳐서 상대에게도 같은 기준을 들이대는 순간이 조심할 장면이에요.",
    "비겁": "친구처럼 편해도 내 고집을 세우면 서로 물러서지 않아 다투기 쉬워요.",
    "인성": "이해받고 싶은 마음이 커서, 말없이 기다리다 혼자 서운해하기 쉬워요.",
    "기타": "편안함을 중시하다 표현을 아끼면 상대가 내 마음을 모른 채 지치기 쉬워요.",
}
# 캐릭터 대화 전용 문구 — v0.5.4.1부터 전부 친근한 존댓말(~해요/~예요/~하세요).
_LOVE_NEED_CHAT = {
    "관성": "책임과 약속을 중요하게 여겨서 진지하게 오래 가는 사람을 원해요",
    "비겁": "친구처럼 편하게 놀 수 있는 사람에게 마음이 가요",
    "인성": "네 이야기를 끝까지 들어 주는 사람에게 끌려요",
    "기타": "무리하지 않고 함께 맞춰 가는 편안함이 잘 맞아요",
}
_LOVE_CONFLICT_CHAT = {
    "관성": "약속과 책임을 앞세우다 지쳐서 상대에게도 같은 기준을 들이대는 순간이 조심할 장면이에요",
    "비겁": "친구처럼 편해도 네 고집을 세우면 서로 물러서지 않아 다투기 쉬워요",
    "인성": "이해받고 싶은 마음이 커서 말없이 기다리다 혼자 서운해하기 쉬워요",
    "기타": "편안함을 중시하다 표현을 아끼면 상대가 네 마음을 모른 채 지치기 쉬워요",
}
_HALF_CHAT = {
    "warm": "기운이 오르는 때니까 큰 결정은 하루 묻어 두고, 한 달에 한 번은 쉬는 주말을 비워 두세요.",
    "cool": "기운이 내려가는 때니까 작은 루틴과 충분한 잠으로 체력을 미리 채워 두세요.",
    "calm": "잔잔한 때니까 지금의 좋은 습관을 그대로 이어 가세요.",
    "mixed": "오르내림이 섞여 있으니까 일정에 여유를 두고 새 일은 하나씩만 벌여 보세요.",
}

_ELEMENT_KO_PLAIN = {"木": "나무", "火": "불", "土": "흙", "金": "쇠", "水": "물"}
_EL_CARE_FIX = {
    "木": "눈·목·옆구리 스트레칭",
    "火": "수면과 가슴 두근거림 관리",
    "土": "식사 시간과 소화 리듬",
    "金": "호흡과 피부 보습",
    "水": "수분 보충과 허리·하체 따뜻하게 하기",
}

# ---------------------------------------------------------------- 대화 칩 8개 (v0.5.4.1: 질문도 친근한 존댓말로 통일)
CHAT_CHIPS = (
    ("money", "올해 돈 흐름은 어때요?"),
    ("love", "연애 타이밍은 언제예요?"),
    ("job", "일 바꿀 때는 어떻게 해요?"),
    ("caution", "조심할 달은 언제예요?"),
    ("decade", "지금 10년은 어떤 때예요?"),
    ("strength", "제 강점은 뭐예요?"),
    ("people", "인간관계 팁 있어요?"),
    ("health", "올해 건강은 어때요?"),
)


def _top_bottom_counts(groups):
    counts = {g: groups[g]["t"] for g in groups}
    order = ["관성", "재성", "식상", "비겁", "인성"]
    top = max(counts.items(), key=lambda kv: (kv[1], -order.index(kv[0])))
    low = min(counts.items(), key=lambda kv: (kv[1], order.index(kv[0])))
    return top, low


def _wealth_cat(groups):
    wc = groups["재성"]["t"]
    return "many" if wc >= 3 else ("some" if wc >= 1 else "none")


def _love_need_key(groups):
    if groups["관성"]["t"] >= 3:
        return "관성"
    if groups["비겁"]["t"] >= 3:
        return "비겁"
    if groups["인성"]["t"] >= 3:
        return "인성"
    return "기타"


def _month_extremes(card_y):
    """2027 절기 월 중 기운이 가장 오르는 달 / 가장 내려가는 달 목록."""
    ms = card_y.get("months") or []
    if not ms:
        return [], []
    ordered = sorted(ms, key=lambda m: m.get("delta", 0.0))
    cool = [m for m in ordered if m.get("tone") == "cool"][:2]
    if not cool:
        cool = ordered[:1]
    warm = [m for m in reversed(ordered) if m.get("tone") == "warm"][:2]
    if not warm:
        warm = [ordered[-1]]
    return warm, cool


def _decode_cards(cards):
    out = {
        "cur_band": cards["decade"].get("current") or {},
        "nxt_band": cards["decade"].get("next"),
        "dir_label": cards["year2027"]["direction_label"],
        "dir": cards["year2027"]["direction"],
        "h1": cards["year2027"]["halves"][0],
        "h2": cards["year2027"]["halves"][1],
    }
    out["warm"], out["cool"] = _month_extremes(cards["year2027"])
    return out


def _most_band(modern):
    bands = modern["daeun_bands"]
    cnt = Counter(b["alias"] for b in bands)
    names = [b["alias"] for b in bands]
    alias = max(cnt.items(), key=lambda kv: (kv[1], -names.index(kv[0])))[0]
    return alias, cnt[alias]


# ---------------------------------------------------------------- v0.5.5.1 — 현대방 본문: 소설·무협지급 서사
# 규칙: 문단당 2~3문장 · 문단 55~220자 · 해요체(~요/죠) · 한자 0 · 금지어 0 · 단정 0.
# 좋은 구간은 화려하고 기세 넘치게, 안 좋은 구간은 에둘러 미화하지 않고 무겁게 경고한다.
_EP_GROUP_POWER = {
    "관성": "맡은 자리의 기둥이 되어 약속을 성벽처럼 지켜 내는 힘",
    "재성": "흐르는 돈과 기회를 숫자로 바꿔 손에 쥐는 힘",
    "식상": "머릿속 번개를 말과 결과물로 꺼내 판을 흔드는 힘",
    "비겁": "내 깃발을 세우고 동료와 어깨를 맞대어 밀고 나가는 힘",
    "인성": "오랜 수련으로 내공을 쌓아 사람과 판을 품는 힘",
}
_EP_GROUP_RISK = {
    "관성": "책임을 혼자 등에 지고 가다 허리가 꺾이는 것",
    "재성": "숫자와 결과에 눈이 뒤집혀 곁의 사람을 지치게 만드는 것",
    "식상": "말이 칼보다 먼저 날아가 상대의 가슴에 박히는 것",
    "비겁": "고집의 뿌리를 굽히지 않아 아군과 칼을 맞대는 것",
    "인성": "생각의 늪에 발이 묶여 실전의 불을 놓치는 것",
}
_EP_GROUP_GAP = {
    "관성": "약속과 기준을 스스로 세우지 않으면 진영이 흐트러지기 쉬워요",
    "재성": "돈과 결과를 챙기는 촉이 약해, 애써 판을 벌인 만큼 손에 남는 것이 적어요",
    "식상": "익힌 무예를 밖으로 펼치지 않으면 재능이 품 안에서만 식어요",
    "비겁": "남의 편에 서느라 정작 내 몫을 챙기지 못하기 쉬워요",
    "인성": "쉬며 내공을 채우는 틈을 놓치면 마음의 등불이 먼저 꺼져요",
}
_EP_ELEMENT_HIGH = {
    "木": "나무 기운이 뿌리처럼 깊게 뻗어 고집과 조급함이 먼저 앞서기 쉬워요",
    "火": "불 기운이 거세게 타오르니 열이 오르면 쉬지 않고 몰아붙이기 쉬워요",
    "土": "흙 기운이 두껍게 쌓여 생각이 무겁게 가라앉고 몸이 둔해지기 쉬워요",
    "金": "쇠 기운이 날카롭게 서려 긴장을 놓지 못해 몸과 마음이 굳어요",
    "水": "물 기운이 넘치니 생각만 깊어지고 몸이 차갑게 가라앉기 쉬워요",
}
_EP_WEALTH = {
    "many": "돈이 들어오는 문이 여러 개 열려요. 기회가 보이면 크게 베지만 들어온 만큼 씀씀이도 커지니, 생활비 금고와 투자 금고를 나눠 두세요.",
    "some": "돈은 필요한 곳에 정확히 꽂히고 한번 쥐면 오래 지녀요. 큰 지출 앞에서 하루만 더 벼르면 새는 돈을 막아요.",
    "none": "돈을 쫓기보다 필요한 만큼 벌어 알맞게 부려요. 수입이 들쭉날쭉하지 않게 저축을 자동으로 빼 두면 마음이 놓여요.",
}
_EP_SPEND = {
    "hot": "벌 때는 한 번에 크게 몰아치고 쓸 때도 불을 지르듯 과감해요",
    "mid": "필요할 때 알맞게 쓰고, 큰돈은 한 박자 재어 본 뒤 움직여요",
    "cold": "한번 정한 지출은 성벽처럼 지켜 내는 편이에요",
}
_EP_TEMPO_HEAD = {
    "hot": "호감이 오르면 불꽃처럼 바로 표현하는 편이에요",
    "cold": "마음을 열기까지 시간이 걸리지만 한번 열면 오래 곁에 둬요",
    "mid": "고른 온기로 편안한 성채를 만들어요",
}
_EP_TEMPO_CONFLICT = {
    "hot": "호감이 오르면 불길처럼 바로 밀어붙여서, 상대가 속도를 맞추기 전에 지쳐요",
    "cold": "마음을 바로 꺼내지 않아 상대는 관심이 없는 건가 하고 얼음장처럼 오해하기 쉬워요",
    "mid": "편안함에 기대어 표현을 아끼면 상대의 서운함이 소리 없이 쌓여요",
}
_EP_EXPR_CONFLICT = {
    "wet": "감정이 차오르면 표현도 강물처럼 불어나니, 화가 나면 한 박자 쉬었다 말해요",
    "dry": "말보다 행동으로 챙기다 보니 상대는 사랑한다는 말을 못 들어 서운해할 수 있어요",
    "balanced": "표현과 챙김이 고르지만, 고마운 말은 한 번 더 해야 상대의 가슴에 닿아요",
}
_EP_LOVE_NEED = {
    "관성": "책임과 약속을 성벽처럼 여겨, 만나면 진지하게 오래 가는 쪽을 원해요.",
    "비겁": "친구 같은 동반자를 원해, 편하게 어깨를 맞댈 수 있는 사람에게 마음이 가요.",
    "인성": "이해받고 싶은 마음이 커서, 내 이야기를 끝까지 들어 주는 사람에게 끌려요.",
    "기타": "함께 맞춰 가는 편안함을 중시해, 무리하지 않는 거리감이 잘 맞아요.",
}
_EP_LOVE_CONFLICT = {
    "관성": "약속과 책임을 앞세우다 지쳐 상대에게도 같은 잣대를 들이대는 순간이 칼날이 돼요.",
    "비겁": "친구처럼 편해도 내 고집을 세우면 서로 물러서지 않아 정면으로 부딪혀요.",
    "인성": "이해받고 싶은 마음이 커서, 말없이 기다리다 혼자 서운해하기 쉬워요.",
    "기타": "편안함을 중시하다 표현을 아끼면 상대가 내 마음을 모른 채 지쳐요.",
}


def _identity_ed(c, a, dm, tl, hl, strength, T):
    head = "'%s'%s '%s'%s 쥔 명검, 경계할 것은 '%s' 하나예요" % (
        a["strengths"][0], _gwa(a["strengths"][0]), a["strengths"][1], _i(a["strengths"][1]), a["caution"])
    p1 = "타고난 뼈대는 '%s'이라는 명검의 날이에요. %s 그 예리한 칼끝이 어둠 속 작은 틈을 먼저 찾아내죠." % (
        dm["keyword"], _cut(dm["gift"]) + ".")
    p2 = "타고난 기운은 %s에 %s 결이에요. 처음 마주치는 이들은 %s, 판을 열 때는 %s." % (
        T["TEMP_LEVEL_KO"][tl], T["HUM_LEVEL_KO"][hl], _cut(dm["surface"]), _cut(a["life"]["work"]["conclusion"]))
    p3 = "가장 큰 무기는 '%s'%s '%s', 발목을 노리는 약점은 '%s'이에요. %s 그 약점이 고개를 들기 전에 먼저 손을 써 두세요." % (
        a["strengths"][0], _gwa(a["strengths"][0]), a["strengths"][1], a["caution"],
        _cut(T["STRENGTH_SENTENCE"].get(strength, T["STRENGTH_SENTENCE"]["중화"])) + ".")
    return {"headline": head, "paragraphs": [p1, p2, p3], "closing": "오늘 뽑을 검 한 자루 — " + _cut(a["life"]["work"]["try"]) + "."}


def _personality_ed(c, a, dm, grades, T, main_tg, second_tg, strength):
    inside_word = T["TG"][main_tg]["inside_word"]
    inside_short = inside_word.rstrip(".")
    if len(inside_short) > 30:
        inside_short = inside_short[:29].rstrip() + "…"
    surface_short = dm["surface"].split("쪽이")[0].strip().rstrip(",")
    head = "겉은 %s, 속은 %s" % (surface_short, inside_short)
    if second_tg and second_tg != main_tg:
        p1 = "겉으로는 %s, 속으로는 '%s'%s 숨 쉬고 있어요. 그 아래 '%s'도 깊은 뿌리로 박혀 있죠." % (
            _cut(dm["surface"]), inside_short, _josa(inside_short, "이", "가"), T["TG"][second_tg]["short"])
    else:
        p1 = "겉으로는 %s, 속으로는 '%s'%s 숨 쉬고 있어요. %s" % (
            _cut(dm["surface"]), inside_short, _josa(inside_short, "이", "가"),
            _cut(T["STRENGTH_SENTENCE"].get(strength, T["STRENGTH_SENTENCE"]["중화"])) + ".")
    top, low = _top_bottom_counts(grades)
    gt, gl = T["GROUP"][top[0]], T["GROUP"][low[0]]
    p2 = "사람들 앞에서는 %s 기운이 글자 %d개로 가장 강하게 빛나요. %s 반대로 %s 쪽은 %d개로 얇아 %s." % (
        gt["type"], top[1], gt["social"].split(". ")[0].rstrip("."), gl["type"], low[1], _EP_GROUP_GAP[low[0]])
    p3 = "이 기운이 과불처럼 넘쳐흐를 때의 징조는 '%s'이에요. 그래서 %s. 기분이 상한 일이 생기면 칼을 바로 빼지 말고 하루 뒤에 한 줄로 정리해서 말해 보세요." % (
        _EP_GROUP_RISK[top[0]], _cut(gt["action"][1]))
    return {"headline": head, "paragraphs": [p1, p2, p3], "closing": "오늘의 한 수 — " + _cut(gt["action"][1]) + "."}


def _work_money_ed(c, a, dm, grades, strength, tl, hl, T):
    top, low = _top_bottom_counts(grades)
    gt, gl = T["GROUP"][top[0]], T["GROUP"][low[0]]
    cat = _wealth_cat(grades)
    style = c["tag"]["text"]
    head = "일은 %s 방식으로 판을 키우고, 돈은 '%s' 쪽으로 흘러요" % (gt["type"], style)
    p1 = "%s 기운이 글자 %d개로 가장 두터워 %s, %s. 실제로는 %s." % (
        gt["type"], top[1], _cut(gt["work"]),
        _cut(T["STRENGTH_WORK"].get(strength, T["STRENGTH_WORK"]["중화"])), _cut(a["life"]["work"]["scene"]))
    p2 = "%s. %s" % (_EP_SPEND[tl], _EP_WEALTH[cat])
    p3 = "돈이 새는 틈은 %s 쪽 기운이 가장 얇다는 데 있어요 — %s. 고민될 땐 %s." % (
        gl["type"], _EP_GROUP_GAP[low[0]], _cut(a["life"]["money"]["try"]))
    return {"headline": head, "paragraphs": [p1, p2, p3], "closing": "주머니의 자물쇠 — " + _cut(a["life"]["money"]["try"]) + "."}


def _love_ed(c, a, dm, grades, tl, hl, lv, T):
    head = "%s — %s" % (lv["style"], _EP_TEMPO_HEAD[tl])
    need_key = _love_need_key(grades)
    p1 = "인연의 불꽃이 처음 튈 때는 %s, %s. %s." % (
        _cut(lv["dating"]), _EP_TEMPO_HEAD[tl], _cut(T["EXPR"][hl]))
    p2 = "마음이 가는 상대에게 바라는 건 분명해요 — %s 갈등이 생기면 %s, 또 %s. %s." % (
        _EP_LOVE_NEED[need_key], _cut(_EP_LOVE_CONFLICT[need_key]), _EP_TEMPO_CONFLICT[tl], _cut(_EP_EXPR_CONFLICT[hl]))
    p3 = "이 칼날만 피하면 돼요 — %s. 혼인 뒤에는 %s." % (
        _cut(a["life"]["love"]["try"]), _cut(lv["marriage"]))
    return {"headline": head, "paragraphs": [p1, p2, p3], "closing": "인연의 주문 — " + _cut(a["life"]["love"]["try"]) + "."}


def _health_ed(c, a, dm, five, low_el, high_el, born_season, strength, T):
    blocks = {b["tag"]: b["text"] for b in (c.get("blocks") or [])}
    rhythm = _cut(blocks.get("컨디션 리듬", ""))
    head = "몸의 등불은 '%s' 기운 — %s" % (T["ELEMENT_KO"][low_el], c["big_line"])
    care_fix = _EL_CARE_FIX[low_el]
    p1 = "태어난 계절은 %s, 여덟 글자에서 %s 기운이 %d개로 가장 얇고 %s 기운이 %d개로 가장 두터워요. 그래서 %s 쪽으로 등불을 밝히고, 넘치는 %s 기운이 한쪽으로 쏠리지 않게 고삐를 잡아요." % (
        born_season, T["ELEMENT_KO"][low_el], five[low_el], T["ELEMENT_KO"][high_el], five[high_el], care_fix, T["ELEMENT_KO"][high_el])
    p2 = "가장 얇은 %s 기운을 채우려면 %s%s 챙기고, 반대로 %s. %s." % (
        T["ELEMENT_KO"][low_el], care_fix, _eul(care_fix), _cut(_EP_ELEMENT_HIGH[high_el]), _cut(a["life"]["body"]["conclusion"]))
    p3 = "컨디션의 파도는 이래요 — %s. 일이 몰리면 %s, 오늘부터는 %s." % (
        rhythm, _cut(a["life"]["body"]["scene"]), _cut(a["life"]["body"]["try"]))
    return {"headline": head, "paragraphs": [p1, p2, p3], "closing": "몸의 등불 지키기 — " + _cut(a["life"]["body"]["try"]) + "."}


def _decade_ed(c, modern, T):
    cur = c.get("current") or {}
    nxt = c.get("next")
    most_alias, most_n = _most_band(modern)
    head = "%s번째 10년, 만 %s~%s세 — '%s'의 기세가 몰아치는 구간이에요" % (
        cur.get("index"), cur.get("start_age_man"), cur.get("end_age_man"), cur.get("alias"))
    p1 = "지금은 만 %s~%s세, %s~%s 구간이에요 — '%s'의 기세가 몰아쳐요. 이 구간에서 칼을 쥘 곳은 %s, 조심할 곳은 %s이에요." % (
        cur.get("start_age_man"), cur.get("end_age_man"), str(cur.get("start_date", ""))[:4], str(cur.get("end_date", ""))[:4],
        cur.get("alias"), _join(cur.get("strengths"), ", "), cur.get("caution"))
    if nxt:
        p2 = "다음 10년은 만 %s~%s세, '%s' 쪽으로 판이 바뀌어요. %s 다음 구간이 열리기 전에 지금 구간의 '%s'%s 미리 덜어 두면 전환이 순탄해요." % (
            nxt.get("start_age_man"), nxt.get("end_age_man"), nxt.get("alias"), _cut(c["lines"][1]) + ".",
            nxt.get("caution"), _eul(nxt.get("caution")))
    else:
        p2 = "이 흐름이 마지막 구간이라 다음 변화가 없어요. 남은 기간에는 '%s'%s 꾸준히 챙기면 돼요." % (cur.get("caution"), _eul(cur.get("caution")))
    p3 = "열 구간 가운데 '%s' 흐름이 %d번으로 가장 자주 찾아와요. %s. 10년이 바뀌는 해에는 일자리·집·관계 중 하나만 크게 바꾸고 나머지는 지켜 내세요." % (
        most_alias, most_n, _cut(c.get("arc_summary", "")))
    return {"headline": head, "paragraphs": [p1, p2, p3], "closing": "구간의 깃발 — " + _cut(c["tip"]["text"]) + "."}


def _year2027_ed(c, a, dm, T):
    head = "%s — 판을 가르는 한 해" % c["big_line"]
    h1, h2 = c["halves"][0], c["halves"][1]
    seasons = c["seasons"]
    warm, cool = _month_extremes(c)
    p1 = "새해의 문은 첫 절기 입춘(%s)에 열려요. 2027년은 '%s'%s '%s'%s 당신의 판에 함께 들어오는 해이자, %s번째 10년 위에서 흐르는 해예요." % (
        c.get("ichun_label"), c.get("tg_stem"), _gwa(c.get("tg_stem")), c.get("tg_branch"),
        _josa(c.get("tg_branch"), "이", "가"), c.get("decade_no"))
    p2 = "상반기(%s)는 '%s' 흐름이 가장 자주 지나가요. %s — %s. 봄에는 '%s', 여름에는 '%s' 쪽이에요." % (
        h1["range"], h1["alias"], _cut(h1["text"]), _cut(h1["advice"]), seasons[0]["alias"], seasons[1]["alias"])
    cool_txt = ", ".join("%s(%s)" % (m["from_label"], m["alias"]) for m in cool)
    warm_txt = ", ".join("%s(%s)" % (m["from_label"], m["alias"]) for m in warm)
    p3 = "하반기(%s)는 '%s' 흐름이 중심이에요. %s 가을에는 '%s', 겨울에는 '%s' 쪽이고, 기세는 %s에 몰고 %s에는 큰 결정을 미뤄 두세요." % (
        h2["range"], h2["alias"], _cut(h2["advice"]),
        seasons[2]["alias"], seasons[3]["alias"], warm_txt, cool_txt)
    return {"headline": head, "paragraphs": [p1, p2, p3], "closing": "한 해의 깃발 — " + _cut(c["tip"]["text"]) + "."}


def _actions_ed(c, a, dm, T):
    it = c["items"]
    head = "판을 뒤집는 세 개의 부적, 오늘은 하나면 충분해요"
    p1 = "거창한 목표보다 매일 반복하는 한 수가 오래 남아요. 아래 세 가지는 '%s' 기운과 지금의 생활 리듬에서 뽑아 올린 비전이에요." % dm["keyword"]
    p2 = "첫째, '%s' — %s, %s. 둘째, '%s' — %s, %s." % (
        it[0]["title"], _cut(it[0]["why"]), _cut(it[0]["how"]), it[1]["title"], _cut(it[1]["why"]), _cut(it[1]["how"]))
    p3 = "셋째, '%s' — %s, %s. 셋 다 한 번에 시작하지 말고 오늘은 하나만 골라 휘둘러 보세요. 일주일 뒤에 가장 편했던 하나를 남기면 그게 당신의 무기가 돼요." % (
        it[2]["title"], _cut(it[2]["why"]), _cut(it[2]["how"]))
    return {"headline": head, "paragraphs": [p1, p2, p3], "closing": ""}


# ---------------------------------------------------------------- 공개 빌더
def build_editorial(receipt, modern, cards, T):
    dm_stem = receipt["pillars"]["day"]["stem"]
    dm = T["DM"][dm_stem]
    cls = modern["climate"]
    tl, hl = cls["temperature_level"], cls["humidity_level"]
    aid = cls["climate_alias_id"]
    a = ALIASES[aid]
    gc = receipt["element_flags"]["group_counts"]
    groups = {g: {"t": int((gc.get(g) or {}).get("total") or 0)} for g in ("관성", "재성", "식상", "비겁", "인성")}
    strength = (receipt.get("three_axes") or {}).get("eokbu", {}).get("strength") or receipt["root_map"]["day_master"].get("root_strength") or "중화"
    if strength not in T["STRENGTH_SENTENCE"]:
        strength = "중화"
    five = {el: int((((receipt["element_flags"]["five_elements"]["counts"].get(el) or {}).get("total")) or 0))
            for el in ("木", "火", "土", "金", "水")}
    low_el = min(five.items(), key=lambda kv: (kv[1], list(five).index(kv[0])))[0]
    high_el = max(five.items(), key=lambda kv: (kv[1], -list(five).index(kv[0])))[0]
    month = receipt["pillars"]["month"]
    born_season = T["BORN_SEASON"].get(month.get("branch_season") or "", "계절")
    lv = T["LOVE_OF"](cards["love"])

    day_hs = receipt["hidden_stems"]["by_pillar"]["day"]["hidden"]
    main_tg = day_hs[-1]["ten_god"]
    second_tg = day_hs[-2]["ten_god"] if len(day_hs) >= 2 else None
    ed = {
        "identity": _identity_ed(cards["identity"], a, dm, tl, hl, strength, T),
        "personality": _personality_ed(cards["personality"], a, dm, groups, T, main_tg, second_tg, strength),
        "work_money": _work_money_ed(cards["work_money"], a, dm, groups, strength, tl, hl, T),
        "love": _love_ed(cards["love"], a, dm, groups, tl, hl, lv, T),
        "health": _health_ed(cards["health"], a, dm, five, low_el, high_el, born_season, strength, T),
        "decade": _decade_ed(cards["decade"], modern, T),
        "year2027": _year2027_ed(cards["year2027"], a, dm, T),
        "actions": _actions_ed(cards["actions"], a, dm, T),
    }

    idc = cards["identity"]
    z = idc["zodiac"]
    cur = cards["decade"]["current"]
    tal = {
        "brand": "사주날씨",
        "name": a["name"],
        "nickname": idc["nickname"],
        "one_line": "%s%s %s이 무기인 사람" % (a["strengths"][0], _gwa(a["strengths"][0]), a["strengths"][1]),
        # v0.5.5.5 — 띠(출생 연도)와 날씨 유형(사주 여덟 글자의 온도·습도)은 별개 축이므로 한 줄에 섞지 않는다.
        "symbol_line": "%s · %s — 사주 여덟 글자의 온도·습도" % (
            cls.get("temperature_level_label") or T["TEMP_LEVEL_LABEL"][tl],
            cls.get("humidity_level_label") or T["HUM_LEVEL_LABEL"][hl]),
        "year_label": z.get("year_label") or ("%s년생" % z.get("saju_year")),
        "zodiac": {"key": z["key"], "name": z["name"], "animal": z["animal"], "img": z["img"], "loop": "assets/zodiac/loop/%s.mp4" % z["key"], "poster": z["img"]},
        "strengths": list(a["strengths"]),
        "caution": a["caution"],
        "now_line": "지금 %d번째 10년 · %s (%s~%s세)" % (cur["index"], cur["alias"], cur["start_age_man"], cur["end_age_man"]),
        "elements_line": " · ".join("%s %d" % (_ELEMENT_KO_PLAIN[el], five[el]) for el in ("木", "火", "土", "金", "水")),
        "strength_line": T["STRENGTH_SENTENCE"].get(strength, T["STRENGTH_SENTENCE"]["중화"]),
        "anchor": T["ANCHOR_NO"](receipt),
    }
    return {"cards": ed, "talisman": tal}


def _two(items):
    items = list(items or [])
    if not items:
        return ""
    if len(items) == 1:
        return "'%s'" % items[0]
    return "'%s'%s '%s'" % (items[0], _gwa(items[0]), items[1])


def _pair_label(ms, key="from_label"):
    """월 두 개를 'A과 B' 꼴로."""
    if not ms:
        return "이맘때"
    a = ms[0].get(key, "")
    if len(ms) == 1:
        return a
    b = ms[1].get(key, "")
    return "%s%s %s" % (a, _gwa(a), b)


def build_chat(receipt, modern, cards, tal, T):
    cls = modern["climate"]
    tl, hl = cls["temperature_level"], cls["humidity_level"]
    aid = cls["climate_alias_id"]
    a = ALIASES[aid]
    gc = receipt["element_flags"]["group_counts"]
    groups = {g: {"t": int((gc.get(g) or {}).get("total") or 0)} for g in ("관성", "재성", "식상", "비겁", "인성")}
    top, low = _top_bottom_counts(groups)
    gt, gl = T["GROUP"][top[0]], T["GROUP"][low[0]]
    strength = (receipt.get("three_axes") or {}).get("eokbu", {}).get("strength") or receipt["root_map"]["day_master"].get("root_strength") or "중화"
    if strength not in T["STRENGTH_SENTENCE"]:
        strength = "중화"
    dec = _decode_cards(cards)
    cur, nxt = dec["cur_band"], dec["nxt_band"]
    warm, cool = dec["warm"], dec["cool"]
    warm_txt = _pair_label(warm)
    cool_txt = _pair_label(cool)
    cool_alias = cool[0]["alias"] if cool else "잔잔한 흐름"
    y = cards["year2027"]
    year_lab = y["year_label"]
    lv = T["LOVE_OF"](cards["love"])
    cat = _wealth_cat(groups)
    five = {el: int((((receipt["element_flags"]["five_elements"]["counts"].get(el) or {}).get("total")) or 0))
            for el in ("木", "火", "土", "金", "水")}
    low_el = min(five.items(), key=lambda kv: (kv[1], list(five).index(kv[0])))[0]
    high_el = max(five.items(), key=lambda kv: (kv[1], -list(five).index(kv[0])))[0]
    born_season = T["BORN_SEASON"].get(receipt["pillars"]["month"].get("branch_season") or "", "계절")
    animal = tal["zodiac"]["animal"]
    char_name = "%s 수호신" % animal
    greeting = "안녕하세요, 저는 네 부적 카드에 사는 %s 수호신이에요. 궁금한 걸 아래 질문에서 골라 보세요. 답은 모두 네 여덟 글자 계산 결과로 미리 만든 거예요." % animal
    need_key = _love_need_key(groups)
    h1_tone = dec["h1"].get("tone", "calm")
    h2_tone = dec["h2"].get("tone", "calm")
    coin = "2026"  # 기준 해 표기 없이 중립적으로 쓴다

    # v0.5.4.1: 캐릭터 대화는 인사·칩·답변 모두 친근한 존댓말(~해요/~예요/~하세요)로 100% 통일.
    # 문장 종결은 반드시 '요'/'죠'로 끝난다(테스트 test_editorial_v054 가 전수 검출).
    answers = {}
    answers["money"] = {
        "lead": "%s%s 돈이 이렇게 흘러요." % (year_lab, _josa(year_lab, "은", "는")),
        "paragraphs": [
            "%s%s. 큰 결정은 한 박자 두고 움직이는 게 좋아요. 네 돈 버는 결은 '%s' 쪽이고, %s" % (
                dec["dir_label"], _josa(dec["dir_label"], "이에요", "예요"),
                cards["work_money"]["tag"]["text"], _WEALTH[cat]),
            "%s. 올해 기운이 가장 오르는 달은 %s%s. 큰 지출이나 계약은 이맘때 잡고, %s에는 지갑을 닫아 두는 게 좋아요." % (
                _cut(_SPEND[tl]), warm_txt, _josa(warm_txt, "이에요", "예요"), cool_txt),
        ],
    }
    answers["love"] = {
        "lead": "연애는 '%s' 쪽으로 흘러요." % lv["style"],
        "paragraphs": [
            "%s. %s. %s 상대에게 바라는 마음은 분명한 편이에요." % (
                _cut(lv["dating"]), _cut(T["TEMPO"][tl]["text"]), _LOVE_NEED_CHAT[need_key] + "."),
            "갈등이 생기면 %s. %s. 올해는 %s에 사람 만나는 자리를 잡아 보세요. %s" % (
                _LOVE_CONFLICT_CHAT[need_key], _cut(T["TEMPO_CONFLICT"][tl]),
                warm_txt, _HALF_CHAT[h1_tone]),
        ],
    }
    answers["job"] = {
        "lead": "일을 바꿀지는 '지금 구간'과 '오르는 달'을 같이 봐요.",
        "paragraphs": [
            "%s 기운이 가장 많아요. %s. 지금은 '%s' 구간이라 %s%s 살리는 자리가 맞아요." % (
                gt["type"], _cut(gt["work"]), cur["alias"],
                _join(cur.get("strengths"), ", "), _eul(_join(cur.get("strengths"), ", "))),
            "옮긴다면 %s에 지원하고 면접을 보세요. %s에는 조건이 마음에 안 들어도 급하게 사인하지 말고 하루 더 확인하세요. %s" % (
                warm_txt, cool_txt, _HALF_CHAT[h2_tone]),
        ],
    }
    answers["caution"] = {
        "lead": "조심할 달은 %s%s" % (cool_txt, _josa(cool_txt, "이에요.", "예요.")),
        "paragraphs": [
            "이맘때는 '%s' 흐름이 겹쳐서 기운이 내려가요. 지금 %d번째 10년 구간이라 네 경우 '%s'%s 커지는 것에 특히 조심하시고, 일정을 꽉 채우거나 큰돈을 쓰기보다 하루에 한 가지씩만 줄여 보세요." % (
                cool_alias, cur["index"], a["caution"], _i(a["caution"])),
            "대신 %s에는 기운이 오르는 때예요. '%s'%s 살리는 미팅, 계약, 발표를 이쪽으로 몰아 두면 훨씬 편해요. %s" % (
                warm_txt, a["strengths"][0], _eul(a["strengths"][0]), _HALF_CHAT[h1_tone]),
        ],
    }
    answers["decade"] = {
        "lead": "지금은 %d번째 10년, 만 %s~%s세예요." % (cur["index"], cur["start_age_man"], cur["end_age_man"]),
        "paragraphs": [
            "'%s' 구간이에요. 지금은 %s%s 살리는 쪽으로 움직이면 돼요." % (
                cur["alias"], _two(cur.get("strengths") or ["무기"]), _eul((cur.get("strengths") or ["방향"])[-1])),
            ("다음 10년은 만 %s~%s세에 '%s'%s 바뀌어요. 그때는 '%s'%s 미리 줄여 두면 전환이 편해요." % (
                nxt["start_age_man"], nxt["end_age_man"], nxt["alias"], _josa(nxt["alias"], "으로", "로"),
                nxt.get("caution"), _eul(nxt.get("caution"))))
            if nxt else "마지막 구간이라 다음 변화는 없어요. 남은 기간에는 '%s'%s 꾸준히 챙기면 돼요." % (cur.get("caution"), _eul(cur.get("caution"))),
        ],
    }
    answers["strength"] = {
        "lead": "네 가장 큰 무기는 '%s'%s '%s'%s" % (
            a["strengths"][0], _gwa(a["strengths"][0]), a["strengths"][1], _josa(a["strengths"][1], "이에요.", "예요.")),
        "paragraphs": [
            "%s 기운이 글자 %d개로 가장 많아서 %s%s 앞세우는 사람이에요. %s" % (
                gt["type"], top[1], _GROUP_POWER[top[0]], _eul(_GROUP_POWER[top[0]]),
                _cut(T["STRENGTH_SENTENCE"].get(strength, "")) + "."),
            "이걸 일에서 쓰면 %s. 다만 힘을 빼야 할 곳은 '%s'%s. %s" % (
                _cut(gt["work"]), a["caution"], _josa(a["caution"], "이에요", "예요"),
                _cut(a["life"]["work"]["try"]) + "."),
        ],
    }
    answers["people"] = {
        "lead": "사람 사이에선 '%s' 기운이 제일 세게 나와요." % gt["type"],
        "paragraphs": [
            "%s. 반대로 %s 쪽은 약해서 %s." % (_cut(gt["social"]), gl["type"], _GROUP_GAP[low[0]]),
            "그래서 %s. 말이 세게 나갈 것 같으면 숨을 한 번 쉬고, '%s'%s '%s'%s 의식적으로 챙겨 보세요." % (
                _cut(gt["action"][1]), gl["type"], _gwa(gl["type"]), a["strengths"][0], _eul(a["strengths"][0])),
        ],
    }
    answers["health"] = {
        "lead": "올해 몸은 '%s 기운'을 제일 먼저 챙겨요." % T["ELEMENT_KO"][low_el],
        "paragraphs": [
            "태어난 계절은 %s이고, %s 기운이 %d개로 가장 적어요. %s%s 챙겨요. 반대로 %s." % (
                born_season, T["ELEMENT_KO"][low_el], five[low_el],
                _EL_CARE_FIX[low_el], _eul(_EL_CARE_FIX[low_el]), _cut(_ELEMENT_HIGH[high_el])),
            "%s에는 일정을 조금 비워 두고, '%s'%s 매일 반복해 보세요. %s." % (
                cool_txt, _nounify(a["life"]["body"]["try"]), _eul(_nounify(a["life"]["body"]["try"])),
                _cut(cards["health"]["tip"]["text"])),
        ],
    }

    return {
        "character": {"name": char_name, "animal": animal, "img": tal["zodiac"]["img"]},
        "greeting": greeting,
        "chips": [{"id": cid, "label": lab} for cid, lab in CHAT_CHIPS],
        "answers": answers,
        "free_note": "지금 보이는 답은 AI가 새로 만드는 말이 아니라 이 사주 계산 결과로 미리 만든 8개 답이에요. AI 자유 질문은 곧 오픈해요.",
    }


def build_daily(receipt, modern, cards, tal, T):
    cls = modern["climate"]
    aid = cls["climate_alias_id"]
    a = ALIASES[aid]
    gc = receipt["element_flags"]["group_counts"]
    groups = {g: {"t": int((gc.get(g) or {}).get("total") or 0)} for g in ("관성", "재성", "식상", "비겁", "인성")}
    top, low = _top_bottom_counts(groups)
    gt, gl = T["GROUP"][top[0]], T["GROUP"][low[0]]
    cur = cards["decade"]["current"]
    y = cards["year2027"]
    dec = _decode_cards(cards)
    warm_txt = dec["warm"][0]["from_label"]
    cool_txt = dec["cool"][0]["from_label"]
    return [
        {"day": 0, "title": "오늘은 하나만", "text": "욕심내지 말고 '%s' 한 가지만 끝내 봐. %s" % (a["strengths"][0], _cut(a["life"]["work"]["try"]) + ".")},
        {"day": 1, "title": "지갑을 잠깐", "text": "오늘은 큰 지출을 하루 미뤄 봐. %s" % (_cut(a["life"]["money"]["try"]) + ".")},
        {"day": 2, "title": "말의 온도", "text": "'%s' 기운이 강한 날이야. %s" % (gt["type"], _cut(gt["action"][1]) + ".")},
        {"day": 3, "title": "몸을 먼저", "text": "컨디션은 '%s'. %s" % (_cut(cards["health"]["big_line"]), _cut(a["life"]["body"]["try"]) + ".")},
        {"day": 4, "title": "고마운 한마디", "text": "가까운 사람에게 고마운 말 한 번 건네 봐. %s" % (_cut(a["life"]["love"]["try"]) + ".")},
        {"day": 5, "title": "지금 구간의 무기", "text": "지금은 '%s' 구간이야. 오늘은 %s을 일에 한 번 써 봐." % (cur["alias"], _join(cur.get("strengths"), ", "))},
        {"day": 6, "title": "이번 주 타이밍", "text": "기운이 오르는 건 %s, 내려가는 건 %s%s. %s" % (warm_txt, cool_txt, _josa(cool_txt, "이야", "야"), _cut(y["tip"]["text"]) + ".")},
    ]


__all__ = ["MODULE_VERSION", "CHAT_CHIPS", "build_editorial", "build_chat", "build_daily"]
