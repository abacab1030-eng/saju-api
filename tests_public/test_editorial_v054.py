#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.5.5 매거진 본문 · 부적 카드 뒷면 · 캐릭터 대화(말투 통일) · 오늘의 한 장 검증.

실행: python3 -S tests_public/test_editorial_v054.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.view_builders import build_chart_payload  # noqa: E402
from saju_engine.editorial_v054 import (  # noqa: E402
    CHAT_CHIPS, MODULE_VERSION, _HALF_CHAT, _LOVE_CONFLICT_CHAT, _LOVE_NEED_CHAT,
)
from saju_engine.modern_deep import CARD_ORDER  # noqa: E402
from saju_engine.weather_text import FORBIDDEN_FINAL_WORDS, FORBIDDEN_HANJA_RANGES, FORBIDDEN_TERMS  # noqa: E402

CHARTS = [
    {"birth_date": "1985-03-15", "birth_time": "00:25", "gender": "F", "location": "Seoul"},
    {"birth_date": "1992-07-14", "birth_time": "14:20", "gender": "M", "location": "Seoul"},
    {"birth_date": "2001-08-08", "birth_time": "06:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1978-01-20", "birth_time": "22:40", "gender": "M", "location": "Seoul"},
    {"birth_date": "1965-05-05", "birth_time": "11:15", "gender": "F", "location": "Seoul"},
]

