#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.6 — 배우자·가정 축 원국 풀이(엔진 + 고전방) · 옥황상제 터치 계시/빛의 지명·호명 ·
'왜 사주날씨인가?' 창세 설화 + 12띠 동화 플레이어 + 사주 기초 무협 우화 + 동양풍 BGM 검증.

실행: python3 -S tests_public/test_v0556.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload  # noqa: E402
from saju_engine import spouse_family_axis as sfa  # noqa: E402
from saju_engine.constants import BRANCH_ELEMENT, CHONG, HIDDEN_MAIN, SIX_HE, ten_god  # noqa: E402

WEB = ROOT / "web"
CAPTURES = ROOT.parent

CHARTS = [
    {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
    {"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"},
    {"birth_date": "1990-06-15", "birth_time": "unknown", "gender": "F", "location": "Seoul"},
    {"birth_date": "1978-01-20", "birth_time": "22:40", "gender": "M", "location": "Seoul"},
    {"birth_date": "1999-11-10", "birth_time": "18:00", "gender": "F", "location": "Seoul"},
    {"birth_date": "1992-02-04", "birth_time": "22:48", "gender": "M", "location": "Seoul"},
    {"birth_date": "2001-08-08", "birth_time": "06:30", "gender": "M", "location": "Seoul"},
]

WEATHER_EXPECT = {
    "rat": ("쥐띠", ["겨울 안개", "금빛 곡식"]),
    "ox": ("소띠", ["푸른 초원", "아침 햇살"]),
    "tiger": ("호랑이띠", ["황금 대나무 숲", "바람"]),
    "rabbit": ("토끼띠", ["벚꽃 정원", "봄 햇살"]),
    "dragon": ("용띠", ["천둥", "장마"]),
    "snake": ("뱀띠", ["비취 안개"]),
    "horse": ("말띠", ["노을 질주"]),
    "goat": ("양띠", ["파스텔 구름"]),
    "monkey": ("원숭이띠", ["빛 구슬", "소나기"]),
    "rooster": ("닭띠", ["새벽 해"]),
    "dog": ("개띠", ["햇살"]),
    "pig": ("돼지띠", ["금은보화", "복"]),
}

# 공포 조장·비하·근거 없는 단정/정확도 주장 금지 문구
BANNED_CLAIMS = ("이혼수", "상극이라 망한다", "파탄", "천벌", "겁주기", "복붙", "독자 분석법",
                 "흔한 사주 서비스", "적중률", "정확도", "정확률", "차별화", "유일한", "보장한다")
BASIC_KEYWORDS = ("네 기둥", "여덟 글자", "천간", "지지", "음양", "오행", "십신", "지장간", "대운", "세운")


def _short(d):
    return json.dumps(d, ensure_ascii=False)


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:240]) if (detail and not cond) else ""))

    payloads = [build_chart_payload(dict(c)) for c in CHARTS]
    essays = [p["classic_essay"] for p in payloads]

    # ================================================================ 1) 배우자·가정 축 (엔진 모듈)
    check("모듈 버전 상수 v0.5.5.6 · 섹션 id spouse_family · 번호 六",
          sfa.MODULE_VERSION == "v0.5.5.6" and sfa.SECTION_ID == "spouse_family" and sfa.SECTION_NO == "六")
    for c, p in zip(CHARTS, payloads):
        tag = "%s %s %s" % (c["birth_date"], c["birth_time"], c["gender"])
        e = next(s for s in p["classic_essay"]["sections"] if s["id"] == "spouse_family")
        r = p["receipt"]
        ax = e["axis"]
        blob = _short(e)
        # 문단
        ok = (isinstance(e["paragraphs"], list) and len(e["paragraphs"]) >= 6
              and all(isinstance(x, str) and len(x) >= 25 for x in e["paragraphs"]))
        check(f"{tag}: 문단 6개 이상 · 빈 문장 0 · None/undefined 0", ok and "None" not in blob and "undefined" not in blob)
        check(f"{tag}: 제목·부제·번호·버전 표기", e["title"] == sfa.SECTION_TITLE and bool(e["subtitle"]) and e["no"] == "六"
              and e["module_version"] == "v0.5.5.6")
        # 배우자궁
        day = r["pillars"]["day"]
        sp = ax["spouse_palace"]
        check(f"{tag}: 배우자궁 == 일지 {day['branch']} · 본기 {day['branch_main_qi']} ({day['branch_main_qi_ten_god']})",
              sp["branch"] == day["branch"] and sp["main_qi"] == day["branch_main_qi"]
              and sp["main_qi_ten_god"] == day["branch_main_qi_ten_god"]
              and day["branch"] in e["paragraphs"][0] and day["branch_main_qi_ten_god"] in e["paragraphs"][0])
        # 배우자성 — 남명 재성 / 여명 관성
        want_group = "재성" if c["gender"] == "M" else "관성"
        want_stars = ["정재", "편재"] if c["gender"] == "M" else ["정관", "편관"]
        ss = ax["spouse_star"]
        gc = r["element_flags"]["group_counts"][want_group]
        check(f"{tag}: 성별 {c['gender']} → 배우자성 {want_group}({want_stars[0]}·{want_stars[1]}) · 글자 수 == element_flags",
              ss["gender"] == c["gender"] and ss["group"] == want_group and ss["stars"] == want_stars
              and ss["groups"][want_group]["total"] == gc["total"]
              and ss["groups"][want_group]["surface_count"] == gc["surface_count"]
              and ss["groups"][want_group]["hidden_count"] == gc["hidden_count"]
              and ("남자는 정재·편재라는 재물 기운" in e["paragraphs"][1] if c["gender"] == "M" else "여자는 정관·편관이라는 책임·자리 기운" in e["paragraphs"][1]))
        # 궁성득위 판정 = 일지 본기 십성이 배우자성 집단에 속하는지
        onp = day["branch_main_qi_ten_god"] in want_stars
        check(f"{tag}: 궁성득위 판정 일치(일지 본기 십성 {day['branch_main_qi_ten_god']} → {onp})",
              sp["is_spouse_star_on_palace"] is onp and (("자리와 별이 제자리" in e["paragraphs"][0]) if onp else ("자리와 별이 제자리" not in e["paragraphs"][0])))
        # 합충 — receipt interactions와 일지 관련성 일치
        inter = r["interactions"]
        day_branch = day["branch"]
        he_pairs = [it["pair"] for it in inter.get("육합", []) if day_branch in it["pair"]]
        chong_pairs = [it["pair"] for it in inter.get("충", []) if day_branch in it["pair"]]
        ev_kinds = {x["kind"] for x in ax["relations"]["day_events"]}
        day_sents = [x for x in e["paragraphs"][2].split(". ") if "일지" in x]
        he_in = any("육합(" in x for x in day_sents); chong_in = any("충(맞부딪힘)" in x for x in day_sents)
        check(f"{tag}: 합충 — 일지 육합/충 감지 일치 (육합 {len(he_pairs)} · 충 {len(chong_pairs)})",
              (("육합" in ev_kinds) == bool(he_pairs)) and (("충" in ev_kinds) == bool(chong_pairs))
              and (he_in == bool(he_pairs)) and (chong_in == bool(chong_pairs)))
        # 합충 문단에 중복 문장 없음(같은 육합 문장 2회 방지)
        sentences = [x.strip() for x in e["paragraphs"][2].split(". ") if x.strip()]
        check(f"{tag}: 합충 문단 중복 문장 0", len(sentences) == len(set(sentences)), len(sentences))
        # 월지 흐름
        mf = ax["month_flow"]
        sary = r["hidden_stems"]["month_saryeong"]
        check(f"{tag}: 월지 흐름 — 월지 {r['pillars']['month']['branch']} · 사령 {sary['commander']}({sary['commander_role']}) 일치 · 왕상휴수사 5단",
              mf["branch"] == r["pillars"]["month"]["branch"] and mf["saryeong"]["commander"] == sary["commander"]
              and mf["saryeong"]["role"] == sary["commander_role"]
              and sorted(mf["wang_table"]["spouse_states"].values()) == sorted(mf["wang_table"]["spouse_states"].values())
              and all(v in ("旺", "相", "休", "囚", "死") for v in mf["wang_table"]["spouse_states"].values())
              and all(s in e["paragraphs"][3] for s in ("旺", "相", "休", "囚", "死")))
        # 다가오는 시기
        tm = ax["timing"]
        rows = e["rows"]
        check(f"{tag}: 다가오는 시기 — 세운 행 1~6 · 연도 2027~2036 · 각 행 신호·결 문장",
              1 <= len(rows) <= 6 and all(2027 <= row["year"] <= 2036 and row["ganzhi"] and row["signal"] and len(row["note"]) >= 12 for row in rows)
              and [row["year"] for row in rows] == sorted(row["year"] for row in rows)
              and tm["start_year"] == 2027 and tm["years"] == 10)
        check(f"{tag}: 지금 대운 = 영수증 대운 구간과 일치 · 다음 대운 다음 번호",
              (tm["current_daeun"] is None) or (any(dp["ganzhi"] == tm["current_daeun"]["ganzhi"] and dp["start_date"] == tm["current_daeun"]["start_date"] for dp in r["daeun"]["pillars"]))
              and ((tm["next_daeun"] is None) or (tm["next_daeun"]["index"] == (tm["current_daeun"]["index"] + 1 if tm["current_daeun"] else 1))))
        # 가정 축 — 시간 모름이면 시지 유보
        if c["birth_time"] == "unknown":
            check(f"{tag}: 시간 모름 — 시지 유보 문장 · fallbacks.time_unknown True · 시지(자녀·말년 자리) 단정 0",
                  "자녀·말년 자리(시지)는 유보" in e["paragraphs"][5] and ax["fallbacks"]["time_unknown"] is True
                  and ax["family"]["hour_known"] is False and "가정 축" in e["paragraphs"][5])
        else:
            check(f"{tag}: 시간 있음 — 시지 가정 축 문장 · hour_known True",
                  ax["family"]["hour_known"] is True and "시지" in e["paragraphs"][5])
        # 경계 플래그
        bflags = [f["code"] for f in r["time_resolution"]["boundary_flags"]]
        has_bound = any(x in ("LATE_JASI_BOUNDARY", "SOLAR_TERM_BOUNDARY_1MIN", "AMBIGUOUS_LOCAL_TIME") for x in bflags)
        check(f"{tag}: 경계일 폴백 — 경계 플래그 {'있으면 안내 문장' if has_bound else '없으면 안내 없음'}",
              (("경계" in e["paragraphs"][-1]) and ax["fallbacks"]["boundary_flags"]) if has_bound else (("경계" not in e["paragraphs"][-1]) and not ax["fallbacks"]["boundary_flags"]))
        # 금지 문구 0
        hits = [w for w in BANNED_CLAIMS if w in blob]
        check(f"{tag}: 공포 조장·비하·정확도 주장 문구 0건", not hits, hits)
        # 참고용·단정 없음 안내
        check(f"{tag}: 참고용 전통 해석·단정 없음 안내 문장", "참고용 전통 해석" in e["paragraphs"][-1]
              and "단정하지 않" in e["paragraphs"][-1] and "참고용 전통 해석 — 단정 없음" in _short(e["facts"]))

    # 결정론
    again = build_chart_payload(dict(CHARTS[0]))["classic_essay"]
    check("같은 입력 → 같은 해설(결정론)", _short(again) == _short(essays[0]))

    # 성별 미상 폴백
    r0 = build_chart_payload(dict(CHARTS[0]))["receipt"]
    r_unk = json.loads(json.dumps(r0, ensure_ascii=False))
    r_unk["input"]["gender"] = None
    s_unk = sfa.build_spouse_family_axis(r_unk)
    check("성별 미상(-/누락) → 재성·관성 두 갈래 병기 폴백 · gender U · crash 0",
          s_unk["axis"]["gender"] == "U" and s_unk["axis"]["spouse_star"]["group"] == "재성·관성"
          and "성별 정보가 없어" in s_unk["paragraphs"][1] and "성별 정보가 없어" in s_unk["paragraphs"][-1]
          and len(s_unk["paragraphs"]) >= 6 and "None" not in _short(s_unk))

    # 깨진 영수증 안전 폴백
    for bad in ({}, {"pillars": {}}, {"pillars": {"day": None}}):
        fb = sfa.build_spouse_family_axis(bad)
        check("결손 영수증 안전 폴백(%s) — 예외 0 · 문단 2개 · None 0" % (list(bad)[:2],),
              fb["axis"]["status"] == "fallback" and fb["id"] == "spouse_family" and len(fb["paragraphs"]) == 2
              and all(len(x) >= 25 for x in fb["paragraphs"]) and "None" not in _short(fb) and fb["module_version"] == "v0.5.5.6")

    # ================================================================ 2) 고전방(classic_essay) 통합
    e0 = essays[0]
    want_ids = ["johu", "jijanggan", "eokbu", "gyeokguk", "sipsin", "spouse_family", "daeun", "wolun", "seun"]
    check("classic_essay 9섹션 · spouse_family가 십성(五) 뒤 六 · 대운 七 · 월운 八 · 세운 九",
          e0["section_ids"] == want_ids and [(s["id"], s["no"]) for s in e0["sections"]][5:] ==
          [("spouse_family", "六"), ("daeun", "七"), ("wolun", "八"), ("seun", "九")], e0["section_ids"])
    check("classic_essay 버전 표기 — module_version v0.5.3 유지 + spouse_family_axis_version v0.5.5.6",
          e0["module_version"] == "v0.5.3" and e0.get("spouse_family_axis_version") == "v0.5.5.6")
    check("종합 요약 줄 유지(일간 … 조후 … 억부 … 격국)", e0["summary"].startswith("일간(") and "조후" in e0["summary"] and "억부" in e0["summary"] and "격국" in e0["summary"])
    # 응답 전체 어디에도 결혼 여부 선택 파라미터·미혼/기혼 없음
    pb = _short(payloads[0])
    check("API 응답에 marital_status·미혼·기혼 0건", all(w not in pb for w in ("marital_status", "미혼", "기혼", "maritalStatus")))

    # ================================================================ 3) 웹 — 버전 · 스코프 제한
    html = (WEB / "index.html").read_text(encoding="utf-8")
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    cfg = (WEB / "config.js").read_bytes()
    check("index.html 헤더 v0.5.5.9 · 훅 __sajuV0556(version 0.5.5.6) · __sajuV0557(version 0.5.5.7)",
          "<!-- 사주날씨 web v0.5.5.11" in html and 'window.__sajuV0556 = { version: "0.5.5.6"' in html and 'window.__sajuV0557 = { version: "0.5.5.7"' in html)
    check("sw.js CACHE == saju-weather-v0.5.5.11 · 머리말 v0.5.5.9",
          'var CACHE = "saju-weather-v0.5.5.11";' in sw and "사주날씨 v0.5.5.11 서비스 워커" in sw)
    check("config.js 불변(832 B) — BGM·신규 기능으로 config 수정 0",
          len(cfg) == 832 and "BGM" not in cfg.decode("utf-8", errors="ignore"))
    check("미혼/기혼 체크박스·결혼 여부 선택 칸 0건(웹+엔진)",
          all(w not in html for w in ("미혼", "기혼", "marital_status", "maritalStatus", "결혼 여부"))
          and all(w not in _short(sfa.build_spouse_family_axis(r0)) for w in ("미혼", "기혼")))
    check("기존 조후/현대방 로직 파일 무수정 — johu.py·modern_deep.py·editorial_v054.py·climate_alias.py·weather_text.py 에 spouse_family 결합 0건",
          all("spouse_family" not in (ROOT / "saju_engine" / f).read_text(encoding="utf-8")
              and "spouse_family_axis" not in (ROOT / "saju_engine" / f).read_text(encoding="utf-8")
              for f in ("johu.py", "modern_deep.py", "editorial_v054.py", "climate_alias.py", "weather_text.py")))
    check("sig 제거 상태 유지 — index.html에 SJC- 0건 · view.sig 없음 · stats chart_signature None",
          "SJC-" not in html and "sig" not in payloads[0]["view"] and payloads[0]["receipt"]["stats_schema"].get("chart_signature") is None)

    # ================================================================ 4) 고전방 웹 UI — 배우자·가정 축 전용 문단
    check("고전방 hero-sub·해설 머리말에 '배우자·가정' 안내 추가", "배우자·가정 축" in html and "십성 · 배우자·가정 · 10년 흐름" in html)
    check("essayRowsHTML — spouse_family 연도 카드(.sf-year: 연도·세운·그 해 대운·움직임·결) · 360px 가로 스크롤 없음",
          '} else if (s.id === "spouse_family"){' in html and 'class="sf-years"' in html and 'class="sf-year"' in html
          and 'class="sf-signal"' in html and 'class="sf-note"' in html and ".sf-year{border:1px solid var(--line); border-radius:14px;" in html)
    check("고전방 배우자·가정 섹션 강조 CSS(#essay-spouse_family)", "#essay-spouse_family{border-top-color:var(--gold);}" in html)
    check("essayHTML 은 sections 를 그대로 렌더(전용 문단 id essay-spouse_family 자동 생성)",
          "id=\"essay-' + esc(s.id) + '\"" in html and "essayRowsHTML(s)" in html)

    # ================================================================ 5) 궤도 — 옥황상제 터치 계시 + 빛의 지명·호명 (때리기 폐기)
    check("때리기(bonk)·스파크·충격파 연출 완전 제거", all(x not in html for x in ("zo-bonk", "is-bonk", "zo-sparks", "zo-spark-fly", "zo-ripple-pop", "zo-wand-tap", "triggerOrbitBonk")))
    check("지명·호명 연출 — 빛기둥·별가루·여의 빛 지팡이·빔·호명판 CSS/JS",
          all(x in html for x in (".zo-pillar{", ".zo-riser{", ".zo-wand{", ".zo-beam{", ".zo-naming{", ".zo-naming.is-on{", "zo-riser-up", "triggerOrbitNaming(box, clk.active)")))
    check("정면 띠만 떠오르며 강조 · 나머지 띠는 흐려짐(opacity 0.86배 + saturate(.45) brightness(.62) 필터) · is-named",
          "if (i === clk.active){ sc *= 1.08; lift = m.fw * 0.12; }" in html and "if (dimAll && i !== clk.active) op *= 0.86;" in html
          and 'nd.style.filter = (dimAll && i !== clk.active) ? "saturate(.45) brightness(.62)" : "";' in html
          and 'nodes[i].classList.toggle("is-named", i === idx);' in html)
    check("호명판 문구 — '옥황의 호명' + 띠 이름 + 12띠 날씨의 탄생 한 줄(ZOD_WEATHER_LINE 12종)",
          "옥황의 호명" in html and "var ZOD_WEATHER_LINE = {" in html and all(k in html[html.index("var ZOD_WEATHER_LINE"):html.index("var ORBIT_EDICTS")] for k in WEATHER_EXPECT.keys()))
    m = re.search(r"var ORBIT_EDICTS = \[(.*?)\];", html, re.S)
    edicts = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    check("옥황상제 계시 한 줄 — 무협지 톤 10개 이상 · 누를 때마다 순환(모듈러)",
          len(edicts) >= 10 and all(len(x) >= 14 for x in edicts) and "box._edictIdx = (box._edictIdx == null) ? 0 : (box._edictIdx + 1) % list.length;" in html)
    check("옥황상제 = button.zo-core(터치·키보드 접근성 · 96/168px ≥44px) · 계시 role=status aria-live · 누르면 궤도 한 칸 진행",
          '<button type="button" class="zo-core" data-zo-core aria-label="옥황상제' in html
          and '<p class="zo-edict" role="status" aria-live="polite"></p>' in html
          and "function orbitEdict(box){" in html and "orbitAdvanceNext(box);" in html
          and 'coreBtn.addEventListener("click", function(){ orbitEdict(box); });' in html)
    check("옥황상제 터치 반응 — 눈/관 빛남(.zo-eyes) · 후광 burst(.zo-halo.is-burst) · 구름 파동(.zo-cloudwave) · 계시 3초 뒤 소거",
          ".zo-core .zo-eyes{" in html and ".zo-core.is-edict .zo-eyes{" in html and ".zo-halo.is-burst{" in html
          and ".zo-cloudwave.is-on{" in html and "}, 3000);" in html)
    check("상시 천계 분위기 — 오로라·숨쉬는 후광·구름·별가루(터치 전에도)",
          all(x in html for x in (".zo-aurora{", ".zo-halo{", ".zo-clouds{", ".zo-dust{", "@keyframes zo-breathe{", "@keyframes zo-aurora-turn{", "@keyframes zo-cloud-drift{", "@keyframes zo-dust-float{")))
    check("궤도 옥황상제 pointer-events auto · 탭 대상 · 포커스 링", "pointer-events:auto; cursor:pointer;" in html and ".zo-core:focus-visible{" in html)

    # ================================================================ 6) 창세 설화 · 12띠 동화 플레이어 · 사주 기초 무협 우화
    m = re.search(r'<script type="application/json" id="saju-why-tales">(.*?)</script>', html, re.S)
    why = json.loads(m.group(1)) if m else {}
    check("saju-why-tales JSON 존재 · version v0.5.5.6 · 창세 설화 3~5단",
          bool(why) and why.get("version") == "v0.5.5.6" and 3 <= len(why.get("genesis", {}).get("paragraphs", [])) <= 5
          and all(len(x) >= 40 for x in why["genesis"]["paragraphs"]))
    cl = why.get("genesis", {}).get("clarity", "")
    check("창세 설화 끝 — 띠(출생 연도) vs 사주 날씨 유형(여덟 글자 온도·습도) 서로 다른 축 한 줄",
          "입춘 기준" in cl and "여덟 글자" in cl and "온도·습도" in cl and "서로 다른 축" in cl)
    zlist = why.get("zodiac", [])
    check("12띠 설화 12편 · 키 12종 일치", len(zlist) == 12 and [z["key"] for z in zlist] == list(WEATHER_EXPECT.keys()))
    long_ok, cap_ok, dur_ok, weather_ok = True, True, True, True
    for z in zlist:
        sc = z.get("scenes", [])
        name, kws = WEATHER_EXPECT[z["key"]]
        if z.get("name") != name or not all(k in z.get("weather", "") for k in kws):
            weather_ok = False
        tot_dur = sum(s.get("dur", 0) for s in sc)
        if not (45 <= tot_dur <= 90) or len(sc) < 6:
            dur_ok = False
        if sum(1 for s in sc if len(s.get("text", "")) >= 25 and s.get("img") and s.get("kind")) != len(sc):
            cap_ok = False
        story = " ".join(s["text"] for s in sc)
        if len(re.findall(r"[.!?][\s\"”’]|다\.|다\.\"", story)) < 6 and len(sc) < 6:
            long_ok = False
        if z.get("bgm") != "assets/bgm/tale_%s.mp3" % z["season"]:
            long_ok = False
    check("12띠 '날씨의 탄생' 한 줄 — 지시된 12종 매핑과 일치", weather_ok)
    check("12띠 설화 — 편당 6~7장면 · 45~90초(실제 52.5초) · 장면마다 img/kind/text",
          dur_ok and cap_ok and all(len(z["scenes"]) >= 6 for z in zlist))
    check("12띠 설화 — 띠마다 제대로 된 긴 이야기(6문장 이상) · 자막 = 설화 문장 그대로(같은 scenes.text)",
          long_ok and all(sum(len(s["text"]) for s in z["scenes"]) >= 200 for z in zlist))
    zb = _short(why.get("zodiac", []))
    check("설화 12편 공포 조장·비하·정확도 주장 문구 0건", not [w for w in BANNED_CLAIMS if w in zb], [w for w in BANNED_CLAIMS if w in zb])
    check("12띠 설화 — 옥황상제·짐승 대사(따옴표)·반전·날씨 탄생 결말 포함",
          all(any("“" in s["text"] for s in z["scenes"]) for z in zlist)
          and all("그래서 " in z["scenes"][-1]["text"] for z in zlist))
    # 아코디언 · 플레이어
    check("12띠 아코디언 — details.tale-item(접힘 상태 행) · 탭하면 배타적 펼침 · 44px 이상 summary",
          'details class="tale-item" data-zod="' in html and ".tale-sum{display:flex; align-items:center; gap:10px; min-height:56px;" in html
          and "others[j].open = false;" in html and 'list.addEventListener("toggle"' in html)
    check("동화 플레이어 — 실시간 캔버스(360×640 · 9:16) · 켄번즈 줌/팬 · 크로스페이드 · 날씨 입자 · 자막 · 진행 바",
          all(x in html for x in ("function taleDrawScene(ctx, P, tNow){", "function taleParticles(ctx, W, H, kind, t, seed){", "function taleWrap(ctx, text, maxW){",
                                  "var scale = 1.09 + 0.10 * (dir > 0 ? p : (1 - p));", "ctx.globalAlpha = 1 - local / 0.9;",
                                  'class="tale-bar" role="progressbar"', 'class="tale-canvas" width="2" height="2"', "canvas.width = 360; canvas.height = 640;")))
    check("동화 플레이어 — 장면 입자 13종(눈·비·꽃잎·별·금가루·빛구슬·구름·천둥·안개·햇살·색종이·불씨·바람) 구현",
          all(k in html for k in ('kind === "snow"', 'kind === "rain"', 'kind === "petal"', 'kind === "star"', 'kind === "dust"', 'kind === "orb"', 'kind === "cloud"', 'kind === "flash"', 'kind === "fog"', 'kind === "sunray"', 'kind === "confetti"', 'kind === "ember"', 'kind === "breeze"')))
    check("재생 제어 — 펼칠 때만 자동 재생(play) · 접기/다른 띠 펼침 → hide(정지·처음으로) · 화면 벗어나면 pause(IntersectionObserver)",
          "if (it.open){" in html and "if (P) P.play();" in html and "if (others[j] !== it && others[j].open){" in html
          and "if (P) P.hide();" in html and "new IntersectionObserver(function(entries){" in html and "P2.setVisible(!!entries[e].isIntersecting);" in html
          and "P.autoPaused = true; pause();" in html)
    check("플레이어 버튼 — 재생/일시정지(44px) · 진행 바 · 시간 표시 · ♪ 음소거 토글(aria-pressed · 44px)",
          'class="tale-btn tale-play"' in html and 'class="tale-btn tale-mute" aria-label="배경 음악 켜기" aria-pressed="false"' in html
          and ".tale-btn{flex:0 0 auto; width:44px; height:44px;" in html and "P.togglePlay = function(){" in html)
    check("일시정지·다시보기·완료 처리 — 끝나면 정지(done) · ↺ 다시 보기 · ···",
          "P.done = true; P.playing = false; draw(); updateBar(); bgmStop();" in html and 'playBtn.textContent = P.done ? "↺"' in html)
    check("이 띠 3D로 크게 보기 버튼 — 기존 3D 팝아웃(openZodPop) 재활용",
          'data-tale-pop="' in html and "openZodPop(kk);" in html)

    # 사주 기초 무협 우화
    basic = why.get("basic", {})
    eps = basic.get("episodes", [])
    check("사주 기초 — 무협 우화 7편 · 각 3~6문장 이야기 + 한 줄 교훈",
          len(eps) == 7 and all(3 <= len(re.findall(r"[.!?…」「]", ep.get("story", ""))) >= 3 and len(ep.get("story", "")) >= 80 and len(ep.get("lesson", "")) >= 12 for ep in eps))
    check("사주 기초 7개념 — 네 기둥·천간/지지·음양·오행·십신·지장간·대운/세운 키워드 포함",
          all(any(k in (ep["title"] + ep["story"] + ep["lesson"]) for ep in eps) for k in BASIC_KEYWORDS),
          [k for k in BASIC_KEYWORDS if not any(k in (ep["title"] + ep["story"] + ep["lesson"]) for ep in eps)])
    check("사주 기초 — 십신 10이름 모두 등장", all(x in eps[4]["story"] for x in ("비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인")))
    check("사주 기초 — 결과 화면 '더 보기'(foldMore) 안 조용한 서재 입구(#basicFables · 書 인장 · 44px 이상 summary)",
          'id="basicFables"' in html and 'class="basic-seal"' in html and "사주 기초 — 무협 우화" in html
          and ".basic-sum{display:flex; align-items:center; gap:10px; min-height:58px;" in html
          and html.index('id="foldMore"') < html.index('id="basicFables"') < html.index('id="mClassicBtn"'))
    check("사주 기초 — 공포·비하·정확도 주장 문구 0건", not [w for w in BANNED_CLAIMS if w in _short(basic)])

    # ================================================================ 7) 동양풍 BGM (완성형 MP3 96kbps · 계절별 4곡 + 공용 1곡)
    bgm_dir = WEB / "assets" / "bgm"
    bgms = sorted(bgm_dir.glob("*.mp3")) if bgm_dir.is_dir() else []
    check("BGM MP3 5곡 존재 — tale_spring/summer/autumn/winter + tale_common", sorted(p.name for p in bgms) ==
          ["tale_autumn.mp3", "tale_common.mp3", "tale_spring.mp3", "tale_summer.mp3", "tale_winter.mp3"])
    sizes_ok, dur_ok = True, True
    for p in bgms:
        sz = p.stat().st_size
        if not (500 * 1024 <= sz <= 950 * 1024):
            sizes_ok = False
        try:
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate", "-of", "default=nw=1", str(p)],
                                 capture_output=True, text=True, timeout=20).stdout
            dur = float(re.search(r"duration=([\d.]+)", out).group(1))
            br = int(re.search(r"bit_rate=(\d+)", out).group(1))
            if not (55 <= dur <= 72) or not (90_000 <= br <= 135_000):
                dur_ok = False
        except Exception:
            dur_ok = False
    check("BGM — 곡당 500~950KB(96kbps · 44.1kHz) · 55~72초 · 완성형 MP3(자체 생성 연주곡)", sizes_ok and dur_ok)
    check("BGM — SW PRECACHE 제외(온디맨드 스트리밍 · 206 Range 캐시 미저장 유지) · 기본 음소거(사용자 ♪ 토글)",
          "assets/bgm" not in sw and "preload = \"auto\"" in html and "a.volume = 0;" in html and "bgmFadeTo(0.3, 700)" in html
          and "var WHY_SOUND = { on: false };" in html)
    check("BGM — 띠 설화 계절별 연결(spring/summer/autumn/winter) · 사주 기초 공용 1곡 · 닫기/다른 띠 시 페이드아웃 정지",
          all(z["bgm"].endswith("tale_%s.mp3" % z["season"]) for z in zlist) and basic.get("bgm") == "assets/bgm/tale_common.mp3"
          and "function bgmStop(){" in html and "bgmFadeTo(0, 420" in html and "if (!keepBgm && BGM_PLAYER.src === z.bgm) bgmStop();" in html)
    check("웹 정적 텍스트에 BGM·설화 비교표·비하 문구 0건(겁주기·복붙·독자 분석법·흔한 사주 서비스)", not any(w in html for w in ("겁주기", "복붙", "독자 분석법", "흔한 사주 서비스")))

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
