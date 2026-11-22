"""Módulo del sistema recomendador de películas e historial de usuario."""

from typing import Optional, Set
import numpy as np
import pandas as pd
from src.data_loader import DataLoader
from src.model import MatrixFactorization


class Recommender:
    """Generador de recomendaciones personalizadas y consulta de historial."""

    def __init__(self, model: MatrixFactorization, data_loader: DataLoader) -> None:
        """Inicializa el recomendador con el modelo entrenado y el DataLoader.

        Args:
            model: Instancia ajustada de MatrixFactorization.
            data_loader: Instancia de DataLoader con mapeos generados y movies_df.
        """
        self.model = model
        self.data_loader = data_loader

        if self.data_loader.movies_df is None:
            raise RuntimeError("DataLoader debe tener cargado movies_df.")

        # Tabla de búsqueda rápida para metadatos de películas (movieId -> title, genres)
        self.movies_meta = self.data_loader.movies_df.drop_duplicates(
            subset=["movieId"]
        ).set_index("movieId")[["title", "genres"]]

        # Precalcular popularidad global en train para cold-start (Top películas)
        self._popular_movies_cache: Optional[pd.DataFrame] = None

    def _get_cold_start_recommendations(self, n: int = 10) -> pd.DataFrame:
        """Genera recomendaciones no personalizadas para usuarios nuevos (cold-start).

        Calcula las películas de train con mayor puntuación media (con un mínimo de
        valoraciones como filtro de soporte bayesiano/popularidad).

        Args:
            n: Número de recomendaciones.

        Returns:
            pd.DataFrame con movieId, title, genres y predicted_rating (media).
        """
        if self._popular_movies_cache is None:
            train_df = self.data_loader.train_df
            if train_df is None:
                raise RuntimeError("No se dispone de train_df en DataLoader.")

            # Filtrar películas con al menos 10 valoraciones y mayor media
            agg = train_df.groupby("movieId")["rating"].agg(["count", "mean"])
            min_ratings = 10 if (agg["count"] >= 10).sum() >= n else 1
            qualified = agg[agg["count"] >= min_ratings].sort_values(
                by=["mean", "count"], ascending=False
            )

            results = []
            for mid, row in qualified.iterrows():
                title = self.movies_meta.loc[mid, "title"] if mid in self.movies_meta.index else "Desconocida"
                genres = self.movies_meta.loc[mid, "genres"] if mid in self.movies_meta.index else "None"
                results.append({
                    "movieId": int(mid),
                    "title": title,
                    "genres": genres,
                    "predicted_rating": round(float(row["mean"]), 2),
                })
            self._popular_movies_cache = pd.DataFrame(results)

        return self._popular_movies_cache.head(n).copy()

    def get_user_history(self, user_id: int) -> pd.DataFrame:
        """Consulta el historial de películas valoradas por un usuario en train.

        Args:
            user_id: Identificador original del usuario.

        Returns:
            pd.DataFrame con columnas: movieId, title, genres, rating, timestamp.
            Ordenado de mayor a menor valoración (y por timestamp decreciente).
        """
        train_df = self.data_loader.train_df
        if train_df is None:
            raise RuntimeError("DataLoader no contiene train_df.")

        user_ratings = train_df[train_df["userId"] == user_id].copy()
        if user_ratings.empty:
            return pd.DataFrame(
                columns=["movieId", "title", "genres", "rating", "timestamp"]
            )

        # Unir con metadatos
        user_ratings = user_ratings.merge(
            self.data_loader.movies_df[["movieId", "title", "genres"]],
            on="movieId",
            how="left",
        )

        # Ordenar por valoración descendente y fecha descendente
        user_ratings = user_ratings.sort_values(
            by=["rating", "timestamp"], ascending=[False, False]
        ).reset_index(drop=True)

        return user_ratings[["movieId", "title", "genres", "rating", "timestamp"]]

    def recommend(self, user_id: int, n: int = 10) -> pd.DataFrame:
        """Genera el Top-N de películas recomendadas no valoradas por el usuario.

        Args:
            user_id: Identificador original del usuario.
            n: Número de recomendaciones deseadas.

        Returns:
            pd.DataFrame con movieId, title, genres y predicted_rating.
        """
        # Caso de usuario desconocido (Cold-Start de usuario)
        if user_id not in self.data_loader.user2idx:
            return self._get_cold_start_recommendations(n)

        u_idx = self.data_loader.user2idx[user_id]
        seen_movies = self.data_loader.user_train_movies.get(user_id, set())

        # Obtener todas las películas del catálogo que el usuario NO ha valorado
        all_movies = self.data_loader.movies_df["movieId"].unique()
        candidate_movies = [mid for mid in all_movies if mid not in seen_movies]

        if not candidate_movies:
            # Caso extremo: el usuario ya ha valorado todo el catálogo disponible
            return pd.DataFrame(
                columns=["movieId", "title", "genres", "predicted_rating"]
            )

        # Predecir puntuación para cada candidata
        candidates_with_idx = []
        cold_candidates = []

        for mid in candidate_movies:
            if mid in self.data_loader.movie2idx:
                candidates_with_idx.append((mid, self.data_loader.movie2idx[mid]))
            else:
                cold_candidates.append(mid)

        predictions = []

        # Predicción vectorizada para películas candidatas conocidas en train
        if candidates_with_idx:
            mids, i_indices = zip(*candidates_with_idx)
            u_indices = np.full(len(i_indices), u_idx, dtype=np.int64)
            preds = self.model.predict_batch(u_indices, np.array(i_indices, dtype=np.int64))

            for mid, pred in zip(mids, preds):
                predictions.append((mid, float(pred)))

        # Fallback para películas candidatas que nunca se vieron en train (cold-start ítem)
        for mid in cold_candidates:
            pred = self.model.predict_pair(u_idx, None)
            predictions.append((mid, pred))

        # Ordenar por valoración predicha descendente
        predictions.sort(key=lambda x: x[1], reverse=True)
        top_candidates = predictions[:n]

        # Enriquecer con metadatos
        records = []
        for mid, pred in top_candidates:
            title = self.movies_meta.loc[mid, "title"] if mid in self.movies_meta.index else "Desconocida"
            genres = self.movies_meta.loc[mid, "genres"] if mid in self.movies_meta.index else "None"
            records.append({
                "movieId": mid,
                "title": title,
                "genres": genres,
                "predicted_rating": round(pred, 2),
            })

        return pd.DataFrame(records)
