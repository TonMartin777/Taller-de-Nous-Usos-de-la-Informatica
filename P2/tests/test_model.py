"""Pruebas unitarias para src.model (MatrixFactorization)."""

import unittest
import numpy as np
from src.model import MatrixFactorization


class TestMatrixFactorization(unittest.TestCase):
    """Suite de pruebas para MatrixFactorization."""

    def test_t2_1_initialization(self):
        model = MatrixFactorization(k=10, lr=0.01, lambda_=0.05, epochs=5, random_state=123)
        self.assertEqual(model.k, 10)
        self.assertEqual(model.lr, 0.01)
        self.assertEqual(model.lambda_, 0.05)
        self.assertEqual(model.epochs, 5)
        self.assertEqual(model.random_state, 123)
        self.assertIsNone(model.P)
        self.assertIsNone(model.Q)

    def test_t2_2_predict_and_cold_start(self):
        model = MatrixFactorization(k=4, epochs=1)
        # Mocking small fitted parameters
        model.n_users = 3
        model.n_movies = 3
        model.mu = 3.5
        model.b_u = np.array([0.5, -0.5, 0.0])
        model.b_i = np.array([0.2, -0.2, 0.0])
        model.P = np.zeros((3, 4))
        model.Q = np.zeros((3, 4))

        # Known user & item
        self.assertAlmostEqual(model.predict_pair(0, 0), 4.2)
        # Cold start: unknown user, known item
        self.assertAlmostEqual(model.predict_pair(None, 0), 3.7)
        # Cold start: known user, unknown item
        self.assertAlmostEqual(model.predict_pair(0, None), 4.0)
        # Cold start: both unknown
        self.assertAlmostEqual(model.predict_pair(None, None), 3.5)

        # Clipping test
        model.b_u[0] = 5.0
        model.b_i[0] = 5.0
        self.assertEqual(model.predict_pair(0, 0), 5.0)  # Capped at 5.0
        model.b_u[1] = -10.0
        self.assertEqual(model.predict_pair(1, 1), 0.5)  # Floor at 0.5

    def test_t2_3_and_t2_4_fit_and_batch_predict(self):
        # Synthetic dataset with 5 users and 5 items
        data = np.array([
            [0, 0, 4.0],
            [0, 1, 5.0],
            [1, 1, 4.5],
            [2, 2, 2.0],
            [3, 3, 3.5],
            [4, 4, 1.0],
        ])
        model = MatrixFactorization(k=5, lr=0.01, lambda_=0.01, epochs=15, random_state=42)
        losses = model.fit(data, n_users=5, n_movies=5, global_mean=3.33)
        self.assertEqual(len(losses), 15)
        # Check that loss decreases from beginning to end
        self.assertLess(losses[-1], losses[0])

        # Test predict_batch vs predict_pair
        u_arr = np.array([0, 1, 2])
        i_arr = np.array([0, 1, 2])
        batch_preds = model.predict_batch(u_arr, i_arr)
        pair_preds = np.array([model.predict_pair(u, i) for u, i in zip(u_arr, i_arr)])
        np.testing.assert_allclose(batch_preds, pair_preds, atol=1e-7)


if __name__ == "__main__":
    unittest.main()
