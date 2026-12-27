# -*- coding: utf-8 -*-
"""v0.2-core 익명 통계 누적용 스키마(stats_schema) — v0.5.5.5 개정.

- v0.5.5.5: 결정론적 `chart_signature`(원국 간지·성별·시각 유무를 SHA-256으로 묶은 `SJC-` 16hex)를
  **완전히 폐지**했다. 원국 간지 조합은 가능한 경우의 수가 작아(약 5천만 가지) 전수 대입으로
  원국 간지·성별·시각 유무까지 좁힐 수 있는 '가명 코드'였고, "익명·저장하지 않아요" 약속과 충돌했다.
  이제 엔진은 어떤 결정론적 해시 코드도 생성하지 않고, API 응답·웹 어디에도 `chart_signature`가 없다.
- 통계 집계(관리자 화면 `aggregateDocs`)는 `climate_label`·`user_ox`·`has_boundary`·`engine_version`
  만 쓰므로 `chart_signature`는 집계에도 쓰이지 않는다 — 대체 토큰(UUID 등)을 새로 만들지 않는다.
- `ox_feedback_slot`: 추후 O/X/모름 채점을 쌓을 **빈 슬롯**만 확보한다. 값은 생성·저장·전송하지 않는다.
"""

STATS_SCHEMA_VERSION = "v0.5.5.5"

CHART_SIGNATURE_POLICY = {
    "status": "removed",
    "removed_in": "v0.5.5.5",
    "previous_format": "원국 간지 4주·성별·시각 유무를 SHA-256으로 묶은 16hex 대문자 코드(접두어 포함) — v0.5.5.5에서 제거",
    "reason": (
        "결정론적 해시는 원국 간지·성별·시각 유무만으로 다시 계산되어 전수 대입으로 원국 간지를 좁힐 수 있는 "
        "가명 코드였다. '익명·저장하지 않아요' 약속과 충돌하므로 생성·전송·저장을 중단했다."
    ),
    "replacement": "없음 — 통계 집계는 climate_label·user_ox·has_boundary·engine_version만으로 충분하다.",
    "generated_by_engine": False,
    "sent_to_storage": False,
}


def build_stats_schema(pillars_block=None, gender=None) -> dict:
    """익명 통계 스키마 자리(빈 슬롯). v0.5.5.5부터 어떤 해시 코드도 만들지 않는다."""
    return {
        "schema_version": STATS_SCHEMA_VERSION,
        "purpose": "익명 통계 누적용 스키마 자리 — v0.5.5.5부터 결정론적 chart_signature(가명 코드)를 생성·전송·저장하지 않는다.",
        "chart_signature": None,
        "chart_signature_policy": dict(CHART_SIGNATURE_POLICY),
        "ox_feedback_slot": {
            "status": "empty",
            "populated": False,
            "schema_version": STATS_SCHEMA_VERSION,
            "records": [],
            "fields": {
                "statement_id": None,
                "statement_text": None,
                "statement_type": None,
                "feedback": None,
                "blind": None,
                "scored_at": None,
                "sample_group": None,
                "engine_version": None,
            },
            "allowed_feedback_values": ["O", "X", "모름"],
            "feedback_meaning": {"O": "정확", "X": "정반대·오답", "모름": "보류(판단 불가)"},
            "rules": [
                "사연을 들은 뒤 다시 푼 재해석은 무조건 0점 — 블라인드 통계에서 제외",
                "3주(시간 모름) 명식은 확정/조건부/유보를 분리해 채점",
                "패턴별 최소 5표본 중 4표본 이상(80%+) 통과한 규칙만 정식 승격(명세 §3)",
                "v0.2-core는 검증 전 사람말 패턴 단정 문장을 생성하지 않으므로 statement_text 슬롯은 비워 둔다",
            ],
            "required_before_use": [
                "블라인드 채점 문장 생성 계층(검증 후 별도 버전)",
                "Firestore 등 저장소 연결은 배포 단계에서 별도 구성(create 전용, 읽기·수정·삭제는 관리자 전용)",
            ],
        },
        "privacy": {
            "pii_collected": False,
            "fields_never_included": ["성명", "생년월일 평문", "연락처", "IP", "주소", "주민등록번호", "사연·메모·질문"],
            "storage_in_engine": "없음 — 계산 결과 dict 반환만 수행, 파일·서버 저장 없음",
        },
        "note": "이 블록은 스키마 자리 확보용이다. v0.5.5.5는 O/X 채점 데이터도, 결정론적 해시 코드도 생성하거나 전송하지 않는다.",
    }
