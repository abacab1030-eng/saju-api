# -*- coding: utf-8 -*-
"""4겹 누적 판정 — 원국(겉+속) → 대운 → 세운 → 절기 월운."""
from datetime import timedelta

from . import calendar_kr as ck
from .constants import (
    BRANCHES, BRANCH_ELEMENT, BRANCH_CLIMATE, ELEM_HUM_DELTA, ELEM_TEMP_DELTA, HIDDEN_STEMS,
    LAYER_SCALE, ROLE_WEIGHT, SOIL_HUM_DELTA, SOIL_TEMP_DELTA, STEMS, STEM_ELEMENT, ten_god, ten_god_group,
)
from .daeun import daeun_at
from .interactions import awakened_hidden_stems, layer_interactions
from .johu import hum_label, temp_label


def build_lock_list(pillars_block: dict, hidden_block: dict) -> dict:
    names = [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]
    locked_chars = []
    visible = {}
    hidden_map = {}
    for p in names:
        gz = pillars_block[p]["ganzhi"]
        visible[p] = gz
        for ch in gz:
            if ch not in locked_chars:
                locked_chars.append(ch)
        hs = [h["stem"] for h in hidden_block["by_pillar"][p]["hidden"]]
        hidden_map[p] = {"branch": pillars_block[p]["branch"], "hidden": hs}
        for ch in hs:
            if ch not in locked_chars:
                locked_chars.append(ch)
    return {
        "겉글자": visible,
        "원국_간지": [pillars_block[p]["ganzhi"] for p in names],
        "지지_지장간": hidden_map,
        "잠금_글자_전체": locked_chars,
        "글자_수": len(locked_chars),
        "규칙": "원국 8자(또는 6자) + 지지 지장간에 없는 글자를 다음 질문·다음 해에 갑자기 '있다'고 지어내는 것 금지(§12 규칙 1).",
    }


def climate_contribution(gz: str, scale: float) -> dict:
    stem, branch = gz[0], gz[1]
    dt = 0.0
    dh = 0.0
    parts = []
    el_s = STEM_ELEMENT[stem]
    st_t, st_h = ELEM_TEMP_DELTA[el_s] * scale, ELEM_HUM_DELTA[el_s] * scale
    dt += st_t
    dh += st_h
    parts.append({"char": stem, "source": "천간", "element": el_s, "temp": round(st_t, 3), "hum": round(st_h, 3)})
    for hstem, role, _ in HIDDEN_STEMS[branch]:
        el = STEM_ELEMENT[hstem]
        w = ROLE_WEIGHT[role] * scale
        t, h = ELEM_TEMP_DELTA[el] * w, ELEM_HUM_DELTA[el] * w
        dt += t
        dh += h
        parts.append({"char": hstem, "source": "지장간", "role": role, "element": el, "temp": round(t, 3), "hum": round(h, 3)})
    soil_t = SOIL_TEMP_DELTA.get(branch, 0.0) * scale
    soil_h = SOIL_HUM_DELTA.get(branch, 0.0) * scale
    dt += soil_t
    dh += soil_h
    if soil_t or soil_h:
        parts.append({"char": branch, "source": "사계토", "temp": soil_t, "hum": soil_h})
    return {"ganzhi": gz, "scale": scale, "temp_delta": round(dt, 2), "hum_delta": round(dh, 2), "parts": parts}


def _layer_delta_summary(base_temp, base_hum, contrib):
    t = round(base_temp + contrib["temp_delta"], 2)
    h = round(base_hum + contrib["hum_delta"], 2)
    return {"temp_score": t, "hum_score": h, "temp_label": temp_label(t), "hum_label": hum_label(h),
            "state_label": f"온도 {temp_label(t)} · 습도 {hum_label(h)}"}


