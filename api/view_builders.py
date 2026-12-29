# -*- coding: utf-8 -*-
"""웹 화면(DATASETS / PAIR_SAMPLES 형식)용 view 빌더 — 실제 saju_engine 영수증에서 그대로 변환.

- `build_chart_payload(input_dict)`  : 단일 원국 → `POST /api/calculate` 응답(dict)
      {"ok": true, "engine_version": "v0.3", "view": <DATASETS 항목과 동일 형식>, "receipt": <calculate() 영수증 전체>}
- `build_pair_payload(input_dict)`   : 2인 타이밍 궁합 → `POST /api/pair-timing` 응답(dict)
      {"ok": true, "engine_version": "v0.3", "view": <PAIR_SAMPLES 항목과 동일 형식>, "receipt": <calculate_pair_timing() 전체>}

view는 `web/index.html`의 정적 DATASETS·PAIR_SAMPLES와 같은 필드명을 쓰므로, 프론트는 fetch 결과의
`view`를 그대로 렌더러에 넣어 표시한다. 계산 규칙은 전부 saju_engine이 담당하며 이 파일은 표현 변환만 한다.
"""
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from saju_engine import (  # noqa: E402
    ENGINE_BASE_VERSION, ENGINE_VERSION, calculate, calculate_pair_timing,
    calendar_kr as ck,
)
from saju_engine.climate_alias import build_climate_alias, build_modern  # noqa: E402
from saju_engine.interpret import build_interpretation, build_pair_cards_from_receipt, build_pair_summary  # noqa: E402
from saju_engine.pair_chemistry import build_pair_chemistry  # noqa: E402
from saju_engine.modern_deep import build_modern_deep  # noqa: E402
from saju_engine.classic_essay import build_classic_essay  # noqa: E402
from saju_engine.manseryeok import build_manseryeok  # noqa: E402
from saju_engine.flow_narrative import build_flow_narratives, build_pair_flow_narratives  # noqa: E402
from saju_engine.child_weather import build_child_weather, build_parent_child_chemistry, build_family_weather  # noqa: E402
from saju_engine.newyear2027 import build_newyear_2027  # noqa: E402
from saju_engine.validation import InputValidationError  # noqa: E402
from saju_engine.constants import LAYER_SCALE  # noqa: E402
from saju_engine.cumulative import climate_contribution  # noqa: E402
from saju_engine.daeun import daeun_at  # noqa: E402
from saju_engine.pair_timing import temp_shift_for_year  # noqa: E402
from saju_engine.johu import temp_ko as _tko, hum_ko as _hko  # noqa: E402
from saju_engine import josa as _saju_josa  # noqa: E402  v0.5.5.10 조사 자동 보정

ELEMENT_ORDER = ("木", "火", "土", "金", "水")
GROUP_ORDER = ("인성", "비겁", "식상", "재성", "관성")
VIEW_START_YEAR = 2026
VIEW_YEARS = 10


def _pillars4(pillars_block: dict):
    """연·월·일·시 간지 4개. 시각 미상(3주)이면 시주는 None."""
    out = []
    for k in ("year", "month", "day", "hour"):
        p = pillars_block.get(k)
        out.append(p.get("ganzhi") if isinstance(p, dict) and p.get("ganzhi") else None)
    return out


def _display_pillars(pillars_list):
    """웹 표시용 — 없는 글자(None)는 '—'로 바꿔 None 노출을 막는다."""
    return [g if g else "\u2014" for g in pillars_list]


