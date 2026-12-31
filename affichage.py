"""Couleurs et nombres, communs à toutes les pages."""

MILLION = 1_000_000
CREME, ENCRE, ORANGE, GRILLE = "#fbf6ec", "#3b2a1e", "#c8791e", "#e3d6c0"


def en_francais(nombre, decimales=1):
    return f"{nombre:.{decimales}f}".replace(".", ",")
