# Arquitectura del Sistema Recomendador de Películas (architecture.md)

Este documento detalla la estructura técnica del proyecto, la organización modular, las interfaces públicas, el flujo de datos y las decisiones de diseño adoptadas para la implementación del sistema de recomendación por factorización de matrices.

---

## 1. Estructura de Ficheros y Directorios

```
P2/
├── Enunciat.md                  # Enunciado original de la práctica
├── spec.md                      # Especificación funcional y matemática (qué hace)
├── architecture.md              # Diseño de arquitectura y módulos (cómo se organiza)
├── tasks.md                     # Plan de tareas secuencial y verificable
├── reglesIA.md                  # Reglas de colaboración con el asistente IA
├── README.md                    # Guía de ejecución e información del proyecto
├── src/
│   ├── __init__.py              # Inicializador del paquete src
│   ├── data/
│   │   ├── movies.csv           # Catálogo de películas (movieId, title, genres)
│   │   └── ratings.csv          # Interacciones (userId, movieId, rating, timestamp)
│   ├── data_loader.py           # Ingesta, partición temporal y mapeo de identificadores
│   ├── model.py                 # Modelo MatrixFactorization con sesgos y SGD
│   ├── recommender.py           # Lógica de recomendación Top-N e historial de usuario
│   └── evaluation.py            # Cálculo de métricas: RMSE, MAE y NDCG@10
└── notebooks/
    └── recommender_demo.ipynb   # Demostración interactiva y visualizaciones
```

---

## 2. Diagrama de Flujo de Datos

```mermaid
flowchart TD
    subgraph Data Layer
        R[src/data/ratings.csv] --> DL[DataLoader]
        M[src/data/movies.csv] --> DL
        DL --> |Temporal Split| TR[Train DataFrame]
        DL --> |Temporal Split| TE[Test DataFrame]
        DL --> |Index Mapping| MAP[user2idx / movie2idx]
    end

    subgraph Model Layer
        TR --> MF[MatrixFactorization Model]
        MAP --> MF
        MF --> |SGD Training| PARAMS["Trained Parameters:\n(P, Q, b_u, b_i, mu)"]
    end

    subgraph Evaluation & Recommendation Layer
        PARAMS --> REC[Recommender]
        DL --> REC
        REC --> |Recommend| TOPN["Top-N Recommendations\n(title, genres, pred)"]
        REC --> |History| HIST["User Rated History"]

        PARAMS --> EVAL[Evaluator]
        TE --> EVAL
        MAP --> EVAL
        EVAL --> METRICS["Metrics: RMSE, MAE, NDCG@10"]
    end

    subgraph Presentation Layer
        METRICS --> NB["notebooks/recommender_demo.ipynb"]
        TOPN --> NB
        HIST --> NB
        PARAMS --> NB
    end
```

---

## 3. Módulos, Responsabilidades e Interfaces

### 3.1 Módulo `src/data_loader.py`
**Responsabilidad**: Carga los datos crudos, calcula estadísticas exploratorias, construye la partición temporal sin fuga de información (*data leakage*) y genera las estructuras de mapeo entre identificadores externos e índices internos continuos.

**Interfaz de la clase `DataLoader`**:
- `__init__(ratings_path: str = "src/data/ratings.csv", movies_path: str = "src/data/movies.csv")`:
  - Inicializa rutas y contenedores de datos.
- `load_data() -> Tuple[pd.DataFrame, pd.DataFrame]`:
  - Carga los DataFrames de ratings y movies comprobando tipos y valores nulos.
- `get_statistics() -> Dict[str, Union[int, float]]`:
  - Retorna diccionario con: `n_users`, `n_movies`, `n_ratings`, `density`, `global_mean`.
- `temporal_train_test_split(test_ratio: float = 0.2) -> Tuple[pd.DataFrame, pd.DataFrame]`:
  - Agrupa las valoraciones por `userId` y las ordena por `timestamp`.
  - El 80% más antiguo va a train y el 20% más reciente a test.
  - Asegura que cada usuario mantenga al menos 1 interacción en train.
- `fit_mappings(train_df: pd.DataFrame) -> None`:
  - Construye exclusivamente con el conjunto de entrenamiento:
    - `user2idx: Dict[int, int]` y `idx2user: Dict[int, int]`
    - `movie2idx: Dict[int, int]` y `idx2movie: Dict[int, int]`
    - `user_train_movies: Dict[int, Set[int]]` (películas vistas en train por usuario).
    - `train_global_mean: float` (media $\mu$ de train).

---

