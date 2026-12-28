# -*- coding: utf-8 -*-
"""사주날씨 v0.5.3 — 고전 풀이방 정통 전문 해설(원국 전체 완전체).

조후용신 · 지장간·사령 · 억부 · 격국 · 십성·통근·순환 · 대운 · 2027 정미년 절기 월운 · 세운을
엔진 영수증의 실제 계산값만으로 정통 용어와 함께 기술한다(고정 코드 · LLM 없음).
"""
from datetime import date

from . import calendar_kr as ck
from .climate_alias import classify
from .constants import BRANCH_ELEMENT, HIDDEN_STEMS, LAYER_SCALE, STEM_ELEMENT, ten_god
from .cumulative import climate_contribution
from .daeun import daeun_at
from .johu import hum_label, temp_label, temp_ko, hum_ko, state_label_ko
from .johu_chain import direction_score
from .pair_timing import temp_shift_for_year
from .spouse_family_axis import MODULE_VERSION as SPOUSE_FAMILY_VERSION, build_spouse_family_axis

MODULE_VERSION = "v0.5.3"
TARGET_YEAR = 2027
SEUN_YEARS = (2026, 2027, 2028)

_POS_KO = {"year": "연", "month": "월", "day": "일", "hour": "시"}
_POS_GAN_KO = {"year": "연간", "month": "월간", "day": "일간", "hour": "시주 천간"}
_POS_ZHI_KO = {"year": "연지", "month": "월지", "day": "일지", "hour": "시지"}
_GROUP_ORDER = ("관성", "재성", "식상", "비겁", "인성")
_SEASON_KO = {"春": "봄", "夏": "여름", "秋": "가을", "冬": "겨울"}
_WOLUN_HEAD = {"甲": "甲己之年 丙寅頭", "己": "甲己之年 丙寅頭", "乙": "乙庚之歲 戊寅頭", "庚": "乙庚之歲 戊寅頭",
               "丙": "丙辛之歲 庚寅頭", "辛": "丙辛之歲 庚寅頭", "丁": "丁壬之年 壬寅頭", "壬": "丁壬之年 壬寅頭",
               "戊": "戊癸之年 甲寅頭", "癸": "戊癸之年 甲寅頭"}
_HANJA_READ = {
    "甲": "갑", "乙": "을", "丙": "병", "丁": "정", "戊": "무", "己": "기", "庚": "경", "辛": "신", "壬": "임", "癸": "계",
    "子": "자", "丑": "축", "寅": "인", "卯": "묘", "辰": "진", "巳": "사", "午": "오", "未": "미", "申": "신", "酉": "유", "戌": "술", "亥": "해",
    "木": "목", "火": "화", "土": "토", "金": "금", "水": "수",
}


def _has_batchim(word):
    w = str(word or "")
    if not w:
        return False
    ch = w[-1]
    if ch in _HANJA_READ:
        ch = _HANJA_READ[ch]
    if "가" <= ch <= "힣":
        return (ord(ch) - 0xAC00) % 28 != 0
    return False


def _eun(word):
    return "은" if _has_batchim(word) else "는"


def _eul(word):
    return "을" if _has_batchim(word) else "를"


def _i_ga(word):
    return "이" if _has_batchim(word) else "가"


def _gwa(word):
    return "과" if _has_batchim(word) else "와"


def _ro(word):
    return "으로" if _has_batchim(word) else "로"


