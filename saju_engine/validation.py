# -*- coding: utf-8 -*-
"""엄격 입력 검증 — 명리 계산에 필요한 필드만 허용하고 사연·메모 등 비명리 필드는 거부한다."""
import re
from datetime import date, datetime

from . import calendar_kr as ck

ALLOWED_FIELDS = (
    "birth_date", "birth_time", "gender", "location", "target_range", "calendar", "is_leap_month", "options",
    # v0.2-core-r2: 해외 출생지 직접 입력(한국 location과 배타)
    "utc_offset_minutes", "dst_minutes", "longitude_deg", "latitude_deg", "timezone",
)
ALLOWED_OPTIONS = ("day_boundary", "true_solar_time", "equation_of_time", "daeun_decades")
CUSTOM_LOCATION_FIELDS = ("utc_offset_minutes", "dst_minutes", "longitude_deg", "latitude_deg", "timezone")
DEFAULT_DAEUN_DECADES = 10  # v0.2-core-r2: 8대운(약 80세) → 10대운(약 100세)
CALENDARS = ("solar", "lunar")
SOLAR_MIN = date(1900, 1, 7)
SOLAR_MAX = date(2100, 12, 6)
LUNAR_MIN = (1900, 1, 1)
LUNAR_MAX = (2050, 11, 18)
MAX_TARGET_MONTHS = 240  # 20년

# 흔히 섞여 들어오는 비명리 필드(거부 사유를 더 분명히 안내하기 위한 목록; 이 목록 외의 모든 미허용 필드도 거부)
NON_MYEONGRI_FIELDS = {
    "story", "사연", "memo", "메모", "note", "notes", "question", "질문", "job", "직업",
    "relationship", "관계", "symptoms", "증상", "history", "과거사", "emotion", "감정",
    "user_memory", "memory", "profile", "text", "message", "comment", "free_text",
}


