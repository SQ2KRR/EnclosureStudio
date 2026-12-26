"""Zwoje gwintu wewnętrznego: helisa, przycięcie i nacięcie w pełnym materiale.

Kolejność i zabezpieczenia przeniesiono z Thread Studio (`threadstudio_otwor`):
jądro geometrii potrafi zwrócić bryłę bez zwojów i bez błędu, więc każdy wynik
sprawdzamy objętością, a przy niepowodzeniu obracamy początek helisy.
"""

import math

import Part

from ..rdzen import dlawik
from .prymitywy import BLAD_JADRA, BladBryly, W, polozenie

NAJMNIEJSZY_UBYTEK = 0.7     # fazy zabierają część zwojów, ale mniejszy ubytek oznacza ich brak


def narzedzie(r_rdzen, r_szczyt, skok, dlugosc):
    """Bryła śrubowa od z = 0 do z = `dlugosc` w osi Z."""
    zarys, promien = dlawik.zarys_gwintu(skok, r_rdzen, r_szczyt)
    sciezka = Part.makeHelix(skok, dlugosc + 2 * skok, promien)
    sciezka.translate(W(0, 0, -skok))
    punkty = [W(r, 0, t - skok) for r, t in zarys]
    zwoje = Part.Wire(sciezka.Edges).makePipeShell([Part.makePolygon(punkty + punkty[:1])], True, True)
    # Bez przycięcia do zakresu jądro gubi część ubytku przy wychodzeniu z materiału.
    zwoje = zwoje.common(Part.makeCylinder(r_szczyt + skok, dlugosc))
    if zwoje.isNull() or not zwoje.isValid() or len(zwoje.Solids) != 1:
        raise BladBryly("nie udało się utworzyć zwojów gwintu")
    return zwoje


def ubytek(r_rdzen, r_szczyt, skok, dlugosc):
    """Objętość zwojów poza rdzeniem z twierdzenia Pappusa."""
    zarys, _ = dlawik.zarys_gwintu(skok, r_rdzen, r_szczyt)
    (_, a), (_, b) = zarys[3], zarys[2]
    r0, h = zarys[0][0], r_szczyt - zarys[0][0]
    pole = h * (a + b)
    srodek = r0 + h * (a + 2 * b) / (3 * (a + b))
    return pole * 2 * math.pi * srodek * dlugosc / skok


def natnij(bryla, k):
    """Nacina zwoje kształtu `k` w bryle, w której nie ma jeszcze otworu rdzenia."""
    _, _, r_rdzen, r_szczyt, skok = k.dane
    od, do = min(k.z0, k.z1), max(k.z0, k.z1)
    wzor = narzedzie(r_rdzen, r_szczyt, skok, do - od)
    rdzen = Part.makeCylinder(r_rdzen, do - od + 2, W(0, 0, -1))
    ustaw = polozenie(k.uklad)
    ustaw.Base = ustaw.multVec(W(k.dane[0], k.dane[1], od))
    rdzen.Placement = ustaw
    grubosc = bryla.common(rdzen).Volume / (math.pi * r_rdzen ** 2)
    potrzeba = NAJMNIEJSZY_UBYTEK * ubytek(r_rdzen, r_szczyt, skok, grubosc)
    for kat in (0, 45, 90, 217):
        zwoje = wzor.copy()
        zwoje.rotate(W(), W(0, 0, 1), kat)
        zwoje.Placement = ustaw.multiply(zwoje.Placement)
        try:
            wynik = bryla.cut(zwoje)
        except BLAD_JADRA:
            continue
        if wynik.isValid() and len(wynik.Solids) == 1 and bryla.cut(rdzen).Volume - wynik.cut(rdzen).Volume >= potrzeba:
            return wynik
    raise BladBryly(f"{k.opis}: nie udało się naciąć zwojów")
