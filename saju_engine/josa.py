# -*- coding: utf-8 -*-
"""v0.5.5.10 — 한글·한자 음 기반 조사 자동 보정 헬퍼.

왜 추가했나
-----------
화면 문장이 `보석(신)와`, `단단한 쇠(경)와`, `(偏燥)이`, `(조후)은`, `힘예요`,
`촉촉한예요`, `따뜻한 쪽 쪽으로`처럼 조사가 틀리던 문제를 모듈마다 따로 만든
간이 함수(마지막 글자가 한글이 아니면 무조건 '와/이/은')가 놓쳤다.

규칙
----
- 괄호로 끝나는 말(`보석(신)`, `땅 글자(지장간)`)은 **괄호 안의 마지막 글자**를 읽는다.
- 한자는 한국식 읽기(`_HANJA_READ`)로 바꿔 받침을 본다 — 辛→신(ㄴ), 巳→사(없음), 木→목(ㄱ) …
- 숫자는 한국식 읽기(0 영, 1 일 …)로 받침을 본다.
- 은/는 · 이/가 · 을/를 · 과/와 · 으로/로 · 이에요/예요 를 정확히 고른다.
- `fix_text()`는 생성된 문장에서 명백히 틀린 조사만 바로잡는다.
"""
import re

MODULE_VERSION = "v0.5.5.10"

# 간지 22자 + 오행 5자 + 화면 문장에 자주 쓰는 한자(명리 표지·품사)
_HANJA_READ = {
    "甲": "갑", "乙": "을", "丙": "병", "丁": "정", "戊": "무", "己": "기", "庚": "경", "辛": "신", "壬": "임", "癸": "계",
    "子": "자", "丑": "축", "寅": "인", "卯": "묘", "辰": "진", "巳": "사", "午": "오", "未": "미", "申": "신", "酉": "유", "戌": "술", "亥": "해",
    "木": "목", "火": "화", "土": "토", "金": "금", "水": "수",
    "沖": "충", "冲": "충", "合": "합", "害": "해", "刑": "형", "六": "육", "三": "삼", "會": "회", "天": "천", "干": "간", "自": "자", "相": "상",
    "旺": "왕", "弱": "약", "陰": "음", "陽": "양", "日": "일", "月": "월", "年": "년", "時": "시", "支": "지", "藏": "장", "運": "운", "歲": "세",
    "格": "격", "局": "국", "方": "방", "專": "전", "用": "용", "次": "차", "先": "선", "後": "후", "上": "상", "命": "명", "多": "다", "少": "소",
    "無": "무", "有": "유", "大": "대", "小": "소", "富": "부", "貴": "귀", "極": "극", "寒": "한", "暖": "난", "燥": "조", "濕": "습", "偏": "편",
    "中": "중", "和": "화", "過": "과", "熱": "열", "庫": "고", "祿": "록", "局": "국", "氣": "기", "節": "절", "調": "조", "候": "후",
    "抑": "억", "扶": "부", "通": "통", "根": "근", "透": "투", "強": "강", "實": "실", "虛": "허", "地": "지", "司": "사", "令": "령",
    "建": "건", "敗": "패", "成": "성", "從": "종", "化": "화", "順": "순", "逆": "역", "進": "진", "退": "퇴",
}
_DIGIT_READ = {str(i): r for i, r in enumerate("영 일 이 삼 사 오 육 칠 팔 구".split())}
_ALPHA_READ = {"a": "에이", "b": "비", "c": "시", "d": "디", "e": "이", "f": "에프", "g": "지", "h": "에이치",
               "i": "아이", "j": "제이", "k": "케이", "l": "엘", "m": "엠", "n": "엔", "o": "오", "p": "피",
               "q": "큐", "r": "알", "s": "에스", "t": "티", "u": "유", "v": "브이", "w": "더블유", "x": "엑스", "y": "와이", "z": "제트"}

_CLOSE = {")": "(", "]": "[", "}": "{", "」": "「", "』": "『", "”": "“", "’": "‘", '"': '"', "'": "'"}
_TRAIL = " \t\r\n.,!?~·…—-”’」』)]}"


def _strip_tail(w: str) -> str:
    w = str(w or "").strip()
    while w and w[-1] in _TRAIL and w[-1] not in _CLOSE:
        w = w[:-1].rstrip()
    return w


def last_reading(word) -> str:
    """말의 마지막 '읽히는 글자' — 설명용 괄호로 끝나면 괄호 앞 머리말을 먼저 본다.

    예) '땅 글자(지장간)' → 머리말 '글자' → '자'
        '巳(사)' → 머리말 한자 巳 → '사'
        '(偏寒)' → 머리말이 없으니 괄호 안 '한'
    """
    w = _strip_tail(word)
    if not w:
        return ""
    for _ in range(4):
        w = _strip_tail(w)
        if not w:
            return ""
        ch = w[-1]
        if ch in _CLOSE:
            op = _CLOSE[ch]
            idx = w.rfind(op)
            if idx >= 0:
                head = w[:idx].strip()
                inner = w[idx + 1:-1].strip()
                # 한 글자 괄호('巳(사)', '보석(신)', '쇠(경)')는 앞 한자의 읽기이므로 안쪽 음을 읽고,
                # 여러 글자 설명 괄호('글자(천간)', '균형(조후)')는 괄호 앞 머리말의 받침을 읽는다.
                if len(re.sub(r"\s+", "", inner)) == 1:
                    return last_reading_char(inner)
                cand = last_reading_char(head) if head else ""
                if cand:
                    return cand
                w = inner
                continue
        break
    return last_reading_char(w)


