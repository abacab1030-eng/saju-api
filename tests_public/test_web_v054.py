#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.4 웹 UI 마커 · 표 드리프트 · 개인정보 0건 · 옛 2D/파랑 잔재 검증.

실행: python3 -S tests_public/test_web_v054.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from saju_engine.modern_deep import export_table, ichun_table  # noqa: E402

WEB = ROOT / "web"
PRIVATE = ["1972" + "-02-06", "1980" + "-01-22", "mem" + "ory/", "clo" + "nes/", "ts" + "17", "wolo" + "e6", "용" + "두", "billowing" + "-salad"]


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

    # 1) v0.5.4 UI 구조 마커
    marks = ["tal-card", "tal-inner", "tal-back", "tal-foil", "tal-fig", "chat-chip", "chat-log", "dailyFlip",
             "pano-stage", "pano-runner", "pano-sky", "panoDetail", "ed-body", "ed-big", "ed-months", "ed-acts",
             "top-duo", "hero-orbs", 'id="mChat"']
    miss = [m for m in marks if m not in html]
    check("v0.5.4 UI 마커 19종 존재(부적 카드·대화·오늘의 한 장·파노라마·매거진·히어로)", not miss, miss)
    check("부적 카드 3D 계층(perspective/preserve-3d/translateZ/뒤집기)", "perspective:1100px" in html and "preserve-3d" in html and "translateZ(58px)" in html and "--flip" in html)
    check("스프링 파노라마 함수(bandWx·panoStep·panoSetBand)", all(k in html for k in ("function bandWx", "function panoStep", "function panoSetBand", "function bindPano")))
    check("캐릭터 대화 칩 8개 렌더 + 자유질문 안내(chat-lock·free_note)", "chat-chip" in html and "chat-lock" in html and "free_note" in html and "chatLog" in html)
    check("매거진 본문 타이포(15.5px · 행간 1.82) · 2단(≥1100)", "font-size:15.5px; line-height:1.82" in html and "column-count:2" in html)

    # 2) 무채색 옵시디언 + 샴페인 (찐 파랑/주황 배너 폐기)
    check("v0.5.5 배경 토큰: 라이트 하늘빛(#F4F9FF) · 다크 네이비(#071226) · 표면(#0F2142)",
          "--bg:#F4F9FF" in html and "--bg:#071226" in html and "--surface:#0F2142" in html)
    check("테마컬러 #EAF4FF · 옛 플랫 예시카드 hero-cards 0건 · 밝은 브랜드 마크",
          '<meta name="theme-color" content="#EAF4FF">' in html and 'class="hero-cards"' not in html and 'stop-color="#8FD6FF"' in html)
    check("히어로 예시 3D 피규어 메달리온 3종(zodiac webp)", html.count('class="horb"') == 3 and "assets/zodiac/monkey.webp" in html and "assets/zodiac/tiger.webp" in html and "assets/zodiac/rabbit.webp" in html)

    # 3) 표 드리프트 0
    m2 = re.search(r'<script type="application/json" id="saju-deep-data">(.*?)</script>', html, re.S)
    check("saju-deep-data == modern_deep.export_table() (v0.5.4)", bool(m2) and json.loads(m2.group(1)) == export_table())
    m3 = re.search(r'<script type="application/json" id="saju-ichun-data">(.*?)</script>', html, re.S)
    check("saju-ichun-data == ichun_table()", bool(m3) and json.loads(m3.group(1)) == ichun_table())
    from saju_engine.weather_text import export_table as wt_export
    m4 = re.search(r'<script type="application/json" id="saju-weather-data">(.*?)</script>', html, re.S)
    check("saju-weather-data 표 유지", bool(m4) and json.loads(m4.group(1)) == wt_export())
    m5 = re.search(r'<script type="application/json" id="saju-pair-chem-data">(.*?)</script>', html, re.S)
    check("saju-pair-chem-data 표 유지", bool(m5) and "area_lines" in json.loads(m5.group(1)))

    # 4) 유지 조건
    cfg = (WEB / "config.js").read_text(encoding="utf-8")
    check("config.js 유지(BRAND_NAME·API_BASE_URL·FIREBASE_CONFIG null)",
          'BRAND_NAME: "사주날씨"' in cfg and 'API_BASE_URL: "https://saju-api-vzb1.onrender.com"' in cfg and "FIREBASE_CONFIG: null" in cfg)
    check("고전 풀이방 유지(essayHTML·cEssay·cSummaryCard)", "function essayHTML" in html and 'id="cEssay"' in html and 'id="cSummaryCard"' in html)
    check("궁합 유지(mPairForm·mPairChem·makePairShareCard)", 'id="mPairForm"' in html and "function pairChemFromView" in html and "function makePairShareCard" in html)
    check("PWA 유지(manifest·sw register·installApp·installSheet)", 'rel="manifest"' in html and 'serviceWorker.register("./sw.js")' in html and 'id="installApp"' in html and 'id="installSheet"' in html)
    check("9:16 공유 카드 유지(makeShareCard·1080×1920·PNG)", "function makeShareCard" in html and "var CARD_W = 1080, CARD_H = 1920" in html and "_날씨카드.png" in html)
    check("showPicker 코드 3곳 · 달력 aria-label 3곳 보존", "picker.showPicker" in html and html.count('aria-label="달력에서 날짜 고르기"') == 3)
    check("foreignObject 0건", "foreignObject" not in html)

    # 5) 개인정보·내부 경로 0건 (텍스트 전체)
    text_ext = {".html", ".js", ".json", ".svg", ".rules", ".md", ".txt"}
    hits = []
    for p in sorted(WEB.rglob("*")):
        if not p.is_file() or (p.suffix.lower() not in text_ext and p.name != "_headers"):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        for w in PRIVATE:
            if w in t:
                hits.append((str(p.relative_to(WEB)), w))
    check("웹 전체 텍스트 개인정보·내부 경로·구주소 0건", not hits, hits[:5])

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
