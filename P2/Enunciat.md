Pràctica 2 — Sistema recomanador: enunciat
 
Lliurament: 22/11
1. Context i objectius
Heu de construir, des de zero i en Python, un sistema de recomanació de pel·lícules basat en matrix factorization (MF) entrenat amb el dataset MovieLens. El sistema ha d'aprendre representacions latents d'usuaris i pel·lícules, predir valoracions no observades i generar recomanacions personalitzades.

La pràctica té dos objectius de la mateixa importància:

Entendre el model per dins: formulació de la MF amb biaixos, entrenament amb SGD, i avaluació amb mètriques de predicció i de rànquing.
Practicar un desenvolupament guiat per especificacions amb IA: vosaltres dissenyeu la solució i un assistent d'IA (p. ex. GitHub Copilot) la implementa, tasca a tasca, sota la vostra supervisió i responsabilitat.
2. Dades
S'utilitza el dataset MovieLens Small: unes 100.800 valoracions de 610 usuaris sobre 9.742 pel·lícules. Els dos fitxers es lliuren a la carpeta data/.

Fitxer

Columnes

Contingut

data/ratings.csv

userId, movieId, rating, timestamp

Una fila per valoració. rating va de 0.5 a 5.0 en passos de 0.5; timestamp és un Unix timestamp.

data/movies.csv

movieId, title, genres

Títol amb l'any entre parèntesis i gèneres separats per | (p. ex. Action|Drama).

Tingueu en compte que els userId i movieId no són consecutius i que la matriu usuari × pel·lícula és molt dispersa: haureu de decidir com indexar-la i quantificar-ne la densitat.

3. Requeriments d'alt nivell
El sistema ha de complir tots els requeriments d'aquesta secció. Com els concreteu (mòduls, funcions, estructures de dades) ho decidiu vosaltres i ho documenteu a specification.md i architecture.md.

3.1 Model
Cal implementar una MF amb biaixos. La valoració predita de l'usuari u per a la pel·lícula i és:

 \hat{r}_{ui} = \mu + b_u + b_i + \mathbf{p}_u \cdot \mathbf{q}_i 
On μ és la mitjana global, b_u i b_i són els biaixos d'usuari i de pel·lícula, i p_u, q_i són les files de les matrius de factors latents P (usuaris × k) i Q (pel·lícules × k). Els biaixos capturen efectes sistemàtics que no tenen res a veure amb la interacció latent usuari–ítem:

\mu: valoració mitjana global
b_u: tendència de l’usuari u a puntuar més alt o més baix que la mitjana
b_i: tendència de l’ítem i a rebre valoracions més altes o més baixes
L'entrenament ha de minimitzar l'error quadràtic amb regularització L2 mitjançant gradient descendent estocàstic (SGD):

 L = \sum_{(u,i)} \left( r_{ui} - \hat{r}_{ui} \right)^2 + \lambda \left( \lVert \mathbf{p}_u \rVert^2 + \lVert \mathbf{q}_i \rVert^2 + b_u^2 + b_i^2 \right) 
Els gradients es poden derivar a mà o calcular amb autograd. Els hiperparàmetres han de ser configurables:

Hiperparàmetre

Significat

Valor per defecte

k

Nombre de factors latents

20

lr

Taxa d'aprenentatge

0.005

lambda_

Factor de regularització L2

0.02

epochs

Nombre d'èpoques

20

