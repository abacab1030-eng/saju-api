#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5 조후 체인(johu_chain) · 방향 점수 · 沖 단서 · 별자리 표 검증.

실행: python3 -S tests_public/test_johu_chain_v055.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from saju_engine import johu_chain as jc  # noqa: E402
from saju_engine import constellation as cs  # noqa: E402
from saju_engine.engine import calculate  # noqa: E402

INPUT = {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"}


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:220]) if (detail and not cond) else ""))

    # 1) 모듈 계약 · 정직한 한계 표기
    check("johu_chain 모듈 버전 v0.5.5 · 연구 상태 research_unverified",
          jc.MODULE_VERSION == "v0.5.5.1" and jc.RESEARCH_STATUS == "research_unverified")
    check("면책 문구: '블라인드 검증을 통과하지 않'·'예측'·'주장하지 않' 포함",
          "블라인드 검증을 통과하지 않" in jc.DISCLAIMER and "예측" in jc.DISCLAIMER and "주장하지 않" in jc.DISCLAIMER)

    r = calculate(dict(INPUT))
    chain = r.get("johu_chain") or {}
    jl = r["johu"]["lookup"]
    cl = r["johu"]["natal_climate"]
    check("calculate 영수증에 johu_chain 블록(버전·원국·대운 10·세운 10)",
          chain.get("module_version") == "v0.5.5.1" and chain.get("research_status") == "research_unverified"
          and len(chain.get("daeun", [])) == 10 and len(chain.get("seun", [])) == 10,
          (chain.get("module_version"), len(chain.get("daeun", [])), len(chain.get("seun", []))))
    check("필요 글자 2개(壬·庚) · 원국 기준선이 natal_climate 와 같음",
          chain["natal"]["need_letters"] == jl["need_letters"] == ["壬", "庚"]
          and chain["natal"]["natal_baseline"]["temp_score"] == cl["temp_score"]
          and chain["natal"]["natal_baseline"]["hum_score"] == cl["hum_score"], chain["natal"]["need_letters"])

    # 2) 원국 생존 체인: 1992-07-14 14:20 남 — 壬 투간(연간) + 申 지장간 중기, 丁壬 合 참고
    letters = {x["letter"]: x for x in chain["natal"]["letters"]}
    ren = letters["壬"]
    check("원국 壬: 투간(year)·통근(申·중기) present · 위협에 천간 合(丁壬) 기록",
          ren["present"] and ren["visible_positions"] == ["year"]
          and any(h["branch"] == "申" for h in ren["hidden_positions"])
          and any(t["kind"] == "천간 合" and t["pair"] == "丁壬" for t in ren["threats"]),
          (ren["visible_positions"], ren["hidden_positions"], ren["threats"]))
    check("생존 상태·강도·체인 2단계 기록(0≤strength≤1)",
          ren["status"].startswith(("생존", "약화")) and 0.0 <= ren["strength"] <= 1.0 and len(ren["chain"]) == 2,
          (ren["status"], ren["strength"], ren["chain"]))
    check("生源 오행 = 金(壬을 生) · 克 오행 = 土 기록", ren["support_element"] == "金" and ren["control_element"] == "土")

    # 3) 방향 점수: 원국 暖·燥(1992-07) — 水·金 계열 대운 辛亥는 해소, 火 계열 세운은 심화
    dmap = {d["ganzhi"]: d for d in chain["daeun"]}
    check("대운 辛亥(水·金) → 해소 방향(+ benefit)", dmap["辛亥"]["direction"]["direction"] == "해소" and dmap["辛亥"]["direction"]["benefit"] > 0,
          dmap["辛亥"]["direction"])
    check("대운 庚戌(큰 변화 없음 → 중립)·丁未 세운 → 심화 방향(− benefit)",
          dmap["庚戌"]["direction"]["direction"] in ("중립", "심화")
          and [s for s in chain["seun"] if s["year"] == 2027][0]["direction"]["direction"] == "심화",
          (dmap["庚戌"]["direction"], [s for s in chain["seun"] if s["year"] == 2027][0]["direction"]))
    # 직접 함수 검사: 차가운 원국이면 火 유입이 해소
    cold = {"temp_score": -3.2, "hum_score": 0.2}
    check("차가운 원국 + 火 기여 → 해소 / 水 기여 → 심화",
          jc.direction_score(cold, {"temp_delta": 1.2, "hum_delta": 0.0})["direction"] == "해소"
          and jc.direction_score(cold, {"temp_delta": -1.2, "hum_delta": 0.0})["direction"] == "심화")
    check("문턱 미만 변화는 중립",
          jc.direction_score(cold, {"temp_delta": 0.2, "hum_delta": 0.0})["direction"] == "중립")

    # 4) 沖 단서: 원국 지지 申·未·卯·未 — 丑(丑未 沖, 四庫) / 酉(卯酉 沖) / 午(없음)
    pf = {"year": {"stem": "壬", "branch": "申"}, "month": {"stem": "丁", "branch": "未"},
          "day": {"stem": "辛", "branch": "卯"}, "hour": {"stem": "乙", "branch": "未"}, "day_master": {"stem": "辛"}}
    nb = [(k, pf[k]["branch"]) for k in ("year", "month", "day", "hour")]
    c_chou = jc.chong_clue("丁丑", nb)
    c_you = jc.chong_clue("己酉", nb)
    c_wu = jc.chong_clue("庚午", nb)
    check("沖 단서: 丑 → 丑未 沖(四庫 goji=True) · 酉 → 卯酉 沖 · 午 → 沖 없음",
          c_chou["has_chong"] and any(h["goji"] for h in c_chou["hits"])
          and c_you["has_chong"] and c_you["hits"][0]["pair"] == "卯酉" and not c_wu["has_chong"],
          (c_chou, c_you, c_wu["has_chong"]))
    check("沖은 점수 가중 없음 표기", "가중 없음" in c_chou["note"] and "재검증" in c_chou["note"])

    # 5) 대운·세운 체인: 직접 공급(1단)·생조 연결(2단)·위협·전환기 분리
    s_by_year = {s["year"]: s for s in chain["seun"]}
    check("세운 2028 戊申: 필요 글자 庚·壬 직접 공급(1단) → gap_fill 1.0",
          s_by_year[2028]["ganzhi"] == "戊申" and s_by_year[2028]["supply_score"] == 1.0 and s_by_year[2028]["gap_fill"] == 1.0
          and any(st["step"] == 1 for st in s_by_year[2028]["steps"]), s_by_year[2028]["steps"])
    check("세운 2027 丁未: 직접 공급 없음 · 生源 金 연결(2단) 또는 공급 없음 단계 기록",
          s_by_year[2027]["supply_score"] == 0.0 and all(st["step"] in (0, 2) for st in s_by_year[2027]["steps"]),
          s_by_year[2027]["steps"])
    check("대운 전환 연도 목록과 switch_flag(±1년) 분리 — 10개 대운 start_date 연도 기준",
          len(chain["switch_years"]) == 10 and s_by_year[2029]["switch_flag"] is True
          and s_by_year[2027]["switch_flag"] is False, (chain["switch_years"], s_by_year[2029]["switch_flag"]))
    check("모든 대운·세운 항목에 chain_score·direction·has_chong·steps 존재, NaN·None 없음",
          all(isinstance(x.get("chain_score"), (int, float)) and x.get("direction", {}).get("direction") in ("해소", "심화", "중립")
              and isinstance(x.get("has_chong"), bool) and x.get("steps") for x in chain["daeun"] + chain["seun"]))

    # 6) 별자리 표: 12종(물병~염소) · 경계일 · 양력 날짜 매칭
    check("별자리 12종(물병 → 염소 순)", len(cs.SIGNS) == 12 and cs.SIGNS[0]["name"] == "물병자리" and cs.SIGNS[-1]["name"] == "염소자리")
    cases = [("1992-07-14", "cancer"), ("1993-01-10", "capricorn"), ("1993-12-25", "capricorn"), ("2000-01-19", "capricorn"),
             ("2000-01-20", "aquarius"), ("1990-02-18", "aquarius"), ("1990-02-19", "pisces"), ("1990-03-20", "pisces"),
             ("1990-03-21", "aries"), ("1990-04-19", "aries"), ("1990-04-20", "taurus"), ("1990-06-21", "gemini"),
             ("1990-06-22", "cancer"), ("1990-08-22", "leo"), ("1990-08-23", "virgo"), ("1990-10-22", "libra"),
             ("1990-10-23", "scorpio"), ("1990-11-22", "scorpio"), ("1990-11-23", "sagittarius"), ("1990-12-21", "sagittarius")]
    bad = [(d, e, (cs.for_date(d) or {}).get("key")) for d, e in cases if (cs.for_date(d) or {}).get("key") != e]
    check("양력 생월·생일 20개 경계 케이스 매칭", not bad, bad)
    check("별자리마다 핵심 1줄·기호·기간 존재", all(s["one_line"] and s["glyph"] and s["dates"] for s in cs.SIGNS))
    check("for_date 잘못된 입력 → None", cs.for_date("") is None and cs.for_date("bad") is None)
    check("export_table 12종 + module_version v0.5.5", cs.export_table()["module_version"] == "v0.5.5.1" and len(cs.export_table()["signs"]) == 12)

    # 7) 영수증 부적 카드: 별자리·루프 영상 경로가 붙는다 (API 페이로드 빌더 경유)
    from api.view_builders import build_chart_payload  # noqa: E402
    resp = build_chart_payload(dict(INPUT))
    deep = resp.get("modern_deep") or {}
    tal = deep.get("talisman") or {}
    check("부적 카드 데이터: 양력 날짜 기준 별자리(게자리) + 12지 루프 경로(assets/zodiac/loop/monkey.mp4)",
          (tal.get("constellation") or {}).get("key") == "cancer"
          and (tal.get("zodiac") or {}).get("loop") == "assets/zodiac/loop/monkey.mp4"
          and (tal.get("zodiac") or {}).get("poster") == "assets/zodiac/monkey.webp",
          (tal.get("constellation"), tal.get("zodiac")))
    check("응답 문자열에 None·undefined 없음", "None" not in str(chain) and "undefined" not in str(chain))

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
