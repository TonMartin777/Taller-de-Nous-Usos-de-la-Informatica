# Plan de Tareas del Proyecto (tasks.md)

Este documento contiene la lista secuencial de tareas individuales, atómicas y verificables para la implementación del sistema recomendador guiado por especificaciones. Cada tarea debe completarse y verificarse de forma individual antes de marcarla como realizada `[x]` y avanzar a la siguiente.

---

## Fase 1: Ingesta, Preprocesamiento y Partición Temporal (`src/data_loader.py`)

- [x] **T1.1: Inicializar estructura del paquete `src/`**
  - **Descripción**: Crear `src/__init__.py` y verificar que los ficheros de datos `src/data/ratings.csv` y `src/data/movies.csv` estén accesibles.
  - **Verificación**: Comprobar mediante importación en Python que el paquete `src` es reconocible y que ambos CSV existen en la ruta esperada.

- [x] **T1.2: Implementar carga y validación de datos (`DataLoader.load_data`)**
  - **Descripción**: Leer `ratings.csv` y `movies.csv` mediante `pandas`, comprobar tipos de columnas (`userId`, `movieId`, `rating`, `timestamp`, `title`, `genres`), ausencia de nulos y rangos de rating válidos.
  - **Verificación**: Cargar ambos DataFrames y verificar `shape`, columnas y tipos esperados con assertions.

- [x] **T1.3: Implementar cálculo de estadísticas descriptivas (`DataLoader.get_statistics`)**
  - **Descripción**: Calcular número único de usuarios, número de películas, total de valoraciones, media global preliminar y densidad de la matriz dispersa ($\frac{|R|}{N_u \times N_i}$).
  - **Verificación**: Comparar las estadísticas obtenidas con los órdenes de magnitud del dataset MovieLens Small (~610 usuarios, ~9.742 películas, ~100.800 ratings, ~1.7% densidad).

- [x] **T1.4: Implementar partición temporal por usuario (`DataLoader.temporal_train_test_split`)**
  - **Descripción**: Para cada usuario, ordenar sus valoraciones por `timestamp`. Asignar el 80% más antiguo a train y el 20% más reciente a test, garantizando que cada usuario tenga al menos 1 valoración en train.
  - **Verificación**: Comprobar que ningún usuario queda huérfano en train, que para cada usuario el timestamp máximo de train es menor o igual al mínimo de test, y que la proporción global se aproxima a 80/20.

- [x] **T1.5: Construir mapeos de identificadores a índices continuos (`DataLoader.fit_mappings`)**
  - **Descripción**: Generar diccionarios `user2idx`, `idx2user`, `movie2idx`, `idx2movie`, la media global $\mu_{train}$, y el conjunto de películas vistas por usuario, usando **exclusivamente** el conjunto de entrenamiento para evitar fuga de información (*data leakage*).
  - **Verificación**: Verificar que los índices generados son densos y continuos de $0$ a $N-1$, y que $\mu_{train}$ se calcula únicamente sobre las filas de train.

- [x] **T1.6: Verificación integral y pruebas unitarias de `data_loader.py`**
  - **Descripción**: Ejecutar un script de prueba que verifique el flujo completo de `DataLoader` (carga, partición, mapeos y ausencia de fuga de datos).
  - **Verificación**: Test unitario automatizado sin fallos ni excepciones.

---

## Fase 2: Modelo de Factorización de Matrices y SGD (`src/model.py`)

- [x] **T2.1: Inicialización de la clase `MatrixFactorization`**
  - **Descripción**: Definir constructor con hiperparámetros ($k=20, lr=0.005, \lambda=0.02, epochs=20, random\_state=42$) y almacenamiento para matrices de factores latentes $P, Q$ y vectores de sesgo $b_u, b_i, \mu$.
  - **Verificación**: Instanciar la clase y verificar que los atributos de configuración se inicializan con los valores por defecto especificados.

- [x] **T2.2: Implementar predicción individual con acotación y fallback (`predict_pair`)**
  - **Descripción**: Calcular $\hat{r}_{ui} = \mu + b_u + b_i + \mathbf{p}_u \cdot \mathbf{q}_i$. Gestionar casos de usuarios o películas no vistos en train recurriendo al sesgo disponible o $\mu$, y acotar la salida a $[0.5, 5.0]$.
  - **Verificación**: Probar predicciones simuladas para usuario/ítem conocidos, casos de cold-start (usuario desconocido, ítem desconocido, ambos desconocidos) y verificar que los resultados respetan el rango $[0.5, 5.0]$.

