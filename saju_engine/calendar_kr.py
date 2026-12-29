# -*- coding: utf-8 -*-
"""한국 표준시 · 서머타임 · 진태양시 · 절기 · 음양력 (순수 표준 라이브러리).

외부 패키지 없이 동작한다.
- 절기 시각: data_solar_terms.TERM_UTC (sajuguide 공개 천문 계산 CSV, 1900~2100, UTC 분 단위)
- 음양력: data_lunar.KOREAN_LUNAR_DATA (korean_lunar_calendar 패키지가 vendoring한 KARI 계열 데이터, 1000~2050)
- 표준시·서머타임: 국가기록원·KISTI·IANA tzdb `Asia/Seoul` 전사(3-daeun-curve §3) 기준 전환표
- 균시차(EoT): NOAA/Spencer 근사식(±약 30초), 기본 옵션은 미적용
"""
import bisect
import math
import os
from datetime import date, datetime, timedelta
from datetime import timezone as _tz_module

_UTC = _tz_module.utc

from . import data_lunar
from . import data_solar_terms as terms_data

KST = 0
H = 3600
M = 60


def _t(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")


# 한국 표준시·서머타임 전환표 (UTC 절대순간, 오프셋은 초)
# kind: standard_time_change | dst_start | dst_end | name_only
TRANSITIONS = [
    {"utc": _t("1908-03-31 15:32:08"), "before": 8 * H + 27 * M + 52, "after": 8 * H + 30 * M,
     "kind": "standard_time_change", "note": "1908-04-01 LMT → 동경 127.5°(UTC+08:30)"},
    {"utc": _t("1911-12-31 15:30:00"), "before": 8 * H + 30 * M, "after": 9 * H,
     "kind": "standard_time_change", "note": "1912-01-01 동경 135°(UTC+09:00) 전환, 00:00→00:30"},
    {"utc": _t("1945-09-07 15:00:00"), "before": 9 * H, "after": 9 * H,
     "kind": "name_only", "note": "1945-09-08 JST→KST 명칭 변경(오프셋 동일)"},
    {"utc": _t("1948-05-31 15:00:00"), "before": 9 * H, "after": 10 * H,
     "kind": "dst_start", "note": "1948 서머타임 시작(06-01 00:00→01:00)"},
    {"utc": _t("1948-09-12 14:00:00"), "before": 10 * H, "after": 9 * H,
     "kind": "dst_end", "note": "1948 서머타임 종료(09-13 00:00→09-12 23:00)"},
    {"utc": _t("1949-04-02 15:00:00"), "before": 9 * H, "after": 10 * H,
     "kind": "dst_start", "note": "1949 서머타임 시작(04-03 00:00→01:00)"},
    {"utc": _t("1949-09-10 14:00:00"), "before": 10 * H, "after": 9 * H,
     "kind": "dst_end", "note": "1949 서머타임 종료(09-11 00:00→09-10 23:00)"},
    {"utc": _t("1950-03-31 15:00:00"), "before": 9 * H, "after": 10 * H,
     "kind": "dst_start", "note": "1950 서머타임 시작(04-01 00:00→01:00)"},
    {"utc": _t("1950-09-09 14:00:00"), "before": 10 * H, "after": 9 * H,
     "kind": "dst_end", "note": "1950 서머타임 종료(09-10 00:00→09-09 23:00). KISTI 표는 09-11 0시 종료로 표기(확인 필요)"},
    {"utc": _t("1951-05-05 15:00:00"), "before": 9 * H, "after": 10 * H,
     "kind": "dst_start", "note": "1951 서머타임 시작(05-06 00:00→01:00)"},
    {"utc": _t("1951-09-08 14:00:00"), "before": 10 * H, "after": 9 * H,
     "kind": "dst_end", "note": "1951 서머타임 종료(09-09 00:00→09-08 23:00)"},
    {"utc": _t("1954-03-20 15:00:00"), "before": 9 * H, "after": 8 * H + 30 * M,
     "kind": "standard_time_change", "note": "1954-03-21 동경 127.5°(UTC+08:30) 전환. 법령은 00:30부터, IANA는 00:00 전환(확인 필요)"},
    {"utc": _t("1955-05-04 15:30:00"), "before": 8 * H + 30 * M, "after": 9 * H + 30 * M,
     "kind": "dst_start", "note": "1955 서머타임 시작(05-05 00:00→01:00; 127.5°+DST=UTC+09:30)"},
    {"utc": _t("1955-09-08 14:30:00"), "before": 9 * H + 30 * M, "after": 8 * H + 30 * M,
     "kind": "dst_end", "note": "1955 서머타임 종료(09-09 00:00→09-08 23:00)"},
    {"utc": _t("1956-05-19 15:30:00"), "before": 8 * H + 30 * M, "after": 9 * H + 30 * M,
     "kind": "dst_start", "note": "1956 서머타임 시작(05-20 00:00→01:00)"},
    {"utc": _t("1956-09-29 14:30:00"), "before": 9 * H + 30 * M, "after": 8 * H + 30 * M,
     "kind": "dst_end", "note": "1956 서머타임 종료(09-30 00:00→09-29 23:00)"},
    {"utc": _t("1957-05-04 15:30:00"), "before": 8 * H + 30 * M, "after": 9 * H + 30 * M,
     "kind": "dst_start", "note": "1957 서머타임 시작(05-05 00:00→01:00)"},
    {"utc": _t("1957-09-21 14:30:00"), "before": 9 * H + 30 * M, "after": 8 * H + 30 * M,
     "kind": "dst_end", "note": "1957 서머타임 종료(09-22 00:00→09-21 23:00)"},
    {"utc": _t("1958-05-03 15:30:00"), "before": 8 * H + 30 * M, "after": 9 * H + 30 * M,
     "kind": "dst_start", "note": "1958 서머타임 시작(05-04 00:00→01:00)"},
    {"utc": _t("1958-09-20 14:30:00"), "before": 9 * H + 30 * M, "after": 8 * H + 30 * M,
     "kind": "dst_end", "note": "1958 서머타임 종료(09-21 00:00→09-20 23:00)"},
    {"utc": _t("1959-05-02 15:30:00"), "before": 8 * H + 30 * M, "after": 9 * H + 30 * M,
     "kind": "dst_start", "note": "1959 서머타임 시작(05-03 00:00→01:00)"},
    {"utc": _t("1959-09-19 14:30:00"), "before": 9 * H + 30 * M, "after": 8 * H + 30 * M,
     "kind": "dst_end", "note": "1959 서머타임 종료(09-20 00:00→09-19 23:00)"},
    {"utc": _t("1960-04-30 15:30:00"), "before": 8 * H + 30 * M, "after": 9 * H + 30 * M,
     "kind": "dst_start", "note": "1960 서머타임 시작(05-01 00:00→01:00)"},
    {"utc": _t("1960-09-17 14:30:00"), "before": 9 * H + 30 * M, "after": 8 * H + 30 * M,
     "kind": "dst_end", "note": "1960 서머타임 종료(09-18 00:00→09-17 23:00)"},
    {"utc": _t("1961-08-09 15:30:00"), "before": 8 * H + 30 * M, "after": 9 * H,
     "kind": "standard_time_change", "note": "1961-08-10 동경 135°(UTC+09:00) 전환. 00:00→00:30, 00:00~00:29 존재하지 않음"},
    {"utc": _t("1987-05-09 17:00:00"), "before": 9 * H, "after": 10 * H,
     "kind": "dst_start", "note": "1987 서머타임 시작(05-10 02:00→03:00)"},
    {"utc": _t("1987-10-10 17:00:00"), "before": 10 * H, "after": 9 * H,
     "kind": "dst_end", "note": "1987 서머타임 종료(10-11 03:00→02:00)"},
    {"utc": _t("1988-05-07 17:00:00"), "before": 9 * H, "after": 10 * H,
     "kind": "dst_start", "note": "1988 서머타임 시작(05-08 02:00→03:00)"},
    {"utc": _t("1988-10-08 17:00:00"), "before": 10 * H, "after": 9 * H,
     "kind": "dst_end", "note": "1988 서머타임 종료(10-09 03:00→02:00)"},
]
_TRANSITION_UTCS = [t["utc"] for t in TRANSITIONS]

# 12회 서머타임 기간 (문서 §3 기준; 참고 표시용)
DST_PERIODS = [
    ("1948", "1948-06-01 00:00", "1948-09-12 23:00"),
    ("1949", "1949-04-03 00:00", "1949-09-10 23:00"),
    ("1950", "1950-04-01 00:00", "1950-09-09 23:00"),
    ("1951", "1951-05-06 00:00", "1951-09-08 23:00"),
    ("1955", "1955-05-05 00:00", "1955-09-08 23:00"),
    ("1956", "1956-05-20 00:00", "1956-09-29 23:00"),
    ("1957", "1957-05-05 00:00", "1957-09-21 23:00"),
    ("1958", "1958-05-04 00:00", "1958-09-20 23:00"),
    ("1959", "1959-05-03 00:00", "1959-09-19 23:00"),
    ("1960", "1960-05-01 00:00", "1960-09-17 23:00"),
    ("1987", "1987-05-10 03:00", "1987-10-11 02:00"),
    ("1988", "1988-05-08 03:00", "1988-10-09 02:00"),
]

# 주요 도시 경도 (3-daeun-curve §3-1)
# v0.5.5.13 — 기존 7곳 → 17개 시·도 + 주요 시·군 65곳으로 확대(목록에 없는 곳은 화면에서 경도 직접 입력).
# 각 항목의 "group"은 화면의 선택 목록 묶음(optgroup)에만 쓰이며 계산에는 쓰이지 않는다.
CITIES = {
    "Seoul": {"ko": "서울", "lon": 126.98, "group": "특별·광역시", "aliases": ["seoul", "서울"]},
    "Busan": {"ko": "부산", "lon": 129.08, "group": "특별·광역시", "aliases": ["busan", "부산"]},
    "Daegu": {"ko": "대구", "lon": 128.60, "group": "특별·광역시", "aliases": ["daegu", "대구"]},
    "Incheon": {"ko": "인천", "lon": 126.71, "group": "특별·광역시", "aliases": ["incheon", "인천"]},
    "Gwangju": {"ko": "광주", "lon": 126.85, "group": "특별·광역시", "aliases": ["gwangju", "광주"]},
    "Daejeon": {"ko": "대전", "lon": 127.38, "group": "특별·광역시", "aliases": ["daejeon", "대전"]},
    "Ulsan": {"ko": "울산", "lon": 129.31, "group": "특별·광역시", "aliases": ["ulsan", "울산"]},
    "Sejong": {"ko": "세종", "lon": 127.29, "group": "특별·광역시", "aliases": ["sejong", "세종"]},
    "Suwon": {"ko": "수원(경기)", "lon": 127.03, "group": "도청 소재지", "aliases": ["suwon", "수원"]},
    "Chuncheon": {"ko": "춘천(강원)", "lon": 127.73, "group": "도청 소재지", "aliases": ["chuncheon", "춘천"]},
    "Cheongju": {"ko": "청주(충북)", "lon": 127.49, "group": "도청 소재지", "aliases": ["cheongju", "청주"]},
    "Cheonan": {"ko": "천안(충남)", "lon": 127.16, "group": "도청 소재지", "aliases": ["cheonan", "천안"]},
    "Jeonju": {"ko": "전주(전북)", "lon": 127.15, "group": "도청 소재지", "aliases": ["jeonju", "전주"]},
    "Muan": {"ko": "무안(전남)", "lon": 126.47, "group": "도청 소재지", "aliases": ["muan", "무안"]},
    "Andong": {"ko": "안동(경북)", "lon": 128.73, "group": "도청 소재지", "aliases": ["andong", "안동"]},
    "Changwon": {"ko": "창원(경남)", "lon": 128.68, "group": "도청 소재지", "aliases": ["changwon", "창원"]},
    "Jeju": {"ko": "제주", "lon": 126.53, "group": "도청 소재지", "aliases": ["jeju", "제주"]},
    "Goyang": {"ko": "고양", "lon": 126.83, "group": "주요 시·군", "aliases": ["goyang", "고양"]},
    "Yongin": {"ko": "용인", "lon": 127.18, "group": "주요 시·군", "aliases": ["yongin", "용인"]},
    "Seongnam": {"ko": "성남", "lon": 127.14, "group": "주요 시·군", "aliases": ["seongnam", "성남"]},
    "Bucheon": {"ko": "부천", "lon": 126.78, "group": "주요 시·군", "aliases": ["bucheon", "부천"]},
    "Ansan": {"ko": "안산", "lon": 126.83, "group": "주요 시·군", "aliases": ["ansan", "안산"]},
    "Anyang": {"ko": "안양", "lon": 126.93, "group": "주요 시·군", "aliases": ["anyang", "안양"]},
    "Pyeongtaek": {"ko": "평택", "lon": 127.11, "group": "주요 시·군", "aliases": ["pyeongtaek", "평택"]},
    "Paju": {"ko": "파주", "lon": 126.78, "group": "주요 시·군", "aliases": ["paju", "파주"]},
    "Uijeongbu": {"ko": "의정부", "lon": 127.05, "group": "주요 시·군", "aliases": ["uijeongbu", "의정부"]},
    "Gimpo": {"ko": "김포", "lon": 126.72, "group": "주요 시·군", "aliases": ["gimpo", "김포"]},
    "Wonju": {"ko": "원주", "lon": 127.95, "group": "주요 시·군", "aliases": ["wonju", "원주"]},
    "Gangneung": {"ko": "강릉", "lon": 128.88, "group": "주요 시·군", "aliases": ["gangneung", "강릉"]},
    "Sokcho": {"ko": "속초", "lon": 128.59, "group": "주요 시·군", "aliases": ["sokcho", "속초"]},
    "Donghae": {"ko": "동해", "lon": 129.11, "group": "주요 시·군", "aliases": ["donghae", "동해"]},
    "Taebaek": {"ko": "태백", "lon": 128.99, "group": "주요 시·군", "aliases": ["taebaek", "태백"]},
    "Chungju": {"ko": "충주", "lon": 127.93, "group": "주요 시·군", "aliases": ["chungju", "충주"]},
    "Jecheon": {"ko": "제천", "lon": 128.19, "group": "주요 시·군", "aliases": ["jecheon", "제천"]},
    "Asan": {"ko": "아산", "lon": 127.00, "group": "주요 시·군", "aliases": ["asan", "아산"]},
    "Gongju": {"ko": "공주", "lon": 127.12, "group": "주요 시·군", "aliases": ["gongju", "공주"]},
    "Seosan": {"ko": "서산", "lon": 126.45, "group": "주요 시·군", "aliases": ["seosan", "서산"]},
    "Nonsan": {"ko": "논산", "lon": 127.10, "group": "주요 시·군", "aliases": ["nonsan", "논산"]},
    "Dangjin": {"ko": "당진", "lon": 126.63, "group": "주요 시·군", "aliases": ["dangjin", "당진"]},
    "Boryeong": {"ko": "보령", "lon": 126.61, "group": "주요 시·군", "aliases": ["boryeong", "보령"]},
    "Gunsan": {"ko": "군산", "lon": 126.74, "group": "주요 시·군", "aliases": ["gunsan", "군산"]},
    "Iksan": {"ko": "익산", "lon": 126.96, "group": "주요 시·군", "aliases": ["iksan", "익산"]},
    "Jeongeup": {"ko": "정읍", "lon": 126.86, "group": "주요 시·군", "aliases": ["jeongeup", "정읍"]},
    "Namwon": {"ko": "남원", "lon": 127.39, "group": "주요 시·군", "aliases": ["namwon", "남원"]},
    "Gimje": {"ko": "김제", "lon": 126.88, "group": "주요 시·군", "aliases": ["gimje", "김제"]},
    "Mokpo": {"ko": "목포", "lon": 126.39, "group": "주요 시·군", "aliases": ["mokpo", "목포"]},
    "Yeosu": {"ko": "여수", "lon": 127.66, "group": "주요 시·군", "aliases": ["yeosu", "여수"]},
    "Suncheon": {"ko": "순천", "lon": 127.49, "group": "주요 시·군", "aliases": ["suncheon", "순천"]},
    "Naju": {"ko": "나주", "lon": 126.71, "group": "주요 시·군", "aliases": ["naju", "나주"]},
    "Gwangyang": {"ko": "광양", "lon": 127.70, "group": "주요 시·군", "aliases": ["gwangyang", "광양"]},
    "Damyang": {"ko": "담양", "lon": 126.99, "group": "주요 시·군", "aliases": ["damyang", "담양"]},
    "Pohang": {"ko": "포항", "lon": 129.34, "group": "주요 시·군", "aliases": ["pohang", "포항"]},
    "Gyeongju": {"ko": "경주", "lon": 129.22, "group": "주요 시·군", "aliases": ["gyeongju", "경주"]},
    "Gumi": {"ko": "구미", "lon": 128.34, "group": "주요 시·군", "aliases": ["gumi", "구미"]},
    "Yeongju": {"ko": "영주", "lon": 128.63, "group": "주요 시·군", "aliases": ["yeongju", "영주"]},
    "Sangju": {"ko": "상주", "lon": 128.16, "group": "주요 시·군", "aliases": ["sangju", "상주"]},
    "Ulleung": {"ko": "울릉", "lon": 130.90, "group": "주요 시·군", "aliases": ["ulleung", "울릉"]},
    "Jinju": {"ko": "진주", "lon": 128.08, "group": "주요 시·군", "aliases": ["jinju", "진주"]},
    "Gimhae": {"ko": "김해", "lon": 128.89, "group": "주요 시·군", "aliases": ["gimhae", "김해"]},
    "Yangsan": {"ko": "양산", "lon": 129.04, "group": "주요 시·군", "aliases": ["yangsan", "양산"]},
    "Geoje": {"ko": "거제", "lon": 128.62, "group": "주요 시·군", "aliases": ["geoje", "거제"]},
    "Tongyeong": {"ko": "통영", "lon": 128.43, "group": "주요 시·군", "aliases": ["tongyeong", "통영"]},
    "Sacheon": {"ko": "사천", "lon": 127.99, "group": "주요 시·군", "aliases": ["sacheon", "사천"]},
    "Miryang": {"ko": "밀양", "lon": 128.75, "group": "주요 시·군", "aliases": ["miryang", "밀양"]},
    "Seogwipo": {"ko": "서귀포", "lon": 126.56, "group": "주요 시·군", "aliases": ["seogwipo", "서귀포"]},
}
_CITY_LOOKUP = {}
for _k, _v in CITIES.items():
    _CITY_LOOKUP[_k.lower()] = _k
    for _a in _v["aliases"]:
        _CITY_LOOKUP[_a.lower()] = _k


def normalize_city(name: str):
    if name is None:
        return "Seoul"
    if not isinstance(name, str):
        return None
    return _CITY_LOOKUP.get(name.strip().lower())


def city_lmt_seconds(city: str) -> int:
    """도시 지방평균시(LMT) 오프셋(초). 경도 × 240초/도."""
    return int(round(CITIES[city]["lon"] * 240))


def _fmt_offset(sec: int) -> str:
    sign = "+" if sec >= 0 else "-"
    sec = abs(int(sec))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if s:
        return f"UTC{sign}{h:02d}:{m:02d}:{s:02d}"
    return f"UTC{sign}{h:02d}:{m:02d}"


def offset_at_utc(u: datetime, city: str = "Seoul") -> int:
    """UTC 절대순간 u에서의 한국 시계 오프셋(초)."""
    if u < _TRANSITION_UTCS[0]:
        return city_lmt_seconds(city)
    idx = bisect.bisect_right(_TRANSITION_UTCS, u) - 1
    return TRANSITIONS[idx]["after"]


def is_dst_offset(offset_sec: int, city: str) -> bool:
    """오프셋이 서머타임(+60분)인지 판정."""
    if offset_sec == city_lmt_seconds(city):
        return False
    if offset_sec == 8 * H + 30 * M:
        return False
    if offset_sec == 9 * H:
        return False
    # 1955~1960: 표준 8:30 + 1h = 9:30 / 1948~1951·1987~88: 표준 9h + 1h = 10h
    return offset_sec in (9 * H + 30 * M, 10 * H)


def standard_meridian_for_offset(offset_sec: int, city: str):
    """시대 표준자오선(경도) — DST 오프셋이면 표준시 기준 자오선."""
    if offset_sec == city_lmt_seconds(city) and offset_sec not in (8 * H + 30 * M, 9 * H):
        return None
    if offset_sec in (8 * H + 30 * M, 9 * H + 30 * M):
        return 127.5
    if offset_sec in (9 * H, 10 * H):
        return 135.0
    return None


def _candidate_offsets(city: str):
    offs = {city_lmt_seconds(city), 8 * H + 30 * M, 9 * H, 9 * H + 30 * M, 10 * H}
    return sorted(offs)


def resolve_clock_to_utc(clock_dt: datetime, city: str = "Seoul") -> dict:
    """당시 한국 시계 시각(naive) → 가능한 UTC 절대순간 후보들.

    - 후보가 0개: 존재하지 않는 시각(서머타임 시작 점프·표준시 전환 점프)
    - 후보가 2개 이상: 두 번 존재한 시각(서머타임 종료 되돌림) / 1954-03-21 법령 해석
    """
    cands = []
    for o in _candidate_offsets(city):
        u = clock_dt - timedelta(seconds=o)
        if offset_at_utc(u, city) == o:
            cands.append({
                "utc": u,
                "offset_seconds": o,
                "offset_label": _fmt_offset(o),
                "is_dst": is_dst_offset(o, city),
                "source": "IANA tzdb Asia/Seoul 전사 기준",
            })
    flags = []
    cands.sort(key=lambda c: c["utc"])
    # 1954-03-21 법령(대통령령 제876호) 해석: 00:30부터 전환 → 00:00~00:29가 두 번 존재
    if clock_dt.date() == date(1954, 3, 21) and clock_dt.time() < datetime(1954, 3, 21, 0, 30).time():
        o = 9 * H
        u = clock_dt - timedelta(seconds=o)
        if not any(c["utc"] == u for c in cands):
            cands.append({
                "utc": u, "offset_seconds": o, "offset_label": _fmt_offset(o),
                "is_dst": False,
                "source": "법령 해석 후보(전환 전 +09:00): 1954-03-21 00:30부터 127.5° 전환",
            })
        flags.append({
            "code": "STANDARD_TIME_BOUNDARY_1954",
            "level": "경계 주의",
            "message": "1954-03-21 표준시 전환일 00:00~00:29 구간: 법령(00:30 전환)과 IANA tzdb(00:00 전환) 기록이 달라 후보 병기 — 확인 필요",
        })
    # 1950 서머타임 종료일 표기 차이
    if clock_dt.date() in (date(1950, 9, 10), date(1950, 9, 11)):
        flags.append({
            "code": "DST_END_1950_RECORD_DIFF",
            "level": "경계 주의",
            "message": "1950년 서머타임 종료일: KISTI 09-11 0시 / IANA·정리표 09-10 00:00 종료 — 표기 차이, 확인 필요",
        })
    # 전환 순간 ±2시간 이내 경계 플래그
    for tr in TRANSITIONS:
        if tr["kind"] == "name_only":
            continue
        for o in {tr["before"], tr["after"]}:
            local_clock = tr["utc"] + timedelta(seconds=o)
            delta = abs((clock_dt - local_clock).total_seconds())
            if delta <= 2 * 3600:
                flags.append({
                    "code": "CLOCK_TRANSITION_NEAR",
                    "level": "경계 주의",
                    "message": f"{local_clock:%Y-%m-%d %H:%M} 전후 전환({tr['kind']})과 {delta/60:.0f}분 거리: {tr['note']}",
                })
                break
    return {
        "candidates": cands,
        "nonexistent": len(cands) == 0,
        "ambiguous": len(cands) >= 2,
        "boundary_flags": flags,
    }


def first_valid_instant_for_nonexistent(clock_dt: datetime, city: str = "Seoul"):
    """존재하지 않는 시각의 경우, 그날 시계에 처음 나타나는 시각을 안내용으로 계산."""
    for minutes in range(1, 180):
        d = clock_dt + timedelta(minutes=minutes)
        res = resolve_clock_to_utc(d, city)
        if res["candidates"]:
            c = res["candidates"][0]
            return {"clock": d, "utc": c["utc"], "offset_label": c["offset_label"]}
    return None


def eot_minutes(u: datetime) -> float:
    """균시차(분) — NOAA/Spencer 근사식. ±약 30초 오차."""
    day = u.timetuple().tm_yday
    year_days = 366 if (u.year % 4 == 0 and (u.year % 100 != 0 or u.year % 400 == 0)) else 365
    hour = u.hour + u.minute / 60.0 + u.second / 3600.0
    gamma = 2.0 * math.pi / year_days * (day - 1 + (hour - 12.0) / 24.0)
    eot = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2 * gamma)
        - 0.040849 * math.sin(2 * gamma)
    )
    return round(eot, 2)


