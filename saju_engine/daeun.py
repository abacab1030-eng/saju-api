# -*- coding: utf-8 -*-
"""대운(大運) — 순/역행, 정밀 대운수(만 나이 교운 날짜), 월지×순/역행 조후 곡선."""
import calendar
from datetime import date, datetime, timedelta

from . import calendar_kr as ck
from .constants import (
    BRANCHES, BRANCH_CLIMATE, BRANCH_SEASON, CHONG, CHONG_TYPE, OPPOSITE_SEASON,
    OPPOSITE_SEASON_DIRECTION, SEASON_BLOCKS, SIX_HE, STEMS, STEM_YINYANG,
    ganzhi_index, ganzhi_of_index,
)

SECONDS_PER_DAEUN_DAY = 720.0  # 실제 12분 = 대운 1일 → 1일(86400초)=대운 120일=4개월
DAEUN_YEAR_DAYS = 360.0        # 3일=1년(4,320분) → 1년=360 대운일
DAEUN_MONTH_DAYS = 30.0


def direction_for(year_stem: str, gender: str) -> dict:
    yang = STEM_YINYANG[year_stem] == "陽"
    if (yang and gender == "M") or ((not yang) and gender == "F"):
        d = "순행"
        basis = f"{'陽' if yang else '陰'}{'男' if gender == 'M' else '女'} → 순행(陽男·陰女 順行)"
    else:
        d = "역행"
        basis = f"{'陽' if yang else '陰'}{'男' if gender == 'M' else '女'} → 역행(陰男·陽女 逆行)"
    return {"direction": d, "step": 1 if d == "순행" else -1, "basis": basis, "year_stem": year_stem, "year_stem_yinyang": "陽" if yang else "陰"}


