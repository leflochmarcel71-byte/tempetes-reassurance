"""Page « Jouer ». Elle ne fait qu'afficher : toutes les règles sont dans jeu.py."""

import random

import matplotlib.pyplot as plt
import streamlit as st

import catastrophes as cat
import jeu
from affichage import CREME, ENCRE, GRILLE, MILLION, ORANGE, en_francais

COULEURS = {"Toi": ORANGE, "Prudent": "#3a55a8", "Moyen": "#2a9d8f", "Imprudent": "#8c2340"}
NOMS_COUCHES = {"aucune": "Aucune", "petite": "Petite couche", "grande": "Grande couche"}
AVERTISSEMENT = "Tout est inventé : la côte, les tempêtes, les compagnies et les prix."


def euros(nombre):
    return f"{nombre:,.0f} €".replace(",", " ")


# --- Les boutons ---
def commencer(numero=None):
    st.session_state.partie = jeu.nouvelle_partie(numero or st.session_state.numero)
    # Sans ça, les réglages de la partie précédente resteraient affichés.
    st.session_state.pop("prix", None)
    st.session_state.pop("couche", None)


def jouer():
    st.session_state.partie = jeu.jouer_une_annee(
        st.session_state.partie, st.session_state.prix, st.session_state.couche
    )


def quitter():
    del st.session_state.partie


# --- Les graphiques ---
def creer_figure(hauteur):
    figure, axe = plt.subplots(figsize=(9, hauteur), facecolor=CREME)
    axe.set_facecolor(CREME)
    axe.set_xlabel("Année", color=ENCRE)
    axe.set_ylabel("M€", color=ENCRE)
    axe.xaxis.get_major_locator().set_params(integer=True)  # pas d'année 1,5
    axe.yaxis.set_major_formatter(lambda valeur, _: en_francais(valeur))
    axe.tick_params(colors=ENCRE, length=0)
    axe.grid(axis="y", color=GRILLE, linewidth=0.8)
    axe.set_axisbelow(True)
    axe.spines[:].set_visible(False)
    return figure, axe


def montrer(figure):
    st.pyplot(figure)
    plt.close(figure)


def tracer_pertes(historique):
    figure, axe = creer_figure(2.8)
    annees = range(1, len(historique) + 1)
    garde = [bilan["garde"]["Toi"] / MILLION for bilan in historique]
    paye = [bilan["reassureur"]["Toi"] / MILLION for bilan in historique]
    axe.bar(annees, garde, 0.7, color=ORANGE, edgecolor=CREME, label="Payé par toi")
    axe.bar(annees, paye, 0.7, bottom=garde, color=ENCRE, edgecolor=CREME,
            label="Payé par le réassureur")
    axe.set_xlim(0.4, jeu.NB_ANNEES + 0.6)
    axe.set_xticks([1, 5, 10, 15, 20, 25, 30])
    axe.set_ylim(0, max(0.5, *(a + b for a, b in zip(garde, paye))) * 1.1)
    axe.legend(loc="upper left", bbox_to_anchor=(0, 1.2), ncols=2, frameon=False, labelcolor=ENCRE)
    return figure


def tracer_capitaux(historique):
    figure, axe = creer_figure(4.6)
    axe.axhline(0, color=ENCRE, linewidth=0.8)
    for nom in reversed(jeu.NOMS):  # ma courbe en dernier, donc au-dessus
        courbe = [jeu.CAPITAL_DEPART / MILLION]
        for bilan in historique:
            courbe.append(bilan["capital"][nom] / MILLION)
            if courbe[-1] < 0:
                break
        axe.plot(courbe, color=COULEURS[nom], linewidth=3.5 if nom == "Toi" else 2, label=nom)
        if courbe[-1] < 0:
            axe.plot(len(courbe) - 1, courbe[-1], "X", color=COULEURS[nom], markersize=10,
                     markeredgecolor=CREME)
    axe.set_xlim(0, len(historique) + 0.3)
    poignees, noms = axe.get_legend_handles_labels()
    axe.legend(poignees[::-1], noms[::-1], loc="upper left", bbox_to_anchor=(0, 1.12), ncols=4,
               frameon=False, labelcolor=ENCRE)
    return figure


# --- Les trois écrans ---
def ecran_accueil():
    st.write(
        f"Tu diriges une compagnie d'assurance pendant {jeu.NB_ANNEES} ans, face à trois "
        f"concurrents. Vous partez tous avec {euros(jeu.CAPITAL_DEPART)} et le même nombre de "
        "clients. Le but : finir avec le plus gros capital, sans faire faillite."
    )
    st.markdown(f"""
- **Ton prix.** Plus il est bas, plus tu gagnes de clients, mais ils ne bougent pas tous
  d'un coup. Une forte hausse en fait partir davantage.
- **Ta réassurance.** Elle paie une partie des grosses pertes. Elle coûte plus que ce
  qu'elle rembourse en moyenne, et son prix monte après une grosse catastrophe.
- **Les tempêtes.** Les mêmes pour tout le monde : chacun paie selon sa part de marché.
  Une année moyenne, elles coûtent environ
  {euros(jeu.pertes_de_reference().mean() / cat.NB_MAISONS)} par client. Une très
  mauvaise année, dix fois plus.
- **Tes frais.** {euros(jeu.FRAIS_PAR_CLIENT)} par client, plus {euros(jeu.FRAIS_FIXES)} par an.
- **La faillite.** Capital négatif : la partie s'arrête.
""")
    st.session_state.setdefault("numero_propose", random.randint(1, 9999))
    st.number_input(
        "Numéro de la partie", 1, 9999, st.session_state.numero_propose, key="numero",
        help="Le même numéro donne toujours les mêmes tempêtes.",
    )
    st.button("Commencer", type="primary", on_click=commencer)


