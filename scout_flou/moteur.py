"""Moteur flou (Mamdani) : variables, règles et 3 SIF chaînés."""
import json
from pathlib import Path
import numpy as np

DATA = Path(__file__).parent / "data"

# Les 3 SIF. Les sorties de agilite et acceleration alimentent le SIF niveau.
SIFS = {
    "agilite": {"entrees": ["vitesse_chgt", "distance_dep", "temps_reaction"], "sortie": "agilite"},
    "acceleration": {"entrees": ["acc_0_5", "acc_0_10"], "sortie": "acceleration"},
    "niveau": {"entrees": ["vitesse_max", "acceleration", "agilite", "dribble"], "sortie": "niveau"},
}
# Valeurs brutes demandées pour un joueur (colonnes du CSV)
BRUTES = ["vitesse_max", "acc_0_5", "acc_0_10", "vitesse_chgt",
          "distance_dep", "temps_reaction", "dribble"]


def charger(nom):
    return json.loads((DATA / nom).read_text(encoding="utf-8"))


def sauver(nom, obj):
    (DATA / nom).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")


def trapeze(x, a, b, c, d):
    """Degré d'appartenance (0 à 1) de x à un trapèze (a, b, c, d)."""
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if x < b:
        return (x - a) / (b - a) if b > a else 1.0
    return (d - x) / (d - c) if d > c else 1.0


def fuzzifier(x, var):
    """Étape 1 : valeur -> {terme: degré}."""
    return {t: trapeze(x, *p) for t, p in var["termes"].items()}


def courbe_agregee(var, forces):
    """Zone agrégée : max des termes coupés à leur force. Renvoie (xs, mu)."""
    xs = np.linspace(var["min"], var["max"], 501)
    mu = np.zeros_like(xs)
    for t, f in forces.items():
        if f > 0:
            courbe = [trapeze(x, *var["termes"][t]) for x in xs]
            mu = np.maximum(mu, np.minimum(f, courbe))
    return xs, mu


def defuzzifier(var, forces):
    """Étape 4 : centre de gravité de la zone agrégée."""
    xs, mu = courbe_agregee(var, forces)
    return float((xs * mu).sum() / mu.sum()) if mu.sum() > 0 else None


def inferer_sif(nom, valeurs, variables, regles):
    """Un SIF complet : fuzzification, règles (min), agrégation (max), défuzzification."""
    cfg = SIFS[nom]
    fuzz = {v: fuzzifier(valeurs[v], variables[v]) for v in cfg["entrees"]}
    details, forces = [], {}
    for r in regles[nom]:
        if not r["si"]:
            continue
        f = min(fuzz[v][t] for v, t in r["si"].items())          # ET = min
        details.append({"regle": r, "force": f})
        forces[r["alors"]] = max(forces.get(r["alors"], 0), f)    # OU = max
    return defuzzifier(variables[cfg["sortie"]], forces), {"fuzz": fuzz, "regles": details, "forces": forces}


def evaluer(joueur, variables, regles):
    """Chaîne agilite -> acceleration -> niveau pour un joueur (dict de valeurs brutes)."""
    vals = {k: float(joueur[k]) for k in BRUTES}
    trace = {}
    for nom, cfg in SIFS.items():
        v, trace[nom] = inferer_sif(nom, vals, variables, regles)
        trace[nom]["aucune_regle"] = v is None
        v = 0.0 if v is None else v
        trace[nom]["valeur"] = v
        vals[cfg["sortie"]] = v
    degres = fuzzifier(vals["niveau"], variables["niveau"])
    return {"score": vals["niveau"], "niveau": max(degres, key=degres.get), "trace": trace}

def courbe_agregee(var, forces):
    """Calcule la courbe résultante pour l'affichage graphique."""
    xs = np.linspace(var["min"], var["max"], 501)
    mu = np.zeros_like(xs)
    for t, f in forces.items():
        if f > 0:
            courbe = np.array([trapeze(x, *var["termes"][t]) for x in xs])
            mu = np.maximum(mu, np.minimum(f, courbe))
    return xs, mu