def solar_times_for_candidate(u: datetime, city: str, offset_sec: int) -> dict:
    """후보 UTC 순간에 대한 표준시·지방평균시(LMT)·진태양시(경도+EoT) 계산."""
    lon = CITIES[city]["lon"]
    meridian = standard_meridian_for_offset(offset_sec, city)
    is_dst = is_dst_offset(offset_sec, city)
    standard_offset = offset_sec - (3600 if is_dst else 0)
    standard_clock = u + timedelta(seconds=standard_offset)
    lmt = u + timedelta(seconds=int(round(lon * 240)))
    eot = eot_minutes(u)
    apparent = lmt + timedelta(seconds=eot * 60)
    if meridian is None:
        lon_corr = 0.0
        lon_corr_basis = "LMT 시대(1908-04-01 이전): 시계 자체가 도시 지방평균시"
    else:
        lon_corr = round((lon - meridian) * 4.0, 2)
        lon_corr_basis = f"표준자오선 {meridian}° 대비 (도시 경도 {lon}°) × 4분/도"
    return {
        "standard_clock_after_dst": standard_clock,
        "lmt": lmt,
        "apparent_solar": apparent,
        "eot_minutes": eot,
        "longitude_correction_minutes": lon_corr,
        "longitude_correction_basis": lon_corr_basis,
        "standard_meridian_deg": meridian,
        "standard_offset_seconds": standard_offset,
        "is_dst": is_dst,
    }