def ligne_de_chiffres():
    """Des chiffres côte à côte, même sur un téléphone, où st.columns les empilerait."""
    return st.container(horizontal=True, gap="large")


def montrer_bilan(bilan, numero):
    """Ce qui vient de se passer."""
    st.subheader(f"Bilan de l'année {numero}")
    paye, garde = bilan["reassureur"]["Toi"], bilan["garde"]["Toi"]
    with ligne_de_chiffres():
        st.metric("Perte totale", jeu.montant(bilan["perte_totale"]), width="content")
        st.metric("Chez tes clients", jeu.montant(paye + garde), width="content")
        st.metric("Payé par le réassureur", jeu.montant(paye), width="content")
        st.metric("Payé par toi", jeu.montant(garde), width="content")
    for nom in bilan["faillites"]:
        if nom != "Toi":
            st.warning(f"{nom} fait faillite. Ses clients se répartissent entre les survivants.")


def tableau_du_marche(partie):
    prix = jeu.prix_concurrents(partie)
    st.table({
        "Concurrent": list(jeu.CONCURRENTS),
        "Prix cette année": [euros(prix[n]) if n in prix else "Faillite" for n in jeu.CONCURRENTS],
        "Clients": [f"{partie.clients[n]:.0f}" for n in jeu.CONCURRENTS],
        "Capital": [jeu.montant(partie.capital[n]) if n in prix else "–" for n in jeu.CONCURRENTS],
        "Réassurance": [NOMS_COUCHES[jeu.COUCHE_CHOISIE[n]] for n in jeu.CONCURRENTS],
    })


def decrire_couche(partie, couche):
    if couche == "aucune":
        return "Tu paies tout"
    part = partie.clients["Toi"] / cat.NB_MAISONS
    priorite, portee = (montant * part for montant in jeu.COUCHES[couche])
    return (
        f"{euros(jeu.cout_reassurance(partie, couche))} par client. Paie tes pertes entre "
        f"{jeu.montant(priorite)} et {jeu.montant(priorite + portee)}"
    )


def ecran_annee(partie):
    dernier = partie.historique[-1] if partie.historique else None
    if dernier:
        montrer_bilan(dernier, len(partie.historique))

    st.header(f"Année {jeu.annee(partie)} sur {jeu.NB_ANNEES}")
    avant_capital, avant_clients = jeu.CAPITAL_DEPART, partie.clients["Toi"]
    if dernier:
        avant_clients = dernier["clients"]["Toi"]
    if len(partie.historique) > 1:
        avant_capital = partie.historique[-2]["capital"]["Toi"]
    ecart_capital = (partie.capital["Toi"] - avant_capital) / MILLION
    ecart_clients = round(partie.clients["Toi"]) - round(avant_clients)
    hausse = round((partie.indice - 1) * 100)
    with ligne_de_chiffres():
        st.metric("Ton capital", jeu.montant(partie.capital["Toi"]),
                  f"{en_francais(ecart_capital, 2)} M€" if dernier else None, width="content")
        st.metric("Tes clients", f"{partie.clients['Toi']:.0f} sur {cat.NB_MAISONS}",
                  ecart_clients if dernier else None, width="content")
        st.metric("Prix de la réassurance", f"+{hausse} %" if hausse else "Normal", width="content")

    tableau_du_marche(partie)

    st.slider("Ton prix, par client et par an (€)", jeu.PRIX_MIN, jeu.PRIX_MAX,
              dernier["prix"]["Toi"] if dernier else 1500, 10, key="prix")
    couches = list(jeu.COUCHES)
    st.radio("Ta réassurance", couches, couches.index(dernier["couche"]) if dernier else 0,
             format_func=NOMS_COUCHES.get, key="couche",
             captions=[decrire_couche(partie, couche) for couche in couches])
    st.button(f"Jouer l'année {jeu.annee(partie)}", type="primary", on_click=jouer)

    if dernier:
        st.subheader("Tes pertes passées")
        montrer(tracer_pertes(partie.historique))
    st.caption(f"Partie n° {partie.numero}. {AVERTISSEMENT}")


def ecran_fin(partie):
    montrer_bilan(partie.historique[-1], len(partie.historique))
    ordre = jeu.classement(partie)
    if partie.capital["Toi"] < 0:
        st.header(f"Faillite l'année {len(partie.historique)}")
    elif ordre[0] == "Toi":
        st.header("Tu finis premier")
    else:
        st.header(f"Tu finis {ordre.index('Toi') + 1}e sur {len(ordre)}")

    for phrase in jeu.explication(partie):
        st.markdown(f"- {phrase}")

    st.subheader("Ton capital face aux trois autres")
    montrer(tracer_capitaux(partie.historique))
    if any(capital < 0 for capital in partie.capital.values()):
        st.caption("Une croix marque une faillite.")
    st.table({
        "Compagnie": ordre,
        "Capital final": [
            jeu.montant(partie.capital[n]) if partie.capital[n] >= 0 else "Faillite" for n in ordre
        ],
    })
    gauche, droite = st.columns(2)
    gauche.button("Rejouer la même partie", on_click=commencer, args=(partie.numero,))
    droite.button("Nouvelle partie", type="primary", on_click=quitter)
    st.caption(f"Partie n° {partie.numero}. {AVERTISSEMENT}")


st.title("L'assureur, c'est toi")
if "partie" not in st.session_state:
    st.caption(AVERTISSEMENT)
    ecran_accueil()
elif jeu.terminee(st.session_state.partie):
    ecran_fin(st.session_state.partie)
else:
    ecran_annee(st.session_state.partie)
