"""Les règles du jeu « L'assureur, c'est toi ». Aucun affichage ici.

ATTENTION : tout est INVENTÉ, les compagnies comme les prix. Les réglages
ci-dessous ont été choisis pour que la partie soit intéressante (voir le tableau
de test_jeu.py), pas pour ressembler à un vrai marché.
"""

from functools import cache
from typing import NamedTuple

import catastrophes as cat

NB_ANNEES = 30
TEMPETES_PAR_AN = 2  # plus que dans la simulation, pour qu'il se passe quelque chose

# --- Les compagnies (montants en euros) ---
CONCURRENTS = ("Prudent", "Moyen", "Imprudent")
NOMS = ("Toi", *CONCURRENTS)
CAPITAL_DEPART = 800_000
FRAIS_FIXES = 30_000  # par an et par compagnie
FRAIS_PAR_CLIENT = 150  # par an
PRIX_MIN, PRIX_MAX = 800, 3_000  # par client et par an

# Le prix d'un concurrent = ce montant + ce que lui coûte sa réassurance.
PRIX_HORS_REASSURANCE = {"Prudent": 1_000, "Moyen": 1_100, "Imprudent": 1_050}
COUCHE_CHOISIE = {"Prudent": "grande", "Moyen": "petite", "Imprudent": "aucune"}

# --- Les clients ---
PART_MOBILE = 0.25  # part des clients qui comparent les prix chaque année
PART_MOBILE_MAX = 0.9  # après une forte hausse : +10 % de prix, 10 points de plus qui comparent
SENSIBILITE_PRIX = 4  # plus c'est grand, plus ils choisissent le moins cher

# --- La réassurance ---
# (priorité, portée) pour les 800 maisons : chaque compagnie en prend sa part de marché.
COUCHES = {
    "aucune": (0, 0),
    "petite": (2_000_000, 4_000_000),
    "grande": (1_000_000, 14_000_000),
}
CHARGEMENT = 0.05
ANNEES_GROSSE_CATASTROPHE = 10  # « grosse » : une perte vue une année sur 10
HAUSSE_APRES_CATASTROPHE = 1.5
INDICE_MAX = 2.5
RETOUR_AU_CALME = 0.3  # part de la hausse qui disparaît chaque année calme


class Etat(NamedTuple):
    numero: int
    tempetes: tuple  # pertes totales des 30 années, tirées dès le départ : ne pas les montrer
    capital: dict
    clients: dict
    indice: float = 1.0  # prix de la réassurance, 1 = prix normal
    historique: tuple = ()  # un bilan par année jouée


@cache
def pertes_de_reference():
    """Les années simulées qui servent à calculer le prix de la réassurance."""
    return cat.simuler_pertes_annuelles(10_000, TEMPETES_PAR_AN)


@cache
def prime_normale(couche):
    """Prime par client, quand l'indice vaut 1."""
    return cat.prime_couche(pertes_de_reference(), *COUCHES[couche], CHARGEMENT) / cat.NB_MAISONS


@cache
def seuil_grosse_catastrophe():
    return cat.perte_une_annee_sur(pertes_de_reference(), ANNEES_GROSSE_CATASTROPHE)


def nouvelle_partie(numero):
    pertes = cat.simuler_pertes_annuelles(NB_ANNEES, TEMPETES_PAR_AN, numero)
    return Etat(
        numero=numero,
        tempetes=tuple(pertes.tolist()),
        capital=dict.fromkeys(NOMS, CAPITAL_DEPART),
        clients=dict.fromkeys(NOMS, cat.NB_MAISONS / len(NOMS)),
    )


def annee(etat):
    """L'année à jouer, de 1 à 30."""
    return len(etat.historique) + 1


def terminee(etat):
    return etat.capital["Toi"] < 0 or annee(etat) > NB_ANNEES


def classement(etat):
    return sorted(NOMS, key=etat.capital.get, reverse=True)


def cout_reassurance(etat, couche):
    """Prix de la couche cette année, par client."""
    return prime_normale(couche) * etat.indice


