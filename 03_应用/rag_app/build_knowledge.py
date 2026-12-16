#!/usr/bin/env python3
"""从三份原始 DOCX 中抽取指标卡；仅使用 Python 标准库，保证离线可复现。"""
from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
ID_RE = re.compile(r"\b((?:FIN|OPS|SAL)-\d{3})\b")
DOC_META = {
    "财务指标管理制度_v3.1.docx": {
        "doc_name": "财务指标管理制度 v3.1", "version": "v3.1", "effective_date": "2026-04-01",
        "department": "财务部", "domain": "财务", "related_reports": "集团合并报表；管理报表；对外披露底稿",
        "doc_code": "CW-ZD-003",
    },
    "运营报表口径说明_2026Q3.docx": {
        "doc_name": "运营报表口径说明 2026Q3", "version": "2026Q3", "effective_date": "2026-07-01",
        "department": "运营部", "domain": "运营", "related_reports": "运营周报；运营月报；门店看板；活动复盘",
        "doc_code": "YY-KJ-2026Q3",
    },
    "销售与客户指标手册_v2.4.docx": {
        "doc_name": "销售与客户指标手册 v2.4", "version": "v2.4", "effective_date": "2026-03-01",
        "department": "销售部、会员中心", "domain": "销售与会员", "related_reports": "销售漏斗报表；客户经营报表；会员运营报表；营销复盘",
        "doc_code": "XS-SC-002",
    },
}


def docx_blocks(path: Path) -> list[tuple[str, str]]:
    """按文档顺序返回 (块类型, 文本)，表格压成一行文本。"""
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body = root.find(W + "body")
    blocks: list[tuple[str, str]] = []
    for child in body or []:
        if child.tag == W + "p":
            text = "".join(t.text or "" for t in child.iter(W + "t")).strip()
            if text:
                blocks.append(("p", text))
        elif child.tag == W + "tbl":
            rows = []
            for tr in child.findall(W + "tr"):
                cells = []
                for tc in tr.findall(W + "tc"):
                    cells.append("".join(t.text or "" for t in tc.iter(W + "t")).strip())
                rows.append(" | ".join(cells))
            if rows:
                blocks.append(("tbl", " ; ".join(rows)))
    return blocks


def clean_name(raw: str) -> tuple[str, list[str]]:
    raw = raw.strip()
    aliases = []
    for paren in re.findall(r"（([^）]+)）", raw):
        if not ID_RE.fullmatch(paren) and paren not in {"ROE", "ROA", "LTV", "CAC"}:
            aliases.append(paren)
    for acronym in re.findall(r"\b(ROE|ROA|LTV|CAC)\b", raw):
        aliases.append(acronym)
    name = re.sub(r"（[^）]*）", "", raw)
    name = re.sub(r"\s+", "", name)
    return name, list(dict.fromkeys(aliases))


def split_label(text: str) -> tuple[str, str] | None:
    m = re.match(r"^(业务定义|计算公式|统计口径|数据源|责任部门|版本/生效|备注)\s*[:：]\s*(.*)$", text.strip())
    return (m.group(1), m.group(2).strip()) if m else None