# ---------------------------------------------------------------------------
# v0.2-core-r2: 해외 출생지 직접 입력(명시 오프셋·DST·경위도·선택적 IANA timezone)
# ---------------------------------------------------------------------------
def timezone_status(tzname: str) -> str:
    """IANA timezone 사용 가능 여부: "ok" | "unknown" | "unavailable".

    표준 라이브러리 `zoneinfo`는 있으나 시스템 tzdata·tzdata 패키지가 없는 환경을
    "unavailable"로 구분해, 명시 오프셋(utc_offset_minutes·dst_minutes) fallback을 허용한다.
    """
    try:
        import zoneinfo
    except Exception:
        return "unavailable"
    dirs = [p for p in getattr(zoneinfo, "TZPATH", ()) if p and os.path.isdir(p)]
    has_tzdata = False
    try:
        import importlib.util
        has_tzdata = importlib.util.find_spec("tzdata") is not None
    except Exception:
        has_tzdata = False
    if not dirs and not has_tzdata:
        return "unavailable"
    try:
        zoneinfo.ZoneInfo(tzname)
        return "ok"
    except Exception:
        # 데이터 자체가 없는 환경이면 UTC 조회도 실패한다 → unavailable
        try:
            zoneinfo.ZoneInfo("UTC")
            return "unknown"
        except Exception:
            return "unavailable"


