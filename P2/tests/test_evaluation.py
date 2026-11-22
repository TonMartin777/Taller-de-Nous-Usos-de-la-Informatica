"""Pruebas unitarias para src.evaluation."""

import unittest
import numpy as np
from src.evaluation import (
    compute_rmse,
    compute_mae,
    compute_dcg_at_k,
    compute_user_ndcg_at_k,
)


class TestEvaluation(unittest.TestCase):
    """Suite de pruebas para métricas de evaluación."""

    def test_rmse_and_mae(self):
        y_true = np.array([3.0, 4.0, 5.0, 2.0])
        y_pred = np.array([3.0, 3.0, 4.0, 3.0])

        # diffs: [0, 1, 1, -1]
        # squared diffs: [0, 1, 1, 1] -> mean = 3/4 = 0.75 -> sqrt = sqrt(0.75) ≈ 0.8660
        # abs diffs: [0, 1, 1, 1] -> mean = 0.75
        self.assertAlmostEqual(compute_rmse(y_true, y_pred), np.sqrt(0.75), places=5)
        self.assertAlmostEqual(compute_mae(y_true, y_pred), 0.75, places=5)

    def test_ndcg_at_k(self):
        # Perfect ordering
        actual = [5.0, 4.0, 3.0, 2.0]
        predicted = [4.8, 4.1, 3.2, 1.9]
        ndcg_perfect = compute_user_ndcg_at_k(actual, predicted, k=4)
        self.assertAlmostEqual(ndcg_perfect, 1.0, places=5)

        # Inverted ordering
        inverted_preds = [1.0, 2.0, 3.0, 4.0]
        ndcg_inverted = compute_user_ndcg_at_k(actual, inverted_preds, k=4)
        self.assertLess(ndcg_inverted, 1.0)
        self.assertGreater(ndcg_inverted, 0.0)


if __name__ == "__main__":
    unittest.main()
