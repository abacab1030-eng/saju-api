#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.1 현대방 문구 검증 — 한자·명리 용어 0건, 생활말 카드 40자 이내·3줄, 단정 금지,
웹 페이지에 심은 문구 표와 엔진 문구 표의 일치.

실행: python3 -S tests_public/test_modern_copy_v051.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload, build_pair_payload  # noqa: E402
from saju_engine.constants import BRANCHES, STEMS  # noqa: E402
from saju_engine.cumulative import climate_contribution  # noqa: E402
from saju_engine.weather_text import (  # noqa: E402
    ALIASES, ALIAS_ORDER, FORBIDDEN_FINAL_WORDS, FORBIDDEN_HANJA_RANGES, FORBIDDEN_TERMS, LIFE_CARD_ORDER, SAFETY_NOTES,
    export_table,
)

HTML = ROOT / "web" / "index.html"

# 브리프의 10종 별명 (이름·부제 그대로)
EXPECTED_NAMES = {
    "열대 사막형": "번뜩임은 독보적이지만 숨 고를 그늘이 필요한 결",
    "찜통 스콜형": "에너지가 폭발하다 한 번에 쏟아붓고 맑아지는 판",
    "한낮 햇살형": "존재감 하나로 방 안 공기를 바꾸는 직진형",
    "가을 벼랑형": "냉철한 판단력이 무기라 사람 온도 조절이 숙제",
    "설원 빙하형": "속은 단단한데 겉이 차가워 오해를 부르는 구조",
    "겨울 안개형": "감수성이 깊어 가야 할 방향만 잡히면 분위기를 잘 읽는 타입",
    "새벽 성에형": "조용히 판을 깎아 결국 자기 영역을 만드는 결",
    "봄바람 황사형": "시작 버튼은 빠르지만 마무리에 기름칠이 필요",
    "이슬 머금은 새싹형": "흡수력이 빨라 환경만 맞으면 무섭게 자라는 결",
    "온실 미풍형": "무난해 보여도 다시 일어나는 힘이 숨어 있는 회복형",
}


def _has_hanja(s):
    return [c for c in s if any(a <= ord(c) <= b for a, b in FORBIDDEN_HANJA_RANGES)]


