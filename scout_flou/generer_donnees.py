"""Régénère data/variables.json et data/regles.json (point de départ à affiner)."""
import json
from itertools import product
from pathlib import Path

D = Path(__file__).parent / "data"
D.mkdir(exist_ok=True)


def var(unite, mn, mx, p, noms=("faible", "moyen", "fort")):
    """p = 4 points repères du PDF -> 3 trapèzes faible / moyen / fort."""
    return {"unite": unite, "min": mn, "max": mx, "termes": {
        noms[0]: [mn, mn, p[0], p[1]], noms[1]: list(p), noms[2]: [p[2], p[3], mx, mx]}}


V = {
    "vitesse_max": var("km/h", 0, 40, [20, 25, 30, 35]),
    "acc_0_5": var("m/s²", 0, 8, [1.5, 2.5, 3.5, 4]),
    "acc_0_10": var("m/s²", 0, 10, [2.5, 3.5, 4.5, 6]),
    "vitesse_chgt": var("m/s", 0, 10, [2, 4, 6, 8]),
    "distance_dep": var("m", 0, 10, [1, 2, 4, 6]),
    "temps_reaction": var("s", 0, 0.6, [0.1, 0.2, 0.3, 0.4], ("rapide", "moyen", "lent")),
    "dribble": var("% réussite", 0, 100, [40, 55, 65, 80]),   # à valider avec le prof
    "agilite": var("score /10", 0, 10, [3, 5, 6, 8]),
    "acceleration": var("score /10", 0, 10, [3, 5, 6, 8]),
    "niveau": {"unite": "score /100", "min": 0, "max": 100, "termes": {
        "niveau1": [0, 0, 10, 20], "niveau2": [10, 20, 30, 40], "niveau3": [30, 40, 50, 60],
        "niveau4": [50, 60, 70, 80], "niveau5": [70, 80, 85, 92], "niveau6": [85, 92, 100, 100]}},
}
SC = {"faible": 0, "moyen": 1, "fort": 2, "lent": 0, "rapide": 2}


def regles(entrees, f):
    return [{"si": dict(zip(entrees, c)), "alors": f(c)}
            for c in product(*[list(V[e]["termes"]) for e in entrees])]


def agilite(c):
    s = sum(SC[t] for t in c)
    return "fort" if s >= 5 else "moyen" if s >= 3 else "faible"


def accel(c):
    s = sum(SC[t] for t in c)
    return "fort" if s >= 3 else "moyen" if s == 2 else "faible"


def niveau(c):
    # c = (vitesse_max, acceleration, agilite, dribble) ; le dribble compte double
    s = SC[c[0]] + SC[c[1]] + SC[c[2]] + 2 * SC[c[3]]
    n = [1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6][s]
    if c[3] == "faible":
        n = min(n, 3)          # un ailier sans dribble ne dépasse pas le niveau 3
    return f"niveau{n}"


R = {
    "agilite": regles(["vitesse_chgt", "distance_dep", "temps_reaction"], agilite),
    "acceleration": regles(["acc_0_5", "acc_0_10"], accel),
    "niveau": regles(["vitesse_max", "acceleration", "agilite", "dribble"], niveau),
}
(D / "variables.json").write_text(json.dumps(V, indent=1, ensure_ascii=False), encoding="utf-8")
(D / "regles.json").write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding="utf-8")
print({k: len(v) for k, v in R.items()})
