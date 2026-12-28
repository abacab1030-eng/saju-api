# -*- coding: utf-8 -*-
"""사주 계산 엔진 v0.3 — 4번 '타이밍 궁합' 모듈 (pair_timing).

두 사람의 입력을 각각 기존 `calculate()`(v0.2-core-r2 규칙 그대로)로 계산한 **객관 계산값만**
나란히 비교한다. 억지 궁합 점수·길흉 단정·개별 피드백 문구는 만들지 않는다.

출력 구성
- `climate_pair`      : 두 원국의 보정 후 한난조습 점수(temp_score/hum_score)와 라벨, 부호 관계, 절대 차이
- `daeun_overlap`     : 기준 연도(start_year) 시점의 현재 대운, 향후 10년 내 교운일(switch_date),
                        18개월 이내 근접 여부(within_18m_switch)·최소 날짜 차이(min_gap_days)·가장 가까운 교운 쌍
- `yearly_timeline`   : 연도별 [year, ganzhi, a_daeun, b_daeun, a_temp_shift, b_temp_shift, same_direction_bool]
- `shared_surface_gaps`: 두 사람 공통 天干(겉) 십신 결핍 플래그 교집합
- `caution_note`      : 고정 주의 문구(원문 그대로)

입력은 명리 계산 필드만 허용한다(최상위: person_a, person_b, start_year, years).
이름·사연·MBTI·혈액형 등 비명리 필드는 최상위 및 person_a/person_b 내부 모두 즉시
`UNKNOWN_FIELD_REJECTED`로 거부한다.
"""
import hashlib
import json
import sys
from datetime import date

from . import calendar_kr as ck
from .constants import LAYER_SCALE
from .johu import temp_ko as _temp_ko, hum_ko as _hum_ko
from .cumulative import climate_contribution
from .daeun import daeun_at
from .engine import ENGINE_BASE_VERSION, ENGINE_VERSION, calculate, canonical_json
from .validation import ALLOWED_FIELDS, NON_MYEONGRI_FIELDS, InputValidationError

MODULE_NAME = "pair_timing"
MODULE_VERSION = "v0.3"

# ---- 입력 기본값·범위 ---------------------------------------------------------
PAIR_TOP_FIELDS = ("person_a", "person_b", "start_year", "years")
DEFAULT_START_YEAR = 2026
DEFAULT_YEARS = 5
MIN_YEARS = 1
MAX_YEARS = 20
START_YEAR_MIN = 1900
START_YEAR_MAX = 2100
PERSON_KEYS = ("person_a", "person_b")

# ---- 판정 상수(전부 영수증·문서에 공개) ---------------------------------------
# 기후 부호 관계: |score| < 0.25 이면 그 축을 '중립'으로 본다(어느 한쪽이라도 해당되면 관계='중립').
NEUTRAL_THRESHOLD = 0.25
RELATION_COMPLEMENT = "서로 채워 줌(반대 기운)"
RELATION_SAME = "같은 방향(닮은 기운)"
RELATION_NEUTRAL = "가운데"
NEUTRAL_THRESHOLD_RULE = (
    "|score| < 0.25 인 쪽이 하나라도 있으면 '가운데'. 두 점수 모두 |score| >= 0.25 이고 부호가 서로 반대"
    "(한쪽 +, 다른 쪽 −)이면 '서로 채워 줌(반대 기운)', 같은 부호면 '같은 방향(닮은 기운)'."
)

# 연도별 temp_shift 방향 판정: |shift| <= 0.25 는 0(중립)으로 본다.
SHIFT_NEUTRAL_THRESHOLD = 0.25
SAME_DIRECTION_RULE = (
    "temp_shift > 0.25 → +1, temp_shift < -0.25 → -1, 그 밖은 0. "
    "a·b의 부호가 같으면(+1=+1, -1=-1, 0=0) same_direction_bool=true."
)

# 교운 시기 근접 판정: 18개월 = 548일(1개월 평균 30.44일) 이내.
SWITCH_PROXIMITY_MONTHS = 18
SWITCH_PROXIMITY_DAYS = 548
DAEUN_WINDOW_YEARS = 10
YEARLY_REF_MONTH = 7
YEARLY_REF_DAY = 1

