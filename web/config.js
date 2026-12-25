/* 사주날씨 웹 공개 설정 (v0.5.1).
 * BRAND_NAME 한 줄만 바꾸면 헤더·타이틀·공유카드·OG(동적 적용 가능한 범위)가 바뀝니다. 임시 가칭 "사주날씨".
 * API_BASE_URL 은 계산 API(Render) 주소입니다 — 끝에 / 없이.
 * FIREBASE_CONFIG 를 null 로 두면 O/X 검증 모드의 제출은 "정적 데모: 저장 payload 미리보기"만 보여 줍니다(아무것도 전송하지 않음).
 * SITE_URL 은 공유 카드 하단에 표시할 주소(선택).
 * 여기에 적는 값은 브라우저에 그대로 내려가는 "공개" 설정입니다. 비밀값은 절대 넣지 마세요.
 */
window.SAJU_CONFIG = {
  BRAND_NAME: "사주날씨",
  API_BASE_URL: "https://saju-api-vzb1.onrender.com",
  FIREBASE_CONFIG: null,
  SITE_URL: "https://saju-web.samsun0104261.workers.dev"
};
