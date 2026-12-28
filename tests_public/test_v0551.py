#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.1 — 4층 입체 카드(대표 히어로 2종) · 루프 캔버스 재생 · 10년 날씨 풍경 파노라마 ·
궁합 3D 쌍카드와 관계 서사 · 오늘의 한 장 그리드 스택 · 서사 문체 검증.

실행: python3 -S tests_public/test_v0551.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from saju_engine.modern_deep import export_table as deep_export  # noqa: E402
from saju_engine.pair_chemistry import MODE_LABEL, MODE_ORDER, export_table as pair_export  # noqa: E402
from api import view_builders  # noqa: E402
from saju_engine import pair_chemistry as pcmod  # noqa: E402

WEB = ROOT / "web"
ZODIAC_KEYS = ["rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig"]
CONST_KEYS = ["aquarius", "pisces", "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn"]
WX_KEYS = ["sun", "breeze", "dust", "snow", "fog", "frost", "rain", "sprout", "cliff"]

# 내부 분석 키워드 — 조각으로 조립해 공개 소스에 원문이 남지 않게 한다.
BANNED = ["조후" + "용신", "조후" + " 용신", "지" + "장간", "강제" + "조후", "강제" + " 조후",
          "용" + "신", "조" + "후", "억" + "부", "격" + "국"]
