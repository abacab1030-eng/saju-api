# -*- coding: utf-8 -*-
"""사주 4주(또는 3주) 계산 — 시각 보정, 절기 경계, 23시/0시 환일, 시지 미상 3단계."""
from datetime import date, datetime, timedelta

from . import calendar_kr as ck
from .constants import (
    BRANCHES, BRANCH_INDEX, BRANCH_ELEMENT, BRANCH_YINYANG, BRANCH_CLIMATE,
    HIDDEN_STEMS, HIDDEN_MAIN, STEMS, STEM_ELEMENT, STEM_YINYANG, ten_god,
)

_EPOCH_JDN_OFFSET = 49


def jdn(y: int, m: int, d: int) -> int:
    a = (14 - m) // 12
    y2 = y + 4800 - a
    m2 = m + 12 * a - 3
    return d + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100 + y2 // 400 - 32045


def day_ganzhi_for_date(d: date) -> str:
    """양력 날짜(자정 시작, 0시 환일 기준)의 일주 간지."""
    idx = (jdn(d.year, d.month, d.day) + _EPOCH_JDN_OFFSET) % 60
    return STEMS[idx % 10] + BRANCHES[idx % 12]


def hour_branch_index(hour: int) -> int:
    return ((hour + 1) // 2) % 12


def hour_pillar_for(day_stem_for_hour: str, hour: int) -> str:
    b_idx = hour_branch_index(hour)
    s_idx = (STEMS.index(day_stem_for_hour) * 2 + b_idx) % 10
    return STEMS[s_idx] + BRANCHES[b_idx]


def _branch_ganzhi_attrs(gz: str, day_stem: str) -> dict:
    stem, branch = gz[0], gz[1]
    main = HIDDEN_MAIN[branch]
    return {
        "ganzhi": gz, "stem": stem, "branch": branch,
        "stem_element": STEM_ELEMENT[stem], "stem_yinyang": STEM_YINYANG[stem],
        "branch_element": BRANCH_ELEMENT[branch], "branch_yinyang": BRANCH_YINYANG[branch],
        "stem_ten_god": ten_god(day_stem, stem),
        "branch_main_qi": main, "branch_main_qi_ten_god": ten_god(day_stem, main),
        "branch_season": BRANCH_CLIMATE[branch]["season"], "branch_climate_tag": BRANCH_CLIMATE[branch]["tag"],
    }


def _derive_hour_day(eff_dt: datetime, day_boundary: str) -> dict:
    """진태양시(또는 표준시) 유효 시각 → 시지·시주·일주(환일 옵션)."""
    civil_date = eff_dt.date()
    hour = eff_dt.hour
    branch_idx = hour_branch_index(hour)
    branch = BRANCHES[branch_idx]
    # 시주 천간: 23시(子時 시작)는 다음 날 子時 천간 기준(전통 夜子時)
    hour_ref_date = civil_date + timedelta(days=1) if hour == 23 else civil_date
    hour_day_stem = day_ganzhi_for_date(hour_ref_date)[0]
    hour_gz = hour_pillar_for(hour_day_stem, hour)
    if day_boundary == "23h_rollover" and hour == 23:
        day_date = civil_date + timedelta(days=1)
    else:
        day_date = civil_date
    day_gz = day_ganzhi_for_date(day_date)
    # 반대 환일 옵션의 일주
    if hour == 23:
        alt_gz = day_ganzhi_for_date(civil_date + timedelta(days=1)) if day_boundary == "0h_rollover" else day_ganzhi_for_date(civil_date)
    else:
        alt_gz = day_gz
    return {
        "effective_date": civil_date, "effective_hour": hour, "effective_minute": eff_dt.minute,
        "hour_branch": branch, "hour_branch_index": branch_idx, "hour_pillar": hour_gz,
        "day_pillar": day_gz, "day_date": day_date, "alt_day_pillar_other_boundary": alt_gz,
        "day_pillar_date_basis": f"{day_boundary} + {'유효 시각' if day_boundary else ''}".strip(),
    }


def _boundary_check(u: datetime, kind: str = "jie") -> dict:
    """절입 ±1분 경계 검사 + 가장 가까운 절기와의 거리(분)."""
    if kind == "jie":
        prev_t, next_t = ck.prev_next_jie(u)
    else:
        prev_t, next_t = ck.prev_next_terms(u)
    cands = []
    if prev_t:
        cands.append(("prev", prev_t, abs((u - prev_t[0]).total_seconds())))
    if next_t:
        cands.append(("next", next_t, abs((next_t[0] - u).total_seconds())))
    cands.sort(key=lambda x: x[2])
    side, t, sec = cands[0]
    return {
        "nearest_jie": {"name": t[3], "utc": t[0].strftime("%Y-%m-%d %H:%M:%S"), "branch": t[4], "side": side, "distance_minutes": round(sec / 60.0, 2)},
        "within_1min": sec <= 60.0,
        "within_3min": sec <= 180.0,
        "is_lichun": t[3] == "입춘",
    }


def _pillars_at(u: datetime) -> dict:
    yp = ck.year_pillar_info(u)
    mp = ck.month_pillar_info(u)
    return {
        "year_ganzhi": yp["ganzhi"], "solar_year": yp["solar_year"],
        "month_ganzhi": mp["ganzhi"], "month_branch": mp["branch"], "jie_name": mp["jie_name"],
        "jie_start_utc": mp["jie_start_utc"],
    }


def _terms_on_local_date(d: date, city: str, custom: dict = None) -> list:
    """해당 지역 시계 날짜 d에 절입이 있는 절기 목록(입춘·12절 구분 포함)."""
    hits = []
    years = [d.year - 1, d.year, d.year + 1]
    for y in years:
        if y < ck.TERM_YEAR_MIN or y > ck.TERM_YEAR_MAX:
            continue
        for no in range(1, 25):
            tu = ck.term_at(y, no)
            off = ck.offset_at_utc_custom(tu, custom) if custom else ck.offset_at_utc(tu, city)
            local = tu + timedelta(seconds=off)
            if local.date() == d:
                meta = next(m for m in ck.TERM_META if m["no"] == no)
                hits.append({
                    "term_no": no, "name": meta["name"], "branch": meta["branch"],
                    "utc": tu, "local_clock": local, "is_jie": bool(meta["branch"]),
                    "is_lichun": meta["name"] == "입춘",
                })
    return hits


def _loc_clock_resolve(clock_dt: datetime, city: str, custom: dict):
    """한국 도시(기존 경로) 또는 해외 직접 입력(명시 오프셋·DST·timezone)으로 UTC 후보 계산."""
    if custom:
        return ck.resolve_clock_to_utc_custom(clock_dt, custom)
    return ck.resolve_clock_to_utc(clock_dt, city)


def _loc_solar_times(u: datetime, city: str, custom: dict, offset_sec: int, dst_sec: int = 0) -> dict:
    if custom:
        return ck.solar_times_for_candidate_custom(u, custom, offset_sec, dst_sec)
    return ck.solar_times_for_candidate(u, city, offset_sec)


def _loc_reference_instant(clock_dt: datetime, city: str, custom: dict):
    """시각 미상 기준점(정오) → (resolver 결과, 첫 후보). 정오가 DST 점프 구간이면 첫 유효 시각으로 대체."""
    r = _loc_clock_resolve(clock_dt, city, custom)
    if r["candidates"]:
        return r, r["candidates"][0]
    if custom:
        fv = ck.first_valid_instant_for_nonexistent_custom(clock_dt, custom)
        if fv is not None:
            r2 = ck.resolve_clock_to_utc_custom(fv["clock"], custom)
            if r2["candidates"]:
                return r2, r2["candidates"][0]
    else:
        fv = ck.first_valid_instant_for_nonexistent(clock_dt, city)
        if fv is not None:
            r2 = ck.resolve_clock_to_utc(fv["clock"], city)
            if r2["candidates"]:
                return r2, r2["candidates"][0]
    return r, None


def _location_resolution_block(normalized: dict, resolver: dict) -> dict:
    """영수증용 위치·시간대 해석 내역 — 한국 도시 표 또는 해외 직접 입력(명시 오프셋·DST·경위도·timezone)."""
    custom = normalized.get("location_custom")
    if not custom:
        city = normalized["location"]
        return {
            "mode": "korea_city", "location": city, "location_ko": ck.CITIES[city]["ko"],
            "longitude_deg": ck.CITIES[city]["lon"], "latitude_deg": None, "timezone": None,
            "utc_offset_minutes": None, "dst_minutes": None, "source": "한국 도시 표(국가기록원·KISTI·IANA Asia/Seoul 전사)",
            "zoneinfo_used": False, "timezone_cross_check": None, "fallback_note": None,
            "note": "location 입력 → 해당 도시 경도·한국 표준시·서머타임 전환표 사용(v0.1부터 동일).",
        }
    cands = resolver.get("candidates") or []
    out = {
        "mode": "overseas_custom", "location": None, "location_ko": "해외 직접 입력",
        "longitude_deg": custom["longitude_deg"], "latitude_deg": custom["latitude_deg"],
        "timezone": custom["timezone"],
        "offset_input_echo": {"utc_offset_minutes": custom["utc_offset_minutes"], "dst_minutes": custom["dst_minutes"]},
        "source": resolver.get("source"), "zoneinfo_used": str(resolver.get("source", "")).startswith("zoneinfo"),
        "timezone_cross_check": resolver.get("timezone_cross_check"),
        "fallback_note": resolver.get("fallback_note"),
        "latitude_note": "latitude_deg는 기록용이며 태양시·절기 계산에는 쓰지 않는다.",
    }
    if cands:
        sel = cands[0]
        std_sec = sel.get("standard_offset_seconds", sel["offset_seconds"])
        dst_sec = sel.get("dst_offset_seconds", 0)
        meridian = std_sec / 240.0
        out.update({
            "utc_offset_minutes": std_sec // 60, "dst_minutes": dst_sec // 60,
            "total_offset_minutes": sel["offset_seconds"] // 60,
            "standard_meridian_deg": meridian,
            "longitude_correction_minutes": round((custom["longitude_deg"] - meridian) * 4.0, 2),
            "longitude_correction_basis": f"표준자오선 {meridian:g}° 대비 (입력 경도 {custom['longitude_deg']}°) × 4분/도",
        })
    else:
        out.update({"utc_offset_minutes": custom["utc_offset_minutes"], "dst_minutes": custom["dst_minutes"],
                    "total_offset_minutes": None, "standard_meridian_deg": None,
                    "longitude_correction_minutes": None, "longitude_correction_basis": None})
    return out


def resolve_birth(normalized: dict) -> dict:
    """입력 정규화 결과 → 시각 해석 + 4주/3주 후보."""
    solar_date = normalized["solar_date"]
    btime = normalized["birth_time"]
    city = normalized["location"]
    custom = normalized.get("location_custom")
    opts = normalized["options"]
    gender = normalized["gender"]

    if custom:
        input_echo = {
            "birth_date_input": normalized["birth_date"]["input_date"].isoformat(),
            "calendar": normalized["birth_date"]["calendar"],
            "is_leap_month": normalized["birth_date"]["is_leap_month"],
            "solar_date": solar_date.isoformat(),
            "birth_time": btime["time_str"],
            "gender": gender,
            "location": "Custom",
            "location_ko": "해외 직접 입력",
            "location_mode": "overseas_custom",
            "longitude": custom["longitude_deg"],
            "latitude": custom["latitude_deg"],
            "utc_offset_minutes": custom["utc_offset_minutes"],
            "dst_minutes": custom["dst_minutes"],
            "timezone": custom["timezone"],
        }
    else:
        input_echo = {
            "birth_date_input": normalized["birth_date"]["input_date"].isoformat(),
            "calendar": normalized["birth_date"]["calendar"],
            "is_leap_month": normalized["birth_date"]["is_leap_month"],
            "solar_date": solar_date.isoformat(),
            "birth_time": btime["time_str"],
            "gender": gender,
            "location": city,
            "location_ko": ck.CITIES[city]["ko"],
            "location_mode": "korea_city",
            "longitude": ck.CITIES[city]["lon"],
        }
    base_resolution = {
        "input": input_echo,
        "calendar_conversion": None,
        "options": dict(opts),
    }
    if normalized["birth_date"]["calendar"] == "lunar":
        base_resolution["calendar_conversion"] = {
            "from": "lunar",
            "lunar_date": normalized["birth_date"]["input_date"].isoformat(),
            "is_leap_month": normalized["birth_date"]["is_leap_month"],
            "to_solar": solar_date.isoformat(),
            "basis": "KOREAN_LUNAR_DATA(KARI 계열) 순수 파이썬 변환, 1900~2050 검증",
        }
    else:
        lc = normalized["birth_date"].get("lunar_converted")
        if lc:
            base_resolution["calendar_conversion"] = {
                "from": "solar", "to_lunar": f"{lc['year']:04d}-{lc['month']:02d}-{lc['day']:02d}",
                "is_leap_month": lc["is_leap_month"],
                "note": "음력 병기(참고). 사주 계산은 양력 날짜와 절기 기준.",
            }

    # ------------------------------------------------------------------
    # 시각 미상(3주)
    # ------------------------------------------------------------------
    if not btime["time_known"]:
        noon = datetime(solar_date.year, solar_date.month, solar_date.day, 12, 0)
        r, c = _loc_reference_instant(noon, city, custom)
        st = _loc_solar_times(c["utc"], city, custom, c["offset_seconds"], c.get("dst_offset_seconds", 0))
        eff = st["lmt"] if opts["true_solar_time"] else st["standard_clock_after_dst"]
        if opts["true_solar_time"] and opts["equation_of_time"]:
            eff = st["apparent_solar"]
        p = _pillars_at(c["utc"])
        day_gz = day_ganzhi_for_date(solar_date)
        next_day_gz = day_ganzhi_for_date(solar_date + timedelta(days=1))
        term_hits = _terms_on_local_date(solar_date, city, custom)
        jie_hits = [h for h in term_hits if h["is_jie"]]
        # 조건부: 절입일(입춘 포함) 후보
        conditional = []
        if jie_hits:
            for h in jie_hits:
                before = _pillars_at(h["utc"] - timedelta(seconds=60))
                after = _pillars_at(h["utc"] + timedelta(seconds=60))
                conditional.append({
                    "type": "절입일 연·월주 두 후보",
                    "term": h["name"],
                    "term_local_clock": h["local_clock"].strftime("%Y-%m-%d %H:%M"),
                    "is_lichun": h["is_lichun"],
                    "note": "시간 미상이라 절입 전·후 어느 쪽 출생인지 확정 불가 — 두 후보 병기, 자동 확정 금지",
                    "candidates": [
                        {"side": "절입 전", "year_ganzhi": before["year_ganzhi"], "month_ganzhi": before["month_ganzhi"], "month_branch": before["month_branch"]},
                        {"side": "절입 후", "year_ganzhi": after["year_ganzhi"], "month_ganzhi": after["month_ganzhi"], "month_branch": after["month_branch"]},
                    ],
                })
        conditional.append({
            "type": "자시(자정) 일주 두 후보",
            "note": "시간 미상이라 23:00~23:59 출생이면 23시 환일설에 따라 다음 날 일주도 후보 — 확정 불가",
            "candidates": [
                {"side": "0시 환일(기본)", "day_ganzhi": day_gz},
                {"side": "23시 환일(자시일변)", "day_ganzhi": next_day_gz},
            ],
        })

        # 시지 12지지 변화 요약 (확정 아님, 참고용)
        hour_variants = []
        dsi = STEMS.index(day_gz[0])
        for b_idx, b in enumerate(BRANCHES):
            hs = STEMS[(dsi * 2 + b_idx) % 10]
            hour_variants.append({
                "hour_branch": b, "hour_pillar": hs + b,
                "hour_stem_element": STEM_ELEMENT[hs], "hour_branch_element": BRANCH_ELEMENT[b],
                "note": "시간 미상 참고 후보(시주 확정·대입 금지)",
            })

        year_gz = p["year_ganzhi"]
        month_gz = p["month_ganzhi"]
        month_branch = p["month_branch"]
        day_master = day_gz[0]
        pillars_block = {
            "mode": "3주(시지 미상)",
            "three_pillar_note": "시주 없음 — 시지 미상 3단계(확정/조건부/유보) 분리. 정오(12:00) 시지 임의 대입 금지.",
            "year": _branch_ganzhi_attrs(year_gz, day_master),
            "month": _branch_ganzhi_attrs(month_gz, day_master),
            "day": _branch_ganzhi_attrs(day_gz, day_master),
            "hour": None,
            "day_master": {"stem": day_master, "element": STEM_ELEMENT[day_master], "yinyang": STEM_YINYANG[day_master], "label": f"{day_master}{STEM_ELEMENT[day_master]}"},
            "unknown_time_3tier": {
                "confirmed": {
                    "day_master": f"{day_master}({STEM_ELEMENT[day_master]})",
                    "day_pillar": day_gz,
                    "month_branch": month_branch,
                    "season_background": BRANCH_CLIMATE[month_branch],
                    "six_characters": [year_gz, month_gz, day_gz],
                    "ten_gods_six": {
                        "year_stem": ten_god(day_master, year_gz[0]), "year_branch": ten_god(day_master, HIDDEN_MAIN[year_gz[1]]),
                        "month_stem": ten_god(day_master, month_gz[0]), "month_branch": ten_god(day_master, HIDDEN_MAIN[month_gz[1]]),
                        "day_branch": ten_god(day_master, HIDDEN_MAIN[day_gz[1]]),
                    },
                    "hidden_stems_3branches": {k: [{"stem": s, "role": r, "ten_god": ten_god(day_master, s)} for s, r, _ in HIDDEN_STEMS[br]] for k, br in (("year", year_gz[1]), ("month", month_gz[1]), ("day", day_gz[1]))},
                    "interactions_6char_basis": "3지지 기준 합·충 구조만 확정(시지 관여 합충은 유보)",
                    "daeun_branch_sequence": "확정 가능(입춘·절입 경계일 제외) — 시지 미상은 대운 지지 순서에 영향 없음",
                },
                "conditional": {
                    "items": conditional,
                    "summary": "입춘·절입일·자시/자정 경계 해당 시 두 후보 분리(자동 확정 금지)",
                },
                "reserved": [
                    "시주 궁성(말년·자녀)",
                    "전체 오행·신강신약·조후 최종 확정(3주 임시 계산 — 시주 미포함)",
                    "시주 관여 합충",
                    "정확한 교운 시점(±약 60일, 총 약 120일 폭)",
                ],
                "hour_branch_variants": hour_variants,
                "hour_branch_variants_note": "시지 미상 참고용 12시지 변화 요약. 특정 시지 대입·시주 확정에 쓰지 않는다.",
            },
        }
        time_resolution = {
            **base_resolution,
            "status": "시각 미상(3주 6자)",
            "location_resolution": _location_resolution_block(normalized, r),
            "clock_datetime": None,
            "reference_instant_for_calendar": {
                "utc": c["utc"].strftime("%Y-%m-%d %H:%M:%S"),
                "note": "연·월·일 경계 판정 및 대운수 기준점(정오)으로만 사용. 시지(午) 대입 아님.",
            },
            "candidates": [],
            "selected": None,
            "ambiguity": {"is_ambiguous": False, "nonexistent": False, "type": None},
            "terms_on_birth_date": [{"name": h["name"], "local_clock": h["local_clock"].strftime("%Y-%m-%d %H:%M"), "is_jie": h["is_jie"]} for h in term_hits],
            "boundary_flags": [
                {"code": "TIME_UNKNOWN_3PILLAR", "level": "경계 주의",
                 "message": "시지 미상: 3주 6자만 확정, 시주·전체 오행·신강신약·조후 최종 확정은 유보. 시지 임의 대입 금지."},
            ],
            "true_solar_convention": {
                "true_solar_time": opts["true_solar_time"], "equation_of_time": opts["equation_of_time"],
                "day_boundary": opts["day_boundary"],
                "note": "기본: 경도 보정(진태양시) 적용, 균시차 미적용, 0시 환일. 23시 환일·균시차는 options 스위치로 비교.",
            },
        }
        # 출생 연도/월주 후보 정보
        pillars_block["alternatives"] = {
            "day_pillar_boundary_candidates": {"0h_rollover": day_gz, "23h_rollover": next_day_gz},
            "term_day_conditional": [c for c in conditional if c["type"] == "절입일 연·월주 두 후보"],
            "solar_year_used": p["solar_year"],
        }
        raw = {
            "utc_primary": c["utc"],
            "utc_candidates": [c["utc"]],
            "day_boundary": opts["day_boundary"],
            "time_known": False,
            "solar_date": solar_date,
            "month_branch": month_branch,
            "year_ganzhi": year_gz,
            "month_ganzhi": month_gz,
            "day_ganzhi_primary": day_gz,
            "day_ganzhi_alt": next_day_gz,
            "hour_ganzhi": None,
            "day_master": day_master,
            "jie_start_utc": p["jie_start_utc"],
            "solar_year": p["solar_year"],
            "birth_reference_utc": c["utc"],
            "time_resolution": time_resolution,
        }
        return {"time_resolution": time_resolution, "pillars": pillars_block, "raw": raw}

    # ------------------------------------------------------------------
    # 시각 있음(4주)
    # ------------------------------------------------------------------
    clock_dt = datetime(solar_date.year, solar_date.month, solar_date.day, btime["hour"], btime["minute"])
    res = _loc_clock_resolve(clock_dt, city, custom)
    boundary_flags = list(res["boundary_flags"])

    if res["nonexistent"]:
        fv = ck.first_valid_instant_for_nonexistent_custom(clock_dt, custom) if custom else ck.first_valid_instant_for_nonexistent(clock_dt, city)
        if custom:
            boundary_flags.append({
                "code": "NONEXISTENT_LOCAL_TIME",
                "level": "입력 오류",
                "message": "timezone 기준 현지 시계에 존재하지 않는 시각입니다(서머타임 시작 점프). 자동 변환 금지 — 원 기록 확인 필요.",
            })
        else:
            boundary_flags.append({
                "code": "NONEXISTENT_LOCAL_TIME",
                "level": "입력 오류",
                "message": "당시 한국 시계에 존재하지 않는 시각입니다(서머타임 시작 또는 표준시 전환 점프). 자동 변환 금지 — 원 기록 확인 필요.",
            })
        time_resolution = {
            **base_resolution,
            "status": "존재하지 않는 시각",
            "location_resolution": _location_resolution_block(normalized, res),
            "clock_datetime": clock_dt.strftime("%Y-%m-%d %H:%M"),
            "candidates": [],
            "selected": None,
            "ambiguity": {"is_ambiguous": False, "nonexistent": True, "type": "NONEXISTENT_LOCAL_TIME"},
            "first_valid_after_input": (
                {"clock": fv["clock"].strftime("%Y-%m-%d %H:%M"), "utc": fv["utc"].strftime("%Y-%m-%d %H:%M:%S"), "offset": fv["offset_label"]} if fv else None
            ),
            "boundary_flags": boundary_flags,
        }
        return {"time_resolution": time_resolution, "pillars": None, "raw": {"nonexistent": True, "clock_datetime": clock_dt}}

    candidates = []
    for rank, c in enumerate(res["candidates"], start=1):
        st = _loc_solar_times(c["utc"], city, custom, c["offset_seconds"], c.get("dst_offset_seconds", 0))
        if opts["true_solar_time"]:
            eff = st["apparent_solar"] if opts["equation_of_time"] else st["lmt"]
            eff_basis = "진태양시(경도보정+균시차)" if opts["equation_of_time"] else "진태양시(경도보정만, 균시차 미적용)"
        else:
            eff = st["standard_clock_after_dst"]
            eff_basis = "표준시(서머타임 제거 후, 경도 보정 미적용)"
        dh = _derive_hour_day(eff, opts["day_boundary"])
        unadj_branch = BRANCHES[hour_branch_index(clock_dt.hour)]
        std_branch = BRANCHES[hour_branch_index(st["standard_clock_after_dst"].hour)]
        eot_eff = st["apparent_solar"]
        eot_branch = BRANCHES[hour_branch_index(eot_eff.hour)]
        p = _pillars_at(c["utc"])
        bc = _boundary_check(c["utc"], "jie")
        candidates.append({
            "rank": rank,
            "utc": c["utc"].strftime("%Y-%m-%d %H:%M:%S"),
            "offset_label": c["offset_label"], "offset_seconds": c["offset_seconds"],
            "standard_offset_minutes": st["standard_offset_seconds"] // 60,
            "dst_offset_minutes": c.get("dst_offset_seconds", 0) // 60,
            "is_dst": c["is_dst"], "source": c["source"],
            "standard_clock_after_dst": st["standard_clock_after_dst"].strftime("%Y-%m-%d %H:%M:%S"),
            "lmt": st["lmt"].strftime("%Y-%m-%d %H:%M:%S"),
            "apparent_solar": st["apparent_solar"].strftime("%Y-%m-%d %H:%M:%S"),
            "eot_minutes": st["eot_minutes"],
            "longitude_correction_minutes": st["longitude_correction_minutes"],
            "longitude_correction_basis": st["longitude_correction_basis"],
            "standard_meridian_deg": st["standard_meridian_deg"],
            "effective_local": eff.strftime("%Y-%m-%d %H:%M:%S"),
            "effective_local_date": eff.date().isoformat(),
            "effective_basis": eff_basis,
            "hour_branch": dh["hour_branch"], "hour_pillar": dh["hour_pillar"],
            "day_pillar": dh["day_pillar"],
            "day_pillar_alt_other_boundary": dh["alt_day_pillar_other_boundary"],
            "hour_branch_std_clock_only": std_branch,
            "hour_branch_with_eot": eot_branch,
            "hour_branch_unadjusted_clock": unadj_branch,
            "year_ganzhi": p["year_ganzhi"], "month_ganzhi": p["month_ganzhi"],
            "month_branch": p["month_branch"], "jie_name": p["jie_name"],
            "jie_start_utc": p["jie_start_utc"].strftime("%Y-%m-%d %H:%M:%S") if p["jie_start_utc"] else None,
            "solar_year": p["solar_year"],
            "nearest_jie": bc["nearest_jie"], "within_1min_of_jie": bc["within_1min"],
            "within_3min_of_jie": bc.get("within_3min", False), "nearest_jie_is_lichun": bc["is_lichun"],
            "_dt": dh, "_pillars": p, "_st": st,
        })

    primary = candidates[0]
    amb_type = None
    if len(candidates) >= 2:
        if clock_dt.date() == date(1954, 3, 21) and clock_dt.hour == 0 and clock_dt.minute < 30:
            amb_type = "STANDARD_TIME_1954_LEGAL_VS_IANA"
        else:
            amb_type = "DST_FALLBACK_AMBIGUOUS"
        boundary_flags.append({
            "code": "AMBIGUOUS_LOCAL_TIME",
            "level": "경계 주의",
            "message": f"당시 시계에 두 번 존재한 시각입니다({amb_type}) — UTC 후보 {len(candidates)}개 병기, 자동 확정 금지.",
        })
    if primary["within_1min_of_jie"]:
        boundary_flags.append({
            "code": "SOLAR_TERM_BOUNDARY_1MIN",
            "level": "경계 주의",
            "message": f"절입({primary['nearest_jie']['name']})까지 {primary['nearest_jie']['distance_minutes']}분 — ±1분 경계, 월주(연주) 임의 단정 금지.",
        })
    elif primary.get("within_3min_of_jie"):
        boundary_flags.append({
            "code": "SOLAR_TERM_BOUNDARY_3MIN",
            "level": "경계 주의",
            "message": f"절입({primary['nearest_jie']['name']})까지 {primary['nearest_jie']['distance_minutes']}분 — ±3분 경계(공식표 반올림 여유), 월주(연주) 임의 단정 금지.",
        })
    if opts["day_boundary"] == "0h_rollover" and primary["hour_branch"] == "子" and primary["effective_local"][11:13] == "23":
        boundary_flags.append({
            "code": "LATE_JASI_BOUNDARY",
            "level": "경계 주의",
            "message": "23:00~23:59 子時 경계: 0시 환일(일주 오늘)과 23시 환일(일주 내일) 두 명식 병기.",
        })

    # 절입 경계 대안 후보(±3분 이내일 때)
    boundary_alternatives = None
    if primary["within_1min_of_jie"] or primary.get("within_3min_of_jie"):
        t = datetime.strptime(primary["nearest_jie"]["utc"], "%Y-%m-%d %H:%M:%S")
        before = _pillars_at(t - timedelta(seconds=1))
        after = _pillars_at(t + timedelta(seconds=1))
        boundary_alternatives = {
            "term": primary["nearest_jie"]["name"], "term_utc": primary["nearest_jie"]["utc"],
            "before": {"year_ganzhi": before["year_ganzhi"], "month_ganzhi": before["month_ganzhi"]},
            "after": {"year_ganzhi": after["year_ganzhi"], "month_ganzhi": after["month_ganzhi"]},
        }

    day_master = primary["day_pillar"][0]
    year_gz = primary["year_ganzhi"]
    month_gz = primary["month_ganzhi"]
    hour_gz = primary["hour_pillar"]
    _std_dt = primary["_st"]["standard_clock_after_dst"]
    _std_hour = _std_dt.hour
    _std_day_23h = day_ganzhi_for_date(_std_dt.date() + timedelta(days=1)) if _std_hour == 23 else day_ganzhi_for_date(_std_dt.date())
    pillars_block = {
        "mode": "4주",
        "year": _branch_ganzhi_attrs(year_gz, day_master),
        "month": _branch_ganzhi_attrs(month_gz, day_master),
        "day": _branch_ganzhi_attrs(primary["day_pillar"], day_master),
        "hour": _branch_ganzhi_attrs(hour_gz, day_master),
        "day_master": {"stem": day_master, "element": STEM_ELEMENT[day_master], "yinyang": STEM_YINYANG[day_master], "label": f"{day_master}{STEM_ELEMENT[day_master]}"},
        "unknown_time_3tier": None,
        "alternatives": {
            "ambiguous_utc_candidates": [
                {"rank": c["rank"], "utc": c["utc"], "offset_label": c["offset_label"], "is_dst": c["is_dst"],
                 "effective_local": c["effective_local"], "day_pillar": c["day_pillar"], "hour_pillar": c["hour_pillar"], "hour_branch": c["hour_branch"],
                 "source": c["source"]}
                for c in candidates[1:]
            ] if len(candidates) > 1 else [],
            "day_boundary_comparison": {
                "default": opts["day_boundary"],
                "same_day_pillar_0h": day_ganzhi_for_date(primary["_dt"]["effective_date"]),
                "next_day_pillar_23h": day_ganzhi_for_date(primary["_dt"]["effective_date"] + timedelta(days=1)),
                "standard_clock_only": {
                    "local": _std_dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "hour_branch": BRANCHES[hour_branch_index(_std_hour)],
                    "day_pillar_0h": day_ganzhi_for_date(_std_dt.date()),
                    "day_pillar_23h": _std_day_23h,
                    "note": "표준시(서머타임만 제거, 경도보정 미적용) 기준 비교",
                },
                "note": "23시 환일(자시일변) 옵션은 23:00~23:59 출생 시 일주만 다음 날로 바뀜(시주 천간은 동일).",
            },
            "hour_branch_by_convention": {
                "effective_default": primary["hour_branch"],
                "standard_clock_only": primary["hour_branch_std_clock_only"],
                "with_eot": primary["hour_branch_with_eot"],
                "unadjusted_input_clock": primary["hour_branch_unadjusted_clock"],
                "note": "기본: 진태양시(경도보정)·균시차 미적용. 보정 전후 시지 차이는 영수증에 모두 병기.",
            },
            "jie_boundary_alternatives": boundary_alternatives,
        },
    }
    time_resolution = {
        **base_resolution,
        "status": "4주 확정" + ("(경계 주의)" if boundary_flags else ""),
        "location_resolution": _location_resolution_block(normalized, res),
        "clock_datetime": clock_dt.strftime("%Y-%m-%d %H:%M"),
        "candidates": [{k: v for k, v in c.items() if not k.startswith("_")} for c in candidates],
        "selected": {k: v for k, v in primary.items() if not k.startswith("_")},
        "ambiguity": {"is_ambiguous": len(candidates) >= 2, "nonexistent": False, "type": amb_type},
        "terms_on_birth_date": [{"name": h["name"], "local_clock": h["local_clock"].strftime("%Y-%m-%d %H:%M"), "is_jie": h["is_jie"]} for h in _terms_on_local_date(solar_date, city, custom)],
        "boundary_flags": boundary_flags,
        "true_solar_convention": {
            "true_solar_time": opts["true_solar_time"], "equation_of_time": opts["equation_of_time"],
            "day_boundary": opts["day_boundary"],
            "note": "기본: 경도 보정(진태양시) 적용, 균시차 미적용, 0시 환일. 23시 환일·균시차는 options 스위치로 비교.",
        },
    }
    raw = {
        "utc_primary": primary["_st"]["standard_clock_after_dst"] if False else datetime.strptime(primary["utc"], "%Y-%m-%d %H:%M:%S"),
        "utc_candidates": [datetime.strptime(c["utc"], "%Y-%m-%d %H:%M:%S") for c in candidates],
        "day_boundary": opts["day_boundary"],
        "time_known": True,
        "clock_datetime": clock_dt,
        "solar_date": solar_date,
        "month_branch": primary["month_branch"],
        "year_ganzhi": year_gz,
        "month_ganzhi": month_gz,
        "day_ganzhi_primary": primary["day_pillar"],
        "day_ganzhi_alt": primary["day_pillar_alt_other_boundary"],
        "hour_ganzhi": hour_gz,
        "hour_branch": primary["hour_branch"],
        "day_master": day_master,
        "jie_start_utc": primary["_pillars"]["jie_start_utc"],
        "solar_year": primary["solar_year"],
        "birth_reference_utc": datetime.strptime(primary["utc"], "%Y-%m-%d %H:%M:%S"),
        "nearest_jie": primary["nearest_jie"],
        "primary_candidate": primary,
        "candidates": candidates,
        "time_resolution": time_resolution,
    }
    return {"time_resolution": time_resolution, "pillars": pillars_block, "raw": raw}
