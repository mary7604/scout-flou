import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import moteur as m
from ajout_variable import formulaire_ajout

import base64
from pathlib import Path

RACINE = Path(__file__).parent


def img_src(ref):
    """Photo d'un joueur : lien https ou fichier de assets/photos (sinon None)."""
    if not isinstance(ref, str) or not ref.strip():
        return None
    if ref.startswith("http"):
        return ref
    p = RACINE / "assets" / "photos" / ref
    if p.is_file():
        ext = p.suffix[1:].lower().replace("jpg", "jpeg")
        return f"data:image/{ext};base64," + base64.b64encode(p.read_bytes()).decode()
    return None


def avatar(nom, photo, t=96):
    src = img_src(photo)
    if src:
        return (f'<img src="{src}" style="width:{t}px;height:{t}px;border-radius:50%;object-fit:cover;'
                f'object-position:center top;border:3px solid #B7D96C">')
    ini = "".join(w[0] for w in str(nom).split()[:2]).upper()
    return (f'<div style="width:{t}px;height:{t}px;border-radius:50%;background:#163B32;color:#B7D96C;'
            f'display:flex;align-items:center;justify-content:center;font-weight:700;font-size:{int(t * .36)}px;'
            f'border:3px solid #B7D96C">{ini}</div>')


import json
import urllib.parse
import urllib.request


