#!/usr/bin/env python3
"""最小回归测试：python3 test_engine.py。"""
import unittest
from rag_engine import RagEngine


class EngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = RagEngine("v2")

    def test_card_count(self):
        self.assertEqual(len(self.engine.cards), 64)

    def test_explicit_id_and_citation(self):
        r = self.engine.ask("FIN-004 毛利率怎么算？")
        self.assertEqual(r["type"], "answer")
        self.assertEqual(r["card_ids"], ["FIN-004"])
        self.assertTrue(r["citations"])

    def test_ambiguity(self):
        r = self.engine.ask("客单价有哪些口径？")
        self.assertEqual(r["type"], "clarify")
        self.assertEqual(set(r["card_ids"]), {"OPS-005", "SAL-008"})

    def test_obsolete(self):
        r = self.engine.ask("履约时效还能用吗？")
        self.assertEqual(r["card_ids"], ["OPS-013"])
        self.assertIn("已作废", r["text"])

    def test_refusal(self):
        r = self.engine.ask("什么是存货跌价准备？")
        self.assertEqual(r["type"], "refuse")
        self.assertIn("拒答", r["text"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