TEMP_SHIFT_FORMULA = (
    "temp_shift = climate_contribution(daeun_ganzhi, LAYER_SCALE['대운']).temp_delta"
    " + climate_contribution(seun_ganzhi, LAYER_SCALE['세운']).temp_delta"
    " (해당 연도 기준일 07-01에 대운 재임이 아니면 대운 항은 0)."
    " LAYER_SCALE = {'대운': 1.0, '세운': 0.7} — cumulative.py의 원국→대운→세운 누적과 같은 함수·계수."
)

CAUTION_NOTE = "점수나 좋고 나쁨을 단정하지 않아요. 이 결과는 두 사람 타고난 여덟 글자의 온도·습도 방향, 흐름이 바뀌는 시기, 해마다 움직이는 방향만 나란히 비교한 참고값이에요."

# 겉 천간(일간 제외 연·월·시) 십신 그룹 결핍 플래그 — element_flags.flags 와 동일 키, 고정 순서
SURFACE_GAP_FLAGS = (
    "NO_OFFICIAL_SURFACE", "NO_SEAL_SURFACE", "NO_OUTPUT_SURFACE", "NO_WEALTH_SURFACE", "NO_PEER_SURFACE",
)

# 거부 메시지에 '비명리' 안내를 붙이기 위한 힌트 목록(이 목록 밖의 모든 미허용 필드도 거부 대상)
NON_MYEONGRI_HINTS = set(NON_MYEONGRI_FIELDS) | {
    "name", "이름", "성명", "mbti", "blood_type", "혈액형", "nickname", "닉네임", "phone", "연락처",
    "email", "이메일", "address", "주소", "ip", "age", "나이", "photo", "사진", "id", "user",
}


# =============================================================================
# 입력 검증
# =============================================================================
def _raise_unknown(unknown: list, where: str, field=None):
    story_like = [k for k in unknown if str(k).lower() in NON_MYEONGRI_HINTS]
    msg = (
        f"{where}에 허용되지 않은 필드가 있습니다: " + ", ".join(str(k) for k in unknown)
        + ". 타이밍 궁합 입력은 명리 계산 필드만 받으며 이름·사연·MBTI·혈액형 등 비명리 필드는 거부합니다."
    )
    if story_like:
        msg += " (비명리 필드 탐지: " + ", ".join(str(k) for k in story_like) + ")"
    raise InputValidationError(
        "UNKNOWN_FIELD_REJECTED", msg, field,
        {"where": where, "unknown_fields": unknown, "story_like_fields": story_like,
         "allowed_fields": list(PAIR_TOP_FIELDS), "allowed_person_fields": list(ALLOWED_FIELDS)},
    )


def normalize_pair_input(data) -> dict:
    """타이밍 궁합 입력 검증·정규화. 허용 외 필드(비명리 포함)는 즉시 UNKNOWN_FIELD_REJECTED."""
    if not isinstance(data, dict):
        raise InputValidationError("INVALID_INPUT", "입력은 JSON 객체(dict)여야 합니다.", None)
    unknown = sorted(set(data) - set(PAIR_TOP_FIELDS))
    if unknown:
        _raise_unknown(unknown, "최상위 입력", None)
    for key in PERSON_KEYS:
        if key not in data or data[key] is None:
            raise InputValidationError("MISSING_FIELD", f"{key}는 필수입니다(명리 필드로 된 객체).", key)
        if not isinstance(data[key], dict):
            raise InputValidationError("INVALID_INPUT", f"{key}는 JSON 객체(dict)여야 합니다.", key)
        unk = sorted(set(data[key]) - set(ALLOWED_FIELDS))
        if unk:
            first = unk[0]
            _raise_unknown(unk, key, f"{key}.{first}")
    start_year = data.get("start_year", DEFAULT_START_YEAR)
    if not isinstance(start_year, int) or isinstance(start_year, bool) or not (START_YEAR_MIN <= start_year <= START_YEAR_MAX):
        raise InputValidationError(
            "INVALID_START_YEAR", f"start_year는 {START_YEAR_MIN}~{START_YEAR_MAX} 사이 정수여야 합니다.", "start_year")
    years = data.get("years", DEFAULT_YEARS)
    if not isinstance(years, int) or isinstance(years, bool) or not (MIN_YEARS <= years <= MAX_YEARS):
        raise InputValidationError(
            "INVALID_YEARS", f"years는 {MIN_YEARS}~{MAX_YEARS} 사이 정수여야 합니다.", "years")
    return {
        "person_a": dict(data["person_a"]),
        "person_b": dict(data["person_b"]),
        "start_year": start_year,
        "years": years,
    }