def _tz_local_candidates(clock_dt: datetime, tzname: str) -> list:
    """zoneinfo로 현지 벽시계 clock_dt의 UTC 후보를 계산한다.

    - 후보 0개: 존재하지 않는 시각(서머타임 시작 점프)
    - 후보 2개: 두 번 존재한 시각(서머타임 종료 되돌림), 더 이른 UTC가 rank 1
    """
    from zoneinfo import ZoneInfo
    zi = ZoneInfo(tzname)
    aware0 = clock_dt.replace(tzinfo=zi, fold=0)
    aware1 = clock_dt.replace(tzinfo=zi, fold=1)
    u0 = aware0.astimezone(_UTC).replace(tzinfo=None)
    u1 = aware1.astimezone(_UTC).replace(tzinfo=None)
    back0 = u0.replace(tzinfo=_UTC).astimezone(zi).replace(tzinfo=None)
    back1 = u1.replace(tzinfo=_UTC).astimezone(zi).replace(tzinfo=None)
    out, seen = [], set()
    for aware, u, back in ((aware0, u0, back0), (aware1, u1, back1)):
        if back != clock_dt or u in seen:
            continue
        seen.add(u)
        total_sec = int(aware.utcoffset().total_seconds())
        dst_sec = int(aware.dst().total_seconds())
        out.append({"utc": u, "offset_seconds": total_sec, "dst_offset_seconds": dst_sec,
                    "standard_offset_seconds": total_sec - dst_sec})
    out.sort(key=lambda c: c["utc"])
    return out


