#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.11 회귀 잠금 — 엔진 계기판 공개 화면(?tab=engine · #engine).

- 진입 동선: ?tab=engine / #engine / 첫 화면 작은 링크 / 푸터 링크(상단 탭 과밀 없음)
- 수치 자동 연동: fetch('./engine-metrics.json') 동적 렌더 · HTML 수기 하드코딩 0 · 오류 시 안내만
- 3층 분리 표기 + ④3사 교차 ⑤문장 품질 ⑥버전별 이력 + 검증 방법 1줄
- 다크 3D 계기판 CSS(게이지·바늘·원호·카드 깊이)·라이트/다크 대응·44px 터치
- 버전·불변(config.js)·금지 문자열·engine-metrics.json 잠금

실행: python3 -S tests_public/test_v05511.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:260]) if (detail and not cond) else ""))

    html = (WEB / "index.html").read_text(encoding="utf-8")
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    cfg = (WEB / "config.js").read_bytes()

    # ================================================================ 1) 버전 · 불변 · 배포 자산
    check("sw.js CACHE == saju-weather-v0.5.5.11 · 머리말 v0.5.5.11 · install/activate/fetch 유지",
          'var CACHE = "saju-weather-v0.5.5.11";' in sw and "사주날씨 v0.5.5.11 서비스 워커" in sw
          and 'addEventListener("install"' in sw and 'addEventListener("activate"' in sw and 'addEventListener("fetch"' in sw)
    m = re.search(r"var PRECACHE = (\[.*?\]);", sw, re.S)
    pre = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    check("sw.js PRECACHE 76항목 · ./engine-metrics.json 포함 · 전원 실파일",
          len(pre) == 76 and "./engine-metrics.json" in pre
          and all((WEB / x[2:]).is_file() for x in pre if x.startswith("./") and x not in ("./", "./index.html")),
          (len(pre), [x for x in pre if x.startswith("./") and x not in ("./", "./index.html") and not (WEB / x[2:]).is_file()]))
    check("index.html 헤더 v0.5.5.11 · 훅 __sajuV05511(0.5.5.11) · 기존 훅 __sajuV05510·__sajuV0559 유지",
          "<!-- 사주날씨 web v0.5.5.11" in html and 'window.__sajuV05511 = { version: "0.5.5.11"' in html
          and 'window.__sajuV05510 = { version: "0.5.5.10"' in html and 'window.__sajuV0559 = { version: "0.5.5.9"' in html)
    check("config.js 불변 832 B · sha256 b7873034…e5d99",
          len(cfg) == 832 and hashlib.sha256(cfg).hexdigest() == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99")
    code = re.sub(r"/\*.*?\*/", "", html, flags=re.S)
    code = re.sub(r"<!--.*?-->", "", code, flags=re.S)
    check("금지 문자열 0 — 01:46 · 2026-02-03 20:02 · 역지사지 · SJC- · 미혼 · 기혼 · marital_status · type=\"time\"",
          all(x not in html for x in ("01:46", "2026-02-03 20:02", "역지사지", "SJC-", "미혼", "기혼", "marital_status"))
          and 'type="time"' not in code)

    # ================================================================ 2) 진입 동선 · 라우팅
    check("entryFromLocation — ?tab=engine · #engine 해시 인식 (신년운세 다음, 기존 6종 유지)",
          'if (/(?:^|[?&])tab=engine(?:&|$)/.test(q) || h === "#engine"' in html
          and 'return "engine";' in html
          and all(k in html for k in ('tab=pair', 'tab=child', 'tab=(?:manseryeok|manse)', 'tab=(?:newyear|2027)', 'tab=chart', 'tab=classic')))
    check("applyEntryFromLocation — engine 이면 modern 방 고정 · 탭 목록에 engine 포함",
          'e === "newyear" || e === "engine"){ state.tab = e; if (e === "engine") state.room = "modern"; }' in html)
    check("syncPanels — engine 탭에서 roomEngine만 표시 · roomModern/Classic/Manse/NewYear 숨김 · 주소 ?tab=engine",
          'var eng = (tab === "engine");' in html and '$("roomModern").hidden = !(modern && !manse && !ny && !eng);' in html
          and 'if ($("roomEngine")) $("roomEngine").hidden = !eng;' in html
          and '(tab === "engine" ? "?tab=engine" : "")' in html)
    check("selectTab('engine') → loadEngineMetrics 호출 · setRoom 시 engine은 chart로 복귀",
          'if (which === "engine"){ try { loadEngineMetrics(); } catch(e){} }' in html
          and 'state.tab === "newyear" || state.tab === "engine") state.tab = "chart";' in html)
    check("init — initEngine() 호출 · 계기판 제목(엔진 계기판) 전환/복귀",
          'try { initEngine(); } catch(e){}' in html and 'BRAND_NAME + " — 엔진 계기판 | 공개 검증 수치"' in html)
    check("첫 화면 작은 진입 링크 — heroEngineLink · href=?tab=engine · 문구 '엔진 계기판' (상단 탭 과밀 0: tabBtnEngine 없음)",
          'id="heroEngineLink" href="?tab=engine"' in html and "엔진 계기판" in html
          and 'tabBtnEngine' not in html and html.count('class="tab" id="tabBtn') == 4)
    foot = html[html.index('<footer class="site-footer">'):html.index("</footer>")]
    check("푸터 — footerEngineLink · href=?tab=engine · 문구 '엔진 계기판' · 관리자 링크 0 유지",
          'id="footerEngineLink" href="?tab=engine"' in foot and "엔진 계기판" in foot and "admin.html" not in foot and "footerAdminLink" not in foot)
    check("계기판 화면 골격 — #roomEngine(hidden) · #engineLoading · #engineError(hidden) · #engineRetryBtn · #engineBoard(hidden)",
          'id="roomEngine" class="room engine-room" hidden' in html and 'id="engineLoading" role="status"' in html
          and 'id="engineError" role="alert" hidden' in html and 'id="engineRetryBtn"' in html and 'id="engineBoard" hidden' in html
          and 'id="engBackBtn"' in html and 'aria-label="엔진 계기판 — 공개 검증 수치"' in html)

    # ================================================================ 3) 수치 자동 연동 (수기 하드코딩 0)
    a = html.index("  /* ================= v0.5.5.11 — 엔진 계기판 공개 화면")
    b = html.index("  /* ================= 초기화 ================= */")
    mod = html[a:b]
    r0 = html.index('<!-- ======================= 엔진 계기판 (v0.5.5.11)')
    r1 = html.index("</main>", r0)
    room = html[r0:r1]
    check("수치 자동 연동 — fetch(ENGINE_METRICS_URL='./engine-metrics.json', {cache:'no-store'}) · schema 검증",
          'var ENGINE_METRICS_URL = "./engine-metrics.json";' in mod and 'fetch(ENGINE_METRICS_URL, { cache: "no-store" })' in mod
          and 'met.schema !== "saju-weather-engine-metrics/v1"' in mod)
    banned = ["4,344", "4344", "12.9", "98.5", "13.4", "18.1", "19.8", "0.053", "27.2", "14.1", "0.921", "0.2015",
              "1,200", "1200", "177", "205", "88", "134", "2027-02-04", "10:46", "2026-12-28", "5,859"]
    hit_mod = [t for t in banned if t in mod]
    hit_room = [t for t in ["4,344", "12.9", "98.5", "13.4", "18.1", "2027-02-04", "10:46", "304", "205", "88", "134", "88명"] if t in room]
    check("HTML 골격·계기판 JS 모듈에 실측 수치 리터럴 하드코딩 0 (전부 JSON에서 주입)",
          not hit_mod and not hit_room and "innerHTML" in mod and "esc(" in mod, {"mod": hit_mod, "room": hit_room})
    check("오류 경로 — 파일 실패 시 상태 error · 안내 문구만 표시(가짜 숫자 폴백 없음)·다시 불러오기",
          'ENGINE_STATE.status = "error"' in mod and "지금은 계기판 수치를 불러올 수 없어요." in html
          and "검증 수치는 <code>engine-metrics.json</code> 파일에서 직접 읽어요." in html
          and "다시 불러오기" in html and "if (err) err.hidden = false;" in mod
          and "board.hidden = true; board.innerHTML = \"\";" in mod)
    check("계기판 JS — JSON 필드 직접 참조(역법·분포·AA·3사·문장·이력)",
          all(k in mod for k in ("calendar_verification", "distribution_balance", "accuracy_aa304", "confirmatory_metrics", "supplement_metrics",
                                 "legacy_reference", "dropout_reasons", "honest_verdict", "cross_check_3ai", "sentence_quality",
                                 "version_history", "lichun_2027_kst", "boundary_cases", "extreme_pct", "corr_temp_hum",
                                 "two_type_share_pct", "alias_min_pct", "alias_max_pct", "resolved_rate_pct", "hits_total", "permutations")))

    # ================================================================ 4) 3층 분리 표기 · 6개 섹션 · 문구
    check("3층 분리 제목 — ①수학·역법 검증 · ②통계 분포 균형 · ③적중도 · AA 304명 블라인드 검증",
          '"수학·역법 검증"' in mod and '"통계 분포 균형"' in mod and '"적중도 · AA 304명 블라인드 검증"' in mod
          and '>3층 분리 계기판</span>' in mod and "① 수학·역법 → ② 통계 분포 → ③ 적중도 순서예요" in mod)
    check("추가 섹션 — ④3사 교차 검수 상태 · ⑤문장 품질 · ⑥버전별 이력 · 검증 방법 1줄",
          '"3사 교차 검수 상태"' in mod and '"문장 품질"' in mod and '"버전별 이력"' in mod and "<b>검증 방법</b>" in mod)
    check("정직 표기 — 미달 그대로 · '이 화면은 적중률을 주장하지 않아요' · 기존 13.4% vs 18.1% 참고치 · 탈락 사유 표",
          "이 화면은 적중률을 주장하지 않아요." in mod and "탈락 사유별 수" in mod and "기존 지표 참고치" in mod
          and "상위 20% 연도" in mod and "10년 큰 흐름이 바뀌는 해 ±1년" in mod and "탐색용 참고 지표" in mod)
    check("버전별 이력 — JSON 10개 + 현재 v0.5.5.11(지금) 한 줄 추가",
          'var ENGINE_NOW_VERSION = "v0.5.5.11";' in mod and 'hist.push({ version: ENGINE_NOW_VERSION' in mod
          and '<span class="eng-now">지금</span>' in mod and "v0.5.5.1부터 지금까지" in mod)
    check("상단 3층 게이지 — 원호·바늘·눈금 SVG(engineArcSVG) · 100% / 기준 통과 수 / 확증 통과 수",
          "function engArcSVG(" in mod and "eng-arc-val" in mod and "eng-needle" in mod and "eng-tick" in mod
          and "engGaugeCard(\"①\"" in mod and "engGaugeCard(\"②\"" in mod and "engGaugeCard(\"③\"" in mod)

    # ================================================================ 5) 디자인 CSS — 다크 3D 계기판 · 라이트/다크 · 44px · 가로 넘침
    check("CSS 스코프 — #roomEngine 토큰 · html[data-theme=\"dark\"] #roomEngine 대응",
          "#roomEngine{" in html and 'html[data-theme="dark"] #roomEngine{' in html and "--eng-panel1:#0d1733" in html)
    check("다크 3D 계기판 요소 — cockpit 그리드·게이지 카드 깊이·원호·바늘·허브·비교 막대·스택 막대",
          all(s in html for s in (".eng-cockpit{", ".eng-cockpit::before{", ".eng-gauge-card{", ".eng-arc-track{", ".eng-arc-val{",
                                  ".eng-needle{", ".eng-hub{", ".eng-cmp-hit{", ".eng-cmp-exp{", ".eng-stack-seg[data-k=\"good\"]{",
                                  ".eng-pill.is-good{", ".eng-pill.is-bad{", ".eng-verdict{", ".eng-legacy-cmp{")))
    check("터치 영역 44px — 첫 화면 링크·뒤로가기·접힘 요약·푸터 링크 · 모바일 span2 규칙",
          ".engine-entry{display:inline-flex; align-items:center; gap:8px; min-height:44px;" in html
          and "#roomEngine .eng-back{min-height:44px;" in html
          and "#roomEngine .eng-details > summary{list-style:none; cursor:pointer; min-height:44px;" in html
          and ".site-footer a{color:var(--muted); display:inline-flex; align-items:center; min-height:44px;" in html
          and "@media (max-width:767px){ #roomEngine .eng-stat.span2{grid-column:1 / -1;} }" in html)
    check("기존 모션·접근성 가드 유지(prefers-reduced-motion 1건 · matchMedia 1건) · 가로 넘침 방지 max-width:100% 유지",
          html.count("@media (prefers-reduced-motion") == 1 and html.count('matchMedia("(prefers-reduced-motion') == 1
          and "html,body{margin:0;padding:0;max-width:100%;overflow-x:clip}" in html)

    # ================================================================ 6) engine-metrics.json 잠금 (v0.5.5.10 실측 그대로)
    mp = WEB / "engine-metrics.json"
    raw = mp.read_bytes()
    met = json.loads(raw.decode("utf-8"))
    check("engine-metrics.json 불변 — 24,806 B · sha256 563d0755…f7a · version v0.5.5.10 · 검증일 2026-12-28",
          len(raw) == 24806 and hashlib.sha256(raw).hexdigest() == "563d0755444945182f04579c56f2034138562a33be85a79606da227c0da89f7a"
          and met.get("version") == "v0.5.5.10" and met.get("verified_at") == "2026-12-28")
    check("계기판 JSON 3층 실측 그대로 — KASI 4,344 통과 · 1,200명 분포 통과 · AA 확증 6개 미달 · 3사 대기 · 문장 98.5% · 이력 10개",
          met["calendar_verification"]["all_pass"] is True and met["calendar_verification"]["kasi"]["exact_match"] == 4344
          and met["calendar_verification"]["lichun_2027_kst"] == "2027-02-04 10:46"
          and met["distribution_balance"]["status"] == "통과" and met["distribution_balance"]["n_measured"] == 1200
          and met["accuracy_aa304"]["honest_verdict"]["status"] == "미달"
          and met["accuracy_aa304"]["honest_verdict"]["confirmatory_passed_holm_0_05"] == 0
          and all(v["p_holm_redesign6"] == 1.0 and v["passed_holm_0_05"] is False
                  for v in met["accuracy_aa304"]["confirmatory_metrics"].values())
          and met["cross_check_3ai"]["status"] == "TS 본체 실행 대기" and met["cross_check_3ai"]["scores"] is None
          and met["sentence_quality"]["resolved_rate_pct"] == 98.5 and len(met["version_history"]) == 10)
    check("계기판 JSON 에 내부 분석 용어(조후·격국·억부·용신·지장간) 0건",
          not any(w in raw.decode("utf-8") for w in ("조후", "격국", "억부", "용신", "지장간")))

    print("%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
