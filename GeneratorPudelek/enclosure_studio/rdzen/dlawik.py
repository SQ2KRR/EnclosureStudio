"""Wzmocniony, gwintowany otwór pod dławik kablowy.

Dławik wkręca się wprost w ściankę, bez nakrętki w środku. Sama ścianka
jest na to za cienka, więc gwint dostaje kołnierz od zewnątrz i tuleję od
wewnątrz. Zarys PG (80°, płaskie dno) pochodzi z Thread Studio.
Dławiki metryczne mają ten sam kształt otworu i gwint 60°.
"""

import math

from .ksztalty import DODAJ, OTWOR, gwint, pryzmat, walec
from enclosure_studio.jezyk import T

KAT_PG, KAT_METRYCZNY = 80.0, 60.0
ZAPAS_GWINTU = 1.0           # tuleja dłuższa od gwintu dławika, żeby kołnierz dławika na pewno docisnął uszczelkę
MIN_WYSUNIECIE = 3.0
SCIANKA_TULEI = 2.6
MIN_ZWOJOW = 4.0
FAZA = 0.5


def zarys_gwintu(skok, r_rdzen, r_szczyt, kat=KAT_PG, dno=None):
    """[(promień, przesunięcie wzdłuż osi)] trapezu nacinającego gwint wewnętrzny oraz promień helisy."""
    r1 = r_rdzen - 0.02 * skok            # zakład w pustą przestrzeń: samo zetknięcie jądro geometrii gubi
    bok = (r_szczyt - r1) * math.tan(math.radians(kat / 2))
    dno = min(dno or skok / 16, 0.8 * (0.49 * skok - bok))
    if r1 <= 0 or dno <= 0:
        raise ValueError(T("gwint jest za głęboki na swój skok"))
    return [(r1, -dno - bok), (r_szczyt, -dno), (r_szczyt, dno), (r1, dno + bok)], (r1 + r_szczyt) / 2


def zarys(q):
    """(kąt, dno) gwintu dławika; dławiki PG sprzed 1.0 nie mają w opisie kąta."""
    return q.get("gwint_kat", KAT_PG), None


def wysuniecie(p, pas):
    """Kołnierz licuje z kołnierzem pokrywy, żeby klucz do dławika miał wolne miejsce."""
    return 0.0 if p.get("plaski_przod") else max(pas - p["sciana"], MIN_WYSUNIECIE)


def lico(p, pas):
    """Odległość czoła kołnierza od wewnętrznego lica ścianki."""
    return p["sciana"] + wysuniecie(p, pas)


def promien_czola(q):
    """Promień okręgu wpisanego w ośmiokątne czoło: mieści kołnierz dławika i ściankę wokół gwintu."""
    return max(q["klucz"] / math.sqrt(3) + 0.6, q["gwint_sr"] / 2 + 3.4)


def dlugosc_od_srodka(p, pas, q):
    return max(q["gwint_dl"] + ZAPAS_GWINTU - lico(p, pas), 1.5)


def zasieg(p, pas, q):
    """Połowa miejsca, które kołnierz ze skosami zajmuje na ściance."""
    return promien_czola(q) + wysuniecie(p, pas)


def _osmiokat(r):
    promien = r / math.cos(math.pi / 8)
    return [(promien * math.cos(math.pi / 8 + k * math.pi / 4), promien * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


def ksztalty(p, pas, z, wew, u, czesc="korpus"):
    """Kształty i uwagi dla jednego dławika; `wew` to położenie wewnętrznego lica wzdłuż osi złącza.

    Na panelu radiostacji (`czesc` = pokrywa) woła się to z `p` i `pas` o grubości panelu: czoło jest wtedy równo z licem, bez kołnierza.
    """
    q, e = z.panel, z.element
    czolo, tyl = wew + lico(p, pas), wew - dlugosc_od_srodka(p, pas, q)
    wysun, wsun, zew = wysuniecie(p, pas), wew - tyl, wew + p["sciana"]
    rdzen, szczyt = q["gwint_rdzen"] / 2 + p["luz_gwintu"], q["gwint_sr"] / 2 + p["luz_gwintu"]
    kolnierz = [pryzmat(czesc, DODAJ, _osmiokat(promien_czola(q)), czolo, zew - 0.3, u, T("kołnierz dławika"), e, rozszerzenie=wysun + 0.3)] if wysun else []
    wynik = kolnierz + [
        walec(czesc, DODAJ, 0, 0, q["gwint_sr"] / 2 + SCIANKA_TULEI, tyl, wew + 0.3, u, T("tuleja dławika"), e, min(wsun, 4.0)),
        gwint(czesc, 0, 0, rdzen, szczyt, q["gwint_skok"], tyl - q["gwint_skok"], czolo + q["gwint_skok"], u, T("gwint {0}").format(z.nazwa), e, zarys(q)),
        walec(czesc, OTWOR, 0, 0, rdzen, tyl - 1, czolo + 1, u, T("rdzeń {0}").format(z.nazwa), e),
        walec(czesc, OTWOR, 0, 0, rdzen, czolo - (szczyt - rdzen) - FAZA, czolo + 0.01, u, T("faza {0}").format(z.nazwa), e, szczyt - rdzen + FAZA),
    ]
    if p["podkladki_dlawikow"]:
        nazwa = f"podkladka_{e}"
        wynik += [walec(nazwa, DODAJ, 0, 0, promien_czola(q) - 0.6, czolo, czolo + p["podkladka_gr"], u, T("podkładka dławika"), e),
                  walec(nazwa, OTWOR, 0, 0, q["gwint_sr"] / 2 + 0.1, czolo - 1, czolo + p["podkladka_gr"] + 1, u, T("otwór podkładki"), e)]
    return wynik, _uwagi(p, pas, z, czolo - tyl)


def _uwagi(p, pas, z, dlugosc):
    q, uwagi = z.panel, []
    zwoje = min(dlugosc, q["gwint_dl"]) / q["gwint_skok"]
    if zwoje < MIN_ZWOJOW:
        uwagi.append(("ostrzezenie", T("{0}: gwint ma tylko {1:.1f} zwoju").format(z.nazwa, zwoje)))
    trzyma = (q["gwint_dl"] - p["podkladka_gr"]) / q["gwint_skok"]
    if p["podkladki_dlawikow"] and trzyma < MIN_ZWOJOW:
        uwagi.append(("ostrzezenie", T("{0}: podkładka {1:.1f} mm zostawia w ściance {2:.1f} zwoju; daj cieńszą").format(z.nazwa, p['podkladka_gr'], trzyma)))
    dol = z.punkt[2] - zasieg(p, pas, q) + p["dno"]
    if dol < -0.05 and z.sciana != "pokrywa":
        uwagi.append(("blad", T("{0}: kołnierz wychodzi {1:.1f} mm poniżej dna; podnieś dławik").format(z.nazwa, -dol)))
    return uwagi


def zmiesci_sie(p, pas, z, brzeg):
    """O ile za wysoko sięga czoło kołnierza: nad stykiem z pokrywą nie ma już korpusu."""
    return max(z.punkt[2] + promien_czola(z.panel) - brzeg + 0.5, 0.0)
