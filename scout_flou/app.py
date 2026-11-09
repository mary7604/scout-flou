import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import moteur as m


def schema(valeurs=None, res=None):
    """Schéma de composition des SIF (Graphviz). Avec valeurs/res : affiche les résultats."""
    sorties = {c["sortie"]: n for n, c in m.SIFS.items()}
    d = ["digraph {", "rankdir=LR;",
         'node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11];',
         'edge [color="#777777"];']
    for nom, cfg in m.SIFS.items():
        lab = f"SIF {nom}"
        if res:
            lab += f"\\n{res['trace'][nom]['valeur']:.1f}"
        d.append(f'"sif_{nom}" [label="{lab}", fillcolor="#2f4fbf", fontcolor="white"];')
        for e in cfg["entrees"]:
            if e in sorties:
                d.append(f'"sif_{sorties[e]}" -> "sif_{nom}";')
            else:
                lab_e = e if not valeurs else f"{e}\\n{float(valeurs[e]):g}"
                d.append(f'"in_{e}" [label="{lab_e}", fillcolor="#0f7a5a", fontcolor="white"];')
                d.append(f'"in_{e}" -> "sif_{nom}";')
    texte = res["niveau"].replace("niveau", "Niveau ") if res else "Niveau 1 à 6"
    d.append(f'"out" [label="{texte}", fillcolor="#e8a317", shape=box];')
    d.append('"sif_niveau" -> "out";')
    d.append("}")
    return "\n".join(d)

COULEURS = ["#c0392b", "#e67e22", "#f1c40f", "#a3cb38", "#27ae60", "#1e8449"]


def terrain(nom_joueur, num_niveau):
    """Terrain en 4-3-3 : le joueur est placé au poste d'ailier gauche, coloré selon son niveau."""
    fig, ax = plt.subplots(figsize=(4.2, 6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), 100, 100, color="#2e8b4f"))
    ax.plot([2, 98, 98, 2, 2], [2, 2, 98, 98, 2], color="white", lw=1.2)
    ax.plot([2, 98], [50, 50], color="white", lw=1.2)
    ax.add_patch(plt.Circle((50, 50), 9, fill=False, ec="white", lw=1.2))
    for y0 in (2, 80):
        ax.add_patch(plt.Rectangle((22, y0), 56, 18, fill=False, ec="white", lw=1.2))
    autres = [(50, 9), (14, 27), (38, 24), (62, 24), (86, 27),
              (28, 50), (50, 44), (72, 50), (84, 76), (50, 82)]
    for x, y in autres:
        ax.scatter(x, y, s=300, c="#bbbbbb", ec="white", zorder=3)
    ax.scatter(18, 76, s=900, c=COULEURS[num_niveau - 1], ec="white", lw=2, zorder=4)
    ax.text(18, 76, str(num_niveau), color="white", ha="center", va="center",
            fontsize=14, fontweight="bold", zorder=5)
    ax.text(18, 66, nom_joueur, color="white", ha="center", fontsize=10, fontweight="bold")
    ax.text(18, 91, "LW", color="white", ha="center", fontsize=9)
    return fig


st.set_page_config(page_title="Scout flou : ailier gauche", layout="wide")
st.title("Scout flou : niveau d'un ailier gauche")
variables = m.charger("variables.json")
regles = m.charger("regles.json")
t_var, t_reg, t_test, t_terr = st.tabs(["1. Variables", "2. Règles", "3. Test", "4. Terrain"])

# ---------- 1. Variables ----------
with t_var:
    nom = st.selectbox("Variable", list(variables), key="v_nom")
    var = variables[nom]
    st.caption(f"Unité : {var['unite']} · plage {var['min']} à {var['max']}")
    gauche, droite = st.columns(2)
    nouveaux = {}
    with gauche:
        for t, p in var["termes"].items():
            st.markdown(f"**{t}** (a, b, c, d)")
            c = st.columns(4)
            nouveaux[t] = [c[i].number_input("abcd"[i], value=float(p[i]), step=0.1,
                                             format="%.2f", key=f"{nom}_{t}_{i}") for i in range(4)]
    with droite:
        xs = np.linspace(var["min"], var["max"], 300)
        fig, ax = plt.subplots(figsize=(6, 3))
        for t, p in nouveaux.items():
            ax.plot(xs, [m.trapeze(x, *p) for x in xs], label=t)
        ax.set_ylim(0, 1.05)
        ax.set_xlabel(var["unite"])
        ax.set_ylabel("degré d'appartenance")
        ax.legend()
        st.pyplot(fig)
        plt.close(fig)
    if st.button("Enregistrer la variable"):
        if all(p[0] <= p[1] <= p[2] <= p[3] for p in nouveaux.values()):
            variables[nom]["termes"] = nouveaux
            m.sauver("variables.json", variables)
            st.success("Variable enregistrée")
        else:
            st.error("Il faut a ≤ b ≤ c ≤ d pour chaque terme.")

