"""Módulo del modelo de Factorización de Matrices (Matrix Factorization) con sesgos y SGD."""

from typing import List, Optional, Tuple, Union
import numpy as np


class MatrixFactorization:
    """Modelo de recomendación por factorización de matrices con sesgos basales.

    Predicción:
        r_hat(u, i) = mu + b_u + b_i + p_u . q_i

    Optimización mediante SGD minimizando la pérdida regularizada L2:
        L = sum (r_ui - r_hat_ui)^2 + lambda_ * (||p_u||^2 + ||q_i||^2 + b_u^2 + b_i^2)
    """

    def __init__(
        self,
        k: int = 20,
        lr: float = 0.005,
        lambda_: float = 0.02,
        epochs: int = 20,
        random_state: int = 42,
    ) -> None:
        """Inicializa los hiperparámetros del modelo.

        Args:
            k: Número de factores latentes.
            lr: Tasa de aprendizaje (learning rate, gamma).
            lambda_: Factor de regularización L2.
            epochs: Número de épocas de entrenamiento.
            random_state: Semilla aleatoria para reproducibilidad.
        """
        self.k = k
        self.lr = lr
        self.lambda_ = lambda_
        self.epochs = epochs
        self.random_state = random_state

        self.mu: float = 0.0
        self.b_u: Optional[np.ndarray] = None
        self.b_i: Optional[np.ndarray] = None
        self.P: Optional[np.ndarray] = None
        self.Q: Optional[np.ndarray] = None

        self.n_users: int = 0
        self.n_movies: int = 0
        self.loss_history: List[float] = []

    def fit(
        self,
        train_data: np.ndarray,
        n_users: int,
        n_movies: int,
        global_mean: Optional[float] = None,
    ) -> List[float]:
        """Entrena el modelo usando Descenso de Gradiente Estocástico (SGD).

        Args:
            train_data: Array NumPy con filas (u_idx, i_idx, rating).
            n_users: Número de usuarios distintos en entrenamiento.
            n_movies: Número de películas distintas en entrenamiento.
            global_mean: Media global precalculada en train. Si es None, se calcula
                a partir de train_data.

        Returns:
            Lista con el historial del MSE de entrenamiento al final de cada época.
        """
        rng = np.random.default_rng(self.random_state)

        self.n_users = n_users
        self.n_movies = n_movies

        if global_mean is not None:
            self.mu = float(global_mean)
        else:
            self.mu = float(np.mean(train_data[:, 2]))

        # Inicialización de parámetros
        # Sesgos inicializados en cero
        self.b_u = np.zeros(self.n_users, dtype=np.float64)
        self.b_i = np.zeros(self.n_movies, dtype=np.float64)

        # Factores latentes con distribución normal centrada en 0 y escala pequeña
        self.P = rng.normal(0.0, 0.1, size=(self.n_users, self.k)).astype(np.float64)
        self.Q = rng.normal(0.0, 0.1, size=(self.n_movies, self.k)).astype(np.float64)

        u_indices = train_data[:, 0].astype(np.int64)
        i_indices = train_data[:, 1].astype(np.int64)
        ratings = train_data[:, 2].astype(np.float64)
        n_samples = len(ratings)

        self.loss_history = []

        # Bucle de entrenamiento por épocas
        for epoch in range(self.epochs):
            # Barajar las muestras en cada época para SGD
            perm = rng.permutation(n_samples)
            shuffled_u = u_indices[perm]
            shuffled_i = i_indices[perm]
            shuffled_r = ratings[perm]

            # Actualización iterativa muestra a muestra
            for idx in range(n_samples):
                u = shuffled_u[idx]
                i = shuffled_i[idx]
                r = shuffled_r[idx]

                # Predicción cruda sin truncar para el cálculo del gradiente
                pred = self.mu + self.b_u[u] + self.b_i[i] + np.dot(self.P[u], self.Q[i])
                err = r - pred

                # Actualizaciones de gradiente analítico
                self.b_u[u] += self.lr * (err - self.lambda_ * self.b_u[u])
                self.b_i[i] += self.lr * (err - self.lambda_ * self.b_i[i])

                p_u_old = self.P[u].copy()
                self.P[u] += self.lr * (err * self.Q[i] - self.lambda_ * self.P[u])
                self.Q[i] += self.lr * (err * p_u_old - self.lambda_ * self.Q[i])

            # Calcular MSE de entrenamiento de la época
            epoch_preds = self.predict_batch_raw(u_indices, i_indices)
            epoch_mse = float(np.mean((ratings - epoch_preds) ** 2))
            self.loss_history.append(epoch_mse)

        return self.loss_history

    def predict_pair_raw(
        self, u_idx: Optional[int], i_idx: Optional[int]
    ) -> float:
        """Calcula la predicción cruda sin acotamiento, con soporte de fallback.

        Args:
            u_idx: Índice interno del usuario o None si es desconocido.
            i_idx: Índice interno de la película o None si es desconocida.

        Returns:
            Valor decimal predicho sin saturación.
        """
        user_known = (
            u_idx is not None
            and self.b_u is not None
            and 0 <= u_idx < self.n_users
        )
        movie_known = (
            i_idx is not None
            and self.b_i is not None
            and 0 <= i_idx < self.n_movies
        )

        pred = self.mu
        if user_known:
            pred += self.b_u[u_idx]
        if movie_known:
            pred += self.b_i[i_idx]
        if user_known and movie_known:
            pred += float(np.dot(self.P[u_idx], self.Q[i_idx]))

        return pred

    def predict_pair(
        self, u_idx: Optional[int], i_idx: Optional[int]
    ) -> float:
        """Calcula la predicción acotada al intervalo legal [0.5, 5.0].

        Args:
            u_idx: Índice interno del usuario o None.
            i_idx: Índice interno de la película o None.

        Returns:
            Valor de valoración predicha truncado a [0.5, 5.0].
        """
        raw_pred = self.predict_pair_raw(u_idx, i_idx)
        return float(np.clip(raw_pred, 0.5, 5.0))

    def predict_batch_raw(
        self, u_indices: np.ndarray, i_indices: np.ndarray
    ) -> np.ndarray:
        """Inferencia vectorizada cruda sobre arrays de índices válidos.

        Args:
            u_indices: Array de índices de usuarios (deben ser válidos).
            i_indices: Array de índices de películas (deben ser válidos).

        Returns:
            Array de predicciones crudas.
        """
        if self.b_u is None or self.b_i is None or self.P is None or self.Q is None:
            raise RuntimeError("El modelo debe ser entrenado antes de inferir.")

        dot_prod = np.sum(self.P[u_indices] * self.Q[i_indices], axis=1)
        return self.mu + self.b_u[u_indices] + self.b_i[i_indices] + dot_prod

    def predict_batch(
        self, u_indices: np.ndarray, i_indices: np.ndarray
    ) -> np.ndarray:
        """Inferencia vectorizada acotada al intervalo [0.5, 5.0].

        Args:
            u_indices: Array de índices de usuarios.
            i_indices: Array de índices de películas.

        Returns:
            Array de predicciones acotadas a [0.5, 5.0].
        """
        raw_preds = self.predict_batch_raw(u_indices, i_indices)
        return np.clip(raw_preds, 0.5, 5.0)