def prix_affiche(etat, nom):
    prix = PRIX_HORS_REASSURANCE[nom] + cout_reassurance(etat, COUCHE_CHOISIE[nom])
    return min(prix, PRIX_MAX)


def prix_concurrents(etat):
    """Les prix de cette année, connus avant de fixer le mien."""
    return {nom: prix_affiche(etat, nom) for nom in CONCURRENTS if etat.capital[nom] >= 0}


def deplacer_clients(clients, prix, anciens_prix, survivants):
    """Une partie des clients, et tous ceux des compagnies en faillite, rechoisissent."""
    if not survivants:
        return dict.fromkeys(NOMS, 0)
    restent = dict.fromkeys(NOMS, 0)
    for nom in survivants:
        hausse = max(0, prix[nom] / anciens_prix[nom] - 1)
        restent[nom] = clients[nom] * (1 - min(PART_MOBILE + hausse, PART_MOBILE_MAX))
    cherchent = sum(clients.values()) - sum(restent.values())
    attrait = {nom: prix[nom] ** -SENSIBILITE_PRIX for nom in survivants}
    total = sum(attrait.values())
    return {nom: restent[nom] + cherchent * attrait.get(nom, 0) / total for nom in NOMS}


def jouer_une_annee(etat, prix, couche):
    """Joue une année avec mes deux décisions et renvoie le nouvel état."""
    if terminee(etat):
        raise ValueError("La partie est terminée.")
    if not PRIX_MIN <= prix <= PRIX_MAX:
        raise ValueError(f"Le prix doit être entre {PRIX_MIN} et {PRIX_MAX} €.")
    if couche not in COUCHES:
        raise ValueError(f"Couche inconnue : {couche}")

    tous_prix = {"Toi": prix} | prix_concurrents(etat)
    couches = {"Toi": couche} | COUCHE_CHOISIE
    anciens_prix = etat.historique[-1]["prix"] if etat.historique else tous_prix
    perte_totale = etat.tempetes[annee(etat) - 1]

    capital = dict(etat.capital)
    reassureur, garde, primes = (dict.fromkeys(NOMS, 0) for _ in range(3))
    for nom in tous_prix:
        part = etat.clients[nom] / cat.NB_MAISONS
        reassureur[nom] = float(cat.perte_couche(perte_totale, *COUCHES[couches[nom]])) * part
        garde[nom] = perte_totale * part - reassureur[nom]
        primes[nom] = cout_reassurance(etat, couches[nom]) * etat.clients[nom]
        recettes = (tous_prix[nom] - FRAIS_PAR_CLIENT) * etat.clients[nom]
        capital[nom] += recettes - primes[nom] - FRAIS_FIXES - garde[nom]

    survivants = [nom for nom in tous_prix if capital[nom] >= 0]
    if perte_totale > seuil_grosse_catastrophe():
        indice = min(etat.indice * HAUSSE_APRES_CATASTROPHE, INDICE_MAX)
    else:
        indice = 1 + (etat.indice - 1) * (1 - RETOUR_AU_CALME)

    bilan = {
        "perte_totale": perte_totale,
        "prix": tous_prix,
        "couche": couche,
        "clients": etat.clients,  # ceux de l'année, avant qu'ils ne se déplacent
        "indice": etat.indice,
        "prime_reassurance": primes,
        "reassureur": reassureur,
        "garde": garde,
        "capital": capital,
        "faillites": [nom for nom in tous_prix if nom not in survivants],
    }
    return etat._replace(
        capital=capital,
        clients=deplacer_clients(etat.clients, tous_prix, anciens_prix, survivants),
        indice=indice,
        historique=(*etat.historique, bilan),
    )


# --- Les trois phrases de fin ---
def montant(euros):
    return f"{euros / 1_000_000:.2f} M€".replace(".", ",")


def explication(etat):
    """Trois phrases sur ce qui m'a sauvé ou coulé : une tempête, la réassurance, le prix."""
    return [phrase_tempete(etat), phrase_reassurance(etat), phrase_prix(etat)]


