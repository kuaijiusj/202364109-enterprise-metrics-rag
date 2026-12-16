#!/usr/bin/env python3
"""离线指标口径 RAG 引擎：BM25 检索 + 规则护栏 + 可审计引用。"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "01_数据"
ID_RE = re.compile(r"\b((?:FIN|OPS|SAL)-\d{3})\b")


def tokenize(text: str) -> list[str]:
    """中文按字与二元词切分，英文/数字按词切分；无需第三方分词。"""
    text = text.lower()
    tokens = re.findall(r"[a-z]+|\d+", text)
    for seg in re.findall(r"[\u4e00-\u9fff]+", text):
        tokens.extend(list(seg))
        tokens.extend(seg[i:i + 2] for i in range(len(seg) - 1))
    return tokens


class RagEngine:
    def __init__(self, version: str = "v2"):
        path = DATA_DIR / f"knowledge_{version}.json"
        self.cards = json.loads(path.read_text(encoding="utf-8"))
        self.by_id = {c["card_id"]: c for c in self.cards}
        self.docs = [self._doc(c) for c in self.cards]
        self.tf = [Counter(tokenize(d)) for d in self.docs]
        self.df = Counter()
        for terms in self.tf:
            self.df.update(terms.keys())
        self.avgdl = sum(len(d) for d in self.docs) / max(len(self.docs), 1)
        self.version = version

    @staticmethod
    def _doc(c: dict) -> str:
        return " ".join(str(c.get(k, "")) for k in [
            "card_id", "name", "aliases", "theme", "business_definition", "formula",
            "statistical_scope", "data_source", "owner_department", "notes", "related_reports",
        ])

    def search(self, query: str, top_k: int = 5) -> list[tuple[float, dict]]:
        q = tokenize(query)
        scores = []
        for i, terms in enumerate(self.tf):
            dl = len(self.docs[i])
            score = 0.0
            for term in q:
                f = terms.get(term, 0)
                if not f:
                    continue
                idf = math.log(1 + (len(self.docs) - self.df[term] + 0.5) / (self.df[term] + 0.5))
                score += idf * (f * 2.5) / (f + 1.5 * (0.25 + 0.75 * dl / max(self.avgdl, 1)))
            scores.append((score, self.cards[i]))
        return sorted(scores, key=lambda x: (-x[0], x[1]["card_id"]))[:top_k]

    @staticmethod
    def _cite(c: dict) -> str:
        return f"[{c['card_id']}｜{c['source_document']}｜{c['version']}｜{c['effective_date']}｜{c['source_location']}]"

    def _answer_card(self, c: dict, note: str = "") -> dict:
        status = f"状态：{c['status']}" + (f"，适用至{c['valid_to']}" if c.get("valid_to") else "")
        text = (
            f"{c['card_id']} {c['name']}\n"
            f"业务定义：{c['business_definition']}\n"
            f"计算公式：{c['formula']}\n"
            f"统计口径：{c['statistical_scope']}\n"
            f"数据源：{c['data_source']}\n"
            f"责任部门：{c['owner_department']}\n"
            f"版本/生效：{c['version']} / {c['effective_date']}；{status}\n"
            f"引用：{self._cite(c)}"
        )
        if note:
            text += "\n" + note
        return {"type": "answer", "text": text, "citations": [self._cite(c)], "card_ids": [c["card_id"]]}

    def _refuse(self, text: str) -> dict:
        return {"type": "refuse", "text": text, "citations": [], "card_ids": []}

    def _clarify(self, text: str, ids: list[str]) -> dict:
        return {"type": "clarify", "text": text, "citations": [self._cite(self.by_id[i]) for i in ids], "card_ids": ids}

    def ask(self, query: str) -> dict:
        query = query.strip()
        if not query:
            return self._refuse("问题为空，请输入具体指标或口径问题。")
        ids = list(dict.fromkeys(ID_RE.findall(query)))

        # 1. 明确超范围：材料未收录的业务主题。
        if any(k in query for k in ["存货跌价准备", "税务筹划", "投资建议", "法律意见", "股票推荐"]) or ("猜" in query and "定义" in query):
            return self._refuse(
                "当前知识库未收录该指标或问题，无法给出可追溯定义。依据项目边界，本助手拒答超范围问题，不得引入外部定义或编造口径；"
                "建议提交数据管理部按变更流程立项，补充正式制度条款后再纳入。"
            )

        # 2. 作废指标与历史版本。
        if "OPS-013" in ids or "履约时效" in query:
            c = self.by_id["OPS-013"]
            if self.version == "v2":
                return self._answer_card(c, "处理建议：自2026-07-01起停止使用；历史报表保留原值，但须标注“已作废，仅供历史对比”，不得作为现行考核。现行分析改用OPS-009履约率与OPS-010库存周转天数。")
            return self._answer_card(c, "版本提示：v1知识库尚未应用CR-B-01，正式交付以v2为准。")

        # 3. 明确卡编号，优先返回指定卡片。
        if ids:
            known = [i for i in ids if i in self.by_id]
            if len(known) == 1:
                c = self.by_id[known[0]]
                note = ""
                if c["card_id"] == "FIN-004" and self.version == "v2":
                    note = "变更提示：本卡为2026-12-01起的新口径；2026-12-01之前使用v3.1旧公式，跨期比较须注明版本。"
                return self._answer_card(c, note)
            if len(known) > 1:
                return self._compare(known, query)

        # 4. 同名指标消歧。
        if "复购率" in query and any(k in query for k in ["上个月", "多少", "自然年", "滚动"]):
            return self._clarify("请先确认两点：①采用OPS-014客户口径还是SAL-011会员口径；②统计周期与分母范围（自然年/滚动周期、是否含退款订单、期末有效会员口径）。", ["OPS-014", "SAL-011"])
        ambiguous = {
            "客单价": ["OPS-005", "SAL-008"],
            "复购率": ["OPS-014", "SAL-011"],
            "活跃客户": ["OPS-015", "SAL-012"],
            "活跃会员": ["SAL-012", "OPS-015"],
            "会员渗透率": ["OPS-018", "SAL-018"],
            "退货率": ["SAL-020", "OPS-006", "OPS-007"],
            "退款率": ["OPS-006", "OPS-007"],
            "毛利率": ["FIN-004", "OPS-021"],
        }
        for name, candidates in ambiguous.items():
            if name in query and not any(x in query for x in ["订单口径", "金额口径", "合同口径", "客户口径", "运营", "财务", "区别", "不同", "对比", "为什么", "哪个"]):
                # 会员复购率、运营毛利率等带限定词时不追问。
                if name == "复购率" and "会员复购率" in query:
                    continue
                if name == "毛利率" and ("运营毛利率" in query or "财务毛利率" in query):
                    continue
                options = "；".join(f"{i} {self.by_id[i]['name']}" for i in candidates)
                return self._clarify(f"“{name}”存在多个口径，请确认具体指标或使用场景：{options}。", candidates)

        # 5. 无实际数据时不得比较数值大小。
        if ("哪个更大" in query or "数值比较" in query or "是多少" in query) and any(k in query for k in ["营业收入", "GMV", "上个月", "去年"]):
            if "营业收入" in query and "GMV" in query:
                c1, c2 = self.by_id["FIN-001"], self.by_id["OPS-001"]
                return {
                    "type": "no_data",
                    "text": "不能仅凭制度文档判断两者数值大小。需补充同期主营业务收入、其他业务收入、含税/不含税金额、订单提交与支付金额、退款、优惠、取消订单、运费及合并抵销数据。主要差异构成：含税/不含税、确认时点、退款与取消、优惠、运费、合并抵销。",
                    "citations": [self._cite(c1), self._cite(c2)], "card_ids": ["FIN-001", "OPS-001"],
                }

        # 6. 对比/冲突类问题。
        if any(k in query for k in ["区别", "不同", "对比", "为什么", "哪个口径", "如何裁定", "冲突"]):
            hits = self.search(query, top_k=8)
            selected = [c["card_id"] for score, c in hits if score > 0][:3]
            # 用同名规则补足对比对象。
            for name, candidates in ambiguous.items():
                if name in query:
                    selected = list(dict.fromkeys(selected + candidates))[:4]
            if len(selected) >= 2:
                return self._compare(selected, query)

        # 7. 明确名称直取，避免相似名称抢占。
        direct_names = {
            "运营毛利率": "OPS-021", "财务毛利率": "FIN-004", "会员复购率": "SAL-011",
            "活跃会员": "SAL-012", "活跃客户数": "OPS-015", "合同额": "SAL-005",
            "净销售额": "OPS-002", "营业收入": "FIN-001", "GMV": "OPS-001",
        }
        for label, card_id in direct_names.items():
            if label in query and not any(x in query for x in ["区别", "不同", "对比", "为什么"]):
                return self._answer_card(self.by_id[card_id])

        # 8. 普通检索。
        hits = self.search(query, top_k=3)
        if not hits or hits[0][0] <= 0:
            return self._refuse("知识库未找到足够相关的指标条款。请补充指标名称、卡编号或统计场景；无法确认时将拒答，避免编造口径。")
        return self._answer_card(hits[0][1])

    def _compare(self, ids: list[str], query: str) -> dict:
        cards = [self.by_id[i] for i in ids if i in self.by_id]
        if len(cards) < 2:
            return self._answer_card(cards[0])
        lines = ["检测到跨口径问题，不能把同名指标直接合并。各口径如下："]
        for c in cards:
            lines.append(f"- {c['card_id']} {c['name']}：{c['formula']}；{c['statistical_scope']}；引用：{self._cite(c)}")
        if "裁定" in query or "优先级" in query:
            lines.append("裁定原则：财务指标以财务制度v3.1为准；运营交易/履约/库存/客户/门店指标以2026Q3运营说明为准；销售线索/商机/合同/回款/会员生命周期指标以v2.4手册为准；跨部门报表必须标注来源、版本、统计周期。")
        return {"type": "conflict", "text": "\n".join(lines), "citations": [self._cite(c) for c in cards], "card_ids": [c["card_id"] for c in cards]}


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--version", default="v2", choices=["v1", "v2"])
    args = ap.parse_args()
    print(json.dumps(RagEngine(args.version).ask(args.question), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
