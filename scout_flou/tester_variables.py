"""Test automatique de l'ajout dynamique de variables.
Travaille sur une COPIE temporaire de data/ : votre projet n'est pas modifié.
Usage : python tester_variables.py"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

import moteur as m

RACINE = Path(__file__).parent
tmp = Path(tempfile.mkdtemp())
shutil.copytree(RACINE / "data", tmp / "data")
m.DATA, m.ARCHI = tmp / "data", tmp / "data" / "architecture.json"   # on redirige le moteur vers la copie
if m.ARCHI.exists():
    m.ARCHI.unlink()
m.charger_architecture()

resultats = []


def verifier(libelle, condition, detail=""):
    resultats.append(bool(condition))
    print(("  OK     " if condition else "  ECHEC  ") + libelle + (f"  ({detail})" if detail else ""))


v, r = m.charger("variables.json"), m.charger("regles.json")
base = {k: (v[k]["min"] + v[k]["max"]) / 2 for k in m.BRUTES}
avant = m.evaluer(base, v, r)["score"]
print(f"Score de départ d'un joueur moyen : {avant:.2f}\n")

print("1. Ajout de la variable « centres » dans le SIF niveau")
m.ajouter_variable(v, "centres", "Centres réussis", "%", 0, 100, [20, 35, 50, 65], "niveau")
verifier("elle est une entrée du SIF niveau", "centres" in m.SIFS["niveau"]["entrees"])
verifier("elle est dans la liste des mesures", "centres" in m.BRUTES)
verifier("ses 3 courbes existent", list(v["centres"]["termes"]) == ["faible", "moyen", "fort"], str(v["centres"]["termes"]["fort"]))
verifier("la colonne est ajoutée au CSV", "centres" in pd.read_csv(m.DATA / "joueurs.csv").columns)
verifier("architecture.json est créé", m.ARCHI.exists())
verifier("le nom lisible est mémorisé", m.libelle("centres") == "Centres réussis")

print("\n2. Le schéma suit")
try:
    from ajout_variable import schema_dot
    dot = schema_dot()
    verifier("le schéma contient la nouvelle case", '"in_centres"' in dot)
    verifier("elle est reliée au SIF niveau", '"in_centres" -> "sif_niveau"' in dot)
    verifier("l'aperçu avant ajout colore en jaune", "FFE8A3" in schema_dot(extra=("autre", "agilite")))
except ModuleNotFoundError:
    verifier("schéma (streamlit non installé : test ignoré)", True)

print("\n3. Effet sur le calcul")
apres = m.evaluer({**base, "centres": 100}, v, r)["score"]
verifier("sans règle, la variable ne change pas le score", abs(apres - avant) < 1e-9, f"{avant:.2f} -> {apres:.2f}")
r["niveau"].append({"si": {"centres": "fort", "dribble": "fort"}, "alors": "niveau6"})
profil = {k: v[k]["min"] for k in m.BRUTES}
profil.update({"centres": 100, "dribble": v["dribble"]["max"]})
s1 = m.evaluer(profil, v, r)["score"]
s2 = m.evaluer({**profil, "centres": 0}, v, r)["score"]
verifier("avec une règle, la variable fait bouger le score", abs(s1 - s2) > 0.5, f"centres 100 : {s1:.1f} | centres 0 : {s2:.1f}")
verifier("un joueur sans la colonne ne plante pas", m.evaluer({k: base[k] for k in base if k != "centres"}, v, r)["score"] >= 0)

print("\n4. Mémoire (nouveau lancement de Python)")
code = (f"import moteur as m; from pathlib import Path; m.DATA = Path(r'{m.DATA}'); m.ARCHI = m.DATA / 'architecture.json'; "
        "m.charger_architecture(); print('centres' in m.SIFS['niveau']['entrees'])")
sortie = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RACINE).stdout.strip()
verifier("l'architecture est relue depuis architecture.json", sortie == "True")

print("\n5. Protections")
try:
    m.retirer_variable(v, r, "centres")
    verifier("retrait refusé si une règle l'utilise", False)
except ValueError as e:
    verifier("retrait refusé si une règle l'utilise", True, str(e))
r["niveau"].pop()
m.retirer_variable(v, r, "centres")
verifier("retrait accepté une fois la règle supprimée", "centres" not in m.BRUTES and "centres" not in v)
verifier("l'architecture revient à l'état de départ", m.SIFS["niveau"]["entrees"] == ["vitesse_max", "acceleration", "agilite", "dribble"])
verifier("le score de départ est retrouvé", abs(m.evaluer(base, v, r)["score"] - avant) < 1e-9)
for nom, reperes in (("Mauvais Nom", [20, 35, 50, 65]), ("ok_nom", [60, 35, 50, 65])):
    try:
        m.ajouter_variable(v, nom, "x", "%", 0, 100, reperes, "niveau")
        verifier(f"refus de « {nom} » avec repères {reperes}", False)
    except ValueError:
        verifier(f"refus de « {nom} » avec repères {reperes}", True)

shutil.rmtree(tmp, ignore_errors=True)
ok = sum(resultats)
print(f"\n{ok}/{len(resultats)} vérifications réussies. Votre projet n'a pas été modifié.")
sys.exit(0 if ok == len(resultats) else 1)
