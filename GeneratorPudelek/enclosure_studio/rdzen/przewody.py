"""Przewody między płytkami: trasa łamana z łukami, długość i kontrola gięcia."""

import math

from .przestrzen import Bryla, Uklad, iloczyn, suma, wektorowy, zderzenie
from enclosure_studio.jezyk import T


KONCOWKA = 3.0


def nowy(projekt, od, do, srednica=3.0, nazwa=T("wiązka")):
    """`od` i `do` to pary [element, przyłącze]."""
    numer = projekt["nastepny_numer"]
    projekt["nastepny_numer"] = numer + 1
    p = {"id": f"p{numer}", "nazwa": nazwa, "od": list(od), "do": list(do), "punkty": [], "srednica": srednica,
         "promien": max(3.0 * srednica, 5.0), "zapas": 15.0, "auto": True}
    projekt["przewody"].append(p)
    return p


def trasa(przewod, umieszczone):
    """Punkty łamanej razem z końcami; None, gdy element lub przyłącze zniknęło."""
    konce = []
    for ident, przylacze in (przewod["od"], przewod["do"]):
        u = umieszczone.get(ident)
        if u is None or przylacze not in u.przylacza:
            return None
        konce.append(u.przylacza[przylacze][1])
    return [konce[0]] + [tuple(p) for p in przewod["punkty"]] + [konce[1]]


def _kat(a, b, c):
    u, v = suma(b, a, -1), suma(c, b, -1)
    m = math.dist(a, b) * math.dist(b, c)
    return 0.0 if m < 1e-9 else math.acos(max(-1.0, min(1.0, iloczyn(u, v) / m)))


def ocen(przewod, punkty):
    """Długość z łukami i zapasem oraz uwagi o zbyt ciasnych zagięciach."""
    r, uwagi = przewod["promien"], []
    odcinki = [math.dist(a, b) for a, b in zip(punkty, punkty[1:])]
    dlugosc, styczne = sum(odcinki), [0.0] * len(punkty)
    for i in range(1, len(punkty) - 1):
        kat = _kat(punkty[i - 1], punkty[i], punkty[i + 1])
        styczne[i] = r * math.tan(min(kat, 3.0) / 2)
        dlugosc -= 2 * styczne[i] - r * kat
    for i, odcinek in enumerate(odcinki):
        if i in (0, len(odcinki) - 1) and odcinek < KONCOWKA:
            continue      # przy samym lucie przewód zgina się tak, jak go przylutowano
        if styczne[i] + styczne[i + 1] > odcinek + 0.01:
            uwagi.append(("ostrzezenie", T("{0}: na odcinku {1} nie mieści się łuk o promieniu {2:g} mm").format(przewod['nazwa'], i + 1, r)))
    return dlugosc + przewod["zapas"], uwagi


def bryly_trasy(przewod, punkty):
    """Każdy odcinek jako prostopadłościan obrócony wzdłuż przewodu."""
    wynik, r = [], przewod["srednica"] / 2
    for a, b in zip(punkty, punkty[1:]):
        dl = math.dist(a, b)
        if dl < 0.1:
            continue
        z = tuple((b[i] - a[i]) / dl for i in range(3))
        pomoc = (0, 0, 1) if abs(z[2]) < 0.9 else (1, 0, 0)
        x = wektorowy(pomoc, z)
        m = math.sqrt(iloczyn(x, x))
        x = tuple(v / m for v in x)
        y = wektorowy(z, x)
        u = Uklad(tuple((x[i], y[i], z[i]) for i in range(3)), a)
        wynik.append(Bryla(przewod["nazwa"], "przewody", (-r, -r, 0), (r, r, dl), u, "walec", 2, "#C23B3B", przewod["id"]))
    return wynik


def kolizje(przewod, punkty, bryly):
    """Elementy sztywne przecinane przez trasę; własne końce są z natury przy przewodzie."""
    wlasne = {przewod["od"][0], przewod["do"][0]}
    trafione = []
    for odcinek in bryly_trasy(przewod, punkty):
        for b in bryly:
            if b.wlasciciel in wlasne or b.nazwa in trafione:
                continue
            if zderzenie(odcinek, b):
                trafione.append(b.nazwa)
    return trafione