# =============================================================================
# 계산 조각
# =============================================================================
def relation_of(x: float, y: float) -> str:
    """기후 점수 두 개의 부호 관계 — 중립 임계값 NEUTRAL_THRESHOLD."""
    if abs(x) < NEUTRAL_THRESHOLD or abs(y) < NEUTRAL_THRESHOLD:
        return RELATION_NEUTRAL
    if (x > 0) != (y > 0):
        return RELATION_COMPLEMENT
    return RELATION_SAME


def _climate_axis(c: dict) -> dict:
    return {
        "temp_score": c["temp_score"], "hum_score": c["hum_score"],
        "temp_label": c["temp_label"], "hum_label": c["hum_label"],
    }


def build_climate_pair(ra: dict, rb: dict) -> dict:
    ca, cb = ra["johu"]["natal_climate"], rb["johu"]["natal_climate"]
    a, b = _climate_axis(ca), _climate_axis(cb)
    return {
        "a": a,
        "b": b,
        "temp_relation": relation_of(a["temp_score"], b["temp_score"]),
        "hum_relation": relation_of(a["hum_score"], b["hum_score"]),
        "temp_gap": round(abs(a["temp_score"] - b["temp_score"]), 2),
        "hum_gap": round(abs(a["hum_score"] - b["hum_score"]), 2),
        "neutral_threshold": NEUTRAL_THRESHOLD,
        "neutral_threshold_rule": NEUTRAL_THRESHOLD_RULE,
        "definition": (
            "temp_score/hum_score는 각 원국의 v0.2-core 보정 후 johu.natal_climate 값 그대로. "
            "gap = |a − b| (소수 둘째 자리). 부호 관계만 계산하며 점수 합산·순위·단정은 하지 않는다."
        ),
    }


def _daeun_info(daeun_block: dict, at_date: date) -> dict:
    res = daeun_at(daeun_block, at_date)
    p = res.get("pillar")
    return {
        "status": res["status"],
        "index": p["index"] if p else None,
        "ganzhi": p["ganzhi"] if p else None,
        "start_date": p["start_date"] if p else None,
        "end_date": p["end_date"] if p else None,
        "start_age_man": p["start_age_man"] if p else None,
        "end_age_man": p["end_age_man"] if p else None,
    }


def _switches_in_window(daeun_block: dict, ref_date: date, window_end: date) -> list:
    out = []
    pillars = daeun_block["pillars"]
    for i, p in enumerate(pillars):
        sd = date.fromisoformat(p["start_date"])
        if ref_date <= sd <= window_end:
            out.append({
                "switch_date": p["start_date"],
                "daeun_index": p["index"],
                "ganzhi": p["ganzhi"],
                "from_ganzhi": pillars[i - 1]["ganzhi"] if i > 0 else None,
                "from_status": "직전 대운" if i > 0 else "대운 전(원국)",
                "start_age_man": p["start_age_man"],
            })
    return out


