# Scout flou · ailier gauche

Application Streamlit qui évalue le **niveau (1 à 6)** d'un ailier gauche avec un **système d'inférence flou de Mamdani**.
À partir de 7 mesures physiques et techniques, elle calcule un score sur 100, le convertit en niveau et montre
**comment** ce résultat a été obtenu (fuzzification, règles, défuzzification).

> Les données fournies (`data/joueurs.csv`) sont fictives. Pour des résultats réels, importez vos propres données
> et calibrez les plages (voir « Données réelles »).

## Sommaire
1. [Installation et lancement](#installation-et-lancement)
2. [Principe du modèle](#principe-du-modèle)
3. [Les pages de l'application](#les-pages-de-lapplication)
4. [Niveau nuancé](#niveau-nuancé)
5. [Règles : format, poids, contrôle](#règles--format-poids-contrôle)
6. [Données réelles](#données-réelles)
7. [Structure du projet](#structure-du-projet)
8. [Limites et pistes d'amélioration](#limites-et-pistes-damélioration)

## Installation et lancement

Prérequis : Python 3.9 ou plus.

```bash
pip install -r requirements.txt     # streamlit, pandas, numpy, matplotlib, requests
streamlit run app_premium.py
```

Les photos des joueurs sont lues dans `assets/photos/` (colonne `photo` du CSV) ou, à défaut, téléchargées une fois depuis
Wikipédia (colonne `wiki`) dans `assets/photos/auto/`. Sans photo, la carte affiche les initiales.

## Principe du modèle

Trois systèmes d'inférence flous (SIF) sont chaînés : les sorties d'**agilité** et d'**accélération** alimentent le SIF **niveau**.

```
vitesse_chgt ─┐
distance_dep ─┼─► SIF agilité ───────┐
temps_reaction┘                       │
                                      ├─► SIF niveau ─► score /100 ─► niveau 1 à 6
acc_0_5  ─┐                           │
acc_0_10 ─┴─► SIF accélération ───────┤
vitesse_max ──────────────────────────┤
dribble ──────────────────────────────┘
```

Pour chaque SIF, `moteur.py` applique les quatre étapes classiques :

1. **Fuzzification** : chaque valeur devient des degrés d'appartenance (0 à 1) à des termes (faible, moyen, fort…), via des trapèzes `(a, b, c, d)`.
2. **Règles** : `SI … ET … ALORS …`. Le ET est un minimum. La force de la règle est ensuite multipliée par son **poids** (1 par défaut, plafonnée à 1).
3. **Agrégation** : pour chaque terme de sortie, on garde le maximum des forces (OU = max).
4. **Défuzzification** : centre de gravité de la zone agrégée, qui donne la valeur de sortie.

Le score final (0 à 100) est fuzzifié sur les 6 termes `niveau1` à `niveau6` ; le niveau retenu est celui de plus grand degré.

| Niveau | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Nom | Faible | Limité | Correct | Bon | Très bon | Élite |

Le dribble compte double dans les règles du niveau : c'est la qualité la plus importante d'un ailier.

## Les pages de l'application

| Page | Rôle |
|---|---|
| **Accueil** | Indicateurs, répartition des niveaux, meilleur joueur (carte), score moyen par club, architecture des SIF. |
| **Données** | Import d'un CSV avec association des colonnes, calibrage des plages min/max, base utilisée. |
| **Variables** | Réglage des trapèzes de chaque variable, test d'une valeur, **suppression protégée** des termes et variables. |
| **Règles** | Éditeur en phrases, tableau, contrôle de cohérence, import/export JSON. |
| **Analyse** | Fiche d'un joueur (de la base ou saisi à la main) : carte, jauge, niveau nuancé, radar, position sur le terrain, chemin de calcul en 3 étapes. |
| **Classement** | Tous les joueurs triés par score, filtre par niveau, podium, vue terrain des 5 meilleurs. |
| **Comparer** | Deux joueurs côte à côte : cartes, variable par variable, radar. |

**Carte joueur** : sa couleur dépend du niveau (bronze pour 1-2, argent pour 3-4, or pour 5, élite pour 6) ; elle affiche le score,
le niveau et 7 stats ramenées sur 99 (VIT, AC5, A10, CHG, DIS, RÉA, DRI).

**Chemin de calcul** : sur la page Analyse, choisissez un SIF puis avancez étape par étape (Précédent / Suivant) :
degrés d'appartenance, règles déclenchées avec leur force, courbe agrégée et centre de gravité.

## Niveau nuancé

Un score n'est pas toujours « franchement » dans un niveau. Plutôt qu'un niveau unique, l'application montre **la part de chaque niveau voisin**.
Elle part des degrés d'appartenance du score aux 6 niveaux, ramenés à 100 %.

Exemple : un score de 64 peut donner « Niveau 4 à 74 %, niveau 5 à 26 % ».

- **Carte** : pourcentage du niveau principal et mention du niveau voisin.
- **Analyse** : barre colorée empilée et phrase d'interprétation (« à la frontière entre deux niveaux : à suivre » si le niveau principal est sous 60 %).
- **Classement** : pastille du niveau, pourcentage et niveau voisin.
- **Terrain** : le rond a la couleur du niveau, l'anneau celle du niveau voisin.

Le niveau retenu (celui de plus grand degré) ne change pas : seul l'affichage est plus fin.

## Règles : format, poids, contrôle

Les règles sont dans `data/regles.json`, un tableau par SIF :

```json
{
  "niveau": [
    { "si": { "vitesse_max": "fort", "dribble": "fort" }, "alors": "niveau6" },
    { "si": { "dribble": "fort" }, "alors": "niveau5", "poids": 1.5 }
  ]
}
```

- Une règle peut **ignorer des variables** (elles n'apparaissent pas dans `si`).
- Le champ **`poids`** est facultatif (0,1 à 2, 1 par défaut) : il multiplie la force de la règle.
- **Éditeur en phrases** : on compose la règle avec des listes déroulantes, on la **teste avant de l'ajouter** (effet sur un joueur, puis sur toute la base).
- **Contrôle** : détecte les règles invalides, les doublons, les contradictions (mêmes conditions, résultats différents) et les combinaisons non couvertes.
- **Import / export JSON** : export d'un SIF ou de tous ; à l'import, chaque règle est validée, puis fusionnée sans doublon ou en remplacement.
  Le dernier import peut être annulé.

## Données réelles

1. Page **Données** : déposez un CSV. Les colonnes attendues sont `nom`, `club`, `age` et les 7 mesures :
   `vitesse_max`, `acc_0_5`, `acc_0_10`, `vitesse_chgt`, `distance_dep`, `temps_reaction`, `dribble`.
   Si vos colonnes ont d'autres noms (par exemple `top_speed`, `Squad`), associez-les dans l'écran de correspondance ; les noms courants sont devinés.
   Les virgules décimales sont acceptées et les lignes inexploitables sont ignorées (avec leur nombre).
2. **Calibrer les plages** : l'application propose, pour chaque mesure, une plage min/max tirée de vos données
   (percentiles 1 à 99, élargis de 5 %) et indique la part de valeurs hors plage. L'option « adapter les trapèzes » étire les ensembles flous en proportion.
   Le calibrage peut être annulé.
3. Les joueurs importés sont utilisés dans toutes les pages jusqu'au bouton « Revenir à la base fictive ».

Les valeurs hors plage sont ramenées au bord de la plage avant le calcul.

## Structure du projet

```
scout_flou/
├── app_premium.py      # application Streamlit (interface)
├── moteur.py           # moteur flou de Mamdani (variables, règles, 3 SIF)
├── outils.py           # fonctions de contrôle des règles, import/export, calibrage, usages
├── requirements.txt
├── data/
│   ├── joueurs.csv     # base de joueurs (fictive)
│   ├── variables.json  # variables, unités, plages, termes (trapèzes)
│   └── regles.json     # règles des 3 SIF
└── assets/photos/      # photos locales ; auto/ = photos Wikipédia mises en cache
```

Fichiers créés automatiquement dans `data/` (à ajouter au `.gitignore` si besoin) :
`variables_avant_calibrage.json` (sauvegarde avant calibrage) et `regles_avant_import.json` (sauvegarde avant import de règles).

## Limites et pistes d'amélioration

- Les variables et les trois SIF sont définis dans `moteur.py` : ajouter une variable demande de modifier ce fichier.
- Les données fournies sont fictives ; les plages et les règles doivent être validées par un expert du poste.
- Pistes : validation du modèle face à des niveaux d'experts, comparaison avec une moyenne pondérée,
  joueurs similaires, export PDF de la fiche, autres postes avec leurs propres règles.
