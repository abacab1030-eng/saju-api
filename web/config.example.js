/* 사주날씨 웹 공개 설정 예시 — 이 파일을 config.js 로 복사한 뒤 값을 채우세요.
 *
 * 주의
 * - 여기에 적는 값은 브라우저에 그대로 내려가는 "공개" 설정입니다.
 * - Firebase 서비스 계정 키·Admin SDK 비밀 키·결제 키 등 비밀값은 절대 넣지 마세요.
 * - API_BASE_URL 이 비어 있으면 계산할 수 없어 "계산 서버 주소가 설정되지 않았어요" 안내만 보입니다.
 */
window.SAJU_CONFIG = {
  // ⓪ 서비스 이름 — 헤더·타이틀·공유카드·OG 제목에 반영 (임시 가칭 "사주날씨")
  BRAND_NAME: "사주날씨",

  // ① 계산 API 주소 — api/server.py 를 배포한 주소. 끝에 / 없이. 예: "https://saju-api.example.com"
  API_BASE_URL: "https://YOUR-API-HOST.example",

  // ② Firebase 웹 앱 설정 — null 이면 O/X 제출 버튼은 "정적 데모: 저장 payload 미리보기"만 표시하고 전송하지 않습니다.
  FIREBASE_CONFIG: null,

  // ③ 공유 카드 하단에 표시할 주소(선택)
  SITE_URL: "https://YOUR-WEB-HOST.example"
};
