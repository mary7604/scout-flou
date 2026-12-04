import base64
import html as _html
import io
import json
import re
import time
import requests
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import moteur as m
from ajout_variable import formulaire_ajout
import outils as o

_T0 = time.perf_counter()
esc = _html.escape
VERT, ACCENT, GRIS = "#163B32", "#B7D96C", "#6B7A74"
NIV_COUL = {1: "#C0392B", 2: "#E67E22", 3: "#E0B400", 4: "#8DB92E", 5: "#3FA66B", 6: "#163B32"}
NIV_NOM = {1: "Faible", 2: "Limité", 3: "Correct", 4: "Bon", 5: "Très bon", 6: "Élite"}
COURTS = {"vitesse_max": "Vitesse max", "acc_0_5": "Accél. 0-5 m", "acc_0_10": "Accél. 0-10 m",
          "vitesse_chgt": "Changement de direction", "distance_dep": "Distance de déplacement",
          "temps_reaction": "Temps de réaction", "dribble": "Dribble"}


class _Noms(dict):
    """Noms lisibles : une variable ajoutée absente du dictionnaire prend son libellé."""
    def __missing__(self, k):
        return m.libelle(k)

    def get(self, k, defaut=None):
        if k in self:
            return self[k]
        lib = m.libelle(k)
        return lib if lib != k else defaut


COURTS = _Noms(COURTS)
COUL_B = "#E09F3E"

