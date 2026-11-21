import base64
import re
import requests
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import moteur as m

VERT, ACCENT, GRIS = "#163B32", "#B7D96C", "#6B7A74"
NIV_COUL = {1: "#C0392B", 2: "#E67E22", 3: "#E0B400", 4: "#8DB92E", 5: "#3FA66B", 6: "#163B32"}
NIV_NOM = {1: "Faible", 2: "Limité", 3: "Correct", 4: "Bon", 5: "Très bon", 6: "Élite"}
COURTS = {"vitesse_max": "Vitesse max", "acc_0_5": "Accél. 0-5 m", "acc_0_10": "Accél. 0-10 m",
          "vitesse_chgt": "Changement de direction", "distance_dep": "Distance de déplacement",
          "temps_reaction": "Temps de réaction", "dribble": "Dribble"}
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
</style>""", unsafe_allow_html=True)

variables, regles = m.charger("variables.json"), m.charger("regles.json")


# ---------- Outils de calcul ----------
def base():
    return st.session_state["import"] if "import" in st.session_state else pd.read_csv(m.DATA / "joueurs.csv")


def nettoyer(j):
    return {k: min(max(float(j[k]), variables[k]["min"]), variables[k]["max"]) for k in m.BRUTES}


def analyser(j):
    return m.evaluer(nettoyer(j), variables, regles)


def num(res):
    return int(res["niveau"].replace("niveau", ""))


def norm(k, x):
    v = (x - variables[k]["min"]) / (variables[k]["max"] - variables[k]["min"])
    return 1 - v if k == "temps_reaction" else v


def classement(df):
    lignes = []
    for _, r in df.iterrows():
        res = analyser(r.to_dict())
        lignes.append({"nom": r.get("nom", "?"), "club": r.get("club", ""), "age": r.get("age", ""),
                       "niveau": num(res), "score": round(res["score"], 1)})
    return pd.DataFrame(lignes).sort_values("score", ascending=False).reset_index(drop=True)


# ---------- Outils d'affichage ----------
def hero(titre, sous):
    st.markdown(f"<div class='hero'><h1>{titre}</h1><p>{sous}</p></div>", unsafe_allow_html=True)


def pill(n):
    return f"<span class='pill' style='background:{NIV_COUL[n]}'>Niveau {n} · {NIV_NOM[n]}</span>"


def propre(x):
    return "" if str(x) in ("nan", "None", "") else str(x)


# ---------- Photos (ajouté) : fichier local, sinon Wikipédia (téléchargée une seule fois) ----------
_RACINE = Path(__file__).parent
_AUTO = _RACINE / "assets" / "photos" / "auto"
_DOSSIERS = [_RACINE / "assets" / "photos", _AUTO, m.DATA / "photos", m.DATA, _RACINE]
_UA = {"User-Agent": "ScoutFlou/1.0 (projet universitaire; https://github.com/mary7604/scout-flou) python-requests"}
_MIME = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp", "gif": "gif"}


def _data_uri(f):
    return f"data:image/{_MIME.get(f.suffix[1:].lower(), 'jpeg')};base64," + base64.b64encode(f.read_bytes()).decode()


def photo_wikipedia(titre):
    """Photo de l'article Wikipédia, téléchargée une fois dans assets/photos/auto (ensuite visible hors ligne)."""
    slug = re.sub(r"[^a-z0-9]+", "_", titre.lower()).strip("_")
    copies = list(_AUTO.glob(slug + ".*")) if _AUTO.exists() else []
    if not copies:
        echecs = st.session_state.setdefault("photo_echecs", set())
        if titre in echecs:
            return None
        try:
            r = requests.get("https://en.wikipedia.org/w/api.php", headers=_UA, timeout=8, params={
                "action": "query", "format": "json", "redirects": 1, "titles": titre,
                "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": 400})
            url = (next(iter(r.json()["query"]["pages"].values())).get("thumbnail") or {}).get("source")
            if not url:
                echecs.add(titre)
                return None
            img = requests.get(url, headers=_UA, timeout=15)
            img.raise_for_status()
            ext = url.split("?")[0].rsplit(".", 1)[-1].lower()
            ext = ext if ext in _MIME else "jpg"
            _AUTO.mkdir(parents=True, exist_ok=True)
            copies = [_AUTO / f"{slug}.{ext}"]
            copies[0].write_bytes(img.content)
        except Exception:
            echecs.add(titre)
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


