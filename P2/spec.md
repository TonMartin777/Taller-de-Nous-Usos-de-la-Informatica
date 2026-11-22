# Especificación del Sistema Recomendador de Películas (spec.md)

## 1. Visión General y Objetivos
El objetivo del proyecto es construir un sistema de recomendación de películas personalizado basado en **Factorización de Matrices (Matrix Factorization - MF)** con sesgos, entrenado con el conjunto de datos MovieLens Small.

El sistema debe ser capaz de:
- Aprender representaciones latentes de usuarios y películas junto con sus respectivos sesgos sistemáticos.
- Predecir la valoración que un usuario daría a una película que aún no ha visto, acotada al rango legal de valoraciones.
- Generar una lista personalizada de las $N$ mejores recomendaciones para cualquier usuario, filtrando los elementos ya vistos.
- Evaluar el rendimiento predictivo y de ordenamiento sobre un conjunto de prueba temporalmente desacoplado mediante métricas estándar de la industria (RMSE, MAE y NDCG@10).
- Gestionar de forma robusta situaciones de arranque en frío (*cold-start*), valores fuera de rango y casos extremos.

---

## 2. Especificación de los Datos

### 2.1 Fuentes de Entrada
Los datos se encuentran en dos ficheros estructurados en formato CSV:

1. **`ratings.csv`**:
   - Contiene las interacciones históricas de los usuarios.
   - Columnas:
     - `userId` (entero): Identificador único del usuario (no contiguo).
     - `movieId` (entero): Identificador único de la película (no contiguo).
     - `rating` (decimal): Valoración asignada, en el rango $[0.5, 5.0]$ en incrementos discretos de $0.5$.
     - `timestamp` (entero): Marca temporal Unix (segundos desde 01/01/1970).
   - Volumen: aproximadamente 100.800 registros de 610 usuarios sobre 9.742 películas.

2. **`movies.csv`**:
   - Contiene los metadatos de catálogo.
   - Columnas:
     - `movieId` (entero): Identificador de la película.
     - `title` (cadena de texto): Título oficial con el año de lanzamiento entre paréntesis.
     - `genres` (cadena de texto): Lista de géneros cinematográficos concatenados por barras verticales `|` (ej. `Action|Drama`).

### 2.2 Características Estructurales
- **Dispersión extrema**: De las $610 \times 9.742 \approx 5.942.620$ interacciones posibles, solo existen alrededor de 100.800 valoraciones observadas (densidad aproximada del $1.7\%$).
- **No contigüidad**: Los identificadores de usuarios y películas presentan saltos, por lo que el sistema debe realizar una correspondencia biunívoca con índices matriciales densos continuos.

---

## 3. Formulación Matemática del Modelo

### 3.1 Ecuación de Predicción
La valoración predicha $\hat{r}_{ui}$ del usuario $u$ para la película $i$ se descompone en efectos basales (sesgos) y la afinidad de factores latentes:

$$\hat{r}_{ui} = \mu + b_u + b_i + \mathbf{p}_u \cdot \mathbf{q}_i = \mu + b_u + b_i + \sum_{f=1}^{k} p_{uf} \, q_{if}$$

Donde:
- $\mu \in \mathbb{R}$: Media global de todas las valoraciones observadas en el conjunto de entrenamiento.
- $b_u \in \mathbb{R}$: Sesgo del usuario $u$ (desviación general de un usuario a puntuar de manera más generosa o estricta que la media).
- $b_i \in \mathbb{R}$: Sesgo de la película $i$ (tendencia global de una película a ser mejor o peor valorada que el promedio).
- $\mathbf{p}_u \in \mathbb{R}^k$: Vector de factores latentes del usuario $u$.
- $\mathbf{q}_i \in \mathbb{R}^k$: Vector de factores latentes de la película $i$.
- $k \in \mathbb{N}$: Dimensión del espacio latente.

### 3.2 Función de Pérdida Regularizada
Para evitar el sobreajuste (*overfitting*) provocado por la alta dispersión, se optimiza el error cuadrático con regularización de Tikhonov ($L_2$):

$$L = \sum_{(u,i) \in R_{\text{train}}} (r_{ui} - \hat{r}_{ui})^2 + \lambda \left( \|\mathbf{p}_u\|_2^2 + \|\mathbf{q}_i\|_2^2 + b_u^2 + b_i^2 \right)$$

Donde $\lambda \ge 0$ es el hiperparámetro de penalización de norma $L_2$.

### 3.3 Proceso de Optimización (SGD)
El modelo se entrena iterando mediante Descenso de Gradiente Estocástico (SGD):
- Para cada interacción observada $(u, i, r_{ui})$, se calcula el error residual $e_{ui} = r_{ui} - \hat{r}_{ui}$.
- Se actualizan los parámetros en dirección opuesta al gradiente respecto a la pérdida individual con tasa de aprendizaje $\gamma$ (`lr`):
  - $b_u \leftarrow b_u + \gamma (e_{ui} - \lambda b_u)$
  - $b_i \leftarrow b_i + \gamma (e_{ui} - \lambda b_i)$
  - $\mathbf{p}_u \leftarrow \mathbf{p}_u + \gamma (e_{ui} \mathbf{q}_i - \lambda \mathbf{p}_u)$
  - $\mathbf{q}_i \leftarrow \mathbf{q}_i + \gamma (e_{ui} \mathbf{p}_u - \lambda \mathbf{q}_i)$
