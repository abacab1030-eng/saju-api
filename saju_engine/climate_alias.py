# -*- coding: utf-8 -*-
"""사주날씨 v0.5.1 — 조후 10종 별명 분류 + 현대방 계산 블록.

- 두 축(온도 · 습도)을 **독립적으로** 3단계로 나눈다(평균·합산 없음).
    온도: hot(한여름)  t >= +0.8   |  mid(환절기)  |t| < 0.8  |  cold(한겨울)  t <= -0.8
    습도: dry(건조)    h <= -0.6   |  balanced(균형) |h| < 0.6 |  wet(습함)    h >= +0.6
  문턱은 엔진 `johu.temp_label` / `johu.hum_label` 의 中和 문턱과 글자 그대로 같다.
  → 점수가 2자리 소수로 확정된 뒤 분류하므로 문턱 왕복 진동이 없다.

- 3×3 셀 + 중립 1종 = 10종:
      온도 \\ 습도     건조(dry)              균형(balanced)        습함(wet)
      한여름(hot)     열대 사막형            한낮 햇살형            찜통 스콜형
      환절기(mid)     봄바람 황사형(t>=0)     온실 미풍형(중립)       이슬 머금은 새싹형
                      가을 벼랑형(t<0)
      한겨울(cold)    설원 빙하형            새벽 성에형            겨울 안개형
  - 중립(온실 미풍형)은 **온도·습도 두 축이 모두 中和(균형 범위)** 일 때만 나온다.
  - 환절기×건조 칸만 온도 부호로 둘을 가른다: t >= 0(따뜻한 쪽) 봄바람 황사형 / t < 0(서늘한 쪽) 가을 벼랑형.
    (t == 0.0 은 0 이상 규칙으로 봄바람 황사형 — 경계 동률 규칙, 테스트 고정)

- 원국 / 대운 / 세운 필드를 분리해 `base_climate` · `temperature_level` · `humidity_level` ·
  `climate_alias_id` 를 따로 내려준다. `classification_version` = "0.5.1".
"""
import math
from datetime import date

from . import calendar_kr as ck
from .constants import LAYER_SCALE
from .cumulative import climate_contribution
from .daeun import daeun_at
from .johu import hum_label, temp_label
from .pair_timing import temp_shift_for_year
from .weather_text import (
    ALIASES, ALIAS_ORDER, CLASSIFICATION_VERSION, DISPUTE_HUM_MARGIN, DISPUTE_TEMP_MARGIN, HUM_BOUNDARIES,
    HUM_EDGE, HUM_LEVEL_LABEL, LIFE_CARD_ORDER, TEMP_BOUNDARIES, TEMP_EDGE, TEMP_LEVEL_LABEL,
)

SEUN_VIEW_YEARS = 10
SEUN_START_YEAR = 2026
# 경계·표 민감으로 "계산법마다 의견이 갈려요" 를 붙이는 플래그
DISPUTE_FLAGS = ("LATE_JASI_BOUNDARY", "SOLAR_TERM_BOUNDARY_1MIN", "SOLAR_TERM_BOUNDARY_3MIN", "AMBIGUOUS_LOCAL_TIME", "TIME_UNKNOWN_3PILLAR")

# 온도 단계 서열(다음 구간과 비교 문구용)
_TEMP_RANK = {"cold": 0, "mid": 1, "hot": 2}
_HUM_RANK = {"dry": 0, "balanced": 1, "wet": 2}


def _num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def temp_level(temp_score) -> str:
    t = round(_num(temp_score), 2)
    if t >= TEMP_EDGE:
        return "hot"
    if t <= -TEMP_EDGE:
        return "cold"
    return "mid"


def hum_level(hum_score) -> str:
    h = round(_num(hum_score), 2)
    if h >= HUM_EDGE:
        return "wet"
    if h <= -HUM_EDGE:
        return "dry"
    return "balanced"


def alias_id_for(tl: str, hl: str, temp_score) -> str:
    """(온도 단계, 습도 단계, 온도 점수 부호) → climate_alias_id. 두 축 독립, 평균 없음."""
    t = round(_num(temp_score), 2)
    if tl == "hot":
        return {"dry": "tropical_desert", "balanced": "noon_sun", "wet": "sauna_squall"}[hl]
    if tl == "cold":
        return {"dry": "snowfield_glacier", "balanced": "dawn_frost", "wet": "winter_fog"}[hl]
    if hl == "dry":
        return "spring_dust" if t >= 0 else "autumn_cliff"
    if hl == "wet":
        return "dew_sprout"
    return "greenhouse_breeze"


