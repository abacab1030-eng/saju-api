# 사주 v0.4-web-ui 웹 배포 안내 (한글 1페이지)

> **v0.4-web-ui (2026-12-23)** — 계산 엔진은 `v0.3` 그대로이고, **화면만 상용 홈페이지형 반응형 UI**로 새로 만들었습니다.
> PC(≥1024px, 최대 1200px): 상단 고정 내비 + 히어로 + **좌측 360px 고정(sticky) 입력 / 우측 ~800px 결과 대시보드**.
> 태블릿(720~1023px, 최대 960px): 입력 상단 2열 압축 + 결과 2열 그리드.
> 모바일(≤719px, 360·390px 기준): 상단 얇은 탭 바 + 1열 카드 흐름 + 하단 요약 복사·O/X 바.
> 계산 원리(`#principles`)·버전 표기 `v0.4-web-ui`·광고 슬롯 플래그 `window.SAJU_SHOW_ADS`(기본 false)가 새로 들어 있습니다. 업로드 대상 파일은 v5와 같습니다.

이 패키지는 **① 계산 API(Python) + ② Firebase Firestore(익명 O/X) + ③ 정적 웹(Cloudflare Pages)** 세 조각으로 배포합니다.
비개발자도 순서대로 따라 할 수 있게 적었습니다. 실제 키·이메일·도메인은 이 패키지에 없으니 배포할 때 본인 값으로 채우세요.

---

## ① 계산 API 배포 — `api/server.py` (+ `Dockerfile` · `render.yaml`)

- 준비물: 이 폴더 전체(`api/`, `saju_engine/`) — Python 3.12면 추가 패키지 설치가 **필요 없습니다**.
- 로컬 확인(선택): `python3 -S api/server.py --host 127.0.0.1 --port 8787` → 브라우저에서 `http://127.0.0.1:8787/api/health` 가 `{"ok":true,"engine_version":"v0.3",...}` 를 보여 주면 정상.
- 아래 **한 곳**에 배포해 공개 HTTPS 주소를 받습니다(예: `https://saju-api.example.com`).
  - **Render 원클릭(v4 추천)**: 이 폴더를 GitHub에 올리고 Render → New → **Blueprint** → 저장소 선택 → 루트 `render.yaml` 자동 인식(Docker, `plan: free`, Health Check `/api/health`). 배포 후 Render 대시보드 Environment에서 `SAJU_ALLOWED_ORIGIN` 에 Cloudflare Pages 주소를 넣습니다. 무료 플랜은 유휴 시 잠들어 첫 호출이 10~20초 걸릴 수 있습니다(웹은 진행 안내 + 25초 타임아웃 후 재시도 안내).
  - **Docker 어디서나**: `docker build -t saju-api-v03 .` → `docker run -p 8080:8080 -e SAJU_ALLOWED_ORIGIN=https://<Pages주소> saju-api-v03`.
    `Dockerfile`은 `python:3.12-slim`, `PORT` 환경변수 반영(`0.0.0.0`), `python3 -S api/server.py`, 비루트 사용자(`saju`). `.dockerignore`가 테스트·웹·문서를 제외합니다.
  - **수동(Render / Fly.io / Railway)**: Build 없음 / Start Command `python3 -S api/server.py` / Health Check `/api/health`, `PORT`는 호스팅 값 그대로.
  - **Google Cloud Run**: `gcloud run deploy --source .` (루트 `Dockerfile` 자동 사용).
  - **VPS(리눅스)**: 폴더를 복사한 뒤 `PORT=8080 python3 -S api/server.py` 를 systemd 등으로 상시 실행하고, 앞에 HTTPS 리버스 프록시(nginx/Caddy)를 붙입니다.
- 배포 후 확인: `https://<API 주소>/api/health` → `"engine_version":"v0.3"`.

### 운영 보안 환경변수 (v4)

| 환경변수 | 기본값 | 설명 |
| --- | --- | --- |
| `SAJU_ALLOWED_ORIGIN` | `*` | 쉼표로 구분한 복수 Origin 허용. 예 `https://a.pages.dev,http://localhost:8787`. 요청 `Origin`이 목록과 **정확히 일치**하면 그 Origin을 반환하고 `Vary: Origin`을 붙입니다. 불일치 시 `Access-Control-Allow-Origin` 생략. `*`면 기존처럼 모두 허용. |
| `SAJU_RATE_LIMIT_PER_MIN` | `60` | IP별 60초 슬라이딩 윈도우 요청 상한. 초과 시 `429` `{"error":{"code":"TOO_MANY_REQUESTS",...}}` + `Retry-After`(정수 초). `0` 이하이면 비활성. `GET /api/health` 는 제외. |
| `SAJU_TRUST_PROXY` | 미설정 | `1`일 때만 `X-Forwarded-For` 첫 번째 IP를 클라이언트 IP로 사용(Render처럼 프록시 뒤라면 `1`). |
| `SAJU_MAX_BODY_BYTES` | `16384` | 요청 본문 크기 상한(초과 시 413). |

