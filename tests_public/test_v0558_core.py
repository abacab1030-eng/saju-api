# -*- coding: utf-8 -*-
"""사주날씨 v0.5.5.8-core 회귀 테스트 — P0(KST 절기 시각) · P1(조후 축 직교화·목표 단일화·방향 지표) ·
P2(F-04~F-18) · 문장 쉬움 감사(★47행 핵심 치환) 검증.

실행: python3 -S tests_public/test_v0558_core.py
"""
import hashlib
import json
import math
import random
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
sys.path.insert(0, str(ROOT))

from saju_engine import calendar_kr as ck  # noqa: E402
from saju_engine import data_solar_terms as dst  # noqa: E402
from saju_engine.constants import LIFE_STAGE, STEM_ELEMENT, BRANCH_ELEMENT  # noqa: E402
from saju_engine.engine import calculate  # noqa: E402
from saju_engine.climate_alias import classify  # noqa: E402
from saju_engine.johu_chain import DEFAULT_SEUN_START  # noqa: E402

passed = 0
total = 0


def check(name, cond, detail=""):
    global passed, total
    total += 1
    if cond:
        passed += 1
    else:
        print("FAIL", name, "—", str(detail)[:300])


def _synthetic(n, seed=20261228):
    rng = random.Random(seed)
    start = date(1940, 1, 1)
    span = (date(2012, 12, 31) - start).days
    out = []
    for i in range(n):
        dd = start + timedelta(days=rng.randrange(span))
        hh, mm = rng.randrange(24), rng.randrange(60)
        out.append({"birth_date": dd.isoformat(), "birth_time": "%02d:%02d" % (hh, mm),
                    "gender": "M" if i % 2 == 0 else "F", "location": "Seoul"})
    return out


def _corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs) / n)
    sy = math.sqrt(sum((y - my) ** 2 for y in ys) / n)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / n / (sx * sy)


