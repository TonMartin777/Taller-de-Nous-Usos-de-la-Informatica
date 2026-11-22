# Pràctica 2 — Sistema Recomanador de Pel·lícules (MovieLens Small)

Aquest projecte implementa des de zero un sistema complet de recomanació de pel·lícules basat en **Factorització de Matrius (Matrix Factorization - MF)** amb biaixos basals d'usuari i pel·lícula, entrenat sobre el conjunt de dades MovieLens Small mitjançant **Descens de Gradient Estocàstic (SGD)**.

El desenvolupament s'ha dut a terme seguint una metodologia **guiada per especificacions (Spec-Driven Development)** amb assistència d'Intel·ligència Artificial, garantint la modularitat, la netedat de codi i el compliment estricte de les restriccions acadèmiques.

---

## 📁 Estructura del Repositori

```
P2/
├── Enunciat.md                  # Enunciat oficial de la pràctica
├── spec.md                      # Especificació funcional, matemàtica i criteris d'acceptació
├── architecture.md              # Disseny de l'arquitectura, mòduls, interfícies i flux de dades
├── tasks.md                     # Pla de tasques individualitzades completat al 100%
├── reglesIA.md                  # Normes estrictes de col·laboració amb l'assistent d'IA
├── README.md                    # Aquest document (guia del projecte i execució)
├── src/                         # Codi font modular (conforme a PEP 8)
│   ├── __init__.py              # Inicialitzador del paquet src
│   ├── data/                    # Fitxers de dades originals
│   │   ├── movies.csv           # Catàleg (movieId, title, genres)
│   │   └── ratings.csv          # Valoracions (userId, movieId, rating, timestamp)
│   ├── data_loader.py           # Ingesta, partició temporal causal i mapatge continu d'índexs
│   ├── model.py                 # Model MatrixFactorization amb biaixos i entrenament SGD
│   ├── recommender.py           # Recomanacions Top-N, historial i fallback per a cold-start
│   └── evaluation.py            # Càlcul de mètriques d'avaluació: RMSE, MAE i NDCG@10
├── tests/                       # Bateria de proves unitàries automatitzades
│   ├── test_data_loader.py
│   ├── test_model.py
│   ├── test_recommender.py
│   └── test_evaluation.py
└── notebooks/
    └── recommender_demo.ipynb   # Quadern demostratiu interactiu amb totes les sortides visibles
```

---

## 🔬 Formulació del Model

La valoració predita $\hat{r}_{ui}$ per a l'usuari $u$ i la pel·lícula $i$ es modela com:

$$\hat{r}_{ui} = \mu + b_u + b_i + \mathbf{p}_u \cdot \mathbf{q}_i$$

On:
- $\mu$: mitjana global de les valoracions del conjunt d'entrenament.
- $b_u, b_i$: biaixos basals d'usuari i de pel·lícula.
- $\mathbf{p}_u, \mathbf{q}_i \in \mathbb{R}^k$: vectors de factors latents ($k=20$).

L'optimització minimitza la pèrdua regularitzada $L_2$ mitjançant SGD:

$$L = \sum_{(u,i) \in R_{\text{train}}} (r_{ui} - \hat{r}_{ui})^2 + \lambda \left( \|\mathbf{p}_u\|_2^2 + \|\mathbf{q}_i\|_2^2 + b_u^2 + b_i^2 \right)$$

Amb hiperparàmetres per defecte:
- Factors latents: $k = 20$
- Taxa d'aprenentatge (`lr`): $\gamma = 0.005$
- Regularització (`lambda_`): $\lambda = 0.02$
- Èpoques: $20$

---

## 📊 Resultats d'Avaluació sobre Test

Sobre la partició temporal de test (el 20% de valoracions més recents de cada usuari):

| Mètrica | Valor Obtingut | Objectiu Enunciat | Estat |
| :--- | :---: | :---: | :---: |
| **RMSE** | **0.9009** | $< 0.9500$ |  Superat |
| **MAE** | **0.6948** | $\approx 0.6700$ |  Superat |
| **NDCG@10** | **0.7887** | Ranking de rellevància real |  Superat |
| **Convergència** | Train MSE: $0.845 \to 0.599$ | Descens monòton |  Superat |

---

## ⚙️ Instal·lació i Execució

### 1. Requisits de Programari
- Python 3.10 o superior.
- Dependències permeses: `numpy`, `pandas`, `matplotlib`, `jupyter`.

### 2. Activació de l'Entorn
```bash
# Des de l'arrel del directori P2:
source .venv/bin/activate
```

### 3. Execució de les Proves Unitàries
```bash
python -m unittest discover tests/
```

### 4. Execució del Quadern Demostratiu
```bash
jupyter notebook notebooks/recommender_demo.ipynb
```
O per re-executar-lo directament des de la terminal:
```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/recommender_demo.ipynb
```

---

## 🛡️ Decisions de Disseny Clau
1. **Partició Temporal per Usuari**: Evita la fuga de dades (*data leakage*) ordenant per `timestamp` i assignant el 80% inicial a train i el 20% final a test. Totes les mètriques i estructures s'aprenen exclusivament del train.
2. **Descens de Gradient Estocàstic Analític en NumPy**: L'actualització manual analítica de paràmetres en NumPy permet completar l'entrenament en ~18 segons, oferint un rendiment exponencialment superior a `autograd` sense requerir llibreries externes prohibides.
3. **Tractament Robust del Cold-Start**: Quan es demana una predicció o recomanació per a un usuari o ítem desconegut en train, el sistema aplica un retrocés (*fallback*) escalat cap als biaixos basals o la mitjana global, i acota sempre el resultat a l'interval legal $[0.5, 5.0]$.