def build_chart_view(receipt: dict, std_receipt: dict = None,
                     start_year: int = VIEW_START_YEAR, years: int = VIEW_YEARS) -> dict:
    """`calculate()` 영수증을 웹 DATASETS 항목 형식으로 변환한다(실측값 그대로, 새 계산 규칙 없음)."""
    tr = receipt.get("time_resolution") or {}
    sel = tr.get("selected") or None       # 시각 미상(3주)이면 None
    cl = receipt["johu"]["natal_climate"]
    rk = receipt["root_map"]
    cb = receipt["cycle_balance"]
    ef = receipt["element_flags"]
    pil = receipt["pillars"]
    pillars_display = _display_pillars(_pillars4(pil))

    daeuns = []
    for p in receipt["daeun"]["pillars"]:
        con = climate_contribution(p["ganzhi"], LAYER_SCALE["대운"])
        d = con["temp_delta"]
        hd = con["hum_delta"]
        daeuns.append({
            "i": p["index"], "gz": p["ganzhi"], "sa": p["start_age_man"], "ea": p["end_age_man"],
            "sd": p["start_date"], "ed": p["end_date"], "d": d, "hd": hd,
            "cum": round(cl["temp_score"] + d, 2), "cumHum": round(cl["hum_score"] + hd, 2),
        })

    seuns = []
    for y in range(start_year, start_year + years):
        gz = ck.seun_ganzhi(y)
        res = daeun_at(receipt["daeun"], date(y, 7, 1))
        dgz = res["pillar"]["ganzhi"] if res.get("pillar") else None
        shift = temp_shift_for_year(dgz, gz)
        hshift = round(climate_contribution(gz, LAYER_SCALE["세운"])["hum_delta"]
                       + (climate_contribution(dgz, LAYER_SCALE["대운"])["hum_delta"] if dgz else 0.0), 2)
        seuns.append({"y": y, "gz": gz, "dgz": dgz, "shift": shift, "hshift": hshift,
                      "cum": round(cl["temp_score"] + shift, 2), "cumHum": round(cl["hum_score"] + hshift, 2)})

    five = []
    for el in ELEMENT_ORDER:
        c = ef["five_elements"]["counts"][el]
        five.append({"el": el, "s": c["surface_count"], "h": c["hidden_count"], "t": c["total"]})

    groups = []
    for g in GROUP_ORDER:
        gc = ef["group_counts"][g]
        groups.append({
            "g": g, "s": gc["surface_count"], "h": gc["hidden_count"], "t": gc["total"],
            "chars": [c["char"] for c in gc["surface_chars"]],
        })

    root = {
        "strength": rk["day_master"]["root_strength"],
        "code": rk["day_master"]["coordinate_code"],
        "branches": rk["day_master"]["connected_branches"],
    }
    root_rows = [{
        "p": s["pillar"], "st": s["stem"], "tg": s["ten_god"], "rs": s["root_strength"],
        "code": s["coordinate_code"], "br": s["connected_branches"],
    } for s in rk["stems"]]

    links = [{"from": l["from"], "to": l["to"], "status": l["status"]} for l in cb["links"]]
    total_breaks = [b["link"] for b in cb["break_points"]]
    surface_breaks = [b["link"] for b in cb["surface_break_points"]]

    # 상세 명리 근거용 — 4주 천간·지지 십신과 지장간(hidden_stems.by_pillar 그대로)
    hidden_by_pillar = receipt.get("hidden_stems", {}).get("by_pillar") or {}
    pillar_detail = []
    for k in ("year", "month", "day", "hour"):
        p = pil.get(k)
        hb = hidden_by_pillar.get(k) or {}
        if isinstance(p, dict):
            pillar_detail.append({
                "pos": k, "known": True,
                "stem": p.get("stem"), "stemEl": p.get("stem_element"), "stemYY": p.get("stem_yinyang"),
                "stemTg": p.get("stem_ten_god"),
                "branch": p.get("branch"), "branchEl": p.get("branch_element"),
                "mainQi": p.get("branch_main_qi"), "mainTg": p.get("branch_main_qi_ten_god"),
                "tag": p.get("branch_climate_tag"),
                "hidden": [{"stem": x.get("stem"), "role": x.get("role"), "tg": x.get("ten_god")}
                           for x in (hb.get("hidden") or [])],
            })
        else:
            pillar_detail.append({"pos": k, "known": False, "stem": None, "stemEl": None, "stemYY": None,
                                  "stemTg": None, "branch": None, "branchEl": None, "mainQi": None,
                                  "mainTg": None, "tag": None, "hidden": []})

    if std_receipt and std_receipt.get("ok") and (std_receipt.get("time_resolution") or {}).get("selected"):
        sc = std_receipt["johu"]["natal_climate"]
        std_chart = _display_pillars(_pillars4(std_receipt["pillars"]))
        std_block = {
            "effective": sel.get("standard_clock_after_dst") if sel else "시각 미상",
            "branch": sel.get("hour_branch_std_clock_only") if sel else "\u2014",
            "chart": std_chart,
            "temp": sc["temp_score"], "hum": sc["hum_score"],
            "tlabel": sc["temp_label"], "hlabel": sc["hum_label"],
        }
    else:
        std_block = {
            "effective": sel.get("standard_clock_after_dst") if sel else "시각 미상",
            "branch": sel.get("hour_branch_std_clock_only") if sel else "\u2014",
            "chart": pillars_display,
            "temp": cl["temp_score"], "hum": cl["hum_score"],
            "tlabel": cl["temp_label"], "hlabel": cl["hum_label"],
        }

    ta = receipt.get("three_axes") or {}
    eok = ta.get("eokbu") or {}
    gyk = ta.get("gyeokguk") or {}
    three_axes = {
        "eokbu": {"strength": eok.get("strength"), "support_ratio": eok.get("support_ratio"),
                  "yong_elements": eok.get("yong_elements") or [], "primary_yong_element": eok.get("primary_yong_element")},
        "gyeokguk": {"structure": gyk.get("structure"), "heeshin_elements": gyk.get("heeshin_elements") or [],
                     "reason": gyk.get("reason")},
        "johu": {"need_elements": (ta.get("johu") or {}).get("need_elements") or [],
                 "need_letters": (ta.get("johu") or {}).get("need_letters") or [],
                 "climate_state": (ta.get("johu") or {}).get("climate_state"),
                 "reason": (ta.get("johu") or {}).get("reason")},
        "agreement": {k: list(dict.fromkeys(v or [])) for k, v in (ta.get("agreement") or {}).items()},
        "conflict_level": ta.get("conflict_level"),
        "resolution_rule": ta.get("resolution_rule"),
        "axes_not_merged": ta.get("axes_not_merged"),
        "priority_ladder_status": ta.get("priority_ladder_status"),
    }
    # v0.5.2 — 경계 플래그에 영수증 flags.boundary 코드(표 민감 칸 포함)를 합쳐 view.flags 로 내려
    # 화면 JS의 갈림 판정이 엔진 build_modern 과 같은 사유 목록을 갖게 한다.
    flags_codes = [f["code"] for f in tr["boundary_flags"]]
    for _f in ((receipt.get("flags") or {}).get("boundary") or []):
        if _f.get("code") and _f["code"] not in flags_codes:
            flags_codes.append(_f["code"])

    view = {
        "pillars": pillars_display,
        "dayMaster": pil["day"]["stem"] + pil["day"]["stem_element"],
        "mode": pil["mode"],
        "timeKnown": bool(sel),
        "provisional": bool(cl.get("provisional")),
        "climate": {
            "temp_score": cl["temp_score"], "hum_score": cl["hum_score"],
            "temp_label": _tko(cl["temp_label"]), "hum_label": _hko(cl["hum_label"]),
            "temp_label_code": cl["temp_label"], "hum_label_code": cl["hum_label"],
            "state_label": cl.get("state_label_ko") or ("온도는 %s · 습도는 %s" % (_tko(cl["temp_label"]), _hko(cl["hum_label"]))),
            "state_label_code": cl["state_label"],
            "state_label_ko": cl.get("state_label_ko"), "extreme": cl["extreme"],
            "provisional": bool(cl.get("provisional")),
        },
        "climateLabel": _tko(cl["temp_label"]) + "·" + _hko(cl["hum_label"]),
        "climateLabelCode": cl["temp_label"] + "·" + cl["hum_label"],
        "cell": receipt["johu"]["lookup"]["cell_key"],
        "need": receipt["johu"]["lookup"]["need_raw"],
        "trueSolar": {
            "effective": sel.get("effective_local") if sel else "시각 미상",
            "branch": sel.get("hour_branch") if sel else "\u2014",
            "corr": sel.get("longitude_correction_minutes") if sel else None,
        },
        "stdClock": std_block,
        "flags": list(flags_codes),
        "daeuns": daeuns,
        "seuns": seuns,
        "five": five,
        "groups": groups,
        "root": root,
        "rootRows": root_rows,
        "pillarDetail": pillar_detail,
        "links": links,
        "totalBreaks": total_breaks,
        "surfaceBreaks": surface_breaks,
        "counterweight": receipt["counterweight"]["line"],
        "eokbu": receipt["three_axes"]["eokbu"]["strength"],
        "threeAxes": three_axes,
        "interactions": receipt.get("interactions") or {},
    }
    # v0.5.1 — 조후 10종 별명(원국·대운·세운 분리) + 현대방 표시 블록
    view["climateAlias"] = build_climate_alias(receipt)
    view["modern"] = build_modern(receipt, flags_codes)
    return view


