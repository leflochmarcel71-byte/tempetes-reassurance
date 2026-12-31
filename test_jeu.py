"""Vérifie les règles du jeu. Pour voir le tableau d'équilibrage : python test_jeu.py"""

from collections import Counter

import numpy as np
import pytest

import catastrophes as cat
import jeu


def partie_avec(*pertes, capital=None):
    """Une partie dont on choisit les pertes (en euros), sans hasard."""
    etat = jeu.nouvelle_partie(1)
    etat = etat._replace(tempetes=tuple(pertes) + (0,) * (jeu.NB_ANNEES - len(pertes)))
    if capital:
        etat = etat._replace(capital=etat.capital | capital)
    return etat


# --- Le départ et le tirage ---
def test_depart_a_egalite():
    etat = jeu.nouvelle_partie(1)
    assert len(etat.tempetes) == jeu.NB_ANNEES == 30
    assert len(set(etat.capital.values())) == len(set(etat.clients.values())) == 1
    assert sum(etat.clients.values()) == cat.NB_MAISONS


def test_le_numero_fixe_la_partie():
    def rejouer(numero):
        etat = jeu.nouvelle_partie(numero)
        while not jeu.terminee(etat):
            etat = jeu.jouer_une_annee(etat, 1500, "petite")
        return etat

    assert rejouer(7) == rejouer(7)
    assert rejouer(7).tempetes != rejouer(8).tempetes


def test_jouer_ne_modifie_pas_l_etat_recu():
    etat = partie_avec(4_000_000)
    capital, clients = dict(etat.capital), dict(etat.clients)
    suivant = jeu.jouer_une_annee(etat, 1500, "petite")
    assert (etat.capital, etat.clients, etat.historique) == (capital, clients, ())
    assert jeu.annee(suivant) == jeu.annee(etat) + 1


# --- Les tempêtes et l'argent ---
def test_les_memes_tempetes_selon_la_part_de_marche():
    etat = partie_avec(4_000_000)
    etat = etat._replace(clients={"Toi": 400, "Prudent": 200, "Moyen": 100, "Imprudent": 100})
    bilan = jeu.jouer_une_annee(etat, 1500, "aucune").historique[-1]
    brut = {nom: bilan["reassureur"][nom] + bilan["garde"][nom] for nom in jeu.NOMS}
    assert brut == pytest.approx(
        {"Toi": 2_000_000, "Prudent": 1_000_000, "Moyen": 500_000, "Imprudent": 500_000}
    )


def test_le_capital_suit_les_comptes():
    etat = partie_avec(6_000_000)
    apres = jeu.jouer_une_annee(etat, 1500, "grande")
    bilan = apres.historique[-1]
    attendu = (
        etat.capital["Toi"]
        + 200 * (1500 - jeu.FRAIS_PAR_CLIENT - jeu.cout_reassurance(etat, "grande"))
        - jeu.FRAIS_FIXES
        - bilan["garde"]["Toi"]
    )
    assert apres.capital["Toi"] == pytest.approx(attendu)


def test_la_grande_couche_paie_plus_que_la_petite():
    etat = partie_avec(20_000_000)
    paye = [
        jeu.jouer_une_annee(etat, 1500, couche).historique[-1]["reassureur"]["Toi"]
        for couche in ("aucune", "petite", "grande")
    ]
    assert paye[0] == 0 < paye[1] < paye[2]


# --- La réassurance ---
@pytest.mark.parametrize("couche", ["petite", "grande"])
def test_la_reassurance_coute_plus_que_sa_perte_moyenne(couche):
    priorite, portee = jeu.COUCHES[couche]
    moyenne = cat.perte_couche(jeu.pertes_de_reference(), priorite, portee).mean()
    assert jeu.cout_reassurance(jeu.nouvelle_partie(1), couche) > moyenne / cat.NB_MAISONS


def test_son_prix_monte_apres_une_catastrophe_puis_redescend():
    etat = partie_avec(15_000_000, capital={"Toi": 10**8})
    prix = [jeu.cout_reassurance(etat, "petite")]
    for _ in range(3):
        etat = jeu.jouer_une_annee(etat, 1500, "aucune")
        prix.append(jeu.cout_reassurance(etat, "petite"))
    assert prix[0] < prix[3] < prix[2] < prix[1]