@st.cache_data(show_spinner=False, ttl=86400)
def photo_wikipedia(titre):
    """Miniature de l'article Wikipédia du joueur (lien d'image), None si hors ligne ou introuvable."""
    try:
        url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(titre.replace(" ", "_"))
        req = urllib.request.Request(url, headers={"User-Agent": "ScoutFlou/1.0 (projet universitaire)"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return (json.load(r).get("thumbnail") or {}).get("source")
    except Exception:
        return None


def photo_auto(joueur):
    """Photo locale ou lien du CSV si présent, sinon photo Wikipédia automatique, sinon None (initiales)."""
    if img_src(joueur.get("photo")):
        return joueur.get("photo")
    titre = joueur.get("wiki")
    return photo_wikipedia(titre) if isinstance(titre, str) and titre.strip() else None


VERT, ACCENT = "#163B32", "#B7D96C"
GRIS = "#6B7A74"

COURBES = [VERT, "#5E9E6B", ACCENT, "#8FA39A", "#2F6B57", "#C9D3CE"]
NOMS = {"vitesse_max": "Vitesse maximale", "acc_0_5": "Accélération 0-5 m", "acc_0_10": "Accélération 0-10 m",
        "vitesse_chgt": "Vitesse de changement de direction", "distance_dep": "Distance de déplacement",
        "temps_reaction": "Temps de réaction", "dribble": "Dribble", "agilite": "Agilité (sortie du SIF)",
        "acceleration": "Accélération (sortie du SIF)", "niveau": "Niveau (sortie finale)"}

st.set_page_config(page_title="Scout flou : ailier gauche", page_icon="⚽", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap');
html,body,.stApp,[class*="css"]{font-family:'Inter',system-ui,sans-serif}
.stApp{background:#F4F6F5}
header[data-testid="stHeader"]{background:transparent}
.block-container{padding:2rem 2.4rem 3rem;max-width:1200px}
h1,h2,h3{font-family:'Space Grotesk','Inter',sans-serif;color:#163B32;letter-spacing:-.01em}
h1{border-left:6px solid #B7D96C;padding-left:.8rem}
[data-testid="stWidgetLabel"] p{color:#6B7A74;font-size:.8rem;font-weight:500}
div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border:1px solid #E4E9E6!important;border-radius:14px}
[data-testid="stNumberInput"] input{font-weight:600;color:#163B32}
.stButton>button{background:#163B32;color:#fff;border:0;border-radius:10px;padding:.55rem 1.4rem;font-weight:600}
.stButton>button:hover{background:#0F2A23;color:#B7D96C}
.sub{color:#6B7A74;font-size:.85rem;margin-bottom:.8rem}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:.5rem}
.deg{display:flex;align-items:center;gap:.7rem;margin:.35rem 0;font-size:.88rem}
.deg>span:first-child{width:70px;color:#6B7A74}
.deg .bar{flex:1;height:8px;background:#E8EFEA;border-radius:8px;overflow:hidden}
.deg .bar i{display:block;height:100%;border-radius:8px}
.niveau{background:#163B32;color:#B7D96C;border-radius:14px;padding:1rem 1.4rem;margin:.6rem 0;
        border-bottom:4px solid #B7D96C;display:inline-block;min-width:260px}
.niveau b{font-size:2rem;color:#fff}
/* --- force les couleurs claires, même si le navigateur est en mode sombre --- */
.stApp,.stApp p,.stApp label,.stApp li,[data-testid="stMarkdownContainer"]{color:#1B2B26!important}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{color:#163B32!important}
[data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"] p,.sub{color:#6B7A74!important}
header[data-testid="stHeader"] *{color:#163B32!important}
[data-baseweb="input"],[data-baseweb="base-input"],[data-baseweb="input"] input,[data-baseweb="select"]>div{background:#fff!important;color:#163B32!important;-webkit-text-fill-color:#163B32!important}
[data-baseweb="input"],[data-baseweb="select"]>div{border:1px solid #D5DDD9!important;border-radius:10px!important}
[data-baseweb="select"] *{color:#163B32!important}
[data-baseweb="select"] svg{fill:#163B32!important}
[data-testid="stNumberInput"] button{background:#F4F6F5!important;color:#163B32!important}
[data-testid="stNumberInput"] button svg{fill:#163B32!important}
[data-testid="stSliderThumbValue"]{color:#163B32!important}
[data-testid="stSlider"] [role="slider"]{background-color:#163B32!important}
.stButton button,.stButton button p{color:#fff!important}
.stButton button:hover,.stButton button:hover p{color:#B7D96C!important}
.niveau,.niveau *{color:#B7D96C!important}.niveau b{color:#fff!important}
[data-testid="stNumberInput"] div,[data-testid="stNumberInput"] input,[data-testid="stSelectbox"] div[data-baseweb="select"] div{background-color:#fff!important;color:#163B32!important;-webkit-text-fill-color:#163B32!important}
[data-testid="stNumberInput"] button{background-color:#F4F6F5!important}
.lecture{background:#F1F7E2;border-left:4px solid #B7D96C;border-radius:8px;padding:.6rem .9rem;font-size:.88rem;margin:.5rem 0}
.lecture,.lecture *{color:#163B32!important}
.fiche{display:flex;align-items:center;gap:1.2rem;background:#fff;border:1px solid #E4E9E6;border-radius:14px;padding:1rem 1.3rem;margin:.6rem 0 1rem}
.fiche .fn{font-family:'Space Grotesk',sans-serif;font-size:1.5rem;font-weight:700;color:#163B32}
.fiche .fs{color:#6B7A74;font-size:.85rem}
</style>""", unsafe_allow_html=True)


DESC = {
    "vitesse_max": "Sa vitesse de pointe en course. Plus c'est haut, mieux c'est.",
    "acc_0_5": "À quelle vitesse il démarre sur les 5 premiers mètres. Plus c'est haut, mieux c'est.",
    "acc_0_10": "Son accélération sur les 10 premiers mètres. Plus c'est haut, mieux c'est.",
    "vitesse_chgt": "À quelle vitesse il change de direction pour éliminer un défenseur. Plus c'est haut, mieux c'est.",
    "distance_dep": "La distance qu'il couvre en un seul mouvement. Plus c'est haut, mieux c'est.",
    "temps_reaction": "Le temps qu'il met à réagir. Ici c'est l'inverse : plus c'est bas, mieux c'est (rapide, moyen, lent).",
    "dribble": "Son pourcentage de dribbles réussis. Plus c'est haut, mieux c'est.",
    "agilite": "Variable calculée par le SIF Agilité (on ne la saisit pas). Elle alimente le SIF Niveau.",
    "acceleration": "Variable calculée par le SIF Accélération (on ne la saisit pas). Elle alimente le SIF Niveau.",
    "niveau": "Résultat final sur 100, découpé en 6 niveaux. Plus c'est haut, meilleur est le joueur à ce poste.",
}


def aide(texte):
    with st.expander("Aide : comment lire cette interface ?"):
        st.markdown(texte)


def schema(valeurs=None, res=None):
    """Schéma de composition des 3 SIF (cases vertes = entrées, bleu = SIF)."""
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
    texte = res["niveau"].replace("niveau", "Niveau ") if res else "Niveau 1 à 6"
    d += [f'"out" [label="{texte}", fillcolor="white", fontcolor="#163B32"];', '"sif_niveau" -> "out";', "}"]
    return "\n".join(d)


variables, regles = m.charger("variables.json"), m.charger("regles.json")
# Interfaces à afficher (onglets) : "Variables", "Règles", "Test"  (retirer ou ajouter des noms dans la liste)
AFFICHER = ["Variables", "Règles", "Test"]
ETIQ = {"Variables": "1. Variables", "Règles": "2. Règles", "Test": "3. Test"}
DESC = {"agilite": "Agilité : déduite du changement de direction, de la distance et de la réaction",
        "acceleration": "Accélération : déduite de l'accélération sur 5 m et sur 10 m",
        "niveau": "Niveau final : combine vitesse, accélération, agilité et dribble"}

st.title("Scout flou · ailier gauche")
st.caption("Système d'inférence flou (Mamdani)")
onglets = dict(zip(AFFICHER, st.tabs([ETIQ[n] for n in AFFICHER])))

# ---------- 1. Variables ----------
if "Variables" in onglets:
    with onglets["Variables"]:
        nom = st.selectbox("Variable", list(variables), format_func=lambda k: NOMS.get(k, k), key="v_nom")
        var = variables[nom]
        st.markdown(f"<div class='sub'>Unité : <b>{var['unite']}</b> · plage {var['min']:g} à {var['max']:g} · "
                    f"{len(var['termes'])} termes</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='lecture'><b>{NOMS.get(nom, nom)}</b> : {DESC.get(nom, '')}</div>", unsafe_allow_html=True)
        aide("""**À quoi ça sert** : apprendre à l'ordinateur ce que veulent dire *faible*, *moyen* et *fort* pour chaque mesure.

    - Chaque terme est un **trapèze** défini par 4 nombres **a, b, c, d** : la courbe **monte de a à b**, reste à **1 de b à c**, puis **redescend de c à d**.
    - Le **degré d'appartenance** (axe vertical) va de 0 (pas du tout) à 1 (complètement).
    - **Tester une valeur** : le trait pointillé montre où tombe une valeur et à quel degré elle appartient à chaque terme. C'est la **fuzzification**.
    - Entre deux plateaux, une valeur appartient aux **deux termes à la fois** (par exemple 50 % faible et 50 % moyen).""")
        gauche, droite = st.columns([1, 1.15])
        nouveaux = {}
        with gauche, st.container(border=True):
            st.markdown("**Termes et points du trapèze**")
            for k, (t, p) in enumerate(var["termes"].items()):
                st.markdown(f"<span class='dot' style='background:{COURBES[k % 6]}'></span><b>{t}</b>",
                            unsafe_allow_html=True)
                c = st.columns(4)
                nouveaux[t] = [c[i].number_input("abcd"[i], value=float(p[i]), step=0.5, format="%.2f",
                                                 key=f"{nom}_{t}_{i}") for i in range(4)]
            st.caption("a → b : la courbe monte · b → c : plateau à 1 · c → d : elle redescend")
        with droite, st.container(border=True):
            etendue = float(var["max"] - var["min"])
            x0 = st.slider("Tester une valeur", float(var["min"]), float(var["max"]),
                           float(var["min"]) + 0.65 * etendue, step=etendue / 200, key=f"x_{nom}")
            xs = np.linspace(var["min"], var["max"], 300)
            fig, ax = plt.subplots(figsize=(6, 3.3))
            for k, (t, p) in enumerate(nouveaux.items()):
                ys = [m.trapeze(x, *p) for x in xs]
                ax.plot(xs, ys, label=t, color=COURBES[k % 6], lw=2.4)
                ax.fill_between(xs, ys, color=COURBES[k % 6], alpha=.15)
            ax.axvline(x0, color=VERT, ls="--", lw=1.2)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
            for sp in ("left", "bottom"):
                ax.spines[sp].set_color("#E4E9E6")
            ax.tick_params(colors=GRIS, labelsize=9)
            ax.set_xlim(var["min"], var["max"])
            ax.set_ylim(0, 1.05)
            ax.set_xlabel(var["unite"], color=GRIS)
            ax.set_ylabel("degré d'appartenance", color=GRIS)
            ax.legend(frameon=False, ncol=len(nouveaux), loc="upper center", bbox_to_anchor=(0.5, 1.17), fontsize=9)
            st.pyplot(fig)
            plt.close(fig)
            lignes_deg = "".join(
                f"<div class='deg'><span>{t}</span><span class='bar'><i style='width:{m.trapeze(x0, *p) * 100:.0f}%;"
                f"background:{COURBES[k % 6]}'></i></span><b>{m.trapeze(x0, *p):.2f}</b></div>"
                for k, (t, p) in enumerate(nouveaux.items()))
            st.markdown(f"<div class='sub' style='margin-top:.4rem'>Fuzzification de {x0:.1f} {var['unite']}</div>"
                        + lignes_deg, unsafe_allow_html=True)
            parts = [f"{m.trapeze(x0, *p) * 100:.0f} % {t}" for t, p in nouveaux.items() if m.trapeze(x0, *p) > 0]
            lecture = " et ".join(parts) if parts else "en dehors de tous les termes"
            st.markdown(f"<div class='lecture'>À <b>{x0:.1f} {var['unite']}</b>, le joueur est : <b>{lecture}</b>.</div>",
                        unsafe_allow_html=True)
        if st.button("Enregistrer la variable"):
            if all(p[0] <= p[1] <= p[2] <= p[3] for p in nouveaux.values()):
                variables[nom]["termes"] = nouveaux
                m.sauver("variables.json", variables)
                st.success("Variable enregistrée")
            else:
                st.error("Il faut a ≤ b ≤ c ≤ d pour chaque terme.")

# ---------- 2. Règles ----------
if "Règles" in onglets:
    with onglets["Règles"]:
        sif = st.selectbox("Système d'inférence", list(m.SIFS), key="r_sif")
        cfg = m.SIFS[sif]
        st.markdown(f"<div class='sub'>{DESC[sif]} · <b>{len(regles[sif])}</b> règles</div>", unsafe_allow_html=True)
        lignes = [{**{v: r["si"].get(v) for v in cfg["entrees"]}, "alors": r["alors"]} for r in regles[sif]]
        df = pd.DataFrame(lignes, columns=cfg["entrees"] + ["alors"])
        colcfg = {v: st.column_config.SelectboxColumn(v, options=list(variables[v]["termes"])) for v in cfg["entrees"]}
        colcfg["alors"] = st.column_config.SelectboxColumn(
            "ALORS " + cfg["sortie"], options=list(variables[cfg["sortie"]]["termes"]), required=True)
        aide("""**À quoi ça sert** : dire quelle conclusion tirer des variables. C'est la logique du poste.

    - **Une ligne = une règle** : SI les conditions (colonnes de gauche) sont vraies, ALORS le résultat (dernière colonne).
    - **Case vide** = la variable est ignorée dans cette règle (c'est ainsi qu'on laisse de côté le tacle pour un ailier).
    - Au calcul, chaque règle reçoit une **force** : le plus petit degré de ses conditions (le ET prend le minimum).
    - Les règles qui donnent le même résultat sont regroupées avec le **maximum**, puis le centre de gravité donne le score.
    - Les règles de départ sont **générées automatiquement** : supprimez celles qui sont inutiles et gardez les plus logiques.""")
        if regles[sif]:
            r0 = regles[sif][0]
            cond = " ET ".join(f"{v} est {t}" for v, t in r0["si"].items())
            st.markdown(f"<div class='lecture'><b>Exemple de lecture (1ʳᵉ règle) :</b> SI {cond} ALORS {cfg['sortie']} = {r0['alors']}.</div>",
                        unsafe_allow_html=True)
        st.caption("Case vide = variable ignorée dans la règle. Ajoutez ou supprimez des lignes dans le tableau.")
        edite = st.data_editor(df, column_config=colcfg, num_rows="dynamic", key=f"ed_{sif}")
        if st.button("Enregistrer les règles"):
            nouvelles = []
            for _, row in edite.iterrows():
                si = {v: row[v] for v in cfg["entrees"] if pd.notna(row[v])}
                if si and pd.notna(row["alors"]):
                    nouvelles.append({"si": si, "alors": row["alors"]})
            regles[sif] = nouvelles
            m.sauver("regles.json", regles)
            st.success(f"{len(nouvelles)} règles enregistrées")
        with st.expander("Lire les règles en phrases"):
            for r in regles[sif][:30]:
                st.markdown("**SI** " + " **ET** ".join(f"{v} = {t}" for v, t in r["si"].items())
                            + f" **ALORS** {cfg['sortie']} = {r['alors']}")
            if len(regles[sif]) > 30:
                st.caption(f"… et {len(regles[sif]) - 30} autres règles dans le tableau")

# ---------- 3. Test ----------
if "Test" in onglets:
    with onglets["Test"]:
        aide("""**À quoi ça sert** : vérifier le système sur un joueur.

    1. Choisissez un joueur (ou saisissez ses valeurs à la main).
    2. Le **schéma** montre les 3 systèmes : cases vertes = mesures du joueur, cases bleues = SIF, case finale = niveau.
    3. Cliquez sur **Analyser** : le niveau (1 à 6) et son score sur 100 s'affichent.
    4. Ouvrez chaque SIF pour voir **comment** il a décidé : degrés de chaque variable (fuzzification), puis règles déclenchées avec leur force.
    5. Si le résultat paraît illogique, corrigez les **Variables** ou les **Règles** et recommencez.""")
        joueurs = pd.read_csv(m.DATA / "joueurs.csv")
        mode = st.radio("Joueur", ["De la base", "Saisie manuelle"], horizontal=True)
        if mode == "De la base":
            nom_j = st.selectbox("Choisir un joueur", joueurs["nom"])
            ligne = joueurs[joueurs["nom"] == nom_j]
            st.dataframe(ligne[["nom"] + m.BRUTES], hide_index=True)
            joueur = ligne.iloc[0].to_dict()
            st.markdown(f"<div class='fiche'>{avatar(joueur['nom'], photo_auto(joueur))}<div>"
                        f"<div class='fn'>{joueur['nom']}</div>"
                        f"<div class='fs'>{joueur.get('pays', '—')} · Ailier gauche</div>"
                        f"<div class='fs'>Données : {joueur.get('source', '—')}</div></div></div>",
                        unsafe_allow_html=True)
        else:
            joueur, cs = {}, st.columns(4)
            for i, k in enumerate(m.BRUTES):
                v = variables[k]
                joueur[k] = cs[i % 4].number_input(f"{k} ({v['unite']})", float(v["min"]), float(v["max"]),
                                                   float(v["min"] + (v["max"] - v["min"]) / 2), key=f"man_{k}")
        zone = st.empty()
        zone.graphviz_chart(schema(joueur))
        if st.button("Analyser", type="primary"):
            res = m.evaluer(joueur, variables, regles)
            zone.graphviz_chart(schema(joueur, res))
            st.markdown(f"<div class='niveau'>Niveau comme ailier gauche<br><b>"
                        f"{res['niveau'].replace('niveau', 'Niveau ')}</b> · score {res['score']:.1f} / 100</div>",
                        unsafe_allow_html=True)
            for nom_sif, tr in res["trace"].items():
                with st.expander(f"SIF {nom_sif} : résultat {tr['valeur']:.2f}", expanded=(nom_sif == "niveau")):
                    st.write("**1. Fuzzification** (degré de chaque terme)")
                    st.dataframe(pd.DataFrame(tr["fuzz"]).T.round(2))
                    st.write("**2. Règles déclenchées** (force = minimum des conditions)")
                    actives = sorted([r for r in tr["regles"] if r["force"] > 0], key=lambda r: -r["force"])
                    if actives:
                        st.dataframe(pd.DataFrame([{
                            "SI": " ET ".join(f"{v} = {t}" for v, t in r["regle"]["si"].items()),
                            "ALORS": r["regle"]["alors"], "force": round(r["force"], 2)} for r in actives]),
                            hide_index=True)
                    else:
                        st.warning("Aucune règle déclenchée : ajoutez des règles pour ce cas.")