def build_chart_payload(input_dict: dict, start_year: int = VIEW_START_YEAR, years: int = VIEW_YEARS) -> dict:
    """단일 원국 API 응답. 입력 검증 오류(InputValidationError)는 호출자(server)가 처리한다."""
    receipt = calculate(input_dict)
    if not receipt.get("ok"):
        return {
            "ok": False, "engine_version": receipt.get("engine_version", ENGINE_VERSION),
            "status": receipt.get("status", "error"), "error": receipt.get("error"),
            "receipt": receipt,
        }
    std_input = dict(input_dict)
    opts = dict(input_dict.get("options") or {})
    opts["true_solar_time"] = False
    std_input["options"] = opts
    std_receipt = calculate(std_input)
    view = build_chart_view(receipt, std_receipt, start_year=start_year, years=years)
    flow = build_flow_narratives(receipt)
    return _saju_josa.fix_obj({
        "ok": True, "engine_version": receipt.get("engine_version", ENGINE_VERSION),
        "engine_base_version": ENGINE_BASE_VERSION,
        "view": view,
        "interpretation": build_interpretation(receipt),
        "climate_alias": view["climateAlias"],
        "modern": view["modern"],
        "modern_deep": build_modern_deep(receipt, view["modern"]),
        "classic_essay": build_classic_essay(receipt),
        "manseryeok": build_manseryeok(receipt),
        "flow_narrative": flow,
        "child_weather": build_child_weather(receipt),
        "newyear_2027": build_newyear_2027(receipt, flow),
        "receipt": receipt,
    })


