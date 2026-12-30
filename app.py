"""Interface Streamlit du mini-modèle. Tous les calculs sont dans catastrophes.py."""

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

import catastrophes as cat

MILLION = 1_000_000
CREME, ENCRE, ORANGE, GRILLE = "#fbf6ec", "#3b2a1e", "#c8791e", "#e3d6c0"


def en_francais(nombre, decimales=1):
    return f"{nombre:.{decimales}f}".replace(".", ",")


# Streamlit relance tout le script à chaque clic : le cache évite de resimuler
# quand seule la couche change.
@st.cache_data(max_entries=20, show_spinner="Simulation des tempêtes…")
def simuler(nb_annees, tempetes_par_an, graine):
    return cat.simuler_pertes_annuelles(nb_annees, tempetes_par_an, graine)


def nouveau_tirage():
    st.session_state.graine += 1


def tracer_courbe(pertes, priorite, portee):
    """Courbe « une année sur N », avec la partie payée par la couche en orange."""
    # Il reste au moins 10 années au-delà du dernier point : plus loin, la courbe
    # ne reposerait que sur quelques années tirées au hasard.
    periode_max = min(1000, len(pertes) // 10)
    periodes = np.geomspace(2, periode_max, 300)
    courbe = cat.perte_une_annee_sur(pertes, periodes) / MILLION
    payee = cat.perte_couche(courbe, priorite, portee)

    figure, axe = plt.subplots(figsize=(9, 4.6), facecolor=CREME)
    axe.set_facecolor(CREME)
    axe.fill_between(
        periodes, priorite, priorite + payee, where=payee > 0,
        color=ORANGE, alpha=0.55, linewidth=0, label="Payé par la couche",
    )
    axe.plot(periodes, courbe, color=ENCRE, linewidth=2, label="Perte annuelle")
    for niveau, nom in ((priorite, "priorité"), (priorite + portee, "plafond")):
        axe.axhline(niveau, color=ENCRE, linewidth=0.8, linestyle=(0, (4, 4)))
        axe.annotate(
            f"{nom} : {en_francais(niveau)} M€", (2, niveau),
            xytext=(4, 4), textcoords="offset points", color=ENCRE, fontsize=9,
        )

    axe.set_xscale("log")
    reperes = [n for n in (2, 5, 10, 20, 50, 100, 200, 500, 1000) if n <= periode_max]
    axe.set_xticks(reperes, [str(n) for n in reperes])
    axe.minorticks_off()
    axe.set_xlim(2, periode_max)
    axe.set_ylim(0, max(courbe.max(), priorite + portee) * 1.1)
    axe.set_xlabel("Une année sur N", color=ENCRE)
    axe.set_ylabel("Perte de l'année (M€)", color=ENCRE)
    axe.tick_params(colors=ENCRE, length=0)
    axe.grid(axis="y", color=GRILLE, linewidth=0.8)
    axe.set_axisbelow(True)
    axe.spines[:].set_visible(False)
    axe.legend(loc="upper left", bbox_to_anchor=(0, 1.12), ncols=2, frameon=False,
               labelcolor=ENCRE)
    return figure


def page_simulation():
    st.title("Tempêtes et réassurance")
    st.write("Une côte inventée, 800 maisons, des milliers d'années simulées.")

    with st.sidebar:
        st.header("Les tempêtes")
        tempetes = st.slider("Tempêtes par an (en moyenne)", 0.1, 2.0, cat.TEMPETES_PAR_AN, 0.1)
        nb_annees = st.slider("Nombre d'années simulées", 2_000, 50_000, 10_000, 1_000)
        st.header("La couche")
        priorite = st.slider("Priorité (M€)", 0.0, 20.0, 2.0, 0.5)
        portee = st.slider("Portée (M€)", 0.5, 20.0, 5.0, 0.5)
        chargement = st.slider(
            "Chargement pour risque", 0.0, 1.0, 0.2, 0.05,
            help="Prime = perte moyenne de la couche + chargement × écart-type",
        )

    st.session_state.setdefault("graine", 0)
    pertes = simuler(nb_annees, tempetes, st.session_state.graine)

    prime = cat.prime_couche(pertes, priorite * MILLION, portee * MILLION, chargement)
    touchee = cat.frequence_touchee(pertes, priorite * MILLION)
    sur_200 = cat.perte_une_annee_sur(pertes, 200) / MILLION

    gauche, milieu, droite = st.columns(3)
    gauche.metric("Prime de la couche", f"{en_francais(prime / MILLION, 2)} M€")
    milieu.metric("Années où la couche est touchée", f"{en_francais(touchee * 100)} %")
    droite.metric("Perte une année sur 200", f"{en_francais(sur_200)} M€")

    figure = tracer_courbe(pertes, priorite, portee)
    st.pyplot(figure)
    plt.close(figure)

    st.table({
        "Une année sur": ["10", "50", "100", "200"],
        "Perte (M€)": [
            en_francais(cat.perte_une_annee_sur(pertes, n) / MILLION) for n in (10, 50, 100, 200)
        ],
    })

    st.subheader("Et avec un autre hasard ?")
    st.write(
        "Le bouton garde les mêmes réglages et tire au sort d'autres tempêtes. "
        "L'estimation « une année sur 200 » change : "
        f"elle repose sur les {nb_annees // 200} pires années seulement."
    )
    st.button("Relancer avec un autre tirage", on_click=nouveau_tirage)

    # Les tirages ne se comparent qu'à réglages égaux : sinon on repart de zéro.
    reglages = (nb_annees, tempetes)
    if st.session_state.get("reglages") != reglages:
        st.session_state.reglages = reglages
        st.session_state.essais = {}
    essais = st.session_state.essais
    essais[st.session_state.graine] = sur_200
    if len(essais) > 1:
        liste = " · ".join(en_francais(v) for v in essais.values())
        st.write(f"**{len(essais)} tirages (M€) :** {liste}")
        st.write(
            f"Du plus bas au plus haut : {en_francais(min(essais.values()))} "
            f"à {en_francais(max(essais.values()))} M€."
        )


def page_explication():
    st.title("Comment marche le modèle")
    st.markdown(f"""
Un **modèle de catastrophe** répond à une question : combien peut coûter une très
mauvaise année ? On n'a pas mille ans d'archives, alors on invente des milliers
d'années de tempêtes et on compte les dégâts.

### Les cinq étapes

1. **Les maisons.** {cat.NB_MAISONS} maisons sont placées au hasard sur une côte de
   {cat.LONGUEUR_COTE_KM} km, jusqu'à {cat.PROFONDEUR_KM} km dans les terres. Chacune a un prix.
2. **Les tempêtes.** Chaque année, on tire au sort leur nombre (souvent 0 ou 1),
   leur force et l'endroit où elles arrivent.
3. **Le vent sur chaque maison.** Il est maximal au centre de la tempête, puis il
   faiblit quand on s'éloigne du centre ou de la mer.
4. **Les dégâts.** Sous {cat.VENT_SANS_DEGATS} km/h, rien. À {cat.VENT_DESTRUCTION} km/h,
   la maison est détruite. Entre les deux, les dégâts montent de plus en plus vite.
5. **La perte de l'année.** On additionne les dégâts de toutes les maisons et de
   toutes les tempêtes de l'année.

### « Une année sur N »

On classe les années de la moins chère à la plus chère. La perte « une année sur
100 » est dépassée par 1 % des années. Cela ne veut **pas** dire qu'elle arrive
tous les 100 ans pile : chaque année, il y a 1 chance sur 100, même si elle est
arrivée l'an dernier.

### La couche de réassurance

L'assureur garde les petites pertes et achète une protection pour les grosses.

- **Priorité** : ce que l'assureur paie d'abord lui-même.
- **Portée** : le maximum que paie le réassureur.
- **Plafond** : priorité + portée. Au-delà, l'assureur paie de nouveau.

Exemple avec une priorité de 2 M€ et une portée de 5 M€ :

| Perte de l'année | Payé par le réassureur | Gardé par l'assureur |
|---|---|---|
| 1 M€ | 0 M€ | 1 M€ |
| 4 M€ | 2 M€ | 2 M€ |
| 20 M€ | 5 M€ | 15 M€ |

### La prime

**Prime = perte moyenne de la couche + chargement × écart-type**

La perte moyenne couvre ce que le réassureur paie en moyenne. L'écart-type mesure
à quel point les années sont différentes : le chargement le rémunère pour ce risque.

### Pourquoi l'estimation « une année sur 200 » bouge

Avec 10 000 années simulées, elle repose sur les 50 pires années. Un autre tirage
donne d'autres années extrêmes, donc un autre chiffre. Plus on simule d'années,
moins il bouge. Mais simuler plus ne corrige pas un modèle faux.

### Ses simplifications

- **Rien n'est réel.** La côte, les maisons, les vents et les dégâts sont inventés.
  Les vents et le seuil de dégâts ont été réglés pour obtenir environ 0,6 M€ une
  année sur 10 et 7 M€ une année sur 100.
- **La tempête ne bouge pas.** Elle a un centre et une largeur fixe, sans trajectoire.
- **Aucune limite au vent.** Le tirage peut donner, très rarement, un vent
  impossible dans la réalité.
- **Seulement le vent.** Ni inondation, ni vague, ni pluie.
- **Toutes les maisons résistent pareil**, quels que soient leur âge et leurs matériaux.
- **Pas d'incertitude sur les dégâts** : le même vent donne toujours le même dommage.
- **Les tempêtes sont indépendantes.** En vrai, elles arrivent parfois en série.
- **Le climat ne change pas** d'une année à l'autre.
- **L'assureur paie tout** : pas de franchise ni de plafond pour les propriétaires.
- **La couche s'applique au total de l'année.** Beaucoup de vrais contrats
  s'appliquent à chaque tempête.
- **La prime est simplifiée** : ni frais, ni impôts, ni reconstitution de la couche
  après un sinistre.

Ce modèle sert à comprendre le principe. Il ne peut pas servir à fixer un vrai prix.
""")


st.set_page_config(page_title="Tempêtes et réassurance")
st.navigation([
    st.Page(page_simulation, title="Simulation", default=True),
    st.Page(page_explication, title="Comprendre le modèle"),
]).run()
