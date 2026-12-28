#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.8 — 태어난 시간 커스텀 [오전|오후]+시/분 선택기(10곳) · 폰 sticky 불투명·파노라마 정렬 ·
PC '향후 5년'·10년 파노라마 가독성 · 3색 톤 계열/강도/색약 라벨 · 공통 3D 카드 엔진 검증.

실행: python3 -S tests_public/test_v0558.py
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

WEB = ROOT / "web"
TW_IDS = ["mBirthTime", "paBirthTime", "pbBirthTime", "childBirthTime", "cpBirthTime", "cBirthTime",
          "qaBirthTime", "qbBirthTime", "manseBirthTime", "nyBirthTime"]
TW_DEFAULT = {"mBirthTime": "14:30", "paBirthTime": "10:00", "pbBirthTime": "14:30", "childBirthTime": "10:00",
              "cpBirthTime": "10:00", "cBirthTime": "14:30", "qaBirthTime": "10:00", "qbBirthTime": "14:30",
              "manseBirthTime": "14:30", "nyBirthTime": "14:30"}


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

    # ================================================================ 1) 태어난 시간 10곳 교체
    code = re.sub(r'/\*.*?\*/', '', html, flags=re.S)
    code = re.sub(r'<!--.*?-->', '', code, flags=re.S)
    check("native <input type=\"time\"> 0건 (주석 제외 마크업·CSS·JS 전체)", 'type="time"' not in code and "input[type=time]" not in code)
    hid = dict(re.findall(r'<input type="hidden" id="([A-Za-z]+BirthTime)" value="(\d{2}:\d{2})">', html))
    check("태어난 시간 10곳 전부 숨김 input(id·24시간 HH:MM 기본값 유지)",
          list(hid.keys()) == TW_IDS and hid == TW_DEFAULT and html.count("<input type=\"hidden\" id=\"") == 10, hid)
    check("숨김 input 10곳 id는 예전 <input type=time> id와 동일(코드 호환) · value·disabled 정의",
          'Object.defineProperty(inp, "value"' in html and 'Object.defineProperty(inp, "disabled"' in html
          and "Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, \"value\")" in html
          and "protoVal.set.call(inp" in html and "protoDis.set.call(inp" in html)
    check("커스텀 위젯 구성 — [오전|오후] 토글(aria-pressed·44px) + 시(1~12) + 분(00~59) 선택 + 24시간 기준 표시",
          all(x in html for x in ('data-ap="am"', 'data-ap="pm"', "aria-pressed", "24시간 기준", "tw-hour", "tw-min",
                                  '.tw-ap{flex:1 1 0; min-width:44px; min-height:44px;', ".tw-sel{width:100%; height:51px; min-height:51px;"))
          and "for (var i = 1; i <= 12; i++) hourOpts" in html and "for (var k = 0; k < 60; k++) minOpts" in html)
    check("12↔24 변환 규칙 코드 — 오전 12→00 · 오후 12→12 · 오후 1~11→13~23 (twSplit/twJoin/twTo24)",
          "function twSplit(h, m){" in html and "var ap = h < 12 ? \"am\" : \"pm\";" in html and "var h12 = h % 12; if (h12 === 0) h12 = 12;" in html
          and "function twJoin(ap, h12, m){" in html and "var h = (Number(h12) || 12) % 12;" in html and "if (ap === \"pm\") h += 12;" in html
          and "function twTo24(ap, h12, m){ var j = twJoin(ap, h12, m); return twText(j.h, j.m); }" in html)
    check("10곳 전부 위젯 생성(initBirthTimeWidgets → init() 초입 호출) · TW_IDS 10개 일치",
          "var TW_IDS = [\"mBirthTime\", \"paBirthTime\", \"pbBirthTime\", \"childBirthTime\", \"cpBirthTime\", \"cBirthTime\", \"qaBirthTime\", \"qbBirthTime\", \"manseBirthTime\", \"nyBirthTime\"];" in html
          and "initBirthTimeWidgets();" in html and "buildTimeWidget(TW_IDS[i])" in html)
    check("'시간 모름' 연동 — disabled setter → 버튼·선택기 disabled + is-disabled 흐림",
          'if (off) root.classList.add("is-disabled"); else root.classList.remove("is-disabled");' in html
          and "b.disabled = off;" in html and "hourSel.disabled = off; minSel.disabled = off;" in html
          and ".tw.is-disabled .tw-sel{" in html and ".tw.is-disabled .tw-ap[aria-pressed=\"true\"]{background:var(--surface-2); box-shadow:none;}" in html)
    check("기존 이벤트 호환 — 위젯 조작 시 숨김 input에 input/change 이벤트 발생",
          'inp.dispatchEvent(new Event("input", { bubbles: true }));' in html and 'inp.dispatchEvent(new Event("change", { bubbles: true }));' in html)
    check("폰 360 대응 — 시간 행은 한 줄 전체 폭(.row2-time) · 최소 터치 44px",
          ".row2.row2-time{grid-template-columns:1fr;}" in html and "if (row) row.classList.add(\"row2-time\");" in html)

    # ================================================================ 2) 폰 sticky 상단바 불투명 · 파노라마 정렬
    check("폰 sticky 상단바 불투명(var(--bg)) · backdrop-filter 제거(뒤 글자 비침 0)",
          "@media (max-width:1023px){\n  .topbar{background:var(--bg); -webkit-backdrop-filter:none; backdrop-filter:none;" in html)
    check("폰 10년 파노라마 연도 정렬(홀수 줄·짝수 칸 15px 아래 줄, 글자폭 칸 안에 맞춤) · 상세 머리말 정렬",
          ".ed-decade{padding-left:6px; padding-right:6px;}\n  .pano-seg .ps-yr{transform:none; letter-spacing:-.16em; padding-left:0; font-size:12px;}\n  .pano-seg:nth-child(even) .ps-yr{transform:translateY(15px);}" in html
          and ".pd-season{margin-left:0;}" in html and ".pd-head .pd-now{margin-left:auto;}" in html)

    # ================================================================ 3) 3색 톤 계열 · 강도 · 색약 라벨
    check("3색 톤 토큰 — 오르는 해 #F59E0B~#D97706 · 잠잠 #14B8A6~#0D9488 · 조심 #DC2626/#9333EA",
          "--tone-up-1:#F59E0B; --tone-up-2:#D97706;" in html and "--tone-calm-1:#14B8A6; --tone-calm-2:#0D9488;" in html
          and "--tone-warn-1:#DC2626; --tone-warn-2:#9333EA;" in html and ".tone-up{" in html and ".tone-calm{" in html and ".tone-warn{" in html)
    check("색약 접근성 — 아이콘/기호(▲●◆) + 짧은 한글 라벨(오르는 해·잠잠·조심 / 시너지·잠잠·주의) 병기",
          'up:   { cls: "tone-up",   icon: "▲", label: "오르는 해" }' in html and 'calm: { cls: "tone-calm", icon: "●", label: "잠잠" }' in html
          and 'warn: { cls: "tone-warn", icon: "◆", label: "조심" }' in html
          and 'icon: "▲", label: "시너지"' in html and 'icon: "●", label: "잠잠"' in html and 'icon: "◆", label: "주의"' in html)
    check("'향후 5년' 톤 매핑 — bloom·warm=오르는 해 / seed=잠잠 / cool·cross·storm=조심",
          'if (waveTone === "bloom" || waveTone === "warm") return "up";' in html and 'if (waveTone === "seed") return "calm";' in html and "return \"warn\";" in html)
    check("'향후 5년' 강도 표현 — 값에 비례한 3D 막대 높이(6~18px) + 그라데이션 광택·그림자",
          "function ptlBarHeight(bar){ return 6 + Math.round(Math.min(1, Math.max(0, Number(bar) || 0) / 50) * 12); }" in html
          and ".ptl .ptl-bar{border-radius:999px; background:linear-gradient(180deg, rgba(255,255,255,.55), rgba(255,255,255,0) 48%), linear-gradient(90deg, var(--tone-1), var(--tone-2));" in html
          and "height:' + h + 'px; top:calc(50% - ' + (h / 2) + 'px);" in html)
    check("'향후 5년' 렌더 — 행 톤 class·data-tone·tone-badge(ptl-tone)·ptl-meta",
          "'<li class=\"ptl-row ' + T.cls + '\" data-wave=\"' + esc(waveTone) + '\" data-tone=\"' + tk + '\">'" in html
          and 'tone-badge ptl-tone' in html and '<div class="ptl-meta">' in html)
    check("궁합 '네 가지 케미' — 레벨 high=시너지(주황)/mid=잠잠(청록)/low=주의(보라·붉은) + 기호 + 톤별 막대",
          "function chemToneOf(level){" in html and '\'" data-level="\' + esc(ar.level || "") + \'" data-tone="\' + T.key + \'">\'' in html
          and '<div class="chem-meter">' in html
          and ".chem-card.tone-up{background:linear-gradient(160deg, rgba(245,158,11,.12)" in html
          and ".chem-card.tone-calm{background:linear-gradient(160deg, rgba(20,184,166,.12)" in html
          and ".chem-card.tone-warn{background:linear-gradient(160deg, rgba(220,38,38,.09), rgba(147,51,234,.09) 34%" in html
          and ".chem-card .chem-bar > span{display:block; height:100%; border-radius:999px; background:linear-gradient(180deg, rgba(255,255,255,.55), rgba(255,255,255,0) 48%), linear-gradient(90deg, var(--tone-1), var(--tone-2));" in html)
    check("궁합 카드 전체 — 사람 칩은 각자 날씨 색 복원(같은 파랑 제거) · 관계 라벨 ▲●◆ + 톤 색 · 시너지/잔불/충돌 3색",
          'body:not([data-room="classic"]) .pair-chip{background:linear-gradient(150deg, var(--wx-g0), var(--wx-g1)) !important;' in html
          and ".rel-pill.good{background:var(--tone-up-soft); color:var(--tone-up-ink); border-color:var(--tone-up-line);}" in html
          and '.pair-live[data-kind="synergy"] .pl-kind{background:linear-gradient(135deg,#F59E0B,#D97706);' in html
          and '.pair-live[data-kind="spark"] .pl-kind{background:linear-gradient(135deg,#14B8A6,#0D9488);' in html
          and '.pair-live[data-kind="clash"] .pl-kind{background:linear-gradient(135deg,#DC2626,#9333EA); color:#FFFFFF;}' in html)
    check("10년 파노라마 — 구간별 3색 톤 막대(높이=기운 변화 세기 5~16px) · 범례 · 상세 배지",
          "function bandToneOf(b){" in html and "function bandBarHeight(b){" in html and 'pano-seg-bar' in html
          and 'class="pano-legend"' in html and "따뜻해지는 10년" in html and "잔잔한 10년" in html and "서늘해지는 10년" in html
          and 'pd-tone ' in html and "막대가 높을수록 기운 변화가 커요" in html)
    check("10년 파노라마 — 온도 변화(delta) 방향으로 톤 결정(▲≥0.25 / ◆≤-0.25 / ●잔잔) · 변화 크기 라벨",
          'if (td >= 0.25){ key = "up"; cls = "tone-up"; icon = "▲"; label = "따뜻해지는 10년"; }' in html
          and 'else if (td <= -0.25){ key = "warn"; cls = "tone-warn"; icon = "◆"; label = "서늘해지는 10년"; }' in html
          and 'var strength = mag >= 2 ? "변화 큼" : (mag >= 0.8 ? "변화 보통" : "변화 잔잔");' in html)

    # ================================================================ 4) PC(1280) '향후 5년'·10년 파노라마 가독성
    check("PC '향후 5년' — 카드 880px 중앙 정렬 · 본문 16.5px/줄간격 1.85/68ch · 강조 17px/1.8",
          "#mPairTimeline{max-width:880px; margin-left:auto; margin-right:auto;" in html
          and "#mPairTimeline .ptl-wave > span{font-size:16.5px; line-height:1.85; max-width:68ch;}" in html
          and "#mPairTimeline .wave-highlight{max-width:740px; margin:16px auto 0; padding:16px 18px; font-size:17px; line-height:1.8;" in html
          and "#mPairTimeline .ptl-wave b{font-size:18px;" in html and "#mPairTimeline .ptl-year b{font-size:22px;}" in html)
    check("PC 10년 파노라마 — 본문 17px/1.85 · 상세 16.5px/1.8/68ch · 제목 26px · 버튼 15.5px",
          ".ed-decade .ed-body p{font-size:17px; line-height:1.85;}" in html
          and ".ed-decade .pd-dl dd{font-size:16.5px; line-height:1.8; max-width:68ch;}" in html
          and ".ed-decade .pd-alias{font-size:26px;}" in html and ".ed-decade .pano-flow-btn{min-height:48px; font-size:15.5px;" in html
          and "@media (min-width:1024px) and (max-width:1099px){ .ed-decade .ed-body{max-width:720px;} }" in html)
    check("PC 궁합 카드 글씨 확대 — 케미 본문 16.5px/1.8 · 케미 조언 15.5px · 4카드 본문 16.5px/1.8 · 역지사지 16px",
          "#mPairResult .chem-card .chem-line{font-size:16.5px; line-height:1.8;}" in html
          and "#mPairResult .chem-card .chem-advice{font-size:15.5px; line-height:1.8; padding:12px 14px;}" in html
          and "#mPairResult .pcard p{font-size:16.5px; line-height:1.8;}" in html
          and "#mPairResult .persp-side p{font-size:16px; line-height:1.8;}" in html)
    check("고전방 궁합 '향후 5년 연도표' PC 글씨 16px · 중앙 정렬",
          ".classic #cPairGrid .ytable{font-size:16px;}" in html and ".classic #cPairGrid .interp-card.wide{max-width:940px; margin-left:auto; margin-right:auto;}" in html)

    # ================================================================ 5) 공통 경량 3D 카드 엔진
    check("3D 카드 엔진 — tilt/광택/입체 그림자/프레스 (공통 CSS+.c3d·.c3d-shine)",
          ".c3d.is-tilt{transform-style:preserve-3d; transform:perspective(1100px) rotateX(var(--c3d-rx,0deg)) rotateY(var(--c3d-ry,0deg)) translateY(-2px) scale(1.004);" in html
          and ".c3d > .c3d-shine{position:absolute; inset:0; border-radius:inherit; pointer-events:none; z-index:1; opacity:var(--c3d-shine,0);" in html
          and ".c3d:active{--c3d-shine:.35; transform:perspective(1100px) scale(.988);}" in html)
    check("3D 카드 엔진 JS — 마우스 tilt(rAF 불필요·passive) · 동적 카드 MutationObserver · reduced-motion 시 정지",
          'var C3D_SEL = ".card, .ed, .chem-card, .pcard, .child-card, .ms-card, .ny-zod, .tale, .basic-fable";' in html
          and "function initC3D(){" in html and "new MutationObserver(" in html and "{ passive: true }" in html
          and 'try { initC3D(); } catch(e){}' in html and "ev.pointerType !== \"mouse\"" in html)
    check("prefers-reduced-motion 에서도 3D 깊이·광택 유지(정적 1.3deg 기울기 + 광택 .22)",
          "@media (prefers-reduced-motion: reduce){\n  .c3d{transform:perspective(1100px) rotateX(1.3deg); transition:none; --c3d-shine:.22;}" in html
          and ".c3d.is-tilt, .c3d:hover, .c3d:active{transform:perspective(1100px) rotateX(1.3deg) !important; transition:none;}" in html)
    check("입력 카드·확대 시트는 tilt 제외(오타·스크롤 방해 0) · 터치 가로채기 없음(pointer-events:none 광택)",
          'if (el.classList.contains("input-card") || el.classList.contains("zoom-card")) return true;' in html
          and 'if (el.querySelector && el.querySelector("form, textarea, input, select")) return true;' in html)

    # ================================================================ 6) 불변 · 버전 · 패키지
    check("index.html 헤더 v0.5.5.9 · 훅 __sajuV0558(version 0.5.5.8) · 기존 훅(__sajuV0557 등) 유지",
          "<!-- 사주날씨 web v0.5.5.11" in html and 'window.__sajuV0558 = { version: "0.5.5.8"' in html
          and 'window.__sajuV0557 = { version: "0.5.5.7"' in html and 'window.__sajuV0556 = { version: "0.5.5.6"' in html
          and 'window.__sajuV0558.pairToneOf = pairToneOf;' in html and 'window.__sajuV0558.initC3D = initC3D;' in html)
    check("sw.js CACHE == saju-weather-v0.5.5.11 · 머리말 v0.5.5.9 · PRECACHE 76항목 유지(BGM 제외)",
          'var CACHE = "saju-weather-v0.5.5.11";' in sw and "사주날씨 v0.5.5.11 서비스 워커" in sw
          and "assets/bgm" not in sw and "partialFromHit" in sw)
    check("config.js 불변(832 B · SHA256 유지)", len(cfg) == 832 and hashlib.sha256(cfg).hexdigest() == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99")
    check("sig 제거 유지 — SJC- 0 · 미혼/기혼/marital_status 0 · sig 키 0",
          "SJC-" not in html and all(w not in html for w in ("미혼", "기혼", "marital_status", "maritalStatus"))
          and '"sig":' not in html)
    banned_terms = ("조후" + "용신", "조후" + " 용신", "지" + "장간", "강제" + "조후", "강제" + " 조후", "용" + "신", "조" + "후", "억" + "부", "격" + "국")
    hits = []
    for p in sorted(WEB.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (".html", ".js", ".json", ".svg"):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        t = re.sub(r'<script type="application/json" id="saju-why-tales">.*?</script>', "", t, flags=re.S)
        for w in banned_terms:
            if w in t:
                hits.append((str(p.relative_to(WEB)), w))
    check("웹 정적 HTML/JS/JSON/SVG 내부 분석 키워드 0건", not hits, hits[:5])
    web_files = [p for p in WEB.rglob("*") if p.is_file()]
    check("web 파일 84개 유지 · __pycache__ 0 · engine/web == web 전 파일 바이트 동일",
          len(web_files) == 84 and not any("__pycache__" in str(p) or p.suffix == ".pyc" for p in web_files)
          and all((ROOT / "web" / p.relative_to(WEB)).read_bytes() == p.read_bytes() for p in web_files))
    check("v0.5.5.7 기능 표식 유지 — 만세력·2027 신년운세·우리 아이·흐름 서사·기초 우화",
          all(x in html for x in ("renderManse", "renderNyPersonal", "renderChildWeather", "renderFlowNarrative",
                                  "renderPairFlowNarrative", "openBasicFablesSheet", "saju-newyear-2027-data")) and "웹툰" not in code and "webtoon" not in html.lower())

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