def main():
    # ── P0 (F-01): 절기·월운 시각 단일 KST 헬퍼 ──────────────────────────────
    check("P0: 2027 입춘 KST == 2027-02-04 10:46", ck.term_kst(2027, 3).strftime("%Y-%m-%d %H:%M") == "2027-02-04 10:46",
          ck.term_kst(2027, 3))
    check("P0: 2026 입춘 KST == 2026-02-04 05:02", ck.term_kst(2026, 3).strftime("%Y-%m-%d %H:%M") == "2026-02-04 05:02",
          ck.term_kst(2026, 3))
    check("P0: term_at 은 UTC 유지(영수증 감사 추적용)",
          ck.term_at(2027, 3).strftime("%Y-%m-%d %H:%M") == "2027-02-04 01:46", ck.term_at(2027, 3))

    wins = [ck.jieqi_month_window(2027, m) for m in range(2, 13)] + [ck.jieqi_month_window(2028, 1)]
    kst_starts = [ck.jie_window_kst(w)[0] for w in wins]
    check("P0: 2027 12절기 월 시작 KST == 입춘 02-04 10:46 ~ 소한 2028-01-06 04:55",
          kst_starts[0].strftime("%Y-%m-%d %H:%M") == "2027-02-04 10:46"
          and kst_starts[-1].strftime("%Y-%m-%d %H:%M") == "2028-01-06 04:55",
          [d.strftime("%m-%d %H:%M") for d in kst_starts])
    kst_dates = {w["jieqi_name"]: ck.jie_window_kst(w)[0].strftime("%m-%d") for w in wins}
    check("P0: 하루 앞당겨졌던 6개월 KST 날짜 정확(경칩 03-06·입하 05-06·망종 06-06·입추 08-08·백로 09-08·입동 11-08)",
          kst_dates.get("경칩") == "03-06" and kst_dates.get("입하") == "05-06" and kst_dates.get("망종") == "06-06"
          and kst_dates.get("입추") == "08-08" and kst_dates.get("백로") == "09-08" and kst_dates.get("입동") == "11-08",
          kst_dates)

    # KASI 공식표: 1920~2100 · KST 날짜가 갈린 2건(1950 대한·2030 우수)
    check("P0/F-08: KASI 표 반영 — 1950 대한 KST 01-21 00:00 · 2030 우수 KST 02-19 00:00",
          ck.term_kst(1950, 2).strftime("%m-%d %H:%M") == "01-21 00:00"
          and ck.term_kst(2030, 4).strftime("%m-%d %H:%M") == "02-19 00:00",
          (ck.term_kst(1950, 2), ck.term_kst(2030, 4)))
    check("F-08: 1920~2100 절기표 201년×24 전 항목 존재 · 1900~1919 유지",
          all(n in dst.TERM_UTC[y] for y in range(1900, 2101) for n in range(1, 25))
          and dst.KASI_RANGE == (1920, 2100))
    bc = __import__("saju_engine.pillars", fromlist=["_boundary_check"])._boundary_check(ck.term_at(2027, 3) + timedelta(seconds=90), "jie")
    check("F-08: ±3분 경계 검사 — 90초 앞 절입은 within_3min True · within_1min False",
          bc["within_3min"] is True and bc["within_1min"] is False, bc)

    from api.view_builders import build_chart_payload, build_pair_payload  # noqa: E402
    from saju_engine.interpret import build_interpretation  # noqa: E402
    from saju_engine.classic_essay import build_classic_essay  # noqa: E402
    from saju_engine.flow_narrative import build_flow_narratives  # noqa: E402
    from saju_engine.newyear2027 import build_newyear_2027, _month_climate_gain_2027, build_zodiac_2027_all  # noqa: E402
    from saju_engine.manseryeok import build_manseryeok  # noqa: E402
    from saju_engine.child_weather import build_child_weather  # noqa: E402
    from saju_engine import pair_timing, pair_chemistry  # noqa: E402

    inp = {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"}
    payload = build_chart_payload(dict(inp))
    rc = payload["receipt"]
    blob = json.dumps(payload, ensure_ascii=False)
    check("P0: 응답 전체에 01:46 0건 · 10:46 · 2026-02-04 05:02 정상 출력",
          "01:46" not in blob and "10:46" in blob and "2026-02-04 05:02" in blob and "2026-02-03 20:02" not in blob)
    html = (WEB / "index.html").read_text(encoding="utf-8")
    check("P0: index.html 01:46 0건 · 내장 입춘표 KST(2026 05:02 · 2027 10:46)",
          "01:46" not in html and "2026-02-03 20:02" not in html)
    m = re.search(r'<script type="application/json" id="saju-ichun-data">(.*?)</script>', html, re.S)
    ich = json.loads(m.group(1)) if m else {}
    check("P0: saju-ichun-data 2026-02-04 05:02 · 2027-02-04 10:46",
          ich.get("2026") == "2026-02-04 05:02" and ich.get("2027") == "2027-02-04 10:46",
          (ich.get("2026"), ich.get("2027")))

    it = build_interpretation(rc)
    cl = build_classic_essay(rc)
    fn = build_flow_narratives(rc)
    ny = build_newyear_2027(rc)
    ms = build_manseryeok(rc)
    cw = build_child_weather(rc)
    mods_blob = json.dumps([it, cl, fn, ny, ms, cw], ensure_ascii=False)
    check("P0: 모든 문장 모듈에 01:46 · 2026-02-03 20:02 0건", "01:46" not in mods_blob and "2026-02-03 20:02" not in mods_blob)
    wr = cl["sections"][7]["rows"] if len(cl["sections"]) > 7 else []
    check("P0: 고전방 절기 월운 시작 2027-02-04 10:46 · 끝 2028-02-04 16:31",
          len(wr) == 12 and wr[0]["start"] == "2027-02-04 10:46" and wr[-1]["end"].startswith("2028-02-04"),
          (wr[0]["start"] if wr else None, wr[-1]["end"] if wr else None))
    check("P0/F-11: 흐름 서사 월 제목은 '입춘~경칩 (寅월) · 壬寅' 형식(절기명+월 혼동 제거)",
          "~" in fn["wolun"][0]["title"] and "(寅월)" in fn["wolun"][0]["title"]
          and all("~" in x["title"] for x in fn["wolun"]),
          fn["wolun"][0]["title"])

    # ── P1 (F-02·F-03): 조후 뼈대 복원 + 목표 단일화 + 방향 지표 ─────────────
    nc = rc["johu"]["natal_climate"]
    check("P1: natal_climate 에 relief(생존 할인) · state_label_ko(쉬운 라벨) 존재",
          isinstance(nc.get("relief"), dict) and "factor" in nc["relief"] and nc.get("state_label_ko"))
    check("P1: 보정 합계 상한 적용(CAP temp 1.3 · hum 0)",
          __import__("saju_engine.climate_correction", fromlist=["CLIMATE_CORRECTION_CAP"]).CLIMATE_CORRECTION_CAP == {"temp": 1.3, "hum": 0.0})

    # 합성 240명 분포 — 1200명 측정과 같은 경향(축 직교화 · 별명 편향 해소)
    charts = _synthetic(240)
    ts, hs = [], []
    ext = 0
    alias_cnt = {}
    flag_seen = None
    for c in charts:
        r = calculate(dict(c))
        n0 = r["johu"]["natal_climate"]
        ts.append(n0["temp_score"])
        hs.append(n0["hum_score"])
        if n0["extreme"]:
            ext += 1
        a = classify(n0["temp_score"], n0["hum_score"])["climate_alias_id"]
        alias_cnt[a] = alias_cnt.get(a, 0) + 1
        if flag_seen is None and (r["johu"]["structure_conditions"].get("johu_flag")):
            flag_seen = r
    corr = _corr(ts, hs)
    extreme_pct = 100.0 * ext / len(charts)
    max_share = 100.0 * max(alias_cnt.values()) / len(charts)
    check("P1: 합성 240명 |corr(온도,습도)| ≤ 0.30 (실측 %.3f)" % corr, abs(corr) <= 0.30, corr)
    check("P1: 합성 240명 극단 비율 8~20%% (실측 %.1f%%)" % extreme_pct, 8.0 <= extreme_pct <= 20.0, extreme_pct)
    check("P1: 합성 240명 10종 날씨 별명 전부 등장 · 최대 쏠림 ≤ 25%% (실측 %.1f%%)" % max_share,
          len(alias_cnt) == 10 and max_share <= 25.0, alias_cnt)
    check("P1(F-03): 목표 전환 override 폐지 — johu_target_override None · johu_flag 표지",
          rc["johu"]["structure_conditions"].get("johu_target_override") is None
          and "johu_flag" in rc["johu"]["structure_conditions"])
    check("P1(F-03): effective_target_elements == 120표 원문 need_elements",
          rc["three_axes"]["johu"]["effective_target_elements"] == rc["three_axes"]["johu"]["need_elements"],
          (rc["three_axes"]["johu"]["effective_target_elements"], rc["three_axes"]["johu"]["need_elements"]))
    if flag_seen is not None:
        check("P1(F-03): 표지가 켜진 명식도 목표는 원문 그대로(전환 없음)",
              flag_seen["johu"]["structure_conditions"]["johu_flag"] is not None
              and flag_seen["three_axes"]["johu"]["effective_target_elements"] == flag_seen["three_axes"]["johu"]["need_elements"],
              flag_seen["johu"]["structure_conditions"]["johu_flag"])

    # 방향 점수(해소+/심화−) 주지표 — 2027 월운 행 · 흐름 서사
    rows = ny["monthly"]
    check("P1: 2027 월운 12행에 direction · direction_label · benefit · gap_fill 노출",
          len(rows) == 12 and all(all(k in r for k in ("direction", "direction_label", "benefit", "gap_fill")) for r in rows)
          and all(r["direction"] in ("해소", "심화", "중립") for r in rows))
    check("P1: 흐름 서사 월운에 direction(해소/심화) · gap_fill 기록",
          all("direction" in x and "gap_fill" in x for x in fn["wolun"]))
    check("P1: 대운·세운 서사에 direction(해소/심화) 기록",
          all("direction" in x for x in fn["daeun"]) and all("direction" in x for x in fn["seun"]))

    # ── P2 (F-04~F-18) ────────────────────────────────────────────────────────
    # F-04: 신년운세 점수는 방향×2 + 공급×1.5 + 0.5×월운 기여만 — 합·충 가중 제거
    def _row_ok(r):
        want = round(2.0 * r["benefit"] + 1.5 * r["gap_fill"] + 0.5 * (float(r["temp_delta"]) + float(r["hum_delta"])), 2)
        return abs(want - r["score"]) < 0.015
    check("P2(F-04): 월별 점수 = 2×방향 + 1.5×필요 글자 공급 + 0.5×월운 기여 (합·충 가중 0)",
          all(_row_ok(r) for r in rows), [(r["score"], _row_ok(r)) for r in rows][:3])
    gains = _month_climate_gain_2027()
    z = build_zodiac_2027_all()
    horse = next((x for x in z["zodiac"] if x.get("key") == "horse"), None)
    top3 = sorted(gains, key=lambda g: (-g["gain"], g["num"]))[:3]
    want_branches = {g["branch"] for g in top3}
    got_branches = {re.search(r"\(([^)]+)\)", lab).group(1) for lab in (horse or {}).get("good_months", []) if re.search(r"\(([^)]+)\)", lab)}
    check("P2(F-04): 띠별 좋은 달 = 2027 월별 조후 방향(gain) 상위 3달",
          horse is not None and len(horse.get("good_months") or []) == 3 and got_branches == want_branches,
          (top3, (horse or {}).get("good_months")))

    # F-06: 건록격/양인격 명칭 오류 — 월지가 실제 건록/양인이 아닐 때 금지
    bad_gyeok = []
    for c in _synthetic(160, seed=7):
        r = calculate(dict(c))
        name = (r["three_axes"]["gyeokguk"].get("structure") or "")
        dm = r["pillars"]["day"]["stem"]
        mb = r["pillars"]["month"]["branch"]
        if name.startswith("건록격") and LIFE_STAGE[dm]["건록"] != mb:
            bad_gyeok.append((dm, mb, name))
    check("P2(F-06): 건록격은 월지가 실제 일간의 건록 자리일 때만(오표기 0건)", not bad_gyeok, bad_gyeok[:3])

    # F-07: 사령 라벨 '절입 후 경과일'
    s2 = json.dumps(cl["sections"][1], ensure_ascii=False)
    check("P2(F-07): 사령 라벨은 '절입 후 경과일·절입 시각으로부터' (생일 후·출생 시각으로부터 0건)",
          ("절입 후 경과일" in s2 or "절입 시각으로부터" in s2) and "생일 후" not in s2 and "출생 시각으로부터" not in s2)

    # F-10: 과습 → 장마·고습 케어(여름 더위 조언 아님)
    humid_child = None
    for c in _synthetic(200, seed=99):
        r = calculate(dict(c))
        n0 = r["johu"]["natal_climate"]
        if n0["hum_score"] >= 2.0 or n0["hum_label"] in ("過濕", "濕"):
            humid_child = build_child_weather(r)
            break
    seasons = (humid_child or {}).get("health_seasons", {}).get("seasons", []) if humid_child else []
    check("P2(F-10): 과습 원국 아동 건강 주의 계절에 '장마·고습' 포함(여름 단독 매핑 제거)",
          any(s.get("title", "").startswith("눅눅") or s.get("season") == "장마·고습" for s in seasons), seasons)

    # F-12: 세운 창 통일(johu_chain 2026~)
    check("P2(F-12): johu_chain 세운 창 시작 2026(flow_narrative와 통일)", DEFAULT_SEUN_START == 2026, DEFAULT_SEUN_START)
    # F-13: 중립 원국 반대 무게추 라벨 '가운데'
    check("P2(F-13): analysis 반대 무게추 중립 라벨('暖·燥熱' 하드코딩 제거)",
          "가운데" in (ROOT / "saju_engine" / "analysis.py").read_text(encoding="utf-8")
          and '"暖·燥熱"' not in (ROOT / "saju_engine" / "analysis.py").read_text(encoding="utf-8"))
    # F-14: 억부 대표 용신
    check("P2(F-14): three_axes.eokbu.primary_yong_element 제공",
          rc["three_axes"]["eokbu"].get("primary_yong_element") in ("木", "火", "土", "金", "水"),
          rc["three_axes"]["eokbu"].get("primary_yong_element"))

    # ── 문장 쉬움 감사(★47행 핵심 치환) ─────────────────────────────────────
    check("문장: 궁합 제목 — 서로의 자리에서 보기 · 앞으로 5년 인연의 물결 · 상대가 본 속마음 · 화해하는 세 걸음 · 인연이 이어진 자리",
          pair_chemistry.TITLES["persp"] == "서로의 자리에서 보기"
          and pair_chemistry.TITLES["wave"] == "앞으로 5년, 두 사람 인연의 물결"
          and pair_chemistry.TITLES["heart"] == "상대가 본 속마음"
          and pair_chemistry.TITLES["heal"] == "오래 가는 해법 · 화해하는 세 걸음"
          and pair_chemistry.TITLES["attraction"] == "첫 끌림 · 인연이 이어진 자리",
          {k: pair_chemistry.TITLES[k] for k in ("persp", "wave", "heart", "heal", "attraction")})
    check("문장: 궁합 관계 라벨 — 서로 채워 줌(반대 기운) / 같은 방향(닮은 기운) / 가운데",
          pair_timing.RELATION_COMPLEMENT == "서로 채워 줌(반대 기운)"
          and pair_timing.RELATION_SAME == "같은 방향(닮은 기운)"
          and pair_timing.RELATION_NEUTRAL == "가운데")
    check("문장: 궁합 주의 문구 — 점수나 좋고 나쁨을 단정하지 않아요(길흉·부호·교운 0건)",
          "좋고 나쁨" in pair_timing.CAUTION_NOTE and "길흉" not in pair_timing.CAUTION_NOTE
          and "부호" not in pair_timing.CAUTION_NOTE and "교운" not in pair_timing.CAUTION_NOTE)
    check("문장: index.html · 엔진 문장에 역지사지 0건",
          "역지사지" not in html and "역지사지" not in mods_blob and "역지사지" not in json.dumps(pair_chemistry.export_table(), ensure_ascii=False))

    dev_codes = ("§3", "§15", "sensitive_cell", "HOT_SEASON_CONFLICT", "후보안", "득령=False", "플래그")
    leaks = [w for w in dev_codes if w in mods_blob]
    check("문장(★62~67): 고전방·조후·해석 문장에 내부 개발 코드 0건", not leaks, leaks)

    disp_blob = json.dumps([it["headline"], payload["view"]["climateLabel"], payload["view"]["climate"],
                            ny["one_line"], ny["monthly"][0]["temp_label"]], ensure_ascii=False)
    check("문장: 온도·습도 라벨은 쉬운 말(한겨울처럼 아주 차가움·초여름처럼 따뜻함 등) — 極寒/燥熱/偏寒/過濕 라벨 0건",
          not any(w in disp_blob for w in ("極寒", "燥熱", "偏寒", "偏暖", "過濕", "過燥", "偏濕", "偏燥"))
          and ("처럼" in payload["view"]["climateLabel"] or "고름" in payload["view"]["climateLabel"]),
          payload["view"]["climateLabel"])
    check("문장: 해석 문장에 '일간(나를 뜻하는 글자)' · '타고난 여덟 글자' 쉬운 풀이 포함",
          "일간(나를 뜻하는 글자)" in it["headline"] and "여덟 글자(원국" in it["headline"]
          and "타고난 여덟 글자의 온도·습도 균형" in it["personality"])
    pp = build_pair_payload({
        "person_a": {"birth_date": "1985-03-15", "birth_time": "10:00", "gender": "F", "location": "Seoul"},
        "person_b": {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
        "start_year": 2026, "years": 5})
    ps = pp.get("pair_summary", "")
    check("문장: 궁합 요약에 '10년 흐름' · '흐름이 바뀌는 날' · '좋고 나쁨을 단정하지 않고' 포함",
          "10년 흐름" in ps and "흐름이 바뀌는 날" in ps and "좋고 나쁨을 단정하지 않고" in ps, ps[:160])
    check("문장: 궁합 응답에 '보완(부호 반대)' · '동조(같은 방향)' 0건",
          "보완(부호 반대)" not in json.dumps(pp, ensure_ascii=False) and "동조(같은 방향)" not in json.dumps(pp, ensure_ascii=False))

    cfg = (WEB / "config.js").read_bytes()
    check("config.js 불변(832 B · SHA256 유지) · sig 제거 유지",
          len(cfg) == 832 and hashlib.sha256(cfg).hexdigest() == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99"
          and "SJC-" not in html and all(w not in html for w in ("미혼", "기혼", "marital_status")))

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
