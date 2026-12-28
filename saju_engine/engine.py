# -*- coding: utf-8 -*-
"""사주 계산 엔진 v0.3 공개 API — `calculate(input_dict)` → 계산 근거표(영수증) JSON(dict).

v0.1 객관 확정층(만세력 천문·표준시·서머타임·진태양시·지장간·궁통보감 120조후 표), v0.2-core 명세 §4-1의
객관 원국 연결 계산기(climate 단순 덧셈 보정·root_map·flow_relations·cycle_balance·element_flags·stats_schema — v0.5.5.5부터 chart_signature 폐지),
v0.2-core-r2 보정 4건(10대운 확장·해외 출생지 직접 입력·진태양시 기본 유지 확인·예외 플래그 해석 주의 메모)을
그대로 유지하고, v0.3에서 타이밍 궁합 모듈(pair_timing.py)·무료 웹 UI 시안(web/)·Firestore 규칙 초안을 더한다.
"""
import hashlib
import json

from .analysis import compute_counterweight, compute_exit_structure, compute_warnings
from .cumulative import build_cumulative
from .cycle_balance import build_cycle_balance
from .daeun import compute_daeun
from .element_flags import build_element_flags
from .eokbu import compute_eokbu
from .flow_relations import build_flow_relations
from .flag_notes import FLAG_INTERPRETATION_NOTES, INTERPRETATION_RULE, notes_for
from .gyeokguk import compute_gyeokguk, synthesize_three_axes
from .hidden_stems import build_hidden_analysis
from .interactions import branch_interactions, stem_interactions
from .johu import lookup_johu, natal_climate, structure_conditions, visible_stems
from .johu_chain import evaluate as evaluate_johu_chain
from .pillars import resolve_birth
from .root_map import build_root_map
from .stats_schema import build_stats_schema
from .validation import InputValidationError, normalize_input

ENGINE_VERSION = "v0.3"
ENGINE_BASE_VERSION = "v0.2-core-r2"  # 호환 상수: v0.3 계산 규칙의 기준 버전(v0.2-core-r2 규칙 그대로)

SOURCES = {
    "johu_table": "궁통보감 120조후 기준표 — 궁통보감(난강망) 120조후 기준표 정리본 (2026-12-22 검수·교정 완료본, 원문 우선, 표기 갈림 14칸 민감 표시)",
    "engine_notes": "0-saju-engine-notes.md (§15 기본 판정 스위치, §16 오류 교정 6건, §17 MVP 명세)",
    "hidden_stems": "2-hidden-stems-and-priority-rules.md — 현대 통설 30일 표(午=丙10·己9·丁11), 월률분야 사령은 월지에만",
    "daeun_tests": "3-daeun-curve-and-astro-tests.md — 월지×순/역행 곡선, 판본 대조 14칸, T-01~T-20",
    "solar_terms": "sajuguide 공개 CSV solar-terms-korea-1900-2100.csv (UTC, 분 단위) 내장. 천문 계산값이며 KASI 역서 원문 대조는 하지 않음 — 출처 간 ±1분 차이 가능, ±1분 경계는 경계 주의 플래그",
    "lunar": "korean_lunar_calendar 패키지가 vendoring한 KARI 계열 KOREAN_LUNAR_DATA(1000~2050)를 내장 vendoring — 런타임 외부 패키지 불필요. 검증 범위 1900~2050, 500건 무작위 왕복 대조 완료",
    "korean_time": "한국 표준시 변경 4회·서머타임 12회 — 국가기록원·KISTI·IANA tzdb Asia/Seoul 전사(3-daeun-curve §3). 1954-03-21 법령/IANA 불일치와 1950 종료일 표기 차이는 후보 병기",
    "equation_of_time": "NOAA/Spencer 근사식 (±약 30초). 기본 옵션 미적용(경도 보정만 진태양시), options.equation_of_time=true로 비교 가능",
    "external_ephemeris": "사용하지 않음 — 절기·음력 모두 내장 데이터(1900~2100 절기, 1000~2050 음력). 범위 밖 입력은 추정하지 않고 입력 오류로 거부",
    "v02_core_spec": "0-wonkuk-gyeol-v02-spec.md §4-1 (2026-12-22) — climate 단순 덧셈 보정, root_map, flow_relations, cycle_balance, element_flags, stats_schema(ox_feedback_slot·stats_schema 항목만) — chart_signature는 v0.5.5.5에서 폐지. 검증 전 사람말 패턴 6종·가치 판정·대운 자동 길신화는 코드화 보류",
    "r2_overseas_input": "v0.2-core-r2 해외 출생 직접 입력 — utc_offset_minutes·dst_minutes·longitude_deg·latitude_deg·timezone(IANA). timezone은 표준 라이브러리 zoneinfo(시스템 tzdata) 사용, 미설치/미사용 환경은 명시 오프셋으로 fallback. 절기·음력·EoT 계산은 기존 내장 데이터 그대로",
    "r2_daeun": "v0.2-core-r2 대운 기본 10대운(약 100세) — v0.2-core 8대운(약 80세)에서 확장. 1~8대운 값은 불변(회귀 테스트 tests/golden_v02_core_daeun8.json 대조)",
    "r2_flag_caution": "NO_WEALTH_TOTAL(원국 재성 0개)을 '재물 부족'으로, LIGHT_ROOT_ONLY(輕根)를 '현실 주도권 약함'으로 직결하지 않는다 — element_flags/root_map interpretation_notes·ruleset에 보존",
    "v03_pair_timing": "v0.3 명세 A — saju_engine/pair_timing.py. 두 원국의 기후 부호(temp/hum)·대운 교운 시기·연도별 대운+세운 temp_shift 방향·겉 천간 십신 결핍 교집합만 계산. 점수·길흉 단정 없음, 비명리 필드 거부 유지",
    "v03_web_and_db": "v0.3 명세 B — web/index.html 정적 UI 시안(샘플 데이터 기반, API 연동 자리 표시) + web/firestore.rules 초안(saju_feedback 비로그인 create 전용·허용 키만, 개인정보 필드 0개)",
}


