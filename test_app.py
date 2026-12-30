"""Ouvre l'appli sans navigateur et vérifie les réglages et le bouton."""

from streamlit.testing.v1 import AppTest


def ouvrir():
    appli = AppTest.from_file("app.py", default_timeout=60).run()
    assert not appli.exception
    return appli


def test_le_bouton_change_l_estimation_une_annee_sur_200():
    appli = ouvrir()
    avant = appli.metric[2].value
    appli.button[0].click().run()
    assert not appli.exception
    assert appli.metric[2].value != avant


def test_chaque_curseur_aux_extremes():
    for position in range(5):
        for borne in ("min", "max"):
            appli = ouvrir()
            curseur = appli.slider[position]
            curseur.set_value(getattr(curseur, borne)).run()
            assert not appli.exception, (curseur.label, borne)
