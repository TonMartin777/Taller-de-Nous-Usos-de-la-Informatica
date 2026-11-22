"""Módulo para la carga, preprocesamiento y partición temporal de datos."""

import os
from typing import Dict, Optional, Set, Tuple, Union
import numpy as np
import pandas as pd


class DataLoader:
    """Cargador de datos y gestor de partición y mapeo de índices."""

    def __init__(
        self,
        ratings_path: str = "src/data/ratings.csv",
        movies_path: str = "src/data/movies.csv",
    ) -> None:
        """Inicializa las rutas a los ficheros de datos y estructuras internas.

        Args:
            ratings_path: Ruta al fichero ratings.csv.
            movies_path: Ruta al fichero movies.csv.
        """
        # Resolución inteligente de rutas para ejecución desde root o notebooks/
        if not os.path.exists(ratings_path) and os.path.exists(os.path.join("..", ratings_path)):
            ratings_path = os.path.join("..", ratings_path)
        if not os.path.exists(movies_path) and os.path.exists(os.path.join("..", movies_path)):
            movies_path = os.path.join("..", movies_path)

        self.ratings_path = ratings_path
        self.movies_path = movies_path

        self.ratings_df: Optional[pd.DataFrame] = None
        self.movies_df: Optional[pd.DataFrame] = None
        self.train_df: Optional[pd.DataFrame] = None
        self.test_df: Optional[pd.DataFrame] = None

        # Mapeos calculados exclusivamente sobre train
        self.user2idx: Dict[int, int] = {}
        self.idx2user: Dict[int, int] = {}
        self.movie2idx: Dict[int, int] = {}
        self.idx2movie: Dict[int, int] = {}
        self.user_train_movies: Dict[int, Set[int]] = {}
        self.train_global_mean: float = 0.0

    def load_data(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Carga y valida los ficheros ratings.csv y movies.csv.

        Returns:
            Tupla (ratings_df, movies_df).

        Raises:
            FileNotFoundError: Si alguno de los ficheros no existe.
            ValueError: Si faltan columnas requeridas o los datos son inválidos.
        """
        if not os.path.exists(self.ratings_path):
            raise FileNotFoundError(f"No se encontró el fichero: {self.ratings_path}")
        if not os.path.exists(self.movies_path):
            raise FileNotFoundError(f"No se encontró el fichero: {self.movies_path}")

        # Cargar ratings.csv
        ratings = pd.read_csv(self.ratings_path)
        required_rating_cols = {"userId", "movieId", "rating", "timestamp"}
        if not required_rating_cols.issubset(ratings.columns):
            raise ValueError(
                f"ratings.csv debe contener las columnas: {required_rating_cols}"
            )

        # Cargar movies.csv
        movies = pd.read_csv(self.movies_path)
        required_movie_cols = {"movieId", "title", "genres"}
        if not required_movie_cols.issubset(movies.columns):
            raise ValueError(
                f"movies.csv debe contener las columnas: {required_movie_cols}"
            )

        # Validaciones de integridad y tipos
        ratings["userId"] = ratings["userId"].astype(int)
        ratings["movieId"] = ratings["movieId"].astype(int)
        ratings["rating"] = ratings["rating"].astype(float)
        ratings["timestamp"] = ratings["timestamp"].astype(int)

        movies["movieId"] = movies["movieId"].astype(int)
        movies["title"] = movies["title"].astype(str)
        movies["genres"] = movies["genres"].astype(str)

        if ratings.isnull().any().any():
            raise ValueError("ratings.csv contiene valores nulos no permitidos.")
        if movies[["movieId", "title"]].isnull().any().any():
            raise ValueError("movies.csv contiene valores nulos en movieId o title.")

        if not ratings["rating"].between(0.5, 5.0).all():
            raise ValueError("Existen valoraciones fuera del rango legal [0.5, 5.0].")

        self.ratings_df = ratings
        self.movies_df = movies
        return ratings, movies

    def get_statistics(self) -> Dict[str, Union[int, float]]:
        """Calcula estadísticas exploratorias del dataset cargado.

        Returns:
            Diccionario con n_users, n_movies, n_ratings, density y global_mean.

        Raises:
            RuntimeError: Si los datos aún no han sido cargados con load_data().
        """
        if self.ratings_df is None or self.movies_df is None:
            raise RuntimeError("Debe llamar a load_data() antes de calcular estadísticas.")

        n_users = int(self.ratings_df["userId"].nunique())
        n_movies = int(self.movies_df["movieId"].nunique())
        n_ratings = int(len(self.ratings_df))
        total_possible = n_users * n_movies
        density = float(n_ratings / total_possible) if total_possible > 0 else 0.0
        global_mean = float(self.ratings_df["rating"].mean())

        return {
            "n_users": n_users,
            "n_movies": n_movies,
            "n_ratings": n_ratings,
            "density": density,
            "global_mean": global_mean,
        }

    def temporal_train_test_split(
        self, test_ratio: float = 0.2
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Realiza la partición temporal 80/20 por usuario según timestamp.

        Para cada usuario, las valoraciones se ordenan cronológicamente.
        El porcentaje (1 - test_ratio) más antiguo se asigna a train y el
        test_ratio más reciente a test, asegurando que cada usuario mantenga
        al menos 1 valoración en train.

        Args:
            test_ratio: Proporción de valoraciones más recientes para test.

        Returns:
            Tupla (train_df, test_df).

        Raises:
            RuntimeError: Si los datos no han sido cargados previamente.
            ValueError: Si test_ratio no se encuentra en (0.0, 1.0).
        """
        if self.ratings_df is None:
            raise RuntimeError("Debe llamar a load_data() antes de la partición.")
        if not (0.0 < test_ratio < 1.0):
            raise ValueError("test_ratio debe estar entre 0.0 y 1.0 exclusivo.")

        train_indices_list = []
        test_indices_list = []

        # Ordenar por userId y timestamp (y por índice para orden estable)
        sorted_ratings = self.ratings_df.sort_values(
            by=["userId", "timestamp"]
        ).reset_index()

        for _, group in sorted_ratings.groupby("userId", sort=False):
            orig_indices = group["index"].values
            n = len(orig_indices)
            n_test = int(round(n * test_ratio))
            # Garantizar al menos 1 valoración en train
            if n_test >= n:
                n_test = max(0, n - 1)
            n_train = n - n_test

            train_indices_list.extend(orig_indices[:n_train])
            if n_test > 0:
                test_indices_list.extend(orig_indices[n_train:])

        self.train_df = (
            self.ratings_df.loc[train_indices_list]
            .sort_values(by=["userId", "timestamp"])
            .reset_index(drop=True)
        )
        self.test_df = (
            self.ratings_df.loc[test_indices_list]
            .sort_values(by=["userId", "timestamp"])
            .reset_index(drop=True)
        )

        return self.train_df, self.test_df

    def fit_mappings(self, train_df: Optional[pd.DataFrame] = None) -> None:
        """Construye mapeos densos de identificadores a índices continuos [0, N-1].

        Todas las estructuras y la media global se calculan EXCLUSIVAMENTE
        a partir del conjunto de entrenamiento proporcionado.

        Args:
            train_df: DataFrame con las interacciones de entrenamiento. Si es None,
                se utiliza self.train_df generado por temporal_train_test_split.

        Raises:
            ValueError: Si train_df es None y no se ha generado previamente.
        """
        if train_df is not None:
            self.train_df = train_df
        elif self.train_df is None:
            raise ValueError(
                "train_df no proporcionado y no existe partición generada."
            )

        unique_users = sorted(self.train_df["userId"].unique())
        self.user2idx = {uid: idx for idx, uid in enumerate(unique_users)}
        self.idx2user = {idx: uid for uid, idx in self.user2idx.items()}

        unique_movies = sorted(self.train_df["movieId"].unique())
        self.movie2idx = {mid: idx for idx, mid in enumerate(unique_movies)}
        self.idx2movie = {idx: mid for mid, idx in self.movie2idx.items()}

        self.train_global_mean = float(self.train_df["rating"].mean())

        # Construir historial de películas vistas en entrenamiento por usuario
        self.user_train_movies = (
            self.train_df.groupby("userId")["movieId"].apply(set).to_dict()
        )

    def get_train_matrix_tuples(self) -> np.ndarray:
        """Convierte las valoraciones de train en un array NumPy (u_idx, i_idx, rating).

        Returns:
            np.ndarray de tamaño (N, 3) con tipos (int, int, float) apto para SGD.

        Raises:
            RuntimeError: Si los mapeos no han sido generados mediante fit_mappings().
        """
        if not self.user2idx or not self.movie2idx or self.train_df is None:
            raise RuntimeError("Debe llamar a fit_mappings() antes de obtener la matriz.")

        u_indices = self.train_df["userId"].map(self.user2idx).values
        i_indices = self.train_df["movieId"].map(self.movie2idx).values
        ratings = self.train_df["rating"].values

        return np.column_stack([u_indices, i_indices, ratings])