def build_daeun_overlap(ra: dict, rb: dict, start_year: int) -> dict:
    ref_date = date(start_year, 1, 1)
    window_end = date(start_year + DAEUN_WINDOW_YEARS, 1, 1)
    da, db = ra["daeun"], rb["daeun"]
    a_sw = _switches_in_window(da, ref_date, window_end)
    b_sw = _switches_in_window(db, ref_date, window_end)

    pairs = []
    for sa in a_sw:
        d_a = date.fromisoformat(sa["switch_date"])
        for sb in b_sw:
            d_b = date.fromisoformat(sb["switch_date"])
            pairs.append({
                "a_switch_date": sa["switch_date"], "a_daeun_index": sa["daeun_index"], "a_ganzhi": sa["ganzhi"],
                "b_switch_date": sb["switch_date"], "b_daeun_index": sb["daeun_index"], "b_ganzhi": sb["ganzhi"],
                "gap_days": abs((d_a - d_b).days),
                "signed_gap_days": (d_b - d_a).days,
                "within_18m_switch": abs((d_a - d_b).days) <= SWITCH_PROXIMITY_DAYS,
            })
    pairs.sort(key=lambda x: (x["gap_days"], x["a_switch_date"], x["b_switch_date"],
                              x["a_daeun_index"], x["b_daeun_index"]))
    nearest = pairs[0] if pairs else None
    min_gap_days = nearest["gap_days"] if nearest else None
    within = bool(min_gap_days is not None and min_gap_days <= SWITCH_PROXIMITY_DAYS)

    if a_sw and b_sw:
        note = "교운일은 대운 pillars[].start_date(정밀 대운수, 만 나이 기준)를 그대로 사용했다."
    else:
        missing = []
        if not a_sw:
            missing.append("person_a")
        if not b_sw:
            missing.append("person_b")
        note = ("향후 10년 창(window) 안에 교운일이 없는 사람이 있어 근접 비교 쌍이 없다: " + ", ".join(missing))

    return {
        "reference_date": ref_date.isoformat(),
        "window_years": DAEUN_WINDOW_YEARS,
        "window_end_date": window_end.isoformat(),
        "switch_proximity_months": SWITCH_PROXIMITY_MONTHS,
        "switch_proximity_days": SWITCH_PROXIMITY_DAYS,
        "a": {
            "current": _daeun_info(da, ref_date),
            "direction": da["direction"],
            "switches": a_sw,
            "time_unknown_window": da["count"].get("time_unknown_window"),
        },
        "b": {
            "current": _daeun_info(db, ref_date),
            "direction": db["direction"],
            "switches": b_sw,
            "time_unknown_window": db["count"].get("time_unknown_window"),
        },
        "min_gap_days": min_gap_days,
        "within_18m_switch": within,
        "nearest_pair": nearest,
        "pairs_within_18m": [p for p in pairs if p["within_18m_switch"]],
        "all_switch_pairs_count": len(pairs),
        "note": note,
    }


def _year_direction(shift: float) -> int:
    if shift > SHIFT_NEUTRAL_THRESHOLD:
        return 1
    if shift < -SHIFT_NEUTRAL_THRESHOLD:
        return -1
    return 0


_DIRECTION_LABEL = {1: "상승(+)", -1: "하강(−)", 0: "중립(변화 미미)"}


def temp_shift_for_year(daeun_ganzhi, seun_ganzhi: str) -> float:
    """연도별 온도 변화량 — cumulative.py의 대운(1.0)+세운(0.7) layer contribution 합."""
    t = climate_contribution(seun_ganzhi, LAYER_SCALE["세운"])["temp_delta"]
    if daeun_ganzhi:
        t += climate_contribution(daeun_ganzhi, LAYER_SCALE["대운"])["temp_delta"]
    return round(t, 2)


