# -*- coding: utf-8 -*-
"""v0.2-core-r2: 예외 플래그 해석 주의 메모.

플래그는 기계적 집계(글자 수)나 통근 좌표 사실이며, 가치 판정·사람말 단정 문장으로 직결하지 않는다
(검증 전 사람말 패턴 단정·가치 판정 금지 원칙 유지). 모든 영수증의 `element_flags.interpretation_notes`,
`root_map.interpretation_notes`, `ruleset.notes_r2_flag_caution`에 같은 문구를 보존한다.
"""

INTERPRETATION_RULE = (
    "플래그는 원국 글자 출현 수·통근 좌표의 기계적 사실일 뿐이며, 가치 판정·사람말 단정 문장으로 직결하지 않는다"
    "(검증 전 사람말 패턴 단정·가치 판정 금지 원칙 유지)."
)

FLAG_INTERPRETATION_NOTES = {
    "NO_WEALTH_TOTAL": {
        "flag": "NO_WEALTH_TOTAL",
        "kind": "해석 주의",
        "fact": "원국 겉 천간(일간 제외)과 지장간을 합쳐 재성(정재·편재) 글자가 0개라는 기계적 집계",
        "do_not_infer": "재물 부족",
        "note": "NO_WEALTH_TOTAL(원국 재성 0개)은 글자 출현 수 집계 사실일 뿐 — '재물 부족'으로 직결하지 않는다. "
                "재물의 실제 유무·규모는 이 플래그만으로 단정하지 않는다.",
        "prohibited_direct_inference": "'재물 부족' 등 가치 판정으로의 직결 금지",
        "rule_source": "v0.2-core-r2 보정 4-1 (공개 인물 블라인드 검증에서 확인)",
    },
    "LIGHT_ROOT_ONLY": {
        "flag": "LIGHT_ROOT_ONLY",
        "kind": "해석 주의",
        "fact": "일간에 重根(본기·장생·건록·제왕) 연결이 없고 中氣·餘氣·같은 오행의 輕根 연결만 있다는 기계적 좌표",
        "do_not_infer": "현실 주도권 약함",
        "note": "LIGHT_ROOT_ONLY(輕根)는 통근 강도 좌표 사실일 뿐 — '현실 주도권 약함'으로 직결하지 않는다. "
                "주도권·현실 대응력은 이 플래그만으로 단정하지 않는다.",
        "prohibited_direct_inference": "'현실 주도권 약함' 등 가치 판정으로의 직결 금지",
        "rule_source": "v0.2-core-r2 보정 4-2 (기존 해석 주의 유지)",
    },
}


def notes_for(codes=None) -> dict:
    """해석 주의 메모 사본. codes가 주어지면 해당 플래그만 돌려준다."""
    if codes is None:
        keys = list(FLAG_INTERPRETATION_NOTES.keys())
    else:
        keys = [k for k in FLAG_INTERPRETATION_NOTES if k in set(codes)]
    return {k: dict(FLAG_INTERPRETATION_NOTES[k]) for k in keys}