# v0.5.5 말투 검출용 — 12지 띠 전체 × 기후 별명 10종 전체 + 마지막 10년 구간 + 시간 모름
TONE_MATRIX = [
    {"birth_date": "1990-01-20", "birth_time": "00:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1990-02-10", "birth_time": "00:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1991-02-10", "birth_time": "00:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1992-03-15", "birth_time": "11:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1993-03-15", "birth_time": "00:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1994-02-10", "birth_time": "00:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1995-03-15", "birth_time": "06:00", "gender": "M", "location": "Seoul"},
    {"birth_date": "1996-05-05", "birth_time": "22:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1997-02-10", "birth_time": "11:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1999-05-05", "birth_time": "06:00", "gender": "M", "location": "Seoul"},
    {"birth_date": "1998-02-10", "birth_time": "00:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "2000-02-10", "birth_time": "00:30", "gender": "M", "location": "Seoul"},
    {"birth_date": "1920-06-15", "birth_time": "09:00", "gender": "M", "location": "Seoul"},
    {"birth_date": "1938-11-20", "birth_time": "03:10", "gender": "F", "location": "Seoul"},
    {"birth_date": "1993-09-09", "birth_time": "unknown", "gender": "M", "location": "Seoul"},
    {"birth_date": "1990-01-05", "birth_time": "14:00", "gender": "M", "location": "Seoul"},
    {"birth_date": "1990-01-15", "birth_time": "20:00", "gender": "M", "location": "Seoul"},
]


def _has_hanja(s):
    return [c for c in s if any(a <= ord(c) <= b for a, b in FORBIDDEN_HANJA_RANGES)]


def _sentences(p):
    return [x for x in re.split(r"(?<=[.!?])\s+", p.strip()) if x]


def _tone_clauses(sentence):
    """문장을 줄표(—/–) 기준 절로 나눈다 — 절 끝맺음도 따로 검사한다."""
    return [c.strip() for c in re.split(r"\s*[—–]\s*", str(sentence)) if c.strip()]


def _polite_clause(clause):
    """친근한 존댓말 종결(~해요/~예요/~하세요) — 문장 끝이 '요'/'죠'인지."""
    c = clause.strip().rstrip(".!?…").strip().rstrip("'\"’”»)]}").strip()
    return c.endswith("요") or c.endswith("죠")


def _mixed_tone(texts):
    """반말·존댓말 혼용(또는 반말) 문장을 찾아낸다. 친근한 존댓말이 아니면 위반."""
    bad = []
    for t in texts:
        for sent in re.split(r"(?<=[.!?])\s+", str(t).strip()):
            if not sent.strip():
                continue
            if any(not _polite_clause(cl) for cl in _tone_clauses(sent)):
                bad.append(sent)
    return bad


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
    deeps = [p["modern_deep"] for p in payloads]
    d0 = deeps[0]

    check("모듈 버전 v0.5.5.1", MODULE_VERSION == "v0.5.5.1" and all(d["module_version"] == "v0.5.5.1" for d in deeps))

    # 1) 매거진 본문 — 8주제 · 2~3문단 · 문단당 2~3문장
    for p, d in zip(payloads, deeps):
        for cid in CARD_ORDER:
            ed = d["cards"][cid].get("editorial") or {}
            paras = ed.get("paragraphs") or []
            sents = [_sentences(x) for x in paras]
            ok = (isinstance(ed.get("headline"), str) and len(ed["headline"]) >= 10
                  and 2 <= len(paras) <= 3
                  and all(isinstance(x, str) and 55 <= len(x) <= 220 for x in paras)
                  and all(2 <= len(s) <= 3 for s in sents))
            check(f"{p['view']['pillars']}: {cid} 매거진 2~3문단·문단당 2~3문장", ok,
                  [(len(x), [len(s) for s in _sentences(x)]) for x in paras])
        paras_all = " ".join(" ".join(d["cards"][c]["editorial"]["paragraphs"]) for c in CARD_ORDER)
        check(f"{p['view']['pillars']}: 본문 전체 분량 풍부(2,400자+)", len(paras_all) >= 2400, len(paras_all))
        old_meta = [w for w in ("번뜩임은", "숨 고를 그늘이", "판을 물들이는", "다독이는 파도", "순식간에 달아오르는 기운") if w in paras_all]
        check(f"{p['view']['pillars']}: 추상·시적 날씨 비유 0건", not old_meta, old_meta)

    # 2) 부적 카드 데이터
    for p, d in zip(payloads, deeps):
        t = d.get("talisman") or {}
        idc = d["cards"]["identity"]
        ok = (t.get("name") == idc["nickname"] and t.get("zodiac", {}).get("img") == idc["zodiac"]["img"]
              and t.get("year_label") == idc["zodiac"]["year_label"]
              and isinstance(t.get("one_line"), str) and len(t["one_line"]) >= 10
              and len(t.get("strengths", [])) == 2 and t.get("caution")
              and isinstance(t.get("symbol_line"), str) and "·" in t["symbol_line"]
              and re.match(r"^\d{2}$", str(t.get("anchor", ""))) and " · " in t.get("elements_line", ""))
        check(f"{p['view']['pillars']}: 부적 카드 앞·뒷면 데이터(띠·연도·무기·기운 수·번호)", ok, t)

    # 3) 캐릭터 대화 — 칩 8개 · 8답변 · 문단 2개
    check("대화 칩 8종·질문 라벨", len(CHAT_CHIPS) == 8 and len(set(c[0] for c in CHAT_CHIPS)) == 8)
    for p, d in zip(payloads, deeps):
        ch = d.get("chat") or {}
        labels = [c["label"] for c in ch.get("chips", [])]
        ans = ch.get("answers", {})
        ok = (len(labels) == 8 and "?" in labels[0] and "곧 오픈" in ch.get("free_note", "")
              and ch.get("character", {}).get("name", "").endswith("수호신")
              and ch.get("character", {}).get("img", "").startswith("assets/zodiac/")
              and len(ch.get("greeting", "")) >= 20 and len(ans) == 8)
        check(f"{p['view']['pillars']}: 대화 캐릭터·인사·칩 8·답변 8", ok, (len(labels), len(ans)))
        ans_ok = all(isinstance(v.get("lead"), str) and len(v["lead"]) >= 8 and len(v.get("paragraphs", [])) == 2
                     and all(40 <= len(x) <= 220 for x in v["paragraphs"]) for v in ans.values())
        check(f"{p['view']['pillars']}: 8답변 모두 lead + 2문단 · 길이 규칙", ans_ok,
              {k: [len(x) for x in v.get("paragraphs", [])] for k, v in ans.items()})

    # 3-1) v0.5.5 — 캐릭터 대화 말투 100% 통일 (반말·존댓말 혼용 자동 검출)
    tone_deeps = []
    z_keys, a_ids = set(), set()
    for c in TONE_MATRIX:
        tp = build_chart_payload(dict(c))
        td = tp["modern_deep"]
        tone_deeps.append(td)
        z_keys.add(td["cards"]["identity"]["zodiac"]["key"])
        a_ids.add(tp["modern"]["climate"]["climate_alias_id"])
    check("말투 표본: 12지 띠 전체 × 기후 별명 10종 전체 커버", len(z_keys) == 12 and len(a_ids) == 10, (len(z_keys), len(a_ids)))
    for c, td in zip(TONE_MATRIX, tone_deeps):
        ch = td["chat"]
        ans = ch["answers"]
        texts = [ch["greeting"], ch["free_note"]] + [q["label"] for q in ch["chips"]]
        for k in ("money", "love", "job", "caution", "decade", "strength", "people", "health"):
            texts += [ans[k]["lead"]] + list(ans[k]["paragraphs"])
        bad = _mixed_tone(texts)
        check(f"{c['birth_date']} {c['birth_time']} {td['cards']['identity']['zodiac']['name']}: 대화 8답변+인사·칩 말투 100% 존댓말(반말 혼용 0건)", not bad, bad[:3])
        per_chip = {k: _mixed_tone([ans[k]["lead"]] + list(ans[k]["paragraphs"])) for k in ans}
        check(f"{c['birth_date']} {c['birth_time']}: 8개 질문 칩 답변별 반말 0건", not any(per_chip.values()),
              {k: v[:1] for k, v in per_chip.items() if v})
    tables = list(_LOVE_NEED_CHAT.values()) + list(_LOVE_CONFLICT_CHAT.values()) + list(_HALF_CHAT.values())
    check("대화 전용 문구 표(_LOVE_NEED_CHAT·_LOVE_CONFLICT_CHAT·_HALF_CHAT) 전부 존댓말", not _mixed_tone(tables), _mixed_tone(tables)[:3])
    bad5 = []
    for d in deeps:
        ch = d["chat"]
        for k, v in ch["answers"].items():
            bad5 += _mixed_tone([v["lead"]] + list(v["paragraphs"]))
    check("기본 5명식 대화 40답변 반말·존댓말 혼용 0건", not bad5, bad5[:3])

    # 4) 오늘의 한 장 — 7장 덱
    for p, d in zip(payloads, deeps):
        dc = d.get("daily_cards") or []
        check(f"{p['view']['pillars']}: 오늘의 한 장 7장(월~일)", [x.get("day") for x in dc] == list(range(7))
              and all(len(x.get("title", "")) >= 3 and len(x.get("text", "")) >= 20 for x in dc), len(dc))

    # 5) 금지어·한자·단정·None + 문장 길이
    for p, d in zip(payloads, deeps):
        blob = json.dumps(d, ensure_ascii=False)
        check(f"{p['view']['pillars']}: 전체 한자 0건", not _has_hanja(blob), _has_hanja(blob)[:5])
        bad = [w for w in FORBIDDEN_TERMS if w in blob] + [w for w in FORBIDDEN_FINAL_WORDS if w in blob]
        check(f"{p['view']['pillars']}: 전체 명리 용어·단정 표현 0건", not bad, bad[:5])
        check(f"{p['view']['pillars']}: None/undefined 0건", "None" not in blob and "undefined" not in blob)
        longest = 0
        def _walk(o):
            nonlocal longest
            if isinstance(o, dict):
                for v in o.values(): _walk(v)
            elif isinstance(o, list):
                for v in o: _walk(v)
            elif isinstance(o, str):
                longest = max(longest, len(o))
        _walk(d)
        check(f"{p['view']['pillars']}: 모든 문장 220자 이내", longest <= 220, longest)

    # 6) 명식별 상이 — 본문·대화·한 장 모두 5/5
    for cid in CARD_ORDER:
        texts = [json.dumps(d["cards"][cid]["editorial"], sort_keys=True, ensure_ascii=False) for d in deeps]
        check(f"5명식 서로 다른 본문: {cid}", len(set(texts)) == 5, len(set(texts)))
    for k in ("money", "love", "job", "caution", "decade", "strength", "people", "health"):
        texts = [json.dumps(d["chat"]["answers"][k], sort_keys=True, ensure_ascii=False) for d in deeps]
        check(f"5명식 서로 다른 대화 답변: {k}", len(set(texts)) == 5, len(set(texts)))
    texts = [json.dumps(d["daily_cards"], sort_keys=True, ensure_ascii=False) for d in deeps]
    check("5명식 서로 다른 오늘의 한 장", len(set(texts)) == 5, len(set(texts)))

    # 7) 결정론 · 시간 모름(3주) 안전
    again = build_chart_payload(dict(CHARTS[1]))["modern_deep"]
    check("같은 입력 → 같은 본문·대화(결정론)", json.dumps(again, sort_keys=True, ensure_ascii=False) == json.dumps(deeps[1], sort_keys=True, ensure_ascii=False))
    p3 = build_chart_payload({"birth_date": "1993-09-09", "birth_time": "unknown", "gender": "M", "location": "Seoul"})
    d3 = p3["modern_deep"]
    check("시간 모름(3주): 본문 8·대화 8·한 장 7 정상", len(d3["cards"]) == 8 and len(d3["chat"]["answers"]) == 8 and len(d3["daily_cards"]) == 7)

    print("\n%d/%d passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