def build_yearly_timeline(ra: dict, rb: dict, start_year: int, years: int):
    da, db = ra["daeun"], rb["daeun"]
    natal_ta = ra["johu"]["natal_climate"]["temp_score"]
    natal_tb = rb["johu"]["natal_climate"]["temp_score"]
    timeline, detail = [], []
    for y in range(start_year, start_year + years):
        gz = ck.seun_ganzhi(y)
        ref = date(y, YEARLY_REF_MONTH, YEARLY_REF_DAY)
        ia = _daeun_info(da, ref)
        ib = _daeun_info(db, ref)
        a_shift = temp_shift_for_year(ia["ganzhi"], gz)
        b_shift = temp_shift_for_year(ib["ganzhi"], gz)
        da_dir, db_dir = _year_direction(a_shift), _year_direction(b_shift)
        same = (da_dir == db_dir)

        def _sw_in_year(block):
            out = []
            for p in block["pillars"]:
                sd = date.fromisoformat(p["start_date"])
                if y == sd.year:
                    out.append({"switch_date": p["start_date"], "daeun_index": p["index"], "ganzhi": p["ganzhi"]})
            return out

        timeline.append([y, gz, ia["ganzhi"], ib["ganzhi"], a_shift, b_shift, same])
        detail.append({
            "year": y, "seun_ganzhi": gz, "ref_date": ref.isoformat(),
            "a_daeun_index": ia["index"], "a_daeun_status": ia["status"],
            "b_daeun_index": ib["index"], "b_daeun_status": ib["status"],
            "a_switch_in_year": _sw_in_year(da), "b_switch_in_year": _sw_in_year(db),
            "a_temp_shift": a_shift, "b_temp_shift": b_shift,
            "a_shift_direction": _DIRECTION_LABEL[da_dir], "b_shift_direction": _DIRECTION_LABEL[db_dir],
            "same_direction_bool": same,
            "a_temp_with_daeun_seun": round(natal_ta + a_shift, 2),
            "b_temp_with_daeun_seun": round(natal_tb + b_shift, 2),
        })
    return timeline, detail


def build_shared_surface_gaps(ra: dict, rb: dict) -> dict:
    fa = ra["element_flags"]["flags"]
    fb = rb["element_flags"]["flags"]
    a_gaps = [k for k in SURFACE_GAP_FLAGS if fa.get(k)]
    b_gaps = [k for k in SURFACE_GAP_FLAGS if fb.get(k)]
    shared = [k for k in SURFACE_GAP_FLAGS if k in a_gaps and k in b_gaps]
    return {
        "shared_surface_gaps": shared,
        "a_surface_gaps": a_gaps,
        "b_surface_gaps": b_gaps,
        "flag_order": list(SURFACE_GAP_FLAGS),
        "definition": (
            "element_flags.flags 중 NO_*_SURFACE(겉 천간 — 일간 제외 연·월·시 천간에 해당 십성 그룹 글자 0개)의 "
            "두 사람 교집합. 사실 집계이며 길흉·궁합 판정이 아니다."
        ),
    }


def _person_summary(r: dict) -> dict:
    p = r["pillars"]
    c = r["johu"]["natal_climate"]
    return {
        "pillars": [p[k]["ganzhi"] if p.get(k) else None for k in ("year", "month", "day", "hour")],
        "pillar_mode": p.get("mode"),
        "climate_label": f"{_temp_ko(c['temp_label'])}·{_hum_ko(c['hum_label'])}",
        "temp_score": c["temp_score"], "hum_score": c["hum_score"],
        "temp_label": c["temp_label"], "hum_label": c["hum_label"],
        "daeun_direction": r["daeun"]["direction"],
    }


def _invalid_time_result(normalized: dict, ra: dict, rb: dict) -> dict:
    bad_key, bad_r = ("person_a", ra) if not ra.get("ok") else ("person_b", rb)
    return {
        "engine_version": ENGINE_VERSION,
        "engine_base_version": ENGINE_BASE_VERSION,
        "module": MODULE_NAME,
        "module_version": MODULE_VERSION,
        "ok": False,
        "status": "invalid_time",
        "error": {
            "code": bad_r["error"]["code"],
            "person": bad_key,
            "message": bad_r["error"]["message"],
            "first_valid_after_input": bad_r["error"].get("first_valid_after_input"),
        },
        "caution_note": CAUTION_NOTE,
    }