# --- Les clients ---
def test_les_clients_vont_vers_les_moins_chers_mais_pas_tous():
    etat = partie_avec()
    cher = jeu.jouer_une_annee(etat, jeu.PRIX_MAX, "aucune")
    pas_cher = jeu.jouer_une_annee(etat, jeu.PRIX_MIN, "aucune")
    assert 100 < cher.clients["Toi"] < 200 < pas_cher.clients["Toi"] < 400
    assert sum(cher.clients.values()) == pytest.approx(cat.NB_MAISONS)


def test_une_forte_hausse_fait_fuir_plus_de_clients():
    # Mêmes clients et mêmes prix cette année : seul mon prix de l'an dernier change.
    clients = dict.fromkeys(jeu.NOMS, 200)
    prix = dict.fromkeys(jeu.NOMS, 1500) | {"Toi": 2400}
    stable = jeu.deplacer_clients(clients, prix, prix, jeu.NOMS)
    hausse = jeu.deplacer_clients(clients, prix, prix | {"Toi": 1500}, jeu.NOMS)
    assert 0 < hausse["Toi"] < stable["Toi"] < 200


# --- Les faillites ---
def test_les_clients_d_une_faillite_vont_chez_les_survivants():
    etat = partie_avec(1_000_000)
    sans_faillite = jeu.jouer_une_annee(etat, 1500, "aucune")
    etat = partie_avec(1_000_000, capital={"Imprudent": 1000})
    apres = jeu.jouer_une_annee(etat, 1500, "aucune")
    assert apres.historique[-1]["faillites"] == ["Imprudent"]
    assert apres.clients["Imprudent"] == 0
    assert sum(apres.clients.values()) == pytest.approx(cat.NB_MAISONS)
    for nom in ("Toi", "Prudent", "Moyen"):
        assert apres.clients[nom] > sans_faillite.clients[nom]
    assert "Imprudent" not in jeu.prix_concurrents(apres)

    encore = jeu.jouer_une_annee(apres, 1500, "aucune")
    assert encore.capital["Imprudent"] == apres.capital["Imprudent"]
    assert encore.clients["Imprudent"] == 0


def test_ma_faillite_termine_la_partie():
    apres = jeu.jouer_une_annee(partie_avec(4_000_000, capital={"Toi": 1000}), 1500, "aucune")
    assert jeu.terminee(apres)
    assert jeu.classement(apres)[-1] == "Toi"
    with pytest.raises(ValueError):
        jeu.jouer_une_annee(apres, 1500, "aucune")


def test_tout_le_monde_en_faillite():
    apres = jeu.jouer_une_annee(partie_avec(10**9), 1500, "aucune")
    assert sum(apres.clients.values()) == 0
    assert jeu.terminee(apres)


@pytest.mark.parametrize(
    "prix, couche", [(jeu.PRIX_MIN - 1, "aucune"), (jeu.PRIX_MAX + 1, "aucune"),
                     (float("nan"), "aucune"), (1500, "énorme")]
)
def test_decision_impossible(prix, couche):
    with pytest.raises(ValueError):
        jeu.jouer_une_annee(jeu.nouvelle_partie(1), prix, couche)


# --- Les trois phrases de fin ---
def finir(etat, prix, couche):
    while not jeu.terminee(etat):
        etat = jeu.jouer_une_annee(etat, prix, couche)
    return etat


def test_les_phrases_disent_que_la_reassurance_m_a_sauve():
    fin = finir(partie_avec(0, 12_000_000), 1900, "grande")
    phrases = jeu.explication(fin)
    assert len(phrases) == 3
    assert "année 2" in phrases[0]
    assert "sans elle, tu aurais fait faillite l'année 2" in phrases[1]


def test_les_phrases_disent_ce_qui_m_a_coule():
    fin = finir(partie_avec(0, 6_000_000), 1500, "aucune")
    phrases = jeu.explication(fin)
    assert len(phrases) == 3
    assert "coulé" in phrases[0] and "année 2" in phrases[0]
    assert "la grande couche t'aurait sauvé" in phrases[1]


def test_les_phrases_ne_promettent_pas_un_sauvetage_impossible():
    fin = finir(partie_avec(100_000_000), 1500, "aucune")
    assert "aucune couche ne t'aurait sauvé" in jeu.explication(fin)[1]


