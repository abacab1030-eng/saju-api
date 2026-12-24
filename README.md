# 사주 풀이 — 120조후 · 진태양시 기준 사주 계산 + 한글 풀이 (v0.5 배포 패키지)

생년월일시로 **원국 4주 · 기후 4축 · 10대운 · 세운**과 『궁통보감』 120조후 한난조습 균형을 계산하고,
그 계산값만으로 **고정 코드 한글 사주 풀이**(성격·일/재물·건강·관계·대운/2026·2027 흐름)를 조립해 보여 주는 서비스입니다.
점수·길흉을 단정하지 않고, 카드마다 계산 근거 1줄과 함께 사실만 표시합니다. (LLM·외부 API 없음, 0원)

- 화면: 상용 메인 화면 — 히어로 입력 카드 + `내 사주 보기`, 결과 맨 앞 한 줄 결론·3줄 요약·한글 풀이 5카드,
  전문 명리 근거·O/X 검증은 접힘(상세)으로 분리, 상단 `내 사주` | `두 사람 궁합` 탭, 다크·라이트 테마
- 계산: Python 표준 라이브러리만 사용 (`saju_engine/`, 엔진 `v0.3` + `saju_engine/interpret.py`)
- 익명 O/X: Firebase Firestore `saju_feedback` (허용 키 6개만 저장, 읽기는 관리자만)
- 배포: **0원 무료 배포 순서는 [`DEPLOY_FREE_KO.md`](DEPLOY_FREE_KO.md)** · 세부 점검표는 [`DEPLOY_GUIDE.md`](DEPLOY_GUIDE.md)

## 폴더 구성

| 경로 | 내용 |
| --- | --- |
| `api/server.py`, `api/view_builders.py` | 계산 API 서버 (`GET /api/health`, `POST /api/calculate` + `interpretation`, `POST /api/pair-timing` + `pair_summary`) |
| `saju_engine/` | 사주 계산 엔진 + `interpret.py` 고정 코드 한글 풀이 (Python 표준 라이브러리만 사용) |
| `web/` | 정적 웹 — `index.html`, `admin.html`, `config.js`, `firestore.rules`, `_headers`, `favicon.svg`, `og-image.png` |
| `docs/ACCURACY_AND_LIMITS.md` | 정확도·한계 문서 |
| `tests_public/test_public_smoke.py`, `tests_public/test_interpret_v05.py` | 공개용 스모크 테스트 + 한글 풀이 검증 테스트 |
| `Dockerfile`, `.dockerignore`, `render.yaml` | Render 무료 플랜용 컨테이너·Blueprint 설정 |
| `DEPLOY_FREE_KO.md`, `DEPLOY_GUIDE.md` | 한글 배포 안내 |

## 로컬에서 바로 보기

```bash
# 1) 정적 데모(서버 없이): web/index.html 을 브라우저로 열면 내장 샘플로 화면이 동작합니다.
# 2) 계산 API 실행 (Python 3.12, 추가 설치 없음)
python3 -S api/server.py --host 127.0.0.1 --port 8787
# → http://127.0.0.1:8787/api/health 가 {"ok":true,"engine_version":"v0.3",...} 를 반환
# 3) 공개용 익명 스모크 테스트 + 한글 풀이 테스트
python3 -S tests_public/test_public_smoke.py
python3 -S tests_public/test_interpret_v05.py
```

실제 계산을 화면에 연결하려면 `web/config.js`의 `API_BASE_URL`을 채우고, O/X 저장을 켜려면 `FIREBASE_CONFIG`를 채웁니다. 자세한 절차는 `DEPLOY_FREE_KO.md`를 보세요.

## 개인정보

- 생년월일시는 계산 후 **저장하지 않습니다**.
- 직접 제출한 **O/X 익명 통계만** Firestore `saju_feedback`에 저장되며, 문서 필드는 `sig`, `engine_version`, `has_boundary`, `climate_label`, `user_ox`, `created_at` **6개뿐**입니다.
- `web/firestore.rules`는 비로그인 `create`(스키마 검증 통과분만) 외 `read`는 `isAdmin()`만, `update`·`delete`는 전면 차단입니다.
- `web/firestore.rules`의 `adminEmail()` 자리표시자(`admin@saju-v03.example`)를 본인 관리자 이메일로 바꿔 게시하세요.

## 이 공개 패키지에 없는 것

개인 생일 테스트 픽스처(`tests/`), 개발 도구(`tools/`), 화면 캡처(`captures/`), API 스모크 테스트(`api/smoke_test.py`)는 공개용 패키지에서 제외했습니다.
