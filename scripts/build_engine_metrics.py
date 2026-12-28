#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사주날씨 엔진 계기판(engine-metrics.json) 자동 생성 — v0.5.5.10.

수기 입력 없이 실제 측정값을 모아 `web/engine-metrics.json`을 만든다.
  ① 수학·역법 검증   — KASI 4,344건 전수 대조 + 경계값 재계산
  ② 통계 분포 균형   — 합성 1,200명(시드 고정) 극단 비율·상관·최다 2종 쏠림·10종 범위
  ③ 적중도·AA 검증   — scripts/data/aa_revalidation_v05510_summary.json (AA 304명 재측정 집계)
  ④ 3사 교차 검수    — 상태만 기록(TS 본체가 브라우저로 외부 AI 3사 채점 예정)
  ⑤ 문장 품질        — 205행 감사 최종 반영률 + 금지 문자열 스캔
  ⑥ 버전별 이력 요약

사용:
  python3 scripts/build_engine_metrics.py [--out web/engine-metrics.json] [--skip-distribution]
"""
import argparse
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

VERSION = "v0.5.5.10"
VERIFIED_AT = "2026-12-28"
DATA = Path(__file__).resolve().parent / "data"

FORBIDDEN_WEB = ("01:46", "2026-02-03 20:02", "역지사지", "SJC-", "미혼", "기혼", "marital_status", 'type="time"')

BOUNDARY_CASES = [
    {"label": "2027 입춘 KST", "kind": "term", "year": 2027, "term_no": 3, "expect_kst": "2027-02-04 10:46"},
    {"label": "2026 입춘 KST", "kind": "term", "year": 2026, "term_no": 3, "expect_kst": "2026-02-04 05:02"},
    {"label": "1955-06-15 10:30 (UTC+8:30)", "birth_date": "1955-06-15", "birth_time": "10:30", "expect_offset_minutes": 510},
    {"label": "1960-05-01 12:00 (UTC+8:30)", "birth_date": "1960-05-01", "birth_time": "12:00", "expect_offset_minutes": 510},
    {"label": "1987-05-10 12:00 (DST +60)", "birth_date": "1987-05-10", "birth_time": "12:00", "expect_dst": True},
    {"label": "1988-06-15 10:30 (DST +60)", "birth_date": "1988-06-15", "birth_time": "10:30", "expect_dst": True},
    {"label": "1988-10-09 02:30 (DST 종료 경계)", "birth_date": "1988-10-09", "birth_time": "02:30", "expect_flag": "AMBIGUOUS_LOCAL_TIME"},
    {"label": "1954-03-21 00:10 (표준시 전환 경계)", "birth_date": "1954-03-21", "birth_time": "00:10", "expect_flag": "STANDARD_TIME_BOUNDARY_1954"},
    {"label": "2027 입춘 6분 전", "birth_date": "2027-02-04", "birth_time": "10:40", "expect_year": "丙午"},
    {"label": "2027 입춘 4분 후", "birth_date": "2027-02-04", "birth_time": "10:50", "expect_year": "丁未"},
]


def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs) / n)
    sy = math.sqrt(sum((y - my) ** 2 for y in ys) / n)
    if sx == 0 or sy == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / n / (sx * sy)


def measure_distribution():
    from saju_engine.engine import calculate
    from saju_engine.climate_alias import classify
    from saju_engine.weather_text import ALIAS_ORDER, ALIASES

    n, seed = 1200, 20261228
    rng = random.Random(seed)
    start = date(1940, 1, 1)
    span = (date(2012, 12, 31) - start).days
    temps, hums, aliases, label_t, label_h = [], [], Counter(), Counter(), Counter()
    extreme_n = override_n = skipped = 0
    months = {}
    for i in range(n):
        d = start + timedelta(days=rng.randrange(span))
        inp = {"birth_date": d.isoformat(), "birth_time": "%02d:%02d" % (rng.randrange(24), rng.randrange(60)),
               "gender": "M" if i % 2 == 0 else "F", "location": "Seoul"}
        r = calculate(inp)
        if not r.get("ok"):
            skipped += 1
            continue
        nc = r["johu"]["natal_climate"]
        t, h = float(nc["temp_score"]), float(nc["hum_score"])
        temps.append(t); hums.append(h)
        ext = bool(nc.get("extreme"))
        extreme_n += int(ext)
        cls = classify(t, h)
        aliases[cls["climate_alias_id"]] += 1
        label_t[nc["temp_label"]] += 1
        label_h[nc["hum_label"]] += 1
        ov = (r["johu"].get("structure_conditions") or {}).get("johu_target_override")
        if ov:
            override_n += 1
        mb = r["pillars"]["month"]["branch"]
        ms = months.setdefault(mb, {"n": 0, "t": 0.0, "ext": 0})
        ms["n"] += 1; ms["t"] += t; ms["ext"] += int(ext)
    nm = len(temps)
    alias_pct = {k: round(100.0 * aliases.get(k, 0) / nm, 1) for k in ALIAS_ORDER}
    vals = sorted(alias_pct.values(), reverse=True)
    month_mean = {b: {"n": v["n"], "mean_temp": round(v["t"] / v["n"], 2),
                      "extreme_pct": round(100.0 * v["ext"] / v["n"], 1)} for b, v in sorted(months.items())}
    res = {
        "n_requested": n, "n_measured": nm, "skipped": skipped, "seed": seed,
        "extreme_pct": round(100.0 * extreme_n / nm, 1), "extreme_n": extreme_n,
        "corr_temp_hum": round(pearson(temps, hums), 3),
        "alias_pct": alias_pct,
        "alias_name": {k: ALIASES[k]["name"] for k in ALIAS_ORDER},
        "alias_min_pct": vals[-1], "alias_max_pct": vals[0],
        "two_type_share_pct": round(sum(vals[:2]), 1),
        "override_pct": round(100.0 * override_n / nm, 1),
        "temp_mean": round(sum(temps) / nm, 2), "temp_min": round(min(temps), 2), "temp_max": round(max(temps), 2),
        "hum_mean": round(sum(hums) / nm, 2), "hum_min": round(min(hums), 2), "hum_max": round(max(hums), 2),
        "temp_label_pct": {k: round(100.0 * v / nm, 1) for k, v in sorted(label_t.items(), key=lambda kv: -kv[1])},
        "hum_label_pct": {k: round(100.0 * v / nm, 1) for k, v in sorted(label_h.items(), key=lambda kv: -kv[1])},
        "month_mean": month_mean,
    }
    res["status"] = "통과" if (res["extreme_pct"] <= 20.0 and abs(res["corr_temp_hum"]) <= 0.2
                           and res["two_type_share_pct"] <= 40.0 and res["override_pct"] == 0.0
                           and res["alias_min_pct"] >= 2.0) else "주의"
    res["criteria"] = {
        "extreme_pct_le_20": res["extreme_pct"] <= 20.0,
        "abs_corr_le_0_2": abs(res["corr_temp_hum"]) <= 0.2,
        "two_type_share_le_40": res["two_type_share_pct"] <= 40.0,
        "override_zero": res["override_pct"] == 0.0,
        "every_alias_ge_2pct": res["alias_min_pct"] >= 2.0,
        "alias_range_pct": [res["alias_min_pct"], res["alias_max_pct"]],
    }
    return res


def verify_calendar():
    from saju_engine import data_solar_terms as dst
    from saju_engine import calendar_kr as ck
    from saju_engine.engine import calculate

    kasi_path = DATA / "kasi_24terms_1920_2100.txt"
    kasi = {}
    for line in kasi_path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*$", line)
        if m:
            no, y, mo, d, h, mi = map(int, m.groups())
            kasi[(y, ((no + 1) % 24) + 1)] = dt.datetime(y, mo, d) + dt.timedelta(hours=h, minutes=mi) - dt.timedelta(hours=9)
    diffs = Counter()
    max_abs = 0
    missing = 0
    for (y, no), k in kasi.items():
        utc = dst.TERM_UTC.get(y, {}).get(no)
        if not utc:
            missing += 1
            continue
        e = dt.datetime.strptime("%04d%s" % (y, utc), "%Y%m%d%H%M")
        diff = round((e - k).total_seconds() / 60.0)
        diffs[diff] += 1
        max_abs = max(max_abs, abs(diff))
    kasi_res = {
        "source_file": "scripts/data/kasi_24terms_1920_2100.txt",
        "source_sha256": hashlib.sha256(kasi_path.read_bytes()).hexdigest(),
        "entries_checked": len(kasi), "missing_in_engine": missing,
        "exact_match": diffs.get(0, 0), "max_abs_diff_minutes": max_abs,
        "diff_histogram": dict(diffs),
    }

    cases = []
    for c in BOUNDARY_CASES:
        item = {"label": c["label"]}
        if c.get("kind") == "term":
            kst = ck.term_kst(c["year"], c["term_no"]).strftime("%Y-%m-%d %H:%M")
            item.update({"expected_kst": c["expect_kst"], "actual_kst": kst, "pass": kst == c["expect_kst"]})
        else:
            r = calculate({"birth_date": c["birth_date"], "birth_time": c["birth_time"], "gender": "M", "location": "Seoul"})
            tr = r.get("time_resolution") or {}
            sel = tr.get("selected") or {}
            flags = [f.get("code") for f in (tr.get("boundary_flags") or [])]
            ok = True
            if "expect_offset_minutes" in c:
                ok = sel.get("standard_offset_minutes") == c["expect_offset_minutes"]
            if "expect_dst" in c:
                ok = bool(sel.get("is_dst")) is c["expect_dst"]
            if "expect_flag" in c:
                ok = c["expect_flag"] in flags
            if "expect_year" in c:
                ok = (r["pillars"]["year"]["ganzhi"] == c["expect_year"])
            item.update({
                "birth": "%s %s" % (c["birth_date"], c["birth_time"]),
                "pillars": " ".join(r["pillars"][p]["ganzhi"] for p in ("year", "month", "day", "hour")),
                "offset_label": sel.get("offset_label"), "standard_offset_minutes": sel.get("standard_offset_minutes"),
                "is_dst": sel.get("is_dst"), "flags": flags, "pass": bool(ok),
            })
        cases.append(item)
    lichun_2027 = ck.term_kst(2027, 3).strftime("%Y-%m-%d %H:%M")
    lichun_2026 = ck.term_kst(2026, 3).strftime("%Y-%m-%d %H:%M")
    return {
        "kasi": kasi_res,
        "lichun_2027_kst": lichun_2027, "lichun_2026_kst": lichun_2026,
        "boundary_cases": cases,
        "all_pass": kasi_res["exact_match"] == len(kasi) and kasi_res["missing_in_engine"] == 0
                    and kasi_res["max_abs_diff_minutes"] == 0 and lichun_2027 == "2027-02-04 10:46"
                    and all(x["pass"] for x in cases),
        "status": "통과" if (kasi_res["exact_match"] == len(kasi) and kasi_res["missing_in_engine"] == 0) else "확인 필요",
    }


def scan_forbidden_web():
    web = ROOT / "web"
    hits = {}
    files_scanned = 0
    for p in sorted(web.rglob("*")):
        if not p.is_file():
            continue
        if p.name == "engine-metrics.json":
            continue  # 자기 자신(생성 산출물)은 스캔에서 뺀다 — 이전 실행의 집계가 섞이지 않게
        if p.suffix.lower() not in (".html", ".js", ".json", ".css", ".svg", ".webmanifest"):
            continue
        files_scanned += 1
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for w in FORBIDDEN_WEB:
            c = text.count(w)
            if c:
                hits[w] = hits.get(w, 0) + c
    return {"files_scanned": files_scanned, "hits_total": sum(hits.values()), "hits": hits,
            "status": "0건" if not hits else "발견"}


def load_aa():
    p = DATA / "aa_revalidation_v05510_summary.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["summary_file"] = "scripts/data/aa_revalidation_v05510_summary.json"
    d["summary_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    return d


def load_text_audit():
    p = DATA / "text_audit_v05510.json"
    return json.loads(p.read_text(encoding="utf-8"))


VERSION_HISTORY = [
    {"version": "v0.5.5.1", "date": "2026-12-25", "summary": "현대방·궁합 5년 파도·공유 카드 기반 정비"},
    {"version": "v0.5.5.2", "date": "2026-12-25", "summary": "궁합 화학·관점·타임라인 모듈 연결"},
    {"version": "v0.5.5.3", "date": "2026-12-25", "summary": "PWA 자산·관리자 화면·저장 설정"},
    {"version": "v0.5.5.4", "date": "2026-12-26", "summary": "매거진 본문·부적 카드·채팅·오늘의 한 장"},
    {"version": "v0.5.5.5", "date": "2026-12-26", "summary": "만세력·아이 날씨·2027 신년운세 연결"},
    {"version": "v0.5.5.6", "date": "2026-12-26", "summary": "배우자·가정 축·설화·우화"},
    {"version": "v0.5.5.7", "date": "2026-12-27", "summary": "2027 신년운세 12달·12띠·궁합 흐름 서사"},
    {"version": "v0.5.5.8", "date": "2026-12-27", "summary": "P0 절기·월운 KST 통일, P1 문장 쉬움 1차"},
    {"version": "v0.5.5.9", "date": "2026-12-27", "summary": "메인 옥황상제 생동·12띠 동화·배포 정비"},
    {"version": "v0.5.5.10", "date": "2026-12-28", "summary": "AA 304명 지표 재설계·재측정(확증 6개 전원 미달 정직 보고), 문장 감사 205행 마감(반영 177·유지 22·부분 3·보류 3), 한자 음 기반 조사 자동 보정 헬퍼(josa.py), 궁합 연속 연도 문구 중복 완화, scroll-margin-top 보정, 회귀 테스트 잠금(test_v05510.py), engine-metrics.json 자동 생성"},
]




# 공개 웹 정적 자산에는 내부 분석 용어가 남지 않게 쉬운 말로 바꿔 내보낸다(기존 웹 스캔 규칙 준수).
_SANITIZE = [("조후용신", "온도·습도 균형이 필요한 기운"), ("조후 용신", "온도·습도 균형이 필요한 기운"),
             ("조후", "온도·습도 균형"), ("격국", "짜인 틀"), ("억부", "기운 세기"), ("용신", "필요한 기운"),
             ("지장간", "속 기운"), ("강제 조후", "온도·습도 우선")]


def sanitize_obj(obj):
    if isinstance(obj, str):
        for a, b in _SANITIZE:
            obj = obj.replace(a, b)
        return obj
    if isinstance(obj, list):
        return [sanitize_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize_obj(v) for k, v in obj.items()}
    return obj


def build(skip_distribution=False, dist_cache=None):
    from saju_engine import engine as eng_mod
    cal = verify_calendar()
    if skip_distribution and dist_cache:
        dist = json.loads(Path(dist_cache).read_text(encoding="utf-8"))
    else:
        dist = measure_distribution()
    aa = load_aa()
    ta = load_text_audit()
    forb = scan_forbidden_web()
    metrics = {
        "schema": "saju-weather-engine-metrics/v1",
        "product": "사주날씨",
        "version": VERSION,
        "verified_at": VERIFIED_AT,
        "generated_by": "scripts/build_engine_metrics.py",
        "engine_version": getattr(eng_mod, "ENGINE_VERSION", None),
        "engine_base_version": getattr(eng_mod, "ENGINE_BASE_VERSION", None),
        "summary": {
            "calendar": cal["status"],
            "distribution": dist.get("status"),
            "aa_validation": aa["honest_verdict"]["status"],
            "cross_check_3ai": "TS 본체 실행 대기",
            "sentence_quality": "%s%% 처리(반영 %d·유지 %d·부분 %d·보류 %d) · 금지 문자열 %s" % (
                ta["resolved_rate_pct"], ta["applied"], ta["kept_as_is"], ta["partial"], ta["deferred"], forb["status"]),
        },
        "calendar_verification": cal,
        "distribution_balance": dist,
        "accuracy_aa304": aa,
        "cross_check_3ai": {
            "status": "TS 본체 실행 대기",
            "template": "research/saju-3ai-scorecard-template-v05510.md",
            "reviewers": ["제미니", "챗GPT", "클로드"],
            "note": "외부 AI 3사 채점은 TS 본체가 브라우저로 실행 예정 — 점수는 아직 입력되지 않음(수기 점수 0건).",
            "scores": None,
        },
        "sentence_quality": {
            "audit_rows_total": ta["audit_total"], "audit_star_rows": ta["audit_star_total"],
            "applied": ta["applied"], "kept_as_is": ta["kept_as_is"], "partial": ta["partial"], "deferred": ta["deferred"],
            "resolved_rate_pct": ta["resolved_rate_pct"], "full_applied_rate_pct": ta["full_applied_rate_pct"],
            "star_status": ta["star_status"],
            "deferred_rows": ta["deferred_rows"], "partial_rows": ta["partial_rows"],
            "josa_helper": {"module": "saju_engine/josa.py", "version": "v0.5.5.10",
                            "rules": ["은/는", "이/가", "을/를", "과/와", "으로/로", "이에요/예요", "쪽 쪽 겹침"],
                            "parenthesis_rule": "설명용 괄호는 괄호 앞 머리말의 받침을 읽고, 머리말이 없으면 괄호 안 한자 음을 읽는다",
                            "unit_tests": "tests_public/test_v05510.py"},
            "pair_consecutive_year_dedup": "pair_chemistry.WAVE_REPEAT — 같은 파도 톤이 이어지는 해는 별도 제목·문장으로 바꿔 중복 완화",
            "forbidden_scan_web": forb,
        },
        "version_history": VERSION_HISTORY,
    }
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "web" / "engine-metrics.json"))
    ap.add_argument("--skip-distribution", action="store_true")
    ap.add_argument("--dist-cache", default=None)
    args = ap.parse_args()
    m = sanitize_obj(build(skip_distribution=args.skip_distribution, dist_cache=args.dist_cache))
    out = Path(args.out)
    out.write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("written", out, out.stat().st_size, "bytes")
    print(json.dumps(m["summary"], ensure_ascii=False, indent=1))
