"""Joue des parties dans la page « Jouer », sans navigateur."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

import jeu


def commencer(numero=7):
    page = AppTest.from_file("page_jeu.py", default_timeout=60).run()
    page.number_input[0].set_value(numero)
    return cliquer(page, "Commencer")


def cliquer(page, debut_du_texte):
    bouton = next(b for b in page.button if b.label.startswith(debut_du_texte))
    bouton.click().run()
    assert not page.exception
    return page


def tout_le_texte(page):
    return " ".join(e.value for e in (*page.title, *page.header, *page.subheader,
                                      *page.markdown, *page.caption))


def test_la_page_s_ouvre_depuis_l_appli():
    appli = AppTest.from_file("app.py", default_timeout=60).run()
    appli.switch_page("page_jeu.py").run()
    assert not appli.exception
    assert "L'assureur, c'est toi" in appli.title[0].value


def test_la_page_dit_que_tout_est_invente():
    page = AppTest.from_file("page_jeu.py", default_timeout=60).run()
    assert "inventé" in tout_le_texte(page)
    assert "inventé" in tout_le_texte(commencer())


def test_mes_decisions_arrivent_dans_les_regles():
    page = commencer(7)
    page.slider[0].set_value(1900)
    page.radio[0].set_value("grande")
    cliquer(page, "Jouer")
    attendu = jeu.jouer_une_annee(jeu.nouvelle_partie(7), 1900, "grande")
    assert page.session_state.partie == attendu
    assert "Année 2 sur 30" in tout_le_texte(page)
    assert page.slider[0].value == 1900 and page.radio[0].value == "grande"


def test_une_partie_entiere_finit_par_trois_phrases():
    page = commencer(1)
    page.slider[0].set_value(3000)
    for _ in range(30):
        cliquer(page, "Jouer")
    partie = page.session_state.partie
    assert jeu.terminee(partie) and partie.capital["Toi"] > 0
    assert all(phrase in tout_le_texte(page) for phrase in jeu.explication(partie))

    cliquer(page, "Rejouer la même")
    assert page.session_state.partie == jeu.nouvelle_partie(1)


def test_ma_faillite_affiche_la_fin():
    page = commencer(4)
    page.slider[0].set_value(jeu.PRIX_MIN)
    while not jeu.terminee(page.session_state.partie):
        cliquer(page, "Jouer")
    assert "Faillite" in tout_le_texte(page)
    cliquer(page, "Nouvelle partie")
    assert page.number_input


def test_la_version_en_ligne_charge_tous_les_fichiers():
    page_web = Path("index.html").read_text(encoding="utf-8")
    fichiers = [f.name for f in Path().glob("*.py") if not f.name.startswith("test_")]
    assert all(f'"{nom}"' in page_web for nom in fichiers)