- [x] **T2.3: Implementar entrenamiento por SGD (`fit`)**
  - **Descripción**: Implementar el bucle de optimización con barajado aleatorio de valoraciones en cada época (*shuffle*), cálculo del residuo $e_{ui} = r_{ui} - \hat{r}_{ui}$, actualización analítica de parámetros ($b_u, b_i, \mathbf{p}_u, \mathbf{q}_i$) y cálculo del MSE de entrenamiento al finalizar cada época.
  - **Verificación**: Entrenar sobre un subconjunto sintético o reducido y verificar que la pérdida disminuye de forma monótona y consistente tras cada época.

- [x] **T2.4: Implementar inferencia en lote (`predict_batch`)**
  - **Descripción**: Método para predecir eficientemente las valoraciones sobre pares de índices dados como arrays de NumPy, aprovechando operaciones vectorizadas.
  - **Verificación**: Comparar el resultado de `predict_batch` con iteraciones sucesivas de `predict_pair` asegurando igualdad numérica exacta.

- [x] **T2.5: Verificación integral de `model.py` con el conjunto de entrenamiento de MovieLens**
  - **Descripción**: Ejecutar `fit` con los hiperparámetros por defecto sobre el 80% de train real de MovieLens Small y registrar los 20 valores de MSE.
  - **Verificación**: Comprobar que la pérdida disminuye suavemente en las 20 épocas y que la ejecución es rápida (pocos segundos con NumPy).

---

## Fase 3: Módulo de Recomendación e Historial (`src/recommender.py`)

- [x] **T3.1: Inicialización de la clase `Recommender`**
  - **Descripción**: Crear la clase `Recommender` que encapsula el modelo entrenado `MatrixFactorization` y la instancia de `DataLoader`.
  - **Verificación**: Instanciar la clase y comprobar el acceso a las estructuras y metadatos necesarios.

- [x] **T3.2: Implementar consulta de historial de usuario (`get_user_history`)**
  - **Descripción**: Extraer todas las valoraciones históricas del usuario presentes en el conjunto de entrenamiento, uniendo con títulos y géneros de `movies.csv`, ordenadas por puntuación real decreciente.
  - **Verificación**: Consultar el historial para un `userId` conocido y comprobar que las columnas son `movieId`, `title`, `genres`, `rating`, `timestamp` y el orden es correcto.

- [x] **T3.3: Implementar recomendación Top-N personalizada (`recommend`)**
  - **Descripción**: Para un `userId` conocido, obtener todas las películas no valoradas en train, predecir sus notas con el modelo, ordenar descendentemente y retornar las $N$ mejores con `movieId`, `title`, `genres` y `predicted_rating`.
  - **Verificación**: Comprobar para varios usuarios que ninguna película recomendada fue valorada en train y que las valoraciones predichas están en $[0.5, 5.0]$ ordenadas de mayor a menor.

- [x] **T3.4: Implementar gestión de arranque en frío en recomendaciones**
  - **Descripción**: Manejar usuarios nuevos (no presentes en train) devolviendo las películas más populares o con mayor puntuación media global, y usuarios que hayan valorado todo el catálogo.
  - **Verificación**: Invocar `recommend` con un `userId` inexistente (ej. -999) y validar que retorna el fallback esperado sin lanzar excepciones.

- [x] **T3.5: Verificación integral de `recommender.py`**
  - **Descripción**: Script de prueba que valide recomendaciones e historiales para múltiples perfiles de usuario.
  - **Verificación**: Test superado con salidas coherentes.

---

## Fase 4: Módulo de Evaluación (`src/evaluation.py`)

- [x] **T4.1: Implementar métricas de error de predicción (`compute_rmse` y `compute_mae`)**
  - **Descripción**: Funciones puras con NumPy para calcular el error cuadrático medio raíz (RMSE) y el error absoluto medio (MAE) entre vectores de valores reales y predicciones acotadas.
  - **Verificación**: Test unitario con valores sintéticos de prueba con resultado analíticamente comprobado.