def canonical_json(obj) -> str:
    """결정론 직렬화 — 동일 입력 100회 실행 시 바이트 완전 동일."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def receipt_sha256(receipt: dict) -> str:
    return hashlib.sha256(canonical_json(receipt).encode("utf-8")).hexdigest()


def _confidence(tres: dict, pillars: dict, raw: dict, johu_lookup: dict, climate: dict) -> dict:
    reasons = []
    level = "높음"
    if not raw.get("time_known", True):
        level = "보통(시지 미상 3주)"
        reasons.append("시지 미상: 3주 6자 기준, 시주 궁성·전체 오행·신강신약·조후 최종 확정 유보")
    bflags = [b for b in tres.get("boundary_flags", []) if b.get("code") != "TIME_UNKNOWN_3PILLAR"]
    if bflags:
        if level.startswith("높음"):
            level = "낮음(경계 주의)"
        else:
            level = "낮음(시지 미상 + 경계 주의)"
        reasons.append("경계·불확실 플래그 " + str(len(bflags)) + "건: " + ", ".join(sorted({b["code"] for b in bflags})))
    if johu_lookup["sensitive_cell"]:
        if level == "높음":
            level = "보통(표 민감 칸)"
        reasons.append(f"조후 기준표 표 민감 칸({johu_lookup['cell_key']}, #{johu_lookup['sensitive_no']}) — 판본에 따라 先後가 갈림")
    if climate["extreme"]:
        reasons.append("원국 한난조습 극단 — 조후 1순위 생존 필터")
    if not reasons:
        reasons.append("경계·민감 칸 없음, 4주 확정")
    return {"level": level, "reasons": reasons}


def _build_boundary_flags(tres: dict, hidden: dict, johu_lookup: dict, conditions: dict) -> list:
    flags = list(tres.get("boundary_flags", []))
    if johu_lookup["sensitive_cell"]:
        flags.append({
            "code": "JOHU_SENSITIVE_CELL",
            "level": "표 민감 칸",
            "message": f"궁통보감 {johu_lookup['cell_key']}칸은 표기 갈림 14칸 중 #{johu_lookup['sensitive_no']} — 채택: {johu_lookup['sensitive_detail']['adopted_original']} / 다른 표기: {johu_lookup['sensitive_detail']['other_editions']}",
        })
    if hidden["sensitive_branches"]:
        flags.append({
            "code": "HIDDEN_STEM_TABLE_SENSITIVE",
            "level": "표 민감 칸",
            "message": "지장간 표 민감 지지: " + "; ".join(f"{x['pillar']} {x['branch']}({x['issue']})" for x in hidden["sensitive_branches"]),
        })
    for c in conditions["matched"]:
        if c["id"] in ("W-01", "W-02", "W-03", "S-01", "S-02", "S-03"):
            flags.append({"code": "JOHU_BRANCH_CONDITION_" + c["id"], "level": "분기 후보",
                          "message": f"{c['id']} {c['title']} — {c['note']}"})
    return flags


def _invalid_time_receipt(normalized: dict, res: dict) -> dict:
    tres = res["time_resolution"]
    if normalized.get("location_custom"):
        msg = "timezone 기준 현지 시계에 존재하지 않는 시각입니다(서머타임 시작 점프). 자동 변환하지 않습니다 — 원 기록 확인 필요."
    else:
        msg = "당시 한국 시계에 존재하지 않는 시각입니다(서머타임 시작 또는 표준시 전환 점프). 자동 변환하지 않습니다 — 원 기록 확인 필요."
    return {
        "engine_version": ENGINE_VERSION,
        "ok": False,
        "status": "invalid_time",
        "input": tres["input"],
        "error": {
            "code": "NONEXISTENT_LOCAL_TIME",
            "message": msg,
            "first_valid_after_input": tres.get("first_valid_after_input"),
        },
        "time_resolution": tres,
        "pillars": None,
        "root_map": None,
        "flow_relations": None,
        "cycle_balance": None,
        "element_flags": None,
        "stats_schema": None,
        "flags": {
            "confidence": {"level": "낮음(입력 오류)", "reasons": ["존재하지 않는 시각 — 계산 미수행"]},
            "boundary": tres.get("boundary_flags", []),
        },
        "flag_interpretation_notes": notes_for(),
    }


def calculate(data: dict) -> dict:
    """명리 계산 전용 엄격 입력 → 계산 근거표(영수증) dict. 허용 외 필드는 InputValidationError."""
    normalized = normalize_input(data)
    res = resolve_birth(normalized)
    if res["pillars"] is None:
        return _invalid_time_receipt(normalized, res)

    pillars = res["pillars"]
    raw = res["raw"]
    tres = res["time_resolution"]
    names = [p for p in ("year", "month", "day", "hour") if pillars.get(p)]

    hidden = build_hidden_analysis(pillars, raw["utc_primary"], raw["jie_start_utc"], raw["time_known"])
    inter = branch_interactions([(p, pillars[p]["branch"]) for p in names])
    inter["천간_합_참고"] = stem_interactions([pillars[p]["stem"] for p in names])
    jl = lookup_johu(pillars)
    climate = natal_climate(pillars, jl)
    conditions = structure_conditions(pillars, hidden, inter, jl)
    eokbu = compute_eokbu(pillars, hidden, jl)
    gyeok = compute_gyeokguk(pillars, hidden)
    axes = synthesize_three_axes(jl, climate, conditions, eokbu, gyeok)
    exit_struct = compute_exit_structure(pillars, hidden, jl, conditions, eokbu, gyeok)
    counter = compute_counterweight(pillars, jl, climate, eokbu)
    warnings = compute_warnings(pillars, hidden, jl, climate, conditions, eokbu, gyeok, raw["time_known"])
    # v0.2-core 객관 원국 연결 계산기 (명세 §4-1) — 판정 문장 없음, 좌표·그래프 JSON만
    root_map = build_root_map(pillars, hidden)
    flow_relations = build_flow_relations(pillars)
    cycle_balance = build_cycle_balance(pillars)
    element_flags = build_element_flags(pillars, root_map, climate["correction"])
    stats_schema = build_stats_schema(pillars, normalized["gender"])
    daeun = compute_daeun(pillars, raw, normalized["gender"], inter, normalized["solar_date"], normalized["options"]["daeun_decades"])
    if not raw["time_known"] and pillars.get("unknown_time_3tier"):
        ut = pillars["unknown_time_3tier"]
        ut["confirmed"]["daeun_branch_sequence"] = [p["branch"] for p in daeun["pillars"]]
        ut["confirmed"]["daeun_ganzhi_sequence"] = [p["ganzhi"] for p in daeun["pillars"]]
        if daeun["climate_curve"].get("sequence_note"):
            ut["conditional"]["items"].append({
                "type": "대운 간지 순서 두 후보(절입일 출생)",
                "note": daeun["climate_curve"]["sequence_note"]["note"],
                "candidates": daeun["climate_curve"]["sequence_note"]["conditional_alternative_sequences"],
            })
        climate["provisional"] = True
        climate["provisional_note"] = "시주 미포함 3주 기준 임시 계산 — 전체 오행·신강신약·조후 최종 확정은 유보(엔진 노트 §4)"
        eokbu["provisional"] = True
        eokbu["provisional_note"] = "시주 미포함 3주 기준 임시 신강신약 — 최종 확정 유보"
        gyeok["provisional"] = True
        gyeok["provisional_note"] = "시주 미포함 3주 기준 — 시주 관여 합·투간은 유보"
        exit_struct["provisional"] = True
        exit_struct["provisional_note"] = "시지 미상 3주 기준 참고 판정 — 시지 출구는 확인되지 않음"
    cumulative = build_cumulative(normalized, tres, pillars, hidden, inter, jl, climate, conditions, eokbu, gyeok, daeun, raw, warnings, exit_struct, counter)
    johu_chain = evaluate_johu_chain(pillars, inter, jl, climate, daeun)

    boundary_flags = _build_boundary_flags(tres, hidden, jl, conditions)
    confidence = _confidence(tres, pillars, raw, jl, climate)

    receipt = {
        "engine_version": ENGINE_VERSION,
        "ok": True,
        "status": "ok",
        "input": tres["input"],
        "options": normalized["options"],
        "time_resolution": tres,
        "pillars": pillars,
        "hidden_stems": hidden,
        "daeun": daeun,
        "johu": {
            "lookup": jl,
            "natal_climate": climate,
            "structure_conditions": conditions,
        },
        "three_axes": axes,
        "interactions": inter,
        "exit_structure": exit_struct,
        "counterweight": counter,
        "warnings": warnings,
        "root_map": root_map,
        "flow_relations": flow_relations,
        "cycle_balance": cycle_balance,
        "element_flags": element_flags,
        "stats_schema": stats_schema,
        "cumulative_layers": cumulative,
        "johu_chain": johu_chain,
        "ruleset": {
            "engine_version": ENGINE_VERSION,
            "notes_s15_defaults": {
                "午_지장간_일수": "丙10·己9·丁11 (이설 丙9·己10·丁11은 표 민감 칸 병기)",
                "반합": "불인정 — 三字 全備만 局(보조 참고 플래그로만 분리)",
                "사지_고지_충": "신중론 기본 — 身旺·조건 충족 시에만 잠재 발현 참고",
                "형_해": "주 판정에서 완전 배제",
                "표준시_절입_경계": "1954-03-21 00:00~00:29, 1950-09-10 종료일 표기 차이, 절입 ±1분 → 경계 주의 플래그",
                "제외_표": "삼명통회 再考玉井·연해자평 論天干地支暗藏總訣은 기본 계산표에서 제외",
            },
            "notes_s16_corrections": {
                "사연_입력_물리_차단": "입력은 명리 필드만 허용, 허용 외 필드는 InputValidationError로 거부",
                "영수증_밖_단어_금지": "모든 출력은 원국·지장간·조후·대운·세운·월운·플래그 JSON 근거만 사용",
                "반대_무게추_1줄": "counterweight.line 의무 출력",
                "3주_과대_해석_금지": "unknown_time_3tier 확정/조건부/유보 강제",
                "식신생재_결단축_결핍_경고": "warnings.triggered 참조",
                "교운기_임의_가중치_폐기": True,
            },
            "notes_s4_1_v02_core": {
                "climate_simple_addition_correction": "johu.natal_climate.correction — 계절·연속 조열(未午戌)/한습(子亥丑) 군집 단순 덧셈 보정. 가중치·보정 내역 전부 영수증 공개",
                "root_map": "root_map — 4천간×4지지(3주 3×3) 본기(정기)·중기·여기 연결 여부 및 NO_ROOT/NO_ROOT_VIRTUAL_STEM/LIGHT_ROOT_ONLY 좌표",
                "flow_relations": "flow_relations — 8글자(3주 6글자) 간 生·泄·克·制 방향성 그래프 JSON",
                "cycle_balance": "cycle_balance — 인성→일간→식상→재성→관성 순환의 단절 지점·과다/결핍 쏠림 좌표",
                "element_flags": "element_flags — 겉/속 오행·십성 결핍·과다 플래그(NO_OFFICIAL_SURFACE·NO_SEAL_SURFACE·NO_ROOT·WEALTH_EXCESS 등)",
                "stats_schema": "stats_schema — ox_feedback_slot(빈 슬롯)만. v0.5.5.5부터 결정론적 chart_signature(가명 해시)는 생성·전송·저장하지 않음",
                "hold_not_coded": "검증 전 사람말 패턴 6종 단정 문장, 가치 판정·희망회로 문장, 대운 자동 길신화 — 검증 전까지 코드화 보류",
            },
            "notes_r2_corrections": {
                "daeun_10_decades_default": "options.daeun_decades 기본 10(약 100세) — v0.2-core 8대운(약 80세)에서 확장. 1~8대운 간지·기간·만 나이 불변, 9·10대운만 추가(옵션 1~12)",
                "overseas_birth_input": "location(한국 도시)과 배타 — utc_offset_minutes·dst_minutes·longitude_deg 필수(해외), latitude_deg·timezone 선택. timezone은 zoneinfo 우선·미사용 환경 명시 오프셋 fallback. 허용 외 필드 거부 유지",
                "true_solar_time_default": "기본 true(경도 보정만, 균시차 미적용) 유지 — 한국 00:25 자시 경계(서울 -32분 → 전날 23:53) 회귀 테스트 확인",
                "NO_WEALTH_TOTAL_해석주의": FLAG_INTERPRETATION_NOTES["NO_WEALTH_TOTAL"]["note"],
                "LIGHT_ROOT_ONLY_해석주의": FLAG_INTERPRETATION_NOTES["LIGHT_ROOT_ONLY"]["note"],
                "flag_interpretation_rule": INTERPRETATION_RULE,
            },
            "notes_v03_timing": {
                "pair_timing_module": "saju_engine/pair_timing.py — calculate_pair_timing(input). 두 사람 원국은 기존 calculate() 영수증을 그대로 사용(v0.2-core-r2 계산 규칙 불변)",
                "neutral_threshold": "기후 부호 관계 판정 중립 임계값: |score| < 0.25 인 쪽이 하나라도 있으면 '중립', 부호 반대면 '보완(부호 반대)', 같은 부호면 '동조(같은 방향)'",
                "temp_shift": "연도별 temp_shift = climate_contribution(대운, 1.0).temp_delta + climate_contribution(세운, 0.7).temp_delta (해당 연도 07-01 기준 대운 재임, 미재임이면 대운 항 0). cumulative.py와 같은 함수·계수",
                "same_direction_bool": "temp_shift > 0.25 → +1, < -0.25 → -1, 그 밖은 0. 두 사람 부호(0 포함)가 같으면 true",
                "switch_proximity": "교운 시기 근접 = 18개월(548일) 이내 — daeun_overlap.within_18m_switch·min_gap_days·nearest_pair",
                "caution_note": "점수·길흉 단정 불가. 본 결과는 두 원국의 기후 부호·교운 시기·연도별 변화 방향만 나란히 비교한 계산값입니다.",
                "hold_not_coded": "억지 궁합 점수·길흉 단정·개별 피드백 하드코딩 금지 — 점수 합산 필드 없음",
            },
            "notes_v055_johu_chain": {
                "module": "saju_engine/johu_chain.py — 필요 글자 생존·연결 체인 · 방향(해소/심화) 점수 · 沖 단서(독립 표지)",
                "research_status": "research_unverified — v0.5.3 AA 블라인드 백테스트의 탐색 결과를 계산 구조로 옮긴 연구용 좌표. 적중률이 높다고 주장하지 않음",
                "chong_not_weighted": "has_chong은 어떤 점수에도 가중하지 않음 — 별도 표본 재검증 대상(docs/ACCURACY_AND_LIMITS.md §19)",
                "switch_flag_separate": "대운 전환 ±1년은 switch_flag로 분리해 세운 자극과 섞지 않음",
            },
            "engine_version_note": "v0.3 — v0.2-core-r2(§4-1 객관 원국 연결 계산기 + v0.1 객관 확정층 + r2 보정 4건) 계산 규칙 그대로 유지 + v0.3 타이밍 궁합 모듈(pair_timing)·정적 웹 시안(web/)·Firestore 규칙 초안. 판정 문턱·계수는 후보값이며 영수증에 전부 공개. 검증 전 사람말 패턴 단정·가치 판정은 코드화하지 않음.",
        },
        "flags": {
            "confidence": confidence,
            "boundary": boundary_flags,
            "unknown_time": pillars.get("unknown_time_3tier") or {"status": "해당 없음(4주 확정)"},
            "johu_sensitive_cell": ({"cell": jl["cell_key"], **jl["sensitive_detail"]} if jl["sensitive_cell"] else None),
            "hidden_stem_sensitive_branches": hidden["sensitive_branches"],
        },
        "flag_interpretation_notes": notes_for(),
        "sources": SOURCES,
    }
    return receipt


def calculate_json(data: dict, indent=None) -> str:
    receipt = calculate(data)
    if indent is None:
        return canonical_json(receipt)
    return json.dumps(receipt, ensure_ascii=False, sort_keys=True, indent=indent)


def calculate_hash(data: dict) -> str:
    return hashlib.sha256(calculate_json(data).encode("utf-8")).hexdigest()
