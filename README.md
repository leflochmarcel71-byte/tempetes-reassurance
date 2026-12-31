# Tempêtes et réassurance

[English version below](#storms-and-reinsurance)

Un mini-modèle de catastrophe en Python. Il simule des milliers d'années de tempêtes
sur une côte inventée, calcule les pertes sur 800 maisons, puis estime le prix d'une
couche de réassurance.

**Essayer en ligne : https://tempetes-reassurance.vercel.app** (le premier chargement peut prendre une minute)

![Capture de l'application](images/capture.png)

## Ce qu'on peut faire

- Régler les tempêtes par an, le nombre d'années simulées, la priorité, la portée et
  le chargement pour risque.
- Lire la courbe « une année sur N », la prime et le pourcentage d'années où la couche
  est touchée.
- Relancer avec un autre tirage, pour voir bouger l'estimation « une année sur 200 ».
- Jouer à « L'assureur, c'est toi » : diriger une compagnie pendant trente ans, fixer son
  prix, choisir sa réassurance et tenir face à trois concurrents.
- Lire une page qui explique le modèle et liste ses simplifications.

## Le lancer

Il faut Python. Dans le dossier du projet, sous Windows :

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

Sous macOS ou Linux, remplacer `.venv\Scripts\python` par `.venv/bin/python`.

Lancer les tests : `.venv\Scripts\python -m pytest -v`

## Les fichiers

- `catastrophes.py` : les calculs (se lance aussi seul, dans le terminal)
- `jeu.py` : les règles du jeu, sans affichage
- `app.py` : l'interface Streamlit
- `page_jeu.py` : la page « Jouer »
- `affichage.py` : les couleurs et le format des nombres
- `index.html`, `vercel.json` : la version en ligne ; [stlite](https://github.com/whitphx/stlite) fait
  tourner la même appli dans le navigateur, sans serveur Python
- `test_catastrophes.py`, `test_app.py`, `test_jeu.py`, `test_page_jeu.py` : les tests

## L'équilibrage du jeu

`python test_jeu.py` joue 500 parties avec quatre stratégies, toujours face aux mêmes tempêtes.
« Gagner » veut dire finir avec le plus gros capital.

| Stratégie | Victoires | Faillites | Faillites de l'Imprudent |
|---|---|---|---|
| Toujours le moins cher | 18 % | 72 % | 69 % |
| Toujours le plus cher | 36 % | 11 % | 76 % |
| Prudent réassuré | 41 % | 11 % | 75 % |
| Moyen sans réassurance | 30 % | 46 % | 74 % |

Le jeu utilise 2 tempêtes par an en moyenne, au lieu de 0,8 dans la simulation. Ses
compagnies et ses prix sont inventés eux aussi.

## Limites

**Aucune donnée réelle.** Toutes les valeurs sont inventées, et réglées pour obtenir
environ 0,6 M€ une année sur 10 et 7 M€ une année sur 100. Ce projet sert à apprendre,
pas à fixer un vrai prix.

Projet réalisé avec l'aide de l'IA.

---

# Storms and reinsurance

A small catastrophe model in Python. It simulates thousands of years of storms on a
made-up coast, computes the losses on 800 houses, then estimates the price of a
reinsurance layer. The app itself is in French.

**Try it online: https://tempetes-reassurance.vercel.app** (the first load can take a minute)

## What you can do

- Set the storms per year, the number of simulated years, the attachment point
  (*priorité*), the limit (*portée*) and the risk loading (*chargement*).
- Read the "one year in N" loss curve, the premium and the share of years in which the
  layer is hit.
- Run it again with another random draw, to see the "one year in 200" estimate move.
- Play "L'assureur, c'est toi" (*You are the insurer*): run a company for thirty years, set
  your price, choose your reinsurance and hold out against three competitors.
- Read a page that explains the model and lists its simplifications.

## Run it

You need Python. In the project folder, on Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

On macOS or Linux, replace `.venv\Scripts\python` with `.venv/bin/python`.

Run the tests: `.venv\Scripts\python -m pytest -v`

## Files

- `catastrophes.py`: the calculations (also runs on its own in the terminal)
- `jeu.py`: the rules of the game, with no display code
- `app.py`: the Streamlit interface
- `page_jeu.py`: the game page
- `affichage.py`: colours and number format
- `index.html`, `vercel.json`: the online version; [stlite](https://github.com/whitphx/stlite) runs the
  same app in the browser, with no Python server
- `test_catastrophes.py`, `test_app.py`, `test_jeu.py`, `test_page_jeu.py`: the tests

`python test_jeu.py` plays 500 games with four strategies and prints the balance table. The
companies and prices in the game are made up too.

## Limits

**No real data.** Every value is made up, and tuned to give about €0.6m one year in 10
and €7m one year in 100. This project is for learning, not for setting a real price.

This project was made with the help of AI.
