# -*- coding: utf-8 -*-
"""v0.2-core 순환 단절·쏠림 좌표(cycle_balance).

`인성 → 일간 → 식상 → 재성 → 관성 → (다시 인성)` 순환 축에서
- 어느 고리가 빈 글자(겉+속)로 완전히 끊겼는지(total_break),
- 어느 고리가 겉 천간에서 끊겼는지(surface_break),
- 어느 구간에 글자가 쏠렸고(과다) 어디가 비었는지(결핍)를 좌표로 남긴다.
가치 판정이 아니라 원국 글자 수·가중치의 기계적 집계다.
"""
from .constants import HIDDEN_STEMS, ROLE_WEIGHT, STEM_ELEMENT, ten_god, ten_god_group

CYCLE_ORDER = ("인성", "일간", "식상", "재성", "관성")
GROUP_TO_STATION = {"인": "인성", "식상": "식상", "재": "재성", "관살": "관성"}
ROLE_STANDARD = {"정기": "본기", "중기": "중기", "여기": "여기"}
MONTH_BRANCH_WEIGHT = 1.3
SURFACE_STEM_WEIGHT = 2.0
EXCESS_THRESHOLD = {"인성": 3, "일간": 3, "식상": 3, "재성": 3, "관성": 3}
PAIR_FLAGS = {
    ("인성", "일간"): "CONCENTRATION_SEAL_TO_DAY",
    ("일간", "식상"): "CONCENTRATION_DAY_TO_OUTPUT",
    ("식상", "재성"): "CONCENTRATION_OUTPUT_TO_WEALTH",
    ("재성", "관성"): "CONCENTRATION_WEALTH_TO_OFFICIAL",
    ("관성", "인성"): "CONCENTRATION_OFFICIAL_TO_SEAL",
}
LINK_FLAGS = {
    ("인성", "일간"): "CYCLE_LINK_SEAL_TO_DAY",
    ("일간", "식상"): "CYCLE_LINK_DAY_TO_OUTPUT",
    ("식상", "재성"): "CYCLE_LINK_OUTPUT_TO_WEALTH",
    ("재성", "관성"): "CYCLE_LINK_WEALTH_TO_OFFICIAL",
    ("관성", "인성"): "CYCLE_LINK_OFFICIAL_TO_SEAL",
}


def _names(pillars_block: dict) -> list:
    return [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]


def _new_bucket():
    return {"surface_chars": [], "hidden_chars": []}


