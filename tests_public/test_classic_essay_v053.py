#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.3 고전방 — 원국 전체 정통 풀이 완전체(조후용신·지장간·억부·격국·십성·대운·절기 월운·세운) 검증.

실행: python3 -S tests_public/test_classic_essay_v053.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload  # noqa: E402
from saju_engine.classic_essay import build_classic_essay  # noqa: E402

CHARTS = [
    {"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"},
    {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
    {"birth_date": "2001-08-08", "birth_time": "06:30", "gender": "M", "location": "Seoul"},
]
# v0.5.5.6 — 십성(五) 뒤에 배우자·가정 축(六)이 들어오고 대운·월운·세운은 七·八·九로 밀렸다
EXPECT_IDS = ["johu", "jijanggan", "eokbu", "gyeokguk", "sipsin", "spouse_family", "daeun", "wolun", "seun"]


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
    essays = [p["classic_essay"] for p in payloads]
    e0 = essays[0]

    check("페이로드에 classic_essay 존재·버전 v0.5.3", all(e.get("module_version") == "v0.5.3" for e in essays))
    check("섹션 9종 순서(조후·지장간·억부·격국·십성·배우자가정·대운·월운·세운)", e0["section_ids"] == EXPECT_IDS and len(e0["sections"]) == 9, e0["section_ids"])
    titles = " ".join(s["title"] for s in e0["sections"])
    for kw in ("조후용신", "지장간", "억부", "격국", "십성", "배우자·가정", "대운", "절기 월운", "세운"):
        check(f"섹션 제목에 '{kw}' 포함", kw in titles, titles)
    for sig, e in zip([p["view"]["pillars"] for p in payloads], essays):
        for s in e["sections"]:
            ok = (isinstance(s["paragraphs"], list) and len(s["paragraphs"]) >= 2
                  and all(isinstance(x, str) and len(x) >= 25 for x in s["paragraphs"]))
            check(f"섹션 {s['id']}: 해설 문단 2개 이상(빈 문장 0)", ok, len(s.get("paragraphs") or []))
            check(f"섹션 {s['id']}: 제목·부제·번호", bool(s["title"]) and bool(s.get("subtitle")) and bool(s.get("no")))
        blob = json.dumps(e, ensure_ascii=False)
        check(f"{sig}: None/undefined 0건", "None" not in blob and "undefined" not in blob)

    # 각 섹션 핵심 실값 반영
    for p, e in zip(payloads, essays):
        r = p["receipt"]
        sec = {s["id"]: s for s in e["sections"]}
        jl = r["johu"]["lookup"]
        check("조후: 120조후 칸·용신 원문·조후 점수 반영",
              jl["cell_key"] in json.dumps(sec["johu"], ensure_ascii=False) and (jl["need_raw"] in json.dumps(sec["johu"], ensure_ascii=False))
              and ("%+.2f" % r["johu"]["natal_climate"]["temp_score"]) in json.dumps(sec["johu"], ensure_ascii=False))
        sar = r["hidden_stems"]["month_saryeong"]
        check("지장간: 사령·투간·통근·잠재 인자 반영",
              sar["commander"] in json.dumps(sec["jijanggan"], ensure_ascii=False) and "투간" in json.dumps(sec["jijanggan"], ensure_ascii=False)
              and "통근" in json.dumps(sec["jijanggan"], ensure_ascii=False))
        eb = r["three_axes"]["eokbu"]
        check("억부: 강약·지지도·보완 오행 반영",
              eb["strength"] in json.dumps(sec["eokbu"], ensure_ascii=False) and ("%.1f" % (eb["support_ratio"] * 100)) in json.dumps(sec["eokbu"], ensure_ascii=False))
        gk = r["three_axes"]["gyeokguk"]
        check("격국: 격국명·희신·기신 반영", gk["structure"] in json.dumps(sec["gyeokguk"], ensure_ascii=False) and "희신" in json.dumps(sec["gyeokguk"], ensure_ascii=False))
        check("십성: 글자 수 분포·순환 연결 반영", "관계 기운(십성) 글자 수" in json.dumps(sec["sipsin"], ensure_ascii=False) and "순환" in json.dumps(sec["sipsin"], ensure_ascii=False))
        dr = sec["daeun"]["rows"]
        check("대운: 10행 · 현재 구간 1개 · 십신·기후 누적",
              len(dr) == 10 and sum(1 for x in dr if x["is_current"]) == 1 and all(x["ganzhi"] and x["stem_tg"] and x["commentary"] for x in dr),
              (len(dr), sum(1 for x in dr if x["is_current"])))
        wr = sec["wolun"]["rows"]
        check("절기 월운: 2027 정미년 12절기 · 입춘 2027-02-04 10:46(KST) 시작",
              len(wr) == 12 and wr[0]["jieqi"] == "입춘" and wr[0]["start"] == "2027-02-04 10:46"
              and wr[0]["ganzhi"] == "壬寅" and wr[-1]["month_branch"] == "丑" and wr[-1]["end"].startswith("2028-02-04"),
              (len(wr), wr[0]["start"], wr[-1]["end"]))
        sr = sec["seun"]["rows"]
        check("세운: 2026 丙午 · 2027 丁未 · 2028 戊申 (입춘 경계)",
              [x["year"] for x in sr] == [2026, 2027, 2028] and sr[0]["ganzhi"] == "丙午" and sr[1]["ganzhi"] == "丁未"
              and sr[1]["start"].startswith("2027-02-04") and sr[0]["end"].startswith("2027-02-04"))
        check("종합 요약 1줄에 일간·조후·억부·격국", e["summary"].startswith("일간(") and "조후" in e["summary"] and "억부" in e["summary"] and "격국" in e["summary"], e["summary"][:80])

    # 결정론 + 명식별 상이
    again = build_classic_essay(payloads[1]["receipt"])
    check("같은 입력 → 같은 해설(결정론)", json.dumps(again, sort_keys=True, ensure_ascii=False) == json.dumps(essays[1], sort_keys=True, ensure_ascii=False))
    for sid in EXPECT_IDS:
        texts = [json.dumps(next(s for s in e["sections"] if s["id"] == sid), sort_keys=True, ensure_ascii=False) for e in essays]
        check(f"명식마다 해설이 다름: {sid}", len(set(texts)) == 3, len(set(texts)))

    # 시각 미상(3주)
    p3 = build_chart_payload({"birth_date": "1993-09-09", "birth_time": "unknown", "gender": "M", "location": "Seoul"})
    e3 = p3["classic_essay"]
    check("시간 모름(3주)도 9섹션 정상 · None 0", len(e3["sections"]) == 9 and "None" not in json.dumps(e3, ensure_ascii=False))

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
