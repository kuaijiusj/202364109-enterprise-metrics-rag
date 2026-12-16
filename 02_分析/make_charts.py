#!/usr/bin/env python3
"""生成报告用图：统一中文字体、150dpi、宽度1200px。"""
from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
font_path = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
if Path(font_path).exists():
    font_manager.fontManager.addfont(font_path)
    font_name = font_manager.FontProperties(fname=font_path).get_name()
else:
    font_name = "DejaVu Sans"
plt.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

summary = json.loads((OUT / "评测汇总.json").read_text(encoding="utf-8"))
cards = json.loads((ROOT / "01_数据/knowledge_v2.json").read_text(encoding="utf-8"))

# 图1：按题型的通过率。
labels = ["可回答", "需澄清", "口径冲突", "缺少数据", "超范围拒答"]
keys = ["answer", "clarify", "conflict", "no_data", "refuse"]
values = [summary["by_type"][k]["accuracy"] * 100 for k in keys]
counts = [summary["by_type"][k]["total"] for k in keys]
fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
bars = ax.bar(labels, values, color=["#2457D6", "#5B7FE0", "#E09F3E", "#7A6FA8", "#A12C2C"], width=0.62)
ax.set_ylim(0, 110)
ax.set_ylabel("通过率（%）")
ax.set_xlabel("评测题型")
ax.set_title("图1  30题评测按题型的通过率（2026-12-15，v2知识库）")
ax.grid(axis="y", linestyle="--", alpha=0.25)
for bar, value, count in zip(bars, values, counts):
    ax.text(bar.get_x() + bar.get_width()/2, value + 2, f"{value:.2f}%\n(n={count})", ha="center", va="bottom", fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "图1_按题型的通过率.png", dpi=150)
plt.close(fig)

# 图2：指标卡字段完整率。
fields = ["指标名称", "别名", "主题域", "业务定义", "计算公式", "统计口径", "数据源", "责任部门", "版本", "生效日期", "关联报表", "原文位置"]
keys2 = ["name", "aliases", "theme", "business_definition", "formula", "statistical_scope", "data_source", "owner_department", "version", "effective_date", "related_reports", "source_location"]
rates = [sum(bool(c.get(k)) for c in cards) / len(cards) * 100 for k in keys2]
fig, ax = plt.subplots(figsize=(8, 5.4), dpi=150)
bars = ax.barh(fields[::-1], rates[::-1], color="#2457D6", height=0.62)
ax.set_xlim(0, 110)
ax.set_xlabel("字段完整率（%）")
ax.set_ylabel("指标卡字段")
ax.set_title("图2  v2指标卡必填字段完整率（64张卡，2026-12-15）")
ax.grid(axis="x", linestyle="--", alpha=0.25)
for bar, value in zip(bars, rates[::-1]):
    ax.text(value + 1, bar.get_y() + bar.get_height()/2, f"{value:.2f}%", va="center", fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "图2_指标卡字段完整率.png", dpi=150)
plt.close(fig)

print("charts generated")