- En cada época de entrenamiento, el orden de las valoraciones debe mezclarse aleatoriamente (*shuffle*) para garantizar la estocasticidad y convergencia del gradiente.

### 3.4 Hiperparámetros de Referencia
| Hiperparámetro | Notación | Significado | Valor por Defecto |
| :--- | :---: | :--- | :---: |
| `k` | $k$ | Número de dimensiones de los factores latentes | $20$ |
| `lr` | $\gamma$ | Tasa de aprendizaje (*learning rate*) | $0.005$ |
| `lambda_` | $\lambda$ | Coeficiente de regularización $L_2$ | $0.02$ |
| `epochs` | $E$ | Número de pasadas completas sobre el conjunto de entrenamiento | $20$ |

---

## 4. Requisitos Funcionales

### RF-1: Ingesta, Validación y Mapeo de Datos
- Cargar y validar los ficheros `ratings.csv` y `movies.csv`.
- Crear estructuras de correspondencia bidireccional entre los identificadores originales (`userId`, `movieId`) e índices matriciales continuos $[0, N_u-1]$ y $[0, N_i-1]$.
- Calcular y exponer estadísticas descriptivas del conjunto: número total de usuarios, películas, valoraciones, media global y densidad de la matriz.

### RF-2: Partición Temporal Train/Test (Causal Split)
- Para evitar la fuga de información hacia el pasado (*data leakage*):
  - Las valoraciones de cada usuario individual se ordenan cronológicamente según su `timestamp`.
  - El $80\%$ más antiguo se asigna al conjunto de entrenamiento (*train*).
  - El $20\%$ más reciente se asigna al conjunto de prueba (*test*).
  - Regla de conservación: Cada usuario debe conservar al menos 1 valoración en el conjunto de entrenamiento.
- **Aislamiento de información**:
  - Toda métrica, media global $\mu$, índice de mapeo y lista de películas vistas se debe construir **exclusivamente a partir del conjunto de entrenamiento**.
  - Los hiperparámetros no deben ajustarse observando el conjunto de prueba.

### RF-3: Entrenamiento y Monitorización
- Inicializar adecuadamente los vectores latentes (valores aleatorios pequeños con media 0 y varianza acotada) y los sesgos en 0.
- Ejecutar el bucle de optimización por SGD calculando y almacenando el error cuadrático medio de entrenamiento (MSE de train) al final de cada época para permitir la visualización de la curva de aprendizaje.

### RF-4: Predicción Acotada
- Dados un usuario $u$ y una película $i$, calcular la valoración predicha $\hat{r}_{ui}$.
- **Acotación**: La predicción final debe truncarse estrictamente al intervalo legal de valoraciones $[0.5, 5.0]$.

### RF-5: Recomendación Top-N Personalizada
- Dado un `userId` conocido y un número entero $N \ge 1$:
  - Identificar todas las películas del catálogo que el usuario **no ha valorado** en el conjunto de entrenamiento.
  - Predecir la valoración para cada película candidata no vista.
  - Ordenar las películas de forma decreciente según la valoración predicha.
  - Retornar las $N$ mejores películas incluyendo: `movieId`, `title`, `genres` y `predicted_rating`.

### RF-6: Consulta de Historial de Usuario
- Dado un `userId`, retornar el listado de películas que dicho usuario ha valorado históricamente en el entrenamiento, acompañadas de su título, géneros y valoración real, ordenadas de mayor a menor puntuación (y por timestamp secundario).

### RF-7: Evaluación Cuantitativa
El sistema debe calcular las siguientes métricas sobre el conjunto de prueba:
1. **RMSE (Root Mean Squared Error)**:
   $$\text{RMSE} = \sqrt{\frac{1}{|R_{\text{test}}|} \sum_{(u,i) \in R_{\text{test}}} (r_{ui} - \hat{r}_{ui})^2}$$
2. **MAE (Mean Absolute Error)**:
   $$\text{MAE} = \frac{1}{|R_{\text{test}}|} \sum_{(u,i) \in R_{\text{test}}} |r_{ui} - \hat{r}_{ui}|$$