def classify(temp_score, hum_score) -> dict:
    """조후 점수 두 개 → 별명 분류(계산 JSON·화면 공통 규칙)."""
    t = round(_num(temp_score), 2)
    h = round(_num(hum_score), 2)
    tl, hl = temp_level(t), hum_level(h)
    aid = alias_id_for(tl, hl, t)
    meta = ALIASES[aid]
    return {
        "classification_version": CLASSIFICATION_VERSION,
        "temperature_level": tl,
        "humidity_level": hl,
        "temperature_level_label": TEMP_LEVEL_LABEL[tl],
        "humidity_level_label": HUM_LEVEL_LABEL[hl],
        "climate_alias_id": aid,
        "alias": meta["name"],
        "subtitle": meta["subtitle"],
        "is_neutral": bool(tl == "mid" and hl == "balanced"),
    }


def opposite_alias_id(temp_score, hum_score) -> str:
    """나와 반대 계절 별명 1개 — 두 축의 부호를 뒤집어 분류한 상대 유형.

    중립(온실 미풍형)은 부호를 뒤집어도 중립이라, 이때만 두 축의 정규화 편차가 더 큰 쪽을 반대 방향으로 민다
    (온도 편차 |t|/0.8 이 크거나 같으면 반대 온도 쪽 균형형, 습도 편차 |h|/0.6 이 크면 반대 습도 쪽).
    t == 0 · h == 0 동률은 'dawn_frost' 로 고정(경계 동률 규칙).
    """
    t = round(_num(temp_score), 2)
    h = round(_num(hum_score), 2)
    cur = alias_id_for(temp_level(t), hum_level(h), t)
    if cur != "greenhouse_breeze":
        opp_t, opp_h = -t, -h
        return alias_id_for(temp_level(opp_t), hum_level(opp_h), opp_t)
    nt, nh = abs(t) / TEMP_EDGE, abs(h) / HUM_EDGE
    if abs(nt) >= abs(nh):
        return "noon_sun" if t < 0 else "dawn_frost"
    if h > 0:
        return "spring_dust" if (-t) >= 0 else "autumn_cliff"
    return "dew_sprout"


def _base_climate(temp, hum) -> dict:
    t, h = round(_num(temp), 2), round(_num(hum), 2)
    tl, hl = temp_label(t), hum_label(h)
    return {
        "temp_score": t, "hum_score": h, "temp_label": tl, "hum_label": hl,
        "state_label": "온도 %s · 습도 %s" % (tl, hl),
        "extreme": bool(t <= -4.0 or t >= 4.0 or h <= -4.0 or h >= 4.0),
    }


def _item(temp, hum) -> dict:
    """한 층(원국·대운·세운)의 분류 항목 — 필드 4종 + 근거."""
    c = classify(temp, hum)
    return {
        "base_climate": _base_climate(temp, hum),
        "temperature_level": c["temperature_level"],
        "humidity_level": c["humidity_level"],
        "climate_alias_id": c["climate_alias_id"],
        "alias": c["alias"],
        "is_neutral": c["is_neutral"],
    }


def _seun_points(receipt, start_year=SEUN_START_YEAR, years=SEUN_VIEW_YEARS):
    """세운 10개: (연도, 세운 간지, 그 해 대운 간지, 원국+대운+세운 온도/습도 누적)."""
    natal = receipt["johu"]["natal_climate"]
    nt, nh = natal["temp_score"], natal["hum_score"]
    out = []
    for y in range(start_year, start_year + years):
        gz = ck.seun_ganzhi(y)
        res = daeun_at(receipt["daeun"], date(y, 7, 1))
        dgz = res["pillar"]["ganzhi"] if res.get("pillar") else None
        tshift = temp_shift_for_year(dgz, gz)
        hshift = round(climate_contribution(gz, LAYER_SCALE["세운"])["hum_delta"]
                       + (climate_contribution(dgz, LAYER_SCALE["대운"])["hum_delta"] if dgz else 0.0), 2)
        out.append({"year": y, "ganzhi": gz, "daeun_ganzhi": dgz,
                    "temp": round(nt + tshift, 2), "hum": round(nh + hshift, 2),
                    "temp_shift": tshift, "hum_shift": hshift})
    return out