def resolve_clock_to_utc_custom(clock_dt: datetime, custom: dict) -> dict:
    """해외 직접 입력(명시 오프셋·DST·선택적 timezone)으로 현지 벽시계 → UTC 후보.

    우선순위
    1) utc_offset_minutes 가 있으면 명시값(+dst_minutes)으로 계산. timezone이 함께 있으면 검산만 기록.
    2) utc_offset_minutes 가 없고 timezone 만 있으면 zoneinfo가 표준·DST 오프셋을 결정.
    3) zoneinfo/tzdata를 쓸 수 없으면 1)의 명시 오프셋으로 fallback(검증 단계에서 명시값 없는 경우는 차단).
    """
    flags = []
    tz = custom.get("timezone")
    tz_status = custom.get("timezone_zoneinfo")
    explicit_std = custom.get("utc_offset_minutes")
    explicit_dst = custom.get("dst_minutes")
    cross_check = None
    fallback_note = None

    if explicit_std is not None:
        std_sec = explicit_std * 60
        dst_sec = (explicit_dst or 0) * 60
        total_sec = std_sec + dst_sec
        u = clock_dt - timedelta(seconds=total_sec)
        cands = [{
            "utc": u, "offset_seconds": total_sec, "offset_label": _fmt_offset(total_sec),
            "is_dst": dst_sec > 0, "dst_offset_seconds": dst_sec, "standard_offset_seconds": std_sec,
            "source": "명시 입력(utc_offset_minutes·dst_minutes)",
        }]
        if tz and tz_status == "ok":
            try:
                from zoneinfo import ZoneInfo
                zi = ZoneInfo(tz)
                aware = u.replace(tzinfo=_UTC).astimezone(zi)
                tz_total = int(aware.utcoffset().total_seconds())
                tz_dst = int(aware.dst().total_seconds())
                match = tz_total == total_sec
                cross_check = {
                    "timezone": tz, "checked_at_utc": u.strftime("%Y-%m-%d %H:%M:%S"),
                    "timezone_total_offset_minutes": tz_total // 60, "timezone_dst_minutes": tz_dst // 60,
                    "input_total_offset_minutes": total_sec // 60, "input_dst_minutes": dst_sec // 60,
                    "match": match, "note": "명시 입력 우선, timezone은 검산 기록만(계산값 자동 변경 없음)",
                }
                if not match:
                    flags.append({
                        "code": "TIMEZONE_OFFSET_MISMATCH", "level": "경계 주의",
                        "message": f"명시 오프셋 합계 UTC{_fmt_offset(total_sec)}와 timezone({tz})의 적용 오프셋 "
                                   f"UTC{_fmt_offset(tz_total)}(DST {tz_dst // 60}분)이 다릅니다 — 명시 입력으로 계산했고 "
                                   "자동 변경하지 않았습니다. 원 기록 확인 필요.",
                    })
            except Exception as e:
                fallback_note = f"timezone 교차확인 불가({type(e).__name__}) — 명시 오프셋 사용"
        elif tz and tz_status == "unavailable":
            fallback_note = "zoneinfo/tzdata 미사용 환경 — timezone은 기록만 하고 명시 오프셋(utc_offset_minutes·dst_minutes)으로 계산"
        return {"candidates": cands, "nonexistent": False, "ambiguous": False, "boundary_flags": flags,
                "source": "explicit_offset", "timezone_cross_check": cross_check, "fallback_note": fallback_note}

    # utc_offset_minutes 없이 timezone만 있는 경우 (검증 단계에서 zoneinfo 사용 가능 확인됨)
    locals_ = _tz_local_candidates(clock_dt, tz)
    if not locals_:
        return {"candidates": [], "nonexistent": True, "ambiguous": False, "boundary_flags": flags,
                "source": f"zoneinfo:{tz}", "timezone_cross_check": None, "fallback_note": None}
    cands = []
    for loc in locals_:
        total_sec = loc["offset_seconds"]
        dst_sec = loc["dst_offset_seconds"]
        std_sec = loc["standard_offset_seconds"]
        cands.append({
            "utc": loc["utc"], "offset_seconds": total_sec, "offset_label": _fmt_offset(total_sec),
            "is_dst": dst_sec > 0, "dst_offset_seconds": dst_sec, "standard_offset_seconds": std_sec,
            "source": f"zoneinfo:{tz}",
        })
    if explicit_dst is not None:
        tz_dst_sec = cands[0]["dst_offset_seconds"]
        match = explicit_dst * 60 == tz_dst_sec
        cross_check = {
            "timezone": tz, "checked_at_utc": cands[0]["utc"].strftime("%Y-%m-%d %H:%M:%S"),
            "timezone_dst_minutes": tz_dst_sec // 60, "input_dst_minutes": explicit_dst,
            "timezone_total_offset_minutes": cands[0]["offset_seconds"] // 60, "match": match,
            "note": "utc_offset_minutes 없이 timezone만 지정 → zoneinfo가 표준·DST 오프셋 결정, dst_minutes는 검산 기록만",
        }
        if not match:
            flags.append({
                "code": "DST_MINUTES_TZ_MISMATCH", "level": "경계 주의",
                "message": f"dst_minutes({explicit_dst}분)가 timezone({tz})의 DST 오프셋({tz_dst_sec // 60}분)과 다릅니다 — "
                           "zoneinfo 값을 사용했고 자동 합산하지 않았습니다. 원 기록 확인 필요.",
            })
    return {"candidates": cands, "nonexistent": False, "ambiguous": len(cands) >= 2, "boundary_flags": flags,
            "source": f"zoneinfo:{tz}", "timezone_cross_check": cross_check, "fallback_note": None}


