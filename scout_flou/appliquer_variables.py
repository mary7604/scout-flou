"""Branche l'ajout dynamique de variables dans app.py (insertions ciblées, rien d'autre n'est modifié).

Usage : placez ce fichier à côté de app.py, puis   python appliquer_variables.py
(autre nom de fichier :  python appliquer_variables.py app_premium.py ; copie de sécurité : app_avant_variables.py)
Chaque étape est ignorée si elle est déjà faite : vous pouvez relancer le script sans risque.
"""
import re
import sys
from pathlib import Path

chemin = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "app.py"
original = chemin.read_text(encoding="utf-8")
s = original
faits, deja, manuels = [], [], []

# 1. import du formulaire
if "from ajout_variable import" in s:
    deja.append("import")
elif "import moteur as m\n" in s:
    s = s.replace("import moteur as m\n", "import moteur as m\nfrom ajout_variable import formulaire_ajout\n", 1)
    faits.append("import du formulaire")
else:
    manuels.append("en haut du fichier : from ajout_variable import formulaire_ajout")

# 2. appel du formulaire dans la page Variables (sous le titre, et sous montrer_flash() s'il suit)
if "formulaire_ajout(variables, regles)" in s:
    deja.append("formulaire")
else:
    mo = re.search(r'^([ \t]*)hero\("Variables".*\)[ \t]*\n', s, re.M)
    if mo:
        fin, ind = mo.end(), mo.group(1)
        if s[fin:].startswith(f"{ind}montrer_flash()\n"):
            fin += len(f"{ind}montrer_flash()\n")
        s = s[:fin] + f"{ind}formulaire_ajout(variables, regles)\n" + s[fin:]
        faits.append("formulaire dans la page Variables")
    else:
        manuels.append("dans la page Variables, sous le titre : formulaire_ajout(variables, regles)")

# 3. noms lisibles : une variable ajoutée prend son libellé (COURTS[k] et COURTS.get(k, k))
mo = re.search(r"^COURTS = \{.*?\}\n", s, re.M | re.S)
if "_Noms" in s:
    deja.append("noms lisibles")
elif mo:
    bloc = ('\n\nclass _Noms(dict):\n    """Noms lisibles : une variable ajoutée absente du dictionnaire prend son libellé."""\n'
            '    def __missing__(self, k):\n        return m.libelle(k)\n\n'
            '    def get(self, k, defaut=None):\n        if k in self:\n            return self[k]\n'
            '        lib = m.libelle(k)\n        return lib if lib != k else defaut\n\n\nCOURTS = _Noms(COURTS)\n')
    s = s[:mo.end()] + bloc + s[mo.end():]
    faits.append("noms lisibles (COURTS)")
else:
    manuels.append("après le dictionnaire COURTS : copiez la classe _Noms (voir README) puis COURTS = _Noms(COURTS)")

# 4. nettoyer() : une mesure absente (variable ajoutée, fichier importé) prend le milieu de sa plage au lieu de planter
ancien = 'min(max(float(j[k]), variables[k]["min"]), variables[k]["max"]) for k in m.BRUTES'
if "m._valeur(j, k, variables)" in s:
    deja.append("nettoyer")
elif ancien in s:
    s = s.replace(ancien, 'min(max(m._valeur(j, k, variables), variables[k]["min"]), variables[k]["max"]) for k in m.BRUTES', 1)
    faits.append("nettoyer() tolère une mesure absente")
else:
    manuels.append("dans nettoyer(), remplacez float(j[k]) par m._valeur(j, k, variables)")

# 5. (confort) noms lisibles dans la liste des variables
n = s.count("noms_v.get(k, k)") + s.count("noms_v.get(nom_v, nom_v)")
if n:
    s = s.replace("noms_v.get(k, k)", "noms_v.get(k, m.libelle(k))").replace("noms_v.get(nom_v, nom_v)", "noms_v.get(nom_v, m.libelle(nom_v))")
    faits.append("noms lisibles dans la page Variables")

if s != original:
    (chemin.parent / "app_avant_variables.py").write_text(original, encoding="utf-8")
    chemin.write_text(s, encoding="utf-8")
print("Fait :", "; ".join(faits) if faits else "rien à ajouter")
if deja:
    print("Déjà en place :", ", ".join(deja))
if manuels:
    print("À faire à la main :")
    for t in manuels:
        print("  -", t)
elif faits:
    print("Terminé. Copie de sécurité : app_avant_variables.py")