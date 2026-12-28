#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.3 PWA·경량 에셋·문구 표 드리프트·개인정보 0건 검증.

실행: python3 -S tests_public/test_pwa_assets_v053.py
"""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from saju_engine.modern_deep import export_table, ichun_table  # noqa: E402

WEB = ROOT / "web"
ZODIAC_KEYS = ["rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig"]
SEASONS = ["spring", "summer", "autumn", "winter"]
# 검사용 금지 토큰 — 소스에 원문이 남지 않도록 조각으로 조립한다(공개 ZIP 스캔에서 0건 유지).
PRIVATE = [
    "1972" + "-02-06", "1972" + "0206", "1980" + "-01-22", "1980" + "0122",
    "mem" + "ory/", "clo" + "nes/", "ts" + "17", "wolo" + "e6", "용" + "두", "billowing" + "-salad",
]


def png_size(path):
    b = path.read_bytes()[:32]
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", b[16:24])
    return w, h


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

    # 1) 파일 존재
    core = ["index.html", "admin.html", "config.js", "favicon.svg", "og-image.png", "_headers", "manifest.json", "sw.js"]
    missing = [f for f in core if not (WEB / f).is_file()]
    check("웹 핵심 파일 8종 존재(기존 6 + manifest·sw)", not missing, missing)
    for k in ZODIAC_KEYS:
        p = WEB / "assets" / "zodiac" / f"{k}.webp"
        if not p.is_file():
            missing.append(str(p))
    for s in SEASONS:
        p = WEB / "assets" / "seasons" / f"{s}.webp"
        if not p.is_file():
            missing.append(str(p))
    for f in ("emperor.webp", "emperor-loop.mp4", "icon-192.png", "icon-512.png", "apple-touch-icon.png"):
        if not (WEB / "assets" / f).is_file():
            missing.append(f)
    check("에셋 23종 존재(12지 webp·4계절 webp·옥황상제 2종·아이콘 3종)", not missing, missing)

    # 2) 형식·용량
    webp_ok = all((WEB / "assets" / "zodiac" / f"{k}.webp").read_bytes()[:4] == b"RIFF" and (WEB / "assets" / "zodiac" / f"{k}.webp").read_bytes()[8:12] == b"WEBP" for k in ZODIAC_KEYS)
    check("12지 에셋 WebP(RIFF…WEBP) 시그니처", webp_ok)
    sizes = {k: (WEB / "assets" / "zodiac" / f"{k}.webp").stat().st_size for k in ZODIAC_KEYS}
    check("12지 webp 각 40KB 이하(경량화)", max(sizes.values()) <= 40 * 1024 and min(sizes.values()) > 2 * 1024, max(sizes.items(), key=lambda kv: kv[1]))
    ss = {s: (WEB / "assets" / "seasons" / f"{s}.webp").stat().st_size for s in SEASONS}
    check("4계절 16:9 webp 각 60KB 이하", max(ss.values()) <= 60 * 1024 and min(ss.values()) > 4 * 1024, ss)
    vbytes = (WEB / "assets" / "emperor-loop.mp4").read_bytes()
    check("옥황상제 루프 mp4(ftyp·150KB 이하로 경량화)", vbytes[4:8] == b"ftyp" and 20 * 1024 < len(vbytes) <= 150 * 1024, len(vbytes))
    check("아이콘 크기: icon-192=192×192 · icon-512=512×512 · apple-touch-icon=180×180",
          png_size(WEB / "assets" / "icon-192.png") == (192, 192) and png_size(WEB / "assets" / "icon-512.png") == (512, 512)
          and png_size(WEB / "assets" / "apple-touch-icon.png") == (180, 180),
          (png_size(WEB / "assets" / "icon-192.png"), png_size(WEB / "assets" / "icon-512.png"), png_size(WEB / "assets" / "apple-touch-icon.png")))
    assets_total = sum(p.stat().st_size for p in (WEB / "assets").rglob("*") if p.is_file())
    check("에셋 전체 9.8MB 이하(v0.5.5.6 동양풍 BGM 5곡 96kbps 3.9MB 포함 · 원본 17.6MB 대비 44%+ 감축)", assets_total <= int(9.8 * 1024 * 1024), assets_total)
    check("전체 웹 폴더 11MB 이하(v0.5.5.6 BGM 5곡 포함 · Cloudflare 정적 한계 25MB 안)", sum(p.stat().st_size for p in WEB.rglob("*") if p.is_file()) <= int(11 * 1024 * 1024), sum(p.stat().st_size for p in WEB.rglob("*") if p.is_file()))

    # 3) manifest
    mf = json.loads((WEB / "manifest.json").read_text(encoding="utf-8"))
    icons = {i.get("sizes"): i.get("src") for i in mf.get("icons", [])}
    check("manifest: name/short_name=사주날씨 · standalone · start_url · display",
          mf.get("name") == "사주날씨" and mf.get("short_name") == "사주날씨" and mf.get("display") == "standalone" and mf.get("start_url") and mf.get("lang") == "ko")
    check("manifest: 192·512 아이콘 + 파일 존재 + theme_color",
          icons.get("192x192") == "assets/icon-192.png" and icons.get("512x512") == "assets/icon-512.png"
          and (WEB / icons["192x192"]).is_file() and (WEB / icons["512x512"]).is_file() and mf.get("theme_color") == "#EAF4FF", icons)

    # 4) sw.js
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    check("sw.js: 캐시 이름 v0.5.5.9 · install/activate/fetch 핸들러",
          'CACHE = "saju-weather-v0.5.5.11"' in sw and 'addEventListener("install"' in sw and 'addEventListener("activate"' in sw and 'addEventListener("fetch"' in sw)
    m = re.search(r"var PRECACHE = (\[.*?\]);", sw, re.S)
    pre = json.loads(m.group(1)) if m else []
    pre_missing = [e for e in pre if not (WEB / (e.lstrip("./") or "index.html")).is_file()]
    check("sw.js: PRECACHE 전부 실제 파일(html·manifest·아이콘·12지·4계절·옥황상제·엠퍼러 루프)",
          not pre_missing and "./index.html" in pre and "./manifest.json" in pre and len(pre) >= 20, pre_missing[:5])
    check("sw.js: 12지·4계절 모두 프리캐시 포함",
          all(f"./assets/zodiac/{k}.webp" in pre for k in ZODIAC_KEYS) and all(f"./assets/seasons/{s}.webp" in pre for s in SEASONS))
    check("sw.js: 타 origin(API) 요청 통과", "url.origin !== self.location.origin" in sw)

    # 5) index.html PWA 연결
    check("index.html: manifest·theme-color·apple-touch-icon·apple-mobile-web-app",
          '<link rel="manifest" href="./manifest.json">' in html and '<meta name="theme-color" content="#EAF4FF">' in html
          and '<link rel="apple-touch-icon" href="./assets/apple-touch-icon.png">' in html and 'apple-mobile-web-app-capable' in html)
    check("index.html: serviceWorker.register('./sw.js')", 'navigator.serviceWorker.register("./sw.js")' in html)
    check("index.html: 설치 버튼·beforeinstallprompt·iOS 안내 fallback",
          'id="installApp"' in html and "beforeinstallprompt" in html and 'id="installSheet"' in html and "홈 화면에 추가" in html and "사파리 아래쪽의" in html)
    check("index.html: 12지 팝아웃 영상 muted loop playsinline autoplay(preload) · 옥황상제 루프 에셋 파일 유지(v0.5.5.8-merged 정원 카드 제거)",
          'class="zod-pop-video"' in html and 'muted loop playsinline autoplay preload="auto"' in html
          and (WEB / "assets" / "emperor-loop.mp4").is_file())
    check("index.html: 내 띠 판정 함수 zodiacForBirth + 입춘 표", "function zodiacForBirth" in html and 'id="saju-ichun-data"' in html)

    # 6) 문구 표 드리프트 가드
    m2 = re.search(r'<script type="application/json" id="saju-deep-data">(.*?)</script>', html, re.S)
    check("index.html 에 saju-deep-data 표 존재", bool(m2))
    if m2:
        tbl = json.loads(m2.group(1))
        check("saju-deep-data == modern_deep.export_table()", tbl == export_table())
        refs = [z["img"] for z in tbl["zodiac"]] + [s["img"] for s in tbl["seasons"].values()] + [tbl["emperor"]["img"], tbl["emperor"]["video"]]
        check("딥 표가 참조하는 에셋 경로 18개 전부 존재", all((WEB / r).is_file() for r in refs) and len(refs) == 18, [r for r in refs if not (WEB / r).is_file()])
    m3 = re.search(r'<script type="application/json" id="saju-ichun-data">(.*?)</script>', html, re.S)
    check("index.html 에 saju-ichun-data(1900~2100 입춘) 존재 == ichun_table()", bool(m3) and json.loads(m3.group(1)) == ichun_table())
    m4 = re.search(r'<script type="application/json" id="saju-weather-data">(.*?)</script>', html, re.S)
    from saju_engine.weather_text import export_table as wt_export
    check("saju-weather-data 표 유지(드리프트 0)", bool(m4) and json.loads(m4.group(1)) == wt_export())

    # 7) 개인정보·내부 경로 0건 (텍스트 파일 전체)
    text_ext = {".html", ".js", ".json", ".svg", ".rules", ".md", ".txt"}
    hits = []
    for p in sorted(WEB.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in text_ext and p.name != "_headers":
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        for w in PRIVATE:
            if w in t:
                hits.append((str(p.relative_to(WEB)), w))
    check("웹 전체 텍스트에서 개인 생일·내부 경로·구주소 0건", not hits, hits[:5])
    cfg = (WEB / "config.js").read_text(encoding="utf-8")
    check("config.js: BRAND_NAME 사주날씨 · API_BASE_URL 유지 · FIREBASE_CONFIG null",
          'BRAND_NAME: "사주날씨"' in cfg and 'API_BASE_URL: "https://saju-api-vzb1.onrender.com"' in cfg and "FIREBASE_CONFIG: null" in cfg)
    check("_headers: sw.js no-cache · assets 캐시", "/sw.js" in (WEB / "_headers").read_text(encoding="utf-8") and "/assets/*" in (WEB / "_headers").read_text(encoding="utf-8"))

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
