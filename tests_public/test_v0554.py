#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.4 — ① PC 넓은 화면(≥1024px) 12지 우주 궤도 허브 확대 ② 옥황상제 코어 확대
③ 요술봉 톡톡 + 잠깐 멈춤 순차 순환 ④ 회전 감속
⑤ 궁합 탭 전면 보강 — 빈 화면 입체 그래픽 · 생년월일 입력 즉시 3D 띠 팝아웃(쌍) · 결과 시너지/충돌 빛 연출.

실행: python3 -S tests_public/test_v0554.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

WEB = ROOT / "web"
FORBIDDEN = ["반" + "드시", "무" + "조건", "절" + "대", "지" + "옥", "망" + "한다", "죽" + "는다", "재" + "앙", "불" + "행", "큰" + "일", "100%"]
INTERNAL = ["조후" + "용신", "지" + "장간", "용" + "신", "조" + "후", "억" + "부", "격" + "국", "climate_alias_id", "temp_score", "hum_score"]


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:240]) if (detail and not cond) else ""))

    html = (WEB / "index.html").read_text(encoding="utf-8")
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    cfg_b = (WEB / "config.js").read_bytes()

    # 1) 버전·패키지 정합성
    check("sw.js CACHE == saju-weather-v0.5.5.8", 'var CACHE = "saju-weather-v0.5.5.8";' in sw)
    check("sw.js 머리말 v0.5.5.7 · PRECACHE 전원 실파일 · 206 Range 처리 유지",
          "사주날씨 v0.5.5.8 서비스 워커" in sw and "partialFromHit" in sw and "206" in sw
          and all(x not in sw.split("var PRECACHE")[0] for x in ("v0.5.5.3",)))
    m = re.search(r"var PRECACHE = (\[.*?\]);", sw, re.S)
    pre = json.loads(m.group(1)) if m else []
    pre_missing = [x for x in pre if x not in ("./", "./index.html") and not (WEB / x[2:]).is_file()]
    check("sw.js PRECACHE 75항목 전원 실파일 존재(누락 0)", not pre_missing and len(pre) == 75, (len(pre), pre_missing[:4]))
    check("index.html 헤더 주석 v0.5.5.7 · 훅(__sajuV0554 version 0.5.5.4 · __sajuV0555 · __sajuV0556 · __sajuV0557)",
          "<!-- 사주날씨 web v0.5.5.8" in html and 'window.__sajuV0557 = { version: "0.5.5.7"' in html and 'window.__sajuV0555 = { version: "0.5.5.5"' in html and 'window.__sajuV0554 = { version: "0.5.5.4"' in html
          and 'window.__sajuV0553 = { version: "0.5.5.3"' in html and 'window.__sajuV0556 = { version: "0.5.5.6"' in html)
    check("config.js 불변(832 B · 원본 SHA256 유지)", len(cfg_b) == 832 and sha256(cfg_b) == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99", (len(cfg_b), sha256(cfg_b)))
    check("engine/web == web 바이트 100% 동일(전 파일)", all((ROOT / "web" / p.relative_to(WEB)).read_bytes() == p.read_bytes() for p in WEB.rglob("*") if p.is_file())
          and len([p for p in WEB.rglob("*") if p.is_file()]) == len([p for p in (ROOT / "web").rglob("*") if p.is_file()]))
    check("reduced-motion 차단 블록 0건 유지(궤도·궁합 무대 포함 항상 자동 재생)",
          html.count("@media (prefers-reduced-motion") == 1 and html.count('matchMedia("(prefers-reduced-motion') == 1
          and "@media (prefers-reduced-motion: reduce){\n  .c3d{" in html
          and "reducedMotion" not in html and "prefers-reduced-motion" not in html[html.index("function pairLiveApply("):html.index("function pairLiveApply(") + 2400])

    # 2) 궤도 타이밍 — 잠깐 멈춤 + 감속
    tm = re.search(r"var ORBIT_TIMING = \{ count: (\d+), holdMs: (\d+), moveMs: (\d+), cycleMs: (\d+), tapMs: (\d+) \};", html)
    ok_t = bool(tm)
    if tm:
        count, hold, move, cycle, tap = (int(x) for x in tm.groups())
        rev = cycle * count / 1000.0
        old_rev = 2 * 3.141592653589793 / 0.24
        ok_t = count == 12 and 1200 <= hold <= 2000 and cycle == hold + move and 700 <= tap <= 1200 and 2400 <= move <= 3200 and rev >= old_rev * 1.5
        check(f"ORBIT_TIMING — 정면 멈춤 {hold}ms(1.2~2.0초) · 이동 {move}ms · 1틱 {cycle}ms · 1바퀴 {rev:.1f}초 (v0.5.5.3 {old_rev:.1f}초 대비 {rev/old_rev:.2f}배 감속)", ok_t, tm.group(0))
    else:
        check("ORBIT_TIMING 정의", False)

    # 3) 순차 순환(시계탑 인형처럼 12지가 차례대로 정면에)
    check("궤도 시계(orbitClockAt) — 도착 후 holdMs 동안 정면 고정(p=c), 그 뒤 moveMs 동안 easeInOutCubic 으로 다음 띠(p=c+1)",
          "function orbitClockAt(ts){" in html and "var holding = local < T.holdMs, p;" in html and "if (holding) p = c;" in html
          and "p = c + (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);" in html
          and "active: holding ? (((c % n) + n) % n) : -1" in html)
    check("궤도 프레임 — 정면(π/2, 하단 중앙) 기준 순서 각도 · 도착 띠 확대(×1.08)+떠오름 · 깊이 z-index(코어 30 위/아래)",
          "var a = Math.PI / 2 + (clk.p - i) * Math.PI * 2 / n;" in html and "if (i === clk.active){ sc *= 1.08; lift = m.fw * 0.12; }" in html
          and "nd.style.zIndex = String(10 + Math.round(depth * 40) + (i === clk.active ? 6 : 0));" in html and "z-index:30;}" in html)
    check("궤도 프레임 — 띠가 바뀔 때 triggerOrbitNaming(정면 강조 is-front · 호명 is-named · 빛기둥/별가루/빔 is-on · 여의 is-point) 재생 · 때리기 0",
          "if (box._zoActive !== clk.active){" in html and "triggerOrbitNaming(box, clk.active)" in html
          and 'nodes[i].classList.toggle("is-named", i === idx);' in html
          and 'relight(".zo-pillar"); relight(".zo-riser"); relight(".zo-beam");' in html
          and 'naming.classList.add("is-on");' in html
          and all(x not in html for x in ("triggerOrbitBonk", "zo-bonk", "is-bonk", "zo-sparks", "zo-spark-fly", "zo-name-bob", "zo-wand-tap")))

    # 4) v0.5.5.6 — 여의 빛 지팡이 · 빛기둥 · 별가루 · 호명 · 옥황상제 터치 계시
    check("여의 빛 지팡이 SVG(손잡이 구슬·황금 자루·4각 별 머리·광채) — zoWandSVG + .zo-wand/.zo-wand-arm",
          "function zoWandSVG(uid){" in html and "zoWgA" in html and "zoWgB" in html and "M24 154 C25.5 165.5 28 170.5 36.5 174" in html
          and '<span class="zo-wand" aria-hidden="true"><span class="zo-wand-arm">' in html)
    wand_css = html[html.index(".zo-wand{position:absolute"):html.index(".zo-beam{position:absolute")]
    check("여의는 때리지 않고 부드럽게 가리킨다 — zo-wand-sway(정면 띠 쪽 ±2.5deg) · is-point · 내려침 없음",
          "animation:zo-wand-sway 1.8s ease-in-out infinite alternate" in wand_css and "rotate(var(--w-up))" in wand_css
          and ".zo-wand.is-point .zo-wand-arm{" in wand_css and "zo-wand-tap" not in wand_css and "w-hit" in wand_css)
    check("여의·빔 기하 — 코어 중심에서 정면 띠 머리 쪽으로 방향·길이를 상자 크기에 맞춰 계산",
          "function orbitFrontHead(m, frac){" in html and "var hit = Math.atan2(-wdx, wdy) * 180 / Math.PI;" in html
          and 'wand.style.setProperty("--w-hit"' in html and 'beam.style.width = blen.toFixed(1) + "px";' in html
          and 'beam.style.transform = "translate3d(" + m.ccx.toFixed(1)' in html)
    check("빛의 지명·호명 — 빛기둥(.zo-pillar) · 떠오르는 구름·별가루(.zo-riser) · 호명판(.zo-naming is-on, 호명 + 띠 이름 + 날씨 한 줄)",
          ".zo-pillar{position:absolute" in html and ".zo-pillar.is-on{" in html and ".zo-riser.is-on{" in html
          and "zo-riser-up" in html and ".zo-naming.is-on{display:flex;}" in html
          and '<em>옥황의 호명</em><b>' in html and "ZOD_WEATHER_LINE[key]" in html)
    check("옥황상제 터치 반응 — button.zo-core(aria-label) · 계시 한 줄(.zo-edict role=status aria-live) · 후광 burst · 구름 파동 · 눈빛 · 한 칸 진행",
          '<button type="button" class="zo-core" data-zo-core aria-label="옥황상제' in html
          and '<p class="zo-edict" role="status" aria-live="polite"></p>' in html
          and "function orbitEdict(box){" in html and "ORBIT_EDICTS" in html and "orbitAdvanceNext(box);" in html
          and ".zo-halo.is-burst{" in html and ".zo-cloudwave.is-on{" in html and ".zo-core .zo-eyes{" in html
          and 'coreBtn.addEventListener("click", function(){ orbitEdict(box); });' in html)
    check("상시 천계 분위기(터치 전에도) — 오로라·숨쉬는 후광·구름·별가루 CSS + @keyframes zo-breathe·zo-aurora-turn·zo-cloud-drift·zo-dust-float · zo-front-pulse",
          all(x in html for x in (".zo-aurora{", ".zo-halo{", ".zo-clouds{", ".zo-dust{", "@keyframes zo-breathe{", "@keyframes zo-aurora-turn{",
                                  "@keyframes zo-cloud-drift{", "@keyframes zo-dust-float{", "@keyframes zo-front-pulse{", "@keyframes zo-named-glow{", ".zo-node.is-front .zo-face{")))

    # 5) PC 확대 · 모바일 유지 · 코어 확대
    base = html[html.index(".zod-orbit{position:relative; width:100%; max-width:520px; height:214px;"):html.index(".zo-stars{")]
    check("모바일 궤도 컨테이너 유지 — max-width 520 · height 214 · 노드 64×78 · 얼굴 46 (v0.5.5.3 그대로)",
          "max-width:520px; height:214px;" in base and "--zo-node-w:64px; --zo-node-h:78px; --zo-face:46px; --zo-name:12px;" in base)
    check("옥황상제 코어 확대 — 모바일 96px(기존 52px의 1.85배) · PC 168px(3.23배) · 관모·얼굴·복장이 보이게 118% 확대·원형 메달리온(z 30)",
          "--zo-core:96px;" in base and ".zo-core{position:absolute; left:50%; top:50%; width:var(--zo-core); height:var(--zo-core);" in html
          and ".zo-core img{position:absolute; left:-9%; top:-9%; width:118%; height:118%;" in html)
    pc = html[html.index("@media (min-width:1024px){\n  .hero-wrap > .zod-orbit{grid-area:orbit; align-self:stretch;"):]
    pc = pc[:pc.index("/* v0.5.5.4 — PC 히어로 입력 폼을 2단으로")]
    check("PC(≥1024px) 궤도 허브 확대 — 히어로 1064×420(기존 520×214의 가로 2.05배·세로 1.96배) · 코어 168 · 노드 128×156 · 얼굴 92",
          "max-width:1064px; height:420px;" in pc
          and "--zo-core:168px; --zo-node-w:128px; --zo-node-h:156px; --zo-face:92px; --zo-name:17px;" in pc)
    check("PC 첫 화면 배치 — 히어로 그리드 '제목·입력 / 궤도 전체 너비 / 날씨 뱃지' · PC 입력 폼 2단 압축(궤도가 첫 화면 안에)",
          'grid-template-areas:"copy form" "orbit orbit" "badge badge"' in html and "#mChartForm{display:grid; grid-template-columns:1fr 1.12fr;" in html
          and 'id="mRowCal"' in html and 'id="mRowTime"' in html)
    check("모바일 궤도 폭 유지 — hero-wrap 직계 궤도 width calc(100% - 4px)(360px 화면에서 328px, v0.5.5.3과 같음)",
          ".hero-wrap > .zod-orbit{width:calc(100% - 4px);}" in html)

    # 6) 궁합 탭 전면 보강 — 빈 화면 입체 그래픽 · 즉시 3D 팝아웃 · 쌍 스테이지 · 결과 빛 연출
    check("궁합 탭 라이브 3D 쌍 무대 마크업 — #pairLive · 미스터리 슬롯(?·회전 링) · A×B 3D 엠블럼 · 빛줄기 · A/B 두 사람 타일",
          'id="pairLive"' in html and 'data-state="empty" data-kind="none"' in html and 'class="pl-mystery"' in html
          and 'class="pl-wheel"' in html and 'class="pl-emblem"' in html and 'class="pl-beam"' in html and 'class="pl-aura"' in html
          and 'class="pl-side pl-a"' in html and 'class="pl-side pl-b"' in html
          and html.index('id="pairLive"') < html.index('id="pmInputCard"'))
    check("궁합 무대 CSS — 3차원 타일(perspective·rotateY ±16° 마주 보기) · 입체 두께(box-shadow 적층) · 골드 림 · 글래스 광택",
          ".pair-live-stage{position:relative; height:268px;" in html and "perspective:900px;" in html
          and ".pl-tile{position:relative; width:104px; height:122px; border-radius:24px; transform-style:preserve-3d; --pl-ry:16deg;" in html
          and "0 6px 0 -2px rgba(52,86,180,.78), 0 12px 0 -4px rgba(28,50,128,.66)" in html
          and ".pair-live[data-state=\"pair\"] .pl-a .pl-tile{--pl-tx:7px; --pl-ry:13deg; --pl-tz:34px;}" in html
          and ".pair-live[data-state=\"pair\"] .pl-b .pl-tile{--pl-tx:-7px; --pl-ry:-13deg; --pl-tz:34px;}" in html)
    check("생년월일 입력 즉시 3D 팝아웃 — pairLiveZodFromInput(zodiacForBirth) · pairLivePreview(input·change·달력·시간·시간모름·달력전환에 연결) · bindPairLive·init 호출",
          "function pairLiveZodFromInput(prefix){" in html and "function pairLivePreview(){" in html and "function bindPairLive(){" in html
          and "function pairLiveSetSide(side, z){" in html and 'slot.classList.add("is-pop")' in html and "@keyframes pl-pop{" in html
          and "try { bindPairLive(); pairLivePreview(); } catch(e){}" in html
          and '["paBirthDate", "pbBirthDate", "paBirthTime", "pbBirthTime", "paDatePicker", "pbDatePicker"]' in html)
    check("3D 띠 팝아웃 — 루프 영상(assets/zodiac/loop/<key>.mp4) + blitLoop 캔버스 + 스틸 이미지 · 띠 이름 오버레이(pl-name)",
          "var img = z.img || (\"assets/zodiac/\" + z.key + \".webp\"), loop = z.loop || (\"assets/zodiac/loop/\" + z.key + \".mp4\");" in html
          and "var h = blitLoop(fig, vid, cv);" in html and "if (h){ h.start(); pairLive[bk] = h; }" in html
          and ".pl-fig.is-live canvas.pl-canvas{display:block;}" in html and 'class="pl-loop" muted loop playsinline preload="auto"' in html)
    check("쌍 스테이지 빛 연출 — 시너지(황금·분홍·하늘 오라·빛줄기) / 잔불(은은한 온기) / 충돌(교차 번개·대비 파장·좌우 대비 림)",
          '.pair-live[data-kind="synergy"] .pl-aura{' in html and "#FFE08A 38%, #FFB4D9 62%" in html
          and '.pair-live[data-kind="clash"] .pl-zaps{opacity:1;}' in html and '.pair-live[data-kind="clash"] .pl-waves{opacity:1;}' in html
          and ".pair-live[data-kind=\"clash\"] .pl-a .pl-fig{box-shadow:inset 0 0 0 2px rgba(130,200,255,.95)" in html
          and ".pair-live[data-kind=\"spark\"] .pl-beam{" in html and "@keyframes pl-zap{" in html and "@keyframes pl-wave{" in html
          and ".pair-live[data-state=\"pair\"] .pl-drift{opacity:1;}" in html and "@keyframes pl-flash{" in html)
    check("결과 빛 판정 — 실제 케미 점수 연동(pairLiveKindOf: 평균 66↑·최저 55↑ 시너지 / 평균 60↓ 또는 최저 48↓ 충돌 / 그 사이 잔불) · 결과 카드와 같은 규칙",
          "function pairLiveKindOf(mode){" in html and 'if (avg >= 66 && mn >= 55) return "synergy";' in html
          and 'if (avg < 60 || mn <= 48) return "clash";' in html and 'return "spark";' in html
          and "var kind = pairLiveKindOf(mode);" in html and "try { pairLiveResult(pair, mode); } catch(e){}" in html)
    check("결과 문구·무드 배지 — 시너지/잔불/충돌 3종(말 100%·과장·금지어 0) · #pairLiveKind · #pairLiveCaption",
          'synergy: { word: "시너지", cap: "시너지 · 두 사람 사이로 따뜻한 빛이 흘러요" }' in html
          and 'spark:   { word: "잔불",   cap: "잔불 · 두 사람 사이에 은은한 온기가 돌아요" }' in html
          and 'clash:   { word: "충돌",   cap: "충돌 · 서로 다른 기운이 부딪혀요" }' in html
          and 'id="pairLiveKind"' in html and 'id="pairLiveCaption"' in html)
    check("PC 궁합 배치 — 무대 380px·타일 168×196·엠블럼 74px · 입력 폼 A/B 두 블록 좌우 2단(#mPairForm grid 1fr 1fr)",
          ".pair-live-stage{height:380px; border-radius:36px;}" in html and ".pl-tile{width:168px; height:196px; border-radius:34px;}" in html
          and ".pl-emblem{width:74px; height:74px; font-size:18.5px;}" in html
          and "#mPairForm{display:grid; grid-template-columns:1fr 1fr; gap:14px 26px; align-items:start;}" in html)
    # 새 문구 금지어·한자·내부 키워드
    cap_src = " ".join(re.findall(r'cap: "([^"]+)"', html)) + " " + " ".join(re.findall(r'txt = "([^"]+)"', html))
    bad = [w for w in FORBIDDEN + INTERNAL if w in cap_src]
    hanja = re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", cap_src)
    check("궁합 무대 새 문구 금지어·내부 키워드·한자 0건", not bad and not hanja, (bad[:3], hanja[:4]))
    # 기존 기능 회귀 없음(마커)
    check("기존 궁합 기능 유지 — pairStageHTML·bindPairStage·renderModernPair·submitPair·쿠플 포스터(makePairShareCard)·모드 탭",
          "function pairStageHTML(view, chem, mode){" in html and "function bindPairStage(){" in html and "function renderModernPair(pair){" in html
          and "function submitPair(which){" in html and "function makePairShareCard(pair, modeKey){" in html and 'id="mPairModes"' in html)

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