def first_valid_instant_for_nonexistent_custom(clock_dt: datetime, custom: dict):
    """해외 직접 입력에서 존재하지 않는 시각일 때, 그날 현지 시계에 처음 나타나는 시각을 안내용으로 계산."""
    for minutes in range(1, 1441):
        d = clock_dt + timedelta(minutes=minutes)
        res = resolve_clock_to_utc_custom(d, custom)
        if res["candidates"]:
            c = res["candidates"][0]
            return {"clock": d, "utc": c["utc"], "offset_label": c["offset_label"]}
    return None


def offset_at_utc_custom(u: datetime, custom: dict) -> int:
    """해외 직접 입력에서 UTC 절대순간 u의 현지 오프셋(초) — 절기일·조회월의 현지 날짜 판정용."""
    tz = custom.get("timezone")
    if custom.get("utc_offset_minutes") is None and tz and custom.get("timezone_zoneinfo") == "ok":
        try:
            from zoneinfo import ZoneInfo
            zi = ZoneInfo(tz)
            aware = u.replace(tzinfo=_UTC).astimezone(zi)
            return int(aware.utcoffset().total_seconds())
        except Exception:
            pass
    std = custom.get("utc_offset_minutes")
    if std is None:
        return 0
    return (std + (custom.get("dst_minutes") or 0)) * 60


def solar_times_for_candidate_custom(u: datetime, custom: dict, offset_sec: int, dst_sec: int) -> dict:
    """해외 직접 입력 후보 UTC 순간에 대한 표준시·LMT·진태양시(경도+EoT) 계산.

    표준자오선 = 표준 오프셋 ÷ 4 (15°/시간). 경도 보정 = (입력 경도 − 표준자오선) × 4분/도.
    """
    lon = float(custom["longitude_deg"])
    standard_offset = offset_sec - dst_sec
    standard_clock = u + timedelta(seconds=standard_offset)
    lmt = u + timedelta(seconds=int(round(lon * 240)))
    eot = eot_minutes(u)
    apparent = lmt + timedelta(seconds=eot * 60)
    meridian = standard_offset / 240.0
    lon_corr = round((lon - meridian) * 4.0, 2)
    lon_corr_basis = (f"표준자오선 {meridian:g}° 대비 (입력 경도 {lon}°) × 4분/도 — 해외 직접 입력"
                      f"(표준 오프셋 UTC{_fmt_offset(standard_offset)})")
    return {
        "standard_clock_after_dst": standard_clock,
        "lmt": lmt,
        "apparent_solar": apparent,
        "eot_minutes": eot,
        "longitude_correction_minutes": lon_corr,
        "longitude_correction_basis": lon_corr_basis,
        "standard_meridian_deg": meridian,
        "standard_offset_seconds": standard_offset,
        "is_dst": dst_sec > 0,
    }


# ---------------------------------------------------------------------------
# 24절기
# ---------------------------------------------------------------------------
TERM_META = terms_data.TERM_META
TERM_YEAR_MIN = terms_data.TERM_YEAR_MIN
TERM_YEAR_MAX = terms_data.TERM_YEAR_MAX
TERM_NAME = {m["no"]: m["name"] for m in TERM_META}
TERM_BRANCH = {m["no"]: m["branch"] for m in TERM_META}  # 節만 값, 中氣는 ""
_TERMS = []       # (utc_dt, year, no, name, branch)
_JIE = []         # 節(월주 경계)만
for _y in range(TERM_YEAR_MIN, TERM_YEAR_MAX + 1):
    for _n, _s in terms_data.TERM_UTC[_y].items():
        _dt = datetime.strptime(f"{_y:04d}{_s}", "%Y%m%d%H%M")
        _name = TERM_NAME[_n]
        _br = TERM_BRANCH[_n]
        _TERMS.append((_dt, _y, _n, _name, _br))
        if _br:
            _JIE.append((_dt, _y, _n, _name, _br))
_TERMS.sort()
_JIE.sort()
_TERM_UTCS = [x[0] for x in _TERMS]
_JIE_UTCS = [x[0] for x in _JIE]

TERM_SUPPORTED_MIN = _JIE[0][0]   # 1900-01-05 18:03 UTC (소한)
TERM_SUPPORTED_MAX = datetime(2100, 12, 31, 23, 59, 59)


def term_at(year: int, term_no: int) -> datetime:
    s = terms_data.TERM_UTC[year][term_no]
    return datetime.strptime(f"{year:04d}{s}", "%Y%m%d%H%M")