def build_cycle_balance(pillars_block: dict) -> dict:
    names = _names(pillars_block)
    dm = pillars_block["day_master"]["stem"]
    buckets = {k: _new_bucket() for k in CYCLE_ORDER}

    for p in names:
        st = pillars_block[p]["stem"]
        if p != "day":
            tg = ten_god(dm, st)
            grp = ten_god_group(tg)
            station = "일간" if grp == "비겁" else GROUP_TO_STATION[grp]
            buckets[station]["surface_chars"].append({
                "pillar": p, "pillar_ko": {"year": "연", "month": "월", "day": "일", "hour": "시"}[p],
                "char": st, "element": STEM_ELEMENT[st], "ten_god": tg, "source": "천간",
                "weight": SURFACE_STEM_WEIGHT,
            })
        b = pillars_block[p]["branch"]
        mult = MONTH_BRANCH_WEIGHT if p == "month" else 1.0
        for hstem, hrole, _ in HIDDEN_STEMS[b]:
            tg = ten_god(dm, hstem)
            grp = ten_god_group(tg)
            station = "일간" if grp == "비겁" else GROUP_TO_STATION[grp]
            buckets[station]["hidden_chars"].append({
                "pillar": p, "branch": b, "char": hstem, "role": hrole, "role_standard": ROLE_STANDARD[hrole],
                "element": STEM_ELEMENT[hstem], "ten_god": tg, "source": "지장간",
                "weight": round(ROLE_WEIGHT[hrole] * mult, 3),
            })

    stations = {}
    for st_name in CYCLE_ORDER:
        bkt = buckets[st_name]
        surf = bkt["surface_chars"]
        hid = bkt["hidden_chars"]
        weight = round(sum(x["weight"] for x in surf) + sum(x["weight"] for x in hid), 2)
        if st_name == "일간":
            # 일간 본원(自己)은 천간에 항상 존재하는 것으로 본다. 비겁 과다는 '일간 외 비견·겁재'만 센다.
            station = {
                "self_stem": dm, "self_element": STEM_ELEMENT[dm],
                "surface_chars": surf, "hidden_chars": hid,
                "surface_count": len(surf), "hidden_count": len(hid),
                "total_count": len(surf) + len(hid),
                "self_present": True, "surface_present": True, "present": True,
                "weight": weight,
                "weight_including_self": round(weight + SURFACE_STEM_WEIGHT, 2),
                "excess": (len(surf) + len(hid)) >= EXCESS_THRESHOLD[st_name],
                "hidden_only": False, "absent": False, "surface_absent": False,
            }
        else:
            station = {
                "surface_chars": surf, "hidden_chars": hid,
                "surface_count": len(surf), "hidden_count": len(hid),
                "total_count": len(surf) + len(hid),
                "surface_present": len(surf) > 0, "present": (len(surf) + len(hid)) > 0,
                "self_present": False,
                "weight": weight,
                "excess": (len(surf) + len(hid)) >= EXCESS_THRESHOLD[st_name],
                "hidden_only": (len(surf) + len(hid)) > 0 and len(surf) == 0,
                "absent": (len(surf) + len(hid)) == 0,
                "surface_absent": len(surf) == 0,
            }
        stations[st_name] = station

    links = []
    break_points = []
    surface_break_points = []
    for i in range(5):
        a = CYCLE_ORDER[i]
        b = CYCLE_ORDER[(i + 1) % 5]
        sa, sb = stations[a], stations[b]
        total_break = (not sa["present"]) or (not sb["present"])
        surface_break = (not sa["surface_present"]) or (not sb["surface_present"])
        if total_break:
            status = "단절"
        elif surface_break:
            status = "약(겉 끊김·숨은 글자 의존)"
        else:
            status = "연결"
        link = {
            "from": a, "to": b,
            "code": LINK_FLAGS[(a, b)],
            "status": status,
            "total_break": total_break,
            "surface_break": surface_break,
            "from_present": sa["present"], "to_present": sb["present"],
            "from_surface_present": sa["surface_present"], "to_surface_present": sb["surface_present"],
            "from_total_count": sa["total_count"], "to_total_count": sb["total_count"],
            "from_surface_count": sa["surface_count"], "to_surface_count": sb["surface_count"],
        }
        links.append(link)
        if total_break:
            reasons = []
            if not sa["present"]:
                reasons.append(f"{a} 원국 글자 0개(겉+속)")
            if not sb["present"]:
                reasons.append(f"{b} 원국 글자 0개(겉+속)")
            break_points.append({
                "code": "CYCLE_TOTAL_BREAK", "link": f"{a}→{b}",
                "from": a, "to": b, "scope": "total(겉+속)",
                "reason": "; ".join(reasons),
            })
        if surface_break:
            reasons = []
            if not sa["surface_present"]:
                reasons.append(f"{a} 겉 천간 글자 0개" + ("(지장간에만 있음)" if sa["present"] else "(원국 전체 없음)"))
            if not sb["surface_present"]:
                reasons.append(f"{b} 겉 천간 글자 0개" + ("(지장간에만 있음)" if sb["present"] else "(원국 전체 없음)"))
            surface_break_points.append({
                "code": "CYCLE_SURFACE_BREAK", "link": f"{a}→{b}",
                "from": a, "to": b, "scope": "surface(겉 천간)",
                "reason": "; ".join(reasons),
            })

    total_chars = sum(stations[k]["total_count"] for k in CYCLE_ORDER)
    by_count = {}
    for k in CYCLE_ORDER:
        n = stations[k]["total_count"]
        by_count[k] = {"count": n, "share": round(n / total_chars, 4) if total_chars else 0.0}
    max_count = max(stations[k]["total_count"] for k in CYCLE_ORDER)
    dominant_stations = [k for k in CYCLE_ORDER if stations[k]["total_count"] == max_count and max_count > 0]
    dominant_share = round(sum(stations[k]["total_count"] for k in dominant_stations) / total_chars, 4) if total_chars else 0.0

    dominant_pair = None
    conc_flags = []
    # 이웃한 두 고리가 함께 최다 글자(쏠림)일 때만 쏠림 좌표로 표기
    for i in range(5):
        a = CYCLE_ORDER[i]
        b = CYCLE_ORDER[(i + 1) % 5]
        if a in dominant_stations and b in dominant_stations and stations[a]["total_count"] >= 3 and stations[b]["total_count"] >= 3:
            dominant_pair = f"{a}→{b}"
            conc_flags.append(PAIR_FLAGS[(a, b)])
            break

    excess_stations = [k for k in CYCLE_ORDER if stations[k]["excess"]]
    absent_stations = [k for k in CYCLE_ORDER if stations[k]["absent"]]
    surface_absent_stations = [k for k in CYCLE_ORDER if stations[k]["surface_absent"]]
    hidden_only_stations = [k for k in CYCLE_ORDER if stations[k]["hidden_only"]]

    if dominant_pair:
        coord = (f"{dominant_pair} 쏠림 — 전체 글자 {total_chars}개 중 "
                 f"{dominant_pair.split('→')[0]} {stations[dominant_pair.split('→')[0]]['total_count']}개 + "
                 f"{dominant_pair.split('→')[1]} {stations[dominant_pair.split('→')[1]]['total_count']}개 "
                 f"(상위 2고리 {dominant_share * 100:.1f}%)")
    else:
        coord = f"단일 인접 쌍 쏠림 미성립 — 최다 고리: {', '.join(dominant_stations) if dominant_stations else '없음'}({max_count}개, {dominant_share * 100:.1f}%)"

    connected_links = sum(1 for l in links if l["status"] == "연결")

    return {
        "cycle_order": list(CYCLE_ORDER),
        "cycle_rule": "인성 → 일간(일간 본원 + 비겁) → 식상 → 재성 → 관성 → (다시 인성)",
        "stations": stations,
        "links": links,
        "break_points": break_points,
        "surface_break_points": surface_break_points,
        "excess_stations": excess_stations,
        "absent_stations": absent_stations,
        "surface_absent_stations": surface_absent_stations,
        "hidden_only_stations": hidden_only_stations,
        "concentration": {
            "by_count": by_count,
            "total_chars_counted": total_chars,
            "max_station_count": max_count,
            "dominant_stations": dominant_stations,
            "dominant_share": dominant_share,
            "dominant_pair": dominant_pair,
            "coord": coord,
            "flags": conc_flags,
        },
        "summary": {
            "link_total": len(links),
            "connected_links": connected_links,
            "surface_broken_links": sum(1 for l in links if l["surface_break"]),
            "total_broken_links": sum(1 for l in links if l["total_break"]),
            "completeness_ratio": round(connected_links / len(links), 4),
            "total_break_links": [p["link"] for p in break_points],
            "surface_break_links": [p["link"] for p in surface_break_points],
            "excess_stations": excess_stations,
            "absent_stations": absent_stations,
            "surface_absent_stations": surface_absent_stations,
            "hidden_only_stations": hidden_only_stations,
            "dominant_pair": dominant_pair,
        },
        "basis": "v0.2-core 명세 §4-1 순환 단절·쏠림 좌표 — 십성 5그룹 글자 수(겉 천간 + 지장간, 일간 본원 제외)와 가중치(천간 2.0, 지장간 역할가중×월지 1.3)만 사용.",
        "note": "과다 문턱은 각 고리 3글자 이상(일간=비견·겁재 3개 이상). 판정이 아니라 집계 좌표이며 가치평가 문장은 없다.",
    }