### 3.2 Módulo `src/model.py`
**Responsabilidad**: Encapsula el modelo de Factorización de Matrices con sesgos, el algoritmo de optimización SGD implementado vectorialmente con NumPy, la función de predicción acotada y los mecanismos de arranque en frío.

**Interfaz de la clase `MatrixFactorization`**:
- `__init__(k: int = 20, lr: float = 0.005, lambda_: float = 0.02, epochs: int = 20, random_state: int = 42)`:
  - Configura hiperparámetros y semilla determinista.
- `fit(train_data: np.ndarray, n_users: int, n_movies: int, global_mean: float) -> List[float]`:
  - Recibe array estructurado con tuplas `(u_idx, i_idx, rating)`.
  - Inicializa matrices latentes $P \sim \mathcal{N}(0, 0.1, (n_users, k))$ y $Q \sim \mathcal{N}(0, 0.1, (n_movies, k))$.
  - Inicializa sesgos $b_u = \mathbf{0}$, $b_i = \mathbf{0}$, $\mu = \text{global\_mean}$.
  - Itera durante `epochs` épocas: mezcla las valoraciones (*shuffle*), actualiza parámetros vía SGD analítico y registra el MSE de entrenamiento. Retorna la lista de pérdidas históricas por época.
- `predict_pair(u_idx: Optional[int], i_idx: Optional[int]) -> float`:
  - Computa $\hat{r}_{ui} = \mu + b_u + b_i + \mathbf{p}_u \cdot \mathbf{q}_i$.
  - Si `u_idx` o `i_idx` es `None` (no observado en train), recurre al sesgo disponible o $\mu$.
  - Acota el resultado estrictamente a $[0.5, 5.0]$.
- `predict_batch(u_indices: np.ndarray, i_indices: np.ndarray) -> np.ndarray`:
  - Vectoriza la predicción sobre pares de índices para acelerar la inferencia en conjuntos grandes.

---

### 3.3 Módulo `src/recommender.py`
**Responsabilidad**: Orquestar las consultas de alto nivel de usuario. Filtra películas ya consumidas, evalúa candidatos y enriquece la salida con metadatos legibles (`title`, `genres`).

**Interfaz de la clase `Recommender`**:
- `__init__(model: MatrixFactorization, data_loader: DataLoader)`:
  - Almacena referencias al modelo entrenado y al cargador de datos.
- `recommend(user_id: int, n: int = 10) -> pd.DataFrame`:
  - Obtiene el índice interno del usuario.
  - Extrae el conjunto de películas no vistas por el usuario en el conjunto de entrenamiento.
  - Predice la puntuación para cada candidata.
  - Retorna DataFrame con las $N$ mejores ordenadas descendentemente: columnas `movieId`, `title`, `genres`, `predicted_rating`.
  - Si el usuario no existe en train, aplica la estrategia de arranque en frío recomendando las películas con mayor valoración media o popularidad global.
- `get_user_history(user_id: int) -> pd.DataFrame`:
  - Retorna las películas valoradas por el usuario en el conjunto de entrenamiento, ordenadas por su valoración real descendente (y por fecha), con `movieId`, `title`, `genres`, `rating`, `timestamp`.

---

### 3.4 Módulo `src/evaluation.py`
**Responsabilidad**: Computar las métricas de evaluación sobre el conjunto de test temporal: precisión numérica (RMSE y MAE) y calidad de ránkings (NDCG@10).

**Interfaz de la clase `Evaluator`**:
- `__init__(model: MatrixFactorization, data_loader: DataLoader)`:
  - Inicializa el evaluador con el modelo y el data loader con sus mapeos.
- `evaluate_predictions(test_df: pd.DataFrame) -> Dict[str, float]`:
  - Calcula predicciones para todas las filas del conjunto de test (usando fallbacks para cold-start).
  - Retorna `{"RMSE": rmse_val, "MAE": mae_val}`.
- `compute_ndcg_at_k(test_df: pd.DataFrame, k: int = 10) -> float`:
  - Para cada usuario presente en test:
    - Recupera las películas valoradas en test y sus valoraciones reales ($rel_j = r_{ui}$).
    - Ordena las películas según las predicciones del modelo.
    - Calcula $\text{DCG}@k = \sum_{j=1}^{\min(k, m)} \frac{2^{rel_j} - 1}{\log_2(j + 1)}$.
    - Calcula el ordenamiento ideal (ordenando las valoraciones de test descendentemente) para obtener $\text{IDCG}@k$.
    - $\text{NDCG}@k = \frac{\text{DCG}@k}{\text{IDCG}@k}$ (si $\text{IDCG} = 0$, retorna 1.0).
  - Retorna la media aritmética de NDCG@k de todos los usuarios de test evaluados.
