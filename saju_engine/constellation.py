# -*- coding: utf-8 -*-
"""v0.5.5 — 양력 생월·생일 기준 12별자리(물병 ~ 염소) 매칭 표.

부적 카드 뒷면(별자리 3D 심볼 + 핵심 1줄)에 쓰는 고정 표다. 생년월일 평문은 저장하지 않고,
계산된 양력 날짜(`input.solar_date`)의 월·일만으로 별자리를 고른다(음력 입력도 양력으로 변환된 날짜 사용).
별자리 경계는 관례적인 태양황경 30° 구간(날짜 근사)이며, 해에 따라 하루 정도 차이가 날 수 있다(참고용).
"""
MODULE_VERSION = "v0.5.5.1"

# (key, 이름, 시작(월,일), 끝(월,일), 핵심 1줄) — 경계일 포함 규칙: 시작일 <= (월,일) <= 끝일, 염소는 연말·연초 두 구간
SIGNS = (
    {"key": "aquarius", "name": "물병자리", "glyph": "♒", "start": (1, 20), "end": (2, 18), "dates": "1.20 ~ 2.18",
     "one_line": "멀리서 판을 읽고 새로운 길을 여는 사람"},
    {"key": "pisces", "name": "물고기자리", "glyph": "♓", "start": (2, 19), "end": (3, 20), "dates": "2.19 ~ 3.20",
     "one_line": "마음을 물들여 사람과 순간을 오래 기억하는 사람"},
    {"key": "aries", "name": "양자리", "glyph": "♈", "start": (3, 21), "end": (4, 19), "dates": "3.21 ~ 4.19",
     "one_line": "먼저 달려가 판을 여는 추진력의 사람"},
    {"key": "taurus", "name": "황소자리", "glyph": "♉", "start": (4, 20), "end": (5, 20), "dates": "4.20 ~ 5.20",
     "one_line": "천천히 그러나 끝까지 쌓아 올리는 사람"},
    {"key": "gemini", "name": "쌍둥이자리", "glyph": "♊", "start": (5, 21), "end": (6, 21), "dates": "5.21 ~ 6.21",
     "one_line": "말과 아이디어로 공기를 바꾸는 사람"},
    {"key": "cancer", "name": "게자리", "glyph": "♋", "start": (6, 22), "end": (7, 22), "dates": "6.22 ~ 7.22",
     "one_line": "곁을 지키며 깊이 챙기는 사람"},
    {"key": "leo", "name": "사자자리", "glyph": "♌", "start": (7, 23), "end": (8, 22), "dates": "7.23 ~ 8.22",
     "one_line": "무대 가운데서 빛을 나눠 주는 사람"},
    {"key": "virgo", "name": "처녀자리", "glyph": "♍", "start": (8, 23), "end": (9, 22), "dates": "8.23 ~ 9.22",
     "one_line": "세밀한 눈으로 완성도를 높이는 사람"},
    {"key": "libra", "name": "천칭자리", "glyph": "♎", "start": (9, 23), "end": (10, 22), "dates": "9.23 ~ 10.22",
     "one_line": "균형과 조화의 중심을 잡는 사람"},
    {"key": "scorpio", "name": "전갈자리", "glyph": "♏", "start": (10, 23), "end": (11, 22), "dates": "10.23 ~ 11.22",
     "one_line": "한 번 마음 주면 끝까지 파고드는 사람"},
    {"key": "sagittarius", "name": "사수자리", "glyph": "♐", "start": (11, 23), "end": (12, 21), "dates": "11.23 ~ 12.21",
     "one_line": "더 넓은 세계로 시선을 돌리는 사람"},
    {"key": "capricorn", "name": "염소자리", "glyph": "♑", "start": (12, 22), "end": (1, 19), "dates": "12.22 ~ 1.19",
     "one_line": "높은 곳을 향해 한 걸음씩 쌓는 사람"},
)
BY_KEY = {s["key"]: s for s in SIGNS}


def for_date(iso_date: str) -> dict:
    """양력 'YYYY-MM-DD' → 별자리 dict. 형식이 어긋나면 None."""
    try:
        parts = str(iso_date)[:10].split("-")
        m, d = int(parts[1]), int(parts[2])
    except Exception:
        return None
    if not (1 <= m <= 12 and 1 <= d <= 31):
        return None
    for s in SIGNS:
        sm, sd = s["start"]
        em, ed = s["end"]
        start_ok = (m, d) >= (sm, sd)
        end_ok = (m, d) <= (em, ed)
        if sm <= em:
            hit = start_ok and end_ok
        else:  # 염소자리: 12.22 ~ 1.19 (연말·연초)
            hit = start_ok or end_ok
        if hit:
            return {"key": s["key"], "name": s["name"], "glyph": s["glyph"], "dates": s["dates"], "one_line": s["one_line"]}
    return None


def export_table() -> dict:
    """웹 고정 표(12별자리 — saju-deep-data 안에 들어간다)."""
    return {"module_version": MODULE_VERSION,
            "signs": [{"key": s["key"], "name": s["name"], "glyph": s["glyph"], "dates": s["dates"],
                       "one_line": s["one_line"], "start": list(s["start"]), "end": list(s["end"])} for s in SIGNS]}


__all__ = ["MODULE_VERSION", "SIGNS", "BY_KEY", "for_date", "export_table"]
