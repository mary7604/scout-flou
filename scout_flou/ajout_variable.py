"""Ajout et retrait dynamiques de variables + schéma de l'architecture qui se met à jour tout seul.

Dans app.py (page Variables), ajoutez :
    from ajout_variable import formulaire_ajout, schema_dot      # en haut du fichier
    formulaire_ajout(variables, regles)                          # dans la page Variables
"""
import streamlit as st
import moteur as m


def schema_dot(valeurs=None, extra=None):
    """Schéma Graphviz construit à partir de m.SIFS : toute variable ajoutée y apparaît.
    extra = (nom, sif) pour prévisualiser une variable avant de l'ajouter."""
    sifs = {n: {"entrees": list(c["entrees"]), "sortie": c["sortie"]} for n, c in m.SIFS.items()}
    if extra and extra[1] in sifs and extra[0] not in sifs[extra[1]]["entrees"]:
        sifs[extra[1]]["entrees"].append(extra[0])
    sorties = {c["sortie"]: n for n, c in sifs.items()}
    d = ["digraph {", "rankdir=LR;", 'bgcolor="transparent";',
         'node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#E4E9E6"];']
    for nom, cfg in sifs.items():
        d.append(f'"sif_{nom}" [label="SIF {nom}", fillcolor="#163B32", fontcolor="white"];')
        for e in cfg["entrees"]:
            if e in sorties:
                d.append(f'"sif_{sorties[e]}" -> "sif_{nom}";')
            else:
                nouveau = bool(extra) and e == extra[0]
                lab = e if not valeurs or e not in valeurs else f"{e}\\n{float(valeurs[e]):g}"
                coul = "#FFE8A3" if nouveau else "#B7D96C"          # jaune = variable en cours d'ajout
                d.append(f'"in_{e}" [label="{lab}", fillcolor="{coul}", fontcolor="#163B32"];')
                d.append(f'"in_{e}" -> "sif_{nom}";')
    d += ['"out" [label="Niveau 1 à 6", fillcolor="white", fontcolor="#163B32"];', '"sif_niveau" -> "out";', "}"]
    return "\n".join(d)


def formulaire_ajout(variables, regles):
    """Formulaire d'ajout / retrait de variable. Après un ajout, la page est relancée : tout est rechargé."""
    if "nv_msg" in st.session_state:
        st.success(st.session_state.pop("nv_msg"))
    with st.expander("Ajouter ou retirer une variable"):
        st.markdown("**Ajouter une variable**")
        c1, c2, c3 = st.columns(3)
        nom = c1.text_input("Nom technique", placeholder="centres", key="nv_nom")
        lib = c2.text_input("Nom lisible", placeholder="Centres réussis", key="nv_lib")
        unite = c3.text_input("Unité", placeholder="%", key="nv_unite")
        c4, c5, c6 = st.columns(3)
        vmin = c4.number_input("Minimum", value=0.0, key="nv_min")
        vmax = c5.number_input("Maximum", value=100.0, key="nv_max")
        sif = c6.selectbox("Entrée de quel système ?", list(m.SIFS), index=len(m.SIFS) - 1, key="nv_sif")
        st.caption("4 points repères p1 ≤ p2 ≤ p3 ≤ p4 : ils construisent faible, moyen et fort "
                   "(faible = min, min, p1, p2 · moyen = p1, p2, p3, p4 · fort = p3, p4, max, max).")
        cs = st.columns(4)
        reperes = [cs[i].number_input(f"p{i + 1}", value=float(vmin + (vmax - vmin) * f), key=f"nv_p{i}_{vmin}_{vmax}")
                   for i, f in enumerate((0.2, 0.35, 0.5, 0.65))]
        st.markdown("**Architecture** (jaune = variable en cours d'ajout)")
        valide = bool(nom.strip()) and nom.strip() not in variables
        st.graphviz_chart(schema_dot(extra=(nom.strip(), sif) if valide else None))
        if st.button("Ajouter la variable", key="nv_btn"):
            try:
                m.ajouter_variable(variables, nom, lib, unite, vmin, vmax, reperes, sif)
            except ValueError as e:
                st.error(str(e))
            else:
                st.session_state["nv_msg"] = (f"Variable « {nom.strip()} » ajoutée au système {sif} et au fichier "
                                              f"joueurs.csv. Elle n'influence le niveau que si une règle l'utilise "
                                              f"(page Règles, une nouvelle colonne est apparue).")
                st.rerun()
        st.markdown("**Retirer une variable**")
        a_retirer = st.selectbox("Variable à retirer", m.BRUTES, key="nv_ret")
        if st.button("Retirer", key="nv_btn_ret"):
            try:
                m.retirer_variable(variables, regles, a_retirer)
            except ValueError as e:
                st.error(str(e))
            else:
                st.session_state["nv_msg"] = f"Variable « {a_retirer} » retirée."
                st.rerun()