def extract_cards(source_dir: Path) -> list[dict]:
    cards: list[dict] = []
    for filename, meta in DOC_META.items():
        path = source_dir / filename
        blocks = docx_blocks(path)
        starts = []
        for idx, (_, text) in enumerate(blocks):
            m = ID_RE.search(text)
            is_section_heading = re.match(r"^\d+\.\d+\s*", text) is not None
            if m and is_section_heading:
                starts.append((idx, m.group(1), text))
        for pos, (start, card_id, heading) in enumerate(starts):
            end = starts[pos + 1][0] if pos + 1 < len(starts) else len(blocks)
            # 防止把文档末尾的版本记录/总则并入最后一张卡。
            tail = blocks[start + 1:end]
            cut = len(tail)
            for j, (_, text) in enumerate(tail):
                if re.match(r"^(第[四五]章|[456]\.\s*(与其他文档的关系|版本记录)|修订记录)", text):
                    cut = j
                    break
            tail = tail[:cut]
            raw_name = ID_RE.sub("", heading).strip()
            raw_name = re.sub(r"^\d+\.\d+\s*", "", raw_name)
            name, aliases = clean_name(raw_name)
            fields = {k: "" for k in ["业务定义", "计算公式", "统计口径", "数据源", "责任部门", "版本/生效", "备注"]}
            for _, text in tail:
                item = split_label(text)
                if item:
                    k, v = item
                    if v:
                        fields[k] = v if not fields[k] else fields[k] + " " + v
            source_location = f"{meta['doc_name']}，第{start + 1}段，{card_id}条款"
            cards.append({
                "card_id": card_id,
                "name": name,
                "aliases": aliases,
                "theme": meta["domain"],
                "business_definition": fields["业务定义"],
                "formula": fields["计算公式"],
                "statistical_scope": fields["统计口径"],
                "data_source": fields["数据源"],
                "owner_department": fields["责任部门"] or meta["department"],
                "version": meta["version"],
                "effective_date": meta["effective_date"],
                "valid_to": "",
                "status": "现行",
                "related_reports": meta["related_reports"],
                "source_document": meta["doc_name"],
                "source_location": source_location,
                "source_paragraph": start + 1,
                "notes": fields["备注"],
                "doc_code": meta["doc_code"],
            })
    # 人工补全同义别名；仅依据条款备注，不引入外部定义。
    alias_map = {
        "FIN-018": ["ROE", "净资产收益率"], "FIN-019": ["ROA", "总资产报酬率"],
        "OPS-001": ["GMV", "下单口径GMV"], "OPS-002": ["净销售额"],
        "OPS-006": ["退款率_订单口径"], "OPS-007": ["退款率_金额口径"],
        "OPS-015": ["活跃客户", "活跃客户数"], "SAL-008": ["客单价_合同口径"],
        "SAL-011": ["会员复购率"], "SAL-012": ["活跃会员"], "SAL-015": ["LTV"],
        "SAL-016": ["CAC"], "SAL-020": ["退货率_销售口径"],
    }
    display_names = {
        "FIN-004": "毛利率（财务口径）", "OPS-001": "GMV（下单口径）", "OPS-005": "客单价（运营口径）",
        "OPS-006": "退款率（订单口径）", "OPS-007": "退款率（金额口径）", "OPS-014": "复购率（客户口径）",
        "OPS-021": "运营毛利率", "SAL-008": "客单价（合同口径）", "SAL-011": "会员复购率",
        "SAL-020": "退货率（销售口径）",
    }
    for c in cards:
        c["aliases"] = list(dict.fromkeys(c["aliases"] + alias_map.get(c["card_id"], [])))
        if not c["aliases"]:
            c["aliases"] = ["无（原文未列别名）"]
        if c["card_id"] in display_names:
            c["name"] = display_names[c["card_id"]]
    return cards


def make_v2(v1: list[dict]) -> list[dict]:
    v2 = json.loads(json.dumps(v1, ensure_ascii=False))
    for c in v2:
        if c["card_id"] == "FIN-004":
            c["version"] = "v3.1-CR-B-01"
            c["effective_date"] = "2026-12-01"
            c["formula"] = "毛利率 =（营业收入 −（营业成本 − 运费））÷ 营业收入 × 100%"
            c["statistical_scope"] = "分子分母均为不含税、合并抵销后金额；营业成本剔除运费并单列；不扣期间费用。"
            c["notes"] = (c["notes"] + " CR-B-01：自2026-12-01执行；2026-12-01之前仍使用v3.1旧公式，跨期比较须注明版本。").strip()
            c["change_reason"] = "CR-B-01 变更一"
        elif c["card_id"] == "OPS-013":
            c["status"] = "已作废"
            c["valid_to"] = "2026-06-30"
            c["notes"] = (c["notes"] + " CR-B-01：自2026-07-01停止使用，由OPS-009与OPS-010替代；历史报表仅可标注后用于历史对比。").strip()
            c["change_reason"] = "CR-B-01 变更二"
    return v2


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-dir", type=Path, required=True)
    ap.add_argument("--output-dir", type=Path, required=True)
    args = ap.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    v1 = extract_cards(args.source_dir)
    expected = {"FIN": 22, "OPS": 22, "SAL": 20}
    for prefix, count in expected.items():
        actual = sum(c["card_id"].startswith(prefix + "-") for c in v1)
        if actual != count:
            raise RuntimeError(f"{prefix} 指标数量异常：期望{count}，实际{actual}")
    if len({c["card_id"] for c in v1}) != 64:
        raise RuntimeError("指标卡编号不唯一")
    for name, data in [("knowledge_v1.json", v1), ("knowledge_v2.json", make_v2(v1))]:
        (args.output_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "success", "cards": len(v1), "v1": "knowledge_v1.json", "v2": "knowledge_v2.json"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
