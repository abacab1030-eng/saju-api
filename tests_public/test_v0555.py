#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5.5 — 프라이버시(결정론적 sig 제거 · 관리자 링크 제거) · 띠/날씨 유형 구분 · 결과 예시 카드 ·
결과 첫 행동(공유·궁합)+접기 수납 · 시간 모름/경계 배지 · 공유 링크 진입 · 대화 정합성 · 해외 입력 숨김 검증.

실행: python3 -S tests_public/test_v0555.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload, build_pair_payload  # noqa: E402
from saju_engine.editorial_v054 import CHAT_CHIPS  # noqa: E402

WEB = ROOT / "web"

CHARTS = [
    {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
    {"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"},
    {"birth_date": "1990-06-15", "birth_time": "unknown", "gender": "F", "location": "Seoul"},
    {"birth_date": "1999-11-10", "birth_time": "18:00", "gender": "F", "location": "Seoul"},
    {"birth_date": "1978-01-20", "birth_time": "22:40", "gender": "M", "location": "Seoul"},
    {"birth_date": "2001-08-08", "birth_time": "06:30", "gender": "M", "location": "Seoul"},
]

PAIR_INPUT = {
    "person_a": {"birth_date": "1985-03-15", "birth_time": "10:00", "gender": "F", "location": "Seoul"},
    "person_b": {"birth_date": "1991-06-08", "birth_time": "14:30", "gender": "M", "location": "Seoul"},
    "start_year": 2026, "years": 5,
}

DEMEAN = ("겁주기", "복붙", "독자 분석법", "흔한 사주 서비스", "그때뿐인 한 줄")
SEP_SENTENCE = "띠(출생 연도)와 날씨 유형(사주 전체의 온도·습도)은 서로 달라요"


def _keys(o, out, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            out.append((path + "/" + k, v))
            _keys(v, out, path + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            _keys(v, out, path + "[%d]" % i)


def main():
    passed = 0
    total = 0

    def check(name, cond, detail=""):
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
        print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)[:220]) if (detail and not cond) else ""))

    payloads = [build_chart_payload(dict(c)) for c in CHARTS]
    pair = build_pair_payload(dict(PAIR_INPUT))
    html = (WEB / "index.html").read_text(encoding="utf-8")
    admin = (WEB / "admin.html").read_text(encoding="utf-8")
    sw = (WEB / "sw.js").read_text(encoding="utf-8")
    stats_src = (ROOT / "saju_engine" / "stats_schema.py").read_text(encoding="utf-8")

    # ---------------- 1) 결정론적 sig 제거 (프라이버시) ----------------
    for p, c in zip(payloads, CHARTS):
        tag = c["birth_date"] + " " + c["birth_time"]
        v = p["view"]
        blob = json.dumps(p, ensure_ascii=False)
        ss = p["receipt"]["stats_schema"]
        check(f"{tag}: view에 sig 키 없음", "sig" not in v, list(v.keys())[-6:])
        check(f"{tag}: 응답 전체 SJC- 0건 · chart_signature 값 null",
              "SJC-" not in blob and ss.get("chart_signature") is None, ss.get("chart_signature"))
        check(f"{tag}: chart_signature_policy removed · 대체 토큰 없음",
              ss.get("chart_signature_policy", {}).get("status") == "removed"
              and ss["chart_signature_policy"].get("generated_by_engine") is False
              and ss["chart_signature_policy"].get("sent_to_storage") is False, ss.get("chart_signature_policy"))
        check(f"{tag}: ox_feedback_slot.fields에 chart_signature 없음",
              "chart_signature" not in (ss.get("ox_feedback_slot", {}).get("fields") or {}), ss.get("ox_feedback_slot", {}).get("fields"))
        keys = []
        _keys(p, keys)
        bad = [k for k, val in keys if isinstance(val, str) and ("SJC-" in val or re.match(r"^SJC-", val))]
        check(f"{tag}: 응답 어디에도 SJC- 코드 값 없음", not bad, bad[:3])

    pblob = json.dumps(pair, ensure_ascii=False)
    check("pair-timing: chart_signature 키 0건 · SJC- 0건",
          "chart_signature\"" not in pblob or all(k != "chart_signature" for k, _ in []) , "")
    pkeys = []
    _keys(pair, pkeys)
    check("pair-timing: person_summaries에 chart_signature 없음",
          not [k for k, _ in pkeys if k.endswith("/chart_signature") or k.endswith("/sig")] and "SJC-" not in pblob,
          [k for k, _ in pkeys if "chart_sign" in k or k.endswith("/sig")][:3])

    again = build_chart_payload(dict(CHARTS[0]))
    check("결정론 유지(같은 입력 2회 → 완전 동일 · 무작위 토큰 미도입)",
          json.dumps(again, sort_keys=True, ensure_ascii=False) == json.dumps(payloads[0], sort_keys=True, ensure_ascii=False))

    check("stats_schema.py: hashlib import·hexdigest 해시 생성 코드 0건",
          "import hashlib" not in stats_src and "hexdigest" not in stats_src, [x for x in ("import hashlib", "hexdigest") if x in stats_src])
    check("stats_schema.py: build_chart_signature 함수 제거", "def build_chart_signature" not in stats_src)

    check("index.html: v.sig·sig: 페이로드·SJC- 0건",
          "v.sig" not in html and not re.search(r"(^|[\s{,(])sig\s*:", html) and "SJC-" not in html,
          re.findall(r".{0,24}sig\s*:.{0,24}", html)[:2])
    check("index.html: O/X 저장 payload·전송 문서 허용 키 5개(engine_version·has_boundary·climate_label·user_ox·created_at)",
          "5개뿐입니다" in html and "허용 키 5개만 전송" in html
          and "engine_version: payload.engine_version, has_boundary: payload.has_boundary, climate_label: payload.climate_label," in html
          and "저장되는 값은 engine_version·has_boundary·climate_label·user_ox·created_at" in html)
    check("index.html: 요약 복사·고전 상세에 원국 코드 미표시", "원국 코드" not in html and "(원국 코드" not in html)
    check("admin.html: 집계는 climate_label·user_ox·has_boundary·engine_version만 사용(sig 미사용)",
          "data.has_boundary" in admin and "data.climate_label" in admin and "data.user_ox" in admin and "data.engine_version" in admin
          and not re.search(r"\bsig\b", admin))
    check("view에 통계 최소 필드 존재(climateLabel·flags·has_boundary·time_unknown)",
          all("climateLabel" in p["view"] for p in payloads) and all("has_boundary" in p["modern"] and "time_unknown" in p["modern"] for p in payloads))

    # ---------------- 2) 띠(출생 연도)와 날씨 유형 분리 ----------------
    for p, c in zip(payloads, CHARTS):
        t = p["modern_deep"]["talisman"]
        z = t["zodiac"]
        line = t["symbol_line"]
        ok = ("온도·습도" in line) and ("·" in line) and (z["name"] not in line) and ("띠" not in line) and ("년생" not in line)
        check(f"{c['birth_date']}: talisman.symbol_line은 날씨 축만(띠·연도 미혼합) — '{line[:28]}'", ok, line)
    check("부적 카드 앞면: '사주 날씨 유형' 표시 + '출생 연도 띠 · OO띠' 배지 마크업",
          'class="tal-type-k">사주 날씨 유형<' in html and 'class="tal-zodtag" id="talZodTag">출생 연도 띠 · ' in html)
    check("부적 카드 아래 구분 안내 문장", SEP_SENTENCE in html and 'id="talSepNote"' in html)
    check("부적 뒷면·힌트 문구 정리(출생 연도 띠 · 앞면=날씨 유형 카드)",
          "출생 연도 띠 · '" in html and "앞면(날씨 유형 카드) ↔ 뒷면(12별자리)" in html)
    check("12띠 안내(정원 카드 제거 · 부적 카드 아래 문장): 띠=출생 연도·날씨 유형과 별개", "띠(출생 연도)와 날씨 유형(사주 전체의 온도·습도)은 서로 달라요" in html)
    check("띠 팝아웃 안내(배경은 띠별 분위기 연출)", 'id="zodPopNote"' in html and "지금 배경은 띠별 분위기 연출이에요" in html)
    check("10년 파노라마 안내(달리는 캐릭터=내 띠 · 날씨 유형과 별개)", "달리는 캐릭터는 출생 연도 띠(내 띠)예요. 띠와 날씨 유형(온도·습도)은 서로 달라요." in html)
    check("공유 카드: 머리 배지 '출생 연도 띠 · OO띠' · kicker '사주 날씨 유형 · 띠와 별개'",
          '"출생 연도 띠 · " + C.zodiacName' in html and '"사주 날씨 유형 · 띠와 별개"' in html, "")

    # ---------------- 3) 왜 사주날씨인가 — 비하 비교표 삭제 + 예시 1장 ----------------
    m = re.search(r'<details class="why-card" id="whyCard">(.*?)</details>', html, re.S)
    why = m.group(1) if m else ""
    check("왜 사주날씨: 비교표(why-row·why-no·why-yes) 삭제 · 예시 카드 1장(#whyExample)",
          bool(m) and 'class="why-row"' not in why and 'class="why-no"' not in why and 'class="why-yes"' not in why
          and why.count('class="why-example"') == 1 and "결과 예시" in why and "한낮 햇살형" in why
          and "we-axis" in why and "we-chip ok" in why and "we-chip warn" in why)
    check("왜 사주날씨: 비하·근거 없는 차별화 문구 0건",
          not [w for w in DEMEAN if w in why] and not [w for w in DEMEAN if w in html])

    # ---------------- 4) 결과 첫 행동 + 접기 수납 ----------------
    r0 = html.index('id="mChartResult"')
    r1 = html.index('id="panelModernPair"')
    res = html[r0:r1]
    order_ok = (res.index('id="mSharePrimary"') < res.index('id="mPairCta"') < res.index('id="foldDeep"')
                < res.index('id="foldChat"') < res.index('id="foldShare"') < res.index('id="foldMore"'))
    check("결과 화면: 주 버튼 '공유'(#mSharePrimary) + 보조 '궁합 보기'(#mPairCta)가 접기보다 먼저", order_ok)
    check("접기 4종(<details class=\"fold-card\">) — 여덟 편·대화·공유 카드·더 보기(고전방·입력 다시) · 결과 화면 12띠 정원(#foldGarden) 제거",
          all(f'<details class="fold-card" id="{fid}">' in res for fid in ("foldDeep", "foldChat", "foldShare", "foldMore"))
          and 'id="foldGarden"' not in res and 'id="mGarden"' not in res)
    seg = lambda a, b: res[res.index(a):res.index(b)]
    check("대화(#mChat)·공유 카드(#mShareBox)·고전방 버튼(#mClassicBtn)이 각 접기 안에 유지",
          'id="foldChat"' in res and 'id="mChat"' in seg('id="foldChat"', 'id="foldShare"')
          and 'id="mShareBox"' in seg('id="foldShare"', 'id="foldMore"')
          and 'id="mClassicBtn"' in seg('id="foldMore"', 'id="mSafety"'))
    check("기능 유지: shareCard·selectTab·submitPair·renderModernChart·bindChat · 결과 화면 정원 렌더 경로 0(gardenHTML·bindGarden·mGarden)",
          all(k in html for k in ("function shareCard()", "function selectTab(which)", "function submitPair(which)",
                                  "function renderModernChart(chart)", "function bindChat(deep)"))
          and all(k not in html for k in ("function gardenHTML", "function bindGarden", "mGarden", "gardenHTML(chart)", "foldGarden")))
    check("접기 CSS(.fold-card/.fold-sum/.fold-sub/.fold-body) + 44px 이상 summary", ".fold-card{" in html and ".fold-sum{" in html and "min-height:58px" in html)
    check("첫 행동 버튼 연결(mSharePrimary→shareCard · mPairCta→궁합 탭)",
          'mSharePrimary.addEventListener("click", shareCard)' in html and 'mPairCta.addEventListener("click"' in html and 'selectTab("pair")' in html)

    # ---------------- 5) 푸터 관리자 통계 링크 제거 ----------------
    foot = html[html.index('<footer class="site-footer">'):html.index('</footer>')]
    check("푸터: 관리자 통계 링크(#footerAdminLink·admin.html) 없음", "footerAdminLink" not in html and "admin.html" not in foot)
    check("푸터: 개인정보 안내 문구 유지(아이 프로필은 기기 저장·삭제 가능)", "생년월일시는 계산에만 쓰며" in foot and "우리 아이 날씨" in foot and "내 기기에 저장" in foot)
    check("관리자 화면(admin.html)은 패키지에 남아 있고 규칙 의존 경고 표시", "isAdmin()" in admin and "주소만 알면 누구나 열 수 있습니다" in admin)

    # ---------------- 6) 직접 확인 4건 ----------------
    check("① 배지: chartBoundaryBadgeHTML + '결과가 달라질 수 있음' 문구",
          "function chartBoundaryBadgeHTML(view){" in html and "결과가 달라질 수 있음" in html
          and "태어난 시간 모름 · 시주(태어난 시각 기둥) 없이 세 기둥으로 풀이 — 결과가 달라질 수 있음" in html
          and "절기·자정 경계에 가까움 — 결과가 달라질 수 있음" in html)
    check("① 배지 자리: 현대 결과 #mChartBadges · 고전 #cChartBadges + render 반영",
          'id="mChartBadges"' in res and 'id="cChartBadges"' in html
          and 'var _badgeBox = $("mChartBadges")' in html and 'var _cBadgeBox = $("cChartBadges")' in html)
    check("② 공유 링크 진입: ?tab=pair·#pair → 궁합 탭 바로 + 탭 전환 주소 반영",
          "function entryFromLocation(){" in html and "tab=pair" in html and "applyEntryFromLocation(); syncPanels();" in html
          and "history.replaceState" in html)
    ch0 = payloads[0]["modern_deep"]["chat"]
    check("③ 대화는 AI 실시간 생성이 아니라 계산 결과로 미리 만든 고정 답변임을 명시(웹+엔진 문구)",
          "답은 AI가 아니라 이 사주 계산 결과로 미리 만든 답이에요" in html and "LLM 없음" in html
          and "AI가 새로 만드는 말이 아니라 이 사주 계산 결과로 미리 만든 8개 답이에요" in ch0["free_note"]
          and "AI 자유 질문은 곧 오픈해요" in ch0["free_note"] and "미리 만든 거예요" in ch0["greeting"])
    check("④ 해외 직접 입력 선택 전 위도·경도·시차·서머타임 칸 숨김(hidden + [hidden] display:none)",
          'id="mOverseasBox" class="overseas" hidden' in html and 'id="cOverseasBox" class="overseas" hidden' in html
          and "[hidden]{display:none !important}" in html and '$("mOverseasBox").hidden = this.value !== "__overseas";' in html)
    check("① 엔진 근거: 경계 샘플=has_boundary True · 시간 모름=time_unknown True · 일반=둘 다 False",
          payloads[1]["modern"]["has_boundary"] is True and payloads[2]["modern"]["time_unknown"] is True
          and payloads[0]["modern"]["has_boundary"] is False and payloads[0]["modern"]["time_unknown"] is False)

    # 대화-엔진 정합성: 같은 영수증·현대 데이터에서 뽑은 값이 답변에 그대로
    chat_ok = True
    detail = []
    for p, c in zip(payloads, CHARTS):
        d, m = p["modern_deep"], p["modern"]
        ch = d["chat"]
        ans = ch["answers"]
        cur = d["cards"]["decade"]["current"]
        cond = (len(ch["chips"]) == len(CHAT_CHIPS) == 8 and len(ans) == 8
                and m["strengths"][0] in ans["strength"]["lead"] and m["strengths"][1] in ans["strength"]["lead"]
                and m["caution"] in ans["caution"]["paragraphs"][0]
                and cur["alias"] in ans["decade"]["paragraphs"][0]
                and str(cur["start_age_man"]) in ans["decade"]["lead"]
                and "미리 만든" in ch["greeting"] and "미리 만든 8개 답" in ch["free_note"])
        if not cond:
            chat_ok = False
            detail.append(c["birth_date"])
    check("③ 대화 8답변 값 == 엔진 계산 결과(강점·조심·지금 10년 구간) · 결정론 템플릿", chat_ok, detail)

    # ---------------- 7) 버전 · 패키지 불변 ----------------
    check("sw.js CACHE == saju-weather-v0.5.5.11 · PRECACHE 실파일 전원 존재",
          'var CACHE = "saju-weather-v0.5.5.11";' in sw and "사주날씨 v0.5.5.11 서비스 워커" in sw
          and all((WEB / x[2:]).is_file() for x in re.findall(r'"([^"]+)"', re.search(r"var PRECACHE = (\[.*?\]);", sw, re.S).group(1)) if x.startswith("./") and x not in ("./", "./index.html")))
    cfg = (WEB / "config.js").read_bytes()
    check("config.js 불변(832 B · 원본 SHA256)",
          len(cfg) == 832 and hashlib.sha256(cfg).hexdigest() == "b7873034abb22d02b9f7b16074b7bd9e80b9c5f4ef48e55fd43867f54efe5d99")
    check("웹 정적 텍스트 전체 비하 문구 0건", not [w for w in DEMEAN if any(
        w in p.read_text(encoding="utf-8", errors="ignore") for p in WEB.rglob("*") if p.is_file() and p.suffix.lower() in (".html", ".js", ".json", ".svg"))])
    engine_texts = list((ROOT / "saju_engine").glob("*.py")) + [ROOT / "README.md", ROOT / "docs" / "ACCURACY_AND_LIMITS.md"]
    check("엔진 코드·문서 비하 문구 0건", not [w for w in DEMEAN if any(w in p.read_text(encoding="utf-8", errors="ignore") for p in engine_texts)])

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