- 모든 응답에 기본 보안 헤더 `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`가 붙습니다.
- 요청 크기 제한·Content-Type JSON 검증·비명리 필드 거부는 서버에 그대로 들어 있습니다.

## ② Firebase 프로젝트 + Firestore 규칙 게시

1. <https://console.firebase.google.com> → **프로젝트 추가** → 이름 입력 → 생성.
2. 왼쪽 **Build → Firestore Database** → **데이터베이스 만들기** → 프로덕션 모드 → 위치(예: `asia-northeast3`) → 사용 설정.
3. 위쪽 **규칙(Rules)** 탭 → 이 패키지의 `web/firestore.rules` 전체를 붙여넣기.
   - **교체 위치**: 규칙 안 `function adminEmail()` 함수의 `return 'admin@saju-v03.example';` ← 이 자리표시자 이메일을 **실제 관리자 이메일**로 바꾸세요. (관리자만 O/X 누적 문서를 읽을 수 있음)
   - **게시(Publish)** 클릭. 다른 값(`saju_feedback` 허용 키 6개·`engine_version == 'v0.3'`·`climate_label` 정규식 등)은 그대로 두세요.
4. 왼쪽 **프로젝트 설정(톱니) → 일반 → 내 앱** → 웹 앱(`</>`) 추가 → 앱 이름 입력 → 생성된 **SDK 설정 및 구성**의 값 6개를 메모:
   `apiKey`, `authDomain`, `projectId`, `storageBucket`, `messagingSenderId`, `appId`.
   - 이 값들은 브라우저에 내려가는 **공개 설정**입니다. 서비스 계정 키·Admin SDK 키는 절대 웹 설정에 넣지 마세요.

## ③ `web/config.example.js` → `web/config.js` 복사·값 입력

1. `web/config.example.js`를 복사해 같은 폴더에 `web/config.js`로 저장합니다(이 패키지에는 빈 값짜리 `config.js`가 이미 들어 있으니 그 파일을 고쳐도 됩니다).
2. 아래 두 군데만 채웁니다.
   ```js
   window.SAJU_CONFIG = {
     API_BASE_URL: "https://<①에서 받은 API 주소>",   // 끝에 / 없이
     FIREBASE_CONFIG: {                                // ②-4에서 메모한 값 그대로
       apiKey: "…", authDomain: "…", projectId: "…",
       storageBucket: "…", messagingSenderId: "…", appId: "…"
     }
   };
   ```
3. `API_BASE_URL`을 비워 두면 내장 샘플로만 보이는 **정적 데모 모드**가 됩니다(오류 없음). `FIREBASE_CONFIG`를 비우거나 `null`로 두면 O/X는 "정적 데모: 저장 payload 미리보기"만 표시합니다.
4. `web/config.js`에는 관리자 이메일·비밀값을 넣지 마세요.

## ④ Cloudflare Pages 프론트 게시

1. <https://dash.cloudflare.com> → **Workers & Pages → Create → Pages**.
2. **직접 업로드(Direct Upload)** 방식이면: 프로젝트 이름 입력 → `web/` 폴더를 통째로 끌어다 놓기 → Deploy.
   (Git 연동이면 저장소를 고르고 **Build command: 없음**, **Build output directory: `web`** 로 지정)
   - 업로드 대상: `web/index.html`, `web/admin.html`, `web/config.js`, `web/favicon.svg`, `web/og-image.png`, **`web/_headers`**, **`web/manifest.json`**, **`web/sw.js`**, **`web/assets/` 폴더 전체** (v0.5.3 PWA·경량 에셋 — 폴더 구조 그대로; 있으면 `web/firestore.rules`·`web/config.example.js`는 올려도 무방).
   - **v0.4-web-ui 화면 설정 메모**
     - 레이아웃 중단점: PC `≥1024px`(최대 1200px) · 태블릿 `720~1023px`(최대 960px) · 모바일 `≤719px`.
     - 상단 메뉴 4개: `내 원국` · `타이밍 궁합`(기존 탭 전환) · `계산 원리`(페이지 안 `#principles`로 스크롤) · `검증 통계`(`admin.html` 링크). 테마 버튼 `☀️ 라이트`/`🌙 다크`는 시스템 설정 우선 + 클릭 전환.
     - **광고·스폰서십 슬롯은 기본 OFF** — `web/index.html` `<head>`의 `window.SAJU_SHOW_ADS = false`(자리표시). `true`로 바꾸면 PC·태블릿은 결과 대시보드 하단(최소 높이 90px), 모바일은 푸터 위 1칸(최소 높이 96px) 예약 슬롯이 보입니다(고정 높이로 CLS 방지). **결제·요금제 UI는 이 화면에 없습니다.**
   - `web/_headers`가 정적 보안 헤더를 자동 적용합니다: `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: DENY`.