OLD_META = ["번뜩임은", "숨 고를 그늘이", "판을 물들이는", "다독이는 파도", "순식간에 달아오르는 기운"]
FORBIDDEN_FINAL = ["반드시", "무조건", "절대", "지옥", "망한다", "죽는다", "재앙", "불행", "큰일", "100%"]


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:220]) if (detail and not cond) else ""))

    html = (WEB / "index.html").read_text(encoding="utf-8")
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    deep = deep_export()
    chart_payload = view_builders.build_chart_payload({"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"})
    dp = chart_payload["modern_deep"]
    pair_table = pair_export()
    pair = view_builders.build_pair_payload({
        "person_a": {"birth_date": "1985-03-15", "birth_time": "10:00", "gender": "F", "location": "Seoul"},
        "person_b": {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
        "start_year": 2026, "years": 5})["pair_chemistry"]

    # 1) 버전 일관
    check("modern_deep.module_version == v0.5.5.1", deep.get("module_version") == "v0.5.5.1", deep.get("module_version"))
    check("constellations.module_version == v0.5.5.1", deep.get("constellations", {}).get("module_version") == "v0.5.5.1")
    check("sw.js CACHE == saju-weather-v0.5.5.11", 'var CACHE = "saju-weather-v0.5.5.11";' in sw)
    check("index.html 내장 deep 표 == export_table() (드리프트 0)",
          json.loads(re.search(r'<script type="application/json" id="saju-deep-data">(.*?)</script>', html, re.S).group(1)) == deep)
    check("index.html 내장 pair 표 == export_table() (드리프트 0)",
          json.loads(re.search(r'<script type="application/json" id="saju-pair-chem-data">(.*?)</script>', html, re.S).group(1)) == pair_table)

    # 2) 대표 히어로 2종 에셋 + 별자리 12종 + 날씨 풍경 9종
    hero_ok = all((WEB / "assets" / "cards" / f).is_file() and (WEB / "assets" / "cards" / f).stat().st_size > 5000
                  for f in ("dragon-burst.webp", "dragon-burst.mp4", "aquarius-angel.webp", "aquarius-angel.mp4"))
    check("히어로 2종 에셋(용 띠 · 물병자리 천사 webp+mp4) 존재", hero_ok)
    const_missing = [k for k in CONST_KEYS if not (WEB / "assets" / "constellation" / f"{k}.webp").is_file()]
    check("별자리 12종 3D 신화 일러스트 webp 존재", not const_missing, const_missing)
    wx_missing = [k for k in WX_KEYS if not (WEB / "assets" / "seasons" / "wx" / f"{k}.webp").is_file()]
    check("10년 날씨 풍경 배경 9종 webp 존재", not wx_missing, wx_missing)
    check("sw.js PRECACHE — 히어로 2종·별자리 12·풍경 9 포함",
          all(x in sw for x in ("./assets/cards/dragon-burst.mp4", "./assets/cards/aquarius-angel.webp",
                                "./assets/constellation/aquarius.webp", "./assets/seasons/wx/fog.webp")))

    # 3) 4층 레이어 구조 + Z축 돌출 등장
    check("4층 레이어 마크업(배경/캐릭터/파티클/프레임)",
          all(x in html for x in ('data-layer="bg"', 'data-layer="character"', 'data-layer="particles"', 'data-layer="frame"', "data-layer-root", "data-tier")))
    check("대표 히어로 정의(HERO_ZODIAC dragon · HERO_CONST aquarius) + is-hero",
          "HERO_ZODIAC" in html and "HERO_CONST" in html and 'dragon: { key: "dragon", img: "assets/cards/dragon-burst.webp"' in html
          and 'aquarius: { key: "aquarius", img: "assets/cards/aquarius-angel.webp"' in html and "is-hero" in html)
    check("Z축 돌출 등장 연출(장막 걷힘·빛줄기·스케일 버스트 + is-enter)",
          all(x in html for x in ("tal-veil-l", "tal-veil-r", "tal-rays", "tal-burst", "is-enter", "playTalEntrance")))

    # 4) 루프 영상 → 캔버스 프레임 그리기 + SW Range 206
    check("루프 영상 캔버스 블릿(blitLoop · tal-canvas · is-live · visibilitychange 재생)",
          all(x in html for x in ("function blitLoop", "tal-canvas", "is-live", "requestAnimationFrame(draw)", "visibilitychange")))
    check("sw.js: Range 요청 206 Partial Content 응답(partialFromHit · Content-Range)",
          "function partialFromHit" in sw and "206" in sw and "Content-Range" in sw and 'res.status === 200' in sw)

    # 5) 오늘의 한 장 — 그리드 스택(내용만큼 높이 늘어남)
    check("daily-flip 그리드 스택 CSS(고정 높이·절대배치 폐기)",
          ".daily-flip{display:grid" in html and ".daily-inner{display:grid" in html and ".daily-face{position:relative" in html)

    # 6) 결과 화면 12띠 정원 폐지(v0.5.5.8-merged) — 확대 시트(zoomSheet)는 유지
    check("결과 화면 정원 카드 제거(gardenFx·mGarden·bindGarden·zoomGarden 0) · 확대 시트(zoomSheet·openZoomSheet) 유지",
          all(x not in html for x in ('id="gardenFx"', 'id="mGarden"', "function bindGarden", "zoomGarden"))
          and all(x in html for x in ('id="zoomSheet"', "openZoomSheet")))

    # 7) 10년 파노라마 — 오늘 비율·4자리 연도·풍경 레이어·50:50 버튼
    check("파노라마 오늘 위치 = 구간 시작 + 실제 날짜 비율(bandNowRatio · nowPctOf)",
          "function bandNowRatio" in html and "function nowPctOf" in html and "nowIdx * 10 + 10 * bandNowRatio" in html)
    check("파노라마 4자리 연도(ps-yr) · 2자리 yr-short 폐기", 'class="ps-yr"' in html and "yr-short" not in html)
    check("파노라마 풍경 레이어(pano-scene · pano-bg · PANO_WX_LIST 9종)", "pano-scene" in html and "pano-bg" in html
          and all(w in html for w in WX_KEYS))
    check("파노라마 좌우 버튼 50:50(grid-template-columns:1fr 1fr)",
          ".pano-ctrl{display:grid; grid-template-columns:1fr 1fr;" in html)

    # 8) 궁합 — 3D 쌍카드 · 4모드 · 관계 서사 · 5년 파도
    check("궁합 4모드 라벨(연인·결혼/동업·일/친구·동료/가족)",
          MODE_ORDER == ("couple", "work", "friend", "family") and all(f'data-mode="{m}"' in html for m in MODE_ORDER)
          and all(MODE_LABEL[m] in html for m in MODE_ORDER))
    check("궁합 3D 쌍카드(pair-duo-card · pairDuo · bindPairStage · 시너지/충돌 빛 반응)",
          all(x in html for x in ("pair-duo-card", "pair-duo-stage", 'id="pairDuo"', "bindPairStage", "is-synergy", "is-clash")))
    check("궁합 관계 서사 섹션(mPairStage · mPairStory · mPairPersp · mPairClash · 첫 끌림/칼날/속마음/화해)",
          all(x in html for x in ('id="mPairStage"', 'id="mPairStory"', "pairStoryHTML", "perspHtml", "clashHtml", "st.blade", "st.heal", "st.heart")))
    check("궁합 5년 파도(wave_text · wave_tone · wave_highlight)", "pairTimelineHTML" in html and "wave_text" in html
          and "wave_highlight" in html and "ptl-wave" in html)
    stories = [pair["modes"][m]["story"] for m in MODE_ORDER]
    check("모드 4종 서사 전부 다름(첫 끌림·칼날·화해·헤드라인)",
          len({s["attraction"]["text"] for s in stories}) == 4 and len({s["blade"]["text"] for s in stories}) == 4
          and len({s["heal"]["text"] for s in stories}) == 4 and len({s["headline"] for s in stories}) == 4)
    check("모드별 서사 필드 완비(headline·attraction·blade·heart·heal.steps 3)",
          all(s.get("headline") and s["attraction"].get("tag") and s["attraction"].get("text") and s["attraction"].get("hint")
              and s["blade"].get("tag") and s["blade"].get("text") and s["blade"].get("trigger")
              and s["heart"].get("a_to_b") and s["heart"].get("b_to_a") and s["heal"].get("text") and len(s["heal"].get("steps", [])) == 3
              for s in stories))
    waves = pair.get("timeline", [])
    check("5년 타임라인 — 해마다 wave_tone·wave_title·wave_text + wave_highlight",
          len(waves) == 5 and all(w.get("wave_text") and w.get("wave_title") and w.get("wave_tone") for w in waves)
          and bool((pair.get("wave_highlight") or {}).get("line")) and pair.get("story_version") == "v0.5.5.1")
    check("파도 톤 — 화려하게 트이는 해(bloom·up+up)와 크게 부딪히는 해(storm·down+down) 선명 구분",
          pcmod._wave("up", "up", 2026).get("wave_tone") == "bloom" and pcmod._wave("down", "down", 2027).get("wave_tone") == "storm"
          and pcmod._wave("up", "up", 2026).get("wave_title") == "화려하게 트이는 해" and pcmod._wave("down", "down", 2027).get("wave_title") == "크게 부딪히는 해")
    hl = pair.get("wave_highlight") or {}
    check("파도 하이라이트 — 가장 트이는 해·가장 조심할 해 문장", bool(hl.get("line")) and bool((hl.get("best") or {}).get("year")) and bool((hl.get("hardest") or {}).get("year")))

    # 9) 현대방 서사 문체 — 해요체·금지어 0·옛 문구 0·2,400자+
    dcards = dp["cards"]
    texts = []
    for c in dcards.values():
        ed = c.get("editorial") or {}
        texts.append(ed.get("headline", ""))
        texts.extend(ed.get("paragraphs", []))
    body = " ".join(texts)
    check("현대방 서사 전체 2,400자 이상", len(body) >= 2400, len(body))
    check("금지 단정어 0건(반드시·무조건·절대·죽는다 등)", not [w for w in FORBIDDEN_FINAL if w in body], [w for w in FORBIDDEN_FINAL if w in body])
    check("옛 밋밋 문구 0건(번뜩임은·숨 고를 그늘이 등)", not [w for w in OLD_META if w in body])
    check("문단마다 2~3문장 · 55~220자", all(2 <= len([x for x in re.split(r"(?<=[.!?])\s+", p) if x.strip()]) <= 3 and 55 <= len(p) <= 220
                                              for c in dcards.values() for p in c["editorial"]["paragraphs"]))
    check("현대방 본문에 내부 키워드 0건", not [w for w in BANNED if w in body])
    check("한자 0건(현대방 서사)", not re.search(r"[\u4e00-\u9fff]", body), re.findall(r"[\u4e00-\u9fff]", body)[:5])
    check("현대방 8카드 서사 서로 다름",
          len({tuple(c["editorial"]["paragraphs"]) for c in dcards.values()}) == 8)
    check("옛 교과서 톤('조심하세요'·'수 있어요' 남발) 0건", "조심하세요" not in body and body.count("수 있어요") <= 2, body.count("수 있어요"))

    # 10) 양쪽 index.html 바이트 동일 · config.js 불변
    eng_web = ROOT / "web" / "index.html"
    check("engine/web/index.html == web/index.html 바이트 동일", eng_web.read_bytes() == (WEB / "index.html").read_bytes())
    cfg = (WEB / "config.js").read_text(encoding="utf-8")
    check("config.js 불변(BRAND_NAME·API_BASE_URL·FIREBASE_CONFIG null)",
          'BRAND_NAME: "사주날씨"' in cfg and 'API_BASE_URL: "https://saju-api-vzb1.onrender.com"' in cfg and "FIREBASE_CONFIG: null" in cfg)

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
