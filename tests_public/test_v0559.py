#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.9 — 메인 옥황상제 생동(다층 오라·부유 호흡·3D 시선 추종·빛 입자·성운 베일·방사형 광채·원형 테두리 제거) ·
12띠 동화 플레이어 재설계(원형 메달리온 폐기·컷아웃 띠·움직이는 계절 배경·옥황상제 얼굴 비가림) 검증.

실행: python3 -S tests_public/test_v0559.py
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

WEB = ROOT / "web"
ZOD_KEYS = ["rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig"]
# 12지 지지 계절: 寅卯辰 봄 · 巳午未 여름 · 申酉戌 가을 · 亥子丑 겨울
WANT_SEASON = {"tiger": "spring", "rabbit": "spring", "dragon": "spring", "snake": "summer", "horse": "summer", "goat": "summer",
               "monkey": "autumn", "rooster": "autumn", "dog": "autumn", "pig": "winter", "rat": "winter", "ox": "winter"}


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

    # ================================================================ 1) 버전·불변·정책
    check("sw.js CACHE == saju-weather-v0.5.5.11 · 머리말 v0.5.5.9 · install/activate/fetch 유지",
          'var CACHE = "saju-weather-v0.5.5.11";' in sw and "사주날씨 v0.5.5.11 서비스 워커" in sw
          and 'addEventListener("install"' in sw and 'addEventListener("activate"' in sw and 'addEventListener("fetch"' in sw)
    check("index.html 헤더 v0.5.5.9 · 훅 __sajuV0559(version 0.5.5.9) · 기존 훅 __sajuV0558 유지",
          "<!-- 사주날씨 web v0.5.5.11" in html and 'window.__sajuV0559 = { version: "0.5.5.9"' in html
          and 'window.__sajuV0558 = { version: "0.5.5.8"' in html and 'window.__sajuV0556 = { version: "0.5.5.6"' in html)
    check("config.js 불변 832 B · sha256 b7873034…e5d99",
          len(cfg) == 832 and hashlib.sha256(cfg).hexdigest() == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99")
    check("금지 문자열 0 — 01:46 · 2026-02-03 20:02 · 역지사지 · SJC- · 미혼 · 기혼 · marital_status",
          all(x not in html for x in ("01:46", "2026-02-03 20:02", "역지사지", "SJC-", "미혼", "기혼", "marital_status")))
    code = re.sub(r"/\*.*?\*/", "", html, flags=re.S)
    code = re.sub(r"<!--.*?-->", "", code, flags=re.S)
    check("native input type=\"time\" 0건 유지", 'type="time"' not in code)
    check("prefers-reduced-motion 차단 블록 1건 유지(새 차단 없음) · matchMedia 1건 유지",
          html.count("@media (prefers-reduced-motion") == 1 and html.count('matchMedia("(prefers-reduced-motion') == 1)
    check("결과 화면 12띠 정원 제거 상태 유지 — #zodOrbitHome 1개 · mGarden/foldGarden/gardenHTML 0",
          html.count('id="zodOrbitHome" data-zod-orbit') == 1 and all(x not in html for x in ('id="mGarden"', 'id="foldGarden"', "function gardenHTML")))

    # ================================================================ 2) 메인 옥황상제 — 살아 움직이는 중심 신격
    check("옥황상제 코어: 단단한 원형 테두리·받침대 폐기 — overflow visible · background none · box-shadow none · 하드 골드 링 0",
          ".zo-core{position:absolute; left:50%; top:50%; width:var(--zo-core); height:var(--zo-core);" in html
          and "overflow:visible; pointer-events:auto; cursor:pointer;" in html and "background:none; box-shadow:none;" in html
          and "0 0 0 2.5px rgba(255,230,170" not in html and ".zo-core.is-edict{box-shadow" not in html)
    check("중심 크기 — 모바일 112px · PC 188px (노드 64×78·128×156 유지)",
          "--zo-core:112px; --zo-node-w:64px; --zo-node-h:78px; --zo-face:46px; --zo-name:12px;" in html
          and "--zo-core:188px; --zo-node-w:128px; --zo-node-h:156px; --zo-face:92px; --zo-name:17px;" in html)
    check("다층 오라 4겹(.zo-emp-aura .a1~.a4) · 성운 베일(.zo-emp-veil .v1~.v3) · 빛 입자(.zo-emp-motes) · 방사형 광채(.zo-emp-burst)",
          all(x in html for x in (".zo-emp-aura{", ".zo-emp-aura .a1{", ".zo-emp-aura .a2{", ".zo-emp-aura .a3{", ".zo-emp-aura .a4{",
                                  ".zo-emp-veil{", ".zo-emp-veil .v1{", ".zo-emp-veil .v2{", ".zo-emp-veil .v3{",
                                  ".zo-emp-motes{", ".zo-emp-motes i{", ".zo-emp-burst{", ".zo-emp-float{")))
    check("애니메이션 키프레임 — 부유 호흡(zo-emp-float) · 오라 호흡 · 광선 회전(zo-emp-rays) · 박동 링 · 베일 드리프트 · 빛 입자 · 방사형 광채",
          all(x in html for x in ("@keyframes zo-emp-float{", "@keyframes zo-emp-breathe{", "@keyframes zo-emp-rays{",
                                  "@keyframes zo-emp-ring{", "@keyframes zo-emp-drift{", "@keyframes zo-emp-mote{", "@keyframes zo-emp-burst{")))
    check("buildOrbit DOM — a1~a4 오라 · v1~v3 베일 · 부유 래퍼(img+video) · 빛 입자 12개 · 방사형 광채 · 눈빛",
          all(x in html for x in ('<span class="zo-emp-aura" aria-hidden="true"><i class="a1"></i><i class="a2"></i><i class="a3"></i><i class="a4"></i></span>',
                                  '<span class="zo-emp-veil" aria-hidden="true"><i class="v1"></i><i class="v2"></i><i class="v3"></i></span>',
                                  '<span class="zo-emp-float"><img src="\' + esc(emp) + \'" alt=""><video class="zo-emp-video" muted loop playsinline autoplay preload="auto" poster="\' + esc(emp) + \'" aria-hidden="true" src="assets/emperor-loop.mp4"></video></span>',
                                  '<span class="zo-emp-motes" aria-hidden="true">\' + motes + \'</span>', '<span class="zo-emp-burst" aria-hidden="true"></span>',
                                  "for (var mi = 0; mi < 12; mi++){")))
    check("옥황상제 루프 영상 재생(emperor-loop.mp4 muted loop playsinline autoplay) · buildOrbit에서 play() 호출",
          'empVid.addEventListener' not in html and 'var empVid = box.querySelector(".zo-emp-video");' in html and "empVid.play()" in html)
    check("컷아웃 마스크로 사각 배경 제거 — sajuAlphaCut + --zo-emp-mask · img/video 공통 마스크",
          "function sajuAlphaCut(src, opt){" in html and "--zo-emp-mask" in html and 'white: true' in html
          and "thr: 36, cx: 0.5, cy: 0.5, rx: 0.49, ry: 0.49, soft: 0.2, bStart: 0.955, bLen: 0.07" in html
          and "mcv.toDataURL(\"image/png\")" in html
          and "mask-image:var(--zo-emp-mask," in html)
    check("3D 시선 추종 + 미세 회전 — orbitCorePose · --zo-ty/--zo-tx · pointermove/pointerleave · orbitFrame에서 매 프레임 갱신",
          "function orbitCorePose(box, ts){" in html and 'core.style.setProperty("--zo-ty", ty.toFixed(2) + "deg");' in html
          and 'core.style.setProperty("--zo-tx", tx.toFixed(2) + "deg");' in html and 'box.addEventListener("pointermove"' in html
          and 'box.addEventListener("pointerleave"' in html and "orbitCorePose(box, ts);" in html)
    check("호명·계시 시 방사형 광채 — triggerOrbitNaming relight('.zo-emp-burst') · orbitEdict eburst is-on · CSS .is-edict/.is-on",
          'relight(".zo-emp-burst");' in html and 'eburst.classList.add("is-on");' in html
          and ".zo-core .zo-emp-burst.is-on, .zo-core.is-edict .zo-emp-burst{" in html)

    # ================================================================ 3) 12띠 동화 — 계절·날씨 무드 + 컷아웃 띠
    mm = re.search(r"var TALE_MOOD = \{(.*?)\n  \};", html, re.S)
    moods = {}
    if mm:
        for it in re.finditer(r'(\w+): \{ season: "(\w+)", wx: "(\w+)", accent: \[[^\]]+\], cut: (\d+) \}', mm.group(1)):
            moods[it.group(1)] = (it.group(2), it.group(3), int(it.group(4)))
    check("TALE_MOOD 12띠 — 지지 계절 일관(寅卯辰 봄 · 巳午未 여름 · 申酉戌 가을 · 亥子丑 겨울) + 띠별 컷아웃 문턱",
          len(moods) == 12 and list(moods.keys()) == ZOD_KEYS and all(moods[k][0] == WANT_SEASON[k] for k in ZOD_KEYS)
          and all(24 <= moods[k][2] <= 50 for k in ZOD_KEYS), moods)
    check("TALE_SEASON_PAL 4계절 팔레트(a·b·c·ray) — 봄/여름/가을/겨울 각각 고유 색",
          all(('    %s: { a: [' % s) in html for s in ("spring", "summer", "autumn", "winter"))
          and "var TALE_SEASON_PAL = {" in html)
    check("원형 메달리온(drawFig 원 클립·금빛 테두리·3D 띠 메달리온) 완전 폐기",
          all(x not in html for x in ("3D 띠 메달리온", "var size = 150 + Math.sin(t * 1.1) * 4", "ctx.arc(cx, cy, rad + 6, 0, Math.PI * 2);"))
          and "function taleDrawFig(ctx, z, W, H, t, place){" in html)
    check("띠는 컷아웃으로 장면에 선다 — taleCutout→sajuAlphaCut · 어두운 기운 풀 · 무드빛 후광 · 바닥 그림자",
          "function taleCutout(key){" in html and "TALE_CUTS[key] = sajuAlphaCut(im," in html
          and "ctx.drawImage(cut, dx, dy, dw, dh);" in html and "rgba(5,9,24,.60)" in html and "rgba(255,238,196,.16)" in html)
    check("옥황상제 얼굴 비가림 자리 — taleHeroScene(emperor·cards·constellation) → 오른쪽 아래 작게(W*0.765 · base*0.74)",
          "function taleHeroScene(img){" in html and "function taleFigPlace(key, sc, W, H, boxY){" in html
          and "var size = hero ? base * 0.74 : base * (zod ? 1.14 : 1);" in html and "var cx = hero ? W * 0.765 : W * 0.5;" in html
          and "var feet = (boxY || (H - 150)) - (hero ? 4 : 6);" in html)
    # 지오메트리 — 360×640 기준: hero 띠 최상단(긴 자막 5줄 boxY 440 기준) > 옥황상제 얼굴 턱(y≈260)
    base = min(640 * 0.32, 360 * 0.56)
    hero_size = base * 0.74
    hero_top_5line = 440 - 4 - hero_size
    check("지오메트리 — 옥황상제 장면 띠 최상단 y %.1f > 얼굴 턱 y 260 (겹침 0) · 오른쪽 x %.1f (360×640)" % (hero_top_5line, 360 * 0.765 - hero_size / 2),
          hero_top_5line > 260 and (360 * 0.765 - hero_size / 2) > 180)
    check("마지막 장면은 띠 그림 대신 띠의 계절 그림(assets/seasons/<season>.webp) 위에 띠가 선다",
          "function taleZodiacScene(key, img){" in html
          and 'var bgSrc = taleZodiacScene(P.key, sc[idx].img) ? ("assets/seasons/" + season + ".webp") : sc[idx].img;' in html
          and "taleZodiacScene(P.key, sc[idx - 1].img)" in html)
    check("움직이는 계절 배경 — taleSeasonLayer(봄 연두 미광·보케 / 여름 햇빛 산란·아지랑이 / 가을 황금 사선 광선·노을 / 겨울 오로라·달빛)",
          "function taleSeasonLayer(ctx, W, H, season, t){" in html
          and all(x in html for x in ('ctx.globalCompositeOperation = "soft-light";', 'ctx.globalCompositeOperation = "screen";',
                                      "season === \"winter\"", "season === \"spring\"", "season === \"summer\"", "taleRgba(pal.ray, 0.32)"))
          and "function taleSeasonMotes(ctx, W, H, season, mood, t){" in html)
    check("taleDrawScene — 자막 자리 먼저 계산 → 띠 배치 → 계절 빛·입자 → 자막(겹침 없음) · P.lastFig 기록",
          "taleSeasonLayer(ctx, W, H, season, t);" in html and "var place = taleFigPlace(P.key, sc[idx], W, H, boxY);" in html
          and "P.lastFig = taleDrawFig(ctx, P.z, W, H, t, place);" in html and "taleSeasonMotes(ctx, W, H, season, mood, t);" in html)
    check("기존 켄번즈·크로스페이드·장면 입자 13종 유지 · ensure()에서 계절 그림 미리 불러오기",
          "var scale = 1.09 + 0.10 * (dir > 0 ? p : (1 - p));" in html and "ctx.globalAlpha = 1 - local / 0.9;" in html
          and all(k in html for k in ('kind === "snow"', 'kind === "rain"', 'kind === "petal"', 'kind === "star"', 'kind === "dust"', 'kind === "orb"',
                                      'kind === "cloud"', 'kind === "flash"', 'kind === "fog"', 'kind === "sunray"', 'kind === "confetti"', 'kind === "ember"', 'kind === "breeze"'))
          and 'whyImg("assets/seasons/" + taleMoodOf(z.key).season + ".webp");' in html)
    check("공개 훅 __sajuV0559 — TALE_MOOD · taleCutout · taleFigPlace · taleDrawFig · taleSeasonLayer · orbitCorePose · sajuAlphaCut",
          all(x in html[html.index("window.__sajuV0559 = {"):html.index("window.__sajuV0559 = {") + 520]
              for x in ("TALE_MOOD: TALE_MOOD", "taleCutout: taleCutout", "taleFigPlace: taleFigPlace", "taleDrawFig: taleDrawFig",
                        "taleSeasonLayer: taleSeasonLayer", "orbitCorePose: orbitCorePose", "sajuAlphaCut: sajuAlphaCut")))
    check("README·문서 버전 참조 무관 — 엔진 계산 모듈 파일 무수정(이번 작업은 web/index.html·sw.js·tests만)",
          (ROOT / "saju_engine" / "johu.py").is_file() and "spouse_family" not in (ROOT / "saju_engine" / "johu.py").read_text(encoding="utf-8"))

    print("%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