def last_reading_char(w):
    w = str(w or "").strip()
    if not w:
        return ""
    ch = w[-1]
    if ch in _HANJA_READ:
        return _HANJA_READ[ch]
    if ch.isdigit():
        return _DIGIT_READ.get(ch, "")
    if "a" <= ch.lower() <= "z":
        return _ALPHA_READ.get(ch.lower(), "")
    return ch


def has_batchim(word) -> bool:
    """마지막 읽히는 글자에 받침이 있는가."""
    r = last_reading(word)
    if not r:
        return False
    ch = r[-1]
    if "가" <= ch <= "힣":
        return (ord(ch) - 0xAC00) % 28 != 0
    if ch in _HANJA_READ:  # 사전에 없는 한자가 읽기 없이 남은 경우
        r2 = _HANJA_READ[ch]
        return (ord(r2) - 0xAC00) % 28 != 0 if "가" <= r2 <= "힣" else False
    return False


def eun(word):
    return "은" if has_batchim(word) else "는"


def i(word):
    return "이" if has_batchim(word) else "가"


def eul(word):
    return "을" if has_batchim(word) else "를"


def gwa(word):
    return "과" if has_batchim(word) else "와"


def ro(word):
    return "으로" if has_batchim(word) else "로"


def ieyo(word):
    """'이다'의 활용 — 받침 있으면 '이에요', 없으면 '예요'."""
    return "이에요" if has_batchim(word) else "예요"


def with_josa(word, kind: str):
    """word + 조사. kind: 은/는/이/가/을/를/과/와/으로/로/이에요/예요."""
    w = str(word or "")
    k = (kind or "").strip()
    fn = {"은": eun, "는": eun, "이": i, "가": i, "을": eul, "를": eul, "과": gwa, "와": gwa,
          "으로": ro, "로": ro, "이에요": ieyo, "예요": ieyo}.get(k)
    return w + (fn(w) if fn else k)


# ---------------------------------------------------------------------------
# 생성된 문장의 명백한 조사 오류 자동 보정
# ---------------------------------------------------------------------------
_PARTICLE = {"은": "eun", "는": "eun", "이": "i", "가": "i", "을": "eul", "를": "eul", "과": "gwa", "와": "gwa"}
_CORRECT = {
    "eun": ("은", "는"), "i": ("이", "가"), "eul": ("을", "를"), "gwa": ("과", "와"),
}


def _fix_paren_particle(m):
    head, inner, part = m.group(1), m.group(2), m.group(3)
    token = "%s(%s)" % (head, inner)
    kind = _PARTICLE[part]
    cons, vowel = _CORRECT[kind]
    single = len(re.sub(r"\s+", "", inner)) == 1
    src = inner if single else (head if last_reading_char(head) else inner)
    r = last_reading_char(src) or last_reading_char(inner)
    if not r:
        return m.group(0)
    ch = r[-1]
    ok_known = ("가" <= ch <= "힣") or (ch in _HANJA_READ) or ch.isdigit() or ("a" <= ch.lower() <= "z")
    if not ok_known:
        return m.group(0)
    right = cons if has_batchim(src) else vowel
    return token + right


def _fix_hanja_particle(m):
    h, part = m.group(1), m.group(2)
    if h not in _HANJA_READ:
        return m.group(0)
    kind = _PARTICLE[part]
    cons, vowel = _CORRECT[kind]
    right = cons if has_batchim(h) else vowel
    return h + right


def _fix_ieyo(m):
    word, tail = m.group(1), m.group(2)
    if tail == "예요":
        return word + ("이에요" if has_batchim(word) else "예요")
    return word + ("이에요" if has_batchim(word) else "예요")


# 괄호 앞 머리말(한글·한자·숫자·영문) + 설명 괄호 + 조사.
# '이' 뒤에 '라(이다)·며·면·고·다·지·나·네·야'가 오면 조사가 아니라 서술격 조사 활용이므로 건드리지 않는다.
_P_AFTER = r"(?:은|는|을|를|과|와|(?P<i>이)(?!라|며|면|고|다|지|나|네|야|요|란|라는|라고|지만|니까|므로)|가)"
_RE_PAREN = re.compile(r"([가-힣A-Za-z0-9\u4e00-\u9fff]+)\(([^()]{1,12})\)(" + _P_AFTER + r")")
_RE_HANJA = re.compile(r"([\u4e00-\u9fff])(은|는|이|가|을|를|과|와)")
_RE_IEYO = re.compile(r"([가-힣]{1,12})(이에요|예요)")


def fix_text(text: str) -> str:
    """생성 문장에서 괄호·한자 뒤 조사와 '이에요/예요'를 자동 보정한다."""
    if not isinstance(text, str) or not text:
        return text
    out = re.sub(r"(쪽)\s+쪽(?=(?:으로|이에요|이다|에서|은|는))", r"\1", text)
    out = _RE_PAREN.sub(_fix_paren_particle, out)
    out = _RE_HANJA.sub(_fix_hanja_particle, out)
    out = _RE_IEYO.sub(_fix_ieyo, out)
    return out


def fix_obj(obj):
    """dict/list 안의 모든 문자열에 fix_text를 적용해 돌려준다(원본 변경 없음)."""
    if isinstance(obj, str):
        return fix_text(obj)
    if isinstance(obj, list):
        return [fix_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {k: fix_obj(v) for k, v in obj.items()}
    return obj
