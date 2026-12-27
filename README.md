# 사주날씨 — 120조후 · 진태양시 기준 사주 계산 + 사주 날씨 풀이 (v0.5.5 배포 패키지)

생년월일시로 **원국 4주 · 기후 4축 · 10대운 · 세운**과 『궁통보감』 120조후 한난조습 균형을 계산하고,
그 계산값만으로 **현대적 풀이방(기본)** 과 **고전 풀이방(전환)** 두 화면을 보여 주는 서비스입니다.
점수·길흉을 단정하지 않고, 카드마다 계산 근거 1줄과 함께 사실만 표시합니다. (LLM·외부 API 없음, 0원)

- **현대적 풀이방(기본)**: `나는 어떤 날씨의 사람일까?` — 생년월일 8자리 숫자 한 칸 → `내 날씨 보기`
  → ① 날씨 카드(조후 10종 별명 + 부제 + `시간에 따라 달라질 수 있어요` 배지) ② 온도·습도 2줄 스펙트럼 바
  ③ 강점 2 · 조심 1 배지 ④ 10년 날씨 띠(`지금 여기` · 다음 변화 D-day · 구간 터치로 상세 펼침)
  ⑤ 생활말 풀이 카드(일·돈·관계·몸: 결론·장면·해볼 것, 한 줄 40자 이내) ⑥ 공유 카드(SVG 1080×1920 → Canvas → PNG)
  ⑦ 안전 문구 5종. 본문에 한자·명리 용어 0개.
  **v0.5.3 — 8대 풀이 카드**: ① 핵심 정체성(내 띠 3D 피규어 · 별명 · 한마디 정의 · 계절 16:9 배경) ② 성격(겉모습 vs 속마음) · 대인관계
  ③ 일 · 돈 · 재물 스타일 ④ 연애 · 결혼 스타일 ⑤ 건강 · 컨디션 리듬 ⑥ 10년마다 바뀌는 날씨 풍경(달리는 내 띠 피규어 + 파노라마)
  ⑦ 2027 정미년(입춘 2027-02-04 기준) 상반기 · 하반기 · 4계절 · 12절기 흐름 ⑧ 지금 당장 해볼 실천 3가지
  + 옥황상제 루프 영상과 열두 띠 정원(12지 3D WebP) · PWA(`manifest.json` · `sw.js` · 아이콘 · 홈 화면에 추가).
  **v0.5.4 — 옵시디언 & 샴페인 리디자인 · 매거진 개편(0원)**: ① 3D 부적 카드(앞: 3D 띠 피규어 + 타입명 1줄 + 상징 줄 / 뒤: 핵심 기질 · 여덟 글자 수 · 수호 번호 — 틸트·드래그·탭/스와이프/키보드 플립 · 포일 광택)
  ② `내 캐릭터에게 물어보기` — 띠 수호신 말투로 빠른 질문 칩 8개에 깊이 답하는 무료 프로토타입(외부 AI API 0원, 자유 질문은 "곧 오픈" 안내) + `오늘의 한 장` 카드 뒤집기
  ③ 8대 카드마다 매거진형 깊은 본문(큰 결론 1줄 + 2~3문단, 문단당 2~3문장, 15.5px · 행간 1.82, 배지·알약·게이지 제거, 시적 날씨 비유 제거)
  ④ 10년 파노라마 — 딥 옵시디언 스테이지 · 손가락 드래그 스프링 물리로 달리는 띠 피규어 · 구간별 날씨 파티클(햇살·비·눈·안개·바람·황사·성에 등)
  ⑤ 전면 무채색 컬러 시스템: 라이트 오프화이트(#F6F6F7) / 다크 딥 옵시디언(#0B0B0D~#141417) + 샴페인 1색, 9:16 공유 카드도 옵시디언 + 3D 피규어 메달리온으로 재도색.
  **v0.5.4.1 — 핀셋 수정**: 캐릭터 대화(인사·질문 칩 8·답변 8) 말투를 친근한 존댓말(~해요/~예요/~하세요)로 100% 통일(반말·존댓말 혼용 0) · 10년 파노라마 3D 띠 피규어의 원형 코인 테두리 제거(빛·그림자만).
  **v0.5.5 — 밝고 맑은 라이트 기본 + 파스텔 네온 다크 · 3D 루프 부적 카드 · 12별자리 뒷면 · 왜 사주날씨인가**: ① 첫 방문 기본을 밝고 맑은 라이트(#F4F9FF~#EAF4FF)로 고정(사용자 선택만 다크 저장) · 다크는 맑은 네이비/유리 + 민트·라벤더·피치·스카이 파스텔 형광 · ② `왜 '사주날씨'인가?` 3줄 비교 카드(입력 화면 아래 접힘) · ③ 3D 회전 양면 부적 카드 — 앞: 12지 루프 영상(480×480·3초·무음 H.264, 12종)+타입명 / 뒤: 양력 생일 기준 12별자리 3D 심볼·별빛 연결 모션·핵심 1줄(prefers-reduced-motion 존중·터치 44px+) · 무기·조심·지금·수호 번호는 카드 아래 요약 패널 · ④ 앱 아이콘 3종(192·512·apple-touch 180)을 밝은 3D 햇살·구름·별로 교체 · ⑤ 내부 분석 키워드(정적 웹) 0건.
- **고전 풀이방(전환)**: 헤더 `고전 풀이방` 버튼 — **v0.5.3 원국 전체 정통 해설 완전체**(조후용신 · 지장간·사령 · 억부 · 격국 · 십성·통근·순환 · 10대운 · 2027 정미년 절기 월운 · 세운) + 원국표·지장간·십신·합충·조후 점수(±)·억부/격국 3축·
  10대운/세운 간지·진태양시/경도/표준시 보정값·십신 순환·영수증·O/X 검증기를 전부 여기로 격리.
- **두 사람 궁합**: 핵심 카드 4종(`우리가 끌리는 이유` · `자주 부딪히는 순간` · `화해하는 법` · `올해와 내년의 우리`)에
  v0.5.2 화면 블록을 더했습니다 — A·B 겹침 스펙트럼 바 · 관계 모드 3탭(`연인·부부`/`친구·동료`/`가족`) · 4영역 케미 카드
  (`대화`/`속도`/`현실·돈`/`감정` 참고 막대 + 2줄 생활 장면) · 역지사지(`A가 보는 B`/`B가 보는 A`) · 충돌 장면 ↔ 화해 한마디 ·
  2026~2030 두 사람 2줄 타임라인 · 두 사람용 9:16 공유 카드 PNG. 총점·결혼/이별 단정 없음.
  고전방에는 기존 타이밍 궁합 표 전체.
- **v0.5.2 디자인**: 모바일 1열 앱형(360px) / PC(≥1024px) 웹사이트 레이아웃(헤더 3구역·1120px 컨테이너·2~3단 그리드·
  4단계 타이포그래피). 현대방은 다크 글래스 + 은은한 배경 빛 + 움직이는 SVG 날씨 일러스트 + 3D 틸트,
  10년 띠는 봄·여름·가을·겨울이 이어지는 가로 풍경 파노라마(SVG)와 빛나는 `지금 여기` 핀.
  고전방은 미드나잇(샴페인 골드) / 웜 아이보리(청자·골드) 갤러리 톤.
- **공유 카드**: `foreignObject` 없이 SVG 배경 → Canvas → `toBlob` PNG. 한글 웹폰트(`Pretendard`, CDN 선택 로드)를
  불러온 뒤 Canvas 글자로 출력하고, `navigator.share()` 가 없으면 PNG 다운로드로 떨어집니다.
  카드에는 생년월일·시간·이름·출생지가 들어가지 않습니다(별명·부제·온도/습도 미니 바·핵심 3줄·강점 2·조심 1·반대 계절 칩).
- **브랜드**: `web/config.js` 의 `BRAND_NAME` 한 줄(임시 가칭 `"사주날씨"`)로 헤더·타이틀·공유 카드·OG 제목이 바뀝니다.
- 계산: Python 표준 라이브러리만 사용 (`saju_engine/`, 엔진 `v0.3` + `climate_alias.py`·`weather_text.py`·`interpret.py`)
- 배포: **0원 무료 배포 순서는 [`DEPLOY_FREE_KO.md`](DEPLOY_FREE_KO.md)** · 세부 점검표는 [`DEPLOY_GUIDE.md`](DEPLOY_GUIDE.md)

## 폴더 구성

| 경로 | 내용 |
| --- | --- |
| `api/server.py`, `api/view_builders.py` | 계산 API 서버 (`GET /api/health`, `POST /api/calculate` + `interpretation`·`climate_alias`·`modern`, `POST /api/pair-timing` + `pair_summary`·`pair_cards`·`pair_chemistry`) |
| `saju_engine/` | 사주 계산 엔진 + `climate_alias.py`(10종 별명 분류·현대방 블록) · `weather_text.py`(현대방 문구 단일 원본) · `interpret.py`(고정 코드 한글 풀이·궁합 카드) · `pair_chemistry.py`(v0.5.2 궁합 화면 블록·문구 단일 원본) · `modern_deep.py`(v0.5.3 현대방 8대 풀이 카드·입춘 띠 판정) · `editorial_v054.py`(v0.5.4 매거진 본문·부적 카드·캐릭터 대화·오늘의 한 장) · `classic_essay.py`(v0.5.3 고전 정통 해설) · `johu_chain.py`(v0.5.5 조후 체인·방향 점수·沖 단서, 연구용 미검증) · `constellation.py`(v0.5.5 양력 생일 12별자리 표) |
| `web/` | 정적 웹 — `index.html`, `admin.html`, `config.js`, `firestore.rules`, `_headers`, `favicon.svg`, `og-image.png`, `manifest.json`, `sw.js`, `assets/`(12지·4계절 WebP, 12지 루프 영상 `zodiac/loop/*.mp4` 12종, 옥황상제 정지본·루프 영상, PWA 아이콘) |
| `docs/ACCURACY_AND_LIMITS.md` | 정확도·한계 문서 (§14 v0.5.1 별명 매핑표, §15 v0.5.2 궁합 영역 지표, §16 v0.5.3 8대 카드·고전 해설·2027 월운, §17 v0.5.4 매거진 본문·부적 카드·캐릭터 대화·오늘의 한 장, §18 v0.5.4.1 대화 말투 통일·파노라마 테두리, §19 v0.5.5 조후 체인·방향 점수·沖 재검증 설계·라이트 기본·3D 루프·12별자리) |
| `tests_public/` | `test_public_smoke.py` · `test_interpret_v05.py` · `test_climate_alias_v051.py` · `test_modern_copy_v051.py` · `test_pair_chemistry_v052.py` · `test_modern_deep_v053.py` · `test_classic_essay_v053.py` · `test_pwa_assets_v053.py` · `test_editorial_v054.py` · `test_web_v054.py` · `test_johu_chain_v055.py` · `test_web_v055.py` |
| `Dockerfile`, `.dockerignore`, `render.yaml` | Render 무료 플랜용 컨테이너·Blueprint 설정 |
| `DEPLOY_FREE_KO.md`, `DEPLOY_GUIDE.md` | 한글 배포 안내 |

## 로컬에서 바로 보기

```bash
# 1) 계산 API 실행 (Python 3.12, 추가 설치 없음)
python3 -S api/server.py --host 127.0.0.1 --port 8787
# → http://127.0.0.1:8787/api/health 가 {"ok":true,"engine_version":"v0.3",...} 를 반환
# 2) web/ 폴더를 정적 서버로 열고 config.js 의 API_BASE_URL 을 위 주소로 맞춘다 (또는 그대로 배포 주소 사용)
# 3) 공개용 자동 테스트 8종
python3 -S tests_public/test_public_smoke.py
python3 -S tests_public/test_interpret_v05.py
python3 -S tests_public/test_climate_alias_v051.py
python3 -S tests_public/test_modern_copy_v051.py
python3 -S tests_public/test_pair_chemistry_v052.py
python3 -S tests_public/test_modern_deep_v053.py
python3 -S tests_public/test_classic_essay_v053.py
python3 -S tests_public/test_pwa_assets_v053.py
```

`web/index.html` 안의 `<script type="application/json" id="saju-weather-data">` 와 `saju-gz-delta` 는
`weather_text.export_table()` 과 60갑자 기후 증감표를 그대로 심은 것입니다(`test_modern_copy_v051.py` 가 일치를 검사).
구 API(v0.5, `view.modern` 없음)에 연결돼도 화면의 JS 가 같은 규칙으로 별명·대운 띠·궁합 카드를 파생해 같은 결과를 보여 줍니다.

## 개인정보

- 생년월일시는 계산 후 **저장하지 않습니다**.
- 직접 제출한 **O/X 익명 통계만** Firestore `saju_feedback`에 저장되며(설정을 켠 경우), 문서 필드는 `engine_version`, `has_boundary`, `climate_label`, `user_ox`, `created_at` **5개뿐**입니다. 설정이 비어 있으면 아무것도 전송하지 않습니다.
- **v0.5.5.5 — 결정론적 `sig` 폐지**: 이전 버전의 `sig`(`SJC-` + 16 hex, 원국 간지 4주·성별·시각 유무를 SHA-256으로 묶은 코드)는 가능한 八字 조합이 작아(약 5천만 가지) 전수 대입으로 원국 간지까지 좁힐 수 있는 **가명 코드**였고 "익명·저장하지 않아요" 약속과 충돌해 **생성·전송·저장을 중단**했습니다. API 응답(`view.sig`, `receipt.stats_schema.chart_signature`, `pair-timing`의 `chart_signature`)에도 더 이상 코드가 없습니다. 통계 집계는 `climate_label`·`user_ox`·`has_boundary`·`engine_version`만으로 충분합니다(관리자 화면 `aggregateDocs`가 쓰는 값).
- `saju_feedback` 규칙은 Firebase 콘솔에서 관리합니다(비로그인 `create`는 허용 키 5개만, `read`는 관리자만, `update`·`delete`는 차단). **이 공개 패키지에는 `firestore.rules` 파일이 포함되어 있지 않으므로** 배포 시 콘솔 규칙이 이와 같이 걸려 있는지 반드시 확인해야 합니다. 규칙이 없거나 열려 있으면 `saju_feedback` 문서를 누구나 읽을 수 있습니다.

## 이 공개 패키지에 없는 것

개인 생일 테스트 픽스처(`tests/`), 개발 도구(`tools/`), 화면 캡처(`captures/`)는 공개용 패키지에서 제외했습니다.
