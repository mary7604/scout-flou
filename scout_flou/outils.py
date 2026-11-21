"""Fonctions sans interface (donc testables) pour Scout flou :
contrôle des règles, import/export JSON, usages des variables, calibrage des plages, import de données."""
import copy
import itertools
import json
import re

import numpy as np
import pandas as pd


# ---------------------------------------------------------------- règles
def phrase(regle, sortie=None):
    """Règle en phrase : SI a = x ET b = y ALORS sortie = z (poids 2)."""
    cond = " ET ".join(f"{v} = {t}" for v, t in regle.get("si", {}).items())
    cible = f"{sortie} = " if sortie else ""
    txt = f"SI {cond} ALORS {cible}{regle.get('alors', '?')}"
    p = regle.get("poids", 1)
    return txt + (f"  (poids {p:g})" if isinstance(p, (int, float)) and p != 1 else "")


def cle_si(r):
    return tuple(sorted(r["si"].items()))


def _regle_lisible(r):
    return isinstance(r, dict) and isinstance(r.get("si"), dict) and bool(r["si"])


def valider_regle(r, cfg, variables):
    """Liste des problèmes d'une règle (liste vide = règle valide)."""
    if not isinstance(r, dict) or not isinstance(r.get("si"), dict) or "alors" not in r:
        return ["structure invalide (il faut « si » et « alors »)"]
    pb = []
    if not r["si"]:
        pb.append("aucune condition")
    for v, t in r["si"].items():
        if v not in cfg["entrees"]:
            pb.append(f"variable « {v} » inconnue pour ce système")
        elif t not in variables.get(v, {}).get("termes", {}):
            pb.append(f"terme « {t} » inconnu pour {v}")
    if r["alors"] not in variables.get(cfg["sortie"], {}).get("termes", {}):
        pb.append(f"résultat « {r['alors']} » inconnu pour {cfg['sortie']}")
    p = r.get("poids", 1)
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 < p <= 5:
        pb.append("poids invalide (nombre entre 0 et 5)")
    return pb


def doublons_et_contradictions(rs):
    """Paires (n° de règle de départ 1, n° 2), numérotées à partir de 1.
    Doublon : mêmes conditions et même résultat. Contradiction : mêmes conditions, résultats différents."""
    vus, doublons, contradictions = {}, [], []
    for i, r in enumerate(rs, 1):
        if not _regle_lisible(r):
            continue
        k = cle_si(r)
        if k in vus:
            j = vus[k]
            (doublons if rs[j - 1].get("alors") == r.get("alors") else contradictions).append((j, i))
        else:
            vus[k] = i
    return doublons, contradictions


def combinaisons_non_couvertes(rs, cfg, variables, limite=5000):
    """Combinaisons complètes (un terme par entrée) qu'aucune règle ne couvre.
    Renvoie (liste ou None si trop nombreuses, total)."""
    termes = [list(variables[v]["termes"]) for v in cfg["entrees"]]
    total = int(np.prod([len(t) for t in termes])) if termes else 0
    if total > limite:
        return None, total
    conditions = [r["si"] for r in rs if _regle_lisible(r)]
    manque = []
    for combo in itertools.product(*termes):
        c = dict(zip(cfg["entrees"], combo))
        if not any(all(c.get(v) == t for v, t in s.items()) for s in conditions):
            manque.append(c)
    return manque, total


def normaliser(r):
    out = {"si": dict(r["si"]), "alors": r["alors"]}
    p = round(float(r.get("poids", 1)), 2)
    if p != 1:
        out["poids"] = p
    return out


def exporter_json(regles, sif=None):
    data = regles if sif is None else {sif: regles[sif]}
    return json.dumps(data, ensure_ascii=False, indent=2)


