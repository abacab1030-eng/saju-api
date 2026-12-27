#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.2 두 사람 궁합 화면 계산 블록 검증 — 문구 규칙(한자·명리 용어·단정 0), 3모드 × 4영역,
겹침 스펙트럼, 역지사지, 충돌/화해, 2026~2030 타임라인, 웹에 심은 문구 표 일치.

실행: python3 -S tests_public/test_pair_chemistry_v052.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_pair_payload  # noqa: E402
from saju_engine.pair_chemistry import (  # noqa: E402
    AREA_LINES, AREA_ORDER, AREA_TITLE, AREA_WORDS, CAUTION_NOTE, MODE_LABEL, MODE_ORDER, SEEN, TIMELINE_NOTE,
    area_level, area_percentages, build_pair_chemistry, export_table,
)
from saju_engine.weather_text import (  # noqa: E402
    FORBIDDEN_FINAL_WORDS, FORBIDDEN_HANJA_RANGES, FORBIDDEN_TERMS, PAIR_YEAR_FOCUS,
)

HTML = ROOT / "web" / "index.html"

PAIR_A = {"birth_date": "1985-03-15", "birth_time": "10:00", "gender": "F", "location": "Seoul"}
PAIR_B = {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"}


def _has_hanja(s):
    return any(any(a <= ord(c) <= b for a, b in FORBIDDEN_HANJA_RANGES) for c in str(s))


def _table_strings():
    out = []
    for m in MODE_ORDER:
        out.append({"k": "mode.label." + m, "v": MODE_LABEL[m]})
    for aid in AREA_ORDER:
        out.append({"k": "area.title." + aid, "v": AREA_TITLE[aid]})
        for lvl, w in AREA_WORDS[aid].items():
            out.append({"k": "area.word.%s.%s" % (aid, lvl), "v": w})
    for mode in MODE_ORDER:
        for aid in AREA_ORDER:
            for lvl in ("high", "mid", "low"):
                c = AREA_LINES[mode][aid][lvl]
                out.append({"k": "%s.%s.%s.scene" % (mode, aid, lvl), "v": c["scene"]})
                out.append({"k": "%s.%s.%s.advice" % (mode, aid, lvl), "v": c["advice"]})
    for aid, v in SEEN.items():
        out.append({"k": "seen." + aid, "v": v})
    t = export_table()
    for m in MODE_ORDER:
        out.append({"k": "tagline." + m, "v": t["mode_tagline"][m]})
        out.append({"k": "conflict." + m, "v": t["conflict_frame"][m]})
        out.append({"k": "quote." + m, "v": t["makeup_quote"][m]})
    out.append({"k": "makeup_template", "v": t["makeup_template"]})
    out.append({"k": "persp.a_to_b", "v": t["perspective"]["a_to_b"]})
    out.append({"k": "persp.b_to_a", "v": t["perspective"]["b_to_a"]})
    for k, v in t["year_words"].items():
        out.append({"k": "year_word." + k, "v": v})
    for k, v in t["titles"].items():
        out.append({"k": "title." + k, "v": v})
    out.append({"k": "timeline_note", "v": TIMELINE_NOTE})
    out.append({"k": "caution_note", "v": CAUTION_NOTE})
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

    strings = _table_strings()
    check("문구 수집(%d개)" % len(strings), len(strings) >= 120)
    check("궁합 문구 한자 0건", not [(s["k"], s["v"]) for s in strings if _has_hanja(s["v"])],
          [(s["k"], s["v"]) for s in strings if _has_hanja(s["v"])][:3])
    check("궁합 문구 명리 용어 0건 (%d개 금지어)" % len(FORBIDDEN_TERMS),
          not [(s["k"], w) for s in strings for w in FORBIDDEN_TERMS if w in s["v"]],
          [(s["k"], w) for s in strings for w in FORBIDDEN_TERMS if w in s["v"]][:4])
    check("궁합 문구 단정 표현 0건",
          not [(s["k"], w) for s in strings for w in FORBIDDEN_FINAL_WORDS if w in s["v"]],
          [(s["k"], w) for s in strings for w in FORBIDDEN_FINAL_WORDS if w in s["v"]][:4])
    # v0.5.5.1: 관계 모드 라벨 '연인·결혼'만 예외 — 그 밖의 문구에는 총점·점수·결혼·이별·헤어 0건
    bad_score = [(s["k"], w) for s in strings if not s["k"].startswith("mode.label.") for w in ("총점", "점수", "결혼", "이별", "헤어") if w in s["v"]]
    check("궁합 문구 총점·점수·결혼·이별 0건(모드 라벨 '연인·결혼'만 예외)", not bad_score, bad_score[:4])
    long_limit = 48
    longs = [(s["k"], len(s["v"])) for s in strings if len(s["v"]) > long_limit and not s["k"].startswith(("conflict.", "makeup_template")) and s["k"] not in ("timeline_note", "caution_note")]
    check("궁합 생활 문구 한 줄 48자 이내(최대 %d자)" % max(len(s["v"]) for s in strings if not s["k"].startswith(("conflict.", "makeup_template")) and s["k"] not in ("timeline_note", "caution_note")), not longs, longs[:4])
    tmpl = export_table()
    check("충돌 틀·화해 틀 62자 이내",
          max(len(v) for v in tmpl["conflict_frame"].values()) <= 62 and len(tmpl["makeup_template"]) <= 62,
          (max(len(v) for v in tmpl["conflict_frame"].values()), len(tmpl["makeup_template"])))

    combos = [(m, a, l) for m in MODE_ORDER for a in AREA_ORDER for l in ("high", "mid", "low")]
    check("4모드 × 4영역 × 3단계 = 48조합 문구 존재",
          len(combos) == 48 and all(AREA_LINES[m][a][l].get("scene") and AREA_LINES[m][a][l].get("advice") for m, a, l in combos))
    check("모드 4종 라벨 = 연인·결혼 / 동업·일 / 친구·동료 / 가족",
          [MODE_LABEL[m] for m in MODE_ORDER] == ["연인·결혼", "동업·일", "친구·동료", "가족"])
    check("영역 4종 = 대화 · 속도 · 현실/돈 · 감정",
          [AREA_TITLE[a] for a in AREA_ORDER] == ["대화", "속도", "현실/돈", "감정"])
    same_words = [(a, l) for a in AREA_ORDER for l in ("high", "mid", "low")
                  if not AREA_WORDS[a][l]]
    check("영역별 단계 단어 3종 모두 존재", not same_words)
    per_area_distinct = all(len(set(AREA_WORDS[a].values())) == 3 for a in AREA_ORDER)
    check("영역마다 high/mid/low 단어가 서로 다름", per_area_distinct, [AREA_WORDS[a] for a in AREA_ORDER])
    mode_diff = all(
        len({(AREA_LINES[m][a][l]["scene"], AREA_LINES[m][a][l]["advice"]) for m in MODE_ORDER}) == len(MODE_ORDER)
        for a in AREA_ORDER for l in ("high", "mid", "low"))
    check("같은 영역·단계라도 모드마다 상황·조언 문장이 다름", mode_diff)
    check("별명 10종 모두 역지사지 '보이는 모습' 문장 존재", len(SEEN) == 10 and all(v.endswith("사람") for v in SEEN.values()))

    # 단계 문턱
    check("단계 문턱 high≥68 / mid≥48 / low<48", area_level(68) == "high" and area_level(67) == "mid" and area_level(48) == "mid" and area_level(47) == "low")

    # 웹 페이지에 심은 표 == export_table()
    html = HTML.read_text(encoding="utf-8")
    m = re.search(r'<script type="application/json" id="saju-pair-chem-data">(.*?)</script>', html, re.S)
    check("index.html 에 궁합 문구 표(saju-pair-chem-data) 존재", bool(m))
    if m:
        table = json.loads(m.group(1))
        check("index.html 궁합 문구 표 == export_table()", table == export_table())
    check("index.html 에 foreignObject 0건", "foreignObject" not in html)

    # API 응답
    pr = build_pair_payload({"person_a": PAIR_A, "person_b": PAIR_B, "start_year": 2026, "years": 5})
    chem = pr.get("pair_chemistry") or {}
    check("pair-timing: pair_chemistry 존재 · version 0.5.2", isinstance(chem, dict) and chem.get("version") == "0.5.2")
    check("pair_chemistry: modes 4종", list(chem.get("modes", {}).keys()) == list(MODE_ORDER))
    mode_ok = True
    for mk in MODE_ORDER:
        md = chem["modes"][mk]
        areas = md.get("areas") or []
        if [a["id"] for a in areas] != list(AREA_ORDER):
            mode_ok = False
        for a in areas:
            if not (isinstance(a["pct"], int) and 0 <= a["pct"] <= 100 and a["word"] in AREA_WORDS[a["id"]].values() and len(a["lines"]) == 2):
                mode_ok = False
            lvl = area_level(a["pct"])
            if a["lines"] != [AREA_LINES[mk][a["id"]][lvl]["scene"], AREA_LINES[mk][a["id"]][lvl]["advice"]]:
                mode_ok = False
        if not md.get("conflict", {}).get("text") or not md.get("makeup", {}).get("text") or not md.get("tagline"):
            mode_ok = False
    check("4영역(대화·속도·현실/돈·감정): 정수 pct 0~100 · 단어 · 표와 같은 2줄 문장", mode_ok)
    pcts = {mk: [a["pct"] for a in chem["modes"][mk]["areas"]] for mk in MODE_ORDER}
    check("모드가 달라도 영역 지표(pct)는 같은 값", pcts["couple"] == pcts["friend"] == pcts["family"], pcts)
    check("모드마다 상황·조언·한마디 문장이 다름",
          len({chem["modes"][m]["conflict"]["text"] for m in MODE_ORDER}) == len(MODE_ORDER) and
          len({chem["modes"][m]["makeup"]["text"] for m in MODE_ORDER}) == len(MODE_ORDER))
    check("화해 한마디에 기운이 진한 쪽의 처방(먼저 … / …은/는 잠시 미뤄요)이 들어감",
          all("먼저 " in chem["modes"][m]["makeup"]["text"] and chem["modes"][m]["makeup"]["text"].endswith("잠시 미뤄요.") for m in MODE_ORDER))
    check("충돌 장면에 A·B 반응이 들어감",
          all("A는 " in chem["modes"][m]["conflict"]["text"] and " B는 " in chem["modes"][m]["conflict"]["text"] for m in MODE_ORDER))

    ov = chem.get("overlap") or {}
    check("겹침 스펙트럼: 온도·습도 A/B 위치(0~1)",
          all(0.0 <= ov["temp"][s] <= 1.0 and 0.0 <= ov["hum"][s] <= 1.0 for s in ("a", "b")))
    a = pr["view"]["a"]
    exp_temp_a = round(max(0.0, min(1.0, (a["temp"] + 8) / 16)), 3)
    check("겹침 위치 = clamp01((score+8)/16) (a.temp)", abs(ov["temp"]["a"] - exp_temp_a) < 1e-6, (ov["temp"]["a"], exp_temp_a))
    check("겹침 별명 = 각 사람 별명", ov["a"]["alias"] and ov["b"]["alias"] and ov["a"]["climate_alias_id"] in SEEN and ov["b"]["climate_alias_id"] in SEEN)

    persp = chem.get("perspective") or {}
    check("역지사지: A가 보는 B / B가 보는 A 문장",
          persp.get("a_to_b", {}).get("text", "").startswith("A가 보는 B는 ") and persp.get("b_to_a", {}).get("text", "").startswith("B가 보는 A는 "))
    check("역지사지는 서로 다른 문장", persp["a_to_b"]["text"] != persp["b_to_a"]["text"])

    tl = chem.get("timeline") or []
    check("타임라인 2026~2030 5개 해", [r["year"] for r in tl] == [2026, 2027, 2028, 2029, 2030], [r["year"] for r in tl])
    check("타임라인 각 해: A·B 방향(up/down/calm) · 단어 · 막대 0~100 · focus",
          all(r["a_dir"] in ("up", "down", "calm") and r["b_dir"] in ("up", "down", "calm") and
              r["a_word"] == export_table()["year_words"][r["a_dir"]] and r["b_word"] == export_table()["year_words"][r["b_dir"]] and
              0 <= r["a_bar"] <= 100 and 0 <= r["b_bar"] <= 100 and r["focus"] in PAIR_YEAR_FOCUS.values() for r in tl))
    check("타임라인 note에 입춘 2027-02-04 기준", "2027-02-04" in chem.get("timeline_note", ""))
    check("pair_cards 4종 유지(기존)", len(pr.get("pair_cards") or []) == 4)

    blob = json.dumps(chem, ensure_ascii=False).replace("연인·결혼", "")
    check("pair_chemistry 전체 JSON: 총점·결혼·이별·단정 0건(모드 라벨 제외) · 한자 0건",
          all(w not in blob for w in ("총점", "결혼", "이별", "헤어", "반드시", "무조건")) and not _has_hanja(blob))

    # 다른 조합 → 다른 값
    pr2 = build_pair_payload({"person_a": {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
                              "person_b": {"birth_date": "1988-12-20", "birth_time": "22:00", "gender": "M", "location": "Seoul"}, "start_year": 2026, "years": 5})
    c2 = pr2["pair_chemistry"]
    check("다른 조합이면 영역 지표·문장이 달라짐",
          pcts["couple"] != [a["pct"] for a in c2["modes"]["couple"]["areas"]] and
          chem["modes"]["couple"]["conflict"]["text"] != c2["modes"]["couple"]["conflict"]["text"])
    check("pair_chemistry 결정론(같은 입력 2회 동일)",
          json.dumps(build_pair_chemistry(pr["receipt"]), sort_keys=True) == json.dumps(build_pair_chemistry(pr["receipt"]), sort_keys=True))

    # 대칭성: A↔B를 바꿔도 영역 pct는 같다
    p3 = build_pair_payload({"person_a": PAIR_B, "person_b": PAIR_A, "start_year": 2026, "years": 5})
    p3p = [x["pct"] for x in p3["pair_chemistry"]["modes"]["couple"]["areas"]]
    check("A↔B를 바꿔도 4영역 pct 동일(대칭)", p3p == pcts["couple"], (p3p, pcts["couple"]))
    check("A↔B를 바꾸면 역지사지·화해 처방은 달라짐",
          p3["pair_chemistry"]["perspective"]["a_to_b"]["text"] == persp["b_to_a"]["text"].replace("B가 보는 A는", "A가 보는 B는"))

    # 경계값: pct 계산이 0~100 정수 · 극단값에서도 안정적
    ex = [area_percentages(9.5, 9.5, -9.5, -9.5), area_percentages(-9.5, -9.5, -9.5, -9.5), area_percentages(0, 0, 0, 0), area_percentages(0.79, 0.59, 0.79, 0.59)]
    check("영역 pct 극단·중립 입력에서도 0~100 정수",
          all(isinstance(v, int) and 0 <= v <= 100 for d in ex for v in d.values()), ex)

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
