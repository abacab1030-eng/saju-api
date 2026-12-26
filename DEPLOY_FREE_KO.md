# 사주 참고 웹앱 — 0원 무료 공개 배포 순서 (v0.4-deploy)

> 대상: `saju-engine-v0.4-deploy-public.zip` (Python 계산 API + Firebase 익명 O/X + Cloudflare Pages 정적 웹)
> 준비물: GitHub · Render · Cloudflare 계정(무료), 구글 계정(관리자용 1개). 신용카드 등록 없이 0원으로 배포됩니다.
> 이 문서의 순서대로 ① → ② → ③ → ④ 만 따라 하면 됩니다. (총 30~40분)

---

## 0. ZIP 풀기

- ZIP을 풀면 `saju-engine-v04-deploy/` 폴더가 나옵니다. 안에 `api/`, `saju_engine/`, `web/`, `docs/`, `Dockerfile`, `render.yaml` 이 있습니다.
- **공개용 ZIP에는 개인 생일 테스트(`tests/`)·개발 도구(`tools/`)·캡처(`captures/`)가 들어 있지 않습니다.** 이 폴더를 그대로 GitHub에 올려도 개인 생일은 0건입니다.

| 단계 | 하는 일 | 걸리는 시간 | 결과물 |
| --- | --- | --- | --- |
| ① | Render에 Python 계산 API 올리기 | 5~10분 | `https://saju-api-….onrender.com` |
| ② | Firebase 프로젝트 + `firestore.rules` 관리자 이메일 1줄 + `web/config.js` 입력 | 10분 | O/X 익명 저장소·관리자 계정 |
| ③ | Cloudflare Pages에 `web/` 폴더 올리기 | 5분 | `https://….pages.dev` (주소 공유) |
| ④ | 카톡 링크 미리보기 + O/X 응답 + `admin.html` 확인 | 5분 | 공개 완료 |

---

## ① Render에 Python 계산 API 올리기

1. **GitHub** — `github.com` 로그인 → 오른쪽 위 `+` → **New repository** → 이름(예: `saju-api`) → Create repository.
2. ZIP을 푼 **폴더 안의 내용 전부**(`api/`, `saju_engine/`, `Dockerfile`, `render.yaml` 등)를 저장소에 올립니다.
   - 웹 화면: **Add file → Upload files**에 폴더를 끌어다 놓고 **Commit changes**.
   - (또는 GitHub Desktop 사용. `.dockerignore`·`Dockerfile`·`render.yaml` 이 최상위에 있어야 합니다.)
3. **Render** — `render.com` 가입(깃허브로 로그인) → **New + → Blueprint** → 방금 만든 저장소 선택 → `render.yaml` 자동 인식 → **Apply**.
   - Blueprint가 안 보이면: **New + → Web Service** → 저장소 선택 → Runtime **Docker**, Dockerfile Path `./Dockerfile`, Instance Type **Free**, Health Check Path `/api/health`.
4. 3~5분 뒤 브라우저에서 `https://<Render가 준 주소>/api/health` 를 엽니다. 아래처럼 보이면 성공입니다.
   ```json
   {"ok":true,"engine_version":"v0.3", ...}
   ```
   이 주소를 메모해 두세요(끝에 `/` 없이). ②의 `API_BASE_URL`에 넣습니다.
5. Render → 해당 서비스 → **Environment** → `SAJU_ALLOWED_ORIGIN` 에 ③에서 받을 Cloudflare Pages 주소(`https://<프로젝트>.pages.dev`)를 입력하고 **Save**.
   - `SAJU_RATE_LIMIT_PER_MIN=60`, `SAJU_TRUST_PROXY=1` 은 `render.yaml`에 이미 들어 있으니 그대로 두면 됩니다.
   - 무료 플랜은 15분 놀면 잠들어 **첫 계산이 10~20초** 걸릴 수 있습니다(정상이며 화면에 안내 문구가 나옵니다).

---

## ② Firebase 프로젝트 + 규칙(관리자 이메일 1줄) + `web/config.js`

1. `console.firebase.google.com` → **프로젝트 추가** → 이름 입력(예: `saju-feedback`) → 계속 → 만들기.
2. 왼쪽 **Build → Firestore Database** → **데이터베이스 만들기** → **프로덕션 모드** → 위치 `asia-northeast3(서울)` → 사용 설정.
3. 위쪽 **규칙(Rules)** 탭 → `web/firestore.rules` 파일 내용 **전체**를 붙여넣고, **한 줄만** 바꿉니다.
   ```text
   return 'admin@saju-v03.example';     ← 이 자리표시자 이메일을 내 관리자 구글 이메일로 교체
   ```
   - 바꿀 곳은 `firestore.rules` **34번째 줄** `adminEmail()` 안의 이메일 한 곳뿐입니다.
   - 나머지(허용 키 6개 `sig·engine_version·has_boundary·climate_label·user_ox·created_at`, `engine_version == 'v0.3'`, 기후 라벨 정규식, `update/delete` 차단, `read`는 `isAdmin()`만)는 **그대로 두고** **게시(Publish)**.
4. 왼쪽 톱니 **프로젝트 설정 → 일반 → 내 앱** → 웹 `</>` 클릭 → 앱 이름 입력 → 생성된 SDK 구성 값 6개를 복사합니다:
   `apiKey`, `authDomain`, `projectId`, `storageBucket`, `messagingSenderId`, `appId`.