3. **NDCG@10 (Normalized Discounted Cumulative Gain en el top 10)**:
   - Medido para cada usuario en el conjunto de prueba utilizando su valoración real como valor de relevancia ($rel_j = r_{ui}$).
   - Se ordenan las películas evaluadas por el usuario en el test según la predicción del modelo y se calcula el $\text{DCG}@10$:
     $$\text{DCG}@10 = \sum_{j=1}^{\min(10, |R_{\text{test}, u}|)} \frac{2^{rel_j} - 1}{\log_2(j + 1)} \quad \text{o formulación lineal} \quad \sum_{j=1}^{10} \frac{rel_j}{\log_2(j + 1)}$$
   - Se calcula el $\text{IDCG}@10$ ordenando las valoraciones de test de forma ideal (de mayor a menor relevancia real).
   - $\text{NDCG}@10 = \frac{\text{DCG}@10}{\text{IDCG}@10}$.
   - Se promedia el NDCG@10 entre todos los usuarios elegibles del conjunto de test.

---

## 5. Casos Extremos y Robustez (*Cold Start* y Límites)

1. **Usuario desconocido (Cold-Start de Usuario)**:
   - Si se solicita predecir o evaluar para un usuario que no figuraba en el entrenamiento: al carecer de $b_u$ y $\mathbf{p}_u$, la predicción se degrada de forma controlada a $\mu + b_i$ (si la película es conocida) o $\mu$ (si la película también es desconocida).
   - Para recomendaciones a un nuevo usuario, se ofrece un *fallback* consistente en las películas más populares o con mayor puntuación media global.
2. **Película desconocida (Cold-Start de Película)**:
   - Si se solicita predecir para una película no observada en el entrenamiento: al carecer de $b_i$ y $\mathbf{q}_i$, la predicción recae en $\mu + b_u$ (si el usuario es conocido) o $\mu$.
3. **Predicciones numéricas fuera de rango**:
   - Toda predicción cruda $\hat{r} < 0.5$ se satura a $0.5$.
   - Toda predicción cruda $\hat{r} > 5.0$ se satura a $5.0$.
4. **Usuario sin candidatos para recomendar**:
   - Si un usuario ya ha valorado todas las películas existentes en el catálogo de entrenamiento, el recomendador no debe fallar; retornará una lista vacía acompañada de un aviso explícito.
5. **Evaluación de NDCG con pocos ítems en test**:
   - Si un usuario tiene menos de 10 valoraciones en test, el IDCG se calcula sobre el total de elementos disponibles ($|R_{\text{test}, u}|$). Si $\text{IDCG} = 0$ (todas las valoraciones reales son 0, improbable en MovieLens donde el mínimo es 0.5), el NDCG se fija en 1.0 o se excluye documentadamente.

---

## 6. Requisitos del Cuaderno Demostrativo (Jupyter Notebook)
El cuaderno demostrativo (`notebooks/recommender_demo.ipynb`) debe estructurarse obligatoriamente en el siguiente orden secuencial:
1. **Carga de datos**: Muestra de las primeras filas de `ratings.csv` y `movies.csv`.
2. **Estadísticas globales**: Muestra del número de usuarios, películas, total de valoraciones y cálculo explícito de la densidad de la matriz.
3. **Partición temporal Train/Test**: Reporte de tamaños resultantes y visualización de la distribución de valoraciones en ambos subconjuntos.
4. **Entrenamiento del modelo**: Ejecución del entrenamiento con los hiperparámetros por defecto ($k=20, lr=0.005, \lambda=0.02, epochs=20$), visualizando el progreso por época.
5. **Curva de aprendizaje**: Gráfico con la evolución del MSE de entrenamiento a lo largo de las 20 épocas.
6. **Evaluación completa**: Cálculo y tabla de resultados sobre el conjunto de test para RMSE, MAE y NDCG@10.
7. **Ejemplos de predicción**: Comparativa tabular entre valor real y predicción para 5 pares arbitrarios (usuario, película) del test.
8. **Recomendaciones personalizadas**: Generación del Top-10 de recomendaciones para 3 usuarios distintos, en tablas legibles con título, géneros y nota predicha.
9. **Historial de usuario**: Visualización del historial de películas valoradas por uno de los usuarios analizados.

---

## 7. Criterios de Aceptación Cuantitativos y Cualitativos
El proyecto se dará por completado y apto para evaluación cuando satisfaga:
1. **Integridad de datos**: Carga correcta y mapeo bidireccional exhaustivo de los dos ficheros provistos.
2. **Convergencia del entrenamiento**: La curva de MSE de entrenamiento debe mostrar un descenso consistente y suave a través de las épocas.
3. **Precisión numérica en Test**:
   - $\text{RMSE} < 0.95$ en el conjunto de test.
   - $\text{MAE} \approx 0.67$ en el conjunto de test.
4. **Ránquing coherente**: NDCG@10 correctamente calculado y representativo de la calidad de ordenamiento.
5. **Generación de recomendaciones válidas**: Para cualquier `userId` conocido, el sistema devuelve $N$ películas que no ha valorado previamente, formateadas con su metadata.
6. **Reproducibilidad y Ejecución limpia**: El notebook debe poder ejecutarse íntegramente de principio a fin sin errores (*Restart & Run All*).
7. **Conformidad técnica**: Ninguna librería no autorizada debe ser importada; cumplimiento de PEP 8 y documentación modular exhaustiva.
