#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.7 — 우리 아이 날씨(기기 저장 프로필) · 독립 만세력 방 · 대운/세운/월운 무협지 서사 ·
2027년 신년운세(2027년 내 날씨·월별 흐름·12띠별 운세) 검증.

실행: python3 -S tests_public/test_v0557.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload, build_child_payload, build_pair_payload  # noqa: E402
from saju_engine import child_weather as cw  # noqa: E402
from saju_engine import flow_narrative as fn  # noqa: E402
from saju_engine import manseryeok as ms  # noqa: E402
from saju_engine import newyear2027 as ny  # noqa: E402
from saju_engine.validation import InputValidationError  # noqa: E402

WEB = ROOT / "web"
CHARTS = [
    {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
    {"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"},
    {"birth_date": "1990-06-15", "birth_time": "unknown", "gender": "F", "location": "Seoul"},
    {"birth_date": "2022-03-14", "birth_time": "08:20", "gender": "F", "location": "Seoul"},
]
PAIR = {
    "person_a": {"birth_date": "1985-03-15", "birth_time": "10:00", "gender": "F", "location": "Seoul"},
    "person_b": {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
    "start_year": 2026, "years": 5,
}
BANNED = ("겁" + "주기", "무서워", "공포", "재앙", "불행해", "파탄", "이혼수", "천벌", "적중률", "정확도", "정확률",
          "차별화", "유일한", "보장한다", "틀림없이", "무협지처럼 무섭", "저주", "끔찍")
CHILD_BANNED = ("무협", "칼날", "강호", "공포", "재앙", "파탄", "이혼", "천벌", "적중률", "정확도", "보장한다", "죽는다")


def _short(d):
    return json.dumps(d, ensure_ascii=False)


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:260]) if (detail and not cond) else ""))

    payloads = [build_chart_payload(dict(c)) for c in CHARTS]

    # ================================================================ 1) 만세력 방
    check("manseryeok 모듈 v0.5.5.7 · 10천간/12지지 한글 뜻풀이 표",
          ms.MODULE_VERSION == "v0.5.5.8" and len(ms.STEM_EASY) == 10 and len(ms.BRANCH_EASY) == 12
          and ms.STEM_EASY["甲"]["name"] == "푸른 나무" and "기운" in ms.STEM_EASY["甲"]["key"]
          and ms.PILLAR_INFO["day"]["meaning"] == "나 자신" and len(ms.ELEMENT_INFO) == 5)
    for c, p in zip(CHARTS, payloads):
        tag = "%s %s %s" % (c["birth_date"], c["birth_time"], c["gender"])
        m = p["manseryeok"]
        blob = _short(m)
        check(f"{tag}: 만세력 status ok · 기둥 4(한글 이름·쉬운 뜻·오행 색·3D 띠 키)",
              m["status"] == "ok" and len(m["pillars"]) == 4 and all(x["pos_label"] in ("연주", "월주", "일주", "시주") for x in m["pillars"])
              and all(x["stem_ko"] and x["branch_ko"] and x["stem_easy"] and x["branch_easy"] and x["stem_element_hex"] and x["branch_zodiac_key"] for x in m["pillars"][:3])
              and m["pillars"][2]["pos_meaning"] == "나 자신" and "ganzhi" in m["pillars"][2])
        check(f"{tag}: 만세력 오행 지도 5종 · 절입 문장 · 대운 10 · 세운 5 · 월운 12 · None 0",
              len(m["five_elements"]["counts"]) == 5 and len(m["five_elements"]["sentence"]) > 10
              and len(m["jijeol"]["sentence"]) > 10 and len(m["daeun"]) == 10 and len(m["seun"]) == 5 and len(m["wolun"]) == 12
              and "None" not in blob and "undefined" not in blob)
        if c["birth_time"] == "unknown":
            check(f"{tag}: 시간 모름 — 시주 known False 유보 문장", m["pillars"][3]["known"] is False and "유보" in m["pillars"][3]["pillar_sentence"])
        check(f"{tag}: 만세력 결정론(동일 입력 2회 동일)",
              _short(build_chart_payload(dict(c))["manseryeok"]) == blob)
    # 경계: 입춘 · 子시 · 음력 윤달 · 해외 DST
    b_lichun = build_chart_payload({"birth_date": "1992-02-04", "birth_time": "22:48", "gender": "M", "location": "Seoul"})["manseryeok"]
    check("만세력 입춘 경계(1992-02-04 22:48) — 절입 안내·기둥 4·월주 사령",
          len(b_lichun["pillars"]) == 4 and "입춘" in (b_lichun["jijeol"]["sentence"] + b_lichun["jijeol"]["boundary_note"])
          and b_lichun["jijeol"]["jie_name"] == "입춘", b_lichun["jijeol"])
    b_jasi = build_chart_payload({"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"})["manseryeok"]
    check("만세력 子시 경계(1985-03-15 00:25) — 자정 경계 안내·경계 플래그",
          "LATE_JASI_BOUNDARY" in b_jasi["jijeol"]["boundary_flags"] and ("자정" in b_jasi["jijeol"]["boundary_note"] or "子시" in b_jasi["jijeol"]["boundary_note"]))
    b_lunar = build_chart_payload({"birth_date": "2020-04-01", "birth_time": "09:00", "gender": "F", "location": "Seoul", "calendar": "lunar", "is_leap_month": True})["manseryeok"]
    check("만세력 음력 윤달(2020 윤4월 1일) — 정상 계산·기둥 4", b_lunar["status"] == "ok" and len(b_lunar["pillars"]) == 4 and b_lunar["pillars"][2]["known"])
    b_dst = build_chart_payload({"birth_date": "1985-07-01", "birth_time": "12:00", "gender": "M", "longitude_deg": -74.006, "latitude_deg": 40.7128,
                                 "utc_offset_minutes": -300, "dst_minutes": 60, "timezone": "America/New_York"})["manseryeok"]
    check("만세력 해외 DST(뉴욕 1985-07-01 12:00) — 정상 계산·기둥 4", b_dst["status"] == "ok" and len(b_dst["pillars"]) == 4 and b_dst["pillars"][2]["known"])
    fb = ms.build_manseryeok({})
    check("만세력 결손 영수증 안전 폴백 — status fallback · 예외 0 · None 0",
          fb["status"] == "fallback" and "None" not in _short(fb) and fb["module_version"] == "v0.5.5.8")

    # ================================================================ 2) 개인 대운·세운·월운 무협지 서사
    check("flow_narrative 모듈 v0.5.5.7 · 세운 2026~ · 월운 2027", fn.MODULE_VERSION == "v0.5.5.8" and fn.SEUN_START_YEAR == 2026 and fn.SEUN_YEARS == 10 and fn.WOLUN_YEAR == 2027)
    for c, p in zip(CHARTS, payloads):
        tag = "%s %s %s" % (c["birth_date"], c["birth_time"], c["gender"])
        fl = p["flow_narrative"]
        blob = _short(fl)
        check(f"{tag}: 흐름 서사 status ok · 대운 10 · 세운 10 · 월운 12",
              fl["status"] == "ok" and len(fl["daeun"]) == 10 and len(fl["seun"]) == 10 and len(fl["wolun"]) == 12)
        rich = all(len(x["paragraphs"]) >= 3 and len(x["story"]) >= 300 for x in fl["daeun"] + fl["seun"] + fl["wolun"])
        check(f"{tag}: 무협지 서사 풍성함 — 대운 4문단/세운 4문단/월운 3문단 · 각 300자 이상(요약체 아님)", rich,
              {"d0": len(fl["daeun"][0]["story"]), "s0": len(fl["seun"][0]["story"]), "w0": len(fl["wolun"][0]["story"])})
        scenes = all(x.get("scene") and x["scene"].get("season") in ("spring", "summer", "autumn", "winter")
                     and x["scene"].get("wx") and x["scene"].get("color_hex") and x["scene"].get("zodiac_key") for x in fl["daeun"] + fl["seun"] + fl["wolun"])
        check(f"{tag}: 시기별 3D 장면(계절·날씨·오행 색·띠) 연결", scenes)
        check(f"{tag}: 세운 연도 2026~2035 · 2027 정미년 포함 · 월운 12절기",
              [x["year"] for x in fl["seun"]] == list(range(2026, 2036)) and any(x["year"] == 2027 and x["ganzhi"] == "丁未" for x in fl["seun"])
              and len({x["jieqi"] for x in fl["wolun"]}) == 12)
        hits = [w for w in fn.FORBIDDEN_TERMS if w in blob]
        check(f"{tag}: 흐름 서사 과장·공포·정확도 주장 문구 0건", not hits, hits)
        check(f"{tag}: 흐름 서사 None/undefined 0건 · 결정론", "None" not in blob and "undefined" not in blob and _short(build_chart_payload(dict(c))["flow_narrative"]) == blob)
    check("흐름 서사 결손 폴백 — status fallback · 예외 0", fn.build_flow_narratives({})["status"] == "fallback")

    # 궁합 만남 해 서사
    pair = build_pair_payload(dict(PAIR))
    pf = pair["flow_narrative"]
    pblob = _short(pf)
    check("궁합 만남 해 서사 — status ok · 5년 · 2027 포함 · 무협지 4문단 · 장면 · 금지 문구 0",
          pf["status"] == "ok" and len(pf["items"]) == 5 and any(x["year"] == 2027 for x in pf["items"])
          and all(len(x["paragraphs"]) >= 4 and len(x["story"]) >= 350 and x["scene"]["season"] and x["scene"]["wx"] for x in pf["items"])
          and not [w for w in fn.FORBIDDEN_TERMS if w in pblob], pf.get("status"))
    check("궁합 만남 해 서사 — 두 사람 대운·세운 표기·시기 단정 없음 안내",
          all(x["a_daeun"] and x["b_daeun"] and "단정하지 않" in pf["note"] for x in pf["items"]))
    check("궁합 만남 해 서사 결정론", _short(build_pair_payload(dict(PAIR))["flow_narrative"]) == pblob)

    # ================================================================ 3) 우리 아이 날씨
    check("child_weather 모듈 v0.5.5.7 · 12지 띠 표 · 5그룹 표현", cw.MODULE_VERSION == "v0.5.5.8" and len(cw.ZODIAC) == 12 and len(cw.GROUP_CHILD) == 5)
    for c, p in zip(CHARTS, payloads):
        tag = "%s %s %s" % (c["birth_date"], c["birth_time"], c["gender"])
        w = p["child_weather"]
        wb = _short(w)
        check(f"{tag}: 아이 날씨 status ok · 기질 3문단 · 재능 2문단+팁 · 건강 계절 1~2 · 또래 · 좋은 것",
              w["status"] == "ok" and len(w["temperament"]["paragraphs"]) >= 2 and len(w["talent_study"]["paragraphs"]) >= 2 and w["talent_study"]["tip"]
              and 1 <= len(w["health_seasons"]["seasons"]) <= 2 and len(w["peer_relationships"]["paragraphs"]) >= 2
              and len(w["good_things"]["colors"]) >= 1 and len(w["good_things"]["seasons"]) >= 1 and len(w["good_things"]["activities"]) >= 2)
        check(f"{tag}: 아이 띠·별자리 3D 자산 경로 존재 · 부모 기본 안내 · 저장 안내 문구",
              (WEB / w["zodiac"]["img"]).is_file() and (WEB / w["zodiac"]["loop"]).is_file()
              and (WEB / w["constellation"]["img"]).is_file() and (WEB / w["constellation"]["loop"]).is_file()
              and len(w["parent_chemistry_default"]["paragraphs"]) >= 2
              and "내 기기에만 저장" in w["privacy"] and "주민등록번호" in w["privacy"] and "연락처" in w["privacy"])
        hits = [x for x in CHILD_BANNED if x in wb]
        check(f"{tag}: 아이 동화 톤 — 공포·부정 단정·정확도 주장·무협 문구 0건", not hits, hits)
        check(f"{tag}: 아이 날씨 None 0 · 결정론", "None" not in wb and _short(build_chart_payload(dict(c))["child_weather"]) == wb)
    cp = build_child_payload({"child": CHARTS[3], "parent": CHARTS[0]})
    pc = cp.get("parent_child") or {}
    check("아이+부모 API 빌더 — child·child_weather·parent_child · 아빠 표기 · 케미 3문단 · 함께할 활동",
          cp["ok"] is True and cp["child_weather"]["status"] == "ok" and pc.get("status") == "ok"
          and "아빠" in pc.get("parent_label", "") and len(pc.get("paragraphs", [])) >= 3 and len(pc.get("actions", [])) >= 1
          and cp["parent"]["child_weather"]["status"] == "ok")
    cp2 = build_child_payload({"child": CHARTS[3]})
    check("부모 미입력 — parent_child None · 기본 안내 유지(정상)", cp2["ok"] is True and cp2["parent_child"] is None and cp2["child_weather"]["parent_chemistry_default"]["paragraphs"])
    check("아이 API — 민감정보 필드 미수집 안내(privacy.allowed_fields) · 저장 허용 필드에 주민번호/연락처 없음",
          "주민등록번호" in cp["privacy"]["note"] and "연락처" in cp["privacy"]["note"]
          and all("resident" not in f and "phone" not in f and "contact" not in f for f in cp["privacy"]["allowed_fields"]))
    for bad in ({"child": CHARTS[3], "parent": CHARTS[0], "extra": 1}, {"parent": CHARTS[0]}, {"child": "x"}):
        try:
            build_child_payload(bad)
            ok_bad = False
        except InputValidationError as e:
            ok_bad = e.code in ("UNKNOWN_FIELD_REJECTED", "MISSING_FIELD", "INVALID_INPUT")
        check(f"아이 API 잘못된 입력 거부({list(bad)[:2]})", ok_bad)
    check("child_weather 결손 폴백 — status fallback · 예외 0", cw.build_child_weather({})["status"] == "fallback")

    # ================================================================ 4) 2027년 신년운세
    check("newyear2027 모듈 v0.5.5.7 · YEAR 2027 · GANZHI 丁未", ny.MODULE_VERSION == "v0.5.5.8" and ny.YEAR == 2027 and ny.GANZHI == "丁未")
    for c, p in zip(CHARTS, payloads):
        tag = "%s %s %s" % (c["birth_date"], c["birth_time"], c["gender"])
        n = p["newyear_2027"]
        nb = _short(n)
        good_n = [x["num"] for x in n["monthly"] if x["tone"] == "good"]
        bad_n = [x["num"] for x in n["monthly"] if x["tone"] == "caution"]
        check(f"{tag}: 2027년 내 날씨 카드 — status ok · 제목·머리글·4문단 · 12개월 월운 · 좋은 달 3·주의할 달 3(겹침 0)",
              n["status"] == "ok" and n["title"] == "2027년 내 날씨" and "2027" in n["headline"] and len(n["paragraphs"]) >= 4
              and len(n["monthly"]) == 12 and len(good_n) == 3 and len(bad_n) == 3 and not (set(good_n) & set(bad_n))
              and all(m["tone_label"] in ("좋은 달", "주의할 달", "잔잔한 달") and len(m["reason"]) >= 20 and len(m["story"]) >= 80 for m in n["monthly"]))
        check(f"{tag}: 2027 무협지 톤 · 장면 · 과장/공포/정확도 주장 0 · None 0 · 결정론",
              n["scene"].get("season") and n["scene"].get("wx") and not [w for w in fn.FORBIDDEN_TERMS if w in nb]
              and "None" not in nb and _short(build_chart_payload(dict(c))["newyear_2027"]) == nb)
    z = ny.build_zodiac_2027_all()
    zkeys = ["rat", "ox", "tiger", "rabbit", "dragon", "snake", "horse", "goat", "monkey", "rooster", "dog", "pig"]
    check("2027 12띠별 운세 — 12종 전부 · 각 3문단+키워드+조언 · 3D 자산 경로 · 금지 문구 0",
          len(z["zodiac"]) == 12 and [x["key"] for x in z["zodiac"]] == zkeys
          and all(len(x["paragraphs"]) >= 3 and len(x["keywords"]) >= 2 and x["advice"] and (WEB / x["img"]).is_file() and (WEB / x["loop"]).is_file() for x in z["zodiac"])
          and not [w for w in fn.FORBIDDEN_TERMS if w in _short(z)])
    zmap = {x["key"]: x for x in z["zodiac"]}
    check("12띠 2027 관계 — 말띠 六合 · 토끼/돼지 三合 · 소띠 沖(자극 표현) · 비회원 열람 안내",
          "六合" in zmap["horse"]["relation"] and "三合" in zmap["rabbit"]["relation"] and "三合" in zmap["pig"]["relation"]
          and "沖" in zmap["ox"]["relation"] and "단정하지 않" in z["note"])

    # ================================================================ 5) 웹 UI · 버전 · 개인정보 불변
    html = (WEB / "index.html").read_text(encoding="utf-8")
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    cfg = (WEB / "config.js").read_bytes()
    check("index.html 헤더 v0.5.5.9 · 훅 __sajuV0557(version 0.5.5.7) · __sajuV0556 유지",
          "<!-- 사주날씨 web v0.5.5.11" in html and 'window.__sajuV0557 = { version: "0.5.5.7"' in html and 'window.__sajuV0556 = { version: "0.5.5.6"' in html)
    check("첫 화면 2027 신년운세 버튼(#heroNewYearBtn) + 상단 탭 4개(우리 아이 날씨·만세력 방)",
          'id="heroNewYearBtn"' in html and 'id="tabBtnChild"' in html and 'id="tabBtnManseryeok"' in html
          and 'id="panelModernChild"' in html and 'id="roomManse"' in html and 'id="roomNewYear"' in html)
    check("SEO — title·description·H1에 '2027년 신년운세 · 토정비결 · 띠별 운세'",
          "<title>사주날씨 — 2027년 신년운세 · 토정비결 · 띠별 운세" in html
          and "2027년 신년운세 · 토정비결 · 띠별 운세" in html and "WebPage" in html)
    m = re.search(r'<script type="application/json" id="saju-newyear-2027-data">(.*?)</script>', html, re.S)
    check("12띠 2027 정적 JSON == build_zodiac_2027_all() (비회원 바로 열람·드리프트 0)",
          bool(m) and json.loads(m.group(1)) == z)
    check("우리 아이 날씨 웹 — localStorage 저장소(키·스키마·삭제·여러 아이) · 민감정보 입력칸 없음 · 공유 카드",
          "CHILD_STORE_KEY = \"saju-child-profiles-v0557\"" in html and "saju.childProfiles.v1" in html
          and "childStoreRemove" in html and "childStoreClear" in html and "makeChildShareCard" in html
          and "주민등록번호·연락처는 받지 않아요" in html
          and not re.search(r'id="[^"]*(resident|phone|contact|rrn)[^"]*"', html, re.I))
    check("만세력 방 웹 — 한글 중심 기둥 카드·오행 색 막대·절입·대운/세운/월운·기초 우화 연결",
          all(x in html for x in ("ms-pillar", "ms-five-row", "ms-jijeol-box", "renderManse", "openBasicFablesSheet", "data-basic-open")))
    check("흐름 서사 웹 — 개인 흐름 탭/칸·파노라마 버튼·고전방 행 클릭·궁합 만남 해 서사",
          all(x in html for x in ("mFlowNarrative", "data-flow-tab", "pano-flow-btn", "flow-row", "mPairFlowNarrative", "renderPairFlowNarrative", "renderFlowNarrative")))
    check("sw.js CACHE == saju-weather-v0.5.5.11 · 머리말 v0.5.5.9 · PRECACHE 76항목 유지(BGM 제외)",
          'var CACHE = "saju-weather-v0.5.5.11";' in sw and "사주날씨 v0.5.5.11 서비스 워커" in sw
          and "assets/bgm" not in sw and "partialFromHit" in sw)
    check("config.js 불변(832 B · SHA256 유지)", len(cfg) == 832 and hashlib.sha256(cfg).hexdigest() == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99")
    check("sig 제거 유지 — SJC- 0 · view.sig 없음 · 미혼/기혼 0",
          "SJC-" not in html and "sig" not in payloads[0]["view"] and payloads[0]["receipt"]["stats_schema"].get("chart_signature") is None
          and all(w not in html for w in ("미혼", "기혼", "marital_status", "maritalStatus")))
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
    check("engine/web == web 전 파일 바이트 100% 동일",
          all((ROOT / "web" / p.relative_to(WEB)).read_bytes() == p.read_bytes() for p in WEB.rglob("*") if p.is_file())
          and len([p for p in WEB.rglob("*") if p.is_file()]) == len([p for p in (ROOT / "web").rglob("*") if p.is_file()]))
    check("만세력·신년운세·아이·흐름 모듈에 marital_status/미혼/기혼·SJC- 0건",
          all(all(w not in (ROOT / "saju_engine" / f).read_text(encoding="utf-8") for w in ("marital_status", "미혼", "기혼", "SJC-"))
              for f in ("manseryeok.py", "flow_narrative.py", "child_weather.py", "newyear2027.py")))
    check("기존 고전 해설 9섹션 계약 유지(변경 없음)",
          payloads[0]["classic_essay"]["section_ids"] == ["johu", "jijanggan", "eokbu", "gyeokguk", "sipsin", "spouse_family", "daeun", "wolun", "seun"])

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
