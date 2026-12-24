# -*- coding: utf-8 -*-
"""v0.2-core 익명 통계 누적용 빈 스키마(stats_schema).

- `chart_signature`: 같은 원국을 익명으로 묶는 결정론적 연결 코드.
  원국 간지·성별·시각 유무만 단방향 해시(SHA-256)에 넣는다. 실명·생년월일 평문·연락처·IP·주소는 넣지 않는다.
- `ox_feedback_slot`: 추후 O/X/모름 채점을 쌓을 **빈 슬롯**만 확보한다. v0.2-core는 값을 생성·저장·전송하지 않는다.
"""
import hashlib

SIG_PREFIX = "saju-chart-sig-v1"
SIG_CODE_PREFIX = "SJC-"
SIG_HEX_LEN = 16


def build_chart_signature(pillars_block: dict, gender: str) -> dict:
    names = [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]
    time_known = "hour" in names
    parts = []
    for p in ("year", "month", "day", "hour"):
        gz = pillars_block[p]["ganzhi"] if pillars_block.get(p) else "none"
        parts.append(f"{p}={gz}")
    parts.append(f"gender={gender}")
    parts.append(f"time_known={'true' if time_known else 'false'}")
    payload = SIG_PREFIX + "|" + "|".join(parts)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    code = SIG_CODE_PREFIX + digest[:SIG_HEX_LEN].upper()
    return {
        "code": code,
        "algorithm": f"SHA-256('{SIG_PREFIX}|year=..|month=..|day=..|hour=..|gender=..|time_known=..') 앞 {SIG_HEX_LEN}자리(64bit) 대문자, 접두어 {SIG_CODE_PREFIX}",
        "payload_canonical": payload,
        "hash_prefix_hex": digest[:SIG_HEX_LEN],
        "fields_used": ["원국 간지(연·월·일·시)", "성별", "시각 유무(4주/3주)"],
        "fields_not_used": ["성명", "생년월일 평문", "연락처", "IP", "주소", "사연·메모·질문"],
        "deterministic": True,
        "birth_date_plaintext_included": False,
        "pii_included": False,
        "note": "같은 원국(간지·성별·시각 유무 동일)은 항상 같은 코드로 묶인다. 코드에서 생년월일 평문·개인정보를 복원하는 용도가 아니며, 원본 입력을 저장하지 않는다.",
    }


def build_stats_schema(pillars_block: dict, gender: str) -> dict:
    sig = build_chart_signature(pillars_block, gender)
    return {
        "schema_version": "v0.2-core",
        "purpose": "익명 통계 누적용 빈 스키마 — v0.2-core에서는 코드·슬롯만 확보하고 값 생성·저장·전송은 하지 않는다.",
        "chart_signature": sig,
        "ox_feedback_slot": {
            "status": "empty",
            "populated": False,
            "schema_version": "v0.2-core",
            "records": [],
            "fields": {
                "chart_signature": None,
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
        "note": "이 블록은 스키마 자리 확보용이다. v0.2-core는 O/X 채점 데이터를 생성하거나 전송하지 않는다.",
    }
