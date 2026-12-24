/* 사주 v0.3 웹 공개 설정 예시 — 이 파일을 config.js 로 복사한 뒤 값을 채우세요.
 * (이 패키지의 config.js 는 빈 값으로 들어 있어, 그대로 열면 정적 데모 모드로 동작합니다.)
 *
 * 주의
 * - 여기에 적는 값은 브라우저에 그대로 내려가는 "공개" 설정입니다.
 * - Firebase 서비스 계정 키·Admin SDK 비밀 키·결제 키 등 비밀값은 절대 넣지 마세요.
 * - API_BASE_URL 이 비어 있으면 내장 DATASETS/PAIR_SAMPLES(정적 데모)로 자동 폴백합니다.
 */
window.SAJU_CONFIG = {
  // ① 계산 API 주소 — api/server.py 를 배포한 주소. 끝에 / 없이. 예: "https://saju-api.example.com"
  API_BASE_URL: "https://YOUR-API-HOST.example",

  // ② Firebase 웹 앱 설정 — Firebase 콘솔 → 프로젝트 설정 → 내 앱 → SDK 설정 및 구성(웹).
  //    null 이면 O/X 제출 버튼은 "정적 데모: 저장 payload 미리보기"만 표시하고 전송하지 않습니다.
  FIREBASE_CONFIG: {
    apiKey: "YOUR_FIREBASE_WEB_API_KEY",
    authDomain: "YOUR_PROJECT_ID.firebaseapp.com",
    projectId: "YOUR_PROJECT_ID",
    storageBucket: "YOUR_PROJECT_ID.firebasestorage.app",
    messagingSenderId: "YOUR_MESSAGING_SENDER_ID",
    appId: "YOUR_APP_ID"
  }
};