class InputValidationError(Exception):
    def __init__(self, code: str, message: str, field=None, details=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.field = field
        self.details = details or {}

    def to_dict(self):
        return {"ok": False, "error": {"code": self.code, "field": self.field, "message": self.message, "details": self.details}}


_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_COMPACT_DATE_RE = re.compile(r"^(\d{8})$")
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def _parse_date_string(s: str, field: str):
    s = s.strip()
    m = _DATE_RE.match(s)
    if not m:
        m2 = _COMPACT_DATE_RE.match(s)
        if not m2:
            raise InputValidationError("INVALID_BIRTH_DATE", "birth_date는 'YYYY-MM-DD' 형식이어야 합니다.", field)
        y, mo, d = int(s[:4]), int(s[4:6]), int(s[6:8])
    else:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    try:
        date(y, mo, d)
    except ValueError:
        raise InputValidationError("INVALID_BIRTH_DATE", f"존재하지 않는 날짜입니다: {y:04d}-{mo:02d}-{d:02d}", field)
    return date(y, mo, d)


def _parse_birth_date(data: dict):
    bd = data.get("birth_date")
    if bd is None:
        raise InputValidationError("MISSING_FIELD", "birth_date는 필수입니다.", "birth_date")
    calendar = "solar"
    is_leap = False
    if isinstance(bd, dict):
        allowed_inner = {"year", "month", "day", "date", "calendar", "is_leap_month", "leap_month"}
        unknown_inner = sorted(set(bd) - allowed_inner)
        if unknown_inner:
            raise InputValidationError("UNKNOWN_FIELD_REJECTED", f"birth_date 객체에 허용되지 않은 필드가 있습니다: {unknown_inner}", "birth_date", {"unknown_fields": unknown_inner})
        if "date" in bd:
            d = _parse_date_string(str(bd["date"]), "birth_date")
        else:
            try:
                d = date(int(bd["year"]), int(bd["month"]), int(bd["day"]))
            except Exception:
                raise InputValidationError("INVALID_BIRTH_DATE", "birth_date 객체에는 date 또는 year/month/day가 필요합니다.", "birth_date")
        calendar = bd.get("calendar", "solar")
        is_leap = bool(bd.get("is_leap_month", bd.get("leap_month", False)))
    elif isinstance(bd, str):
        s = bd.strip()
        low = s.lower()
        if low.startswith("lunar-leap:"):
            calendar, s = "lunar", s[len("lunar-leap:"):].strip()
            is_leap = True
        elif low.startswith("lunar:"):
            calendar, s = "lunar", s[len("lunar:"):].strip()
        elif low.startswith("solar:"):
            calendar, s = "solar", s[len("solar:"):].strip()
        d = _parse_date_string(s, "birth_date")
    else:
        raise InputValidationError("INVALID_BIRTH_DATE", "birth_date는 문자열 또는 달력 정보 객체여야 합니다.", "birth_date")

    # 최상위 calendar / is_leap_month 가 있으면 우선한다(달력 표기 보조 필드).
    if "calendar" in data and data["calendar"] is not None:
        calendar = str(data["calendar"]).strip().lower()
    if "is_leap_month" in data and data["is_leap_month"] is not None:
        is_leap = bool(data["is_leap_month"])
    if calendar not in CALENDARS:
        raise InputValidationError("INVALID_CALENDAR", "calendar는 'solar' 또는 'lunar'만 허용합니다.", "calendar")
    if is_leap and calendar != "lunar":
        raise InputValidationError("INVALID_LEAP_MONTH", "is_leap_month는 음력(calendar='lunar')에서만 쓸 수 있습니다.", "is_leap_month")

    if calendar == "lunar":
        if not ck.validate_lunar_date(d.year, d.month, d.day, is_leap):
            raise InputValidationError(
                "INVALID_LUNAR_DATE",
                f"존재하지 않는 음력 날짜입니다: {d.year}-{d.month:02d}-{d.day:02d}" + (" (윤달)" if is_leap else ""),
                "birth_date",
                {"supported_lunar_range": "1000~2050 (엔진 검증 범위 1900~2050)"},
            )
        if not (LUNAR_MIN <= (d.year, d.month, d.day) <= LUNAR_MAX):
            raise InputValidationError("OUT_OF_RANGE", "음력 변환은 1900-01-01 ~ 2050-11-18 범위만 지원합니다.", "birth_date")
        solar = ck.lunar_to_solar(d.year, d.month, d.day, is_leap)
        if not (SOLAR_MIN <= solar <= SOLAR_MAX):
            raise InputValidationError("OUT_OF_RANGE", "변환된 양력 날짜가 절기 데이터 지원 범위(1900-01-06 ~ 2100-12-31) 밖입니다.", "birth_date")
        return {"calendar": "lunar", "input_date": d, "is_leap_month": is_leap, "solar_date": solar}
    else:
        if not (SOLAR_MIN <= d <= SOLAR_MAX):
            raise InputValidationError(
                "OUT_OF_RANGE",
                "양력 birth_date는 1900-01-07 ~ 2100-12-06 범위만 지원합니다(앞뒤 절기 데이터 범위: 1900-01-05 소한 ~ 2100-12-07 대설).",
                "birth_date", {"min": str(SOLAR_MIN), "max": str(SOLAR_MAX)},
            )
        lunar = ck.solar_to_lunar(d.year, d.month, d.day) if d.year <= 2050 else None
        return {"calendar": "solar", "input_date": d, "is_leap_month": False, "solar_date": d, "lunar_converted": lunar}


def _parse_birth_time(data: dict):
    bt = data.get("birth_time")
    if bt is None:
        raise InputValidationError("MISSING_FIELD", "birth_time은 필수입니다('HH:MM' 또는 'unknown').", "birth_time")
    if not isinstance(bt, str):
        raise InputValidationError("INVALID_BIRTH_TIME", "birth_time은 'HH:MM' 문자열 또는 'unknown'이어야 합니다.", "birth_time")
    s = bt.strip()
    if s.lower() == "unknown":
        return {"time_known": False, "time_str": "unknown", "hour": None, "minute": None}
    m = _TIME_RE.match(s)
    if not m:
        raise InputValidationError("INVALID_BIRTH_TIME", "birth_time은 24시간제 'HH:MM'(00:00~23:59) 또는 'unknown'이어야 합니다.", "birth_time")
    return {"time_known": True, "time_str": f"{m.group(1)}:{m.group(2)}", "hour": int(m.group(1)), "minute": int(m.group(2))}


def _parse_gender(data: dict):
    g = data.get("gender")
    if not isinstance(g, str):
        raise InputValidationError("INVALID_GENDER", "gender는 'M' 또는 'F'여야 합니다.", "gender")
    gu = g.strip().upper()
    if gu not in ("M", "F"):
        raise InputValidationError("INVALID_GENDER", "gender는 'M' 또는 'F'여야 합니다.", "gender")
    return gu


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v not in (float("inf"), float("-inf"))


def _parse_location(data: dict):
    """한국 도시(location) 또는 해외 직접 입력(utc_offset_minutes·dst_minutes·longitude_deg·latitude_deg·timezone).

    반환: (city, custom). 둘 중 하나만 값이 있다.
    """
    provided_custom = [k for k in CUSTOM_LOCATION_FIELDS if k in data and data[k] is not None]
    loc = data.get("location")
    if not provided_custom:
        city = ck.normalize_city("Seoul" if loc is None else loc)
        if city is None:
            raise InputValidationError(
                "UNSUPPORTED_LOCATION",
                "location은 지원 도시 목록(17개 시·도 + 주요 시·군)에 있는 이름만 허용합니다. 목록에 없는 출생지는 location 대신 "
                "경도 직접 입력(longitude_deg·utc_offset_minutes=540·dst_minutes=0) 또는 해외 출생지 입력(timezone·latitude_deg)을 쓰세요.",
                "location", {"supported": list(ck.CITIES.keys()), "overseas_fields": list(CUSTOM_LOCATION_FIELDS)},
            )
        return city, None

    if loc is not None:
        raise InputValidationError(
            "CONFLICTING_LOCATION_INPUT",
            "해외 직접 입력 필드(utc_offset_minutes·dst_minutes·longitude_deg·latitude_deg·timezone)와 location은 함께 쓸 수 없습니다.",
            "location", {"conflicting_fields": provided_custom},
        )

    custom = {"mode": "overseas_custom", "longitude_deg": None, "latitude_deg": None,
              "utc_offset_minutes": None, "dst_minutes": None, "timezone": None, "timezone_zoneinfo": None}

    if data.get("utc_offset_minutes") is not None:
        v = data["utc_offset_minutes"]
        if not isinstance(v, int) or isinstance(v, bool) or not (-720 <= v <= 840):
            raise InputValidationError(
                "INVALID_UTC_OFFSET",
                "utc_offset_minutes는 -720~840 사이 정수(분)여야 합니다(예: PST -480, HST -600, EDT 표준 -300, KST 540). "
                "서머타임은 dst_minutes로 따로 지정합니다.", "utc_offset_minutes",
            )
        custom["utc_offset_minutes"] = v

    if data.get("dst_minutes") is not None:
        v = data["dst_minutes"]
        if not isinstance(v, int) or isinstance(v, bool) or not (0 <= v <= 120):
            raise InputValidationError("INVALID_DST_MINUTES", "dst_minutes는 0~120 사이 정수(분)여야 합니다.", "dst_minutes")
        custom["dst_minutes"] = v

    if data.get("longitude_deg") is None:
        raise InputValidationError(
            "MISSING_FIELD",
            "해외 출생 직접 입력에는 longitude_deg(경도, -180~180)가 필요합니다 — 진태양시 경도 보정에 쓰입니다.",
            "longitude_deg",
        )
    v = data["longitude_deg"]
    if not _is_number(v) or not (-180.0 <= float(v) <= 180.0):
        raise InputValidationError("INVALID_LONGITUDE", "longitude_deg는 -180~180 사이 숫자(도)여야 합니다. 동경 +, 서경 -.", "longitude_deg")
    custom["longitude_deg"] = float(v)

    if data.get("latitude_deg") is not None:
        v = data["latitude_deg"]
        if not _is_number(v) or not (-90.0 <= float(v) <= 90.0):
            raise InputValidationError("INVALID_LATITUDE", "latitude_deg는 -90~90 사이 숫자(도)여야 합니다. 북위 +, 남위 -.", "latitude_deg")
        custom["latitude_deg"] = float(v)

    if data.get("timezone") is not None:
        tz = data["timezone"]
        if not isinstance(tz, str) or not re.match(r"^[A-Za-z][A-Za-z0-9_+\-]*(/[A-Za-z0-9_+\-]+)*$", tz.strip()) or len(tz.strip()) > 100:
            raise InputValidationError("INVALID_TIMEZONE", "timezone은 IANA 이름(예: America/Los_Angeles, Pacific/Honolulu)이어야 합니다.", "timezone")
        tz = tz.strip()
        status = ck.timezone_status(tz)
        if status == "unknown":
            raise InputValidationError("INVALID_TIMEZONE", f"알 수 없는 timezone입니다: {tz}", "timezone")
        custom["timezone"] = tz
        custom["timezone_zoneinfo"] = status  # "ok" | "unavailable"

    if custom["utc_offset_minutes"] is None and custom["timezone"] is None:
        raise InputValidationError(
            "MISSING_FIELD",
            "해외 출생 직접 입력에는 utc_offset_minutes(표준 오프셋, 분) 또는 timezone(IANA 이름) 중 하나가 필요합니다.",
            "utc_offset_minutes",
        )
    if custom["utc_offset_minutes"] is None and custom["timezone_zoneinfo"] == "unavailable":
        raise InputValidationError(
            "TIMEZONE_DATA_UNAVAILABLE",
            "이 환경에서는 zoneinfo/tzdata를 쓸 수 없어 timezone만으로 오프셋을 계산할 수 없습니다. "
            "utc_offset_minutes·dst_minutes를 함께 지정하세요.", "timezone",
        )
    return None, custom


def _parse_ym(s: str, field: str, default_month: int):
    s = s.strip()
    if re.match(r"^\d{4}$", s):
        return int(s), default_month
    m = re.match(r"^(\d{4})-(\d{1,2})$", s)
    if not m:
        raise InputValidationError("INVALID_TARGET_RANGE", "target_range는 'YYYY', 'YYYY-MM', 'YYYY-MM..YYYY-MM' 형식이어야 합니다.", field)
    y, mo = int(m.group(1)), int(m.group(2))
    if not 1 <= mo <= 12:
        raise InputValidationError("INVALID_TARGET_RANGE", "월은 1~12여야 합니다.", field)
    return y, mo


def _parse_target_range(data: dict, solar_year: int):
    tr = data.get("target_range")
    if tr is None:
        entries = [(solar_year, m) for m in range(1, 13)]
        return {"mode": "default_birth_year", "entries": entries,
                "description": "target_range 미지정 → 출생 양력 연도의 12절기 월운을 기본 조회"}
    pairs = []
    if isinstance(tr, str):
        s = tr.strip()
        if ".." in s:
            a, b = s.split("..", 1)
            y1, m1 = _parse_ym(a, "target_range", 1)
            y2, m2 = _parse_ym(b, "target_range", 12)
            for y in range(y1, y2 + 1):
                ms = range(m1 if y == y1 else 1, (m2 if y == y2 else 12) + 1)
                for mo in ms:
                    pairs.append((y, mo))
        else:
            y, mo = _parse_ym(s, "target_range", 1)
            if "-" in s:
                pairs.append((y, mo))
            else:
                pairs.extend((y, m) for m in range(1, 13))
    elif isinstance(tr, dict):
        keys = set(tr)
        if "start" in tr or "end" in tr:
            y1, m1 = _parse_ym(str(tr.get("start", "1900")), "target_range", 1)
            y2, m2 = _parse_ym(str(tr.get("end", "1900")), "target_range", 12)
        elif "start_year" in tr or "end_year" in tr:
            y1 = int(tr.get("start_year", tr.get("end_year")))
            y2 = int(tr.get("end_year", tr.get("start_year")))
            m1 = int(tr.get("start_month", 1))
            m2 = int(tr.get("end_month", 12))
        else:
            raise InputValidationError("INVALID_TARGET_RANGE", "target_range 객체는 start/end 또는 start_year/end_year 형식이어야 합니다.", "target_range")
        if not (1 <= m1 <= 12 and 1 <= m2 <= 12):
            raise InputValidationError("INVALID_TARGET_RANGE", "월은 1~12여야 합니다.", "target_range")
        for y in range(y1, y2 + 1):
            ms = range(m1 if y == y1 else 1, (m2 if y == y2 else 12) + 1)
            for mo in ms:
                pairs.append((y, mo))
    elif isinstance(tr, (list, tuple)):
        for item in tr:
            if isinstance(item, int):
                pairs.extend((item, m) for m in range(1, 13))
            elif isinstance(item, str):
                if "-" in item:
                    y, mo = _parse_ym(item, "target_range", 1)
                    pairs.append((y, mo))
                else:
                    y, _ = _parse_ym(item, "target_range", 1)
                    pairs.extend((y, m) for m in range(1, 13))
            else:
                raise InputValidationError("INVALID_TARGET_RANGE", "target_range 목록 항목은 연도(int) 또는 'YYYY-MM'이어야 합니다.", "target_range")
    else:
        raise InputValidationError("INVALID_TARGET_RANGE", "target_range 형식이 올바르지 않습니다.", "target_range")
    if not pairs:
        raise InputValidationError("INVALID_TARGET_RANGE", "target_range가 비어 있습니다.", "target_range")
    for y, mo in pairs:
        if not (ck.TERM_YEAR_MIN <= y <= ck.TERM_YEAR_MAX):
            raise InputValidationError("INVALID_TARGET_RANGE", f"target_range 연도는 {ck.TERM_YEAR_MIN}~{ck.TERM_YEAR_MAX}만 지원합니다.", "target_range")
    pairs = sorted(set(pairs))
    if len(pairs) > MAX_TARGET_MONTHS:
        raise InputValidationError("TARGET_RANGE_TOO_LARGE", f"target_range는 최대 {MAX_TARGET_MONTHS}개월까지 허용합니다.", "target_range", {"months": len(pairs)})
    return {"mode": "explicit", "entries": pairs, "description": f"{len(pairs)}개 절기 월운 조회"}


def _parse_options(data: dict):
    opts = {"day_boundary": "0h_rollover", "true_solar_time": True, "equation_of_time": False, "daeun_decades": DEFAULT_DAEUN_DECADES}
    o = data.get("options")
    if o is None:
        return opts
    if not isinstance(o, dict):
        raise InputValidationError("INVALID_OPTIONS", "options는 객체여야 합니다.", "options")
    unknown = sorted(set(o) - set(ALLOWED_OPTIONS))
    if unknown:
        raise InputValidationError("UNKNOWN_FIELD_REJECTED", f"options에 허용되지 않은 키가 있습니다: {unknown}", "options", {"unknown_fields": unknown})
    if "day_boundary" in o:
        v = o["day_boundary"]
        if v not in ("0h_rollover", "23h_rollover"):
            raise InputValidationError("INVALID_OPTIONS", "day_boundary는 '0h_rollover'(조자시·0시 환일 기본) 또는 '23h_rollover'(자시일변·23시 환일)만 허용합니다.", "options.day_boundary")
        opts["day_boundary"] = v
    for k in ("true_solar_time", "equation_of_time"):
        if k in o:
            if not isinstance(o[k], bool):
                raise InputValidationError("INVALID_OPTIONS", f"{k}는 true/false여야 합니다.", f"options.{k}")
            opts[k] = o[k]
    if "daeun_decades" in o:
        v = o["daeun_decades"]
        if not isinstance(v, int) or isinstance(v, bool) or not (1 <= v <= 12):
            raise InputValidationError("INVALID_OPTIONS", "daeun_decades는 1~12 정수여야 합니다.", "options.daeun_decades")
        opts["daeun_decades"] = v
    return opts


def normalize_input(data) -> dict:
    if not isinstance(data, dict):
        raise InputValidationError("INVALID_INPUT", "입력은 JSON 객체(dict)여야 합니다.", None)
    unknown = sorted(set(data) - set(ALLOWED_FIELDS))
    if unknown:
        story_like = [k for k in unknown if str(k).lower() in NON_MYEONGRI_FIELDS]
        msg = "허용되지 않은 입력 필드가 있습니다: " + ", ".join(unknown) + ". 이 엔진은 명리 계산용 필드(birth_date, birth_time, gender, location, target_range)만 받으며 사연·메모·질문 등 비명리 필드는 거부합니다."
        if story_like:
            msg += " (비명리 사연·메모 필드 탐지: " + ", ".join(story_like) + ")"
        raise InputValidationError("UNKNOWN_FIELD_REJECTED", msg, None, {"unknown_fields": unknown, "story_like_fields": story_like, "allowed_fields": list(ALLOWED_FIELDS)})
    bdate = _parse_birth_date(data)
    btime = _parse_birth_time(data)
    gender = _parse_gender(data)
    city, custom_location = _parse_location(data)
    options = _parse_options(data)
    target = _parse_target_range(data, bdate["solar_date"].year)
    return {
        "birth_date": bdate,
        "birth_time": btime,
        "gender": gender,
        "location": city,
        "location_custom": custom_location,
        "options": options,
        "target_range": target,
        "solar_date": bdate["solar_date"],
    }
