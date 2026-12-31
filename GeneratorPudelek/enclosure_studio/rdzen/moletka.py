"""Moletowany wałek: romby o czterech ścianach, które drukują się bez podpór i nie ślizgają się w dłoni.

Powierzchnia powstaje z siatki węzłów. Na przemian leżą na niej szczyty rombów
i skrzyżowania rowków, więc każdy romb to cztery płaskie trójkąty.
"""

import math

from .ksztalty import DODAJ, Ksztalt

PODZIALKA, GLEBOKOSC = 6.0, 1.0
GLADKI_PAS = 0.5


def walek(czesc, r, z0, z1, uklad, opis="", wlasciciel="", plaski=0.0, podzialka=PODZIALKA, glebokosc=GLEBOKOSC):
    """Wałek o osi z. `plaski` to odległość od osi do płaskiego spodu po stronie −x, na którym leży w druku; 0 oznacza pełny okrąg."""
    dookola = max(int(round(2 * math.pi * r / podzialka)), 6)
    wzdluz = max(int(round((z1 - z0) / podzialka)), 1)
    return Ksztalt(czesc, DODAJ, "moletka", (r, dookola, wzdluz, glebokosc, plaski), z0, z1, uklad, opis, wlasciciel)


def wezly(r, dookola, wzdluz, glebokosc, plaski, z0, z1):
    """[[(x, y, z)]] węzłów: pierwszy indeks biegnie wzdłuż osi, drugi dookoła. Parzysta suma indeksów to skrzyżowanie rowków."""
    wynik = []
    for i in range(2 * wzdluz + 1):
        z = z0 + (z1 - z0) * i / (2 * wzdluz)
        rzad = []
        for j in range(2 * dookola):
            a = math.pi * j / dookola
            # Przy stole ściany rombów pochyliłyby się poniżej 45°, więc obok płaskiego spodu wałek jest gładki.
            gladko = plaski and -math.cos(a) > GLADKI_PAS
            promien = r - (0.0 if (i + j) % 2 or gladko else glebokosc)
            x, y = promien * math.cos(a), promien * math.sin(a)
            rzad.append((max(x, -plaski) if plaski else x, y, z))
        wynik.append(rzad)
    return wynik


def trojkaty(dookola, wzdluz):
    """Trójki indeksów (i, j) wszystkich trójkątów boku, każdy zwrócony na zewnątrz."""
    n, m = 2 * dookola, 2 * wzdluz
    for i in range(m + 1):
        for j in range(n):
            if (i + j) % 2 == 0:
                continue
            lewy, prawy = (i, (j - 1) % n), (i, (j + 1) % n)
            if i > 0:
                yield (i, j), lewy, (i - 1, j)
                yield (i, j), (i - 1, j), prawy
            if i < m:
                yield (i, j), prawy, (i + 1, j)
                yield (i, j), (i + 1, j), lewy