# ---------- 2. Règles ----------
with t_reg:
    sif = st.selectbox("Système d'inférence", list(m.SIFS), key="r_sif")
    cfg = m.SIFS[sif]
    lignes = [{**{v: r["si"].get(v) for v in cfg["entrees"]}, "alors": r["alors"]}
              for r in regles[sif]]
    df = pd.DataFrame(lignes, columns=cfg["entrees"] + ["alors"])
    colcfg = {v: st.column_config.SelectboxColumn(v, options=list(variables[v]["termes"]))
              for v in cfg["entrees"]}
    colcfg["alors"] = st.column_config.SelectboxColumn(
        "ALORS " + cfg["sortie"], options=list(variables[cfg["sortie"]]["termes"]), required=True)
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

# ---------- 3. Test ----------
with t_test:
    joueurs = pd.read_csv(m.DATA / "joueurs.csv")
    mode = st.radio("Joueur", ["De la base", "Saisie manuelle"], horizontal=True)
    if mode == "De la base":
        nom_j = st.selectbox("Choisir un joueur", joueurs["nom"])
        ligne = joueurs[joueurs["nom"] == nom_j]
        st.dataframe(ligne, hide_index=True)
        joueur = ligne.iloc[0].to_dict()
    else:
        joueur, cs = {}, st.columns(4)
        for i, k in enumerate(m.BRUTES):
            v = variables[k]
            milieu = float(v["min"] + (v["max"] - v["min"]) / 2)
            joueur[k] = cs[i % 4].number_input(f"{k} ({v['unite']})", float(v["min"]),
                                               float(v["max"]), milieu, key=f"man_{k}")
    st.caption("Schéma de composition : vert = valeurs du joueur, bleu = SIF, orange = niveau final")
    zone = st.empty()
    zone.graphviz_chart(schema(joueur))
    if st.button("Analyser", type="primary"):
        res = m.evaluer(joueur, variables, regles)
        zone.graphviz_chart(schema(joueur, res))
        st.metric("Niveau comme ailier gauche", res["niveau"].replace("niveau", "Niveau "),
                  f"score {res['score']:.1f} / 100", delta_color="off")
        for nom_sif, tr in res["trace"].items():
            with st.expander(f"SIF {nom_sif} : résultat {tr['valeur']:.2f}",
                             expanded=(nom_sif == "niveau")):
                st.write("**1. Fuzzification** (degré de chaque terme)")
                st.dataframe(pd.DataFrame(tr["fuzz"]).T.round(2))
                st.write("**2. Règles déclenchées** (force = minimum des conditions)")
                actives = sorted([r for r in tr["regles"] if r["force"] > 0], key=lambda r: -r["force"])
                if actives:
                    st.dataframe(pd.DataFrame([{
                        "SI": " ET ".join(f"{v} = {t}" for v, t in r["regle"]["si"].items()),
                        "ALORS": r["regle"]["alors"], "force": round(r["force"], 2)}
                        for r in actives]), hide_index=True)
                else:
                    st.warning("Aucune règle déclenchée : ajoutez des règles pour ce cas.")

# ---------- 4. Terrain ----------
with t_terr:
    base = pd.read_csv(m.DATA / "joueurs.csv")
    lignes = []
    for _, r in base.iterrows():
        res = m.evaluer(r.to_dict(), variables, regles)
        lignes.append({"nom": r["nom"], "niveau": int(res["niveau"].replace("niveau", "")),
                       "score": round(res["score"], 1)})
    classement = pd.DataFrame(lignes).sort_values("score", ascending=False).reset_index(drop=True)
    choix = st.selectbox("Joueur au poste d'ailier gauche", classement["nom"], key="terrain_joueur")
    ligne_c = classement[classement["nom"] == choix].iloc[0]
    colg, cold = st.columns([1, 1])
    with colg:
        fig_t = terrain(choix, int(ligne_c["niveau"]))
        st.pyplot(fig_t)
        plt.close(fig_t)
    with cold:
        st.write("**Classement des candidats au poste d'ailier gauche**")
        st.dataframe(classement, hide_index=True)