- `evaluate_all(test_df: pd.DataFrame, k: int = 10) -> Dict[str, float]`:
  - Ejecuta y consolida en un diccionario: RMSE, MAE y NDCG@10.

---

## 4. Decisiones de Diseño y Justificaciones

### 4.1 Indexación Entera Densa (0 a $N-1$)
- **Problema**: Los `userId` y `movieId` de MovieLens no son consecutivos y presentan discontinuidades.
- **Decisión**: Se implementa un mapeo bidireccional mediante diccionarios Python (`user2idx`, `idx2user`, `movie2idx`, `idx2movie`).
- **Justificación**: Permite utilizar matrices contiguas NumPy de tamaño $N_u \times k$ y $N_i \times k$, logrando acceso indexado en memoria en tiempo constante $O(1)$ sin desperdiciar memoria.

### 4.2 Derivación Analítica del Gradiente vs. Diferenciación Automática
- **Problema**: El conjunto de entrenamiento contiene ~80.000 valoraciones. En 20 épocas, se ejecutan $1.600.000$ actualizaciones de gradiente.
- **Decisión**: Se utiliza la derivación analítica manual con operaciones NumPy puras.
- **Justificación**:
  - Para $e_{ui} = r_{ui} - \hat{r}_{ui}$:
    $$\frac{\partial L_{ui}}{\partial b_u} = -2 e_{ui} + 2 \lambda b_u \implies b_u \leftarrow b_u + \gamma (e_{ui} - \lambda b_u)$$
    $$\frac{\partial L_{ui}}{\partial b_i} = -2 e_{ui} + 2 \lambda b_i \implies b_i \leftarrow b_i + \gamma (e_{ui} - \lambda b_i)$$
    $$\frac{\partial L_{ui}}{\partial \mathbf{p}_u} = -2 e_{ui} \mathbf{q}_i + 2 \lambda \mathbf{p}_u \implies \mathbf{p}_u \leftarrow \mathbf{p}_u + \gamma (e_{ui} \mathbf{q}_i - \lambda \mathbf{p}_u)$$
    $$\frac{\partial L_{ui}}{\partial \mathbf{q}_i} = -2 e_{ui} \mathbf{p}_u + 2 \lambda \mathbf{q}_i \implies \mathbf{q}_i \leftarrow \mathbf{q}_i + \gamma (e_{ui} \mathbf{p}_u - \lambda \mathbf{q}_i)$$
  - Construir un grafo computacional con `autograd` en cada paso escalar dentro de bucles Python tardaría minutos y consumiría memoria innecesaria. La derivación analítica vectorizada en NumPy tarda menos de 1 segundo por época, es exacta y didácticamente explicable.

### 4.3 Partición Temporal sin Fuga de Información (*Temporal Causal Split*)
- **Problema**: En sistemas recomendadores en producción, el modelo siempre predice el futuro con base en el pasado. Una partición puramente aleatoria (K-fold o random split) introduce *data leakage* (usar valoraciones del futuro para predecir valoraciones pasadas del mismo usuario).
- **Decisión**: Para cada usuario se ordenan sus registros cronológicamente (`timestamp`). El primer 80% va a train y el último 20% a test.
- **Justificación**: Simula de forma realista el escenario de producción. Además, garantiza que las estructuras de mapeo, la media global $\mu$ y el filtrado de películas vistas se aprenden estrictamente del pasado (train).

### 4.4 Tratamiento Sistemático del Arranque en Frío (*Cold-Start*)
- **Problema**: En el conjunto de test o durante la recomendación pueden aparecer usuarios o películas sin historial previo en train.
- **Decisión**: Esquema de retroceso escalonado (*fallback hierarchy*):
  - Usuario e ítem conocidos: $\hat{r}_{ui} = \mu + b_u + b_i + \mathbf{p}_u \cdot \mathbf{q}_i$
  - Usuario nuevo, ítem conocido: $\hat{r}_{ui} = \mu + b_i$
  - Usuario conocido, ítem nuevo: $\hat{r}_{ui} = \mu + b_u$
  - Ambos desconocidos: $\hat{r}_{ui} = \mu$
  - En cualquier caso: $\hat{r}_{ui} \leftarrow \min(\max(\hat{r}_{ui}, 0.5), 5.0)$
- **Recomendación para usuario nuevo**: Retornar el Top-N de películas con mejor valoración bayesiana o mayor número de valoraciones en el catálogo de entrenamiento.