3.2 Requeriments funcionals
Càrrega de dades: llegir ratings.csv i movies.csv i construir les estructures que necessita el model, incloent-hi la correspondència entre identificadors originals i índexs de matriu.
Divisió train/test: separar les valoracions en 80% entrenament i 20% test respectant l'ordre temporal, per evitar data leakage: per a cada usuari, les seves valoracions s'ordenen per timestamp i el 20% més recent va a test, de manera que el model mai no aprèn del futur per predir el passat. Cada usuari ha de conservar almenys una valoració al train. A més, tota estadística o estructura derivada de les dades (mitjana global μ, correspondència d'índexs, historial de pel·lícules vistes) s'ha de calcular només a partir del train, i els hiperparàmetres no es poden ajustar mirant el test.
Entrenament: aprendre P, Q, b_u, b_i  i  \mu  amb SGD, i retornar l'historial de la pèrdua (MSE de train) per època.
Predicció: donat un usuari i una pel·lícula, retornar la valoració predita dins l'interval [0.5, 5.0].
Recomanació: donat un userId, retornar les N pel·lícules amb valoració predita més alta que l'usuari no ha valorat, amb movieId, títol, gèneres i valoració predita.
Historial: donat un userId, mostrar les pel·lícules que ha valorat, amb títol i gèneres, ordenades de més a menys valorades.
Avaluació: calcular sobre el test RMSE, MAE i NDCG@10 (usant la valoració real com a rellevància). Heu de definir i justificar com tracteu els usuaris o pel·lícules del test que no apareixen al train.
Casos extrems: el sistema no ha de fallar davant d'usuaris o pel·lícules desconeguts (cold-start), prediccions fora de rang ni usuaris sense candidats a recomanar. Documenteu com es tracta cada cas.
3.3 Notebook demostratiu
Un cop escrit el codi, un Jupyter Notebook ha d'il·lustrar el funcionament complet fent servir les funcions desenvolupades, en aquest ordre:

Càrrega de dades (primeres files de cada fitxer).
Estadístiques: nombre d'usuaris, pel·lícules, valoracions i densitat de la matriu.
Divisió train/test: mides i distribució de valoracions als dos conjunts.
Entrenament amb els hiperparàmetres per defecte, mostrant el progrés.
Corba d'aprenentatge: MSE de train per època.
Avaluació: RMSE, MAE i NDCG@10 sobre test.
Exemples de predicció: valor real vs. predit per a 5 parelles (usuari, pel·lícula).
Top-10 recomanacions per a 3 usuaris, en taules amb títol, gèneres i valoració predita.
Historial d'un usuari.
3.4 Requeriments tècnics
Dependències permeses: numpy, pandas, matplotlib, jupyter i, opcionalment, autograd.
Prohibit usar llibreries de recomanació (surprise, lightfm, implicit, etc.): la MF s'implementa des de zero.
Codi modular, amb responsabilitats separades (dades, model, recomanació, avaluació), llegible, documentat i conforme a PEP8.
3.5 Criteris d'acceptació
El projecte es considera complet quan:

Es carreguen correctament els dos fitxers de dades.
La pèrdua de train decreix de manera consistent al llarg de les èpoques.
L'RMSE sobre test és inferior a 0.95.
El MAE al voltant de 0,67.
Per a qualsevol userId conegut s'obté una llista de N recomanacions amb títol i valoració predita.
El notebook s'executa de dalt a baix sense errors (Restart & Run All).
4. Procés de treball, lliurables i avaluació
4.1 Procés de treball amb IA
Escriviu les especificacions abans de demanar cap codi (vegeu la taula de lliurables).
Demaneu el codi tasca a tasca, p. ex.: "Llegeix spec.md, architecture.md i tasks.md i implementa la tasca T2.3."
Reviseu, proveu i marqueu cada tasca com a feta a tasks.md abans de passar a la següent.
Si cal un canvi de disseny, actualitzeu primer les especificacions i després el codi.
Sou responsables de tot el codi lliurat, l'hagi escrit qui l'hagi escrit: heu de poder explicar qualsevol línia.

4.2 Lliurables
Lliurable

Contingut esperat

spec.md

Què ha de fer el sistema: dades, model, funcionalitats, requisits tècnics i criteris d'acceptació. Sense parlar de codi.

architecture.md

Com s'organitza: estructura de fitxers, responsabilitat i interfície de cada mòdul, llibreries, decisions de disseny i flux de dades.

tasks.md

Llista de tasques petites, ordenades per fases i verificables, marcades com a fetes. L'última fase ha de ser el notebook.

reglesIA.md

Regles que fixen com col·labora l'assistent d'IA i com manteniu la responsabilitat sobre el codi.

src/

Codi font modular que compleix la secció 3.

notebooks/

Notebook demostratiu executat, amb sortides visibles.

README.md

Descripció del projecte i instruccions per executar-lo.

4.3 Avaluació

Aspectes importants per a l'avaluació de la pràctica de recomanació de pel·lícules
Abans de lliurar la pràctica i de cara a l'examen, assegureu-vos que podeu explicar i justificar els punts següents.

1. Especificacions i implementació
Heu de poder explicar el criteris d'acceptació que has fet servir.
Heu de poder explicar les decisions de disseny i les alternatives que heu descartat.
2. Comprensió del model
Heu d'entendre tots els components de la fórmula de predicció: mitjana global, biaixos d'usuari i pel·lícula, i factors latents.
Heu de comprendre per què s'utilitza regularització i quin efecte té sobre l'aprenentatge.
Heu de saber explicar com s'actualitzen els paràmetres mitjançant SGD i per què l'ordre de les actualitzacions és important.
3. Entrenament del model
Heu de comprendre per què es barregen les valoracions a cada època d'entrenament.
Heu de saber interpretar les corbes d'aprenentatge i distingir entre el rendiment sobre les dades d'entrenament i la capacitat de generalització.
Heu de saber explicar com decidir quan convé aturar l'entrenament i quin paper té un conjunt de validació.
Heu de comprendre com afecten els hiperparàmetres (learning rate, regularització, nombre de factors i èpoques) al comportament del model.
4. Avaluació dels resultats
Heu d'entendre la diferència entre predir correctament una valoració i generar bones recomanacions.
Heu de saber què mesuren RMSE i NDCG@k, com es calculen i quines limitacions tenen.
Heu de comprendre com les decisions sobre quins usuaris i pel·lícules s'inclouen en l'avaluació poden introduir biaixos.
Heu de saber justificar com heu dividit les dades en entrenament i test.
Heu de comprendre els problemes d'una partició aleatòria quan es vol simular la predicció de comportaments futurs i per què una partició temporal pot ser més adequada.
Heu de poder valorar si els resultats obtinguts són realment bons, més enllà de presentar una mètrica numèrica.
5. Casos extrems i robustesa
Heu de saber què passa quan apareix un usuari o una pel·lícula que no era al conjunt d'entrenament (cold-start).
Heu de contemplar què passa quan un usuari té molt poques valoracions disponibles.
Heu de comprendre les conseqüències d'excloure de l'avaluació els usuaris amb menys de k valoracions al test.
Heu de saber què fa el sistema quan no hi ha pel·lícules candidates per recomanar.
Heu de garantir que les prediccions respecten el rang de valoracions admès.
Els casos extrems no s'han de resoldre necessàriament d'una única manera, però les decisions adoptades han d'estar justificades, documentades i provades.
6. Comportament del recomanador
Heu de comprendre com es genera i s'ordena la llista de recomanacions.
Heu de saber explicar per què dos usuaris poden rebre recomanacions semblants o diferents, en funció dels factors latents apresos.
Heu de distingir entre un resultat inesperat però explicable i un error d'implementació.
Heu de comprendre les limitacions del sistema quan es vol utilitzar amb usuaris nous o amb informació insuficient.
Format: estructura de diretoris en un fitxer comprimit.