def avatar(meta):
    src = source_photo(meta)
    if src:
        return f"<img class='av' style='object-position:center top' src='{src}' referrerpolicy='no-referrer'>"
    ini = "".join(w[0] for w in str(meta.get("nom", "J")).split()[:2]).upper()
    return f"<div class='av'>{ini}</div>"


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
    club, age = propre(meta.get("club", "")), propre(meta.get("age", ""))
    det = " · ".join(x for x in (club, f"{age} ans" if age else "") if x) or "Ailier gauche"
    st.markdown(f"<div class='id'>{avatar(meta)}<div><h2>{meta.get('nom', 'Joueur saisi')}</h2>"
                f"<div class='sous'>{det}</div><div style='margin-top:.4rem'>{pill(n)}</div></div></div>"
                f"<div style='margin:1rem 0 .4rem'>{jauge_svg(res['score'], n)}</div>"
                f"{barres(j)}", unsafe_allow_html=True)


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
    cs, joueur = st.columns(4), {}
    for i, k in enumerate(m.BRUTES):
        v = variables[k]
        joueur[k] = cs[i % 4].number_input(f"{COURTS[k]} ({v['unite']})", float(v["min"]), float(v["max"]),
                                           float(v["min"] + (v["max"] - v["min"]) / 2), key=f"man_{cle}_{k}")
    return {"nom": "Joueur saisi"}, joueur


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