def phrase_tempete(etat):
    couts = [bilan["reassureur"]["Toi"] + bilan["garde"]["Toi"] for bilan in etat.historique]
    if etat.capital["Toi"] < 0:
        debut = f"Ce qui t'a coulé : l'année {len(couts)}, "
        a_ma_charge = etat.historique[-1]["garde"]["Toi"]
        if etat.capital["Toi"] + a_ma_charge < 0:  # même sans tempête, c'était fini
            return debut + "tes dépenses ont dépassé tes recettes et tes réserves étaient vides."
        return debut + (
            f"les tempêtes ont coûté {montant(couts[-1])} chez tes clients, tu devais en payer "
            f"{montant(a_ma_charge)} et tes réserves n'ont pas suffi."
        )
    pire = max(couts)
    return (
        f"Ta pire année a été l'année {couts.index(pire) + 1} : les tempêtes ont coûté "
        f"{montant(pire)} chez tes clients, et tes réserves ont tenu."
    )


def phrase_reassurance(etat):
    primes = [bilan["prime_reassurance"]["Toi"] for bilan in etat.historique]
    recus = [bilan["reassureur"]["Toi"] for bilan in etat.historique]
    if any(primes):
        debut = f"La réassurance t'a coûté {montant(sum(primes))} et remboursé {montant(sum(recus))}"
    else:
        debut = "Tu n'as jamais acheté de réassurance"

    if etat.capital["Toi"] < 0:
        dernier = etat.historique[-1]
        part = dernier["clients"]["Toi"] / cat.NB_MAISONS

        def capital_avec(couche):
            prime = prime_normale(couche) * dernier["indice"] * dernier["clients"]["Toi"]
            recu = cat.perte_couche(dernier["perte_totale"], *COUCHES[couche]) * part
            return etat.capital["Toi"] + primes[-1] - recus[-1] - prime + recu

        meilleure = max(COUCHES, key=capital_avec)
        if capital_avec(meilleure) < 0:
            return f"{debut} : la dernière année, aucune couche ne t'aurait sauvé."
        if meilleure == "aucune":
            return f"{debut} : la dernière année, tu aurais survécu sans elle."
        return f"{debut} : la dernière année, la {meilleure} couche t'aurait sauvé."

    if not any(primes):
        return f"{debut} : tu as gardé tout le risque, et cette fois c'est passé."
    # Mes clients dépendent des prix, pas de ma réassurance : on peut refaire les comptes sans elle.
    ecart = 0
    for numero, bilan in enumerate(etat.historique, start=1):
        ecart += primes[numero - 1] - recus[numero - 1]
        if bilan["capital"]["Toi"] + ecart < 0:
            return f"{debut} : sans elle, tu aurais fait faillite l'année {numero}."
    sens = "plus" if ecart > 0 else "moins"
    return f"{debut} : sans elle, tu aurais survécu aussi, avec {montant(abs(ecart))} de {sens}."


def phrase_prix(etat):
    """Compare mon prix moyen à ce que coûte un client une année moyenne, réassurance comprise."""
    reference = pertes_de_reference()
    clients = recettes = cout = 0
    for bilan in etat.historique:
        nombre = bilan["clients"]["Toi"]
        clients += nombre
        recettes += bilan["prix"]["Toi"] * nombre
        garde = reference - cat.perte_couche(reference, *COUCHES[bilan["couche"]])
        cout += nombre * (garde.mean() / cat.NB_MAISONS + FRAIS_PAR_CLIENT)
        cout += FRAIS_FIXES + bilan["prime_reassurance"]["Toi"]
    chiffres = f"en moyenne {recettes / clients:.0f} €, pour un coût normal de {cout / clients:.0f} €"
    if recettes < cout:
        return f"Ton prix était trop bas ({chiffres}) : tu perdais de l'argent sur chaque client."
    if etat.capital["Toi"] < 0:
        return f"Ton prix couvrait tes coûts ({chiffres}), mais pas une catastrophe pareille."
    return f"Ton prix couvrait tes coûts ({chiffres}) : cette marge a rempli tes réserves."
