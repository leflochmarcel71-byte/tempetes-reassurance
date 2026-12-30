"""Mini-modèle de catastrophe : des tempêtes simulées sur une côte inventée.

Ce fichier ne contient que les calculs. L'interface est dans app.py.

ATTENTION : aucune donnée réelle. Toutes les constantes ci-dessous sont
INVENTÉES. Les vents et le seuil de dégâts ont été réglés pour obtenir des pertes d'environ
0,6 M€ une année sur 10 et 7 M€ une année sur 100 : retrouver ces deux chiffres
ne prouve donc pas que le modèle est juste.
"""

import numpy as np

# --- La côte et les maisons (valeurs inventées) ---
NB_MAISONS = 800
LONGUEUR_COTE_KM = 200
PROFONDEUR_KM = 30  # les maisons sont entre 0 et 30 km de la mer
VALEUR_MEDIANE = 250_000  # euros
DISPERSION_VALEUR = 0.4  # plus c'est grand, plus les prix sont variés

# --- Les tempêtes (valeurs inventées) ---
TEMPETES_PAR_AN = 0.8  # en moyenne
VENT_MINIMUM = 90  # km/h, au centre de la tempête quand elle touche la côte
VENT_ECHELLE = 29  # km/h, plus c'est grand, plus les tempêtes violentes sont fréquentes
RAYON_KM = 25  # largeur de la zone de vents forts
FREINAGE_KM = 80  # distance dans les terres sur laquelle le vent faiblit

# --- Les dommages (valeurs inventées) ---
VENT_SANS_DEGATS = 80  # km/h, en dessous : aucun dégât
VENT_DESTRUCTION = 250  # km/h, au-dessus : maison entièrement détruite


def creer_maisons(graine=1):
    """Place les maisons au hasard. La graine fixe garde toujours les mêmes."""
    hasard = np.random.default_rng(graine)
    position = hasard.uniform(0, LONGUEUR_COTE_KM, NB_MAISONS)
    distance_mer = hasard.uniform(0, PROFONDEUR_KM, NB_MAISONS)
    valeur = hasard.lognormal(np.log(VALEUR_MEDIANE), DISPERSION_VALEUR, NB_MAISONS)
    return position, distance_mer, valeur


def dommage(vent):
    """Part de la maison détruite, entre 0 (intacte) et 1 (détruite)."""
    intensite = (vent - VENT_SANS_DEGATS) / (VENT_DESTRUCTION - VENT_SANS_DEGATS)
    # Le cube : les dégâts montent lentement au début, puis de plus en plus vite.
    return np.clip(intensite, 0, 1) ** 3


def perte_tempete(vent_max, centre, maisons):
    """Perte totale, en euros, causée par une seule tempête."""
    position, distance_mer, valeur = maisons
    ecart = position - centre
    vent = vent_max * np.exp(-((ecart / RAYON_KM) ** 2) / 2)  # loin du centre
    vent = vent * np.exp(-distance_mer / FREINAGE_KM)  # loin de la mer
    return np.sum(dommage(vent) * valeur)


def simuler_pertes_annuelles(nb_annees, tempetes_par_an=TEMPETES_PAR_AN, graine=0):
    """Renvoie un tableau : la perte totale de chaque année simulée, en euros."""
    hasard = np.random.default_rng(graine)
    maisons = creer_maisons()

    # Combien de tempêtes chaque année ? Souvent 0 ou 1, parfois 2 ou plus.
    # intp : l'entier attendu par np.repeat, y compris dans un navigateur (32 bits).
    nb_par_an = hasard.poisson(tempetes_par_an, nb_annees).astype(np.intp)
    nb_total = nb_par_an.sum()

    # Force et lieu d'arrivée de chaque tempête.
    vents = VENT_MINIMUM + hasard.exponential(VENT_ECHELLE, nb_total)
    centres = hasard.uniform(0, LONGUEUR_COTE_KM, nb_total)
    pertes = [perte_tempete(v, c, maisons) for v, c in zip(vents, centres)]

    # À quelle année appartient chaque tempête ? On additionne par année.
    annees = np.repeat(np.arange(nb_annees), nb_par_an)
    return np.bincount(annees, weights=pertes, minlength=nb_annees)


def perte_une_annee_sur(pertes, periode):
    """Perte atteinte ou dépassée en moyenne une année sur `periode`."""
    return np.quantile(pertes, 1 - 1 / periode)


def perte_couche(perte, priorite, portee):
    """Part payée par le réassureur : au-dessus de la priorité, au plus la portée."""
    return np.clip(perte - priorite, 0, portee)


def prime_couche(pertes, priorite, portee, chargement):
    """Prime = perte moyenne de la couche + chargement x écart-type."""
    payees = perte_couche(pertes, priorite, portee)
    return payees.mean() + chargement * payees.std()


def frequence_touchee(pertes, priorite):
    """Part des années (entre 0 et 1) où la perte dépasse la priorité."""
    return np.mean(pertes > priorite)


if __name__ == "__main__":
    MILLION = 1_000_000
    pertes = simuler_pertes_annuelles(20_000)
    for periode in (10, 50, 100, 200):
        perte = perte_une_annee_sur(pertes, periode)
        print(f"Une année sur {periode:>3} : {perte / MILLION:5.1f} M€")

    # Couche d'exemple (inventée) : 5 M€ de portée au-dessus de 2 M€.
    priorite, portee, chargement = 2 * MILLION, 5 * MILLION, 0.2
    prime = prime_couche(pertes, priorite, portee, chargement)
    touchee = frequence_touchee(pertes, priorite)
    print(f"Prime de la couche : {prime / MILLION:.2f} M€")
    print(f"Couche touchée     : {touchee:.1%} des années")
