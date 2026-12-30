import numpy as np
import pytest

import catastrophes as cat

MILLION = 1_000_000


# --- La couche : priorité 2 M€, portée 5 M€, donc plafond à 7 M€ ---
@pytest.mark.parametrize(
    "perte, attendu",
    [
        (1, 0),  # sous la priorité : le réassureur ne paie rien
        (2, 0),  # pile à la priorité
        (4, 2),  # au milieu : il paie ce qui dépasse 2 M€
        (7, 5),  # pile au plafond
        (20, 5),  # au-dessus du plafond : il paie la portée, pas plus
    ],
)
def test_couche(perte, attendu):
    assert cat.perte_couche(perte * MILLION, 2 * MILLION, 5 * MILLION) == attendu * MILLION


# --- La fonction de dommage ---
def test_dommage_nul_sous_le_seuil():
    assert cat.dommage(0) == 0
    assert cat.dommage(cat.VENT_SANS_DEGATS) == 0


def test_dommage_total_au_dessus_du_maximum():
    assert cat.dommage(cat.VENT_DESTRUCTION) == 1
    assert cat.dommage(400) == 1


def test_dommage_a_mi_chemin():
    milieu = (cat.VENT_SANS_DEGATS + cat.VENT_DESTRUCTION) / 2
    assert cat.dommage(milieu) == pytest.approx(0.5**3)


def test_dommage_augmente_avec_le_vent():
    vents = np.linspace(cat.VENT_SANS_DEGATS, cat.VENT_DESTRUCTION, 50)
    assert np.all(np.diff(cat.dommage(vents)) > 0)


# --- La simulation ---
@pytest.fixture(scope="module")
def pertes():
    return cat.simuler_pertes_annuelles(20_000)


def test_perte_augmente_avec_la_periode_de_retour(pertes):
    resultats = [cat.perte_une_annee_sur(pertes, n) for n in (5, 10, 50, 100, 200)]
    assert np.all(np.diff(resultats) > 0)


def test_ordres_de_grandeur(pertes):
    assert cat.perte_une_annee_sur(pertes, 10) == pytest.approx(0.6 * MILLION, rel=0.3)
    assert cat.perte_une_annee_sur(pertes, 100) == pytest.approx(7 * MILLION, rel=0.3)


def test_la_graine_fixe_le_tirage():
    a = cat.simuler_pertes_annuelles(500, graine=1)
    assert np.array_equal(a, cat.simuler_pertes_annuelles(500, graine=1))
    assert not np.array_equal(a, cat.simuler_pertes_annuelles(500, graine=2))


def test_sans_tempete_aucune_perte():
    assert cat.simuler_pertes_annuelles(100, tempetes_par_an=0).sum() == 0


# --- La prime, sur un exemple calculable à la main ---
def test_prime_et_frequence():
    # Une année sur deux, la couche paie 2 M€ : moyenne 1, écart-type 1.
    pertes = np.array([0, 4]) * MILLION
    prime = cat.prime_couche(pertes, 2 * MILLION, 5 * MILLION, chargement=0.2)
    assert prime == pytest.approx(1.2 * MILLION)
    assert cat.frequence_touchee(pertes, 2 * MILLION) == 0.5
