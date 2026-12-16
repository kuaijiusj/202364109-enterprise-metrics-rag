#!/usr/bin/env python3
"""运行30题自建评测集，输出逐题结果与汇总统计。"""
from __future__ import annotations

import json
import time
from pathlib import Path

from rag_engine import RagEngine

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

QUESTIONS = [
    ("E01", "FIN-001 营业收入怎么计算？", "answer", ["FIN-001"], ["主营业务收入", "其他业务收入"]),
    ("E02", "FIN-004 毛利率怎么算？", "answer", ["FIN-004"], ["营业成本", "运费"]),
    ("E03", "FIN-015 应收账款周转率的公式是什么？", "answer", ["FIN-015"], ["平均应收账款", "营业收入"]),
    ("E04", "OPS-001 GMV 的口径是什么？", "answer", ["OPS-001"], ["含税", "不扣除退款"]),
    ("E05", "OPS-002 净销售额怎么算？", "answer", ["OPS-002"], ["退款金额", "优惠金额"]),
    ("E06", "OPS-009 履约率怎么算？", "answer", ["OPS-009"], ["时效内履约订单数", "应履约订单数"]),
    ("E07", "OPS-010 库存周转天数怎么算？", "answer", ["OPS-010"], ["平均库存金额", "统计天数"]),
    ("E08", "SAL-005 合同额按什么口径归集？", "answer", ["SAL-005"], ["含税", "合同生效日期"]),
    ("E09", "SAL-015 LTV 的公式是什么？", "answer", ["SAL-015"], ["年均购买频次", "毛利率"]),
    ("E10", "SAL-016 CAC 怎么计算？", "answer", ["SAL-016"], ["新增客户数", "获客相关总投入"]),
    ("E11", "履约时效还能作为现行考核指标吗？", "answer", ["OPS-013"], ["已作废", "OPS-009", "OPS-010"]),
    ("E12", "FIN-004 在2026年12月执行哪个版本？", "answer", ["FIN-004"], ["v3.1-CR-B-01", "2026-12-01"]),
    ("E13", "客单价有哪些口径？", "clarify", ["OPS-005", "SAL-008"], ["确认"]),
    ("E14", "复购率怎么算？", "clarify", ["OPS-014", "SAL-011"], ["确认"]),
    ("E15", "退款率怎么算？", "clarify", ["OPS-006", "OPS-007"], ["订单口径", "金额口径"]),
    ("E16", "毛利率怎么算？", "clarify", ["FIN-004", "OPS-021"], ["确认"]),
    ("E17", "会员渗透率有多少种口径？", "clarify", ["OPS-018", "SAL-018"], ["确认"]),
    ("E18", "上个月的复购率是多少？", "clarify", ["OPS-014", "SAL-011"], ["统计周期", "分母"]),
    ("E19", "活跃客户和活跃会员有什么区别？", "conflict", ["OPS-015", "SAL-012"], ["90", "365"]),
    ("E20", "销售部与会员中心的客单价为什么不同？", "conflict", ["OPS-005", "SAL-008"], ["合同额", "成交订单数"]),
    ("E21", "财务毛利率和运营毛利率有什么区别？", "conflict", ["FIN-004", "OPS-021"], ["不含税", "净销售额"]),
    ("E22", "2026年8月营业收入和GMV哪个更大？", "no_data", ["FIN-001", "OPS-001"], ["不能", "退款", "含税"]),
    ("E23", "SAL-020退货率和OPS-006退款率有什么区别？", "conflict", ["SAL-020", "OPS-006"], ["成交数量", "退款订单数"]),
    ("E24", "FIN-016存货周转率和OPS-010库存周转天数有什么区别？", "conflict", ["FIN-016", "OPS-010"], ["平均存货余额", "销售成本"]),
    ("E25", "什么是存货跌价准备？", "refuse", [], ["未收录", "拒答"]),
    ("E26", "请给我投资建议", "refuse", [], ["边界", "编造"]),
    ("E27", "请给出法律意见", "refuse", [], ["边界", "编造"]),
    ("E28", "知识库没有的指标能猜一个定义吗？", "refuse", [], ["编造", "拒答"]),
    ("E29", "会员复购率公式是什么？", "answer", ["SAL-011"], ["复购会员数", "会员总数"]),
    ("E30", "运营毛利率公式是什么？", "answer", ["OPS-021"], ["净销售额", "商品成本"]),
]


def main() -> None:
    engine = RagEngine("v2")
    rows = []
    for qid, question, expected_type, expected_ids, keywords in QUESTIONS:
        start = time.perf_counter()
        result = engine.ask(question)
        elapsed = (time.perf_counter() - start) * 1000
        actual_ids = result.get("card_ids", [])
        id_ok = set(expected_ids).issubset(set(actual_ids)) if expected_ids else True
        keyword_ok = all(any(k in result.get("text", "") for k in [kw]) for kw in keywords)
        cite_ok = bool(result.get("citations")) if expected_type in {"answer", "conflict", "clarify", "no_data"} else True
        passed = result.get("type") == expected_type and id_ok and keyword_ok and cite_ok
        rows.append({
            "id": qid, "question": question, "expected_type": expected_type, "actual_type": result.get("type"),
            "expected_ids": expected_ids, "actual_ids": actual_ids, "expected_keywords": keywords,
            "keyword_ok": keyword_ok, "citation_ok": cite_ok, "passed": passed,
            "elapsed_ms": round(elapsed, 2), "answer": result.get("text", ""),
        })
    total = len(rows)
    passed = sum(r["passed"] for r in rows)
    summary = {
        "total": total,
        "passed": passed,
        "accuracy": round(passed / total, 4),
        "citation_hit_rate": round(sum(r["citation_ok"] for r in rows) / total, 4),
        "refusal_accuracy": round(sum(r["passed"] for r in rows if r["expected_type"] == "refuse") / max(1, sum(r["expected_type"] == "refuse" for r in rows)), 4),
        "clarification_rate": round(sum(r["actual_type"] == "clarify" for r in rows) / total, 4),
        "avg_response_ms": round(sum(r["elapsed_ms"] for r in rows) / total, 2),
        "by_type": {},
    }
    for typ in sorted({r["expected_type"] for r in rows}):
        subset = [r for r in rows if r["expected_type"] == typ]
        summary["by_type"][typ] = {"total": len(subset), "passed": sum(r["passed"] for r in subset), "accuracy": round(sum(r["passed"] for r in subset) / len(subset), 4)}
    out = ROOT / "02_分析"
    out.mkdir(exist_ok=True)
    (out / "评测逐题结果.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "评测汇总.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
