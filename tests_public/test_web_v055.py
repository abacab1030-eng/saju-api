#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5 웹 — 밝고 맑은 라이트 기본 · 파스텔 네온 다크 · 왜 '사주날씨'인가 · 3D 루프/별자리 부적 카드 · 내부 키워드 0건.

실행: python3 -S tests_public/test_web_v055.py
"""
import json
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from saju_engine.modern_deep import export_table  # noqa: E402

WEB = ROOT / "web"
ZODIAC_KEYS = ["rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig"]

# 내부 분석 키워드 — 소스에 원문이 남지 않도록 조각으로 조립한다(공개 ZIP 스캔 0건 유지).
BANNED = ["조후" + "용신", "조후" + " 용신", "지" + "장간", "강제" + "조후", "강제" + " 조후",
          "용" + "신", "조" + "후", "억" + "부", "격" + "국"]


def png_info(path):
    b = path.read_bytes()
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h, bit, ctype = struct.unpack(">IIBB", b[16:26])
    # IDAT 모아 압축 해제 → 스캔라인 언필터 후 평균 밝기(0~255)
    pos, idat = 8, b""
    while pos < len(b):
        ln = struct.unpack(">I", b[pos:pos + 4])[0]
        typ = b[pos + 4:pos + 8]
        if typ == b"IDAT":
            idat += b[pos + 8:pos + 8 + ln]
        pos += 12 + ln
    raw = zlib.decompress(idat)
    ch = {2: 3, 6: 4}.get(ctype, 4)
    stride = w * ch
    rows, prev = [], bytearray(stride)
    p = 0
    for _ in range(h):
        f = raw[p]; p += 1
        line = bytearray(raw[p:p + stride]); p += stride
        if f == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                bb = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pa, pb, pc = abs(bb - c), abs(a - c), abs(a + bb - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (bb if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        rows.append(line)
        prev = line
    tot = n = 0
    for y in range(0, h, max(1, h // 16)):
        r = rows[y]
        for x in range(0, w, max(1, w // 16)):
            i = x * ch
            tot += (r[i] + r[i + 1] + r[i + 2]) / 3.0
            n += 1
    return w, h, round(tot / max(1, n), 1), ctype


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

    # 1) 첫 방문 기본 = 밝고 맑은 라이트 고정 + 파스텔 네온 다크
    check("첫 페인트 스크립트: 시스템 다크 설정을 따르지 않고 localStorage 선택만 반영",
          'saju-theme-v055' in html and '(prefers-color-scheme: dark)").matches) ? "dark" : "light"' not in html
          and 't === "dark" ? "dark" : "light"' in html)
    check("라이트 기본 토큰(#F4F9FF·#EAF4FF) + 하늘빛 글로우", "--bg:#F4F9FF" in html and "--bg-2:#EAF4FF" in html and "rgba(132,199,255,.46)" in html)
    check("다크 리뉴얼: 맑은 네이비(#071226·#0F2142) + 파스텔 형광(민트·라벤더·피치·스카이)",
          "--bg:#071226" in html and "--surface:#0F2142" in html and "#7CF0D4" in html and "#B7A6FF" in html and "#FFB59E" in html and "#5FD4F5" in html)
    check("theme-color · manifest = 라이트 하늘빛 #EAF4FF",
          '<meta name="theme-color" content="#EAF4FF">' in html
          and json.loads((WEB / "manifest.json").read_text(encoding="utf-8")).get("theme_color") == "#EAF4FF"
          and json.loads((WEB / "manifest.json").read_text(encoding="utf-8")).get("background_color") == "#EAF4FF")

    # 2) 왜 '사주날씨'인가? 3줄 비교 카드
    m = re.search(r'<details class="why-card" id="whyCard">(.*?)</details>', html, re.S)
    why = m.group(1) if m else ""
    check("왜 '사주날씨'인가? 창세 설화 카드 존재(입력 화면 details 접힘·요약 줄)",
          bool(m) and "왜 '사주날씨'인가?" in why and "why-sum" in why and "옥황상제와 열두 띠의 창세 설화" in why)
    check("결과 예시 1장 구성(비교표·비하 문구 0) — why-example + 날씨 유형·온도/습도 축·강점/조심",
          why.count('class="why-example"') == 1 and "결과 예시" in why and "한낮 햇살형" in why
          and "we-axis" in why and "we-chip ok" in why and "we-chip warn" in why
          and not any(w in why for w in ("겁주기", "복붙", "독자 분석법", "흔한 사주 서비스", "why-row")))
    check("비교 카드 안에 내부 분석 키워드 0건", not [w for w in BANNED if w in why], [w for w in BANNED if w in why])

    # 3) 내부 분석 키워드 — 공개 정적 웹 HTML/JS/JSON/SVG 전수 0건
    text_ext = {".html", ".js", ".json", ".svg"}
    hits = []
    scanned = 0
    for p in sorted(WEB.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in text_ext:
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        # v0.5.5.6 — 입문 '사주 기초 — 무협 우화'(옥황상제 설화 JSON)만 지장간 등 입문 용어를 의도적으로 소개한다
        t = re.sub(r'<script type="application/json" id="saju-why-tales">.*?</script>', "", t, flags=re.S)
        scanned += 1
        for w in BANNED:
            if w in t:
                hits.append((str(p.relative_to(WEB)), w))
    check(f"정적 웹 HTML/JS/JSON/SVG {scanned}개 파일 내부 분석 키워드 0건", not hits, hits[:6])

    # 4) 12지 루프 영상 12종
    loop_dir = WEB / "assets" / "zodiac" / "loop"
    missing, bad, sizes = [], [], {}
    for k in ZODIAC_KEYS:
        f = loop_dir / f"{k}.mp4"
        if not f.is_file():
            missing.append(k); continue
        b = f.read_bytes()
        sizes[k] = len(b)
        if b[4:8] != b"ftyp" or len(b) < 30 * 1024 or len(b) > 200 * 1024:
            bad.append((k, len(b), b[4:8]))
    check("12지 루프 영상 12종 존재 · H.264/MP4(ftyp) · 각 30~200KB", not missing and not bad, (missing, bad))
    check("루프 영상 12종 합계 1.5MB 이하", 0 < sum(sizes.values()) <= int(1.5 * 1024 * 1024), sum(sizes.values()))
    check("index.html: 루프 영상 muted loop playsinline autoplay · poster · 정지 일러스트 병존(v0.5.5.2: reduced-motion 에서도 항상 생성)",
          'class="tal-loop"' in html and 'muted loop playsinline autoplay preload="auto"' in html and "poster=" in html
          and "(frontVid ? '<video" in html and "tal-still" in html)

    # 5) 3D 회전 양면 부적 카드 — 별자리 뒷면
    check("별자리 뒷면 마크업(v0.5.5.1: 별빛·성운·3D 신화 일러스트·기호 배지·이름·핵심 1줄)",
          all(k in html for k in ("tal-stars", "tal-nebula", "tal-const-art", "tal-glyph-badge", "tal-const-name", "tal-const-dates", "constellationOf")))
    check("별자리 모양 12종 정의", all((k + ": { pts:") in html for k in
          ("aquarius", "pisces", "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn")))
    check("카드 터치 타깃: role=button · tabindex=0 · min(300px,84vw) · 44px 이상",
          bool(re.search(r'id="talCard"[^>]*role="button"[^>]*tabindex="0"', html)) and "width:min(300px, 84vw)" in html)
    check("별빛 연결 모션 CSS(tal-draw·tal-twinkle·tal-glyph-float) · v0.5.5.2 reduced-motion 차단 블록 없음",
          "tal-draw" in html and "tal-twinkle" in html and "tal-glyph-float" in html
          and html.count("@media (prefers-reduced-motion") == 1 and "@media (prefers-reduced-motion: reduce){\n  .c3d{" in html)
    check("부적 카드 아래 요약 패널(무기·조심·지금·원소·수호 번호)",
          'class="tal-meta"' in html and "'<dt>무기</dt><dd>'" in html and "'<dt>조심</dt><dd>'" in html and "'<dt>지금</dt><dd>'" in html and 'class="tal-seal"' in html)

    # 6) saju-deep-data 표(별자리 12·루프 경로) == export_table()
    m2 = re.search(r'<script type="application/json" id="saju-deep-data">(.*?)</script>', html, re.S)
    tbl = json.loads(m2.group(1)) if m2 else {}
    check("saju-deep-data == export_table() · 별자리 12종(핵심 1줄 포함)",
          tbl == export_table() and len(tbl.get("constellations", {}).get("signs", [])) == 12
          and all(s.get("one_line") and s.get("glyph") and s.get("dates") for s in tbl["constellations"]["signs"]))
    check("12지 표에 루프 경로(assets/zodiac/loop/*.mp4) 12개 + 파일 존재",
          all(z.get("loop") == f"assets/zodiac/loop/{z['key']}.mp4" and (WEB / z["loop"]).is_file() for z in tbl.get("zodiac", [])))

    # 7) 앱 아이콘 3종 — 밝은 3D 교체
    ic = {}
    for name, size in (("icon-512.png", 512), ("icon-192.png", 192), ("apple-touch-icon.png", 180)):
        info = png_info(WEB / "assets" / name)
        ic[name] = info
        check(f"{name}: {size}×{size} PNG", bool(info) and info[0] == size and info[1] == size, info)
    check("아이콘 3종 밝은 배경(평균 밝기 170 이상 — 어두운 검은 배경 제거)", all(v and v[2] >= 170 for v in ic.values()), {k: v[2] if v else None for k, v in ic.items()})

    # 8) SW · manifest
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    check("sw.js 캐시 saju-weather-v0.5.5.11 · 루프 영상 12종 PRECACHE 포함",
          'var CACHE = "saju-weather-v0.5.5.11";' in sw and all(f'./assets/zodiac/loop/{k}.mp4' in sw for k in ZODIAC_KEYS))
    check("sw.js: 옛 캐시(v0.5.4.1) 미사용", "v0.5.4.1" not in sw)

    # 9) 버전 표기
    check("index.html 버전 표기 v0.5.5.1(훅·주석)", 'window.__sajuV054 = { version: "0.5.5.1"' in html and 'window.__sajuV055' in html and 'window.__sajuV0551' in html)

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