def build_climate_alias(receipt: dict) -> dict:
    """영수증 → 원국·대운·세운 분리 별명 블록(classification_version 0.5.1)."""
    natal = receipt["johu"]["natal_climate"]
    nt, nh = natal["temp_score"], natal["hum_score"]
    natal_item = _item(nt, nh)

    daeun_items = []
    for p in receipt["daeun"]["pillars"]:
        c = climate_contribution(p["ganzhi"], LAYER_SCALE["대운"])
        t = round(nt + c["temp_delta"], 2)
        h = round(nh + c["hum_delta"], 2)
        it = _item(t, h)
        it.update({
            "index": p["index"], "ganzhi": p["ganzhi"],
            "start_date": p["start_date"], "end_date": p["end_date"],
            "start_age_man": p["start_age_man"], "end_age_man": p["end_age_man"],
            "temp_delta": c["temp_delta"], "hum_delta": c["hum_delta"],
        })
        daeun_items.append(it)

    seun_items = []
    for s in _seun_points(receipt):
        it = _item(s["temp"], s["hum"])
        it.update({
            "year": s["year"], "ganzhi": s["ganzhi"], "daeun_ganzhi": s["daeun_ganzhi"],
            "temp_delta": s["temp_shift"], "hum_delta": s["hum_shift"],
        })
        seun_items.append(it)

    return {
        "classification_version": CLASSIFICATION_VERSION,
        "thresholds": {
            "temp_edge": TEMP_EDGE, "hum_edge": HUM_EDGE,
            "temp_boundaries": list(TEMP_BOUNDARIES), "hum_boundaries": list(HUM_BOUNDARIES),
            "dispute_temp_margin": DISPUTE_TEMP_MARGIN, "dispute_hum_margin": DISPUTE_HUM_MARGIN,
        },
        "matrix": {
            "hot|dry": "tropical_desert", "hot|balanced": "noon_sun", "hot|wet": "sauna_squall",
            "mid|dry|t>=0": "spring_dust", "mid|dry|t<0": "autumn_cliff", "mid|balanced": "greenhouse_breeze",
            "mid|wet": "dew_sprout",
            "cold|dry": "snowfield_glacier", "cold|balanced": "dawn_frost", "cold|wet": "winter_fog",
        },
        "natal": natal_item,
        "daeun": daeun_items,
        "seun": seun_items,
    }


def has_boundary(receipt: dict, view_flags=None) -> bool:
    """시간·경계로 결과가 달라질 수 있는지 — 경계 플래그 + 시각 미상(3주)."""
    codes = set(view_flags or [])
    for f in ((receipt.get("time_resolution") or {}).get("boundary_flags") or []):
        codes.add(f.get("code"))
    if not receipt.get("pillars", {}).get("hour"):
        codes.add("TIME_UNKNOWN_3PILLAR")
    return bool(codes & set(DISPUTE_FLAGS))


def method_disputed(temp_score, hum_score, flags=None) -> dict:
    """계산법마다 의견이 갈릴 수 있는지 — 경계 플래그·표 민감 칸·축 문턱 근접."""
    fset = set(flags or [])
    reasons = []
    for code in DISPUTE_FLAGS:
        if code in fset:
            reasons.append(code)
    if "JOHU_SENSITIVE_CELL" in fset:
        reasons.append("JOHU_SENSITIVE_CELL")
    t, h = round(_num(temp_score), 2), round(_num(hum_score), 2)
    for e in (TEMP_EDGE, 2.2, 4.0):
        if abs(abs(t) - e) <= DISPUTE_TEMP_MARGIN:
            reasons.append("TEMP_NEAR_EDGE_%s" % e)
            break
    for e in (HUM_EDGE, 2.0, 4.0):
        if abs(abs(h) - e) <= DISPUTE_HUM_MARGIN:
            reasons.append("HUM_NEAR_EDGE_%s" % e)
            break
    return {"disputed": bool(reasons), "reasons": reasons, "note": "계산법마다 의견이 갈려요" if reasons else ""}