st.set_page_config(page_title="Scout flou", page_icon="", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap');
html,body,.stApp,[class*="css"]{font-family:'Inter',system-ui,sans-serif}
#MainMenu,footer{visibility:hidden}
header[data-testid="stHeader"]{background:transparent}
.stApp{background:#F3F5F4}
.block-container{padding:1.6rem 2.4rem 3rem;max-width:1250px}
.stApp,.stApp p,.stApp label,.stApp li,[data-testid="stMarkdownContainer"]{color:#1B2B26!important}
h1,h2,h3,h4{font-family:'Space Grotesk',sans-serif;color:#163B32!important;letter-spacing:-.01em}
[data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"] p{color:#6B7A74!important}

/* sidebar */
[data-testid="stSidebar"]{background:#FFFFFF;border-right:1px solid #E4E9E6}
.stApp [data-testid="stSidebar"] *{color:#1B2B26!important}
.stApp [data-testid="stSidebar"] h2{color:#163B32!important;font-family:'Space Grotesk',sans-serif;font-size:1.35rem}
.stApp [data-testid="stSidebar"] [data-testid="stCaptionContainer"] *{color:#6B7A74!important}
.stApp [data-testid="stSidebar"] hr{border-color:#E4E9E6}

/* menu : boutons pleine largeur */
.stApp [data-testid="stSidebar"] .stButton>button{
  width:100%;justify-content:flex-start;text-align:left;
  background:#EAF1EC;border:1px solid #D5E2DA;border-radius:10px;
  padding:.7rem 1rem;box-shadow:none;
  transition:background .2s ease,border-color .2s ease,transform .2s ease,box-shadow .2s ease}
.stApp [data-testid="stSidebar"] .stButton>button *{
  color:#163B32!important;font-weight:500;font-size:.93rem;text-align:left}
.stApp [data-testid="stSidebar"] .stButton>button:hover{
  background:#DCE9E0;border-color:#163B32;transform:translateX(5px);
  box-shadow:0 4px 12px rgba(22,59,50,.12)}
.stApp [data-testid="stSidebar"] .stButton>button:active{transform:translateX(5px) scale(.98)}
.stApp [data-testid="stSidebar"] .stButton>button:focus:not(:active){border-color:#163B32}
.stApp [data-testid="stSidebar"] .stButton>button[kind="primary"],
.stApp [data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-primary"]{
  background:#163B32;border-color:#163B32;
  box-shadow:inset 4px 0 0 #B7D96C}
.stApp [data-testid="stSidebar"] .stButton>button[kind="primary"] *,
.stApp [data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-primary"] *{
  color:#FFFFFF!important;font-weight:600}

/* animations */
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes jauge{from{stroke-dashoffset:var(--s)}to{stroke-dashoffset:0}}
@keyframes pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.08)}100%{transform:scale(1);opacity:1}}
@keyframes flotte{0%,100%{transform:translate(0,0)}50%{transform:translate(-18px,14px)}}
.block-container{animation:fadeUp .5s ease both}
.hero{animation:fadeUp .6s ease both}
.hero:after{animation:flotte 7s ease-in-out infinite}
.kpi,.pod{transition:transform .25s ease,box-shadow .25s ease;animation:fadeUp .6s ease both}
.kpi:hover,.pod:hover{transform:translateY(-4px);box-shadow:0 10px 24px rgba(22,59,50,.14)}
div[data-testid="stColumn"]:nth-child(2) .kpi,div[data-testid="stColumn"]:nth-child(2) .pod{animation-delay:.08s}
div[data-testid="stColumn"]:nth-child(3) .kpi,div[data-testid="stColumn"]:nth-child(3) .pod{animation-delay:.16s}
div[data-testid="stColumn"]:nth-child(4) .kpi{animation-delay:.24s}
div[data-testid="stVerticalBlockBorderWrapper"]{transition:transform .25s ease,box-shadow .25s ease}
div[data-testid="stVerticalBlockBorderWrapper"]:hover{box-shadow:0 8px 22px rgba(22,59,50,.10)}
.vrow .b i{transform-origin:left;animation:grow .9s cubic-bezier(.22,.8,.3,1) both}
.jarc{animation:jauge 1.1s cubic-bezier(.22,.8,.3,1) both}
.pill{animation:pop .45s ease both}
.av{transition:transform .25s ease}
.av:hover{transform:scale(1.08) rotate(-3deg)}
.lecture{animation:fadeUp .6s ease .15s both}
table.cl tr{animation:fadeUp .45s ease both}
table.cl tr:nth-child(2){animation-delay:.04s}table.cl tr:nth-child(3){animation-delay:.08s}
table.cl tr:nth-child(4){animation-delay:.12s}table.cl tr:nth-child(5){animation-delay:.16s}
table.cl tr:nth-child(6){animation-delay:.20s}table.cl tr:nth-child(7){animation-delay:.24s}
table.cl tr:nth-child(8){animation-delay:.28s}table.cl tr:nth-child(9){animation-delay:.32s}
table.cl tr:nth-child(n+10){animation-delay:.36s}
table.cl td{transition:background .2s ease}
.sb i{transform-origin:left;animation:grow .9s cubic-bezier(.22,.8,.3,1) both}
.stButton>button{transition:transform .2s ease,background .2s ease,color .2s ease}
.stButton>button:hover{transform:translateY(-1px)}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}

/* champs */
[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="input"] input,[data-baseweb="select"]>div{background:#fff!important;color:#163B32!important;-webkit-text-fill-color:#163B32!important}
[data-baseweb="input"],[data-baseweb="select"]>div{border:1px solid #D5DDD9!important;border-radius:10px!important}
[data-baseweb="select"] *{color:#163B32!important}
[data-testid="stNumberInput"] button{background:#F3F5F4!important;color:#163B32!important}
.stButton>button{background:#163B32;color:#fff!important;border:0;border-radius:10px;font-weight:600}
.stButton>button:hover{background:#0F2A23;color:#B7D96C!important}
div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border:1px solid #E4E9E6!important;border-radius:16px;box-shadow:0 2px 10px rgba(22,59,50,.05)}
/* composants */
.hero{background:linear-gradient(120deg,#0F2A23 0%,#163B32 60%,#2F6B57 100%);border-radius:18px;padding:1.6rem 2rem;margin-bottom:1.2rem;position:relative;overflow:hidden}
.hero:after{content:"";position:absolute;right:-40px;top:-40px;width:200px;height:200px;border-radius:50%;background:rgba(183,217,108,.18)}
.hero h1{color:#fff!important;margin:0;font-size:1.9rem}
.hero p{color:#B7D96C!important;margin:.3rem 0 0;font-size:.95rem}
.kpi{background:#fff;border:1px solid #E4E9E6;border-radius:16px;padding:1.1rem 1.3rem;box-shadow:0 2px 10px rgba(22,59,50,.05)}
.kpi .v{font-family:'Space Grotesk',sans-serif;font-size:2rem;font-weight:700;color:#163B32}
.kpi .l{color:#6B7A74;font-size:.82rem;text-transform:uppercase;letter-spacing:.05em}
.kpi{border-top:4px solid #B7D96C}
.id{display:flex;align-items:center;gap:1rem}
.av{width:78px;height:78px;border-radius:50%;background:#163B32;color:#B7D96C!important;display:flex;align-items:center;justify-content:center;font-size:1.7rem;font-weight:700;object-fit:cover;flex-shrink:0}
.id h2{margin:0;font-size:1.5rem}
.sous{color:#6B7A74!important;font-size:.88rem}
.pill{display:inline-block;color:#fff!important;border-radius:20px;padding:.2rem .85rem;font-size:.8rem;font-weight:600}
.pill *{color:#fff!important}
.vrow{display:flex;align-items:center;gap:.7rem;margin:.5rem 0;font-size:.85rem}
.vrow .n{width:165px;color:#6B7A74}
.vrow .b{flex:1;height:8px;background:#E8EFEA;border-radius:8px;overflow:hidden}
.vrow .b i{display:block;height:100%;border-radius:8px}
.vrow .x{width:70px;text-align:right;font-weight:600;color:#163B32}
.lecture{background:#F1F7E2;border-left:4px solid #B7D96C;border-radius:8px;padding:.7rem 1rem;margin:.6rem 0;font-size:.9rem}
.lecture,.lecture *{color:#163B32!important}
.pod{background:#fff;border:1px solid #E4E9E6;border-radius:16px;padding:1.1rem;text-align:center;box-shadow:0 2px 10px rgba(22,59,50,.05)}
.pod .rg{font-size:1.8rem}
.pod .nm{font-weight:700;color:#163B32;font-size:1.05rem}
.pod .sc{font-family:'Space Grotesk',sans-serif;font-size:1.8rem;font-weight:700;color:#163B32}
table.cl{width:100%;border-collapse:collapse;background:#fff;border-radius:14px;overflow:hidden;border:1px solid #E4E9E6}
table.cl th{background:#163B32;color:#fff!important;text-align:left;padding:.7rem 1rem;font-size:.8rem;text-transform:uppercase;letter-spacing:.04em}
table.cl td{padding:.6rem 1rem;border-bottom:1px solid #EEF2F0;font-size:.9rem}
table.cl tr:hover td{background:#F7FAF8}
.sb{height:8px;background:#E8EFEA;border-radius:8px;overflow:hidden;min-width:120px}
.sb i{display:block;height:100%;border-radius:8px}

/* boutons de la zone principale : texte lisible (blanc sur vert, accent au survol, gris si désactivé) */
.stApp .stButton>button *,.stApp .stDownloadButton>button *{color:#FFFFFF!important}
.stApp .stButton>button:hover *,.stApp .stDownloadButton>button:hover *{color:#B7D96C!important}
.stApp .stDownloadButton>button{background:#163B32;border:0;border-radius:10px;font-weight:600}
.stApp .stButton>button:disabled{background:#E4E9E6}
.stApp .stButton>button:disabled *{color:#8A9690!important}

/* niveau nuancé */
.nuance{display:flex;height:12px;border-radius:8px;overflow:hidden;background:#E8EFEA;margin:.4rem 0}
.nuance i{display:block;height:100%;transform-origin:left;animation:grow .9s cubic-bezier(.22,.8,.3,1) both}
.nl{font-size:.82rem;margin:.2rem 0}

/* carte joueur */
@keyframes brille{0%{transform:translateX(-130%)}55%,100%{transform:translateX(230%)}}
@keyframes montee{from{transform:scaleY(0)}to{transform:scaleY(1)}}
.carte{position:relative;overflow:hidden;width:100%;max-width:330px;margin:0 auto;border-radius:22px;padding:1.1rem 1.3rem 1rem;
  box-shadow:0 10px 26px rgba(22,59,50,.22);transition:transform .3s ease;animation:pop .5s ease both}
.carte:hover{transform:translateY(-4px) rotate(-.6deg)}
.carte:before{content:"";position:absolute;top:0;left:0;width:45%;height:100%;pointer-events:none;
  background:linear-gradient(100deg,transparent,rgba(255,255,255,.30),transparent);animation:brille 6s ease-in-out infinite}
.carte .haut{display:flex;align-items:center;justify-content:space-between;gap:.8rem}
.carte .sc{font-family:'Space Grotesk',sans-serif;font-size:2.8rem;font-weight:700;line-height:1}
.carte .pos{font-size:.8rem;font-weight:700;letter-spacing:.14em;margin-top:.2rem}
.carte .nv{font-size:.68rem;font-weight:700;letter-spacing:.08em;margin-top:.5rem;line-height:1.35}
.carte .nom{font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:1.25rem;text-transform:uppercase;text-align:center;margin-top:.7rem}
.carte .det{text-align:center;font-size:.8rem;opacity:.85;margin-top:.1rem}
.carte .sep{height:1px;background:currentColor;opacity:.3;margin:.7rem 0}
.carte .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:.5rem .3rem;text-align:center}
.carte .cs b{display:block;font-family:'Space Grotesk',sans-serif;font-size:1.25rem;line-height:1.1}
.carte .cs span{font-size:.66rem;font-weight:600;letter-spacing:.08em;opacity:.85}

/* histogramme (accueil) */
.hist{display:flex;gap:.6rem;align-items:flex-end}
.hc{flex:1;display:flex;flex-direction:column;align-items:center;gap:.25rem}
.hb{width:100%;height:150px;display:flex;align-items:flex-end;background:#F3F6F4;border-radius:8px;overflow:hidden}
.hb i{display:block;width:100%;border-radius:8px 8px 0 0;transform-origin:bottom;animation:montee .9s cubic-bezier(.22,.8,.3,1) both}
.hv{font-family:'Space Grotesk',sans-serif;font-weight:700;color:#163B32;font-size:1.1rem}
.hl{color:#163B32;font-weight:700;font-size:.85rem}
.hn{color:#6B7A74;font-size:.72rem}

/* étapes du calcul */
.steps{display:flex;gap:.5rem;margin:.6rem 0 .4rem}
.etp{flex:1;display:flex;align-items:center;gap:.55rem;padding:.55rem .8rem;border-radius:10px;background:#EAF1EC;color:#6B7A74;font-size:.85rem;transition:background .3s ease,color .3s ease}
.etp b{width:24px;height:24px;border-radius:50%;background:#C9D3CE;color:#fff;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.etp.ok b{background:#3FA66B}
.etp.on{background:#163B32;color:#fff;font-weight:600}
.etp.on b{background:#B7D96C;color:#163B32}
</style>""", unsafe_allow_html=True)

variables, regles = m.charger("variables.json"), m.charger("regles.json")


# ---------- Outils de calcul ----------
@st.cache_data(show_spinner=False)
def _csv_base(chemin, modif):
    return pd.read_csv(chemin)


def base():
    if "import" in st.session_state:
        return st.session_state["import"]
    p = m.DATA / "joueurs.csv"
    return _csv_base(str(p), p.stat().st_mtime)


def nettoyer(j):
    return {k: min(max(m._valeur(j, k, variables), variables[k]["min"]), variables[k]["max"]) for k in m.BRUTES}


def analyser(j):
    return m.evaluer(nettoyer(j), variables, regles)


def num(res):
    return int(res["niveau"].replace("niveau", ""))


def nuance(res):
    """Niveau nuancé : part de chaque niveau voisin, [(niveau, %)] du plus au moins important (somme = 100)."""
    deg = res.get("degres") or m.fuzzifier(res["score"], variables["niveau"])
    tot = sum(deg.values())
    if tot <= 0:
        return [(num(res), 100)]
    liste = sorted(((int(t.replace("niveau", "")), d / tot * 100) for t, d in deg.items() if d > 0), key=lambda x: -x[1])
    liste = [(n, round(p)) for n, p in liste if round(p) >= 1]
    liste[0] = (liste[0][0], liste[0][1] + 100 - sum(p for _, p in liste))  # la somme fait toujours 100
    return liste


def norm(k, x):
    v = (x - variables[k]["min"]) / (variables[k]["max"] - variables[k]["min"])
    return 1 - v if k == "temps_reaction" else v


@st.cache_data(show_spinner=False)
def _classement(df, cle_variables, cle_regles):
    """cle_variables / cle_regles ne servent que de clé de cache : tout recalcul quand elles changent."""
    lignes = []
    for _, r in df.iterrows():
        res = analyser(r.to_dict())
        nu = nuance(res)
        lignes.append({"nom": r.get("nom", "?"), "club": r.get("club", ""), "age": r.get("age", ""),
                       "niveau": num(res), "score": round(res["score"], 1), "pct": nu[0][1],
                       "voisin": nu[1][0] if len(nu) > 1 else 0, "pct_voisin": nu[1][1] if len(nu) > 1 else 0})
    return pd.DataFrame(lignes).sort_values("score", ascending=False).reset_index(drop=True)


def classement(df):
    return _classement(df, json.dumps(variables, sort_keys=True), json.dumps(regles, sort_keys=True))


# ---------- Outils d'affichage ----------
def hero(titre, sous):
    st.markdown(f"<div class='hero'><h1>{titre}</h1><p>{sous}</p></div>", unsafe_allow_html=True)


def pill(n):
    return f"<span class='pill' style='background:{NIV_COUL[n]}'>Niveau {n} · {NIV_NOM[n]}</span>"


def pill_n(r):
    """Pastille du niveau + part du niveau voisin (ligne du classement)."""
    n = int(r["niveau"])
    reste = f" <span class='sous'>{int(r['pct'])} %" + (f" · proche N{int(r['voisin'])} ({int(r['pct_voisin'])} %)" if r["voisin"] else "") + "</span>"
    return pill(n) + reste


def propre(x):
    """Texte d'une cellule, prêt à être inséré dans du HTML (échappé)."""
    return "" if str(x) in ("nan", "None", "") else esc(str(x))


# ---------- Photos (ajouté) : fichier local, sinon Wikipédia (téléchargée une seule fois) ----------
_RACINE = Path(__file__).parent
_AUTO = _RACINE / "assets" / "photos" / "auto"
_DOSSIERS = [_RACINE / "assets" / "photos", _AUTO, m.DATA / "photos", m.DATA, _RACINE]
_UA = {"User-Agent": "ScoutFlou/1.0 (projet universitaire; https://github.com/mary7604/scout-flou) python-requests"}
_MIME = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp", "gif": "gif"}


@st.cache_data(show_spinner=False)
def _vignette(chemin, modif):
    """Photo réduite à 260 px (JPEG léger), calculée une seule fois par fichier."""
    try:
        from PIL import Image
        img = Image.open(chemin)
        img.thumbnail((260, 260))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, "JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        f = Path(chemin)
        if f.stat().st_size > 300_000:  # trop lourde pour être renvoyée à chaque clic
            return None
        return f"data:image/{_MIME.get(f.suffix[1:].lower(), 'jpeg')};base64," + base64.b64encode(f.read_bytes()).decode()


def _data_uri(f):
    return _vignette(str(f), f.stat().st_mtime)


@st.cache_resource
def _echecs():
    """Photos Wikipédia introuvables : {titre: heure}, mémorisées pour toutes les sessions (nouvel essai après 10 min)."""
    return {}


def photo_wikipedia(titre):
    """Photo de l'article Wikipédia, téléchargée une fois dans assets/photos/auto (ensuite visible hors ligne)."""
    slug = re.sub(r"[^a-z0-9]+", "_", titre.lower()).strip("_")
    copies = list(_AUTO.glob(slug + ".*")) if _AUTO.exists() else []
    if not copies:
        echecs = _echecs()
        if time.time() - echecs.get(titre, 0) < 600:
            return None
        try:
            r = requests.get("https://en.wikipedia.org/w/api.php", headers=_UA, timeout=8, params={
                "action": "query", "format": "json", "redirects": 1, "titles": titre,
                "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": 400})
            url = (next(iter(r.json()["query"]["pages"].values())).get("thumbnail") or {}).get("source")
            if not url:
                echecs[titre] = time.time()
                return None
            img = requests.get(url, headers=_UA, timeout=15)
            img.raise_for_status()
            ext = url.split("?")[0].rsplit(".", 1)[-1].lower()
            ext = ext if ext in _MIME else "jpg"
            _AUTO.mkdir(parents=True, exist_ok=True)
            copies = [_AUTO / f"{slug}.{ext}"]
            copies[0].write_bytes(img.content)
        except Exception:
            echecs[titre] = time.time()
            return None
    return _data_uri(copies[0])


def source_photo(meta):
    p = meta.get("photo")
    if isinstance(p, str) and p.strip():
        p = p.strip()
        if p.startswith(("http", "data:")):
            return p
        for d in _DOSSIERS:
            if (d / p).is_file():
                return _data_uri(d / p)
    titre = meta.get("wiki")
    if isinstance(titre, str) and titre.strip():
        return photo_wikipedia(titre.strip())
    return None


def avatar(meta, taille=78, extra=""):
    src = source_photo(meta)
    dim = f"width:{taille}px;height:{taille}px;{extra}"
    if src:
        return f"<img class='av' style='object-position:center top;{dim}' src='{src}' referrerpolicy='no-referrer'>"
    ini = esc("".join(w[0] for w in str(meta.get("nom", "J")).split()[:2]).upper())
    return f"<div class='av' style='{dim}font-size:{taille * 0.35:.0f}px'>{ini}</div>"


def jauge_svg(score, n):
    L = 251.3
    arc = "M20 100 A80 80 0 0 1 180 100"
    return (f"<svg viewBox='0 0 200 120' width='100%' style='max-width:250px;display:block;margin:auto'>"
            f"<path d='{arc}' fill='none' stroke='#E4E9E6' stroke-width='16' stroke-linecap='round'/>"
            f"<path d='{arc}' fill='none' stroke='{NIV_COUL[n]}' stroke-width='16' stroke-linecap='round' "
            f"stroke-dasharray='{score / 100 * L:.1f} {L}' class='jarc' style='--s:{score / 100 * L:.1f}'/>"
            f"<text x='100' y='88' text-anchor='middle' font-size='36' font-weight='700' fill='#163B32'>{score:.0f}</text>"
            f"<text x='100' y='108' text-anchor='middle' font-size='11' fill='#6B7A74'>score sur 100</text></svg>")


def barres(j, coul=VERT):
    j = nettoyer(j)
    out = ""
    for k in m.BRUTES:
        v = variables[k]
        out += (f"<div class='vrow'><span class='n'>{COURTS[k]}</span><span class='b'><i style='width:{norm(k, j[k]) * 100:.0f}%;"
                f"background:{coul}'></i></span><span class='x'>{j[k]:g} {v['unite']}</span></div>")
    return out


def fiche(meta, res, j):
    n = num(res)
    st.markdown(carte(meta, res, j)
                + f"<div style='margin:1rem 0 .4rem'>{jauge_svg(res['score'], n)}</div>"
                + barre_nuance(res) + "<div style='height:.5rem'></div>" + barres(j), unsafe_allow_html=True)


def radar(joueurs):
    cles = m.BRUTES
    ang = np.linspace(0, 2 * np.pi, len(cles), endpoint=False).tolist()
    fig, ax = plt.subplots(figsize=(4.6, 4.6), subplot_kw={"polar": True})
    fig.patch.set_alpha(0)
    ax.set_facecolor("#FAFBFA")
    for nom, j, coul in joueurs:
        j = nettoyer(j)
        vals = [norm(k, j[k]) for k in cles]
        ax.plot(ang + ang[:1], vals + vals[:1], color=coul, lw=2.2)
        ax.fill(ang + ang[:1], vals + vals[:1], color=coul, alpha=.22, label=nom)
    ax.set_xticks(ang)
    ax.set_xticklabels([COURTS[k].replace(" ", "\n", 1) for k in cles], fontsize=8, color=VERT)
    ax.set_ylim(0, 1)
    ax.set_yticks([.25, .5, .75])
    ax.set_yticklabels([])
    ax.grid(color="#E4E9E6")
    ax.spines["polar"].set_color("#E4E9E6")
    if len(joueurs) > 1:
        ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2, fontsize=9)
    return fig


def afficher_radar(fig, largeur=(1, 2, 1)):
    """Affiche le radar dans une colonne centrale pour qu'il ne remplisse pas toute la largeur."""
    _, centre, _ = st.columns(largeur)
    with centre:
        st.pyplot(fig)
    plt.close(fig)


def graphique_defuzz(var, forces, centre):
    couleurs = ["#163B32", "#2E86AB", "#E09F3E", "#9E2A2B", "#5E9E6B", "#7B2CBF"]
    xs, mu = m.courbe_agregee(var, forces)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for k, (t, p) in enumerate(var["termes"].items()):
        complet = [m.trapeze(x, *p) for x in xs]
        ax.plot(xs, complet, color="#C9D3CE", lw=1, ls="--")
        f = forces.get(t, 0)
        if f > 0:
            ax.plot(xs, np.minimum(f, complet), color=couleurs[k % 6], lw=2.4, label=f"{t} (force {f:.2f})")
    ax.fill_between(xs, mu, color=ACCENT, alpha=.55, label="zone agrégée (max)")
    ax.axvline(centre, color="#D62828", lw=2, label=f"centre de gravité = {centre:.1f}")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_xlim(var["min"], var["max"])
    ax.set_ylim(0, 1.05)
    ax.set_xlabel(var["unite"], color=GRIS)
    ax.legend(frameon=False, fontsize=9, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    return fig


def schema(valeurs=None, res=None):
    sorties = {c["sortie"]: n for n, c in m.SIFS.items()}
    d = ["digraph {", "rankdir=LR;", 'bgcolor="transparent";',
         'node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#E4E9E6"];']
    for nom, cfg in m.SIFS.items():
        lab = f"SIF {nom}" + (f"\\n{res['trace'][nom]['valeur']:.1f}" if res else "")
        d.append(f'"sif_{nom}" [label="{lab}", fillcolor="#163B32", fontcolor="white"];')
        for e in cfg["entrees"]:
            if e in sorties:
                d.append(f'"sif_{sorties[e]}" -> "sif_{nom}";')
            else:
                lab_e = e if not valeurs else f"{e}\\n{float(valeurs[e]):g}"
                d.append(f'"in_{e}" [label="{lab_e}", fillcolor="#B7D96C", fontcolor="#163B32"];')
                d.append(f'"in_{e}" -> "sif_{nom}";')
    texte = f"Niveau {num(res)}" if res else "Niveau 1 à 6"
    d += [f'"out" [label="{texte}", fillcolor="white", fontcolor="#163B32"];', '"sif_niveau" -> "out";', "}"]
    return "\n".join(d)


def choisir_joueur(cle):
    mode = st.radio("Source des données", ["De la base", "Saisie manuelle"], horizontal=True, key=f"mode_{cle}")
    if mode == "De la base":
        df = base()
        nom = st.selectbox("Joueur", df["nom"], key=f"sel_{cle}")
        ligne = df[df["nom"] == nom].iloc[0].to_dict()
        return ligne, ligne
    nom = st.text_input("Nom du joueur", key=f"nom_{cle}")

    cs, joueur = st.columns(4), {}
    for i, k in enumerate(m.BRUTES):
        v = variables[k]
        joueur[k] = cs[i % 4].number_input(
            f"{COURTS[k]} ({v['unite']})",
            float(v["min"]),
            float(v["max"]),
            float(v["min"] + (v["max"] - v["min"]) / 2),
            key=f"man_{cle}_{k}"
        )

    return {"nom": nom.strip() or "Joueur saisi"}, joueur


# ---------- Carte joueur, terrain, tableau de bord, étapes du calcul ----------
_BRONZE = ("linear-gradient(150deg,#7A4A20,#C98B4E 50%,#7A4A20)", "#FFF8EE", "#F6DDB8")
_ARGENT = ("linear-gradient(150deg,#7F8C93,#E3E8EB 50%,#7F8C93)", "#1B2B26", "#163B32")
_OR = ("linear-gradient(150deg,#A87400,#F4D76B 50%,#A87400)", "#3B2A00", "#3B2A00")
_ELITE = ("linear-gradient(150deg,#0B1F1A,#2F6B57 50%,#0B1F1A)", "#FFFFFF", "#B7D96C")
CARTES = {1: _BRONZE, 2: _BRONZE, 3: _ARGENT, 4: _ARGENT, 5: _OR, 6: _ELITE}
ABREV = {"vitesse_max": "VIT", "acc_0_5": "AC5", "acc_0_10": "A10", "vitesse_chgt": "CHG",
         "distance_dep": "DIS", "temps_reaction": "RÉA", "dribble": "DRI"}


def carte(meta, res, j):
    """Carte façon jeu vidéo : couleur selon le niveau (bronze, argent, or, élite), 7 stats sur 99."""
    n = num(res)
    fond, txt, acc = CARTES[n]
    jn = nettoyer(j)
    nom = esc(str(meta.get("nom", "Joueur saisi")))
    club, age = propre(meta.get("club", "")), propre(meta.get("age", ""))
    det = " · ".join(x for x in (club, f"{age} ans" if age else "") if x) or "Ailier gauche"
    nu = nuance(res)
    voisin = f"<br>proche du niveau {nu[1][0]} ({nu[1][1]} %)" if len(nu) > 1 else ""
    stats = "".join(f"<div class='cs'><b style='color:{acc}'>{round(norm(k, jn[k]) * 99)}</b>"
                    f"<span>{ABREV.get(k, k[:3].upper())}</span></div>" for k in m.BRUTES)
    return (f"<div class='carte' style='background:{fond};color:{txt}'>"
            f"<div class='haut'><div><div class='sc'>{res['score']:.0f}</div><div class='pos'>AG</div>"
            f"<div class='nv' style='color:{acc}'>NIVEAU {n} · {nu[0][1]} %<br>{NIV_NOM[n].upper()}{voisin}</div></div>"
            f"{avatar(meta, 108, 'border:3px solid rgba(255,255,255,.8);')}</div>"
            f"<div class='nom'>{nom}</div><div class='det'>{det}</div><div class='sep'></div>"
            f"<div class='stats'>{stats}</div></div>")


def barre_nuance(res):
    """Barre empilée : part de chaque niveau pour le score du joueur."""
    nu = nuance(res)
    segs = "".join(f"<i style='width:{p}%;background:{NIV_COUL[n]}' title='Niveau {n} : {p} %'></i>" for n, p in nu)
    txt = " · ".join(f"<b>Niveau {n}</b> {NIV_NOM[n]} {p} %" for n, p in nu)
    note = ("Joueur à la frontière entre deux niveaux : à suivre." if len(nu) > 1 and nu[0][1] < 60
            else "Niveau net." if len(nu) == 1 else "Niveau plutôt net, avec un voisin proche.")
    return (f"<div class='sous' style='margin-top:.9rem'><b>Niveau nuancé</b></div><div class='nuance'>{segs}</div>"
            f"<div class='nl'>{txt}</div><div class='sous'>{note}</div>")


def terrain_svg(points):
    """Terrain vu de dessus (l'attaque va vers la droite : le couloir gauche est en haut).
    points : liste de (étiquette, nom, niveau[, niveau voisin]) ; l'anneau prend la couleur du niveau voisin."""
    W, H = 340, 220
    ln = "stroke='#FFFFFF' stroke-opacity='.8' stroke-width='1.5' fill='none'"
    s = [f"<svg viewBox='0 0 {W} {H}' width='100%' style='max-width:560px;display:block;margin:auto'>",
         f"<rect width='{W}' height='{H}' rx='10' fill='#2F7D4F'/>"]
    s += [f"<rect x='{10 + i * 40}' y='10' width='40' height='200' fill='#FFFFFF' fill-opacity='.05'/>" for i in range(0, 8, 2)]
    s += [f"<rect x='10' y='10' width='320' height='200' {ln}/>", f"<line x1='170' y1='10' x2='170' y2='210' {ln}/>",
          f"<circle cx='170' cy='110' r='26' {ln}/>",
          f"<rect x='10' y='55' width='50' height='110' {ln}/>", f"<rect x='10' y='82' width='18' height='56' {ln}/>",
          f"<rect x='280' y='55' width='50' height='110' {ln}/>", f"<rect x='312' y='82' width='18' height='56' {ln}/>"]
    s += [f"<rect x='170' y='10' width='160' height='56' fill='{ACCENT}' fill-opacity='.28'/>",
          "<text x='225' y='78' text-anchor='middle' font-size='9' font-weight='700' fill='#FFFFFF' fill-opacity='.9'>COULOIR GAUCHE</text>",
          "<text x='170' y='204' text-anchor='middle' font-size='9' fill='#FFFFFF' fill-opacity='.8'>sens de l'attaque  ▶</text>"]
    n = len(points)
    if n == 1:
        pos = [(262, 30)]
    else:
        pos = [(300 - i * (110 / max(n - 1, 1)), 28 if i % 2 == 0 else 48) for i in range(n)]
    for pt, (x, y) in zip(points, pos):
        lab, nom, niv = pt[:3]
        anneau = NIV_COUL[pt[3]] if len(pt) > 3 and pt[3] else "#FFFFFF"
        s.append(f"<g style='transform-box:fill-box;transform-origin:center' class='pop'>"
                 f"<circle cx='{x:.0f}' cy='{y}' r='12' fill='{NIV_COUL[niv]}' stroke='{anneau}' stroke-width='3'/>"
                 f"<text x='{x:.0f}' y='{y + 4}' text-anchor='middle' font-size='11' font-weight='700' fill='#FFFFFF'>{esc(str(lab))}</text></g>")
        if n == 1:
            s.append(f"<text x='{x:.0f}' y='{y + 25}' text-anchor='middle' font-size='10' font-weight='700' fill='#FFFFFF'>{esc(str(nom))}</text>")
    return "".join(s) + "</svg>"


def histogramme(cl):
    cnt = cl["niveau"].value_counts()
    mx = max(int(cnt.max()), 1) if len(cnt) else 1
    cols = ""
    for n in range(1, 7):
        c = int(cnt.get(n, 0))
        cols += (f"<div class='hc'><span class='hv'>{c}</span><div class='hb'><i style='height:{c / mx * 100:.0f}%;"
                 f"background:{NIV_COUL[n]}'></i></div><span class='hl'>N{n}</span><span class='hn'>{NIV_NOM[n]}</span></div>")
    return f"<div class='hist'>{cols}</div>"


def tuile(val, lab, bon=True):
    coul = "#B7D96C" if bon else "#C0392B"
    return f"<div class='kpi' style='border-top-color:{coul}'><div class='v'>{val}</div><div class='l'>{lab}</div></div>"


def flash(texte, genre="success"):
    """Message affiché au prochain affichage de la page (survit à st.rerun)."""
    st.session_state["flash"] = (genre, texte)


def montrer_flash():
    if "flash" in st.session_state:
        genre, texte = st.session_state.pop("flash")
        getattr(st, genre)(texte)


ETAPES = ["Fuzzification", "Règles", "Défuzzification"]


def aller_etape(delta):
    st.session_state["etape"] = min(max(st.session_state.get("etape", 0) + delta, 0), len(ETAPES) - 1)


def stepper(i):
    out = "".join(f"<div class='etp {'on' if k == i else ('ok' if k < i else '')}'><b>{'✓' if k < i else k + 1}</b>"
                  f"<span>{nom}</span></div>" for k, nom in enumerate(ETAPES))
    return f"<div class='steps'>{out}</div>"


def etapes_calcul(res, vals):
    """Le calcul en 3 étapes, un système d'inférence à la fois, avec Précédent / Suivant."""
    trace = res["trace"]
    if st.session_state.get("sif_calc") not in trace:
        st.session_state["sif_calc"] = "niveau" if "niveau" in trace else next(iter(trace))
    nom_sif = st.radio("Système d'inférence", list(trace), horizontal=True, key="sif_calc",
                       format_func=lambda s: f"SIF {s} → {trace[s]['valeur']:.1f}")
    tr = trace[nom_sif]
    i = min(st.session_state.setdefault("etape", 0), len(ETAPES) - 1)
    st.markdown(stepper(i), unsafe_allow_html=True)
    b1, b2, _ = st.columns([1, 1, 4])
    b1.button("◀ Précédent", key="etp_prev", on_click=aller_etape, args=(-1,), disabled=i == 0)
    b2.button("Suivant ▶", key="etp_next", on_click=aller_etape, args=(1,), disabled=i == len(ETAPES) - 1)

    if i == 0:
        st.markdown("<div class='lecture'><b>Étape 1 · Fuzzification</b> : chaque mesure est traduite en degrés "
                    "entre 0 et 1 (par exemple 0,7 « fort » et 0,3 « moyen »).</div>", unsafe_allow_html=True)
        items = list(tr["fuzz"].items())
        for col, part in zip(st.columns(2), (items[::2], items[1::2])):
            h = ""
            for var, termes in part:
                u = variables[var]["unite"] if var in variables else ""
                v = vals.get(var)
                tete = COURTS.get(var, var) + (f" · {float(v):.1f} {u}" if v is not None else "")
                h += f"<div class='sous' style='margin-top:.8rem'><b>{esc(tete)}</b></div>"
                for t, d in termes.items():
                    h += (f"<div class='vrow'><span class='n' style='width:90px'>{esc(str(t))}</span><span class='b'>"
                          f"<i style='width:{d * 100:.0f}%;background:{VERT if d > 0 else '#E8EFEA'}'></i></span>"
                          f"<span class='x'>{d:.2f}</span></div>")
            col.markdown(h, unsafe_allow_html=True)
    elif i == 1:
        st.markdown("<div class='lecture'><b>Étape 2 · Règles</b> : chaque règle dont les conditions sont vraies se "
                    "déclenche, avec une force entre 0 et 1 selon les degrés de ses conditions.</div>", unsafe_allow_html=True)
        actives = sorted([r for r in tr["regles"] if r["force"] > 0], key=lambda r: -r["force"])
        if actives:
            avec_poids = any(r["regle"].get("poids", 1) != 1 for r in actives)
            lignes = [{"SI": " ET ".join(f"{v} = {t}" for v, t in r["regle"]["si"].items()),
                       "ALORS": r["regle"]["alors"], "force": round(r["force"], 2),
                       **({"poids": r["regle"].get("poids", 1)} if avec_poids else {})} for r in actives[:10]]
            st.dataframe(pd.DataFrame(lignes), hide_index=True)
            if len(actives) > 10:
                st.caption(f"10 règles affichées sur {len(actives)} déclenchées.")
        else:
            st.warning("Aucune règle déclenchée : ajoutez des règles pour ce cas.")
    else:
        sortie = m.SIFS[nom_sif]["sortie"]
        st.markdown(f"<div class='lecture'><b>Étape 3 · Défuzzification</b> : les résultats des règles sont "
                    f"superposés (zone verte), et le centre de gravité (ligne rouge) donne la valeur finale : "
                    f"<b>{tr['valeur']:.1f}</b>{' → ' + pill(num(res)) if nom_sif == 'niveau' else ''}.</div>",
                    unsafe_allow_html=True)
        if any(r["force"] > 0 for r in tr["regles"]):
            afficher_radar(graphique_defuzz(variables[sortie], tr["forces"], tr["valeur"]), (1, 3, 1))
        else:
            st.warning("Aucune règle déclenchée : ajoutez des règles pour ce cas.")


# ---------- Menu ----------
st.sidebar.markdown("## Scout flou")
st.sidebar.caption("Niveau d'un ailier gauche · logique floue de Mamdani")
PAGES = ["Accueil", "Données", "Variables", "Règles", "Analyse", "Classement", "Comparer"]
st.session_state.setdefault("page", "Accueil")


def aller(p):
    st.session_state["page"] = p


for p in PAGES:
    kw = dict(key=f"nav_{p}", type="primary" if st.session_state["page"] == p else "secondary",
              on_click=aller, args=(p,))
    try:
        st.sidebar.button(p, width="stretch", **kw)
    except TypeError:  # anciennes versions de Streamlit
        st.sidebar.button(p, use_container_width=True, **kw)
page = st.session_state["page"]
st.sidebar.markdown("---")
st.sidebar.caption("Projet SIF · Systèmes d'inférence flous")
afficher_temps = st.sidebar.checkbox("Mesurer le temps d'affichage", key="debug_temps")

# ---------- Accueil ----------
if page == "Accueil":
    hero("Scout flou · ailier gauche", "Évaluez le niveau (1 à 6) d'un joueur grâce à la logique floue.")
    df = base()
    cl = classement(df)
    k = st.columns(4)
    for col, (val, lab) in zip(k, [(len(df), "Joueurs"), (len(m.SIFS), "Systèmes flous"),
                                   (sum(len(r) for r in regles.values()), "Règles"),
                                   (f"{cl['score'].mean():.0f}" if len(cl) else "–", "Score moyen /100")]):
        col.markdown(f"<div class='kpi'><div class='v'>{val}</div><div class='l'>{lab}</div></div>",
                     unsafe_allow_html=True)
    st.markdown("<div class='lecture'><b>Comment ça marche ?</b> Les mesures du joueur sont d'abord transformées en "
                "degrés (faible, moyen, fort), puis des règles SI… ALORS les combinent, et un calcul final "
                "(centre de gravité) donne un score sur 100, converti en niveau, avec la part de chaque niveau voisin (niveau nuancé).</div>", unsafe_allow_html=True)
    if len(cl):
        g, d = st.columns([1.25, 1])
        with g, st.container(border=True):
            st.subheader("Répartition des niveaux")
            st.markdown(histogramme(cl), unsafe_allow_html=True)
            st.caption(f"{len(cl)} joueurs évalués · niveau le plus fréquent : "
                       f"N{int(cl['niveau'].value_counts().idxmax())} ({NIV_NOM[int(cl['niveau'].value_counts().idxmax())]}).")
        with d, st.container(border=True):
            st.subheader("Meilleur joueur")
            meilleur = df[df["nom"] == cl.iloc[0]["nom"]].iloc[0].to_dict()
            st.markdown(carte(meilleur, analyser(meilleur), meilleur), unsafe_allow_html=True)
        clubs = cl[cl["club"].notna() & (cl["club"].astype(str).str.strip() != "")]
        if len(clubs):
            par_club = clubs.groupby("club")["score"].agg(["mean", "count"]).sort_values("mean", ascending=False).head(8)
            with st.container(border=True):
                st.subheader("Score moyen par club")
                st.markdown("".join(
                    f"<div class='vrow'><span class='n'>{esc(str(club))} ({int(r['count'])})</span><span class='b'>"
                    f"<i style='width:{r['mean']:.0f}%;background:{VERT}'></i></span>"
                    f"<span class='x'>{r['mean']:.1f}</span></div>" for club, r in par_club.iterrows()),
                    unsafe_allow_html=True)
    with st.container(border=True):
        st.subheader("Architecture des systèmes")
        st.graphviz_chart(schema())

# ---------- Données ----------
elif page == "Données":
    hero("Données des joueurs", "Importez des données réelles, associez les colonnes, puis calibrez les plages des variables.")
    montrer_flash()
    with st.container(border=True):
        st.markdown("**1 · Importer un fichier CSV**")
        st.caption("Colonnes attendues : nom, club, age + " + ", ".join(m.BRUTES)
                   + ". Si votre fichier utilise d'autres noms (export FBref, Wyscout, GPS…), associez-les ci-dessous.")
        f = st.file_uploader("Fichier CSV", type=["csv"], label_visibility="collapsed")
        if f is not None:
            brut = None
            try:
                f.seek(0)
                brut = pd.read_csv(f, sep=None, engine="python")
            except Exception as e:
                st.error(f"Lecture impossible : {e}")
            if brut is not None:
                colonnes = list(brut.columns)
                options = ["—"] + colonnes
                st.markdown("**Correspondance des colonnes**")
                corr, cs = {}, st.columns(4)
                for i, cible in enumerate(["nom", "club", "age"] + list(m.BRUTES)):
                    devine = o.deviner_colonne(cible, colonnes)
                    choix = cs[i % 4].selectbox(COURTS.get(cible, cible), options,
                                                index=options.index(devine) if devine else 0,
                                                key=f"map_{f.name}_{f.size}_{cible}")
                    corr[cible] = None if choix == "—" else choix
                manque = [COURTS[k] for k in m.BRUTES if corr[k] is None]
                if manque:
                    st.warning("Colonnes à associer : " + ", ".join(manque))
                if st.button("Importer ces données", disabled=bool(manque)):
                    df2, ignores = o.standardiser(brut, corr, m.BRUTES)
                    if df2.empty:
                        st.error("Aucune ligne exploitable (valeurs manquantes ou non numériques).")
                    else:
                        st.session_state["import"] = df2
                        msg = f"{len(df2)} joueurs importés : ils sont utilisés dans toutes les pages."
                        if ignores:
                            msg += f" {ignores} ligne(s) ignorée(s) : valeurs manquantes ou non numériques."
                        flash(msg)
                        st.rerun()
        if "import" in st.session_state and st.button("Revenir à la base fictive"):
            del st.session_state["import"]
            st.rerun()

    with st.container(border=True):
        st.markdown("**2 · Calibrer les plages sur les données**")
        st.caption("Le min et le max de chaque mesure définissent les ensembles flous. Mesurez-les sur vos données "
                   "réelles : plage observée (percentiles 1 à 99) élargie de 5 %.")
        if "import" not in st.session_state:
            st.info("Importez d'abord un fichier de données réelles pour calibrer les plages.")
        else:
            tab = o.plages_proposees(base(), m.BRUTES, variables)
            st.dataframe(pd.DataFrame([{
                "Mesure": COURTS.get(r["variable"], r["variable"]), "Unité": variables[r["variable"]]["unite"],
                "Min actuel": r["min_actuel"], "Max actuel": r["max_actuel"],
                "Min données": r["min_donnees"], "Max données": r["max_donnees"],
                "Min proposé": r["min_propose"], "Max proposé": r["max_propose"],
                "Hors plage (%)": r["hors_plage_pct"]} for r in tab]), hide_index=True)
            hors = [COURTS.get(r["variable"], r["variable"]) for r in tab if r["hors_plage_pct"] > 0]
            if hors:
                st.warning("Des valeurs sortent de la plage actuelle (elles sont ramenées au bord) : " + ", ".join(hors) + ".")
            adapter = st.checkbox("Adapter aussi les trapèzes proportionnellement (recommandé)", value=True)
            c1, c2, _ = st.columns([1.2, 1.2, 2])
            if c1.button("Appliquer les plages proposées"):
                m.sauver("variables_avant_calibrage.json", variables)
                nv = o.appliquer_plages(variables, {r["variable"]: (r["min_propose"], r["max_propose"]) for r in tab}, adapter)
                m.sauver("variables.json", nv)
                flash("Plages calibrées et enregistrées" + (" ; trapèzes adaptés." if adapter else "."))
                st.rerun()
            try:
                avant = m.charger("variables_avant_calibrage.json")
            except Exception:
                avant = None
            if avant and c2.button("Annuler le dernier calibrage"):
                m.sauver("variables.json", avant)
                flash("Calibrage annulé : variables restaurées.")
                st.rerun()
    with st.container(border=True):
        st.markdown("**Base utilisée**")
        st.dataframe(base(), hide_index=True)

# ---------- Analyse ----------
elif page == "Analyse":
    hero("Analyse d'un joueur", "Choisissez un joueur de la base ou saisissez ses valeurs à la main.")
    with st.container(border=True):
        meta, valeurs = choisir_joueur("a")
    res = analyser(valeurs)
    g, d = st.columns([1.2, 1])
    with g, st.container(border=True):
        fiche(meta, res, valeurs)
    with d:
        with st.container(border=True):
            st.markdown("**Profil du joueur**")
            fig = radar([(meta.get("nom", "Joueur"), valeurs, VERT)])
            afficher_radar(fig, (1, 10, 1))
            st.caption("Chaque axe est ramené entre 0 et 1 (réaction : plus c'est rapide, plus c'est loin du centre).")
        with st.container(border=True):
            st.markdown("**Position sur le terrain**")
            st.markdown(terrain_svg([("AG", meta.get("nom", "Joueur"), num(res), nuance(res)[1][0] if len(nuance(res)) > 1 else None)]), unsafe_allow_html=True)
    with st.container(border=True):
        st.subheader("Chemin de calcul")
        st.graphviz_chart(schema(nettoyer(valeurs), res))
        vals = {**nettoyer(valeurs), **{cfg["sortie"]: res["trace"][nom]["valeur"] for nom, cfg in m.SIFS.items()}}
        etapes_calcul(res, vals)

# ---------- Variables ----------
elif page == "Variables":
    hero("Variables", "Réglez ce que veulent dire faible, moyen et fort pour chaque mesure.")
    montrer_flash()
    formulaire_ajout(variables, regles)
    noms_v = {"vitesse_max": "Vitesse maximale", "acc_0_5": "Accélération 0-5 m", "acc_0_10": "Accélération 0-10 m",
              "vitesse_chgt": "Changement de direction", "distance_dep": "Distance de déplacement",
              "temps_reaction": "Temps de réaction", "dribble": "Dribble", "agilite": "Agilité (calculée)",
              "acceleration": "Accélération (calculée)", "niveau": "Niveau (résultat final)"}
    desc_v = {
        "vitesse_max": "Sa vitesse de pointe en course. Plus c'est haut, mieux c'est.",
        "acc_0_5": "À quelle vitesse il démarre sur les 5 premiers mètres. Plus c'est haut, mieux c'est.",
        "acc_0_10": "Son accélération sur 10 mètres. Plus c'est haut, mieux c'est.",
        "vitesse_chgt": "À quelle vitesse il change de direction pour éliminer un défenseur. Plus c'est haut, mieux c'est.",
        "distance_dep": "La distance qu'il couvre en un seul mouvement (une feinte, un démarrage), en mètres. Plus c'est haut, plus il est mobile.",
        "temps_reaction": "Le temps qu'il met à réagir. Ici c'est l'inverse : plus c'est bas, mieux c'est (rapide, moyen, lent).",
        "dribble": "Son pourcentage de dribbles réussis. C'est la qualité la plus importante d'un ailier : elle compte double dans les règles du niveau.",
        "agilite": "Variable calculée par le SIF Agilité : on ne la saisit pas, le système la déduit du changement de direction, de la distance de déplacement et du temps de réaction.",
        "acceleration": "Variable calculée par le SIF Accélération à partir de l'accélération sur 5 m et sur 10 m.",
        "niveau": "Le résultat final sur 100, découpé en 6 termes : niveau 1 (très faible) à niveau 6 (élite). C'est ici que se trouvent les niveaux."}
    coul_v = ["#163B32", "#5E9E6B", "#B7D96C", "#8FA39A", "#2F6B57", "#C9D3CE"]
    nom_v = st.selectbox("Variable", list(variables), format_func=lambda k: noms_v.get(k, m.libelle(k)), key="v_nom")
    var_v = variables[nom_v]
    st.markdown(f"<div class='lecture'><b>{noms_v.get(nom_v, m.libelle(nom_v))}</b> ({var_v['unite']}, de {var_v['min']:g} à "
                f"{var_v['max']:g}) : {desc_v.get(nom_v, '')}</div>", unsafe_allow_html=True)
    usages, est_brute = o.usages_variable(nom_v, regles, m.SIFS, m.BRUTES)
    if usages:
        st.caption("Utilisée par : " + " · ".join(f"SIF {u['sif']} ({u['role']}, {u['regles']} règles)" for u in usages))
    col_g, col_d = st.columns([1, 1.15])
    nouveaux = {}
    with col_g, st.container(border=True):
        st.markdown("**Termes et points du trapèze (a, b, c, d)**")
        for k, (t, p) in enumerate(var_v["termes"].items()):
            st.markdown(f"<span style='display:inline-block;width:10px;height:10px;border-radius:50%;"
                        f"background:{coul_v[k % 6]};margin-right:.5rem'></span><b>{t}</b>", unsafe_allow_html=True)
            cc = st.columns(4)
            nouveaux[t] = [cc[i].number_input("abcd"[i], value=float(p[i]), step=0.5, format="%.2f",
                                              key=f"v_{nom_v}_{t}_{i}") for i in range(4)]
        st.caption("a → b : la courbe monte · b → c : plateau à 1 · c → d : elle redescend")
    with col_d, st.container(border=True):
        etendue = float(var_v["max"] - var_v["min"])
        x0 = st.slider("Tester une valeur", float(var_v["min"]), float(var_v["max"]),
                       float(var_v["min"]) + 0.65 * etendue, step=etendue / 200, key=f"v_x_{nom_v}")
        xs = np.linspace(var_v["min"], var_v["max"], 300)
        fig, ax = plt.subplots(figsize=(6, 3.2))
        for k, (t, p) in enumerate(nouveaux.items()):
            ys = [m.trapeze(x, *p) for x in xs]
            ax.plot(xs, ys, label=t, color=coul_v[k % 6], lw=2.4)
            ax.fill_between(xs, ys, color=coul_v[k % 6], alpha=.15)
        ax.axvline(x0, color=VERT, ls="--", lw=1.2)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.set_xlim(var_v["min"], var_v["max"])
        ax.set_ylim(0, 1.05)
        ax.set_xlabel(var_v["unite"], color=GRIS)
        ax.set_ylabel("degré d'appartenance", color=GRIS)
        ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8)
        st.pyplot(fig)
        plt.close(fig)
        barres_v = "".join(
            f"<div class='vrow'><span class='n' style='width:90px'>{t}</span><span class='b'><i style='width:"
            f"{m.trapeze(x0, *p) * 100:.0f}%;background:{coul_v[k % 6]}'></i></span>"
            f"<span class='x'>{m.trapeze(x0, *p):.2f}</span></div>" for k, (t, p) in enumerate(nouveaux.items()))
        st.markdown(f"<div class='sous'>Fuzzification de {x0:.1f} {var_v['unite']}</div>" + barres_v, unsafe_allow_html=True)
    if st.button("Enregistrer la variable"):
        if all(p[0] <= p[1] <= p[2] <= p[3] for p in nouveaux.values()):
            variables[nom_v]["termes"] = nouveaux
            m.sauver("variables.json", variables)
            st.success("Variable enregistrée")
        else:
            st.error("Il faut a ≤ b ≤ c ≤ d pour chaque terme.")

    with st.container(border=True):
        st.markdown("**Suppression protégée**")
        st.caption("Un terme ou une variable utilisé(e) par des règles ne peut pas être supprimé(e) : "
                   "supprimez ou modifiez d'abord ces règles.")
        c1, c2 = st.columns(2)
        terme_sup = c1.selectbox("Terme à supprimer", list(var_v["termes"]), key=f"del_t_{nom_v}")
        if c1.button("Supprimer ce terme", key=f"btn_t_{nom_v}"):
            blocs = o.usages_terme(nom_v, terme_sup, regles, m.SIFS)
            if blocs:
                st.error(f"Impossible de supprimer le terme « {terme_sup} » : il est utilisé par {len(blocs)} règle(s).\n\n"
                         + "\n".join(f"- SIF {s}, règle n°{i} : {p}" for s, i, p in blocs[:6])
                         + (f"\n- … et {len(blocs) - 6} autres" if len(blocs) > 6 else ""))
            elif len(var_v["termes"]) <= 2:
                st.error("Une variable doit garder au moins 2 termes.")
            else:
                del variables[nom_v]["termes"][terme_sup]
                m.sauver("variables.json", variables)
                flash(f"Terme « {terme_sup} » supprimé.")
                st.rerun()
        c2.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
        if c2.button("Supprimer la variable", key=f"btn_v_{nom_v}"):
            if usages or est_brute:
                raisons = []
                if est_brute:
                    raisons.append("c'est une mesure de base du moteur")
                for u in usages:
                    raisons.append(f"sortie du SIF {u['sif']} (toutes ses {u['regles']} règles)" if u["role"] == "sortie"
                                   else f"utilisée par {u['regles']} règle(s) du SIF {u['sif']}")
                blocs = o.regles_avec_variable(nom_v, regles, m.SIFS)
                st.error(f"Impossible de supprimer « {noms_v.get(nom_v, m.libelle(nom_v))} » : " + " ; ".join(raisons) + "."
                         + ("\n\n" + "\n".join(f"- SIF {s}, règle n°{i} : {p}" for s, i, p in blocs[:6]) if blocs else "")
                         + (f"\n- … et {len(blocs) - 6} autres" if len(blocs) > 6 else ""))
            else:
                del variables[nom_v]
                m.sauver("variables.json", variables)
                st.session_state.pop("v_nom", None)
                flash(f"Variable « {nom_v} » supprimée.")
                st.rerun()

# ---------- Règles ----------
elif page == "Règles":
    hero("Règles", "La logique du poste : SI les conditions sont vraies, ALORS le résultat.")
    montrer_flash()
    desc_sif = {"agilite": "Déduit l'agilité du changement de direction, de la distance et du temps de réaction.",
                "acceleration": "Déduit l'accélération de l'accélération sur 5 m et sur 10 m.",
                "niveau": "Décision finale : combine vitesse, accélération, agilité et dribble en un niveau de 1 à 6."}
    sif_r = st.selectbox("Système d'inférence", list(m.SIFS), key="r_sif")
    cfg_r = m.SIFS[sif_r]
    entrees, sortie = cfg_r["entrees"], cfg_r["sortie"]
    termes_sortie = list(variables[sortie]["termes"])
    version = st.session_state.setdefault("v_regles", 0)
    IGN = "— ignorer —"

    def sauver_regles():
        m.sauver("regles.json", regles)
        st.session_state["v_regles"] = st.session_state.get("v_regles", 0) + 1

    st.markdown(f"<div class='lecture'><b>SIF {sif_r}</b> : {desc_sif.get(sif_r, '')} <b>{len(regles[sif_r])}</b> règles. "
                f"Une règle peut ignorer des variables ; son <b>poids</b> (0,1 à 2) dit si elle compte moins ou plus que les autres.</div>",
                unsafe_allow_html=True)
    if o.moteur_gere_poids(m.evaluer, variables, regles, m.BRUTES) is False:
        st.warning("Le moteur ne tient pas encore compte du poids des règles : il est enregistré dans regles.json "
                   "mais sans effet sur le score. Dans moteur.py, multipliez la force de chaque règle par "
                   "`r.get(\"poids\", 1)` (en gardant le résultat ≤ 1).")

    onglets = st.tabs(["Éditeur en phrases", "Tableau", "Contrôle", "Import / Export"])

    # ----- 1. éditeur en phrases + test -----
    with onglets[0]:
        with st.container(border=True):
            st.markdown("**Nouvelle règle**")
            cs = st.columns(len(entrees))
            si = {}
            for c, v in zip(cs, entrees):
                choix = c.selectbox(COURTS.get(v, v), [IGN] + list(variables[v]["termes"]), key=f"nr_{sif_r}_{v}")
                if choix != IGN:
                    si[v] = choix
            c1, c2 = st.columns(2)
            alors = c1.selectbox(f"ALORS {sortie} =", termes_sortie, key=f"nr_{sif_r}_alors")
            poids = c2.slider("Poids de la règle", 0.1, 2.0, 1.0, 0.1, key=f"nr_{sif_r}_poids",
                              help="1 = règle normale ; 2 = compte double ; 0,5 = compte moitié moins.")
            brouillon = {"si": si, "alors": alors, **({"poids": round(poids, 2)} if round(poids, 2) != 1 else {})}
            if si:
                st.markdown(f"<div class='lecture'>{esc(o.phrase(brouillon, sortie))}</div>", unsafe_allow_html=True)
            else:
                st.caption("Choisissez au moins une condition.")

            st.markdown("**Tester avant d'ajouter**")
            df_t = base()
            nom_t = st.selectbox("Joueur de test", df_t["nom"], key="nr_test")
            if si:
                j_t = df_t[df_t["nom"] == nom_t].iloc[0].to_dict()
                tests = {**regles, sif_r: regles[sif_r] + [brouillon]}
                try:
                    avant, apres = analyser(j_t), m.evaluer(nettoyer(j_t), variables, tests)
                except Exception as e:
                    st.error(f"Test impossible : {e}")
                else:
                    ecart = apres["score"] - avant["score"]
                    t1, t2, t3 = st.columns(3)
                    t1.markdown(tuile(f"{avant['score']:.1f}", "Score avant"), unsafe_allow_html=True)
                    t2.markdown(tuile(f"{apres['score']:.1f}", "Score avec la règle"), unsafe_allow_html=True)
                    t3.markdown(tuile(f"{ecart:+.1f}", "Écart", bon=ecart >= -0.05), unsafe_allow_html=True)
                    st.markdown(f"<div style='margin:.6rem 0'>{pill(num(avant))} → {pill(num(apres))}</div>", unsafe_allow_html=True)
                    if abs(ecart) < 0.05:
                        st.caption("Cette règle ne change pas le score de ce joueur (ses conditions ne se déclenchent pas, ou le moteur ignore le poids).")
                    if st.checkbox("Mesurer l'impact sur toute la base", key=f"imp_{sif_r}"):
                        lignes = []
                        for _, r in df_t.head(300).iterrows():
                            jj = r.to_dict()
                            a, b = analyser(jj), m.evaluer(nettoyer(jj), variables, tests)
                            lignes.append({"Joueur": r.get("nom", "?"), "Avant": round(a["score"], 1),
                                           "Après": round(b["score"], 1), "Écart": round(b["score"] - a["score"], 1),
                                           "na": num(a), "nb": num(b)})
                        imp = pd.DataFrame(lignes)
                        chg = imp[imp["Écart"].abs() >= 0.05]
                        niv = int((imp["na"] != imp["nb"]).sum())
                        st.markdown(f"<div class='lecture'><b>{len(chg)}</b> joueur(s) sur {len(imp)} changent de score, "
                                    f"dont <b>{niv}</b> changent de niveau.</div>", unsafe_allow_html=True)
                        if len(chg):
                            chg = chg.assign(Niveau=chg["na"].astype(str) + " → " + chg["nb"].astype(str))
                            chg = chg.reindex(chg["Écart"].abs().sort_values(ascending=False).index).head(10)
                            st.dataframe(chg[["Joueur", "Avant", "Après", "Écart", "Niveau"]], hide_index=True)
            else:
                st.caption("Composez une règle pour voir son effet sur le joueur choisi.")

            if st.button("Ajouter la règle", disabled=not si, key=f"add_{sif_r}"):
                existantes = regles[sif_r]
                memes = [i for i, r in enumerate(existantes, 1) if isinstance(r.get("si"), dict) and o.cle_si(r) == o.cle_si(brouillon)]
                if any(existantes[i - 1].get("alors") == alors for i in memes):
                    st.warning("Cette règle existe déjà.")
                else:
                    existantes.append(brouillon)
                    sauver_regles()
                    if memes:
                        flash(f"Règle ajoutée. Attention : elle contredit la règle n°{memes[0]} (mêmes conditions, autre résultat).", "warning")
                    else:
                        flash("Règle ajoutée.")
                    st.rerun()

        with st.expander(f"Règles existantes ({len(regles[sif_r])})"):
            filtre = st.text_input("Filtrer", key=f"flt_{sif_r}", placeholder="ex : dribble = fort")
            etiquettes = [(i, o.phrase(r, sortie)) for i, r in enumerate(regles[sif_r], 1) if isinstance(r, dict)]
            visibles = [(i, p) for i, p in etiquettes if filtre.lower() in p.lower()]
            st.dataframe(pd.DataFrame({"n°": [i for i, _ in visibles], "Règle": [p for _, p in visibles]}),
                         hide_index=True, height=300)
            a_suppr = st.multiselect("Supprimer des règles", [f"{i}. {p}" for i, p in visibles], key=f"del_{sif_r}_{version}")
            if st.button("Supprimer la sélection", disabled=not a_suppr, key=f"delbtn_{sif_r}"):
                idx = {int(e.split(".", 1)[0]) - 1 for e in a_suppr}
                regles[sif_r] = [r for i, r in enumerate(regles[sif_r]) if i not in idx]
                sauver_regles()
                flash(f"{len(idx)} règle(s) supprimée(s).")
                st.rerun()

    # ----- 2. tableau (avec poids) -----
    with onglets[1]:
        st.caption("Une ligne = une règle ; une case vide = variable ignorée ; le poids vaut 1 par défaut.")
        lignes_r = [{**{v: r["si"].get(v) for v in entrees}, "alors": r["alors"], "poids": float(r.get("poids", 1.0))}
                    for r in regles[sif_r]]
        df_r = pd.DataFrame(lignes_r, columns=entrees + ["alors", "poids"])
        colcfg = {v: st.column_config.SelectboxColumn(v, options=list(variables[v]["termes"])) for v in entrees}
        colcfg["alors"] = st.column_config.SelectboxColumn("ALORS " + sortie, options=termes_sortie, required=True)
        colcfg["poids"] = st.column_config.NumberColumn("Poids", min_value=0.1, max_value=2.0, step=0.1, format="%.1f")
        with st.container(border=True):
            edite = st.data_editor(df_r, column_config=colcfg, num_rows="dynamic", key=f"ed_{sif_r}_{version}")
        if st.button("Enregistrer les règles", key=f"save_{sif_r}"):
            nouvelles = []
            for _, row in edite.iterrows():
                cond = {v: row[v] for v in entrees if pd.notna(row[v])}
                if cond and pd.notna(row["alors"]):
                    r = {"si": cond, "alors": row["alors"]}
                    p = 1.0 if pd.isna(row["poids"]) else round(float(row["poids"]), 2)
                    if p != 1:
                        r["poids"] = p
                    nouvelles.append(r)
            regles[sif_r] = nouvelles
            sauver_regles()
            flash(f"{len(nouvelles)} règles enregistrées.")
            st.rerun()

    # ----- 3. contrôle -----
    with onglets[2]:
        rs = regles[sif_r]
        invalides = [(i, pb) for i, r in enumerate(rs, 1) if (pb := o.valider_regle(r, cfg_r, variables))]
        doublons, contradictions = o.doublons_et_contradictions(rs)
        manque, total = o.combinaisons_non_couvertes(rs, cfg_r, variables)
        k = st.columns(4)
        k[0].markdown(tuile(len(rs), "Règles"), unsafe_allow_html=True)
        k[1].markdown(tuile(len(doublons), "Doublons", bon=not doublons), unsafe_allow_html=True)
        k[2].markdown(tuile(len(contradictions), "Contradictions", bon=not contradictions), unsafe_allow_html=True)
        k[3].markdown(tuile("n/a" if manque is None else f"{len(manque)} / {total}", "Combinaisons non couvertes",
                            bon=manque is not None and not manque), unsafe_allow_html=True)
        st.markdown("<div style='height:.8rem'></div>", unsafe_allow_html=True)
        if not (invalides or doublons or contradictions or manque):
            st.success("Aucun problème détecté : règles valides, sans doublon ni contradiction, toutes les combinaisons sont couvertes.")
        if invalides:
            with st.expander(f"Règles invalides ({len(invalides)})", expanded=True):
                for i, pb in invalides[:30]:
                    st.markdown(f"- règle n°{i} : " + " ; ".join(pb))
        if doublons:
            with st.expander(f"Doublons ({len(doublons)})", expanded=True):
                for a, b in doublons[:30]:
                    st.markdown(f"- règles n°{a} et n°{b} : `{o.phrase(rs[b - 1], sortie)}`")
        if contradictions:
            with st.expander(f"Contradictions ({len(contradictions)})", expanded=True):
                st.caption("Mêmes conditions mais résultats différents : le moteur combine les deux, ce qui donne un résultat flou.")
                for a, b in contradictions[:30]:
                    st.markdown(f"- règles n°{a} (→ {rs[a - 1]['alors']}) et n°{b} (→ {rs[b - 1]['alors']}) : "
                                f"`{' ET '.join(f'{v} = {t}' for v, t in rs[a - 1]['si'].items())}`")
        if manque is None:
            st.info(f"{total} combinaisons possibles : trop nombreuses pour être listées.")
        elif manque:
            with st.expander(f"Combinaisons non couvertes ({len(manque)} sur {total})"):
                st.caption("Aucune règle ne s'applique à ces cas : un joueur dans cette situation n'est pas évalué correctement.")
                st.dataframe(pd.DataFrame(manque).head(200), hide_index=True)

    # ----- 4. import / export -----
    with onglets[3]:
        e1, e2 = st.columns(2)
        e1.download_button(f"Exporter le système « {sif_r} » (JSON)", o.exporter_json(regles, sif_r),
                           file_name=f"regles_{sif_r}.json", mime="application/json", key=f"exp_{sif_r}")
        e2.download_button("Exporter tous les systèmes (JSON)", o.exporter_json(regles),
                           file_name="regles_scout_flou.json", mime="application/json", key="exp_all")
        with st.container(border=True):
            st.markdown("**Importer des règles**")
            st.caption("Format : {\"niveau\": [{\"si\": {\"dribble\": \"fort\"}, \"alors\": \"niveau5\", \"poids\": 1.5}, …]} "
                       "ou une simple liste de règles (rattachée au système choisi plus haut).")
            up = st.file_uploader("Fichier JSON de règles", type=["json"], key=f"imp_json_{version}")
            if up is not None:
                try:
                    texte = up.getvalue().decode("utf-8-sig")
                except UnicodeDecodeError:
                    texte = ""
                valides, erreurs = o.lire_import(texte, m.SIFS, variables, sif_r)
                total_v = sum(len(v) for v in valides.values())
                if valides:
                    st.success(f"{total_v} règle(s) valide(s) : " + ", ".join(f"{s} ({len(v)})" for s, v in valides.items()))
                if erreurs:
                    with st.expander(f"{len(erreurs)} problème(s) dans le fichier", expanded=not valides):
                        for e in erreurs[:20]:
                            st.markdown(f"- {e}")
                mode = st.radio("Mode", ["Ajouter aux règles existantes (sans doublon)", "Remplacer les systèmes présents dans le fichier"],
                                key=f"imp_mode_{version}")
                if st.button("Appliquer l'import", disabled=not valides, key=f"imp_ok_{version}"):
                    m.sauver("regles_avant_import.json", regles)
                    ignorees = 0
                    for s, rs_new in valides.items():
                        if mode.startswith("Ajouter"):
                            regles[s], n_ign = o.fusionner(regles.get(s, []), rs_new)
                            ignorees += n_ign
                        else:
                            regles[s] = rs_new
                    sauver_regles()
                    flash(f"{total_v} règle(s) importée(s)" + (f" ({ignorees} doublon(s) ignoré(s))." if ignorees else "."))
                    st.rerun()
        try:
            avant_imp = m.charger("regles_avant_import.json")
        except Exception:
            avant_imp = None
        if avant_imp and st.button("Annuler le dernier import", key=f"imp_undo_{version}"):
            regles.clear()
            regles.update(avant_imp)
            sauver_regles()
            flash("Règles restaurées avant le dernier import.")
            st.rerun()

# ---------- Classement ----------
elif page == "Classement":
    hero("Classement des joueurs", "Tous les joueurs triés par score, du meilleur au moins bon.")
    cl = classement(base())
    choix = st.multiselect("Filtrer par niveau", [1, 2, 3, 4, 5, 6], default=[1, 2, 3, 4, 5, 6])
    cl = cl[cl["niveau"].isin(choix)].reset_index(drop=True)
    if len(cl) >= 3:
        cols = st.columns(3)
        for i, col in enumerate(cols):
            r = cl.iloc[i]
            col.markdown(f"<div class='pod'><div class='rg'>{['🥇', '🥈', '🥉'][i]}</div>"
                         f"<div class='nm'>{esc(str(r['nom']))}</div><div class='sous'>{propre(r['club'])}</div>"
                         f"<div class='sc'>{r['score']:.1f}</div>{pill_n(r)}</div>",
                         unsafe_allow_html=True)
        st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    if len(cl):
        top = cl.head(5)
        with st.container(border=True):
            st.markdown("**Couloir gauche : les 5 meilleurs ailiers**")
            st.caption("Couleur du rond = niveau ; couleur de l'anneau = niveau voisin le plus proche.")
            tg, td = st.columns([1.5, 1])
            tg.markdown(terrain_svg([(str(i + 1), r["nom"], int(r["niveau"]), int(r["voisin"]) or None) for i, r in top.iterrows()]),
                        unsafe_allow_html=True)
            td.markdown("".join(
                f"<div class='vrow'><span class='n' style='width:24px;font-weight:700;color:#163B32'>{i + 1}</span>"
                f"<span class='n' style='width:auto;flex:1;color:#1B2B26'>{esc(str(r['nom']))}</span>"
                f"<span class='x'>{r['score']:.1f}</span></div>" for i, r in top.iterrows()), unsafe_allow_html=True)
    lignes = "".join(
        f"<tr><td><b>{i + 1}</b></td><td><b>{esc(str(r['nom']))}</b></td><td>{propre(r['club'])}</td>"
        f"<td>{propre(r['age'])}</td><td>{pill_n(r)}</td>"
        f"<td><div class='sb'><i style='width:{r['score']:.0f}%;background:{NIV_COUL[int(r['niveau'])]}'></i></div></td>"
        f"<td><b>{r['score']:.1f}</b></td></tr>" for i, r in cl.iterrows())
    st.markdown("<table class='cl'><tr><th>#</th><th>Joueur</th><th>Club</th><th>Âge</th><th>Niveau</th>"
                "<th>Score</th><th></th></tr>" + lignes + "</table>", unsafe_allow_html=True)
    st.caption(f"{len(cl)} joueurs affichés.")

# ---------- Comparer ----------
elif page == "Comparer":
    hero("Comparer 2 joueurs", "Même poste, mêmes règles : qui est le meilleur ailier gauche ?")
    df = base()
    noms = list(df["nom"])
    c1, c2 = st.columns(2)
    n1 = c1.selectbox("Joueur A", noms, index=0)
    n2 = c2.selectbox("Joueur B", noms, index=min(1, len(noms) - 1))
    j1, j2 = df[df["nom"] == n1].iloc[0].to_dict(), df[df["nom"] == n2].iloc[0].to_dict()
    r1, r2 = analyser(j1), analyser(j2)
    with c1, st.container(border=True):
        fiche(j1, r1, j1)
    with c2, st.container(border=True):
        fiche(j2, r2, j2)
    with st.container(border=True):
        st.markdown(f"**Variable par variable** · <span style='color:{VERT}'>■</span> {n1} "
                    f"<span style='color:{COUL_B}'>■</span> {n2}", unsafe_allow_html=True)
        a, b = nettoyer(j1), nettoyer(j2)
        for k in m.BRUTES:
            u = variables[k]["unite"]
            st.markdown(
                f"<div class='vrow'><span class='n'>{COURTS[k]}</span><div style='flex:1'>"
                f"<div class='vrow' style='margin:.15rem 0'><span class='b'><i style='width:{norm(k, a[k]) * 100:.0f}%;background:{VERT}'></i></span>"
                f"<span class='x'>{a[k]:g} {u}</span></div>"
                f"<div class='vrow' style='margin:.15rem 0'><span class='b'><i style='width:{norm(k, b[k]) * 100:.0f}%;background:{COUL_B}'></i></span>"
                f"<span class='x'>{b[k]:g} {u}</span></div></div></div>", unsafe_allow_html=True)
        fig = radar([(n1, j1, VERT), (n2, j2, COUL_B)])
        afficher_radar(fig, (1, 2, 1))
    ecart = r1["score"] - r2["score"]
    if abs(ecart) < 0.05:
        st.markdown("<div class='lecture'>Les deux joueurs ont le même score.</div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='lecture'><b>{n1 if ecart > 0 else n2}</b> a le meilleur score, "
                    f"avec <b>{abs(ecart):.1f}</b> points d'écart.</div>", unsafe_allow_html=True)

if afficher_temps:
    st.sidebar.caption(f"Page calculée en {time.perf_counter() - _T0:.2f} s")