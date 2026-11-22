"""Pruebas unitarias para src.data_loader."""

import unittest
from src.data_loader import DataLoader


class TestDataLoader(unittest.TestCase):
    """Suite de pruebas para verificar DataLoader."""

    @classmethod
    def setUpClass(cls):
        cls.loader = DataLoader()
        cls.ratings, cls.movies = cls.loader.load_data()
        cls.loader.temporal_train_test_split(0.2)

    def test_load_data(self):
        self.assertIsNotNone(self.ratings)
        self.assertIsNotNone(self.movies)
        self.assertEqual(len(self.ratings), 100836)
        self.assertEqual(len(self.movies), 9742)
        self.assertTrue(self.ratings["rating"].between(0.5, 5.0).all())

    def test_statistics(self):
        stats = self.loader.get_statistics()
        self.assertEqual(stats["n_users"], 610)
        self.assertEqual(stats["n_movies"], 9742)
        self.assertEqual(stats["n_ratings"], 100836)
        self.assertAlmostEqual(stats["density"], 0.016968, places=4)
        self.assertAlmostEqual(stats["global_mean"], 3.50155, places=4)

    def test_temporal_split(self):
        train, test = self.loader.temporal_train_test_split(0.2)
        self.assertEqual(len(train) + len(test), 100836)
        self.assertEqual(train["userId"].nunique(), 610)

        # Verificar causalidad temporal (no data leakage) en una muestra representativa
        for uid in train["userId"].unique()[:100]:
            u_train = train[train["userId"] == uid]
            u_test = test[test["userId"] == uid]
            if len(u_test) > 0:
                self.assertLessEqual(u_train["timestamp"].max(), u_test["timestamp"].min())

    def test_mappings(self):
        self.loader.fit_mappings()
        self.assertEqual(len(self.loader.user2idx), 610)
        self.assertEqual(len(self.loader.idx2user), 610)
        self.assertTrue(all(0 <= idx < 610 for idx in self.loader.user2idx.values()))

        tuples = self.loader.get_train_matrix_tuples()
        self.assertEqual(tuples.shape[0], len(self.loader.train_df))
        self.assertEqual(tuples.shape[1], 3)


if __name__ == "__main__":
    unittest.main()