def _pair_person_view(ps: dict, ov_side: dict, gaps: list) -> dict:
    cur = ov_side.get("current") or {}
    switches = ov_side.get("switches") or []
    sw = switches[0] if switches else None
    start, end = cur.get("start_date"), cur.get("end_date")
    return {
        "pillars": ps.get("pillars") or [],
        "climateLabel": ps.get("climate_label"),
        "temp": ps.get("temp_score"),
        "hum": ps.get("hum_score"),
        "daeun": cur.get("ganzhi") or "—",
        "daeunPeriod": (start + " ~ " + end) if (start and end) else "—",
        "switchDate": sw["switch_date"] if sw else "—",
        "switchGz": sw["ganzhi"] if sw else "—",
        "gaps": gaps,
    }


def _timeline_note(ov: dict) -> str:
    nearest = ov.get("nearest_pair")
    if not nearest:
        return "향후 10년 창 안에 두 사람의 교운일이 모두 있는 비교 쌍이 없습니다."
    gap = nearest.get("gap_days")
    if ov.get("within_18m_switch"):
        return "가장 가까운 교운이 %s일 차이(18개월 이내)입니다." % gap
    return "가장 가까운 교운이 %s일 차이(18개월 밖)입니다." % gap


def build_pair_view(receipt: dict, request_input: dict = None) -> dict:
    """`calculate_pair_timing()` 영수증을 웹 PAIR_SAMPLES 항목 형식으로 변환한다."""
    inp = request_input or receipt.get("input") or {}
    ps = receipt["person_summaries"]
    cp = receipt["climate_pair"]
    ov = receipt["daeun_overlap"]
    gaps_detail = receipt["shared_surface_gaps_detail"]
    nearest = ov.get("nearest_pair")

    def _form_person(src):
        if not isinstance(src, dict):
            return {"date": "", "time": "", "gender": ""}
        bd = src.get("birth_date", "")
        bt = src.get("birth_time", "")
        gd = src.get("gender", "")
        return {"date": bd if isinstance(bd, str) else "", "time": bt if isinstance(bt, str) else "",
                "gender": gd if isinstance(gd, str) else ""}

    form = {
        "a": _form_person(inp.get("person_a")),
        "b": _form_person(inp.get("person_b")),
    }

    return {
        "form": form,
        "a": _pair_person_view(ps["a"], ov["a"], gaps_detail["a_surface_gaps"]),
        "b": _pair_person_view(ps["b"], ov["b"], gaps_detail["b_surface_gaps"]),
        "relations": {
            "temp": cp["temp_relation"], "hum": cp["hum_relation"],
            "tempGap": cp["temp_gap"], "humGap": cp["hum_gap"],
        },
        "overlap": {
            "referenceDate": ov["reference_date"], "windowEndDate": ov["window_end_date"],
            "within": ov["within_18m_switch"], "minGapDays": ov["min_gap_days"],
            "nearest": None if not nearest else {
                "aSwitchDate": nearest["a_switch_date"], "aGanzhi": nearest["a_ganzhi"],
                "bSwitchDate": nearest["b_switch_date"], "bGanzhi": nearest["b_ganzhi"],
                "gapDays": nearest["gap_days"],
            },
        },
        "timeline": receipt["yearly_timeline"],
        "shared": receipt["shared_surface_gaps"],
        "timelineNote": _timeline_note(ov),
    }