# ---------------------------------------------------------------------------
# v0.5.5.8-core(P0 · F-01) — 절기·월운 시각을 한국 표준시(KST)로 바꾸는 단일 헬퍼.
#   내장 절기표(TERM_UTC)는 UTC(절대순간)다. 화면에 보여 주는 문장·표는 반드시
#   아래 헬퍼를 거쳐 KST(UTC+9)로 바꿔 쓴다. 영수증의 *_utc 필드는 감사 추적용으로 그대로 둔다.
KST_OFFSET = timedelta(hours=9)


def term_kst(year: int, term_no: int) -> datetime:
    """절기 시각 — 한국 표준시(KST) naive datetime(표시 전용)."""
    return term_at(year, term_no) + KST_OFFSET


def jie_window_kst(w: dict):
    """절기 월 구간(jieqi_month_window)의 시작·종료 — KST naive datetime 튜플(표시 전용)."""
    return w["start_utc"] + KST_OFFSET, w["end_utc"] + KST_OFFSET


def utc_str_to_kst(s):
    """'YYYY-MM-DD HH:MM[:SS]' UTC 문자열 → KST naive datetime(표시 전용, 파싱 실패 시 None)."""
    if isinstance(s, datetime):
        return s + KST_OFFSET
    t = str(s or "").strip()
    if len(t) < 16:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(t[:19] if len(t) >= 19 else t[:16], fmt) + KST_OFFSET
        except ValueError:
            continue
    return None


def utc_str_to_kst_label(s, fmt="%Y-%m-%d %H:%M"):
    """UTC 시각 문자열 → KST 표시 문자열(파싱 실패 시 빈 문자열)."""
    d = utc_str_to_kst(s)
    return d.strftime(fmt) if d else ""


def prev_next_terms(u: datetime):
    """u를 기준으로 직전 절기(24절기, 中氣 포함)와 다음 절기."""
    i = bisect.bisect_right(_TERM_UTCS, u)
    prev_t = _TERMS[i - 1] if i > 0 else None
    next_t = _TERMS[i] if i < len(_TERMS) else None
    return prev_t, next_t


def prev_next_jie(u: datetime):
    """u를 기준으로 직전 12절(월주 경계)과 다음 12절."""
    i = bisect.bisect_right(_JIE_UTCS, u)
    prev_t = _JIE[i - 1] if i > 0 else None
    next_t = _JIE[i] if i < len(_JIE) else None
    return prev_t, next_t


def month_term_info(u: datetime) -> dict:
    """u가 속한 절기 월(월지) 정보."""
    prev_t, next_t = prev_next_jie(u)
    if prev_t is None:
        # 1900-01-05 18:03 UTC 이전: 1899 대설(子월) 취급
        return {
            "branch": "子", "jie_name": "대설(1899)", "start_utc": None,
            "next_jie_name": next_t[3] if next_t else None,
            "next_start_utc": next_t[0] if next_t else None,
            "approx": True,
        }
    return {
        "branch": prev_t[4], "jie_name": prev_t[3], "start_utc": prev_t[0],
        "next_jie_name": next_t[3] if next_t else None,
        "next_start_utc": next_t[0] if next_t else None,
        "approx": False,
    }


def solar_year_of(u: datetime) -> int:
    """입춘 기준 사주 연도(서기)."""
    y = u.year
    if y < TERM_YEAR_MIN or y > TERM_YEAR_MAX:
        # 표 범위 밖: 2월 4일 근사(문서화된 한계)
        lichun = datetime(y, 2, 4, 0, 0)
    else:
        lichun = term_at(y, 3)  # 입춘
    return y if u >= lichun else y - 1


def year_pillar_info(u: datetime) -> dict:
    sy = solar_year_of(u)
    idx = (sy - 1984) % 60
    from .constants import STEMS, BRANCHES
    return {"solar_year": sy, "ganzhi": STEMS[idx % 10] + BRANCHES[idx % 12], "index": idx}


def month_pillar_info(u: datetime) -> dict:
    """u 시점의 월주(절기 기준)."""
    yp = year_pillar_info(u)
    mt = month_term_info(u)
    from .constants import STEMS, BRANCHES, BRANCH_ORDER_MONTH
    y_stem = yp["ganzhi"][0]
    ysi = STEMS.index(y_stem)
    offset = BRANCH_ORDER_MONTH.index(mt["branch"])  # 寅=0 ... 丑=11
    m_stem = STEMS[(ysi * 2 + 2 + offset) % 10]
    return {
        "ganzhi": m_stem + mt["branch"], "stem": m_stem, "branch": mt["branch"],
        "jie_name": mt["jie_name"], "jie_start_utc": mt["start_utc"], "approx": mt["approx"],
    }


def seun_ganzhi(year: int) -> str:
    idx = (year - 1984) % 60
    from .constants import STEMS, BRANCHES
    return STEMS[idx % 10] + BRANCHES[idx % 12]


def wolun_ganzhi(seun_stem: str, month_branch: str) -> str:
    from .constants import STEMS, BRANCH_ORDER_MONTH
    ysi = STEMS.index(seun_stem)
    offset = BRANCH_ORDER_MONTH.index(month_branch)
    return STEMS[(ysi * 2 + 2 + offset) % 10] + month_branch


def jieqi_month_window(year: int, month: int) -> dict:
    """양력 연·월(Y-M)에 節이 시작하는 절기 월(월운) 구간.

    관례: 1월=丑월(소한~입춘), 2월=寅월(입춘~경칩), ... 12월=子월(대설~소한).
    """
    term_no = 2 * month - 1  # 1,3,5,...,23 (모두 節)
    start = term_at(year, term_no)
    if month == 12:
        end = term_at(year + 1, 1) if year + 1 <= TERM_YEAR_MAX else datetime(year + 1, 1, 5, 18, 0)
        end_approx = year + 1 > TERM_YEAR_MAX
    else:
        end = term_at(year, 2 * (month + 1) - 1)
        end_approx = False
    branch = TERM_BRANCH[term_no]
    return {
        "year": year, "month": month, "term_no": term_no, "jieqi_name": TERM_NAME[term_no],
        "branch": branch, "start_utc": start, "end_utc": end, "end_approx": end_approx,
    }


def find_ganzhi_starting_with(stem: str, branch: str) -> str:
    from .constants import STEMS, BRANCHES
    si, bi = STEMS.index(stem), BRANCHES.index(branch)
    for i in range(60):
        if i % 10 == si and i % 12 == bi:
            return stem + branch
    return stem + branch