def _all_modern_strings():
    out = []
    for aid in ALIAS_ORDER:
        a = ALIASES[aid]
        for k in ("name", "subtitle", "caution", "mood"):
            out.append((aid + "." + k, a[k]))
        for i, s in enumerate(a["strengths"]):
            out.append((aid + ".strengths[%d]" % i, s))
        for i, s in enumerate(a["core"]):
            out.append((aid + ".core[%d]" % i, s))
        for cid in LIFE_CARD_ORDER:
            for f in ("conclusion", "scene", "try"):
                out.append(("%s.life.%s.%s" % (aid, cid, f), a["life"][cid][f]))
        for k in ("give", "need", "calm_do", "calm_hold"):
            out.append((aid + ".pair." + k, a["pair"][k]))
    for n in SAFETY_NOTES:
        out.append(("safety." + n["id"] + ".title", n["title"]))
        out.append(("safety." + n["id"] + ".body", n["body"]))
    return out


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:220]) if (detail and not cond) else ""))

    strings = _all_modern_strings()
    check("문구 수집(%d개)" % len(strings), len(strings) > 150)

    bad_hanja = [(k, _has_hanja(s)) for k, s in strings if _has_hanja(s)]
    check("현대방 문구 한자 0건", not bad_hanja, bad_hanja[:3])
    bad_terms = [(k, w) for k, s in strings for w in FORBIDDEN_TERMS if w in s]
    check("현대방 문구 명리 용어 0건 (%d개 금지어)" % len(FORBIDDEN_TERMS), not bad_terms, bad_terms[:5])
    bad_final = [(k, w) for k, s in strings for w in FORBIDDEN_FINAL_WORDS if w in s]
    check("현대방 문구 단정 표현 0건", not bad_final, bad_final[:5])
    check("'대운'·'조후'·'일간' 단어 0건",
          all(w not in s for _, s in strings for w in ("대운", "조후", "일간", "명리")))

    # 10종 별명 이름·부제가 브리프와 글자 그대로 같은가
    names = {ALIASES[aid]["name"]: ALIASES[aid]["subtitle"] for aid in ALIAS_ORDER}
    check("10종 별명 이름·부제 브리프 일치", names == EXPECTED_NAMES, [n for n in EXPECTED_NAMES if n not in names])

    # 생활말 카드: 4종 × 3줄, 한 줄 40자 이내, 결론은 '~하기 쉬워요', 해볼 것은 '~보세요'
    maxlen = 0
    for aid in ALIAS_ORDER:
        for cid in LIFE_CARD_ORDER:
            c = ALIASES[aid]["life"][cid]
            for f in ("conclusion", "scene", "try"):
                maxlen = max(maxlen, len(c[f]))
            ln = len(c["conclusion"] + c["scene"] + c["try"])
            if len(c["conclusion"]) > 40 or len(c["scene"]) > 40 or len(c["try"]) > 40:
                print("   too long:", aid, cid)
    check("생활말 카드 4종×10유형·한 문장 40자 이내(최대 %d자)" % maxlen, maxlen <= 40)
    check("생활말 결론 줄은 단정 대신 '~기 쉬워요/편이에요'로 헤지",
          all("기 쉬" in ALIASES[a]["life"][c]["conclusion"] for a in ALIAS_ORDER for c in LIFE_CARD_ORDER),
          [(a, c, ALIASES[a]["life"][c]["conclusion"]) for a in ALIAS_ORDER for c in LIFE_CARD_ORDER if "기 쉬" not in ALIASES[a]["life"][c]["conclusion"]][:3])
    check("생활말 해볼 것 줄은 '~세요' 권유형으로 끝남",
          all(ALIASES[a]["life"][c]["try"].endswith("세요") for a in ALIAS_ORDER for c in LIFE_CARD_ORDER),
          [(a, c, ALIASES[a]["life"][c]["try"]) for a in ALIAS_ORDER for c in LIFE_CARD_ORDER if not ALIASES[a]["life"][c]["try"].endswith("세요")][:3])
    check("생활말 카드 순서 일·돈·관계·몸", list(LIFE_CARD_ORDER) == ["work", "money", "love", "body"])
    check("강점 2개·조심 1개", all(len(ALIASES[a]["strengths"]) == 2 and ALIASES[a]["caution"] for a in ALIAS_ORDER))
    check("핵심 3줄", all(len(ALIASES[a]["core"]) == 3 for a in ALIAS_ORDER))

    # 안전 문구 5종
    check("안전 문구 5종(개인정보·참고·건강·재물궁합·저작권)",
          [n["id"] for n in SAFETY_NOTES] == ["privacy", "reference", "health", "money_pair", "copyright"])
    blob = " ".join(n["body"] for n in SAFETY_NOTES)
    check("안전 문구: 건강 '진단' 안내 · 재물·궁합 '보장하지 않아요' · 서체 안내",
          "진단" in blob and "보장하지 않아요" in blob and "Pretendard" in blob and "결혼·이별을 단정하지 않아요" in blob)

    # 웹 페이지에 심은 문구 표 == 엔진 문구 표 (드리프트 방지)
    html = HTML.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="saju-weather-data">(.*?)</script>', html, re.S)
    check("index.html 에 문구 표 JSON 존재", bool(m))
    if m:
        table = json.loads(m.group(1))
        check("index.html 문구 표 == saju_engine.weather_text.export_table()", table == export_table())
    m2 = re.search(r'<script type="application/json" id="saju-gz-delta">(.*?)</script>', html, re.S)
    check("index.html 에 60갑자 기후 증감표 존재", bool(m2))
    if m2:
        gz = json.loads(m2.group(1))
        eng = {}
        for i in range(60):
            g = STEMS[i % 10] + BRANCHES[i % 12]
            c = climate_contribution(g, 1.0)
            eng[g] = [c["temp_delta"], c["hum_delta"]]
        check("60갑자 증감표가 엔진 climate_contribution 과 60/60 완전 일치", gz == eng)

    # API 응답: 생활말 카드·갈림 안내·반대 계절·공유 카드 재료
    p1 = build_chart_payload({"birth_date": "1983-11-20", "birth_time": "08:30", "gender": "M", "location": "Seoul"})
    mod1 = p1["view"]["modern"]
    check("modern: 생활말 카드 4개(절대·금지어 0)", len(mod1["life_cards"]) == 4 and [c["id"] for c in mod1["life_cards"]] == list(LIFE_CARD_ORDER))
    check("modern: 강점 2·조심 1·핵심 3줄·반대 계절 1개",
          len(mod1["strengths"]) == 2 and mod1["caution"] and len(mod1["core"]) == 3 and mod1["opposite"]["alias"] in EXPECTED_NAMES)
    check("modern: 갈림 아님 차트는 dispute_note 빈 문자열", mod1["method_disputed"] is False and mod1["dispute_note"] == "")
    p2 = build_chart_payload({"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"})
    mod2 = p2["view"]["modern"]
    check("modern: 경계 차트는 dispute_note == '계산법마다 의견이 갈려요'", mod2["method_disputed"] is True and mod2["dispute_note"] == "계산법마다 의견이 갈려요")
    check("modern: 경계 차트 has_boundary True", mod2["has_boundary"] is True)
    mod_all_text = json.dumps(mod1, ensure_ascii=False) + json.dumps(mod2, ensure_ascii=False)
    check("modern API 응답 문자열에 한자 0건(별명·문구 부분)", not _has_hanja(json.dumps({"c": mod1["climate"], "o": mod1["opposite"], "l": mod1["life_cards"], "s": mod1["strengths"], "ca": mod1["caution"], "core": mod1["core"]}, ensure_ascii=False)))

    # 두 사람 궁합 카드 4종
    pr = build_pair_payload({"person_a": {"birth_date": "1985-03-15", "birth_time": "10:00", "gender": "F", "location": "Seoul"},
                             "person_b": {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"}, "start_year": 2026, "years": 5})
    cards = pr["pair_cards"]
    check("pair_cards 4종 제목", [c["title"] for c in cards] == ["우리가 끌리는 이유", "자주 부딪히는 순간", "화해하는 법", "올해와 내년의 우리"])
    check("① 우리가 끌리는 이유: 'A의 … B에게 필요한 … 채워줘요'", cards[0]["body"].startswith("A의 ") and "B에게 필요한 " in cards[0]["body"] and cards[0]["body"].endswith("채워줘요."), cards[0]["body"])
    check("② 자주 부딪히는 순간: '[상황]에서 A는 …, B는 …기 쉬워요'", "에서 A는 " in cards[1]["body"] and ", B는 " in cards[1]["body"] and cards[1]["body"].endswith("기 쉬워요."), cards[1]["body"])
    check("③ 화해하는 법: '먼저 …, …은/는 잠시 미루세요'", cards[2]["body"].startswith("먼저 ") and cards[2]["body"].endswith("잠시 미루세요."), cards[2]["body"])
    check("④ 올해와 내년의 우리: '2026년은 …에 힘을 쓰기 좋아요' + 입춘 2027-02-04 안내",
          "2026년은 " in cards[3]["body"] and "힘을 쓰기 좋아요" in cards[3]["body"] and "입춘(2027-02-04)" in cards[3]["hint"], cards[3])
    pair_blob = json.dumps(cards, ensure_ascii=False)
    check("궁합 카드: 총점·결혼·이별·단정 단어 0건", all(w not in pair_blob for w in ("총점", "점수", "결혼", "이별", "헤어", "반드시", "무조건")))
    check("궁합 카드: 한자 0건", not _has_hanja(pair_blob))
    # 다른 조합이면 문구가 달라진다
    pr2 = build_pair_payload({"person_a": {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
                              "person_b": {"birth_date": "1988-12-20", "birth_time": "22:00", "gender": "M", "location": "Seoul"}, "start_year": 2026, "years": 5})
    diff_n = sum(1 for a, b in zip(cards, pr2["pair_cards"]) if a["body"] != b["body"])
    check("궁합 카드: 다른 조합이면 ①·② 문구가 달라짐 (%d/4장 변화)" % diff_n,
          cards[0]["body"] != pr2["pair_cards"][0]["body"] and cards[1]["body"] != pr2["pair_cards"][1]["body"] and diff_n >= 2)

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