- [x] **T4.2: Implementar métrica de ránquing NDCG@10 (`compute_ndcg_at_k`)**
  - **Descripción**: Para cada usuario en test, ordenar las películas de test por la predicción del modelo, calcular DCG@10 ponderando la valoración real ($rel_j = r_{ui}$), calcular IDCG@10 ideal y promediar NDCG@10 entre los usuarios evaluables.
  - **Verificación**: Test con un usuario simulado donde las predicciones son perfectas ($\text{NDCG}=1.0$) y donde el orden está invertido ($\text{NDCG} < 1.0$).

- [x] **T4.3: Implementar evaluación global sobre el conjunto de test (`Evaluator.evaluate_all`)**
  - **Descripción**: Orquestar la predicción sobre todo el test set (con gestión adecuada de cold-start) y computar en una sola llamada el diccionario con RMSE, MAE y NDCG@10.
  - **Verificación**: Ejecutar la evaluación completa sobre el test de MovieLens. Comprobar que RMSE < 0.95 y MAE ≈ 0.67.

- [x] **T4.4: Verificación integral de `evaluation.py`**
  - **Descripción**: Script de validación que asegure la reproducibilidad y robustez de las métricas.
  - **Verificación**: Informe numérico obtenido conforme a los criterios de aceptación.

---

## Fase 5: Cuaderno Demostrativo Interactivo (`notebooks/recommender_demo.ipynb`)

- [x] **T5.1: Creación del cuaderno y configuración inicial**
  - **Descripción**: Crear `notebooks/recommender_demo.ipynb` con imports requeridos (`numpy`, `pandas`, `matplotlib`, módulos de `src`) e inicialización de estilos visuales.
  - **Verificación**: Ejecutar celda de imports sin errores.

- [x] **T5.2: Desarrollar Sección 1 (Carga de datos) y Sección 2 (Estadísticas y densidad)**
  - **Descripción**: Mostrar primeras filas de `ratings.csv` y `movies.csv`, presentar tabla resumen de estadísticas y cálculo explícito de la densidad de la matriz.
  - **Verificación**: Salidas tabulares renderizadas limpiamente.

- [x] **T5.3: Desarrollar Sección 3 (Partición temporal)**
  - **Descripción**: Ejecutar la partición temporal, reportar tamaños de train y test, y graficar la distribución de valoraciones en ambos conjuntos con matplotlib.
  - **Verificación**: Histogramas de distribución visibles y coherentes.

- [x] **T5.4: Desarrollar Sección 4 (Entrenamiento) y Sección 5 (Curva de aprendizaje)**
  - **Descripción**: Ejecutar el entrenamiento con los hiperparámetros por defecto mostrando el progreso por época y graficar la curva del MSE de entrenamiento decreciente.
  - **Verificación**: Gráfico de pérdida decreciente renderizado en el notebook.

- [x] **T5.5: Desarrollar Sección 6 (Evaluación) y Sección 7 (Ejemplos de predicción)**
  - **Descripción**: Mostrar tabla de métricas (RMSE, MAE, NDCG@10) y presentar tabla comparativa de 5 pares (usuario, película) comparando nota real vs predicha.
  - **Verificación**: Valores numéricos conformes a los criterios de aceptación.

- [x] **T5.6: Desarrollar Sección 8 (Recomendaciones Top-10) y Sección 9 (Historial de usuario)**
  - **Descripción**: Mostrar tablas con las Top-10 recomendaciones para 3 usuarios distintos (título, géneros, predicción) y el historial de uno de ellos.
  - **Verificación**: Recomendaciones e historial formateados en DataFrames legibles.

- [x] **T5.7: Ejecución completa y validación de fin a fin del notebook**
  - **Descripción**: Ejecutar "Restart Kernel & Run All Cells" asegurando que el notebook se ejecuta secuencialmente sin ningún error ni excepción y guardando las salidas.
  - **Verificación**: Cuaderno completamente ejecutado con salidas persistidas en disco.

---

## Fase 6: Documentación Final y Verificación Global

- [x] **T6.1: Elaborar `README.md` del proyecto**
  - **Descripción**: Redactar la documentación del proyecto con descripción, arquitectura de carpetas, requisitos, instrucciones para reproducir el notebook y resumen de resultados.
  - **Verificación**: Documento claro y completo.

- [x] **T6.2: Auditoría de código, PEP 8 y verificación de criterios de aceptación**
  - **Descripción**: Revisar cumplimiento de PEP 8 en todo el código en `src/`, verificar ausencia de librerías externas no permitidas y contrastar todos los criterios de la Sección 3.5 del enunciado.
  - **Verificación**: Todos los criterios de aceptación verificados y listos para la entrega.
