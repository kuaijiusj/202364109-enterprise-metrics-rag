#!/usr/bin/env python3
"""从原始DOCX重建知识库、分析结果、评测和图表。"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def run(*args):
    print("+", " ".join(str(a) for a in args))
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)

run(sys.executable, ROOT/"03_应用/rag_app/build_knowledge.py", "--source-dir", ROOT/"01_数据/原始文档", "--output-dir", ROOT/"01_数据")
run(sys.executable, ROOT/"02_分析/build_analysis.py")
run(sys.executable, ROOT/"03_应用/rag_app/evaluate.py")
run(sys.executable, ROOT/"02_分析/make_charts.py")
run(sys.executable, ROOT/"03_应用/rag_app/test_engine.py")
print("全部重建与测试完成。")
