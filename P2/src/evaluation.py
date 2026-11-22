"""Módulo de evaluación cuantitativa del sistema de recomendación."""

from typing import Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd
from src.data_loader import DataLoader
from src.model import MatrixFactorization


def compute_rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Calcula el Error Cuadrático Medio Raíz (RMSE).

    Args:
        y_true: Vector con valores reales observados.
        y_pred: Vector con valores predichos.

    Returns:
        Valor de RMSE como float.
    """
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def compute_mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Calcula el Error Absoluto Medio (MAE).

    Args:
        y_true: Vector con valores reales observados.
        y_pred: Vector con valores predichos.

    Returns:
        Valor de MAE como float.
    """
    return float(np.mean(np.abs(y_true - y_pred)))


def compute_dcg_at_k(relevances: List[float], k: int = 10, method: str = "exp") -> float:
    """Calcula el Discounted Cumulative Gain en el rango k (DCG@k).

    Args:
        relevances: Lista de valores de relevancia ordenados según el ránquing.
        k: Profundidad del ránquing.
        method: "exp" para (2^rel - 1) / log2(j+1), o "linear" para rel / log2(j+1).

    Returns:
        Valor de DCG@k.
    """
    rel = np.array(relevances[:k], dtype=np.float64)
    if len(rel) == 0:
        return 0.0

    discounts = np.log2(np.arange(2, len(rel) + 2))
    if method == "exp":
        gains = (2.0 ** rel) - 1.0
    else:
        gains = rel

    return float(np.sum(gains / discounts))


def compute_user_ndcg_at_k(
    actual_ratings: List[float],
    predicted_ratings: List[float],
    k: int = 10,
    method: str = "exp",
) -> float:
    """Calcula el NDCG@k para un usuario individual.

    Args:
        actual_ratings: Lista de valoraciones reales en test.
        predicted_ratings: Lista de valoraciones predichas por el modelo.
        k: Profundidad del corte.
        method: Formulación de ganancia ('exp' o 'linear').

    Returns:
        Valor normalizado entre 0.0 y 1.0.
    """
    if len(actual_ratings) == 0 or len(predicted_ratings) == 0:
        return 0.0

    # Ordenar las valoraciones reales según la predicción del modelo (orden descendente)
    model_order = np.argsort(predicted_ratings)[::-1]
    ranked_actual = [actual_ratings[idx] for idx in model_order]
    dcg = compute_dcg_at_k(ranked_actual, k=k, method=method)

    # Orden ideal: ordenar las valoraciones reales directamente de mayor a menor
    ideal_order = np.sort(actual_ratings)[::-1]
    idcg = compute_dcg_at_k(ideal_order.tolist(), k=k, method=method)

    if idcg <= 0.0:
        return 1.0 if dcg <= 0.0 else 0.0

    return float(dcg / idcg)


class Evaluator:
    """Evaluador de modelos de recomendación sobre particiones de test."""

    def __init__(self, model: MatrixFactorization, data_loader: DataLoader) -> None:
        """Inicializa el evaluador con el modelo y el data loader.

        Args:
            model: Modelo entrenado MatrixFactorization.
            data_loader: DataLoader con mappings y particiones.
        """
        self.model = model
        self.data_loader = data_loader

    def predict_test_set(
        self, test_df: Optional[pd.DataFrame] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Genera predicciones acotadas para todo el conjunto de test.

        Aplica automáticamente fallback en casos de cold-start (usuarios o
        películas presentes en test que no formaron parte de train).

        Args:
            test_df: DataFrame con las filas de test (userId, movieId, rating).
                Si es None, usa self.data_loader.test_df.

        Returns:
            Tupla (y_true, y_pred) con arrays NumPy de tamaño (|test|,).
        """
        df = test_df if test_df is not None else self.data_loader.test_df
        if df is None:
            raise RuntimeError("No se dispone de conjunto de test para evaluar.")

        y_true = df["rating"].values.astype(np.float64)
        y_pred = np.empty(len(df), dtype=np.float64)

        user2idx = self.data_loader.user2idx
        movie2idx = self.data_loader.movie2idx

        # Procesar eficientemente cada fila
        # Usamos predict_pair que gestiona adecuadamente u_idx o i_idx None
        for idx, row in enumerate(df[["userId", "movieId"]].itertuples(index=False)):
            u_id, m_id = row
            u_idx = user2idx.get(u_id, None)
            i_idx = movie2idx.get(m_id, None)
            y_pred[idx] = self.model.predict_pair(u_idx, i_idx)

        return y_true, y_pred

    def evaluate_predictions(
        self, test_df: Optional[pd.DataFrame] = None
    ) -> Dict[str, float]:
        """Calcula las métricas de predicción RMSE y MAE sobre test.

        Args:
            test_df: DataFrame de test opcional.

        Returns:
            Diccionario con "RMSE" y "MAE".
        """
        y_true, y_pred = self.predict_test_set(test_df)
        return {
            "RMSE": compute_rmse(y_true, y_pred),
            "MAE": compute_mae(y_true, y_pred),
        }

    def evaluate_ndcg(
        self,
        test_df: Optional[pd.DataFrame] = None,
        k: int = 10,
        method: str = "exp",
    ) -> float:
        """Calcula el NDCG@k promedio entre todos los usuarios del test set.

        Args:
            test_df: DataFrame de test opcional.
            k: Tamaño de la lista de evaluación (por defecto 10).
            method: Formulación de ganancia ('exp' o 'linear').

        Returns:
            Valor promedio de NDCG@k.
        """
        df = test_df if test_df is not None else self.data_loader.test_df
        if df is None:
            raise RuntimeError("No se dispone de conjunto de test.")

        user2idx = self.data_loader.user2idx
        movie2idx = self.data_loader.movie2idx

        user_ndcgs = []

        for uid, group in df.groupby("userId"):
            if len(group) == 0:
                continue

            actual = group["rating"].tolist()
            u_idx = user2idx.get(uid, None)
            preds = [
                self.model.predict_pair(u_idx, movie2idx.get(mid, None))
                for mid in group["movieId"]
            ]

            ndcg_u = compute_user_ndcg_at_k(actual, preds, k=k, method=method)
            user_ndcgs.append(ndcg_u)

        return float(np.mean(user_ndcgs)) if user_ndcgs else 0.0

    def evaluate_all(
        self,
        test_df: Optional[pd.DataFrame] = None,
        k: int = 10,
    ) -> Dict[str, float]:
        """Calcula todas las métricas requeridas: RMSE, MAE y NDCG@10.

        Args:
            test_df: DataFrame de test opcional.
            k: Tamaño de corte para NDCG (por defecto 10).

        Returns:
            Diccionario con {"RMSE": ..., "MAE": ..., "NDCG@10": ...}.
        """
        metrics = self.evaluate_predictions(test_df)
        ndcg_key = f"NDCG@{k}"
        metrics[ndcg_key] = self.evaluate_ndcg(test_df, k=k)
        return metrics
