"""Ajoute l'affichage automatique des photos dans app_premium.py, sans toucher à rien d'autre.

Usage : placez ce fichier à côté de app_premium.py, puis lancez   python appliquer_photos.py
(une copie de sécurité est créée : app_avant_photos.py)
"""
import re
import sys
from pathlib import Path

BLOC = '# ---------- Photos (ajouté) : fichier local, sinon Wikipédia (téléchargée une seule fois) ----------\n_RACINE = Path(__file__).parent\n_AUTO = _RACINE / "assets" / "photos" / "auto"\n_DOSSIERS = [_RACINE / "assets" / "photos", _AUTO, m.DATA / "photos", m.DATA, _RACINE]\n_UA = {"User-Agent": "ScoutFlou/1.0 (projet universitaire; https://github.com/mary7604/scout-flou) python-requests"}\n_MIME = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp", "gif": "gif"}\n\n\ndef _data_uri(f):\n    return f"data:image/{_MIME.get(f.suffix[1:].lower(), \'jpeg\')};base64," + base64.b64encode(f.read_bytes()).decode()\n\n\ndef photo_wikipedia(titre):\n    """Photo de l\'article Wikipédia, téléchargée une fois dans assets/photos/auto (ensuite visible hors ligne)."""\n    slug = re.sub(r"[^a-z0-9]+", "_", titre.lower()).strip("_")\n    copies = list(_AUTO.glob(slug + ".*")) if _AUTO.exists() else []\n    if not copies:\n        echecs = st.session_state.setdefault("photo_echecs", set())\n        if titre in echecs:\n            return None\n        try:\n            r = requests.get("https://en.wikipedia.org/w/api.php", headers=_UA, timeout=8, params={\n                "action": "query", "format": "json", "redirects": 1, "titles": titre,\n                "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": 400})\n            url = (next(iter(r.json()["query"]["pages"].values())).get("thumbnail") or {}).get("source")\n            if not url:\n                echecs.add(titre)\n                return None\n            img = requests.get(url, headers=_UA, timeout=15)\n            img.raise_for_status()\n            ext = url.split("?")[0].rsplit(".", 1)[-1].lower()\n            ext = ext if ext in _MIME else "jpg"\n            _AUTO.mkdir(parents=True, exist_ok=True)\n            copies = [_AUTO / f"{slug}.{ext}"]\n            copies[0].write_bytes(img.content)\n        except Exception:\n            echecs.add(titre)\n            return None\n    return _data_uri(copies[0])\n\n\ndef source_photo(meta):\n    p = meta.get("photo")\n    if isinstance(p, str) and p.strip():\n        p = p.strip()\n        if p.startswith(("http", "data:")):\n            return p\n        for d in _DOSSIERS:\n            if (d / p).is_file():\n                return _data_uri(d / p)\n    titre = meta.get("wiki")\n    if isinstance(titre, str) and titre.strip():\n        return photo_wikipedia(titre.strip())\n    return None\n\n\ndef avatar(meta):\n    src = source_photo(meta)\n    if src:\n        return f"<img class=\'av\' style=\'object-position:center top\' src=\'{src}\' referrerpolicy=\'no-referrer\'>"\n    ini = "".join(w[0] for w in str(meta.get("nom", "J")).split()[:2]).upper()\n    return f"<div class=\'av\'>{ini}</div>"\n'

chemin = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "app_premium.py"
s = chemin.read_text(encoding="utf-8")
if "def photo_wikipedia" in s:
    sys.exit("Déjà appliqué : rien à faire.")
motif = re.compile(r"def avatar\(meta\):.*?return f\"<div class='av'>\{ini\}</div>\"\n", re.S)
if not motif.search(s):
    sys.exit("Fonction avatar(meta) introuvable dans app_premium.py : envoyez-moi votre fichier.")
(chemin.parent / "app_avant_photos.py").write_text(s, encoding="utf-8")
s = motif.sub(lambda _: BLOC, s, count=1)
if "\nimport requests" not in s:
    s = s.replace("import base64\n", "import base64\nimport re\nimport requests\n", 1)
chemin.write_text(s, encoding="utf-8")
print("Photos ajoutées dans", chemin.name, "(copie de sécurité : app_avant_photos.py)")
