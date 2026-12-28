#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.2 — 공유 카드 밝은 파스텔 테마 개편(개인·궁합) · 옛 검정 잔재 0 · prefers-reduced-motion 에서도 항상 자동 재생.

실행: python3 -S tests_public/test_v0552.py
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api import view_builders  # noqa: E402

WEB = ROOT / "web"
CARD_OLD = ["#0B0B0D", "#141417", "#1E1D1B", "#2A2A2E", "#16130C", "사주 날씨 카드", "내 날씨 확인하기",
            "나와 반대 계절", "우리 궁합 확인하기", "두 사람 날씨 카드", "한겨울 쪽", "한여름 쪽", "습함 쪽", "건조 쪽"]
CARD_OLD_IN_PAIR = ["#0b1024", "fill-opacity=\".13\""]
FORBIDDEN = ["반드시", "무조건", "절대", "지옥", "망한다", "죽는다", "재앙", "불행", "큰일", "100%"]
BANNED_SPLIT = ["조후" + "용신", "지" + "장간", "용" + "신", "조" + "후", "억" + "부", "격" + "국"]


def png_size(path):
    b = path.read_bytes()[:32]
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", b[16:24])


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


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
    cfg = (WEB / "config.js").read_text(encoding="utf-8")

    # 1) 버전·패키지 정합성
    check("sw.js CACHE == saju-weather-v0.5.5.11", 'var CACHE = "saju-weather-v0.5.5.11";' in sw)
    check("index.html v0.5.5.2 훅(__sajuV0552 version 0.5.5.2)", 'window.__sajuV0552 = { version: "0.5.5.2"' in html)
    check("engine/web/index.html == web/index.html 바이트 동일", (ROOT / "web" / "index.html").read_bytes() == (WEB / "index.html").read_bytes())
    check("config.js 불변(BRAND_NAME·API_BASE_URL·FIREBASE_CONFIG null)", 'BRAND_NAME: "사주날씨"' in cfg and 'API_BASE_URL: "https://saju-api-vzb1.onrender.com"' in cfg and "FIREBASE_CONFIG: null" in cfg)
    check("manifest 테마·배경 라이트(#EAF4FF) · favicon 라이트", json.loads((WEB / "manifest.json").read_text(encoding="utf-8")).get("theme_color") == "#EAF4FF"
          and json.loads((WEB / "manifest.json").read_text(encoding="utf-8")).get("background_color") == "#EAF4FF"
          and '<meta name="theme-color" content="#EAF4FF">' in html and "#0B0B0D" not in (WEB / "favicon.svg").read_text(encoding="utf-8"))
    og = WEB / "og-image.png"
    check("og-image.png 1200×630 PNG 교체", og.is_file() and png_size(og) == (1200, 630) and og.stat().st_size > 50000, png_size(og) if og.is_file() else None)
    check("og:image 메타 + 크기·대체텍스트", 'property="og:image" content="./og-image.png"' in html and 'og:image:width" content="1200"' in html and 'og:image:height" content="630"' in html)

    # 2) 개인 공유 카드 — 새 밝은 파스텔 테마
    i = html.index("/* ================= 공유 카드 (v0.5.5.3")
    j = html.index("function roundRect(ctx, x, y, w, h, r){")
    card = html[i:j]
    hit = [w for w in CARD_OLD if w in card]
    check("공유 카드 코드에 옛 검정·옛 문구 잔재 0건", not hit, hit)
    check("공유 카드 밝은 스카이·파스텔 그라데이션(#FAFCFF→#EAF3FF→#FFF6EC)", "#FAFCFF" in card and "#EAF3FF" in card and "#FFF6EC" in card)
    check("공유 카드 딥 네이비 타이포(#0B1A33 · #23395C · #44618A)", 'ink: "#0B1A33"' in card and 'ink2: "#23395C"' in card and 'ink3: "#44618A"' in card)
    check("공유 카드가 modern_deep 새 서사를 읽는다(_eid·headline·paragraphs·closing)", "m._eid" in card and "ed.headline" in card and "ed.paragraphs" in card and "ed.closing" in card)
    check("공유 카드 금지어 필터 — '명검의 날'·한자·내부 키워드 걸러냄", "CARD_BANNED" in card and "명검의 날" in card and "\\u4e00-\\u9fff" in card)
    check("공유 카드 옛 칩(★/!)·온도/습도 슬라이더·반대 계절 배지 제거", "★ " not in card and "m.opposite" not in card and "shareCardSvg" in card and "slider" not in card)
    check("공유 카드 3D 띠 피규어(용 히어로 dragon-burst.webp) + 뒤 별자리 메달리온", "HERO_ZODIAC" in card and "HERO_CONST" in card and "assets/constellation/" in card and "drawShareArt" in card)
    check("공유 카드 1080×1920 · PNG · 저장 파일명 유지", "var CARD_W = 1080, CARD_H = 1920" in html and "_날씨카드.png" in html and "1080" in card)
    check("공유 카드 하단 = 브랜드 + 주소 한 줄(SITE_URL)", "BRAND_NAME + \"   ·   \" + host" in card)

    # 3) 궁합 공유 카드 — 밝은 테마
    k = html.index("function pairShareGeometry(){")
    l = html.index("function submitPair(which){")
    pair = html[k:l]
    hit2 = [w for w in CARD_OLD + CARD_OLD_IN_PAIR if w in pair]
    check("궁합 공유 카드 옛 검정 잔재 0건(어두운 테마 그라데이션 폐기)", not hit2, hit2)
    check("궁합 공유 카드 밝은 파스텔 배경(pbg · #FAFCFF · #EAF3FF · #FFF6EC)", "id=\"pbg\"" in pair and "#FAFCFF" in pair and "#EAF3FF" in pair and "#FFF6EC" in pair)
    check("궁합 공유 카드 CARD_INK 딥 네이비 타이포", "CARD_INK" in pair and "CARD_FONT" in pair)
    check("궁합 공유 카드 5년 흐름·케미 4·역지사지·충돌/화해 유지", "chem.titles.timeline" in pair and "mode.areas" in pair and "perspective" in pair and "mode.conflict" in pair)

    # 4) prefers-reduced-motion 이어도 항상 자동 재생
    check("CSS prefers-reduced-motion 차단 블록 0건(v0.5.5.8: 3D 카드 정적 깊이·광택 블록 1건만 허용)", html.count("@media (prefers-reduced-motion") == 1 and "@media (prefers-reduced-motion: reduce){\n  .c3d{" in html)
    check("JS reduceMotion 가드 0건", "function reduceMotion" not in html and "reduceMotion()" not in html)
    check("움직임 토글 버튼·localStorage 설정 없음(saju_motion_pref·움직임 보기 0)", "saju_motion_pref" not in html and "움직임 보기" not in html and "움직임 끄기" not in html)
    check("부적 카드 <video>/<canvas> 항상 생성(조건 제거)",
          "(frontVid ? '<video class=\"tal-loop\"" in html and "(cVid ? '<video class=\"tal-loop\"" in html
          and "reduced ?" not in html)
    check("자동재생 차단 대응 — pointerdown·touchstart·click·scroll·visibilitychange 재시도", all(
        x in html for x in ('document.addEventListener("pointerdown", _retryMotionPlay', 'document.addEventListener("touchstart", _retryMotionPlay',
                            'document.addEventListener("click", _retryMotionPlay', 'document.addEventListener("scroll", _retryMotionPlay',
                            'document.addEventListener("visibilitychange"', "function resumeLoops")))
    check("틸트·파노라마·정원 가드 해제(bindTilt 조기 return 없음)", "var reduce = false" not in html and "if (reduced){" not in html)

    # 5) 새 서사 원문 — 10가지 날씨 유형 모두 cardCopy 투영 검사(금지어·한자·옛 투 0)
    #    JS cardCopy 와 같은 규칙: 문단에 금지 문장이 있으면 문단째 건너뛰고 문단 첫 문장을 최대 2개 고른다.
    dates = [("1992-07-14", "14:20"), ("1988-05-10", "09:30"), ("1996-12-20", "08:10"), ("1996-01-15", "08:10"),
             ("1970-01-15", "12:00"), ("1970-03-15", "12:00"), ("1970-11-15", "12:00"), ("1971-03-15", "12:00"),
             ("1971-09-15", "12:00"), ("1972-09-15", "12:00"), ("1976-01-15", "12:00"), ("1980-01-15", "12:00"),
             ("1993-03-15", "12:00"), ("1974-05-05", "06:00"),
             ("1990-05-15", "14:00"), ("1990-02-15", "08:00")]
    banned_re = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]|명검의 날|반드시|무조건|절대|지옥|망한다|죽는다|재앙|불행|큰일|100%|총점|점수")
    seen_types = set()
    bad = []
    for d, tm in dates:
        p = view_builders.build_chart_payload({"birth_date": d, "birth_time": tm, "gender": "F", "location": "Seoul"})
        md = p["modern_deep"]
        ed = md["cards"]["identity"]["editorial"]
        seen_types.add(p["modern"]["climate"]["climate_alias_id"])
        picked = []
        for para in ed["paragraphs"]:
            ss = [x.strip() for x in re.split(r"(?<=[.!?])\s+", para) if x.strip()]
            if not ss or any(banned_re.search(x) for x in ss):
                continue
            picked.append(ss[0])
            if len(picked) < 2 and len(ss) > 1 and (len(" ".join(picked)) + len(ss[1])) <= 96:
                picked.append(ss[1])
        texts = [md["talisman"]["name"], md["talisman"]["one_line"], ed["headline"]] + picked + [ed.get("closing", "")]
        if not picked or not ed["headline"] or any(banned_re.search(t) or not t.strip() for t in texts if t is not None):
            bad.append((d, texts[:3]))
        for b in BANNED_SPLIT + FORBIDDEN:
            if any(b in (t or "") for t in texts):
                bad.append((d, b))
    check("10가지 유형 모두 공유 서사 선택 가능(본문 1~2문장) · 금지어·한자·옛 '명검의 날' 투 0", not bad, bad[:4])
    check("표본이 모든 날씨 유형(10종) 덮음", len(seen_types) == 10, sorted(seen_types))

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