3. 배포가 끝나면 `https://<프로젝트>.pages.dev` 주소가 나옵니다. (원하면 Custom domains에서 본인 도메인 연결)
4. ①의 서버 환경변수 `SAJU_ALLOWED_ORIGIN`에 이 주소를 넣습니다(여러 개면 쉼표 구분).

## ⑤ 게시 후 체크리스트

- [ ] `https://<API 주소>/api/health` → `"engine_version":"v0.3"`.
- [ ] 응답 헤더에 `X-Content-Type-Options: nosniff` · `Referrer-Policy: no-referrer`(API), Pages는 `X-Frame-Options: DENY`·`Referrer-Policy: strict-origin-when-cross-origin`.
- [ ] Render 등 프록시 뒤라면 `SAJU_TRUST_PROXY=1` 확인(아니면 모든 요청이 프록시 IP 한 버킷으로 묶임).
- [ ] Pages 주소를 폰 브라우저(390px 안팎)로 열면 상단 안내가 **"실연동 · 계산 API … 연결"** 로 보인다.
- [ ] 탭1 **계산하기** → 원국·10대운·세운·영수증이 표시되고 `calcNote` 에 `실계산 완료 — engine v0.3 · 시그니처 SJC-…` 가 나온다. 첫 호출이 느리면 `계산 중... 첫 호출은 10~20초 걸릴 수 있습니다` → 25초 넘으면 한글 재시도 안내. 잘못된 날짜를 넣으면 한국어 오류가 빨간글로 남는다.
- [ ] 상단 메뉴: `내 원국`/`타이밍 궁합`으로 탭이 바뀌고, `계산 원리`는 계산 원리 카드 4개(120조후 · 진태양시 보정 · 경계 30분 자동 비교 · 데이터 비저장)로 스크롤되며, `검증 통계`는 `admin.html`로 이동한다.
- [ ] 화면 폭: PC(1280px 안팎)에서 좌측 입력(360px 고정) + 우측 결과 2단, 태블릿(768px 안팎)에서 입력 2열 + 결과 2열, 폰(360~390px)에서 1열·가로 스크롤 0.
- [ ] `window.SAJU_SHOW_ADS`가 `false`(기본)일 때 광고 자리(PC 결과 하단 · 모바일 푸터 위)가 보이지 않는다. `true`로 바꾸면 예약 슬롯이 보인다(결제·요금제 UI 없음).
- [ ] 탭1 **결과 요약 복사** → `[사주 참고 요약]` 원국 8글자·기후·시그니처·10대운만 클립보드에 복사(생년월일시·지역·실명 없음), "복사 완료" 안내.
- [ ] 탭2 **타이밍 궁합** — 샘플 1·2 프리셋을 불러오고 **계산하기**로 결과가 나오며, 두 사람 성별을 바꾸면 결과가 달라진다.
- [ ] 탭1 O/X 3문항 선택 → **본인 O/X 제출** → Firestore 콘솔 `saju_feedback` 컬렉션에 문서가 생기고 필드가 정확히 6개(`sig`, `engine_version`, `has_boundary`, `climate_label`, `user_ox`, `created_at`)다.
- [ ] 로그아웃 상태(Firebase 콘솔의 Rules Playground 등)에서 `saju_feedback` **read**가 거부되고 **update/delete**도 거부되는지 확인.
- [ ] 관리자 통계(데모): `web/admin.html`을 브라우저로 열면 상단 **정적 데모 모드** 배지와 가상 샘플 집계(총 건수·경계 30분 내/외·기후 라벨별 q1/q2/q3 O/X/skip 표·엔진 버전 분포)가 보이고, 상단 `← 내 원국` 링크로 `index.html`에 돌아온다.
- [ ] 관리자 통계(실데이터): `FIREBASE_CONFIG` 설정 후 `https://<Pages 주소>/admin.html` → **Google로 로그인** → `isAdmin()` 통과 시에만 `saju_feedback` 집계가 표시되고, 권한 없는 계정은 `permission-denied` 안내가 나온다(화면에 이메일·원문 생년월일 없음).
- [ ] 짧은 시간에 60회를 넘겨 `429 TOO_MANY_REQUESTS` + `Retry-After` 가 돌아오고 `/api/health` 는 계속 200인지 확인(원하면 `SAJU_RATE_LIMIT_PER_MIN=0` 으로 비활성).
- [ ] `web/config.js`에 비밀값·관리자 이메일이 없는지 한 번 더 확인.

> 되돌리기: `API_BASE_URL`과 `FIREBASE_CONFIG`를 빈 값·`null`로 되돌리면 웹은 즉시 정적 데모로 동작합니다(서버·Firestore 없이도 화면 확인 가능).