# ---------------------------------------------------------------------------
# 음양력 변환 (순수 파이썬, KOREAN_LUNAR_DATA vendored)
# ---------------------------------------------------------------------------
_BASE = data_lunar.KOREAN_LUNAR_BASE_YEAR
_DATA = data_lunar.KOREAN_LUNAR_DATA
_SOLAR_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
SOLAR_LUNAR_DAY_DIFF = 43

_LUNAR_CUM = {}
_SOLAR_CUM = {}


def _ldata(year: int) -> int:
    return _DATA[year - _BASE]


def _leap_month(year: int) -> int:
    return (_ldata(year) >> 12) & 0x0F


def lunar_year_days(year: int) -> int:
    return (_ldata(year) >> 17) & 0x01FF


def lunar_month_days(year: int, month: int, is_leap: bool = False) -> int:
    d = _ldata(year)
    if is_leap and ((d >> 12) & 0x0F) == month:
        return 30 if ((d >> 16) & 0x01) else 29
    return 30 if ((d >> (12 - month)) & 0x01) else 29


def is_solar_leap_year(year: int) -> bool:
    return bool((_ldata(year) >> 30) & 0x01)


def _init_cumulative():
    lsum = 0
    ssum = 0
    for y in range(_BASE, 2051):
        _LUNAR_CUM[y - 1] = lsum  # days before year y (sum from base through y-1)
        _SOLAR_CUM[y - 1] = ssum
        lsum += lunar_year_days(y)
        ssum += 366 if is_solar_leap_year(y) else 365
    _LUNAR_CUM[2050] = lsum
    _SOLAR_CUM[2050] = ssum


_init_cumulative()


def _solar_month_days(year: int, month: int) -> int:
    if month == 2 and is_solar_leap_year(year):
        return 29
    return _SOLAR_DAYS[month - 1]


def _lunar_days_before_base_year(year: int) -> int:
    """sum of lunar year days from BASE to year inclusive (library semantics)."""
    if year < _BASE:
        return 0
    if year in _LUNAR_CUM:
        return _LUNAR_CUM[year]
    raise ValueError("lunar data out of range")


def _solar_days_before_base_year(year: int) -> int:
    if year < _BASE:
        return 0
    if year in _SOLAR_CUM:
        return _SOLAR_CUM[year]
    raise ValueError("solar data out of range")


def _lunar_days_before_base_month(year: int, month: int, is_leap: bool) -> int:
    days = 0
    if year >= _BASE and month > 0:
        for bm in range(1, month + 1):
            days += lunar_month_days(year, bm, False)
        if is_leap:
            lm = _leap_month(year)
            if 0 < lm < month + 1:
                days += lunar_month_days(year, lm, True)
    return days


def _lunar_abs_days(year: int, month: int, day: int, is_leap: bool) -> int:
    days = _lunar_days_before_base_year(year - 1) + _lunar_days_before_base_month(year, month - 1, True) + day
    if is_leap and _leap_month(year) == month:
        days += lunar_month_days(year, month, False)
    return days


def _solar_days_before_base_month(year: int, month: int) -> int:
    days = 0
    for bm in range(1, month + 1):
        days += _solar_month_days(year, bm)
    return days


def _solar_abs_days(year: int, month: int, day: int) -> int:
    return (_solar_days_before_base_year(year - 1)
            + _solar_days_before_base_month(year, month - 1) + day - SOLAR_LUNAR_DAY_DIFF)


def lunar_to_solar(year: int, month: int, day: int, is_leap: bool = False) -> date:
    """음력 → 양력. 범위: 1000~2050 (검증 범위 1900~2050)."""
    abs_days = _lunar_abs_days(year, month, day, is_leap)
    solar_year = year if abs_days < _solar_abs_days(year + 1, 1, 1) else year + 1
    for m in range(12, 0, -1):
        abs_m = _solar_abs_days(solar_year, m, 1)
        if abs_days >= abs_m:
            return date(solar_year, m, abs_days - abs_m + 1)
    raise ValueError("lunar_to_solar failed")


def solar_to_lunar(year: int, month: int, day: int) -> dict:
    """양력 → 음력. 반환: {year, month, day, is_leap_month}."""
    abs_days = _solar_abs_days(year, month, day)
    lunar_year = year if abs_days >= _lunar_abs_days(year, 1, 1, False) else year - 1
    for m in range(12, 0, -1):
        abs_m = _lunar_abs_days(lunar_year, m, 1, False)
        if abs_days >= abs_m:
            leap = False
            if _leap_month(lunar_year) == m:
                leap = abs_days >= _lunar_abs_days(lunar_year, m, 1, True)
            day_l = abs_days - _lunar_abs_days(lunar_year, m, 1, leap) + 1
            return {"year": lunar_year, "month": m, "day": day_l, "is_leap_month": leap}
    raise ValueError("solar_to_lunar failed")


def validate_lunar_date(year: int, month: int, day: int, is_leap: bool) -> bool:
    if not (1000 <= year <= 2050 and 1 <= month <= 12):
        return False
    if is_leap and _leap_month(year) != month:
        return False
    return 1 <= day <= lunar_month_days(year, month, is_leap)


# 문서에 적힌 T 테스트용 기대 절입 시각표(참고 대조용; 한국만세 값 기준)
REFERENCE_TERM_TABLE = [
    ("1951-05-06", "입하", "18:09 (DST, UTC+10)", "1951-05-06 08:09"),
    ("1955-05-06", "입하", "16:48 (DST, UTC+9:30) / CSV 16:47", "1955-05-06 07:18 / CSV 07:17"),
    ("1956-09-30", "서머타임 종료 전환", "00:00 KDT → 09-29 23:00 KST", "1956-09-29 14:30"),
    ("1958-05-06", "입하", "10:19 (DST, UTC+9:30)", "1958-05-06 00:49"),
    ("1959-08-08", "입추", "16:34 (DST, UTC+9:30)", "1959-08-08 07:04"),
    ("1960-05-05", "입하", "21:53 (DST, UTC+9:30)", "1960-05-05 12:23"),
    ("1961-08-08", "입추", "03:18 (UTC+8:30)", "1961-08-07 18:48"),
    ("1987-05-10", "서머타임 시작 전환", "02:00 KST → 03:00 KDT", "1987-05-09 17:00"),
    ("1988-02-04", "입춘", "23:43 (+9:00) / CSV 23:42", "1988-02-04 14:43 / CSV 14:42"),
    ("1988-05-08", "서머타임 시작 전환", "02:00 KST → 03:00 KDT", "1988-05-07 17:00"),
    ("1988-10-09", "서머타임 종료 전환", "03:00 KDT → 02:00 KST", "1988-10-08 18:00"),
    ("1989-08-07", "입추", "22:04 (+9:00) / CSV 22:03", "1989-08-07 13:04 / CSV 13:03"),
]