def _days_to_daeun(delta_seconds: float) -> dict:
    delta_min = delta_seconds / 60.0
    daeun_days = delta_min / 12.0  # 1분 = 2시간(1/12 대운일)
    years = int(daeun_days // DAEUN_YEAR_DAYS)
    rem = daeun_days - years * DAEUN_YEAR_DAYS
    months = int(rem // DAEUN_MONTH_DAYS)
    rem2 = rem - months * DAEUN_MONTH_DAYS
    days = int(rem2)
    hours = rem2 - days
    return {
        "delta_seconds": round(delta_seconds, 1),
        "delta_days": round(delta_seconds / 86400.0, 4),
        "daeun_days_total": round(daeun_days, 3),
        "years": years, "months": months, "days": days,
        "hours": round(hours * 24, 2),
        "summary": f"{years}년 {months}개월 {days}일 {round(hours * 24, 1)}시간",
        "conversion_rule": "3일=1년(4,320분)·1일=4개월(360분)·1시간=5일·12분=1일·1분=2시간. 정수 반올림·세는나이 대입 없음.",
    }


def _add_years(d: date, years: int) -> date:
    y = d.year + years
    try:
        return d.replace(year=y)
    except ValueError:  # 2/29 → 2/28
        return date(y, 2, 28)


def _add_years_months_days(d: date, years: int, months: int, days: int) -> date:
    total_m = (d.year * 12 + (d.month - 1)) + years * 12 + months
    y, m0 = divmod(total_m, 12)
    m = m0 + 1
    last = calendar.monthrange(y, m)[1]
    base = date(y, m, min(d.day, last))
    return base + timedelta(days=days)


def _age_at(birth: date, at: date) -> int:
    years = at.year - birth.year
    if (at.month, at.day) < (birth.month, birth.day):
        years -= 1
    return years


def compute_daeun(pillars_block: dict, raw: dict, gender: str, inter_block: dict, solar_date: date, decades: int = 10) -> dict:
    year_gz = raw["year_ganzhi"]
    month_gz = raw["month_ganzhi"]
    dirinfo = direction_for(year_gz[0], gender)
    ref_utc = raw["birth_reference_utc"]
    prev_j, next_j = ck.prev_next_jie(ref_utc)
    time_known = raw.get("time_known", True)

    if dirinfo["step"] == 1:
        if next_j is None:
            delta = 15.0 * 86400.0
            target_term = (ref_utc, ref_utc.year, 0, "(다음 절기 데이터 없음 — 15일 근사)", "")
            basis = "생일 이후 다음 節 데이터 없음 — 15일 근사(경계 주의)"
        else:
            target_term = next_j
            delta = (next_j[0] - ref_utc).total_seconds()
            basis = f"생일 이후 다음 節({next_j[3]})까지 실제 시간"
    else:
        if prev_j is None:
            delta = 15.0 * 86400.0
            target_term = (ref_utc, ref_utc.year, 0, "(이전 절기 데이터 없음 — 15일 근사)", "")
            basis = "생일 이전 지난 節 데이터 없음 — 15일 근사(경계 주의)"
        else:
            target_term = prev_j
            delta = (ref_utc - prev_j[0]).total_seconds()
            basis = f"생일 이전 지난 節({prev_j[3]})까지 실제 시간"

    count = _days_to_daeun(delta)
    count["basis"] = basis
    count["target_term"] = {"name": target_term[3], "utc": target_term[0].strftime("%Y-%m-%d %H:%M:%S"), "branch": target_term[4]}
    n_cands = len(raw.get("candidates", []))
    if n_cands >= 2:
        count["ambiguity_note"] = f"출생 시각 UTC 후보 {n_cands}개(모호) — 대운수는 후보별 시각 차이×5일만큼 달라질 수 있어 후보 병기 필요"

    # 교운 날짜(만 나이) — 양력 생일 기준 날짜에 대운수 년·월·일을 더한다
    start1 = _add_years_months_days(solar_date, count["years"], count["months"], count["days"])
    if count["hours"] >= 12:
        start1 = start1 + timedelta(days=1)
    count["start_date"] = start1.isoformat()
    count["start_age_man"] = _age_at(solar_date, start1)
    count["reference"] = "만 나이 기준 교운 날짜(정밀 대운수, 반올림 없음)"
    if not time_known:
        count["time_unknown_window"] = {
            "center_date": start1.isoformat(),
            "window_days": 60,
            "start_date_range": [(start1 - timedelta(days=60)).isoformat(), (start1 + timedelta(days=60)).isoformat()],
            "note": "시간 미상 → 정오 기준점으로 산출한 참고값. 실제 교운 시점은 ±약 60일(총 약 120일 폭) 유보.",
        }
    if raw.get("nearest_jie") and raw["nearest_jie"].get("within_1min"):
        count["boundary_note"] = "출생이 절입 ±1분 경계 — 절입 시각 출처 차이로 대운수가 수분~수시간 흔들릴 수 있음(경계 주의)."
    elif raw.get("nearest_jie") and raw["nearest_jie"].get("within_3min"):
        count["boundary_note"] = "출생이 절입 ±3분 경계 — 공식표 반올림 여유 안이라 대운수가 조금 흔들릴 수 있음(경계 주의)."
    if not time_known:
        count["boundary_note"] = count.get("boundary_note", "") + " 시간 미상(±약 60일)."

    month_idx = ganzhi_index(month_gz)
    step = dirinfo["step"]
    month_branch = month_gz[1]
    season = BRANCH_SEASON[month_branch]
    opp_season = OPPOSITE_SEASON[season]

    pillars = []
    for i in range(1, decades + 1):
        idx = (month_idx + i * step) % 60
        gz = ganzhi_of_index(idx)
        b = gz[1]
        s_i = _add_years(start1, (i - 1) * 10)
        e_i = _add_years(start1, i * 10) - timedelta(days=1)
        clim = BRANCH_CLIMATE[b]
        notes = []
        pair = b + month_branch if b + month_branch in CHONG else (month_branch + b if month_branch + b in CHONG else None)
        if pair:
            notes.append(f"월지 沖({pair}): {CHONG_TYPE.get(pair)}")
        he = b + month_branch if b + month_branch in SIX_HE else (month_branch + b if month_branch + b in SIX_HE else None)
        if he:
            notes.append(f"월지 六合({he})")
        pillars.append({
            "index": i, "ganzhi": gz, "stem": gz[0], "branch": b,
            "start_date": s_i.isoformat(), "end_date": e_i.isoformat(),
            "start_age_man": _age_at(solar_date, s_i), "end_age_man": _age_at(solar_date, e_i),
            "branch_season": clim["season"], "branch_position": clim["position"], "climate_tag": clim["tag"],
            "is_opposite_season_block": clim["season"] == opp_season,
            "notes": notes,
        })

    # 반대 계절(조후 전환) 대운 번호
    first_opp = None
    for p in pillars:
        if p["branch"] == opp_season or p["branch_season"] == opp_season:
            first_opp = {"index": p["index"], "branch": p["branch"], "ganzhi": p["ganzhi"], "start_date": p["start_date"], "start_age_man": p["start_age_man"]}
            break
    if first_opp is None and step == -1:
        # 기본 대운 범위 안에 없으면 그 뒤 4대운까지 확장해 탐색
        for i in range(decades + 1, decades + 5):
            gz = ganzhi_of_index((month_idx + i * step) % 60)
            if BRANCH_SEASON[gz[1]] == opp_season:
                first_opp = {"index": i, "branch": gz[1], "ganzhi": gz, "start_date": _add_years(start1, (i - 1) * 10).isoformat(), "in_range": False}
                break

    # 조후 곡선 단독 판정 예외: 원국에 반대 계절 기운이 3字 全備 成局
    opp_elem = {"夏": "水", "冬": "火", "秋": "木", "春": "金"}[opp_season]
    opp_ju = [x for x in inter_block["삼합"] + inter_block["삼회"] if x["element"] == opp_elem]
    curve_blocked = bool(opp_ju)
    curve_note = "원국 내 반대 기운이 3字 全備 成局이면 계절 곡선만으로 유불리 단정 금지(노트 §6·hidden-stems §3)." if curve_blocked else "계절 곡선은 조후 방향 참고용 — 원국 내 반대 기운 분포에 따라 뒤집힐 수 있음."

    sequence = [p["branch"] for p in pillars]
    sequence_note = None
    if not time_known:
        cond = pillars_block.get("unknown_time_3tier", {}).get("conditional", {}).get("items", [])
        for item in cond:
            if item.get("type") == "절입일 연·월주 두 후보":
                alt_seq = []
                for cand in item["candidates"]:
                    midx = ganzhi_index(cand["month_ganzhi"])
                    alt_seq.append({
                        "side": cand["side"], "month_ganzhi": cand["month_ganzhi"],
                        "sequence": [ganzhi_of_index((midx + i * step) % 60) for i in range(1, decades + 1)],
                    })
                sequence_note = {"conditional_alternative_sequences": alt_seq,
                                 "note": "절입일 출생 + 시간 미상: 절입 전·후 월주 후보에 따라 대운 간지 순서도 두 갈래(확정 전 확인 필요)."}

    return {
        "direction": dirinfo["direction"],
        "direction_basis": dirinfo["basis"],
        "year_stem_used": year_gz[0],
        "month_pillar_base": month_gz,
        "decades": decades,
        "decade_expansion": {
            "default_decades": 10,
            "previous_default_decades": 8,
            "range_note": ("v0.2-core-r2 기본 10대운(약 100세) — v0.2-core 8대운(약 80세)에서 확장. "
                           "1~8대운 간지·기간·만 나이는 v0.2-core와 동일하며 9·10대운만 추가된다."),
            "options_switch": "options.daeun_decades (1~12, 기본 10)",
        },
        "count": count,
        "pillars": pillars,
        "climate_curve": {
            "month_branch": month_branch,
            "month_season": season,
            "month_tag": BRANCH_CLIMATE[month_branch]["tag"],
            "sequence_branches": sequence,
            "sequence_ganzhi": [p["ganzhi"] for p in pillars],
            "flow": " → ".join(f"{p['branch']}({p['climate_tag']})" for p in pillars),
            "opposite_season_block": opp_season,
            "opposite_season_elements": opp_elem,
            "first_opposite_season_daeun": first_opp,
            "direction_of_relief": OPPOSITE_SEASON_DIRECTION[season],
            "curve_single_judgment_blocked": curve_blocked,
            "curve_block_reason": curve_note,
            "sequence_note": sequence_note,
            "rules": {
                "순행=길·역행=흉 금지": True,
                "원국_반대기운_성국시_단독판정_금지": True,
                "사계토_구분": "辰·丑 濕土(晦火·蓄水·生金) vs 未·戌 燥土(助火·制水 不能)",
                "교운기_임의_가중치": "없음(폐기)",
            },
        },
    }


def daeun_at(daeun_block: dict, at_date: date):
    """특정 날짜가 속한 대운 항목(없으면 None + 상태)."""
    pillars = daeun_block["pillars"]
    first = date.fromisoformat(pillars[0]["start_date"])
    last_end = date.fromisoformat(pillars[-1]["end_date"])
    if at_date < first:
        return {"status": "대운 전(소아기)", "pillar": None}
    if at_date > last_end:
        return {"status": f"대운 범위 밖({len(pillars)}대운 이후)", "pillar": None, "last_pillar": pillars[-1]["ganzhi"]}
    for p in pillars:
        if date.fromisoformat(p["start_date"]) <= at_date <= date.fromisoformat(p["end_date"]):
            return {"status": "대운 재임", "pillar": p}
    return {"status": "대운 없음", "pillar": None}