def _f(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _sg(v):
    return "%+.2f" % _f(v)


def _r2(v):
    return round(_f(v) + 1e-12, 2)


def _dt(dt):
    if dt is None:
        return "—"
    if isinstance(dt, str):
        return dt[:16] if len(dt) >= 16 else dt
    return dt.strftime("%Y-%m-%d %H:%M")


def _wolun_direction(receipt, contrib):
    """월운 하나의 조후 방향(해소 + / 심화 −) — 원국 기준선 대비."""
    try:
        return direction_score(receipt["johu"]["natal_climate"], contrib)
    except Exception:  # noqa: BLE001
        return {"direction": "중립", "label": "중립", "benefit": 0.0}


def _md(dtstr):
    """'YYYY-MM-DD HH:MM' → 'M월 D일'."""
    try:
        return "%d월 %d일" % (int(dtstr[5:7]), int(dtstr[8:10]))
    except Exception:  # noqa: BLE001
        return str(dtstr)


def _pos_list(positions):
    out = []
    for p in positions or []:
        if isinstance(p, str) and ":" in p:
            a, b = p.split(":", 1)
            out.append("%s %s" % (_POS_ZHI_KO.get(a, a), b))
        elif p in _POS_GAN_KO:
            out.append(_POS_GAN_KO[p])
        else:
            out.append(str(p))
    return out


def _johu_section(receipt):
    jl = receipt["johu"]["lookup"]
    nc = receipt["johu"]["natal_climate"]
    pil = receipt["pillars"]
    day = pil["day"]
    month = pil["month"]
    dm_label = pil["day_master"]["label"]
    facts = [
        {"k": "일간 · 월지", "v": "%s · %s월(%s)" % (dm_label, month["branch"], month.get("branch_climate_tag") or month["branch"])},
        {"k": "조후 칸", "v": "%s (궁통보감 120조후)" % jl.get("cell_key")},
        {"k": "용신", "v": jl.get("need_raw") or "—"},
        {"k": "보조 · 제어", "v": jl.get("support_raw") or "—"},
        {"k": "원국 조후", "v": "온도 %s %s · 습도 %s %s%s" % (temp_ko(nc["temp_label"]), _sg(nc["temp_score"]), hum_ko(nc["hum_label"]), _sg(nc["hum_score"]), " · 아주 치우친 온도·습도(극단 한난조습)" if nc.get("extreme") else "")},
    ]
    paras = []
    paras.append(
        "일간 %s인 사람이 월지 %s(%s)에 태어났다. 궁통보감 120조후 표의 「%s」 칸에서 용신은 「%s」이고, 보조·제어는 「%s」이다. (%s)"
        % (dm_label, month["branch"], month.get("branch_climate_tag") or "—", jl.get("cell_key"), jl.get("need_raw"), jl.get("support_raw"), jl.get("basis") or ""))
    pres = jl.get("presence") or {}
    pbits = []
    for letter in jl.get("need_letters") or []:
        p = pres.get(letter) or {}
        vis = _pos_list(p.get("visible_positions"))
        hid = _pos_list(p.get("hidden_positions"))
        if vis and hid:
            pbits.append("%s%s %s에 투출하고 %s에도 숨어 있어 겉과 속 모두에서 쓰임이 살아 있다" % (letter, _eun(letter), "·".join(vis), "·".join(hid)))
        elif vis:
            pbits.append("%s%s %s에 투출해 겉으로 드러나 있다" % (letter, _eun(letter), "·".join(vis)))
        elif hid:
            pbits.append("%s%s 겉 천간에는 없고 %s에만 숨어 있어, 운에서 드러날 때 힘을 쓴다" % (letter, _eun(letter), "·".join(hid)))
        else:
            pbits.append("%s%s 원국에 보이지 않아 운에서 들어와야 한다" % (letter, _eun(letter)))
    if pbits:
        paras.append("용신의 원국 존재: " + ". ".join(pbits) + ".")
    corr = nc.get("correction") or {}
    corr_txt = ""
    if corr.get("applied"):
        terms = corr.get("terms") or []
        corr_txt = " 보정으로 " + ", ".join("%s(%s, 온도 %s/습도 %s)" % (t.get("code"), t.get("label"), _sg(t.get("temp_delta")), _sg(t.get("hum_delta"))) for t in terms) + "이 적용됐다."
    bd0 = (nc.get("breakdown") or [{}])[0]
    paras.append(
        "타고난 여덟 글자의 온도·습도 균형(조후)은 온도 %s %s · 습도 %s %s이고 판정은 '%s'이다. 태어난 달의 땅 글자(월지) 기준 %s/%s에 하늘 글자(천간)·땅 글자 속에 숨은 글자(지장간)와 보정이 더해진 값이다.%s"
        % (temp_ko(nc["temp_label"]), _sg(nc["temp_score"]), hum_ko(nc["hum_label"]), _sg(nc["hum_score"]), nc.get("state_label_ko") or state_label_ko(nc["temp_label"], nc["hum_label"]),
           _sg(bd0.get("temp")), _sg(bd0.get("hum")), corr_txt)
    )
    note_raw = jl.get("note_raw")
    if note_raw:
        paras.append("원문에는 %s라고 적혀 있다." % note_raw)
    if nc.get("extreme"):
        paras.append("온도·습도가 한쪽으로 아주 치우친 구간(극단 한난조습)에 들어 조후(온도·습도 균형)를 첫 번째 기준으로 먼저 본다. 조후·억부·격국 세 가지 기준은 합치지 않고 나란히 적는다.")
    else:
        paras.append("한난조습이 극단 구간은 아니어서 조후·억부·격국 세 축을 병기해 읽는다.")
    if jl.get("sensitive_cell"):
        paras.append("이 칸은 옛 판본마다 표기가 갈리는 자리라 두 가지 표기를 함께 적는다 — %s" % (jl.get("sensitive_detail") or "원문 표기를 기본으로 따름"))
    sc = receipt["johu"].get("structure_conditions") or {}
    matched = sc.get("matched") or []
    if matched:
        facts.append({"k": "구조 조건", "v": " / ".join("%s %s" % (m.get("id"), m.get("title")) for m in matched)})
        paras.append("구조 조건으로 " + ", ".join("%s(%s)" % (m.get("title"), m.get("status")) for m in matched) + "가 성립한다.")
    return {"id": "johu", "no": "一", "title": "조후용신(調候用神)", "subtitle": "궁통보감 120조후 · 한난조습 균형",
            "paragraphs": paras, "facts": facts}


def _jijanggan_section(receipt):
    hs = receipt["hidden_stems"]
    sar = hs.get("month_saryeong") or {}
    pil = receipt["pillars"]
    by_p = hs.get("by_pillar") or {}
    facts = [
        {"k": "월령 사령", "v": "%s (%s) · 절입 후 경과일 %s일" % (sar.get("commander"), sar.get("commander_role"), sar.get("elapsed_days_since_jie"))},
        {"k": "표", "v": hs.get("table") or "—"},
    ]
    paras = []
    segs = sar.get("segments") or []
    if segs:
        paras.append(
            "사령(司令): 태어난 달의 땅 글자(월지) %s는 절입 시각으로부터 %.2f일이 지나 그 달을 다스리는 기운(사령)이 %s(%s)에 있다. 30일 배분은 %s이다. %s"
            % (sar.get("month_branch"), _f(sar.get("elapsed_days_since_jie")), sar.get("commander"), sar.get("commander_role"),
               " · ".join("%s %s~%s일" % (s.get("stem"), s.get("from_day"), s.get("to_day")) for s in segs), sar.get("note") or ""))
    pillar_bits = []
    for p in ("year", "month", "day", "hour"):
        bp = by_p.get(p)
        if not bp:
            continue
        h = bp.get("hidden") or []
        pillar_bits.append("%s %s — %s" % (_POS_ZHI_KO[p], bp.get("branch"), " · ".join("%s(%s·%s)" % (x.get("stem"), x.get("ten_god"), x.get("role")) for x in h)))
    if pillar_bits:
        paras.append("지장간(地藏干): " + " / ".join(pillar_bits) + ".")
    tg = hs.get("touchgan") or []
    if tg:
        paras.append("투간(透干) %d건: %s. 투간한 지장간은 겉 천간으로 드러나 십성으로 작용한다." % (
            len(tg), ", ".join("%s(%s %s %s → %s)" % (x.get("stem"), _POS_ZHI_KO.get(x.get("pillar"), x.get("pillar")), x.get("branch"), x.get("role"), "·".join(_POS_GAN_KO.get(q, q) for q in (x.get("transparent_in") or []))) for x in tg)))
    else:
        paras.append("투간(透干)된 지장간은 없다 — 지장간이 모두 암장(伏)으로만 머문다.")
    tgen = hs.get("tonggen") or {}
    root_bits = []
    for p in ("year", "month", "day", "hour"):
        t = tgen.get(p)
        if not t:
            continue
        rts = t.get("roots") or []
        if rts:
            root_bits.append("%s %s(%s·%s)은 %s" % (_POS_GAN_KO.get(p, p), t.get("stem"), t.get("ten_god"), t.get("element"),
                                                    ", ".join("%s %s %s(%s)" % (_POS_ZHI_KO.get(r.get("pillar"), r.get("pillar")), r.get("branch"), r.get("hidden_stem"), r.get("strength")) for r in rts[:3]) + "에 통근"))
        else:
            root_bits.append("%s %s(%s)은 통근하지 못한다" % (_POS_GAN_KO.get(p, p), t.get("stem"), t.get("ten_god")))
    if root_bits:
        paras.append("통근(通根): " + "; ".join(root_bits) + ".")
    pc = hs.get("potential_count")
    if pc is not None:
        facts.append({"k": "잠재 인자", "v": "총 %s개 · 투간(顯) %s · 암장(伏) %s" % (pc, hs.get("hidden_awake_count"), hs.get("hidden_waiting_count"))})
        paras.append("잠재 인자는 총 %s개이며, 투간으로 깨어 있는 것 %s개·암장(伏)으로 잠든 것 %s개이다." % (pc, hs.get("hidden_awake_count"), hs.get("hidden_waiting_count")))
    sens = hs.get("sensitive_branches") or []
    if sens:
        paras.append("표 민감 지지: " + "; ".join("%s %s(%s)" % (_POS_ZHI_KO.get(s.get("pillar"), s.get("pillar")) if isinstance(s, dict) else "", s.get("branch", s) if isinstance(s, dict) else s, s.get("issue", "") if isinstance(s, dict) else "") for s in sens) + " — 어느 표를 쓰는지에 따라 잠재 인자가 달라진다.")
    return {"id": "jijanggan", "no": "二", "title": "지장간(地藏干) · 사령(司令)", "subtitle": "30일 배분 · 투간 · 통근 · 잠재 인자",
            "paragraphs": paras, "facts": facts}


def _eokbu_section(receipt, ta):
    eb = ta.get("eokbu") or {}
    facts = [
        {"k": "강약", "v": "%s (지지도 %.1f%%)" % (eb.get("strength"), _f(eb.get("support_ratio")) * 100)},
        {"k": "보완 오행", "v": " · ".join(dict.fromkeys(eb.get("yong_elements") or [])) or "—"},
        {"k": "근거", "v": eb.get("reason") or "—"},
    ]
    paras = ["%s" % (eb.get("reason") or "")]
    ratio = _f(eb.get("support_ratio")) * 100
    st = eb.get("strength")
    yo = " · ".join(dict.fromkeys(eb.get("yong_elements") or [])) or "—"
    if st in ("신약", "태약"):
        paras.append("땅 글자(지지)가 나를 받쳐 주는 힘(지지도) %.1f%%는 나를 뜻하는 글자(일간)를 돕는 받아들임·동료 기운(인성·비겁)의 비중이다. 돕는 기운보다 소모·누르는 표현·재물·책임 기운(식상·재성·관성)이 커 환경과 조력이 성패를 가른다. 억부(기운 세기 맞추기) 기준 보완 오행은 %s이다." % (ratio, yo))
    elif st in ("신강", "태강"):
        paras.append("땅 글자(지지)가 나를 받쳐 주는 힘(지지도) %.1f%%는 나를 뜻하는 글자(일간)를 돕는 받아들임·동료 기운(인성·비겁)의 비중이다. 스스로 설 만큼 세력이 있어 표현·재물·책임 쪽으로 흐름을 내보내는 편이 균형에 맞다. 억부(기운 세기 맞추기) 기준 보완 오행은 %s이다." % (ratio, yo))
    else:
        paras.append("땅 글자(지지)가 나를 받쳐 주는 힘(지지도) %.1f%%로 나를 뜻하는 글자(일간)가 한쪽으로 기울지 않는다. 태어난 달(월령)과 온도·습도 균형(조후)이 이끄는 방향을 우선해 보완한다. 억부(기운 세기 맞추기) 기준 보완 오행은 %s이다." % (ratio, yo))
    rm = receipt["root_map"]["day_master"]
    paras.append("나를 뜻하는 글자(일간)의 뿌리내림(통근)은 %s이며 연결된 땅 글자(지지)는 %s이다(뿌리 %d개). %s" % (
        rm.get("root_strength"), ", ".join(_POS_ZHI_KO.get(b, b) for b in (rm.get("connected_branches") or [])) or "없음",
        len(rm.get("root_coordinates") or []), eb.get("source") or ""))
    return {"id": "eokbu", "no": "三", "title": "억부(抑扶)", "subtitle": "적천수 — 일간 강약과 보완 오행", "paragraphs": paras, "facts": facts}


def _gyeokguk_section(receipt, ta):
    gk = ta.get("gyeokguk") or {}
    facts = [
        {"k": "격국", "v": gk.get("structure") or "—"},
        {"k": "희신", "v": "%s (%s)" % (" · ".join(gk.get("heeshin_groups") or []) or "—", " · ".join(gk.get("heeshin_elements") or []) or "—")},
        {"k": "기신", "v": "원국에 %s" % ("있음" if gk.get("gisin_present") else "없음")},
        {"k": "근거", "v": gk.get("reason") or "—"},
    ]
    paras = ["월령 기준 격국은 「%s」이다. %s" % (gk.get("structure"), gk.get("reason") or "")]
    if gk.get("gisin_present"):
        paras.append("희신은 %s(%s)이고 기신이 원국에 있어, 격의 순도가 흐려지기 쉬우므로 운에서 기신을 제어해 주는 것이 중요하다. %s" % (
            " · ".join(gk.get("heeshin_groups") or []), " · ".join(gk.get("heeshin_elements") or []), gk.get("source") or ""))
    else:
        paras.append("희신은 %s(%s)이고 기신이 원국에 드러나지 않아, 격이 비교적 맑게 유지된다. %s" % (
            " · ".join(gk.get("heeshin_groups") or []), " · ".join(gk.get("heeshin_elements") or []), gk.get("source") or ""))
    ag = ta.get("agreement") or {}
    paras.append("3축 겹침은 조후∩억부 %s · 조후∩격국 %s · 억부∩격국 %s이고, 충돌 수준은 「%s」이다. %s" % (
        "·".join(dict.fromkeys(ag.get("johu∩eokbu") or [])) or "없음", "·".join(dict.fromkeys(ag.get("johu∩gyeokguk") or [])) or "없음",
        "·".join(dict.fromkeys(ag.get("eokbu∩gyeokguk") or [])) or "없음", ta.get("conflict_level") or "—", ta.get("resolution_rule") or ""))
    if ta.get("priority_ladder_status"):
        paras.append("우선순위 사다리 상태: %s" % ta.get("priority_ladder_status"))
    return {"id": "gyeokguk", "no": "四", "title": "격국(格局)", "subtitle": "자평진전 — 월령 용신과 희신·기신", "paragraphs": paras, "facts": facts}


def _sipsin_section(receipt):
    ef = receipt["element_flags"]
    gc = ef.get("group_counts") or {}
    five = ef.get("five_elements", {}).get("counts") or {}
    cb = receipt.get("cycle_balance") or {}
    facts = []
    counts = {g: int((gc.get(g) or {}).get("total") or 0) for g in _GROUP_ORDER}
    top = max(counts.items(), key=lambda kv: (kv[1], -_GROUP_ORDER.index(kv[0])))
    low = min(counts.items(), key=lambda kv: (kv[1], _GROUP_ORDER.index(kv[0])))
    facts.append({"k": "십성 글자 수(겉+속)", "v": " · ".join("%s %d" % (g, counts[g]) for g in _GROUP_ORDER)})
    facts.append({"k": "오행 글자 수(겉+속)", "v": " · ".join("%s %d" % (el, int((five.get(el) or {}).get("total") or 0)) for el in ("木", "火", "土", "金", "水"))})
    paras = []
    paras.append("겉 천간과 지장간을 합친 십성 글자 수는 %s이고, 가장 많은 것은 %s(%d개), 가장 적은 것은 %s(%d개)이다." % (
        " · ".join("%s %d" % (g, counts[g]) for g in _GROUP_ORDER), top[0], top[1], low[0], low[1]))
    surf = []
    for g in _GROUP_ORDER:
        sc = (gc.get(g) or {}).get("surface_chars") or []
        for x in sc:
            surf.append("%s %s" % (x.get("ten_god"), x.get("char")))
    paras.append("겉 천간(표면) 십성은 %s이다." % (" · ".join(surf) if surf else "없음"))
    hidden_only = [g for g in _GROUP_ORDER if int((gc.get(g) or {}).get("surface_count") or 0) == 0 and int((gc.get(g) or {}).get("total") or 0) > 0]
    absent = [g for g in _GROUP_ORDER if int((gc.get(g) or {}).get("total") or 0) == 0]
    paras.append("겉 천간에는 없고 지장간에만 있는 십성은 %s이고, 원국에 전혀 없는 십성은 %s이다." % (
        " · ".join(hidden_only) or "없음", " · ".join(absent) or "없음"))
    links = cb.get("links") or []
    if links:
        conn = [l for l in links if l.get("status") == "연결"]
        weak = [l for l in links if l.get("status") != "연결"]
        paras.append("십신 순환(인성→일간→식상→재성→관성→인성)은 %d개 고리 가운데 %d개가 '연결'이고, %s이다. %s" % (
            len(links), len(conn),
            "; ".join("%s→%s '%s'" % (l.get("from"), l.get("to"), l.get("status")) for l in weak) or "끊긴 고리 없음",
            cb.get("note") or ""))
    ex = cb.get("excess_stations") or []
    ab = cb.get("absent_stations") or []
    paras.append("과다 십성은 %s, 결핍 십성은 %s이다. %s" % (" · ".join(ex) or "없음", " · ".join(ab) or "없음", cb.get("note") or ""))
    ac = ef.get("active_codes") or []
    if ac:
        facts.append({"k": "켜진 조건 표지", "v": " · ".join(str(c) for c in ac)})
        paras.append("원국에서 켜진 조건 표지: %s." % " · ".join(str(c) for c in ac))
    return {"id": "sipsin", "no": "五", "title": "십성(十星) · 통근 · 순환", "subtitle": "겉 천간과 지장간의 분포, 오행 글자 수, 순환 연결",
            "paragraphs": paras, "facts": facts}


def _daeun_section(receipt, ta, ref_date=date(2026, 12, 26)):
    dz = receipt["daeun"]
    natal = receipt["johu"]["natal_climate"]
    nt, nh = _f(natal["temp_score"]), _f(natal["hum_score"])
    day_stem = receipt["pillars"]["day"]["stem"]
    need = set((ta.get("johu") or {}).get("need_elements") or [])
    yong = set((ta.get("eokbu") or {}).get("yong_elements") or [])
    pil = receipt["pillars"]
    facts = [
        {"k": "순역", "v": "%s (%s)" % (dz.get("direction"), dz.get("direction_basis"))},
        {"k": "대운수", "v": "%s · 만 %s세 시작(%s)" % ((dz.get("count") or {}).get("summary"), (dz.get("count") or {}).get("start_age_man"), (dz.get("count") or {}).get("start_date"))},
        {"k": "월주 기준", "v": dz.get("month_pillar_base") or "—"},
    ]
    iso = ref_date.isoformat()
    rows = []
    cur = None
    for p in dz.get("pillars") or []:
        gz = p["ganzhi"]
        stem, branch = gz[0], gz[1]
        c = climate_contribution(gz, LAYER_SCALE["대운"])
        ct = _r2(nt + c["temp_delta"])
        ch = _r2(nh + c["hum_delta"])
        is_cur = p["start_date"] <= iso <= p["end_date"]
        st_el, br_el = STEM_ELEMENT[stem], BRANCH_ELEMENT[branch]
        main_stem = HIDDEN_STEMS[branch][-1][0]
        comp_need = [el for el in (st_el, br_el) if el in need]
        comp_yong = [el for el in (st_el, br_el) if el in yong]
        if comp_need:
            _els = "·".join(dict.fromkeys(comp_need))
            com = "조후 용신 %s%s 보태는 운" % (_els, _eul(_els))
        elif comp_yong:
            _els = "·".join(dict.fromkeys(comp_yong))
            com = "억부 보완 오행 %s%s 돕는 운" % (_els, _eul(_els))
        else:
            com = "조후·억부의 보완 오행과 거리가 있어 기존 기운을 밀고 가며 버티는 운"
        if ct - nt > 0.25:
            com += ", 원국보다 온도를 올린다"
        elif ct - nt < -0.25:
            com += ", 원국보다 온도를 내린다"
        else:
            com += ", 온도는 원국과 비슷하다"
        row = {
            "index": p["index"], "ganzhi": gz, "stem_tg": ten_god(day_stem, stem), "branch_tg": ten_god(day_stem, main_stem),
            "start_date": p["start_date"], "end_date": p["end_date"], "start_age_man": p["start_age_man"], "end_age_man": p["end_age_man"],
            "temp_delta": c["temp_delta"], "hum_delta": c["hum_delta"], "cum_temp": ct, "cum_hum": ch,
            "temp_label": temp_ko(temp_label(ct)), "hum_label": hum_ko(hum_label(ch)), "climate_tag": p.get("climate_tag"), "season": p.get("branch_season"),
            "is_current": is_cur, "commentary": com + ".",
        }
        rows.append(row)
        if is_cur:
            cur = row
    paras = []
    cnt = dz.get("count") or {}
    paras.append("대운은 %s(%s)이며, 출생에서 다음 節(%s %s)까지 %.4f일을 3일=1년으로 환산해 대운수 %s(만 %s세·교운일 %s)가 된다. 월주 %s를 기준으로 %s한다." % (
        dz.get("direction"), dz.get("direction_basis"), (cnt.get("target_term") or {}).get("name"),
        _dt(ck.utc_str_to_kst((cnt.get("target_term") or {}).get("utc"))),
        _f(cnt.get("delta_days")), cnt.get("summary"), cnt.get("start_age_man"), cnt.get("start_date"), dz.get("month_pillar_base"), dz.get("direction")))
    if cur:
        nx = rows[cur["index"]] if cur["index"] < len(rows) else None
        _bms = HIDDEN_STEMS[cur["ganzhi"][1]][-1][0]
        paras.append("지금은 제%d대운 %s(만 %d~%d세, %s~%s) 구간이다. 천간 %s%s %s, 지지 %s 본기 %s%s %s이며, %s 기후 기여는 온도 %s/습도 %s, 누적은 %s %s · %s %s이다." % (
            cur["index"], cur["ganzhi"], cur["start_age_man"], cur["end_age_man"], cur["start_date"], cur["end_date"],
            cur["ganzhi"][0], _eun(cur["ganzhi"][0]), cur["stem_tg"], cur["ganzhi"][1], _bms, _eun(_bms), cur["branch_tg"],
            cur["ganzhi"], _sg(cur["temp_delta"]), _sg(cur["hum_delta"]), cur["temp_label"], _sg(cur["cum_temp"]), cur["hum_label"], _sg(cur["cum_hum"])))
        if nx:
            paras.append("다음 대운은 %s%s %s 시작(만 %d세)이며 %s" % (nx["ganzhi"], _ro(nx["ganzhi"]), nx["start_date"], nx["start_age_man"], nx["commentary"]))
    paras.append("대운 기여는 확정 대운 간지에 대운 스케일(1.0)을 적용한 값이며, 누적은 원국 조후 점수에 더한 값이다. 교운기에는 별도의 배지·가중치를 두지 않는다.")
    if pil["day"]:
        facts.append({"k": "현재 대운", "v": ("제%d대운 %s (%s~%s)" % (cur["index"], cur["ganzhi"], cur["start_date"], cur["end_date"])) if cur else "해당 없음"})
    return {"id": "daeun", "no": "七", "title": "대운(大運)", "subtitle": "10대운 타임라인 — 십신·기후 기여·누적",
            "paragraphs": paras, "facts": facts, "rows": rows}


def _wolun_section(receipt, year=TARGET_YEAR):
    natal = receipt["johu"]["natal_climate"]
    nt, nh = _f(natal["temp_score"]), _f(natal["hum_score"])
    day_stem = receipt["pillars"]["day"]["stem"]
    gz_y = ck.seun_ganzhi(year)
    res = daeun_at(receipt["daeun"], date(year, 7, 1))
    dgz = res["pillar"]["ganzhi"] if res.get("pillar") else None
    t_shift = temp_shift_for_year(dgz, gz_y)
    h_shift = _r2(climate_contribution(gz_y, LAYER_SCALE["세운"])["hum_delta"]
                  + (climate_contribution(dgz, LAYER_SCALE["대운"])["hum_delta"] if dgz else 0.0))
    base_t, base_h = _r2(nt + t_shift), _r2(nh + h_shift)
    wins = [ck.jieqi_month_window(year, m) for m in range(2, 13)] + [ck.jieqi_month_window(year + 1, 1)]
    rows = []
    for i, w in enumerate(wins):
        mgz = ck.wolun_ganzhi(gz_y[0], w["branch"])
        c = climate_contribution(mgz, LAYER_SCALE["월운"])
        ct, ch = _r2(base_t + c["temp_delta"]), _r2(base_h + c["hum_delta"])
        cls = classify(ct, ch)
        main_stem = HIDDEN_STEMS[w["branch"]][-1][0]
        start_kst, end_kst = ck.jie_window_kst(w)
        rows.append({
            "num": i + 1, "jieqi": w["jieqi_name"], "start": _dt(start_kst), "end": _dt(end_kst),
            "month_branch": w["branch"], "ganzhi": mgz, "stem_tg": ten_god(day_stem, mgz[0]), "branch_tg": ten_god(day_stem, main_stem),
            "temp_delta": c["temp_delta"], "hum_delta": c["hum_delta"], "cum_temp": ct, "cum_hum": ch,
            "temp_label": temp_ko(temp_label(ct)), "hum_label": hum_ko(hum_label(ch)), "climate_alias_id": cls["climate_alias_id"],
            "direction": _wolun_direction(receipt, c)["direction"], "direction_label": _wolun_direction(receipt, c)["label"],
            "tone": "warm" if ct - base_t > 0.25 else ("cool" if ct - base_t < -0.25 else "calm"),
        })
    warm = max(rows, key=lambda r: r["cum_temp"])
    cool = min(rows, key=lambda r: r["cum_temp"])
    _start0, _end12 = ck.jie_window_kst(wins[0]), ck.jie_window_kst(wins[-1])
    paras = [
        "%d %s년 월운은 입춘 %s(%s월 %s)부터 시작해 다음 해 입춘 %s 전까지 12절기로 나뉜다. 절기 경계로 달이 바뀌므로 양력 1일이 아니라 절입 시각이 기준이다." % (
            year, _HANJA_READ[gz_y[0]] + _HANJA_READ[gz_y[1]], _dt(_start0[0]), wins[0]["branch"], rows[0]["ganzhi"], _dt(_end12[1])),
        "월운 간지는 세운 천간 %s에 따라 寅월 %s, 卯월 %s, 辰월 %s … 순으로 배열된다(%s)." % (
            gz_y[0], rows[0]["ganzhi"], rows[1]["ganzhi"], rows[2]["ganzhi"], _WOLUN_HEAD.get(gz_y[0], "五虎遁")),
        "월운 기여는 대운·세운 누적 기후(%s %s · %s %s)에 절기 월운 간지(스케일 0.7)를 더한 값이다. 가장 따뜻한 달은 %s~%s %s월(%s, 온도 누적 %s), 가장 서늘한 달은 %s~%s %s월(%s, 온도 누적 %s)이다." % (
            temp_ko(temp_label(base_t)), _sg(base_t), hum_ko(hum_label(base_h)), _sg(base_h),
            _md(warm["start"]), _md(warm["end"]), warm["month_branch"], warm["ganzhi"], _sg(warm["cum_temp"]),
            _md(cool["start"]), _md(cool["end"]), cool["month_branch"], cool["ganzhi"], _sg(cool["cum_temp"])),
    ]
    if dgz:
        paras.append("%d년 세운 반영 시 그 해 대운(7월 1일 기준)은 %s이며, 세운 온도 변화는 %s이다." % (year, dgz, _sg(t_shift)))
    _ichun_lbl = ck.term_kst(year, 3).strftime("%Y-%m-%d %H:%M")
    return {"id": "wolun", "no": "八", "title": "%d %s%s년 절기 월운(節氣 月運)" % (year, _HANJA_READ[gz_y[0]], _HANJA_READ[gz_y[1]]), "subtitle": "입춘 %s 기준 · 12절기 월운" % _ichun_lbl[:10],
            "paragraphs": paras, "facts": [{"k": "절기 기준", "v": "입춘 %s(KST) · 12절기" % _ichun_lbl}], "rows": rows}


def _seun_section(receipt):
    natal = receipt["johu"]["natal_climate"]
    nt, nh = _f(natal["temp_score"]), _f(natal["hum_score"])
    day_stem = receipt["pillars"]["day"]["stem"]
    need = set(((receipt.get("three_axes") or {}).get("johu") or {}).get("need_elements") or [])
    rows = []
    paras = []
    for y in SEUN_YEARS:
        gz = ck.seun_ganzhi(y)
        res = daeun_at(receipt["daeun"], date(y, 7, 1))
        dgz = res["pillar"]["ganzhi"] if res.get("pillar") else None
        shift = temp_shift_for_year(dgz, gz)
        hshift = _r2(climate_contribution(gz, LAYER_SCALE["세운"])["hum_delta"]
                     + (climate_contribution(dgz, LAYER_SCALE["대운"])["hum_delta"] if dgz else 0.0))
        ct, ch = _r2(nt + shift), _r2(nh + hshift)
        main_stem = HIDDEN_STEMS[gz[1]][-1][0]
        st_el, br_el = STEM_ELEMENT[gz[0]], BRANCH_ELEMENT[gz[1]]
        comp = [el for el in (st_el, br_el) if el in need]
        start = ck.term_kst(y, 3)
        end = ck.term_kst(y + 1, 3)
        if shift > 0.25:
            direction = "원국의 기후 기울기를 더 따뜻한 쪽으로 미는 해"
        elif shift < -0.25:
            direction = "원국의 기후 기울기를 더 서늘한 쪽으로 미는 해"
        else:
            direction = "원국의 기후를 크게 흔들지 않는 해"
        row = {
            "year": y, "ganzhi": gz, "start": _dt(start), "end": _dt(end),
            "stem_tg": ten_god(day_stem, gz[0]), "branch_tg": ten_god(day_stem, main_stem),
            "daeun_ganzhi": dgz, "temp_shift": shift, "hum_shift": hshift, "cum_temp": ct, "cum_hum": ch,
            "temp_label": temp_ko(temp_label(ct)), "hum_label": hum_ko(hum_label(ch)),
            "direction": direction, "need_hit": "·".join(dict.fromkeys(comp)) if comp else "",
        }
        rows.append(row)
        paras.append("%d년 %s%s 절기상 입춘 %s부터 입춘 %s 전까지이다. 일간 %s 기준 천간 %s%s %s·지지 %s 본기 %s%s %s이며, 온도 변화 %s(누적 %s)·습도 변화 %s(누적 %s)로 %s%s." % (
            y, gz, _eun(gz), _dt(start), _dt(end), day_stem, gz[0], _eun(gz[0]), row["stem_tg"], gz[1], main_stem, _eun(main_stem), row["branch_tg"],
            _sg(shift), _sg(ct), _sg(hshift), _sg(ch), direction,
            ("" if not comp else ". 조후 용신 " + "·".join(dict.fromkeys(comp)) + _gwa("·".join(dict.fromkeys(comp))) + " 같은 오행이 들어온다")))
    _ic26, _ic27, _ic28 = ck.term_kst(2026, 3), ck.term_kst(2027, 3), ck.term_kst(2028, 3)
    paras.insert(0, "세운은 입춘을 기준으로 바뀐다. 2026년 丙午는 입춘 %s부터 입춘 %s 전까지, 2027년 丁未는 입춘 %s부터 %s년 입춘(%s) 전까지이다." % (
        _dt(_ic26), _dt(_ic27), _dt(_ic27), 2028, _dt(_ic28)))
    return {"id": "seun", "no": "九", "title": "세운(歲運) 2026 · 2027 · 2028", "subtitle": "입춘 기준 연운 — 십신·기후 변화·누적",
            "paragraphs": paras, "facts": [{"k": "입춘 2027", "v": _dt(_ic27)}], "rows": rows}


def _spouse_family_section(receipt):
    """v0.5.5.6 — 배우자·가정 축(일지·배우자성·합충·월지 흐름·다가오는 시기). 실패해도 안전 폴백 문단을 돌려준다."""
    try:
        return build_spouse_family_axis(receipt)
    except Exception:  # noqa: BLE001 — 어떤 결손에도 기존 8섹션 화면이 깨지지 않게
        return {
            "id": "spouse_family", "no": "六", "title": "배우자·가정 축(配偶·家庭)",
            "subtitle": "일지(배우자궁) · 배우자성 · 합충 · 월지 흐름 — 참고용 전통 해석",
            "paragraphs": [
                "배우자·가정 축 — 원국의 일지·배우자성·합충·월지 흐름을 읽을 계산값이 충분하지 않아 이 문단은 유보한다.",
                "이 문단은 참고용 전통 명리 해석이며, 결혼 여부·배우자의 유무·시기를 단정하지 않는다. 입력값을 다시 확인해 주세요.",
            ],
            "facts": [{"k": "안내", "v": "참고용 전통 해석 — 단정 없음"}], "rows": [],
            "module_version": SPOUSE_FAMILY_VERSION,
            "axis": {"version": SPOUSE_FAMILY_VERSION, "status": "fallback"},
        }


def build_classic_essay(receipt: dict, target_year: int = TARGET_YEAR) -> dict:
    ta = receipt.get("three_axes") or {}
    sections = [
        _johu_section(receipt),
        _jijanggan_section(receipt),
        _eokbu_section(receipt, ta),
        _gyeokguk_section(receipt, ta),
        _sipsin_section(receipt),
        _spouse_family_section(receipt),
        _daeun_section(receipt, ta),
        _wolun_section(receipt, target_year),
        _seun_section(receipt),
    ]
    eb = ta.get("eokbu") or {}
    gk = ta.get("gyeokguk") or {}
    jh = ta.get("johu") or {}
    nc = receipt["johu"]["natal_climate"]
    summary = "일간(나를 뜻하는 글자) %s · %s — 조후(온도·습도) 「%s」, 억부(기운 세기) %s(%.1f%%, 보완 %s), 격국(짜인 틀) %s. 원국 조후 %s %s · %s %s%s." % (
        receipt["pillars"]["day_master"]["label"], nc.get("state_label_ko") or state_label_ko(nc.get("temp_label"), nc.get("hum_label")),
        ((receipt["johu"].get("lookup") or {}).get("need_raw") or ""),
        eb.get("strength"), _f(eb.get("support_ratio")) * 100, "·".join(eb.get("yong_elements") or []),
        gk.get("structure"), temp_ko(nc["temp_label"]), _sg(nc["temp_score"]), hum_ko(nc["hum_label"]), _sg(nc["hum_score"]),
        " (아주 치우침)" if nc.get("extreme") else "")
    return {
        "module_version": MODULE_VERSION,
        "spouse_family_axis_version": SPOUSE_FAMILY_VERSION,
        "target_year": target_year,
        "summary": summary,
        "sections": sections,
        "section_ids": [s["id"] for s in sections],
    }


__all__ = ["MODULE_VERSION", "SPOUSE_FAMILY_VERSION", "TARGET_YEAR", "build_classic_essay"]