def _direction_vs_natal(natal_climate: dict, cum_temp: float, cum_hum: float) -> dict:
    nt, nh = natal_climate["temp_score"], natal_climate["hum_score"]
    ti, hi = abs(nt) / 4.2, abs(nh) / 3.4
    dt = cum_temp - nt
    dh = cum_hum - nh
    if ti >= hi:
        if nt < 0:
            if dt >= 0.6:
                return {"direction": "해소 방향(暖 쪽 완화)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2), "reason": f"타고난 여덟 글자가 추운 쪽 기준 대비 온도 {dt:+.2f} — 불·따뜻함 기운이 들어와 추위가 풀린다"}
            if dt <= -0.6:
                return {"direction": "심화 방향(더 寒)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2), "reason": f"타고난 여덟 글자가 추운 쪽 기준 대비 온도 {dt:+.2f} — 물·차가움 기운이 들어와 추위가 깊어진다"}
        elif nt > 0:
            if dt <= -0.6:
                return {"direction": "해소 방향(水·冷 쪽 완화)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2), "reason": f"원국 暖 기준선 대비 온도 {dt:+.2f} — 水·冷 기운 유입으로 열기 완화"}
            if dt >= 0.6:
                return {"direction": "심화 방향(더 熱·燥)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2), "reason": f"원국 暖 기준선 대비 온도 {dt:+.2f} — 火·燥 기운 유입으로 열기 심화"}
    else:
        if nh < 0:
            if dh >= 0.5:
                return {"direction": "해소 방향(濕 쪽 완화)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2), "reason": f"타고난 여덟 글자가 건조한 쪽 기준 대비 습도 {dh:+.2f} — 물·습한 흙 기운이 들어와 건조함이 풀린다"}
            if dh <= -0.5:
                return {"direction": "심화 방향(더 燥)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2), "reason": f"타고난 여덟 글자가 건조한 쪽 기준 대비 습도 {dh:+.2f} — 불·마른 흙 기운이 들어와 건조함이 깊어진다"}
        elif nh > 0:
            if dh <= -0.5:
                return {"direction": "해소 방향(燥 쪽 완화)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2), "reason": f"원국 濕 기준선 대비 습도 {dh:+.2f} — 燥土·火 유입으로 과습 완화"}
            if dh >= 0.5:
                return {"direction": "심화 방향(더 濕)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2), "reason": f"원국 濕 기준선 대비 습도 {dh:+.2f} — 水·濕土 유입으로 습기 심화"}
    return {"direction": "중립(기준선 대비 큰 변화 없음)", "delta_temp": round(dt, 2), "delta_hum": round(dh, 2),
            "reason": f"원국 기준선 대비 온도 {dt:+.2f}, 습도 {dh:+.2f} — 방향 전환이라 보기 어려움"}


def _layer_decision_axis(gz: str, day_stem: str, johu_letters: list) -> list:
    """운(간지)이 결단 축(관살·丙·甲·조후 필요 글자)을 공급하는지."""
    out = []
    chars = [("천간", gz[0])] + [("지장간", s) for s, _, _ in HIDDEN_STEMS[gz[1]]]
    for src, ch in chars:
        tg = ten_god(day_stem, ch)
        if tg in ("정관", "편관"):
            out.append({"source": src, "char": ch, "reason": f"관성({tg})"})
        elif ch in ("丙", "甲"):
            out.append({"source": src, "char": ch, "reason": f"실행 축 글자 {ch}"})
        elif ch in johu_letters:
            out.append({"source": src, "char": ch, "reason": f"조후 필요 글자 {ch}"})
    # 중복 제거(글자 기준)
    uniq = []
    seen = set()
    for x in out:
        if x["char"] in seen:
            continue
        seen.add(x["char"])
        uniq.append(x)
    return uniq


def build_cumulative(normalized: dict, time_resolution: dict, pillars_block: dict, hidden_block: dict,
                     inter_block: dict, johu_lookup: dict, johu_climate: dict, conditions: dict,
                     eokbu_res: dict, gyeok_res: dict, daeun_block: dict, raw: dict, warnings_block: dict,
                     exit_block: dict, counterweight_block: dict) -> dict:
    names = [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]
    natal_branches = [pillars_block[p]["branch"] for p in names]
    natal_stems = [pillars_block[p]["stem"] for p in names]
    day_stem = pillars_block["day_master"]["stem"]
    need_letters = johu_lookup["need_letters"]
    eokbu_strong = eokbu_res["strength"] in ("신강", "태강")
    potential = hidden_block["potential_factors"]
    lock_list = build_lock_list(pillars_block, hidden_block)
    entries = normalized["target_range"]["entries"]
    target_mode = normalized["target_range"]["mode"]

    natal_temp = johu_climate["temp_score"]
    natal_hum = johu_climate["hum_score"]
    warning_codes = [w["code"] for w in warnings_block["triggered"]]

    queries = []
    prev_state = {"target": "원국(기준선)", "temp_score": natal_temp, "hum_score": natal_hum,
                  "temp_label": johu_climate["temp_label"], "hum_label": johu_climate["hum_label"]}

    for (y, m) in entries:
        win = ck.jieqi_month_window(y, m)
        mid = win["start_utc"] + (win["end_utc"] - win["start_utc"]) / 2
        _custom = normalized.get("location_custom")
        _off = ck.offset_at_utc_custom(mid, _custom) if _custom else ck.offset_at_utc(mid, normalized["location"])
        mid_local = mid + timedelta(seconds=_off)
        solar_year = ck.solar_year_of(mid)
        seun_gz = ck.seun_ganzhi(solar_year)
        wolun_gz = ck.wolun_ganzhi(seun_gz[0], win["branch"])

        # 대운
        da = daeun_at(daeun_block, mid_local.date())
        daeun_pillar = da.get("pillar")
        daeun_applied = daeun_pillar is not None

        # 누적 기후
        t2, h2 = natal_temp, natal_hum
        layers_climate = {"1_원국": {"temp_score": natal_temp, "hum_score": natal_hum,
                                     "temp_label": johu_climate["temp_label"], "hum_label": johu_climate["hum_label"]}}
        combined_branches = list(natal_branches)
        combined_stems = list(natal_stems)

        layer_outputs = {}

        if daeun_applied:
            dgz = daeun_pillar["ganzhi"]
            c = climate_contribution(dgz, LAYER_SCALE["대운"])
            t2 = round(t2 + c["temp_delta"], 2)
            h2 = round(h2 + c["hum_delta"], 2)
            layer_outputs["2_대운"] = {
                "applied": True, "status": da["status"], "index": daeun_pillar["index"], "ganzhi": dgz,
                "start_date": daeun_pillar["start_date"], "end_date": daeun_pillar["end_date"],
                "climate_tag": daeun_pillar["climate_tag"], "branch_season": daeun_pillar["branch_season"],
                "contribution": c,
                "cumulative_climate": {"temp_score": t2, "hum_score": h2, "state_label": f"온도 {temp_label(t2)} · 습도 {hum_label(h2)}"},
                "interactions": layer_interactions(dgz, combined_branches, combined_stems),
                "awakened_hidden_stems": awakened_hidden_stems(potential, dgz, combined_branches, need_letters, eokbu_strong),
                "decision_axis_supplied": _layer_decision_axis(dgz, day_stem, need_letters),
            }
            combined_branches.append(dgz[1])
            combined_stems.append(dgz[0])
        else:
            layer_outputs["2_대운"] = {"applied": False, "status": da["status"], "ganzhi": None,
                                       "note": "해당 조회월은 대운 재임 구간 밖 — 원국+세운+월운으로 누적(대운 생략, 임의 배지 없음)"}

        layers_climate["2_대운"] = {"temp_score": t2, "hum_score": h2, "temp_label": temp_label(t2), "hum_label": hum_label(h2)}
        t3, h3 = t2, h2
        c3 = climate_contribution(seun_gz, LAYER_SCALE["세운"])
        t3 = round(t3 + c3["temp_delta"], 2)
        h3 = round(h3 + c3["hum_delta"], 2)
        layer_outputs["3_세운"] = {
            "applied": True, "solar_year": solar_year, "ganzhi": seun_gz,
            "contribution": c3,
            "cumulative_climate": {"temp_score": t3, "hum_score": h3, "state_label": f"온도 {temp_label(t3)} · 습도 {hum_label(h3)}"},
            "interactions": layer_interactions(seun_gz, combined_branches, combined_stems),
            "awakened_hidden_stems": awakened_hidden_stems(potential, seun_gz, combined_branches, need_letters, eokbu_strong),
            "decision_axis_supplied": _layer_decision_axis(seun_gz, day_stem, need_letters),
        }
        combined_branches.append(seun_gz[1])
        combined_stems.append(seun_gz[0])
        layers_climate["3_세운"] = {"temp_score": t3, "hum_score": h3, "temp_label": temp_label(t3), "hum_label": hum_label(h3)}

        t4, h4 = t3, h3
        c4 = climate_contribution(wolun_gz, LAYER_SCALE["월운"])
        t4 = round(t4 + c4["temp_delta"], 2)
        h4 = round(h4 + c4["hum_delta"], 2)
        layer_outputs["4_절기월운"] = {
            "applied": True, "target": f"{y:04d}-{m:02d}", "jieqi_name": win["jieqi_name"], "branch": win["branch"],
            "window_utc": {"start": win["start_utc"].strftime("%Y-%m-%d %H:%M:%S"), "end": win["end_utc"].strftime("%Y-%m-%d %H:%M:%S"),
                           "end_approx": win["end_approx"]},
            "ganzhi": wolun_gz,
            "contribution": c4,
            "cumulative_climate": {"temp_score": t4, "hum_score": h4, "state_label": f"온도 {temp_label(t4)} · 습도 {hum_label(h4)}"},
            "interactions": layer_interactions(wolun_gz, combined_branches, combined_stems),
            "awakened_hidden_stems": awakened_hidden_stems(potential, wolun_gz, combined_branches, need_letters, eokbu_strong),
            "decision_axis_supplied": _layer_decision_axis(wolun_gz, day_stem, need_letters),
        }
        combined_stems.append(wolun_gz[0])
        layers_climate["4_절기월운"] = {"temp_score": t4, "hum_score": h4, "temp_label": temp_label(t4), "hum_label": hum_label(h4)}

        direction = _direction_vs_natal(johu_climate, t4, h4)
        extreme_after = (t4 <= -4.0 or t4 >= 4.0 or h4 <= -4.0 or h4 >= 4.0)
        all_awakened = []
        for lname in ("2_대운", "3_세운", "4_절기월운"):
            for aw in layer_outputs[lname].get("awakened_hidden_stems", []):
                all_awakened.append({"layer": lname, **aw})
        axis_supply = []
        for lname in ("2_대운", "3_세운", "4_절기월운"):
            for x in layer_outputs[lname].get("decision_axis_supplied", []):
                axis_supply.append({"layer": lname, "ganzhi": layer_outputs[lname].get("ganzhi"), **x})

        # 현재 층의 경고 상태: 식신생재 경고가 원국에서 켜졌고 운이 결단 축을 공급하면 해소 가능 표시
        layer_warn = []
        if "SIKSIN_SAENGJAE_DECISION_AXIS_DEFICIENT" in warning_codes:
            if axis_supply:
                layer_warn.append({"code": "SIKSIN_SAENGJAE_DECISION_AXIS_SUPPLIED_BY_LAYER", "status": "경고 유지·운에서 결단 축 유입",
                                   "note": "원국 결핍 경고는 유지하되 이 운에서 결단 축(" + ", ".join(sorted({x['char'] for x in axis_supply})) + ")이 들어와 실행 전환 가능성"})
            else:
                layer_warn.append({"code": "SIKSIN_SAENGJAE_DECISION_AXIS_DEFICIENT", "status": "경고 유지",
                                   "note": "이 운에서도 결단 축 유입 없음 — 계산 과다·관망 지연 경고 유지"})

        final = {
            "climate_after_4_layers": {
                "temp_score": t4, "hum_score": h4, "temp_label": temp_label(t4), "hum_label": hum_label(h4),
                "state_label": f"온도 {temp_label(t4)} · 습도 {hum_label(h4)}",
                "direction_vs_natal": direction,
                "johu_priority_filter_active": extreme_after,
            },
            "johu_priority_filter_active": extreme_after,
            "natal_axes_unchanged": {
                "johu_need_letters": need_letters,
                "eokbu_strength": eokbu_res["strength"],
                "gyeokguk_structure": gyeok_res["structure_name"],
                "note": "운은 원국 3축을 덮어쓰지 않는다 — 원국 3축 위에 4겹 상태를 누적해 방향만 판정.",
            },
            "awakened_hidden_stems": all_awakened,
            "decision_axis_supplied": axis_supply,
            "layer_warnings": layer_warn,
            "counterweight": counterweight_block["line"],
            "exit_structure_type": exit_block["type"],
            "continuity": {
                "previous_target": prev_state["target"],
                "previous_state": prev_state,
                "note": "연속성 강제(§12 규칙 2): 직전 조회월의 누적 상태를 이어받아 판정 — 해당 연·월 단독 해석 금지.",
            },
        }
        queries.append({
            "target": f"{y:04d}-{m:02d}",
            "jieqi_month": {"branch": win["branch"], "jieqi_name": win["jieqi_name"], "term_no": win["term_no"],
                            "start_utc": win["start_utc"].strftime("%Y-%m-%d %H:%M:%S"),
                            "end_utc": win["end_utc"].strftime("%Y-%m-%d %H:%M:%S"),
                            "note": f"{y}년 {m}월에 節이 시작하는 절기 월(관례: 1월=丑월 … 12월=子월)"},
            "seun": {"solar_year": solar_year, "ganzhi": seun_gz, "stem": seun_gz[0], "branch": seun_gz[1],
                     "branch_element": BRANCH_ELEMENT[seun_gz[1]], "branch_climate_tag": BRANCH_CLIMATE[seun_gz[1]]["tag"]},
            "wolun": {"ganzhi": wolun_gz, "stem": wolun_gz[0], "branch": wolun_gz[1],
                      "branch_element": BRANCH_ELEMENT[wolun_gz[1]], "branch_climate_tag": BRANCH_CLIMATE[wolun_gz[1]]["tag"]},
            "daeun": {"status": da["status"], "index": daeun_pillar["index"] if daeun_applied else None,
                      "ganzhi": daeun_pillar["ganzhi"] if daeun_applied else None,
                      "start_date": daeun_pillar["start_date"] if daeun_applied else None,
                      "end_date": daeun_pillar["end_date"] if daeun_applied else None},
            "layers": {
                "1_원국": {"summary": "원국 잠금 목록 + 원국 3축·기후 기준선(상위 필드와 동일)",
                           "climate": layers_climate["1_원국"]},
                "2_대운": layer_outputs["2_대운"],
                "3_세운": layer_outputs["3_세운"],
                "4_절기월운": layer_outputs["4_절기월운"],
            },
            "cumulative_climate_by_layer": layers_climate,
            "final_judgment": final,
        })
        prev_state = {"target": f"{y:04d}-{m:02d}", "temp_score": t4, "hum_score": h4,
                      "temp_label": temp_label(t4), "hum_label": hum_label(h4)}

    return {
        "rules_applied": {
            "반합_불인정": True,
            "형·해_배제": True,
            "고지_충_신중론": "四庫 沖은 身旺·조건 충족 시에만 잠재 발현 참고(발복 단정 금지)",
            "食神生財_결단_축_결핍_경고": True,
            "교운기_임의_가중치": "없음(폐기) — 교운기에 어떤 배지·배수도 붙이지 않음",
            "사연_0퍼센트": "입력은 명리 필드만 사용. 사연·메모·질문 텍스트 미사용.",
        },
        "layer1_natal": {
            "원국_잠금_목록": lock_list,
            "climate": {"temp_score": natal_temp, "hum_score": natal_hum,
                        "temp_label": johu_climate["temp_label"], "hum_label": johu_climate["hum_label"],
                        "state_label": johu_climate["state_label"], "extreme": johu_climate["extreme"]},
            "three_axes": {
                "johu": f"{johu_lookup['need_raw']} (일간 {johu_lookup['day_stem']}·월지 {johu_lookup['month_branch']})",
                "eokbu": f"{eokbu_res['strength']} ({eokbu_res['support_ratio'] * 100:.1f}%) — 용신 오행 {eokbu_res['yong_elements']}",
                "gyeokguk": f"{gyeok_res['structure_name']} — {gyeok_res['success_factors']}",
            },
            "exit_structure_type": exit_block["type"],
            "counterweight": counterweight_block["line"],
            "warnings_triggered": warning_codes,
            "unknown_time": (not raw.get("time_known", True)),
        },
        "target_range": {"mode": target_mode, "description": normalized["target_range"]["description"],
                         "months": [f"{y:04d}-{m:02d}" for y, m in entries]},
        "queries": queries,
    }