# ---------- Accueil ----------
if page == "Accueil":
    hero("Scout flou · ailier gauche", "Évaluez le niveau (1 à 6) d'un joueur grâce à la logique floue.")
    df = base()
    cl = classement(df)
    k = st.columns(4)
    for col, (val, lab) in zip(k, [(len(df), "Joueurs"), (len(m.SIFS), "Systèmes flous"),
                                   (sum(len(r) for r in regles.values()), "Règles"),
                                   (f"{cl['score'].mean():.0f}", "Score moyen /100")]):
        col.markdown(f"<div class='kpi'><div class='v'>{val}</div><div class='l'>{lab}</div></div>",
                     unsafe_allow_html=True)
    st.markdown("<div class='lecture'><b>Comment ça marche ?</b> Les mesures du joueur sont d'abord transformées en "
                "degrés (faible, moyen, fort), puis des règles SI… ALORS les combinent, et un calcul final "
                "(centre de gravité) donne un score sur 100, converti en niveau.</div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.subheader("Architecture des systèmes")
        st.graphviz_chart(schema())

# ---------- Données ----------
elif page == "Données":
    hero("Données des joueurs", "Deux méthodes : saisie manuelle (page Analyse) ou import de données réelles (ici).")
    with st.container(border=True):
        st.markdown("**Importer un fichier CSV**")
        st.caption("Colonnes attendues : nom, club, age + " + ", ".join(m.BRUTES))
        f = st.file_uploader("Fichier CSV", type=["csv"], label_visibility="collapsed")
        if f is not None:
            try:
                df = pd.read_csv(f, sep=None, engine="python")
                manque = [k for k in m.BRUTES if k not in df.columns]
                if manque:
                    st.error("Colonnes manquantes : " + ", ".join(manque))
                else:
                    if "nom" not in df.columns:
                        df["nom"] = [f"Joueur {i + 1}" for i in range(len(df))]
                    st.session_state["import"] = df
                    st.success(f"{len(df)} joueurs importés : ils sont utilisés dans toutes les pages.")
            except Exception as e:
                st.error(f"Lecture impossible : {e}")
        if "import" in st.session_state and st.button("Revenir à la base fictive"):
            del st.session_state["import"]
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
    with d, st.container(border=True):
        st.markdown("**Profil du joueur**")
        fig = radar([(meta.get("nom", "Joueur"), valeurs, VERT)])
        afficher_radar(fig, (1, 5, 1))
        st.caption("Chaque axe est ramené entre 0 et 1 (réaction : plus c'est rapide, plus c'est loin du centre).")
    with st.container(border=True):
        st.subheader("Chemin de calcul")
        st.graphviz_chart(schema(nettoyer(valeurs), res))
        for nom_sif, tr in res["trace"].items():
            with st.expander(f"SIF {nom_sif} : résultat {tr['valeur']:.2f}", expanded=(nom_sif == "niveau")):
                st.write("**1. Fuzzification**")
                st.dataframe(pd.DataFrame(tr["fuzz"]).T.round(2))
                st.write("**2. Règles déclenchées**")
                actives = sorted([r for r in tr["regles"] if r["force"] > 0], key=lambda r: -r["force"])
                if actives:
                    st.dataframe(pd.DataFrame([{
                        "SI": " ET ".join(f"{v} = {t}" for v, t in r["regle"]["si"].items()),
                        "ALORS": r["regle"]["alors"], "force": round(r["force"], 2)} for r in actives[:10]]),
                        hide_index=True)
                    if len(actives) > 10:
                        st.caption(f"10 règles affichées sur {len(actives)} déclenchées.")
                    st.write("**3. Défuzzification**")
                    fig = graphique_defuzz(variables[m.SIFS[nom_sif]["sortie"]], tr["forces"], tr["valeur"])
                    afficher_radar(fig, (1, 3, 1))
                else:
                    st.warning("Aucune règle déclenchée : ajoutez des règles pour ce cas.")

# ---------- Variables ----------
elif page == "Variables":
    hero("Variables", "Réglez ce que veulent dire faible, moyen et fort pour chaque mesure.")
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
    nom_v = st.selectbox("Variable", list(variables), format_func=lambda k: noms_v.get(k, k), key="v_nom")
    var_v = variables[nom_v]
    st.markdown(f"<div class='lecture'><b>{noms_v.get(nom_v, nom_v)}</b> ({var_v['unite']}, de {var_v['min']:g} à "
                f"{var_v['max']:g}) : {desc_v.get(nom_v, '')}</div>", unsafe_allow_html=True)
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

# ---------- Règles ----------
elif page == "Règles":
    hero("Règles", "La logique du poste : SI les conditions sont vraies, ALORS le résultat.")
    desc_sif = {"agilite": "Déduit l'agilité du changement de direction, de la distance et du temps de réaction.",
                "acceleration": "Déduit l'accélération de l'accélération sur 5 m et sur 10 m.",
                "niveau": "Décision finale : combine vitesse, accélération, agilité et dribble en un niveau de 1 à 6."}
    sif_r = st.selectbox("Système d'inférence", list(m.SIFS), key="r_sif")
    cfg_r = m.SIFS[sif_r]
    st.markdown(f"<div class='lecture'><b>SIF {sif_r}</b> : {desc_sif[sif_r]} <b>{len(regles[sif_r])}</b> règles. "
                f"Une ligne = une règle ; une case vide = variable ignorée dans la règle.</div>", unsafe_allow_html=True)
    lignes_r = [{**{v: r["si"].get(v) for v in cfg_r["entrees"]}, "alors": r["alors"]} for r in regles[sif_r]]
    df_r = pd.DataFrame(lignes_r, columns=cfg_r["entrees"] + ["alors"])
    colcfg = {v: st.column_config.SelectboxColumn(v, options=list(variables[v]["termes"])) for v in cfg_r["entrees"]}
    colcfg["alors"] = st.column_config.SelectboxColumn(
        "ALORS " + cfg_r["sortie"], options=list(variables[cfg_r["sortie"]]["termes"]), required=True)
    with st.container(border=True):
        edite = st.data_editor(df_r, column_config=colcfg, num_rows="dynamic", key=f"ed_{sif_r}")
    if st.button("Enregistrer les règles"):
        nouvelles = []
        for _, row in edite.iterrows():
            si = {v: row[v] for v in cfg_r["entrees"] if pd.notna(row[v])}
            if si and pd.notna(row["alors"]):
                nouvelles.append({"si": si, "alors": row["alors"]})
        regles[sif_r] = nouvelles
        m.sauver("regles.json", regles)
        st.success(f"{len(nouvelles)} règles enregistrées")
    with st.expander("Lire les règles en phrases"):
        for r in regles[sif_r][:30]:
            st.markdown("**SI** " + " **ET** ".join(f"{v} = {t}" for v, t in r["si"].items())
                        + f" **ALORS** {cfg_r['sortie']} = {r['alors']}")
        if len(regles[sif_r]) > 30:
            st.caption(f"… et {len(regles[sif_r]) - 30} autres règles dans le tableau")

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
                         f"<div class='nm'>{r['nom']}</div><div class='sous'>{propre(r['club'])}</div>"
                         f"<div class='sc'>{r['score']:.1f}</div>{pill(int(r['niveau']))}</div>",
                         unsafe_allow_html=True)
        st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    lignes = "".join(
        f"<tr><td><b>{i + 1}</b></td><td><b>{r['nom']}</b></td><td>{propre(r['club'])}</td>"
        f"<td>{propre(r['age'])}</td><td>{pill(int(r['niveau']))}</td>"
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