def lire_import(texte, sifs, variables, sif_defaut=None):
    """Lit un JSON de règles. Renvoie ({sif: [règles valides]}, [messages d'erreur]).
    Accepte {système: [règles]} ou une simple liste de règles (alors rattachée à sif_defaut)."""
    try:
        data = json.loads(texte)
    except ValueError as e:
        return {}, [f"JSON invalide : {e}"]
    if isinstance(data, list) and sif_defaut:
        data = {sif_defaut: data}
    if not isinstance(data, dict):
        return {}, ["Le fichier doit contenir {\"système\": [règles]} ou une liste de règles."]
    valides, erreurs = {}, []
    for sif, rs in data.items():
        if sif not in sifs:
            erreurs.append(f"Système « {sif} » inconnu : ignoré.")
            continue
        if not isinstance(rs, list):
            erreurs.append(f"Système « {sif} » : une liste de règles est attendue.")
            continue
        for i, r in enumerate(rs, 1):
            pb = valider_regle(r, sifs[sif], variables)
            if pb:
                erreurs.append(f"{sif}, règle {i} : " + " ; ".join(pb))
            else:
                valides.setdefault(sif, []).append(normaliser(r))
    return valides, erreurs


def fusionner(existantes, nouvelles):
    """Ajoute les règles nouvelles sans doublon exact. Renvoie (liste, nb ignorées)."""
    deja = {(cle_si(r), r["alors"]) for r in existantes if _regle_lisible(r)}
    out = list(existantes)
    for r in nouvelles:
        k = (cle_si(r), r["alors"])
        if k not in deja:
            deja.add(k)
            out.append(r)
    return out, len(nouvelles) - (len(out) - len(existantes))


# ---------------------------------------------------------------- usages (suppression protégée)
def usages_variable(nom, regles, sifs, brutes):
    """Où la variable est utilisée. Renvoie (liste de {sif, role, regles}, est_une_mesure_de_base)."""
    out = []
    for sif, cfg in sifs.items():
        rs = regles.get(sif, [])
        n_si = sum(1 for r in rs if isinstance(r, dict) and nom in r.get("si", {}))
        if cfg["sortie"] == nom:
            out.append({"sif": sif, "role": "sortie", "regles": len(rs)})
        elif nom in cfg["entrees"] or n_si:
            out.append({"sif": sif, "role": "entrée", "regles": n_si})
    return out, nom in brutes


def regles_avec_variable(nom, regles, sifs):
    """[(sif, n° de règle, phrase)] des règles qui testent la variable dans leurs conditions."""
    trouve = []
    for sif, rs in regles.items():
        for i, r in enumerate(rs, 1):
            if isinstance(r, dict) and nom in r.get("si", {}):
                trouve.append((sif, i, phrase(r, sifs.get(sif, {}).get("sortie"))))
    return trouve


def usages_terme(var, terme, regles, sifs):
    """[(sif, n° de règle, phrase)] des règles qui utilisent ce terme (condition ou résultat)."""
    trouve = []
    for sif, rs in regles.items():
        sortie = sifs.get(sif, {}).get("sortie")
        for i, r in enumerate(rs, 1):
            if not isinstance(r, dict):
                continue
            if r.get("si", {}).get(var) == terme or (sortie == var and r.get("alors") == terme):
                trouve.append((sif, i, phrase(r, sortie)))
    return trouve


# ---------------------------------------------------------------- poids : le moteur en tient-il compte ?
def moteur_gere_poids(evaluer, variables, regles, brutes):
    """True/False selon que le score bouge quand on change les poids ; None si le test échoue."""
    def joueur(p):
        return {k: variables[k]["min"] + p * (variables[k]["max"] - variables[k]["min"]) for k in brutes}

    neutres = {s: [{**r, "poids": 1.0} for r in rs] for s, rs in regles.items()}
    variees = {s: [{**r, "poids": 0.1 if i % 2 == 0 else 1.0} for i, r in enumerate(rs)] for s, rs in regles.items()}
    try:
        for p in (0.3, 0.5, 0.7, 0.9):
            a = evaluer(joueur(p), variables, neutres)["score"]
            b = evaluer(joueur(p), variables, variees)["score"]
            if abs(a - b) > 1e-6:
                return True
    except Exception:
        return None
    return False