def build_pair_payload(input_dict: dict) -> dict:
    """2인 타이밍 궁합 API 응답. 입력 검증 오류(InputValidationError)는 호출자(server)가 처리한다."""
    receipt = calculate_pair_timing(input_dict)
    if not receipt.get("ok"):
        return {
            "ok": False, "engine_version": receipt.get("engine_version", ENGINE_VERSION),
            "status": receipt.get("status", "error"), "error": receipt.get("error"),
            "receipt": receipt,
        }
    view = build_pair_view(receipt, input_dict)
    return _saju_josa.fix_obj({
        "ok": True, "engine_version": receipt.get("engine_version", ENGINE_VERSION),
        "engine_base_version": receipt.get("engine_base_version", ENGINE_BASE_VERSION),
        "view": view,
        "pair_summary": build_pair_summary(receipt),
        "pair_cards": build_pair_cards_from_receipt(receipt),
        "pair_chemistry": build_pair_chemistry(receipt),
        "flow_narrative": build_pair_flow_narratives(receipt),
        "receipt": receipt,
    })


def build_child_payload(input_dict: dict) -> dict:
    """'우리 아이 날씨' — 아이 원국(+선택 부모 원국)을 계산해 동화 톤 풀이를 돌려준다.

    v0.5.5.13 — 부모 두 명 입력(어머니 mother · 아버지 father)을 받아 각각의 부모-자녀 케미와
    「우리 가족 날씨」(부모 두 명 + 아이 3인)를 함께 돌려준다. 기존 단일 parent 는 그대로 지원(하위 호환).
    """
    if not isinstance(input_dict, dict):
        raise InputValidationError("INVALID_INPUT", "입력은 JSON 객체(dict)여야 합니다.", None)
    allowed = ("child", "parent", "mother", "father")
    unknown = sorted(set(input_dict) - set(allowed))
    if unknown:
        raise InputValidationError(
            "UNKNOWN_FIELD_REJECTED",
            "허용되지 않은 입력 필드가 있습니다: " + ", ".join(unknown) + ". child(필수)와 parent·mother·father(선택)만 받습니다.",
            None, {"unknown_fields": unknown, "allowed_fields": list(allowed)},
        )
    child_in = input_dict.get("child")
    if not isinstance(child_in, dict):
        raise InputValidationError("MISSING_FIELD", "child 객체가 필요합니다(아이 생년월일시·성별·출생지).", "child")
    child_payload = build_chart_payload(child_in)
    if not child_payload.get("ok"):
        return child_payload
    parent_in = input_dict.get("parent")
    parent_payload = None
    parent_chem = None
    if parent_in is not None:
        if not isinstance(parent_in, dict):
            raise InputValidationError("INVALID_INPUT", "parent는 생년월일시·성별·출생지 객체여야 합니다.", "parent")
        parent_payload = build_chart_payload(parent_in)
        if not parent_payload.get("ok"):
            return parent_payload
        parent_chem = build_parent_child_chemistry(child_payload["receipt"], parent_payload["receipt"])

    parents_out = {}
    chem_by_role = {}
    parent_weather = {}
    for role, _default_gender in (("mother", "F"), ("father", "M")):
        pin = input_dict.get(role)
        if pin is None:
            parents_out[role] = None
            chem_by_role[role] = None
            continue
        if not isinstance(pin, dict):
            raise InputValidationError("INVALID_INPUT", "%s는 생년월일시·성별·출생지 객체여야 합니다." % role, role)
        pdata = dict(pin)
        if not pdata.get("gender"):
            pdata["gender"] = _default_gender
        ppayload = build_chart_payload(pdata)
        if not ppayload.get("ok"):
            return ppayload
        cw = ppayload.get("child_weather") or build_child_weather(ppayload["receipt"])
        parents_out[role] = {"role": role, "label": "어머니" if role == "mother" else "아버지", "child_weather": cw}
        parent_weather[role] = (ppayload["receipt"], cw)
        chem_by_role[role] = build_parent_child_chemistry(child_payload["receipt"], ppayload["receipt"])

    family_weather = None
    if parent_weather.get("mother") and parent_weather.get("father"):
        family_weather = build_family_weather(child_payload["receipt"], parent_weather["mother"][0], parent_weather["father"][0])

    return _saju_josa.fix_obj({
        "ok": True, "engine_version": child_payload.get("engine_version", ENGINE_VERSION),
        "engine_base_version": ENGINE_BASE_VERSION,
        "child": child_payload,
        "child_weather": child_payload.get("child_weather") or build_child_weather(child_payload["receipt"]),
        "parent_child": parent_chem,
        "parent_child_mother": chem_by_role.get("mother"),
        "parent_child_father": chem_by_role.get("father"),
        "parents": parents_out,
        "family_weather": family_weather,
        "parent": None if parent_payload is None else {
            "view": parent_payload.get("view") or {},
            "modern": parent_payload.get("modern") or {},
            "child_weather": parent_payload.get("child_weather") or build_child_weather(parent_payload["receipt"]),
        },
        "privacy": {
            "store": "local_only",
            "note": "입력한 정보는 내 기기에만 저장되며(삭제 가능), 주민등록번호·연락처는 받지 않아요.",
            "allowed_fields": ["nickname/name(선택)", "birth_date", "calendar", "is_leap_month", "birth_time", "gender"],
        },
    })