def test_couler_sans_tempete_a_cause_de_ses_depenses():
    etat = partie_avec(capital={"Toi": 1000})
    phrases = jeu.explication(jeu.jouer_une_annee(etat, jeu.PRIX_MIN, "grande"))
    assert "tes dépenses" in phrases[0]
    assert "tu aurais survécu sans elle" in phrases[1]


def test_les_phrases_signalent_un_prix_trop_bas():
    assert "trop bas" in jeu.explication(finir(partie_avec(), jeu.PRIX_MIN, "aucune"))[2]
    assert "trop bas" not in jeu.explication(finir(partie_avec(), 2000, "aucune"))[2]


# --- L'équilibrage : 500 parties, les mêmes tempêtes pour chaque stratégie ---
NB_PARTIES = 500
STRATEGIES = {
    "Toujours le moins cher": lambda etat: (
        max(jeu.PRIX_MIN, min(jeu.prix_concurrents(etat).values(), default=jeu.PRIX_MIN) - 10),
        "aucune",
    ),
    "Toujours le plus cher": lambda etat: (jeu.PRIX_MAX, "aucune"),
    "Prudent réassuré": lambda etat: (jeu.prix_affiche(etat, "Prudent"), "grande"),
    "Moyen sans réassurance": lambda etat: (jeu.prix_affiche(etat, "Moyen"), "aucune"),
}
# Une astuce qui gagnait 2 parties sur 3 avant que les hausses fassent fuir les clients.
YOYO = {"Un an bas, un an au maximum": lambda etat: (
    jeu.PRIX_MAX if jeu.annee(etat) % 2 == 0 else 1300, "petite")}


def jouer_partie(numero, strategie):
    etat = jeu.nouvelle_partie(numero)
    while not jeu.terminee(etat):
        etat = jeu.jouer_une_annee(etat, *strategie(etat))
    return etat


def mesurer(strategies=STRATEGIES, nb_parties=NB_PARTIES):
    """Pour chaque stratégie : part de victoires, de faillites, capital médian…"""
    tableau = {}
    for nom, strategie in strategies.items():
        fins = [jouer_partie(numero, strategie) for numero in range(nb_parties)]
        premiers = Counter(jeu.classement(fin)[0] for fin in fins)
        tableau[nom] = {
            "victoires": premiers["Toi"] / nb_parties,
            "faillites": np.mean([fin.capital["Toi"] < 0 for fin in fins]),
            "capital médian": np.median([fin.capital["Toi"] for fin in fins]) / 1e6,
            "faillites imprudent": np.mean([fin.capital["Imprudent"] < 0 for fin in fins]),
            "premiers": {n: premiers[n] / nb_parties for n in jeu.CONCURRENTS},
        }
    return tableau


@pytest.fixture(scope="module")
def tableau():
    return mesurer()


def test_aucune_strategie_ne_gagne_presque_toujours(tableau):
    victoires = [ligne["victoires"] for ligne in tableau.values()]
    assert max(victoires) < 0.6
    assert min(victoires) > 0.1  # et aucune n'est perdue d'avance


def test_l_imprudent_fait_faillite_plus_d_une_fois_sur_deux(tableau):
    # Compté quand la partie s'arrête, donc parfois avant 30 ans si je fais faillite.
    assert all(ligne["faillites imprudent"] > 0.5 for ligne in tableau.values())


def test_jouer_au_yoyo_avec_le_prix_ne_paie_pas():
    assert mesurer(YOYO, 200)["Un an bas, un an au maximum"]["victoires"] < 0.5


def afficher(tableau):
    print(f"{'Ma stratégie':<27}{'Je gagne':>9}{'Faillite':>10}{'Capital':>10}"
          f"{'Imprudent':>12}   Premier sinon")
    print(f"{'':<27}{'':>9}{'':>10}{'médian':>10}{'en faillite':>12}")
    for nom, l in tableau.items():
        autres = ", ".join(f"{n} {p:.0%}" for n, p in l["premiers"].items())
        print(f"{nom:<27}{l['victoires']:>9.0%}{l['faillites']:>10.0%}"
              f"{l['capital médian']:>7.1f} M€{l['faillites imprudent']:>12.0%}   {autres}")


if __name__ == "__main__":
    afficher(mesurer())