def _constants_block() -> dict:
    return {
        "neutral_threshold": NEUTRAL_THRESHOLD,
        "neutral_threshold_rule": NEUTRAL_THRESHOLD_RULE,
        "relation_labels": [RELATION_COMPLEMENT, RELATION_SAME, RELATION_NEUTRAL],
        "shift_neutral_threshold": SHIFT_NEUTRAL_THRESHOLD,
        "same_direction_rule": SAME_DIRECTION_RULE,
        "switch_proximity_months": SWITCH_PROXIMITY_MONTHS,
        "switch_proximity_days": SWITCH_PROXIMITY_DAYS,
        "daeun_window_years": DAEUN_WINDOW_YEARS,
        "yearly_ref_date_rule": "연도별 대운 재임 판정 기준일 = 해당 연도 07-01(yearly_ref_month=7, yearly_ref_day=1)",
        "yearly_ref_month": YEARLY_REF_MONTH,
        "yearly_ref_day": YEARLY_REF_DAY,
        "temp_shift_formula": TEMP_SHIFT_FORMULA,
        "layer_scale": dict(LAYER_SCALE),
        "default_start_year": DEFAULT_START_YEAR,
        "default_years": DEFAULT_YEARS,
        "years_range": [MIN_YEARS, MAX_YEARS],
        "surface_gap_flag_order": list(SURFACE_GAP_FLAGS),
    }


# =============================================================================
# 공개 API
# =============================================================================
def calculate_pair_timing(data: dict) -> dict:
    """타이밍 궁합 입력 → 객관 계산값 JSON(dict).

    허용 외 필드(비명리 포함)는 InputValidationError(UNKNOWN_FIELD_REJECTED)로 거부한다.
    존재하지 않는 지역 시각(DST 점프 등)은 ok=false·status='invalid_time'으로 돌려준다.
    """
    normalized = normalize_pair_input(data)
    ra = calculate(normalized["person_a"])
    rb = calculate(normalized["person_b"])
    if not ra.get("ok") or not rb.get("ok"):
        return _invalid_time_result(normalized, ra, rb)

    start_year, years = normalized["start_year"], normalized["years"]
    climate_pair = build_climate_pair(ra, rb)
    daeun_overlap = build_daeun_overlap(ra, rb, start_year)
    timeline, detail = build_yearly_timeline(ra, rb, start_year, years)
    gaps = build_shared_surface_gaps(ra, rb)

    return {
        "engine_version": ENGINE_VERSION,
        "engine_base_version": ENGINE_BASE_VERSION,
        "module": MODULE_NAME,
        "module_version": MODULE_VERSION,
        "ok": True,
        "status": "ok",
        "input": {
            "person_a": normalized["person_a"],
            "person_b": normalized["person_b"],
            "start_year": start_year,
            "years": years,
        },
        "constants": _constants_block(),
        "person_summaries": {"a": _person_summary(ra), "b": _person_summary(rb)},
        "climate_pair": climate_pair,
        "daeun_overlap": daeun_overlap,
        "yearly_timeline": timeline,
        "yearly_timeline_detail": detail,
        "shared_surface_gaps": gaps["shared_surface_gaps"],
        "shared_surface_gaps_detail": gaps,
        "caution_note": CAUTION_NOTE,
        "sources": {
            "basis": "v0.3 명세 A — 타이밍 궁합(pair_timing). 두 사람 원국은 기존 calculate() 영수증(v0.2-core-r2 규칙 유지)을 그대로 사용한다.",
            "temp_shift": "cumulative.climate_contribution + constants.LAYER_SCALE (대운 1.0, 세운 0.7)",
            "caution": CAUTION_NOTE,
        },
    }


def pair_timing_json(data: dict, indent=None) -> str:
    out = calculate_pair_timing(data)
    if indent is None:
        return canonical_json(out)
    return json.dumps(out, ensure_ascii=False, sort_keys=True, indent=indent)


def pair_timing_hash(data: dict) -> str:
    return hashlib.sha256(pair_timing_json(data).encode("utf-8")).hexdigest()


def main(argv=None) -> int:
    argv = sys.argv if argv is None else argv
    raw = argv[1] if len(argv) > 1 else sys.stdin.read()
    try:
        data = json.loads(raw)
    except Exception as e:
        print(json.dumps({"ok": False, "error": {"code": "INVALID_JSON", "message": str(e)}}, ensure_ascii=False))
        return 2
    try:
        print(pair_timing_json(data, indent=2))
        return 0
    except InputValidationError as e:
        print(json.dumps(e.to_dict(), ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