def _move_phrase(cur_item: dict, next_item: dict) -> str:
    """다음 대운과 다른 점 한 줄 — 누적 점수 변화로 방향을 말한다."""
    if next_item is None:
        return "이 흐름이 마지막 구간이라 다음 변화가 없어요"
    dt = round(_num(next_item["cum_temp"]) - _num(cur_item["cum_temp"]), 2)
    dh = round(_num(next_item["cum_hum"]) - _num(cur_item["cum_hum"]), 2)
    parts = []
    if dt >= 0.5:
        parts.append("더 따뜻")
    elif dt <= -0.5:
        parts.append("더 서늘")
    if dh >= 0.5:
        parts.append("더 촉촉")
    elif dh <= -0.5:
        parts.append("더 건조")
    if next_item["climate_alias_id"] != cur_item["climate_alias_id"]:
        head = "다음 구간은 '%s'" % next_item["alias"]
    else:
        head = "다음 구간도 '%s'" % next_item["alias"]
    if parts:
        return "%s — 기운이 %s해져요" % (head, "하고 ".join(parts))
    return "%s — 온도·습도 결은 비슷하게 이어져요" % head


def _spectrum_pos(temp, hum) -> dict:
    """스펙트럼 바 위치(0~1) — 점수 소수점 없이 시각 위치만 보여 주기 위한 값.
    0.0005 경계는 반올림(half-up)으로 JS(Math.round)와 같은 값을 낸다."""
    def clamp01(x):
        return math.floor(max(0.0, min(1.0, x)) * 1000.0 + 0.5) / 1000.0
    return {"temp_pos": clamp01((_num(temp) + 8.0) / 16.0), "hum_pos": clamp01((_num(hum) + 8.0) / 16.0)}


def build_modern(receipt: dict, view_flags=None) -> dict:
    """영수증 → 현대방 표시 블록(별명·생활말 카드·대운 띠·반대 계절·갈림 안내)."""
    natal = receipt["johu"]["natal_climate"]
    nt, nh = natal["temp_score"], natal["hum_score"]
    cls = classify(nt, nh)
    aid = cls["climate_alias_id"]
    meta = ALIASES[aid]
    opp_id = opposite_alias_id(nt, nh)

    flags = list(view_flags or [])
    for f in ((receipt.get("flags") or {}).get("boundary") or []):
        if f.get("code"):
            flags.append(f["code"])
    disp = method_disputed(nt, nh, flags)

    life_cards = []
    for cid in LIFE_CARD_ORDER:
        c = meta["life"][cid]
        life_cards.append({"id": cid, "lines": {"conclusion": c["conclusion"], "scene": c["scene"], "try": c["try"]}})

    daeun_bands = []
    pillars = receipt["daeun"]["pillars"]
    nat_item = {"climate_alias_id": aid, "alias": meta["name"],
                "temperature_level": cls["temperature_level"], "humidity_level": cls["humidity_level"]}
    items = []
    for p in pillars:
        c = climate_contribution(p["ganzhi"], LAYER_SCALE["대운"])
        t = round(nt + c["temp_delta"], 2)
        h = round(nh + c["hum_delta"], 2)
        cl = classify(t, h)
        m = ALIASES[cl["climate_alias_id"]]
        items.append({
            "index": p["index"], "ganzhi": p["ganzhi"], "start_date": p["start_date"], "end_date": p["end_date"],
            "start_age_man": p["start_age_man"], "end_age_man": p["end_age_man"],
            "climate_alias_id": cl["climate_alias_id"], "alias": m["name"],
            "temperature_level": cl["temperature_level"], "humidity_level": cl["humidity_level"],
            "mood": m["mood"], "strengths": list(m["strengths"]), "caution": m["caution"],
            "temp_delta": c["temp_delta"], "hum_delta": c["hum_delta"], "cum_temp": t, "cum_hum": h,
        })
    for i, it in enumerate(items):
        it["diff_next"] = _move_phrase(it, items[i + 1] if i + 1 < len(items) else None)
        daeun_bands.append(it)

    return {
        "classification_version": CLASSIFICATION_VERSION,
        "climate": cls,
        "strengths": list(meta["strengths"]),
        "caution": meta["caution"],
        "core": list(meta["core"]),
        "mood": meta["mood"],
        "life_cards": life_cards,
        "opposite": {"climate_alias_id": opp_id, "alias": ALIASES[opp_id]["name"]},
        "spectrum": _spectrum_pos(nt, nh),
        "has_boundary": has_boundary(receipt, view_flags),
        "time_unknown": not bool(receipt.get("pillars", {}).get("hour")),
        "method_disputed": disp["disputed"],
        "dispute_reasons": disp["reasons"],
        "dispute_note": disp["note"],
        "daeun_bands": daeun_bands,
    }


__all__ = [
    "CLASSIFICATION_VERSION", "classify", "temp_level", "hum_level", "alias_id_for", "opposite_alias_id",
    "build_climate_alias", "build_modern", "method_disputed", "has_boundary",
]