# ---------------------------------------------------------------- import de données réelles
ALIAS = {
    "nom": ["nom", "name", "player", "joueur", "player_name"],
    "club": ["club", "team", "squad", "equipe"],
    "age": ["age"],
    "vitesse_max": ["vitesse_max", "top_speed", "max_speed", "vmax", "sprint_speed"],
    "acc_0_5": ["acc_0_5", "acc_5m", "accel_5", "acceleration_5m", "acc5"],
    "acc_0_10": ["acc_0_10", "acc_10m", "accel_10", "acceleration_10m", "acc10"],
    "vitesse_chgt": ["vitesse_chgt", "change_of_direction", "cod", "direction_change"],
    "distance_dep": ["distance_dep", "displacement", "distance"],
    "temps_reaction": ["temps_reaction", "reaction_time", "reaction"],
    "dribble": ["dribble", "dribbles", "dribble_success", "dribbles_pct", "take_on_pct"],
}


def _simple(s):
    return re.sub(r"[^a-z0-9]+", "", str(s).lower())


def deviner_colonne(cible, colonnes):
    index = {_simple(c): c for c in colonnes}
    for a in ALIAS.get(cible, [cible]):
        if _simple(a) in index:
            return index[_simple(a)]
    return None


def standardiser(df, correspondance, brutes):
    """correspondance : {cible: colonne source ou None}. Renvoie (tableau propre, nb de lignes ignorées)."""
    out = pd.DataFrame(index=df.index)
    for cible, src in correspondance.items():
        if src is not None:
            out[cible] = df[src]
    for extra in ("photo", "wiki"):
        if extra in df.columns and extra not in out:
            out[extra] = df[extra]
    if "nom" not in out:
        out["nom"] = [f"Joueur {i + 1}" for i in range(len(df))]
    out["nom"] = out["nom"].fillna("?").astype(str)
    for k in brutes:
        col = out[k]
        if not pd.api.types.is_numeric_dtype(col):  # virgules décimales ("30,5")
            col = col.astype(str).str.replace(",", ".", regex=False)
        out[k] = pd.to_numeric(col, errors="coerce")
    n0 = len(out)
    out = out.dropna(subset=list(brutes)).reset_index(drop=True)
    return out, n0 - len(out)


# ---------------------------------------------------------------- calibrage des plages
def plages_proposees(df, brutes, variables, marge=0.05, p_bas=1, p_haut=99):
    """Tableau (une ligne par mesure) : plage actuelle, plage observée, plage proposée."""
    lignes = []
    for k in brutes:
        s = pd.to_numeric(df[k], errors="coerce").dropna()
        v = variables[k]
        if s.empty:
            continue
        lo, hi = np.percentile(s, [p_bas, p_haut])
        etendue = (hi - lo) or 1.0
        lo, hi = lo - marge * etendue, hi + marge * etendue
        if v["min"] >= 0:
            lo = max(lo, 0.0)
        hors = float(((s < v["min"]) | (s > v["max"])).mean() * 100)
        lignes.append({"variable": k, "min_actuel": v["min"], "max_actuel": v["max"],
                       "min_donnees": round(float(s.min()), 2), "max_donnees": round(float(s.max()), 2),
                       "min_propose": round(float(lo), 2), "max_propose": round(float(hi), 2),
                       "hors_plage_pct": round(hors, 1)})
    return lignes


def appliquer_plages(variables, nouvelles, adapter_termes=True):
    """Copie de `variables` avec les nouvelles plages {k: (min, max)}.
    Si adapter_termes : les trapèzes sont étirés proportionnellement à la nouvelle plage."""
    out = copy.deepcopy(variables)
    for k, (lo, hi) in nouvelles.items():
        v = out[k]
        a, b = v["min"], v["max"]
        if adapter_termes and b > a and hi > lo:
            v["termes"] = {t: [round(lo + (x - a) * (hi - lo) / (b - a), 3) for x in p]
                           for t, p in v["termes"].items()}
        v["min"], v["max"] = lo, hi
    return out
