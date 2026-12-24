# -*- coding: utf-8 -*-
"""v0.2-core 생·극·설·제 방향표(flow_relations).

원국 8글자(시지 미상 3주는 6글자) 천간·지지 노드 사이의 오행 관계를 화살표 그래프로 펼친다.
- 生(생출): from 의 오행이 to 의 오행을 生한다 (에너지 from→to)
- 泄(설기): 生과 같은 화살표를 from 의 입장에서 부른 이름 (from 이 to 로 빠져나감)
- 克(극): from 의 오행이 to 의 오행을 克한다
- 制(제): 克과 같은 화살표를 제어하는 쪽 이름 (from 이 to 를 제압)
같은 오행끼리는 比和로 관계 화살표를 만들지 않고 별도 목록에만 남긴다.
"""
from .constants import (
    BRANCH_ELEMENT, BRANCH_YINYANG, CONTROLS, GENERATES, HIDDEN_MAIN, STEM_ELEMENT, STEM_YINYANG,
    ten_god,
)

KO_PILLAR = {"year": "연", "month": "월", "day": "일", "hour": "시"}


def _names(pillars_block: dict) -> list:
    return [p for p in ("year", "month", "day", "hour") if pillars_block.get(p)]


DEFINITIONS = {
    "生": "from의 오행이 to의 오행을 生(생출) — 에너지가 from → to 로 나간다.",
    "泄": "生과 같은 화살표를 from의 입장에서 부르는 이름 — from이 to로 泄(설기)된다.",
    "克": "from의 오행이 to의 오행을 克(극제)한다.",
    "制": "克과 같은 화살표를 제어하는 쪽 이름 — from이 to를 制(제압)한다.",
    "比和": "두 노드의 오행이 같아 生·克 화살표가 성립하지 않는다.",
    "화살표_규칙": "서로 다른 두 오행은 언제나 한쪽이 다른 쪽을 生하거나 克한다 — 쌍마다 화살표 1개.",
}


def build_flow_relations(pillars_block: dict) -> dict:
    names = _names(pillars_block)
    dm = pillars_block["day_master"]["stem"]
    nodes = []
    node_by_id = {}
    for p in names:
        st = pillars_block[p]["stem"]
        br = pillars_block[p]["branch"]
        stem_node = {
            "id": f"{p}_stem", "pillar": p, "pillar_ko": KO_PILLAR[p], "part": "stem", "part_ko": "천간",
            "char": st, "element": STEM_ELEMENT[st], "yinyang": STEM_YINYANG[st],
            "ten_god": "일간" if p == "day" else ten_god(dm, st),
            "is_day_master": p == "day",
        }
        branch_node = {
            "id": f"{p}_branch", "pillar": p, "pillar_ko": KO_PILLAR[p], "part": "branch", "part_ko": "지지",
            "char": br, "element": BRANCH_ELEMENT[br], "yinyang": BRANCH_YINYANG[br],
            "ten_god": ten_god(dm, HIDDEN_MAIN[br]),
            "main_qi": HIDDEN_MAIN[br],
            "main_qi_ten_god": ten_god(dm, HIDDEN_MAIN[br]),
            "is_day_master": False,
        }
        for n in (stem_node, branch_node):
            nodes.append(n)
            node_by_id[n["id"]] = n

    edges = []
    same_element_pairs = []
    counter = 0
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            a, b = nodes[i], nodes[j]
            ea, eb = a["element"], b["element"]
            if ea == eb:
                same_element_pairs.append({"a": a["id"], "b": b["id"], "a_char": a["char"], "b_char": b["char"], "element": ea})
                continue
            if GENERATES[ea] == eb:
                src, dst, rtype, fwd = a, b, "生", "生(생출)"
            elif CONTROLS[ea] == eb:
                src, dst, rtype, fwd = a, b, "克", "克(극제)"
            elif GENERATES[eb] == ea:
                src, dst, rtype, fwd = b, a, "生", "生(생출)"
            else:  # CONTROLS[eb] == ea
                src, dst, rtype, fwd = b, a, "克", "克(극제)"
            counter += 1
            if rtype == "生":
                sentence = f"{src['char']}({src['element']})이 {dst['char']}({dst['element']})을 生한다 — {src['char']}은 {dst['char']}으로 泄(설기)된다"
                counter_label = "泄"
            else:
                sentence = f"{src['char']}({src['element']})이 {dst['char']}({dst['element']})를 克한다 — {dst['char']}은 {src['char']}에게 制(제압)된다"
                counter_label = "制"
            edges.append({
                "id": f"FR-{counter:03d}",
                "from": src["id"], "to": dst["id"],
                "from_pillar": src["pillar"], "to_pillar": dst["pillar"],
                "from_part": src["part"], "to_part": dst["part"],
                "from_char": src["char"], "to_char": dst["char"],
                "from_element": src["element"], "to_element": dst["element"],
                "type": rtype,
                "forward_label": fwd,
                "counter_label": counter_label,
                "pair_labels": ["生", "泄"] if rtype == "生" else ["克", "制"],
                "sentence": sentence,
                "direction": f"{src['id']}→{dst['id']}",
                "day_master_involved": bool(src["is_day_master"] or dst["is_day_master"]),
            })

    by_type = {"生": [], "泄": [], "克": [], "制": []}
    for e in edges:
        by_type[e["type"]].append(e["id"])
        by_type["泄" if e["type"] == "生" else "制"].append(e["id"])

    node_summary = []
    for n in nodes:
        out_edges = [e for e in edges if e["from"] == n["id"]]
        in_edges = [e for e in edges if e["to"] == n["id"]]
        node_summary.append({
            "id": n["id"], "char": n["char"], "element": n["element"],
            "generates_to": [{"edge": e["id"], "to": e["to"], "to_char": e["to_char"]} for e in out_edges if e["type"] == "生"],
            "drained_by": [{"edge": e["id"], "to": e["to"], "to_char": e["to_char"]} for e in out_edges if e["type"] == "生"],
            "generated_by": [{"edge": e["id"], "from": e["from"], "from_char": e["from_char"]} for e in in_edges if e["type"] == "生"],
            "controls_to": [{"edge": e["id"], "to": e["to"], "to_char": e["to_char"]} for e in out_edges if e["type"] == "克"],
            "controlled_by": [{"edge": e["id"], "from": e["from"], "from_char": e["from_char"]} for e in in_edges if e["type"] == "克"],
            "out_count": len(out_edges), "in_count": len(in_edges),
        })

    counts = {
        "nodes": len(nodes), "edges": len(edges),
        "生": len(by_type["生"]), "泄": len(by_type["泄"]),
        "克": len(by_type["克"]), "制": len(by_type["制"]),
        "比和_pairs": len(same_element_pairs),
    }
    return {
        "mode": pillars_block.get("mode"),
        "char_count": len(nodes),
        "nodes": nodes,
        "edges": edges,
        "by_type_edge_ids": by_type,
        "counts": counts,
        "same_element_pairs": same_element_pairs,
        "node_summary": node_summary,
        "definitions": DEFINITIONS,
        "note": "泄·制는 生·克과 같은 화살표를 다른 주체 기준으로 부르는 이름이다(같은 쌍이 두 이름을 가짐). 방향은 항상 from→to.",
        "basis": "v0.2-core 명세 §4-1 생·극·설·제 방향표 — 원국 천간·지지 8글자(3주 6글자) 오행 생극 그래프. 판정·가치평가 문장 없음.",
    }
