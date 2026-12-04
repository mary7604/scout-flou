"""Moteur flou (Mamdani) : variables, règles et SIF chaînés. L'architecture (quelles variables entrent dans
quel SIF) est dynamique : elle est lue dans data/architecture.json si ce fichier existe."""
import copy
import json
import re
from pathlib import Path
import numpy as np

DATA = Path(__file__).parent / "data"
ARCHI = DATA / "architecture.json"

# Architecture de départ (utilisée tant qu'aucune variable n'a été ajoutée ou retirée)
_SIFS_DEFAUT = {
    "agilite": {"entrees": ["vitesse_chgt", "distance_dep", "temps_reaction"], "sortie": "agilite"},
    "acceleration": {"entrees": ["acc_0_5", "acc_0_10"], "sortie": "acceleration"},
    "niveau": {"entrees": ["vitesse_max", "acceleration", "agilite", "dribble"], "sortie": "niveau"},
}
_BRUTES_DEFAUT = ["vitesse_max", "acc_0_5", "acc_0_10", "vitesse_chgt", "distance_dep", "temps_reaction", "dribble"]

SIFS, BRUTES = {}, []   # modifiés EN PLACE : app.py (m.SIFS, m.BRUTES) voit tout changement sans rechargement


def charger_architecture():
    if ARCHI.exists():
        d = json.loads(ARCHI.read_text(encoding="utf-8"))
        sifs, brutes = d["sifs"], d["brutes"]
    else:
        sifs, brutes = copy.deepcopy(_SIFS_DEFAUT), list(_BRUTES_DEFAUT)
    SIFS.clear()
    SIFS.update(sifs)
    BRUTES[:] = brutes


def sauver_architecture():
    ARCHI.write_text(json.dumps({"sifs": SIFS, "brutes": BRUTES}, indent=1, ensure_ascii=False), encoding="utf-8")


charger_architecture()


def charger(nom):
    return json.loads((DATA / nom).read_text(encoding="utf-8"))


def sauver(nom, obj):
    (DATA / nom).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")


def libelle(nom):
    """Nom lisible d'une variable (champ `libelle` de variables.json), sinon le nom technique."""
    try:
        return charger("variables.json").get(nom, {}).get("libelle", nom)
    except Exception:
        return nom


# ---------------------------------------------------------------- ajout / retrait dynamique de variables
def ajouter_variable(variables, nom, libelle_, unite, vmin, vmax, reperes, sif,
                     noms_termes=("faible", "moyen", "fort"), valeur_defaut=None):
    """Ajoute une mesure : courbes (3 trapèzes bâtis sur 4 points repères), entrée du SIF `sif`, colonne du CSV.
    `variables` est modifié en place. Lève ValueError si les paramètres sont invalides."""
    nom = nom.strip()
    if not re.fullmatch(r"[a-z][a-z0-9_]*", nom):
        raise ValueError("Nom technique : minuscules, chiffres et _ seulement, commençant par une lettre.")
    if nom in variables:
        raise ValueError(f"La variable « {nom} » existe déjà.")
    if sif not in SIFS:
        raise ValueError(f"Système inconnu : {sif}.")
    if not vmin < vmax:
        raise ValueError("Il faut min < max.")
    p1, p2, p3, p4 = reperes
    if not vmin <= p1 <= p2 <= p3 <= p4 <= vmax:
        raise ValueError("Les 4 points repères doivent vérifier min ≤ p1 ≤ p2 ≤ p3 ≤ p4 ≤ max.")
    a, b, c = noms_termes
    variables[nom] = {"unite": unite, "min": vmin, "max": vmax, "libelle": libelle_ or nom,
                      "termes": {a: [vmin, vmin, p1, p2], b: [p1, p2, p3, p4], c: [p3, p4, vmax, vmax]}}
    SIFS[sif]["entrees"].append(nom)
    BRUTES.append(nom)
    sauver("variables.json", variables)
    sauver_architecture()
    csv = DATA / "joueurs.csv"
    if csv.exists():                        # colonne ajoutée aux joueurs existants (valeur à corriger ensuite)
        import pandas as pd
        df = pd.read_csv(csv)
        if nom not in df.columns:
            df[nom] = (vmin + vmax) / 2 if valeur_defaut is None else valeur_defaut
            df.to_csv(csv, index=False)


def retirer_variable(variables, regles, nom):
    """Retire une mesure ajoutée. Refusé si une règle l'utilise (supprimez ces règles d'abord)."""
    if nom not in BRUTES:
        raise ValueError("Seules les mesures (entrées de base) peuvent être retirées.")
    n = sum(1 for rs in regles.values() for r in rs if nom in r.get("si", {}))
    if n:
        raise ValueError(f"{n} règle(s) utilisent « {nom} » : supprimez-les d'abord.")
    for cfg in SIFS.values():
        if nom in cfg["entrees"]:
            cfg["entrees"].remove(nom)
    BRUTES.remove(nom)
    variables.pop(nom, None)
    sauver("variables.json", variables)
    sauver_architecture()


# ---------------------------------------------------------------- calcul flou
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
        f = min(1.0, f * r.get("poids", 1))                       # poids de la règle (1 par défaut)
        details.append({"regle": r, "force": f})
        forces[r["alors"]] = max(forces.get(r["alors"], 0), f)    # OU = max
    return defuzzifier(variables[cfg["sortie"]], forces), {"fuzz": fuzz, "regles": details, "forces": forces}


def _valeur(joueur, k, variables):
    """Valeur d'une mesure ; si elle manque (nouvelle variable pas encore renseignée) : milieu de la plage."""
    try:
        x = float(joueur.get(k))
    except (TypeError, ValueError):
        x = float("nan")
    return (variables[k]["min"] + variables[k]["max"]) / 2 if x != x else x


def evaluer(joueur, variables, regles):
    """Chaîne les SIF dans l'ordre de SIFS (la sortie d'un SIF devient entrée du suivant).
    Renvoie aussi `degres` : degré d'appartenance du score à chaque niveau (niveau nuancé)."""
    vals = {k: _valeur(joueur, k, variables) for k in BRUTES}
    trace = {}
    for nom, cfg in SIFS.items():
        v, trace[nom] = inferer_sif(nom, vals, variables, regles)
        trace[nom]["aucune_regle"] = v is None
        v = 0.0 if v is None else v
        trace[nom]["valeur"] = v
        vals[cfg["sortie"]] = v
    degres = fuzzifier(vals["niveau"], variables["niveau"])
    return {"score": vals["niveau"], "niveau": max(degres, key=degres.get), "degres": degres, "trace": trace}