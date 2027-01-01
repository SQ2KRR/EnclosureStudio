"""Opona gałki ze wzorem ze ścianki obudowy, jako gotowa siatka trójkątów.

Przekrój opony obraca się wokół osi, a wzór przesuwa punkty jej boku.
Wszystkie pierścienie punktów mają tyle samo kolumn, więc siatka zamyka się
w bryłę z samej budowy, bez sklejania i bez operacji na bryłach.
"""

import math

import numpy as np

from . import bieznik, faktury

SCHODZENIE = 0.6             # mm przy obu krawędziach, na których wzór dochodzi do pełnej wysokości
SZEW = 0.12                  # część obwodu, na której wzór przypadkowy przechodzi w swój początek
NAJRZADZIEJ = 0.5            # mm między punktami; rzadsza siatka gubi krawędzie wzoru


def zbuduj(o, trojkatow=None):
    """(punkty n×3, trójkąty m×3) z normalnymi na zewnątrz, w układzie gałki. `trojkatow` to górna granica dla podglądu na ekranie."""
    ustawienia = {"podzialka": o.skok, "glebokosc": o.gl, "ziarno": 7}
    krok = min(max(o.skok / faktury.WZORY[o.wzor].probki, 0.12), NAJRZADZIEJ)
    if trojkatow:
        krok = max(krok, math.sqrt(4 * math.pi * o.r * (o.gora - o.dol) / trojkatow))
    kolumny, rzedy = max(int(2 * math.pi * o.r / krok), 48), max(int((o.gora - o.dol) / krok), 8)
    katy, z = 2 * math.pi * np.arange(kolumny) / kolumny, np.linspace(o.dol, o.gora, rzedy + 1)
    wys = _wzor(o, katy, z - (o.dol + o.gora) / 2, ustawienia)
    przy_brzegu = faktury.glad(np.minimum(z - o.dol, o.gora - z) / SCHODZENIE)
    bok = o.r - o.gl + o.gl * wys * przy_brzegu[:, None]
    skos = o.r_galki - o.dno
    # Od środka ten sam zarys co rowek w gałce, zamknięty w pętlę: bok od dołu do góry, potem wnętrze od góry do dołu.
    srodek = [(o.r_galki, o.gora), (o.dno, o.gora - skos), (o.dno, o.dol + skos), (o.r_galki, o.dol)]
    promienie = np.vstack([bok] + [np.full(kolumny, r) for r, _ in srodek])
    wysokosci = np.concatenate([z, [h for _, h in srodek]])
    punkty = np.stack([promienie * np.cos(katy), promienie * np.sin(katy), np.repeat(wysokosci[:, None], kolumny, axis=1)], axis=-1).reshape(-1, 3)
    return punkty, _trojkaty(len(wysokosci), kolumny)


def _trojkaty(pierscienie, kolumny):
    i, j = np.meshgrid(np.arange(pierscienie), np.arange(kolumny), indexing="ij")
    a, b = i * kolumny + j, i * kolumny + (j + 1) % kolumny
    c, d = ((i + 1) % pierscienie) * kolumny + j, ((i + 1) % pierscienie) * kolumny + (j + 1) % kolumny
    return np.concatenate([np.stack([a, b, d], axis=-1).reshape(-1, 3), np.stack([a, d, c], axis=-1).reshape(-1, 3)])


def _wzor(o, katy, y, ustawienia):
    """Wzór na obwodzie musi się domknąć: regularny dostaje całkowitą liczbę powtórzeń, a przypadkowy łagodny szew."""
    obwod, okres = 2 * math.pi * o.r, _okres(o)
    if okres:
        obwod = max(round(obwod / okres), 6) * okres
    x, w_gore = np.meshgrid(obwod * katy / (2 * math.pi), y)
    wys = faktury.wysokosci(o.wzor, x, w_gore, ustawienia)
    if okres:
        return wys
    waga = faktury.glad((x / obwod - (1.0 - SZEW)) / SZEW)
    return (1.0 - waga) * wys + waga * faktury.wysokosci(o.wzor, x - obwod, w_gore, ustawienia)


def _okres(o):
    """Długość powtórzenia wzoru wzdłuż obwodu; 0 dla skóry i ziarna, które się nie powtarzają."""
    return {"plaster_miodu": 1, "kratka": 1, "splot_techniczny": 4}.get(o.wzor, 0) * o.skok


def z_ksztaltow(ksztalty, trojkatow=None):
    """{część: (punkty, trójkąty)} wszystkich opon ze wzorem ze ścianki, już we współrzędnych obudowy."""
    wynik = {}
    for k in ksztalty:
        if k.rodzaj == "opona_galki" and k.dane[0].wzor in bieznik.ZE_SCIANEK:
            punkty, trojkaty = zbuduj(k.dane[0], trojkatow)
            wynik[k.czesc] = punkty @ np.array(k.uklad.obrot, dtype=float).T + np.array(k.uklad.przesuniecie, dtype=float), trojkaty
    return wynik