5. `web/config.js` 를 열어 두 군데를 채웁니다.
   ```js
   window.SAJU_CONFIG = {
     API_BASE_URL: "https://<①에서 받은 Render 주소>",   // 끝에 / 없이
     FIREBASE_CONFIG: {
       apiKey: "…", authDomain: "…", projectId: "…",
       storageBucket: "…", messagingSenderId: "…", appId: "…"
     }
   };
   ```
   - `API_BASE_URL`이 비어 있으면 내장 샘플만 보이는 **정적 데모 모드**로 동작합니다.
   - `FIREBASE_CONFIG`가 `null`이면 O/X 버튼은 "정적 데모: 저장 payload 미리보기"만 보여 줍니다.
   - **비밀값(서비스 계정 키·Admin SDK 키·비밀번호)은 절대 넣지 마세요.** 위 6개 값은 브라우저에 공개되는 설정입니다.

---

## ③ Cloudflare Pages에 `web/` 폴더 올리기

1. `dash.cloudflare.com` 가입·로그인 → **Workers & Pages → Create → Pages → Direct Upload(직접 업로드)**.
2. 프로젝트 이름(예: `saju-web`) 입력 → **`web` 폴더를 통째로 드래그** → **Deploy site**.
   - Git 연동을 쓰면: 저장소 선택 → **Build command: 비움**, **Build output directory: `web`**.
   - 올라가는 파일: `index.html`, `admin.html`, `config.js`, `favicon.svg`, `og-image.png`, **`_headers`**(보안 헤더 자동 적용), v0.5.3부터 **`manifest.json` · `sw.js` · `assets/` 폴더 전체**(12지·4계절 WebP, 옥황상제 영상, PWA 아이콘 — 폴더 구조 그대로 올려야 홈 화면 추가·오프라인이 동작합니다).
3. `https://<프로젝트>.pages.dev` 주소가 나오면 열어 봅니다. 상단 안내가 **"실연동 · 계산 API … 연결"** 이면 정상입니다.
4. ①-5로 돌아가 Render의 `SAJU_ALLOWED_ORIGIN` 에 이 주소를 넣고 **Save**(재배포 1~2분).
5. `web/config.js`를 고친 뒤에는 Cloudflare Pages에서 **Create new deployment**(같은 `web` 폴더 다시 업로드)로 반영합니다.

---

## ④ 확인: 카톡 링크 미리보기 · O/X 응답 · `admin.html`

- [ ] **카톡 미리보기** — 카톡에서 `https://<프로젝트>.pages.dev` 주소를 보내면 제목(`사주 참고 — 120조후 기후 참고 도구`), 설명, `og-image.png`(1200×630) 카드가 보입니다. 안 보이면 카톡 캐시 문제이니 몇 분 뒤 다시 보내거나 주소 끝에 `?v=1`을 붙여 봅니다.
- [ ] **폰 카톡 인앱 브라우저**에서 열기 → `샘플 결과 보기`(또는 `계산하기`) → 원국 4주 · 기후 4축 · 10대운 · 세운 표가 표시됩니다(360px 폭에서 가로 넘침 없음).
- [ ] **O/X 응답** — 맨 아래 "본인 직접 O/X 3문항"에서 O/X/건너뜀을 3개 고르고 **본인 O/X 제출** → "저장했습니다(허용 키 6개만 전송)" 안내가 나옵니다.
- [ ] **Firebase 콘솔** → Firestore → `saju_feedback` 컬렉션에 문서 1건이 생겼고, 필드가 정확히 6개(`sig`, `engine_version`, `has_boundary`, `climate_label`, `user_ox`, `created_at`)인지 확인합니다. (이름·연락처·생년월일시 원문 필드는 없습니다.)
- [ ] **`admin.html`** — `https://<프로젝트>.pages.dev/admin.html` → **Google로 로그인** → ②에서 `adminEmail()`에 넣은 **관리자 이메일만** 집계(총 건수 · 경계 30분 내/외 · 기후 라벨별 O/X/skip · 엔진 버전)가 보입니다. 다른 계정은 `permission-denied` 안내가 나옵니다.
- [ ] **외부 무단 조회 차단** — 로그아웃 상태에서 `saju_feedback` 문서를 읽으려 하면 규칙이 거부(403 `permission-denied`)합니다. `firestore.rules`가 `read`는 `isAdmin()`만, `create`는 비로그인 허용(스키마 검증 통과분만), `update`·`delete`는 전면 차단입니다.

---

## 0원 유지 메모 · 자주 나는 문제

- **무료 한도** — Render Free: 월 750시간(서비스 1개면 24시간 켜 둬도 무료, 유휴 시 잠듦) / Cloudflare Pages Free: 정적 대역폭 무료 / Firebase Spark: Firestore 1 GiB·하루 읽기 5만·쓰기 2만 회. 익명 O/X는 하루 수만 건도 여유가 있습니다.
- **계산이 안 될 때** — `https://<API 주소>/api/health` 를 한 번 열어 잠든 서버를 깨우고 30초 뒤 다시 시도. 계속 실패하면 Render `SAJU_ALLOWED_ORIGIN` 에 Pages 주소가 정확히(https, 끝 `/` 없이) 들어갔는지 확인.
- **O/X가 `permission-denied`** — 규칙 게시 여부, `engine_version == 'v0.3'` · 허용 키 6개 · 기후 라벨 정규식을 바꾸지 않았는지 확인.
- **`admin.html` 로그인이 거부될 때** — `firestore.rules`의 `adminEmail()` 이메일 철자와, 로그인한 구글 계정이 같은지 확인 후 규칙을 다시 게시.
- **되돌리기** — `web/config.js`의 `API_BASE_URL`을 `""`, `FIREBASE_CONFIG`를 `null`로 바꾸면 서버·Firestore 없이도 정적 데모로 화면이 그대로 열립니다.
- 더 자세한 항목별 점검표는 같은 폴더의 `DEPLOY_GUIDE.md` 를 보세요.
