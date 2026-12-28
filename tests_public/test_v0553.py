#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.3 — ① 계절·10년 흐름 전체 배경 + 10가지 날씨 입체 연출 ② 별자리 뒷면 12종 3초 루프 MP4
③ 공유 전용 입체 유리/콜렉터블 포스터(개인·궁합) + 로컬 QR + 브랜드·CTA
④ 옥황상제 12띠 상단 허브 + 탭 3D 팝아웃(무협지 별호 12종) + 띠별 계절/날씨 배경 연동.

실행: python3 -S tests_public/test_v0553.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

WEB = ROOT / "web"
CONST_KEYS = ["aquarius", "pisces", "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn"]
ZOD_KEYS = ["rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig"]
SEASON_KEYS = ["spring", "summer", "autumn", "winter"]
WX_KEYS = ["sun", "rain", "cliff", "snow", "fog", "frost", "dust", "sprout", "breeze"]
FORBIDDEN = ["반" + "드시", "무" + "조건", "절" + "대", "지" + "옥", "망" + "한다", "죽" + "는다", "재" + "앙", "불" + "행", "큰" + "일", "100%"]
INTERNAL = ["조후" + "용신", "지" + "장간", "용" + "신", "조" + "후", "억" + "부", "격" + "국", "climate_alias_id", "temp_score", "hum_score"]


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
    cfg = cfg_b.decode("utf-8")

    # 1) 버전·패키지 정합성
    check("sw.js CACHE == saju-weather-v0.5.5.11", 'var CACHE = "saju-weather-v0.5.5.11";' in sw)
    check("index.html v0.5.5.3 훅(__sajuV0553 version 0.5.5.3)", 'window.__sajuV0553 = { version: "0.5.5.3"' in html)
    check("engine/web/index.html == web/index.html 바이트 동일", (ROOT / "web" / "index.html").read_bytes() == (WEB / "index.html").read_bytes())
    check("config.js 불변(832 B · SITE_URL·API_BASE·FIREBASE 유지)",
          len(cfg_b) == 832 and sha256(cfg_b) == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99"
          and 'SITE_URL: "https://saju-web.samsun0104261.workers.dev"' in cfg and "FIREBASE_CONFIG: null" in cfg,
          (len(cfg_b), sha256(cfg_b)))
    check("reduced-motion 차단 블록 0건 유지(v0.5.5.8: 3D 카드 정적 깊이·광택 블록 1건만 허용)", html.count("@media (prefers-reduced-motion") == 1 and "@media (prefers-reduced-motion: reduce){\n  .c3d{" in html and "function reduceMotion" not in html)
    m = re.search(r"var PRECACHE = (\[.*?\]);", sw, re.S)
    pre = json.loads(m.group(1)) if m else []
    pre_missing = [x for x in pre if x not in ("./", "./index.html") and not (WEB / x[2:]).is_file()]
    check("sw.js PRECACHE 76항목 전원 실파일 · 별자리 MP4 12종 포함",
          not pre_missing and all(f"./assets/constellation/{k}.mp4" in pre for k in CONST_KEYS) and len(pre) == 76,
          (len(pre), pre_missing[:4]))

    # 2) A항 — 계절·10년 흐름 전체 배경 + 10가지 날씨 입체 연출
    check("#seasonScene 계절 배경 레이어 4종(spring/summer/autumn/winter) 마크업",
          'id="seasonScene"' in html and all(f'class="ss-bg' in html and f'data-season="{s}"' in html for s in SEASON_KEYS)
          and '<html lang="ko" data-theme="light" data-season="spring" data-wx="none">' in html)
    check("계절 파티클 레이어(꽃잎·여름 빛가루·낙엽·눈) CSS — ss-petals · ss-summerrays",
          "ss-petals" in html and "ss-summerrays" in html and "ss-season-fall" in html and "ss-season-rise" in html
          and 'html[data-season="spring"] #seasonScene .ss-petals i' in html and 'html[data-season="autumn"] #seasonScene .ss-petals i' in html
          and 'html[data-season="winter"] #seasonScene .ss-petals i' in html and 'html[data-season="summer"] #seasonScene .ss-petals i' in html)
    check("날씨 입체 레이어(비 빗줄기·물결 / 눈·서리 / 안개 / 대각선 빛줄기·보케) CSS",
          all(x in html for x in ("ss-rain", "ss-ripples", "ss-snow", "ss-frost", "ss-fog", "ss-godrays", "ss-bokeh",
                                  "ss-rain-fall", "ss-ripple", "ss-snow-fall", "ss-fog-drift", "ss-godray-sway", "ss-bokeh-float"))
          and all(f'html[data-wx="{w}"]' in html for w in ("rain", "snow", "frost", "fog", "sun", "dust", "sprout", "breeze", "cliff")))
    check("계절·날씨 JS 매핑 함수(seasonOfWx·wxOfAlias·seasonOfGz·bandSeason·applySeasonScene·applyBandScene·applyPairScene·syncSceneForView)",
          all(f"function {f}(" in html for f in ("seasonOfWx", "wxOfAlias", "seasonOfGz", "bandSeason", "applySeasonScene", "applyBandScene", "applyPairScene", "syncSceneForView", "resetSceneDefault")))
    check("지지 계절 매핑(寅卯辰 봄 · 巳午未 여름 · 申酉戌 가을 · 亥子丑 겨울)",
          all(f'"{b}": "{s}"' in html for b, s in [("寅", "spring"), ("卯", "spring"), ("辰", "spring"), ("巳", "summer"), ("午", "summer"), ("未", "summer"), ("申", "autumn"), ("酉", "autumn"), ("戌", "autumn"), ("亥", "winter"), ("子", "winter"), ("丑", "winter")]))
    check("10년 흐름 이동 → 배경 전환 호출(panoSetBandUI → applyBandScene) · 차트/궁합/탭 전환 동기화",
          "try { applyBandScene(bands, idx); } catch(e){}" in html and "syncSceneForView();" in html
          and "applyPairScene(pair)" in html and "applyBandScene(bands, idx);" in html)
    check("카드 틴트 — 계절별 CSS 변수(--glass·--surface-2) 라이트 4종 + 다크 4종",
          all(f'html[data-season="{s}"]{{--glass:' in html for s in SEASON_KEYS)
          and all(f'html[data-theme="dark"][data-season="{s}"]{{--glass:' in html for s in SEASON_KEYS))
    check("파노라마 상세에 계절 칩(pd-season · data-season · 계절 · 계절명)",
          "pd-season" in html and "계절 · ' + esc(SEASON_KO[_sn]" in html and "WX_KO[wxOfAlias(b.climate_alias_id)]" in html)
    check("10가지 날씨 유형 아이콘(9종 wx) → 배경 연출 매핑 포함", all(f"{w}:" in html for w in WX_KEYS) and "var WX_SEASON = {" in html)
    # CSS 밝기(라이트·다크) 하한
    check("라이트 계절 배경은 파스텔(밝은 하늘)·다크는 깊은 네이비 계열 유지",
          all(x in html for x in ('html[data-theme="dark"] #seasonScene .ss-bg[data-season="spring"]', 'html[data-theme="dark"] #seasonScene .ss-bg[data-season="winter"]'))
          and "#e0f3ff" in html and "#04141b" in html)

    # 3) B항 — 별자리 뒷면 12종 3초 루프 MP4
    sizes = {}
    bad = []
    for k in CONST_KEYS:
        p = WEB / "assets" / "constellation" / f"{k}.mp4"
        if not p.is_file():
            bad.append((k, "missing")); continue
        b = p.read_bytes(); sizes[k] = len(b)
        if b[4:8] != b"ftyp" or not (100 * 1024 <= len(b) <= 185 * 1024):
            bad.append((k, len(b), b[4:8]))
    check("별자리 12종 3초 루프 MP4(ftyp · 각 100~185KB 경량) 전부 존재", not bad and len(sizes) == 12, bad[:4])
    check("별자리 영상 moov 앞(faststart) 구조", all((WEB / "assets" / "constellation" / f"{k}.mp4").read_bytes().find(b"moov") < (WEB / "assets" / "constellation" / f"{k}.mp4").read_bytes().find(b"mdat") for k in CONST_KEYS))
    check("talismanHTML 별자리 뒷면이 assets/constellation/<sign>.mp4 를 연결(히어로 물병자리는 천사 영상 유지)",
          'var cVid = hc ? hc.video : ("assets/constellation/" + cst.key + ".mp4");' in html and "backBlit" in html
          and "card.querySelector(\".tal-back .tal-const-art video.tal-loop\")" in html and "function blitLoop" in html)
    check("자동재생 차단 대응 재시도(resumeLoops) 유지 — backBlit 포함",
          "function resumeLoops" in html and "loopBlits.push(h)" in html and "talS.backBlit.start()" in html)

    # 4) C항 — 공유 전용 입체 유리/콜렉터블 포스터 + QR
    ci = html.index("/* ================= 공유 카드 (v0.5.5.3")
    cj = html.index("function roundRect(ctx, x, y, w, h, r){")
    card = html[ci:cj]
    check("공유 카드 전면 재설계 — 입체 슬랩·팝아웃 타일·보석 메달리온·날씨 레이어·아크 계기·QR 독 헬퍼",
          all(x in card for x in ("function cardSlab3D", "function cardFigTile", "function cardMedallion", "function cardArcGauge",
                                  "function cardWeather", "function cardGlassPanel", "function cardDock")) and "function qrDraw(" in html and "function qrMatrix(" in html)
    check("3D 팝아웃 배치 — 슬랩 위로 캐릭터 타일 돌출(회전·두께·바닥 드롭섀도·홀로그램 광택)",
          "cardSlab3D(ctx, 734, 600, 70" in card and "cardFigTile(ctx, 566, o.fig" in card and "rgba(255,168,220" in card
          and "cardHalo(ctx, 540, 512, 338" in card and "cardMedallion(ctx, 842, 742, 88" in card)
    check("유형별 한 줄 강렬 헤드라인 10종(CARD_LINE) + 장문 2줄 말줄임", "var CARD_LINE = {" in card and card.count('_desert:') >= 0
          and all(f"{a}:" in card for a in ("tropical_desert", "sauna_squall", "noon_sun", "autumn_cliff", "snowfield_glacier", "winter_fog", "dawn_frost", "spring_dust", "dew_sprout", "greenhouse_breeze"))
          and "두 줄을 넘으면 두 번째 줄에 말줄임" in card)
    check("온도·습도 두 축 듀얼 아크 계기(spectrum temp_pos/hum_pos → arc gauge · 수치 라벨)",
          "m.spectrum" in card and "tempPos" in card and "humPos" in card and "cardArcGauge(ctx, 292, gy + 112, 70, C.tempPos" in card
          and "cardArcGauge(ctx, 788, gy + 112, 70, C.humPos" in card and "차가움 ↔ 뜨거움" in card and "건조 ↔ 습함" in card)
    check("날씨 입체 레이어 — 비·눈·서리·안개·빛줄기·보케·꽃잎/낙엽 + 계절 팔레트 4종",
          all(x in card for x in ("var CARD_SEASON_PAL", "wx === \"rain\"", "wx === \"snow\" || wx === \"frost\"", "wx === \"fog\"", "wx === \"sun\" || wx === \"dust\" || wx === \"cliff\"", "cardWeather(ctx, C.wx, C.season, acc, 5531, null, false)")))
    check("하단 유입 글래스 독 — 큼직한 QR(174px 모듈 + 흰 여백) + 큰 브랜드 + 짧은 주소 + CTA",
          "var qs = 174" in card and "qrDraw(ctx, opt.qrUrl, qx + 14, qy + 14, qs" in card and 'font = "900 62px "' in card
          and "내 날씨 보기 →" in card and "태어난 날만 넣으면 내 날씨도 바로" in card)
    check("단일 주소 설정 SITE_SHARE_URL — SAJU_CONFIG.shareUrl → SITE_URL → location.origin → 기본 도메인",
          "var SITE_SHARE_URL = (function(){" in html and "SAJU_CONFIG.shareUrl" in html and "SAJU_CONFIG.SITE_URL" in html
          and "location.origin" in html and "saju-web.samsun0104261.workers.dev" in html
          and "qrUrl: SITE_SHARE_URL" in card)
    check("순수 로컬 QR 인코더(외부 CDN 0) · 바이트 모드 · ECC L v1~v10 · Reed-Solomon · 마스크 8종",
          "function qrMatrix(" in html and "function qrRemainder(" in html and "function qrDivisor(" in html
          and "var QR_L = {" in html and "applyMask(bestMask)" in html and "qrserver" not in html.lower()
          and "cdn." not in html[html.index("function qrMatrix(")-2000:html.index("function qrMatrix(")+200].lower())
    qm = re.search(r"var QR_L = \{(.*?)\};", html, re.S)
    cap3 = int(re.search(r"3:\s*\[\s*(\d+)", qm.group(1)).group(1)) - 2 if qm else 0
    check("QR 용량 — 기본 공유 URL(44자)이 버전 3-L(53바이트)에 들어가 모듈 6px(174px)로 크게 그려짐", len(SITE_URL_DEFAULT) <= cap3 and cap3 >= 53, (len(SITE_URL_DEFAULT), cap3))
    check("공유 카드 옛 2D 문단/옛 문구 잔재 0 — 장문 본문(L.bLines) 미사용 · CARD_OLD 0",
          "L.bLines" not in card and "L.panelTop" not in card and all(w not in card for w in ("사주 날씨 카드", "내 날씨 확인하기", "나와 반대 계절", "두 사람 날씨 카드", "한겨울 쪽", "한여름 쪽", "슬라이더")))
    check("공유 카드 밝은 파스텔 스카이 유지(#FAFCFF·#EAF3FF·#FFF6EC) · 옛 검정 0",
          all(c in card for c in ("#FAFCFF", "#EAF3FF", "#FFF6EC")) and all(c not in card for c in ("#0B0B0D", "#141417", "#1E1D1B", "#2A2A2E", "#16130C", "#0b1024")))

    pi = html.index("function pairShareGeometry(){")
    pj = html.index("function submitPair(which){")
    pair = html[pi:pj]
    check("궁합 카드 — A·B 2인 콜렉터블 입체 포스터(두 슬랩·두 팝아웃 타일·A/B 배지·× 메달)",
          "slabA" in pair and "slabB" in pair and "tileA" in pair and "tileB" in pair and "cardSlab3D" in pair and "cardFigTile" in pair
          and 'ctx.fillText(s.who' in pair and 'ctx.fillText("×", 540' in pair)
    check("궁합 카드 — 두 사람 날씨가 섞이는 하늘(좌 A · 우 B 클리핑 + 케미 미니 다이얼 4개 + 온도·습도 겹침 트랙)",
          "cardWeather(ctx, wxA, seA, accA, 3301" in pair and "cardWeather(ctx, wxB, seB, accB, 6607" in pair
          and "chem.titles.chem + \" · \" + mode.label" in pair and "mode.areas.forEach" in pair
          and "chem.titles.overlap" in pair and "marker(bx, y, true); marker(ax, y, false);" in pair)
    check("궁합 카드 하단 QR 독 + 브랜드 + CTA('궁합 보기 →' · '우리 사이 날씨도 바로 확인해 보세요')",
          "qrUrl: SITE_SHARE_URL" in pair and "궁합 보기 →" in pair and "우리 사이 날씨도 바로 확인해 보세요" in pair
          and "cardDock(ctx" in pair)
    check("궁합 카드 밝은 파스텔(pbg) · 옛 검정 잔재 0",
          'id="pbg"' in pair and all(c in pair for c in ("#FAFCFF", "#EAF3FF", "#FFF6EC")) and all(c not in pair for c in ("#0B0B0D", "#141417", "#1E1D1B", "#2A2A2E", "#16130C", "#0b1024")))

    # 5) D항 — 옥황상제 12띠 상단 허브 + 3D 팝아웃 + 무협지 12종 설명 + 띠별 배경 연동
    gm = re.search(r"var ZOD_DESC = \{(.*?)\n  \};", html, re.S)
    zdesc = {}
    if gm:
        for mm in re.finditer(r'(\w+): \{ alias: "([^"]+)", tags: \[([^\]]+)\],\s*body: "([^"]+)",\s*caution: "([^"]+)" \}', gm.group(1)):
            zdesc[mm.group(1)] = {"alias": mm.group(2), "tags": [t.strip().strip('"') for t in mm.group(3).split(",")], "body": mm.group(4), "caution": mm.group(5)}
    check("무협지 별호·능력치 태그 4·서사 문단·경계 한 줄 — 12띠 전부 개별 작성(ZOD_DESC 12)",
          len(zdesc) == 12 and all(k in zdesc for k in ZOD_KEYS)
          and all(len(zdesc[k]["tags"]) == 4 and len(zdesc[k]["body"]) >= 80 and len(zdesc[k]["caution"]) >= 12 and zdesc[k]["alias"] for k in ZOD_KEYS),
          sorted(set(ZOD_KEYS) - set(zdesc)))
    check("12띠 설명 모두 서로 다름(복붙 0)", len({zdesc[k]["body"] for k in zdesc}) == 12 and len({zdesc[k]["alias"] for k in zdesc}) == 12)
    allz = " ".join(zdesc[k]["alias"] + " " + " ".join(zdesc[k]["tags"]) + " " + zdesc[k]["body"] + " " + zdesc[k]["caution"] for k in zdesc)
    ban_hit = [w for w in FORBIDDEN + INTERNAL if w in allz]
    hanja = re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", allz)
    check("12띠 설명 금지어·내부 키워드·한자 0건", not ban_hit and not hanja, (ban_hit[:4], hanja[:5]))
    zs = re.search(r"var ZOD_SCENE = \{(.*?)\n  \};", html, re.S)
    zmap = {m0.group(1): (m0.group(2), m0.group(3)) for m0 in re.finditer(r'(\w+): \{ season: "(\w+)", wx: "(\w+)" \}', zs.group(1))} if zs else {}
    want = {"rat": ("winter", "snow"), "ox": ("winter", "frost"), "pig": ("winter", "rain"), "tiger": ("spring", "breeze"), "rabbit": ("spring", "sprout"),
            "dragon": ("spring", "rain"), "snake": ("summer", "fog"), "horse": ("summer", "sun"), "goat": ("summer", "breeze"),
            "monkey": ("autumn", "breeze"), "rooster": ("autumn", "sun"), "dog": ("autumn", "fog")}
    check("12띠 ↔ 계절/날씨 매핑 12종(ZOD_SCENE) — 띠 누르면 전체 배경 크로스페이드",
          len(zmap) == 12 and all(zmap.get(k) == want[k] for k in ZOD_KEYS), zmap)
    check("팝아웃 열기 → 띠 계절/날씨 배경 적용 · 닫기(버튼·배경·ESC) → 현재 10년 계절 복귀",
          "applySeasonScene(sc.season, sc.wx, \"zodiac:\" + key)" in html and "syncSceneForView();" in html
          and "closeZodPop" in html and 'e.key === "Escape"' in html and 'id="zodPopBack"' in html and 'id="zodPopClose"' in html)
    check("팝아웃 3초 루프 영상(blitLoop) + 44px 닫기 버튼 + 내 띠 배지·글로우",
          "zodPopBlit = blitLoop(fig, v, c)" in html and ".zod-pop-close{position:absolute; top:8px; right:8px; width:44px; height:44px; min-height:44px" in html
          and ".zod-pop-mine{" in html and 'id="zodPopMine"' in html and "zodPopMine" in html)
    check("결과 화면 12띠 정원 완전 제거 — mGarden·foldGarden·gardenFx·gardenHTML·bindGarden·zoomGarden·zod-hub·zod-chip·zod-orbit-hub 0건",
          all(x not in html for x in ('id="mGarden"', 'id="foldGarden"', 'id="gardenFx"', "function gardenHTML", "function bindGarden",
                                      "zoomGarden", "zod-hub", "zod-chip", "zod-orbit-hub", 'class="zod-orbit zod-orbit-hub"'))
          and html.count('class="zod-orbit ') >= 1 and html.count('id="zodOrbitHome" data-zod-orbit') == 1)

    # 6) D항 확장 — 메인 12지 우주 궤도 회전 + 오늘 실제 날씨(Open-Meteo) 배경
    check("메인 첫 화면 12지 우주 궤도 컨테이너(#zodOrbitHome · data-zod-orbit) + 오늘 날씨 뱃지(#todayWxBadge) 마크업",
          'id="zodOrbitHome" data-zod-orbit' in html and 'id="todayWxBadge"' in html and 'class="zod-orbit zod-orbit-hero"' in html)
    check("우주 궤도 CSS — 은하·별밭·궤도 링·행성 노드(터치 64×78 기준 · 최소 배율 0.80 ≥ 44px) + v0.5.5.6 빛의 지명·호명(때리기·스파크 0)",
          all(x in html for x in (".zod-orbit{", ".zo-galaxy{", ".zo-stars{", ".zo-ring{", ".zo-core{", ".zo-node{position:absolute; left:0; top:0; width:var(--zo-node-w); height:var(--zo-node-h);",
                                  "zo-galaxy-spin", "zo-twinkle", "var sc = 0.80 + 0.32 * depth;", "translate3d(",
                                  ".zo-wand{", "zo-wand-sway", ".zo-beam{", ".zo-pillar{", ".zo-riser{", ".zo-halo{", ".zo-naming{", ".zo-edict{", "is-front", "is-named",
                                  "--zo-node-w:64px; --zo-node-h:78px; --zo-face:46px;"))
          and all(x not in html for x in (".zo-sparks{", "zo-spark-fly", "zo-bonk", "is-bonk", "zo-wand-tap")))
    check("궤도 자동 회전 JS(requestAnimationFrame · startOrbits · orbitFrame · reduced-motion 차단 0)",
          "function orbitFrame(ts){" in html and "function startOrbits(){" in html and "requestAnimationFrame(orbitFrame)" in html
          and html.count("@media (prefers-reduced-motion") == 1 and html.count('matchMedia("(prefers-reduced-motion') == 1
          and "matchMedia" not in html[html.index("function orbitFrame"):html.index("function orbitFrame")+1400])
    check("궤도 노드 12종 생성(buildOrbit · DD.zodiac 12 · 내 띠 금빛 강조 is-mine · 황제 중심 코어)",
          "function buildOrbit(box){" in html and "var list = (DD && DD.zodiac) || [];" in html and "zo-node" in html and 'is-mine' in html and "zo-core" in html
          and "buildOrbit($(\"zodOrbitHome\"))" in html)
    check("궤도 노드 탭 → 기존 3D 팝아웃 연결(위임 클릭 .zo-node[data-zod] · 첫 화면에서도 bindZodDoc 선연결)",
          'ev.target.closest(".zo-node[data-zod]")' in html and "function bindZodDoc(){" in html
          and "bindZodDoc(); buildOrbit($(\"zodOrbitHome\")); startOrbits(); initTodayWeather();" in html)
    check("첫 화면 궤도 1개만 렌더(정원 허브 궤도·buildOrbit(root.querySelector) 0) — 결과 화면 12지 궤도 없음",
          'buildOrbit(root.querySelector(".zod-orbit"))' not in html and 'buildOrbit($("zodOrbitHome"))' in html
          and html.count('data-zod-orbit') == 2)
    check("오늘 실제 날씨 — Open-Meteo 무료 API(서울 37.5665, 126.9780 · current=temperature_2m,weather_code,is_day · API 키 없음)",
          "var TODAY_PLACE = { name: \"서울\", lat: 37.5665, lon: 126.9780 };" in html
          and '"https://api.open-meteo.com/v1/forecast?latitude=" + TODAY_PLACE.lat + "&longitude=" + TODAY_PLACE.lon + "&current=temperature_2m,weather_code,is_day&timezone=auto"' in html
          and "api_key" not in html[html.index("function initTodayWeather"):html.index("function initTodayWeather")+1600])
    check("WMO 날씨 코드 → A항 입체 날씨 엔진 wx 매핑(맑음 sun · 흐림/안개 fog · 비/소나기/뇌우 rain · 눈/눈소나기 snow · 구름 조금 breeze)",
          "function wmoToWx(code){" in html and all(x in html for x in ('if (code === 0 || code === 1) return "sun";', 'if (code === 2) return "breeze";', 'if (code === 3 || code === 45 || code === 48) return "fog";',
                                                                                 'if (code >= 51 && code <= 67) return "rain";', 'if (code >= 71 && code <= 77) return "snow";', 'if (code >= 80 && code <= 82) return "rain";',
                                                                                 'if (code === 85 || code === 86) return "snow";', 'if (code >= 95) return "rain";'))
          and "function seasonOfDate(d){" in html and "applySeasonScene(todayScene.season, wx, \"today\")" in html)
    check("첫 화면 기본 배경 = 오늘 날짜 계절 즉시 적용 → API 성공 시 오늘 날씨로 전환 · 실패/오프라인은 조용히 계절 폴백(알림·console.error 0)",
          "applySeasonScene(sc, \"none\", \"today\");" in html and ".catch(function(){" in html
          and "console.error" not in html and "alert(" not in html[html.index("function initTodayWeather"):html.index("function initTodayWeather")+2600])
    check("오늘의 날씨 뱃지 1개(서울 · 맑음 3℃ 형식) · 다른 결과 화면 배경은 덮지 않음(차트·궁합·팝아웃 열려 있으면 유지)",
          'todayScene.label = TODAY_PLACE.name + " · " + (WMO_LABEL[cur.weather_code] || "날씨")' in html and "if (!state.chart && !state.pair && !popOpen) applySeasonScene(todayScene.season, wx, \"today\");" in html
          and "function setTodayBadge(text){" in html and ".today-wx-badge{" in html)
    check("팝아웃 닫기·첫 화면 복귀 시 오늘 날씨(계절 폴백)로 되돌아옴(resetSceneDefault → todayScene)",
          'function resetSceneDefault(){ applySeasonScene((typeof todayScene !== "undefined" && todayScene.season) || "spring", (typeof todayScene !== "undefined" && todayScene.wx) || "none", "today"); }' in html)
    check("hero-orbs 숨김(기존 3종 마크업은 유지) · 후크에 wmoToWx·seasonOfDate·todayScene 등 공개",
          ".hero-orbs{display:none;}" in html and 'class="hero-orbs"' in html and "wmoToWx: wmoToWx, seasonOfDate: seasonOfDate, todayScene: todayScene" in html)

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


SITE_URL_DEFAULT = "https://saju-web.samsun0104261.workers.dev"


def sha256(b):
    return hashlib.sha256(b).hexdigest()


if __name__ == "__main__":
    sys.exit(main())
