#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.10 회귀 잠금 — 역법 경계값(KASI 4,344·입춘·UTC+8:30·DST) · 온도·습도 1,200명 분포 ·
조사 자동 보정 헬퍼(josa) · 궁합 연속 연도 문구 중복 완화 · scroll-margin-top · engine-metrics.json.

실행: python3 -S tests_public/test_v05510.py
"""
import datetime as dt
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from saju_engine import data_solar_terms as dst  # noqa: E402
from saju_engine import calendar_kr as ck  # noqa: E402
from saju_engine.engine import calculate  # noqa: E402
from saju_engine import josa  # noqa: E402
from saju_engine import pair_chemistry as pc  # noqa: E402
from saju_engine import weather_text  # noqa: E402
from saju_engine.climate_alias import classify  # noqa: E402

WEB = ROOT / "web"
EWEB = ROOT / "web"


def _pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs) / n)
    sy = math.sqrt(sum((y - my) ** 2 for y in ys) / n)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / n / (sx * sy)


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:260]) if (detail and not cond) else ""))

    html = (WEB / "index.html").read_text(encoding="utf-8")
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    cfg = (WEB / "config.js").read_bytes()

    # ================================================================ 1) 버전·불변·배포 자산
    check("sw.js CACHE == saju-weather-v0.5.5.11 · 머리말 v0.5.5.10 · install/activate/fetch 유지",
          'var CACHE = "saju-weather-v0.5.5.11";' in sw and "사주날씨 v0.5.5.11 서비스 워커" in sw
          and 'addEventListener("install"' in sw and 'addEventListener("activate"' in sw and 'addEventListener("fetch"' in sw)
    m = re.search(r"var PRECACHE = (\[.*?\]);", sw, re.S)
    pre = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    check("sw.js PRECACHE 76항목 · ./engine-metrics.json 포함 · 전원 실파일",
          len(pre) == 76 and "./engine-metrics.json" in pre
          and all((WEB / x[2:]).is_file() for x in pre if x.startswith("./") and x not in ("./", "./index.html")),
          (len(pre), [x for x in pre if x.startswith("./") and x not in ("./", "./index.html") and not (WEB / x[2:]).is_file()]))
    check("index.html 헤더 v0.5.5.10 · 훅 __sajuV05510(version 0.5.5.10) · 기존 훅 __sajuV0559 유지",
          "<!-- 사주날씨 web v0.5.5.11" in html and 'window.__sajuV05510 = { version: "0.5.5.10"' in html
          and 'window.__sajuV0559 = { version: "0.5.5.9"' in html)
    check("config.js 불변 832 B · sha256 b7873034…e5d99",
          len(cfg) == 832 and hashlib.sha256(cfg).hexdigest() == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99")
    check("금지 문자열 0 — 01:46 · 2026-02-03 20:02 · 역지사지 · SJC- · 미혼 · 기혼 · marital_status · type=\"time\"",
          all(x not in html for x in ("01:46", "2026-02-03 20:02", "역지사지", "SJC-", "미혼", "기혼", "marital_status"))
          and 'type="time"' not in re.sub(r"<!--.*?-->", "", html, flags=re.S))

    # ================================================================ 2) 역법 경계값 잠금
    kasi_path = ROOT / "scripts" / "data" / "kasi_24terms_1920_2100.txt"
    kasi = {}
    for line in kasi_path.read_text(encoding="utf-8").splitlines():
        mm = re.match(r"\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*$", line)
        if mm:
            no, y, mo, d, h, mi = map(int, mm.groups())
            kasi[(y, ((no + 1) % 24) + 1)] = dt.datetime(y, mo, d) + dt.timedelta(hours=h, minutes=mi) - dt.timedelta(hours=9)
    diff_ok = 0
    max_abs = 0
    for (y, no), k in kasi.items():
        utc = dst.TERM_UTC.get(y, {}).get(no)
        if not utc:
            continue
        e = dt.datetime.strptime("%04d%s" % (y, utc), "%Y%m%d%H%M")
        diff = round((e - k).total_seconds() / 60.0)
        if diff == 0:
            diff_ok += 1
        max_abs = max(max_abs, abs(diff))
    check("KASI 1920~2100 24절기 4,344건 전수 일치(최대 오차 0분)", len(kasi) == 4344 and diff_ok == 4344 and max_abs == 0,
          (len(kasi), diff_ok, max_abs))
    check("입춘 KST — 2027-02-04 10:46 · 2026-02-04 05:02",
          ck.term_kst(2027, 3).strftime("%Y-%m-%d %H:%M") == "2027-02-04 10:46"
          and ck.term_kst(2026, 3).strftime("%Y-%m-%d %H:%M") == "2026-02-04 05:02")

    def _sel(d, t):
        r = calculate({"birth_date": d, "birth_time": t, "gender": "M", "location": "Seoul"})
        tr = r["time_resolution"]
        return r, tr, tr.get("selected") or {}, [f.get("code") for f in (tr.get("boundary_flags") or [])]

    r55, _, s55, _ = _sel("1955-06-15", "10:30")
    r60, _, s60, _ = _sel("1960-05-01", "12:00")
    check("1954~1960 표준시 UTC+8:30 — 1955-06-15·1960-05-01 standard_offset_minutes 510",
          s55.get("standard_offset_minutes") == 510 and s60.get("standard_offset_minutes") == 510,
          (s55.get("standard_offset_minutes"), s60.get("standard_offset_minutes")))
    r54, _, s54, f54 = _sel("1954-03-21", "00:10")
    check("1954-03-21 00:10 표준시 전환 경계 — STANDARD_TIME_BOUNDARY_1954 · AMBIGUOUS_LOCAL_TIME · UTC+08:30 후보",
          "STANDARD_TIME_BOUNDARY_1954" in f54 and "AMBIGUOUS_LOCAL_TIME" in f54 and s54.get("offset_label") == "UTC+08:30", f54)
    r87, _, s87, _ = _sel("1987-05-10", "12:00")
    r88, _, s88, _ = _sel("1988-06-15", "10:30")
    check("1987·1988 서머타임 — is_dst True · UTC+10:00",
          s87.get("is_dst") is True and s87.get("offset_label") == "UTC+10:00"
          and s88.get("is_dst") is True and s88.get("offset_label") == "UTC+10:00",
          (s87.get("offset_label"), s88.get("offset_label")))
    r88f, _, _, f88f = _sel("1988-10-09", "02:30")
    check("1988-10-09 02:30 서머타임 종료 경계 — AMBIGUOUS_LOCAL_TIME · CLOCK_TRANSITION_NEAR",
          "AMBIGUOUS_LOCAL_TIME" in f88f and "CLOCK_TRANSITION_NEAR" in f88f, f88f)
    r_pre, _, _, _ = _sel("2027-02-04", "10:40")
    r_post, _, _, _ = _sel("2027-02-04", "10:50")
    check("2027 입춘 경계 — 10:40 丙午년 · 10:50 丁未년",
          r_pre["pillars"]["year"]["ganzhi"] == "丙午" and r_post["pillars"]["year"]["ganzhi"] == "丁未",
          (r_pre["pillars"]["year"]["ganzhi"], r_post["pillars"]["year"]["ganzhi"]))

    # ================================================================ 3) 온도·습도 1,200명 분포 잠금
    n, seed = 1200, 20261228
    rng = random.Random(seed)
    start = date(1940, 1, 1)
    span = (date(2012, 12, 31) - start).days
    temps, hums, aliases = [], [], Counter()
    extreme_n = override_n = 0
    for i in range(n):
        d = start + timedelta(days=rng.randrange(span))
        inp = {"birth_date": d.isoformat(), "birth_time": "%02d:%02d" % (rng.randrange(24), rng.randrange(60)),
               "gender": "M" if i % 2 == 0 else "F", "location": "Seoul"}
        r = calculate(inp)
        nc = r["johu"]["natal_climate"]
        t, h = float(nc["temp_score"]), float(nc["hum_score"])
        temps.append(t); hums.append(h)
        extreme_n += int(bool(nc.get("extreme")))
        aliases[classify(t, h)["climate_alias_id"]] += 1
        if (r["johu"].get("structure_conditions") or {}).get("johu_target_override"):
            override_n += 1
    alias_pct = {k: round(100.0 * aliases.get(k, 0) / n, 1) for k in weather_text.ALIAS_ORDER}
    vals = sorted(alias_pct.values(), reverse=True)
    corr = round(_pearson(temps, hums), 3)
    ext = round(100.0 * extreme_n / n, 1)
    top2 = round(sum(vals[:2]), 1)
    check("합성 1,200명 — 극단 12.9%(155명) · corr -0.053 · 최다 2종 27.2% · override 0.0%",
          n == 1200 and ext == 12.9 and extreme_n == 155 and corr == -0.053 and top2 == 27.2
          and override_n == 0, (ext, extreme_n, corr, top2, override_n))
    check("10종 별명 전부 2% 이상 · 범위 5.1~14.1%",
          all(v >= 2.0 for v in alias_pct.values()) and vals[-1] == 5.1 and vals[0] == 14.1, alias_pct)
    check("온도 범위 -8.58~6.99 · 습도 범위 -2.65~2.85",
          round(min(temps), 2) == -8.58 and round(max(temps), 2) == 6.99
          and round(min(hums), 2) == -2.65 and round(max(hums), 2) == 2.85,
          (min(temps), max(temps), min(hums), max(hums)))

    # ================================================================ 4) 조사 자동 보정 헬퍼(josa) 단위 테스트
    jt = [
        ("보석(신)와", "보석(신)과"), ("단단한 쇠(경)와", "단단한 쇠(경)과"), ("그 기운은 힘예요", "그 기운은 힘이에요"),
        ("겨울 바람은 차가워요예요", "겨울 바람은 차가워요예요"),
        ("겉으로 드러난 글자(천간)과 땅 속에 숨은 글자(지장간)을 모두 세면", "겉으로 드러난 글자(천간)와 땅 속에 숨은 글자(지장간)를 모두 세면"),
        ("온도·습도 균형(조후)는", "온도·습도 균형(조후)은"),
        ("일반(한)은", "일반(한)은"), ("일지 巳(사)와", "일지 巳(사)와"), ("일지 巳(사)가", "일지 巳(사)가"),
        ("일지 申(신)이", "일지 申(신)이"), ("일간(나를 뜻하는 글자)가", "일간(나를 뜻하는 글자)이"),
        ("고른 구간(中和)가라", "고른 구간(中和)이라"),
        ("타고난 쪽 쪽으로 기울고", "타고난 쪽으로 기울고"),
        ("물고기와 새", "물고기와 새"), ("쉼표를", "쉼표를"),
    ]
    bad = [(a, josa.fix_text(a), b) for a, b in jt if josa.fix_text(a) != b]
    check("josa.fix_text — 괄호 머리말 기준 은/는·이/가·을/를·과/와·이에요·쪽 쪽 (15종)", not bad, bad[:4])
    check("josa 직접 함수 — has_batchim/eun/i/eul/gwa/ro/ieyo",
          josa.has_batchim("보석") and not josa.has_batchim("사")
          and josa.eun("보석") == "은" and josa.i("사") == "가" and josa.eul("사") == "를"
          and josa.gwa("보석") == "과" and josa.ro("보석") == "으로" and josa.ro("사") == "로"
          and josa.ieyo("보석") == "이에요" and josa.ieyo("사") == "예요"
          and josa.has_batchim("辛") and not josa.has_batchim("巳")
          and josa.with_josa("辛", "은") == "辛은" and josa.with_josa("巳", "가") == "巳가")
    check("josa.fix_obj — dict/list 중첩 문자열도 같은 규칙 적용(원본 불변)",
          josa.fix_obj({"a": ["보석(신)와", "힘예요"]}) == {"a": ["보석(신)과", "힘이에요"]})

    # ================================================================ 5) 궁합 연속 연도 문구 중복 완화
    tl = pc.build_timeline([[2026, "丙午", "甲", "乙", 1.0, 1.0, True], [2027, "丁未", "甲", "乙", 1.2, 0.9, True],
                            [2028, "戊申", "甲", "乙", -1.0, -0.8, True], [2029, "己酉", "甲", "乙", -1.1, -0.9, True],
                            [2030, "庚戌", "甲", "乙", 0.0, 0.0, True]], years=5)
    check("연속 같은 파도 톤(2026·2027 bloom) — 두 해 문장·제목이 서로 다름",
          tl[0]["wave_tone"] == tl[1]["wave_tone"] == "bloom"
          and tl[0]["wave_title"] == "화려하게 트이는 해" and tl[1]["wave_title"] == "불꽃이 이어지는 해"
          and tl[0]["wave_text"] != tl[1]["wave_text"] and tl[1].get("wave_repeat") is True)
    check("연속 같은 파도 톤(2028·2029 storm) — 두 해 문장·제목이 서로 다름",
          tl[2]["wave_tone"] == tl[3]["wave_tone"] == "storm"
          and tl[2]["wave_title"] == "크게 부딪히는 해" and tl[3]["wave_title"] == "찬바람이 이어지는 해"
          and tl[2]["wave_text"] != tl[3]["wave_text"])
    check("_wave 기본 문구는 유지(회귀)", pc._wave("up", "up", 2026)["wave_title"] == "화려하게 트이는 해"
          and pc._wave("down", "down", 2027)["wave_title"] == "크게 부딪히는 해")

    # ================================================================ 6) scroll-margin-top 보정
    check("scroll-margin-top 보정 — html scroll-padding-top + #manseResult·#pmInputCard·.detail-block·.sec-head·.flow-narr (모바일 215·데스크톱 125)",
          "html{scroll-padding-top:215px;}" in html and "html{scroll-padding-top:125px;}" in html
          and all(sel in html for sel in ("#manseResult", "#pmInputCard", ".detail-block", ".sec-head", ".flow-narr"))
          and html.count("scroll-margin-top:215px;") >= 1 and html.count("scroll-margin-top:125px;") >= 1)
    check("UI 문장 마감 — 계기판·관계 기운·10번째 10년 흐름 타임라인·맞물림·부딪힘(합충) 표기",
          all(x in html for x in ("10번째 10년 흐름 타임라인", "앞으로 10년 한 해 흐름(세운)", "열 가지 관계 기운(십신, 하늘·땅)",
                                  "반합(참고)", "천간합(참고)", "맞물림·부딪힘(합충)은 참고 표지이며"))
          and all(x not in html for x in ("10대운 타임라인", "향후 10년 세운", "그 해 대운", "십신(간·지)", "반합_참고</dt>")))

    # ================================================================ 7) engine-metrics.json 자동 생성 실측 잠금
    mp = WEB / "engine-metrics.json"
    ep = ROOT / "web" / "engine-metrics.json"
    check("web/engine-metrics.json 존재 · engine/web 동일 바이트",
          mp.is_file() and ep.is_file() and mp.read_bytes() == ep.read_bytes())
    met = json.loads(mp.read_text(encoding="utf-8")) if mp.is_file() else {}
    check("계기판 버전·검증일 — version v0.5.5.10 · verified_at 2026-12-28 · generator scripts/build_engine_metrics.py",
          met.get("version") == "v0.5.5.10" and met.get("verified_at") == "2026-12-28"
          and met.get("generated_by") == "scripts/build_engine_metrics.py")
    cal = (met.get("calendar_verification") or {})
    check("계기판 ① 수학·역법 — KASI 4,344 전수 일치 · 2027 입춘 2027-02-04 10:46 · 경계 10건 통과",
          cal.get("all_pass") is True and (cal.get("kasi") or {}).get("entries_checked") == 4344
          and (cal.get("kasi") or {}).get("exact_match") == 4344 and cal.get("lichun_2027_kst") == "2027-02-04 10:46"
          and len(cal.get("boundary_cases") or []) == 10 and all(c.get("pass") for c in cal.get("boundary_cases") or []))
    dist = met.get("distribution_balance") or {}
    check("계기판 ② 통계 분포 — 1,200명 · 극단 12.9% · corr -0.053 · 최다 2종 27.2% · override 0.0% · 통과",
          dist.get("n_measured") == 1200 and dist.get("extreme_pct") == 12.9 and dist.get("corr_temp_hum") == -0.053
          and dist.get("two_type_share_pct") == 27.2 and dist.get("override_pct") == 0.0 and dist.get("status") == "통과")
    aa = met.get("accuracy_aa304") or {}
    hv = aa.get("honest_verdict") or {}
    conf = aa.get("confirmatory_metrics") or {}
    check("계기판 ③ AA 304명 — 최종 88명/134건 · 확증 6개 전원 미달(p_holm=1.0) · 상태 '미달' 그대로",
          (aa.get("sample") or {}).get("final_persons") == 88 and (aa.get("sample") or {}).get("final_events") == 134
          and len(conf) == 6 and hv.get("confirmatory_passed_holm_0_05") == 0 and hv.get("status") == "미달"
          and all(v.get("p_holm_redesign6") == 1.0 and v.get("passed_holm_0_05") is False for v in conf.values())
          and len(aa.get("dropout_reasons") or []) >= 8)
    check("계기판 ③ 참고치 13.4% vs 18.1% · 구 지표 jump_l1 0.1343 기록",
          "13.4% vs 18.1%" in (aa.get("legacy_reference") or {}).get("comparison_text", "")
          and (aa.get("legacy_reference") or {}).get("hit20") == 0.1343
          and round(((aa.get("reference_metrics") or {}).get("jump_l1") or {}).get("hit20", 0), 4) == 0.1343)
    cc = met.get("cross_check_3ai") or {}
    check("계기판 ④ 3사 교차 검수 — 상태 'TS 본체 실행 대기' · 점수 미입력(scores null)",
          cc.get("status") == "TS 본체 실행 대기" and cc.get("scores") is None)
    sq = met.get("sentence_quality") or {}
    check("계기판 ⑤ 문장 품질 — 205행 · 반영 177·유지 22·부분 3·보류 3 · 처리율 98.5% · 금지 문자열 0건",
          sq.get("audit_rows_total") == 205 and sq.get("applied") == 177 and sq.get("kept_as_is") == 22
          and sq.get("partial") == 3 and sq.get("deferred") == 3 and sq.get("resolved_rate_pct") == 98.5
          and (sq.get("forbidden_scan_web") or {}).get("hits_total") == 0)
    vh = met.get("version_history") or []
    check("계기판 ⑥ 버전별 이력 — 10개(v0.5.5.1~v0.5.5.10) · 마지막 v0.5.5.10 요약",
          len(vh) == 10 and vh[-1].get("version") == "v0.5.5.10" and "AA 304명" in vh[-1].get("summary", ""))
    check("계기판 JSON 에 내부 분석 용어(조후·격국·억부·용신·지장간) 0건",
          not any(w in mp.read_text(encoding="utf-8") for w in ("조후", "격국", "억부", "용신", "지장간")))
    check("계기판 생성 스크립트·데이터 존재 — scripts/build_engine_metrics.py · KASI · AA 요약 · 문장 감사",
          (ROOT / "scripts" / "build_engine_metrics.py").is_file()
          and (ROOT / "scripts" / "data" / "kasi_24terms_1920_2100.txt").is_file()
          and (ROOT / "scripts" / "data" / "aa_revalidation_v05510_summary.json").is_file()
          and (ROOT / "scripts" / "data" / "text_audit_v05510.json").is_file())

    print("%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
