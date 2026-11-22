"""Pruebas unitarias para src.recommender."""

import unittest
from src.data_loader import DataLoader
from src.model import MatrixFactorization
from src.recommender import Recommender


class TestRecommender(unittest.TestCase):
    """Suite de pruebas para Recommender."""

    @classmethod
    def setUpClass(cls):
        cls.dl = DataLoader()
        cls.dl.load_data()
        cls.dl.temporal_train_test_split(0.2)
        cls.dl.fit_mappings()

        cls.model = MatrixFactorization(k=10, lr=0.005, lambda_=0.02, epochs=5, random_state=42)
        train_data = cls.dl.get_train_matrix_tuples()
        cls.model.fit(train_data, len(cls.dl.user2idx), len(cls.dl.movie2idx), cls.dl.train_global_mean)

        cls.rec = Recommender(cls.model, cls.dl)

    def test_t3_2_user_history(self):
        # Known user 1
        history = self.rec.get_user_history(1)
        self.assertFalse(history.empty)
        self.assertIn("movieId", history.columns)
        self.assertIn("title", history.columns)
        self.assertIn("genres", history.columns)
        self.assertIn("rating", history.columns)
        # Check sorting: descending ratings
        ratings = history["rating"].tolist()
        self.assertEqual(ratings, sorted(ratings, reverse=True))

        # Unknown user history
        empty_hist = self.rec.get_user_history(999999)
        self.assertTrue(empty_hist.empty)

    def test_t3_3_recommend_known_user(self):
        user_id = 1
        n = 10
        recs = self.rec.recommend(user_id, n=n)
        self.assertEqual(len(recs), n)
        self.assertIn("movieId", recs.columns)
        self.assertIn("title", recs.columns)
        self.assertIn("genres", recs.columns)
        self.assertIn("predicted_rating", recs.columns)

        # Ensure no recommended movie was in user's train history
        seen_movies = self.dl.user_train_movies[user_id]
        rec_movies = set(recs["movieId"].tolist())
        self.assertEqual(len(seen_movies.intersection(rec_movies)), 0)

        # Check descending order of predicted_rating
        pred_ratings = recs["predicted_rating"].tolist()
        self.assertEqual(pred_ratings, sorted(pred_ratings, reverse=True))

    def test_t3_4_cold_start_recommendation(self):
        # Unknown user id
        unknown_uid = 888888
        recs = self.rec.recommend(unknown_uid, n=10)
        self.assertEqual(len(recs), 10)
        self.assertIn("title", recs.columns)
        self.assertTrue((recs["predicted_rating"] >= 0.5).all())
        self.assertTrue((recs["predicted_rating"] <= 5.0).all())


if __name__ == "__main__":
    unittest.main()
