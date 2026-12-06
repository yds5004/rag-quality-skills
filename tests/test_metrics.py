import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "rag-regression-check", "scripts"))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "rag-relevance-judging", "scripts"))

import metrics  # noqa: E402
from agreement import cohen_kappa  # noqa: E402


class MetricTests(unittest.TestCase):
    labels = {"a": 3, "b": 2, "c": 0, "d": 1}

    def test_recall(self):
        self.assertEqual(metrics.recall_at_k(["a", "c", "b"], self.labels, 2), 0.5)
        self.assertEqual(metrics.recall_at_k(["a", "c", "b"], self.labels, 3), 1.0)
        self.assertIsNone(metrics.recall_at_k(["x"], {"x": 0}, 10))

    def test_mrr(self):
        self.assertEqual(metrics.mrr_at_k(["c", "b"], self.labels, 10), 0.5)
        self.assertEqual(metrics.mrr_at_k(["c", "d"], self.labels, 10), 0.0)

    def test_ndcg_perfect_and_partial(self):
        self.assertAlmostEqual(metrics.ndcg_at_k(["a", "b", "d", "c"], self.labels, 4), 1.0)
        swapped = metrics.ndcg_at_k(["b", "a", "d", "c"], self.labels, 4)
        self.assertTrue(0 < swapped < 1)
        dcg = 3 / math.log2(2) + 7 / math.log2(3) + 1 / math.log2(4)
        idcg = 7 / math.log2(2) + 3 / math.log2(3) + 1 / math.log2(4)
        self.assertAlmostEqual(swapped, dcg / idcg)

    def test_unjudged_counts_as_zero(self):
        self.assertLess(metrics.ndcg_at_k(["x", "a"], self.labels, 2), metrics.ndcg_at_k(["a", "x"], self.labels, 2))

    def test_randomization(self):
        self.assertEqual(metrics.randomization_test([0.0, 0.0]), 1.0)
        self.assertLess(metrics.randomization_test([0.2] * 30), 0.01)

    def test_kappa(self):
        self.assertAlmostEqual(cohen_kappa([0, 1, 2, 3], [0, 1, 2, 3]), 1.0)
        self.assertAlmostEqual(cohen_kappa([0, 0, 1, 1], [1, 1, 0, 0]), -1.0)


if __name__ == "__main__":
    unittest.main()
