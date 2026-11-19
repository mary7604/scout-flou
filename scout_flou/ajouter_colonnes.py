"""Ajoute les colonnes `club` et `age` à data/joueurs.csv si elles manquent (sans rien effacer).

Cause de l'erreur  KeyError: "['club'] not in index"  : la version de l'application affiche une colonne `club`,
alors que le CSV des joueurs célèbres a `pays` à la place.
Usage : placez ce fichier dans le dossier du projet, puis lancez   python ajouter_colonnes.py
"""
from pathlib import Path

import pandas as pd

racine = Path(__file__).parent
trouves = [p for p in racine.rglob("joueurs.csv") if ".git" not in p.parts]
if not trouves:
    raise SystemExit("joueurs.csv introuvable à partir de ce dossier.")
for chemin in trouves:
    texte = chemin.read_text(encoding="utf-8-sig")
    sep = ";" if texte.splitlines()[0].count(";") > texte.splitlines()[0].count(",") else ","
    df = pd.read_csv(chemin, sep=sep, encoding="utf-8-sig")
    ajoutees = []
    for col, defaut in (("club", "—"), ("age", "")):
        if col not in df.columns:
            df.insert(1 if col == "club" else 2, col, defaut)
            ajoutees.append(col)
    if ajoutees:
        df.to_csv(chemin, sep=sep, index=False, encoding="utf-8")
    print(chemin, "->", ("colonnes ajoutées : " + ", ".join(ajoutees)) if ajoutees else "rien à faire (colonnes déjà présentes)")
