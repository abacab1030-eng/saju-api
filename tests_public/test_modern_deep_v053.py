#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.3 현대방 8대 풀이 카드 검증.

- 8대 카드 존재·구조(실제 원국·일주·조후·지장간·대운·세운 계산 기반)
- 한자·명리 용어·단정 표현 0건
- 5명식에서 카드마다 서로 다른 문구(3명식 이상 각 8카드 전부 상이)
- 2027 정미년: 입춘 2027-02-04 기준 · 상반기/하반기 · 4계절 · 12절기 월
- 입춘 기준 띠(년지) 판정: zodiac_for_birth == 엔진 pillars.year.branch

실행: python3 -S tests_public/test_modern_deep_v053.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload  # noqa: E402
from saju_engine.modern_deep import (  # noqa: E402
    CARD_ORDER, CARD_TITLES, ZODIAC, build_modern_deep, export_table, ichun_table, zodiac_for_birth,
)
from saju_engine.weather_text import FORBIDDEN_FINAL_WORDS, FORBIDDEN_HANJA_RANGES, FORBIDDEN_TERMS  # noqa: E402

CHARTS = [
    {"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"},
    {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
    {"birth_date": "2001-08-08", "birth_time": "06:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1978-01-20", "birth_time": "22:40", "gender": "M", "location": "Seoul"},
    {"birth_date": "1965-05-05", "birth_time": "11:15", "gender": "F", "location": "Seoul"},
]


def _has_hanja(s):
    return [c for c in s if any(a <= ord(c) <= b for a, b in FORBIDDEN_HANJA_RANGES)]


def _all_strings(obj, out=None):
    out = [] if out is None else out
    if isinstance(obj, dict):
        for v in obj.values():
            _all_strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _all_strings(v, out)
    elif isinstance(obj, str):
        out.append(obj)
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

    payloads = [build_chart_payload(dict(c)) for c in CHARTS]
    deeps = [p["modern_deep"] for p in payloads]

    check("페이로드에 modern_deep 존재", all(isinstance(d, dict) and d.get("module_version") == "v0.5.5.1" for d in deeps))
    d0 = deeps[0]
    check("카드 순서 8종(identity…actions)", d0["card_order"] == list(CARD_ORDER) and len(CARD_ORDER) == 8, d0["card_order"])
    check("카드 제목 8종", list(d0["card_titles"].values())[:8] == [CARD_TITLES[k] for k in CARD_ORDER] and len(d0["card_titles"]) == 8)
    for d in deeps:
        cards = d["cards"]
        check("8카드 모두 존재·번호 1~8", sorted(c["no"] for c in cards.values()) == list(range(1, 9)) and set(cards) == set(CARD_ORDER),
              sorted(cards))
        for cid in CARD_ORDER:
            c = cards[cid]
            check(f"{cid}: 제목·핵심 1줄·본문 2~3문장",
                  bool(c["title"]) and isinstance(c["big_line"], str) and len(c["big_line"]) >= 6
                  and isinstance(c["lines"], list) and 2 <= len(c["lines"]) <= 4 and all(isinstance(x, str) and len(x) >= 8 for x in c["lines"]),
                  (cid, c.get("big_line"), len(c.get("lines") or [])))

    # 1) 정체성 — 띠(입춘 기준)·별명·한마디 정의
    for p, d in zip(payloads, deeps):
        idc = d["cards"]["identity"]
        year_branch = p["view"]["pillars"][0][1]
        z = next(x for x in ZODIAC if x["branch"] == year_branch)
        check(f"{p['view']['pillars']}: 띠 == 엔진 년지({year_branch}) · 3D 피규어 경로",
              idc["zodiac"]["key"] == z["key"] and idc["zodiac"]["name"] == z["name"] and idc["zodiac"]["img"] == z["img"]
              and idc["zodiac"]["img"].endswith(".webp"), (idc["zodiac"], z))
        check(f"{p['view']['pillars']}: 별명 == 현대방 분류 별명 · 한마디 정의",
              idc["nickname"] == p["view"]["modern"]["climate"]["alias"] and len(idc["one_line"]) > 12 and "같은 사람" in idc["one_line"],
              idc["one_line"])
        check(f"{p['view']['pillars']}: 계절 배경 16:9 경로",
              idc["season"]["id"] in ("spring", "summer", "autumn", "winter") and idc["season"]["img"] == "assets/seasons/%s.webp" % idc["season"]["id"])

    # 2) 성격: 겉모습 vs 속마음 패널
    for d in deeps:
        c = d["cards"]["personality"]
        tags = [x["tag"] for x in c["panels"]]
        check("성격: 겉모습·속마음 패널 + 대인관계 블록", tags == ["겉모습", "속마음"] and c["blocks"][0]["tag"] == "대인관계"
              and all(len(x["text"]) > 20 for x in c["panels"] + c["blocks"]), tags)
    # 3) 일·돈
    for d in deeps:
        c = d["cards"]["work_money"]
        check("일·돈: 일/돈 블록 + 재물 스타일 태그", [x["tag"] for x in c["blocks"]] == ["일", "돈"] and c["tag"]["label"] == "재물 스타일" and c["tag"]["text"])
    # 4) 연애·결혼
    for d in deeps:
        c = d["cards"]["love"]
        check("연애·결혼: 연애/결혼 블록 + 연애 템포 태그", [x["tag"] for x in c["blocks"]] == ["연애", "결혼"] and c["tag"]["label"] == "연애 템포")
    # 5) 건강
    for d in deeps:
        c = d["cards"]["health"]
        check("건강: 컨디션 리듬/챙길 곳 블록 + 진단 아님 안내",
              any(b["tag"] == "컨디션 리듬" for b in c["blocks"]) and "진단" not in c["note"] or "상담" in c["note"], c.get("note"))
    # 6) 10년 풍경(파노라마 연동)
    for p, d in zip(payloads, deeps):
        c = d["cards"]["decade"]
        bands = p["view"]["modern"]["daeun_bands"]
        cur = next(b for b in bands if b["start_date"] <= "2026-12-26" <= b["end_date"])
        check("10년 카드: 현재 구간 == 파노라마 현재 구간 · 다음 구간 · 링크 문구",
              c["current"]["index"] == cur["index"] and c["current"]["alias"] == cur["alias"]
              and c["next"] is not None and c["next"]["index"] == cur["index"] + 1 and "파노라마" in c["link_label"]
              and c["current"]["strengths"] == cur["strengths"], (c["current"]["index"], cur["index"]))
    # 7) 2027 정미년
    for d in deeps:
        y = d["cards"]["year2027"]
        check("2027: 입춘 2027-02-04 · 정미년 라벨",
              y["ichun"] == "2027-02-04" and y["year_label"] == "2027 정미년" and y["year"] == 2027, (y["ichun"], y["year_label"]))
        check("2027: 상반기·하반기 2구간(범위)",
              [h["label"] for h in y["halves"]] == ["상반기", "하반기"] and y["halves"][0]["range"].startswith("2월 4일")
              and "2028년 2월 4일" in y["halves"][1]["range"], [h["range"] for h in y["halves"]])
        check("2027: 봄·여름·가을·겨울 4계절",
              [s["name"] for s in y["seasons"]] == ["봄", "여름", "가을", "겨울"] and all(s["alias"] and s["text"] for s in y["seasons"]))
        ms = y["months"]
        check("2027: 절기 월 12개(입춘~다음 입춘)",
              len(ms) == 12 and ms[0]["from"] == "2027-02-04" and ms[-1]["to"] == "2028-02-04"
              and ms[0]["jieqi"] == "입춘" and all(m["alias"] and m["text"] for m in ms),
              (len(ms), ms[0]["from"], ms[-1]["to"]))
    # 8) 실천 3가지
    for d in deeps:
        c = d["cards"]["actions"]
        check("실천 3가지: 번호 1~3 · 제목·이유·방법",
              [i["no"] for i in c["items"]] == [1, 2, 3] and all(i["title"] and len(i["why"]) > 8 and len(i["how"]) > 15 for i in c["items"]))

    # 금지어·한자·단정·None
    for p, d in zip(payloads, deeps):
        blob = json.dumps(d, ensure_ascii=False)
        check(f"{p['view']['pillars']}: 현대방 8카드 한자 0건", not _has_hanja(blob), _has_hanja(blob)[:6])
        bad = [w for w in FORBIDDEN_TERMS if w in blob]
        check(f"{p['view']['pillars']}: 명리 용어 0건({len(FORBIDDEN_TERMS)}개)", not bad, bad[:5])
        badf = [w for w in FORBIDDEN_FINAL_WORDS if w in blob]
        check(f"{p['view']['pillars']}: 단정 표현 0건", not badf, badf[:4])
        check(f"{p['view']['pillars']}: None/undefined 0건", "None" not in blob and "undefined" not in blob)
        strings = _all_strings(d["cards"])
        long_ok = all(len(s) <= 220 for s in strings)
        check(f"{p['view']['pillars']}: 문장 길이 220자 이내", long_ok, max(strings, key=len)[:80] if not long_ok else "")

    # 결정론 + 다른 명식이면 문구가 달라진다(3명식 이상, 8카드 전부)
    p_again = build_chart_payload(dict(CHARTS[1]))
    check("같은 입력 → 같은 문구(결정론)", json.dumps(p_again["modern_deep"], sort_keys=True, ensure_ascii=False)
          == json.dumps(deeps[1], sort_keys=True, ensure_ascii=False))
    for cid in CARD_ORDER:
        texts = [json.dumps(d["cards"][cid], sort_keys=True, ensure_ascii=False) for d in deeps]
        check(f"5명식 서로 다른 문구: {cid} (3명식 전부 상이)", len(set(texts)) == 5 and len(set(texts[:3])) == 3, len(set(texts)))

    # 입춘 기준 띠 — Python 판정 == 엔진 년지 (입춘 경계 전후 + 연중)
    table = ichun_table()
    check("입춘 표 1900~2100 · 2027-02-04 10:46(KST)", len(table) == 201 and table.get("2027") == "2027-02-04 10:46", (len(table), table.get("2027")))
    probe = [("1990-01-15", "12:00"), ("1990-02-10", "12:00"), ("2000-01-10", "12:00"), ("2000-02-10", "12:00"),
             ("2026-02-03", "12:00"), ("2026-02-05", "12:00"), ("2027-02-03", "12:00"), ("2027-02-04", "12:00"),
             ("2027-02-04", "00:30"), ("1992-07-14", "14:20"), ("1985-03-15", "00:25")]
    mismatch = []
    for bd, bt in probe:
        zp = zodiac_for_birth(bd, bt, table)
        pk = build_chart_payload({"birth_date": bd, "birth_time": bt, "gender": "M", "location": "Seoul"})
        eng_branch = pk["view"]["pillars"][0][1]
        deep_key = pk["modern_deep"]["cards"]["identity"]["zodiac"]["key"]
        if zp["branch"] != eng_branch or deep_key != zp["key"]:
            mismatch.append((bd, bt, zp["branch"], eng_branch, deep_key))
    check("입춘 기준 띠: zodiac_for_birth == 엔진 년지 == 카드 띠 (11개 경계 포함)", not mismatch, mismatch)
    check("2027-02-03은 말띠 · 2027-02-04 12시는 양띠",
          zodiac_for_birth("2027-02-03", "12:00", table)["key"] == "horse" and zodiac_for_birth("2027-02-04", "12:00", table)["key"] == "goat")

    # 시각 미상(3주)도 안전
    p3 = build_chart_payload({"birth_date": "1993-09-09", "birth_time": "unknown", "gender": "M", "location": "Seoul"})
    d3 = p3["modern_deep"]
    check("시간 모름(3주) 차트도 8카드 정상·None 0", len(d3["cards"]) == 8 and "None" not in json.dumps(d3, ensure_ascii=False))

    # export_table
    t = export_table()
    check("export_table: 카드 8·12지·4계절·옥황상제·입춘",
          len(t["card_order"]) == 8 and len(t["zodiac"]) == 12 and len(t["seasons"]) == 4
          and t["emperor"]["video"] == "assets/emperor-loop.mp4" and t["ichun"] == "2027-02-04")
    check("12지 띠 이미지 경로 12개 모두 assets/zodiac/*.webp",
          all(z["img"] == "assets/zodiac/%s.webp" % z["key"] for z in t["zodiac"]))

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
