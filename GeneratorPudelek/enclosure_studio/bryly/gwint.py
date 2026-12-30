"""Zwoje gwintu wewnętrznego: helisa, przycięcie i nacięcie w pełnym materiale.

Kolejność i zabezpieczenia przeniesiono z Thread Studio (`threadstudio_otwor`):
jądro geometrii potrafi zwrócić bryłę bez zwojów i bez błędu, więc każdy wynik
sprawdzamy objętością, a przy niepowodzeniu obracamy początek helisy.
"""

import math

import Part

from ..rdzen import dlawik
from .prymitywy import BLAD_JADRA, BladBryly, W, polozenie
from enclosure_studio.jezyk import T

NAJMNIEJSZY_UBYTEK = 0.7     # fazy zabierają część zwojów, ale mniejszy ubytek oznacza ich brak


def narzedzie(r_rdzen, r_szczyt, skok, dlugosc, *kat_i_dno):
    """Bryła śrubowa od z = 0 do z = `dlugosc` w osi Z."""
    zarys, promien = dlawik.zarys_gwintu(skok, r_rdzen, r_szczyt, *kat_i_dno)
    sciezka = Part.makeHelix(skok, dlugosc + 2 * skok, promien)
    sciezka.translate(W(0, 0, -skok))
    punkty = [W(r, 0, t - skok) for r, t in zarys]
    zwoje = Part.Wire(sciezka.Edges).makePipeShell([Part.makePolygon(punkty + punkty[:1])], True, True)
    # Bez przycięcia do zakresu jądro gubi część ubytku przy wychodzeniu z materiału.
    zwoje = zwoje.common(Part.makeCylinder(r_szczyt + skok, dlugosc))
    if zwoje.isNull() or not zwoje.isValid() or len(zwoje.Solids) != 1:
        raise BladBryly(T("nie udało się utworzyć zwojów gwintu"))
    return zwoje


def ubytek(r_rdzen, r_szczyt, skok, dlugosc, *kat_i_dno):
    """Objętość zwojów poza rdzeniem z twierdzenia Pappusa."""
    zarys, _ = dlawik.zarys_gwintu(skok, r_rdzen, r_szczyt, *kat_i_dno)
    (_, a), (_, b) = zarys[3], zarys[2]
    r0, h = zarys[0][0], r_szczyt - zarys[0][0]
    pole = h * (a + b)
    srodek = r0 + h * (a + 2 * b) / (3 * (a + b))
    return pole * 2 * math.pi * srodek * dlugosc / skok


def natnij(bryla, k):
    """Nacina zwoje kształtu `k` w bryle, w której nie ma jeszcze otworu rdzenia."""
    _, _, r_rdzen, r_szczyt, skok, zarys = (*k.dane, None)[:6]
    zarys = zarys or ()
    od, do = min(k.z0, k.z1), max(k.z0, k.z1)
    wzor = narzedzie(r_rdzen, r_szczyt, skok, do - od, *zarys)
    rdzen = Part.makeCylinder(r_rdzen, do - od + 2, W(0, 0, -1))
    ustaw = polozenie(k.uklad)
    ustaw.Base = ustaw.multVec(W(k.dane[0], k.dane[1], od))
    rdzen.Placement = ustaw
    grubosc = bryla.common(rdzen).Volume / (math.pi * r_rdzen ** 2)
    potrzeba = NAJMNIEJSZY_UBYTEK * ubytek(r_rdzen, r_szczyt, skok, grubosc, *zarys)
    for kat in (0, 45, 90, 217):
        zwoje = wzor.copy()
        zwoje.rotate(W(), W(0, 0, 1), kat)
        zwoje.translate(W(0, 0, skok * kat / 360))      # obrócony początek, ale ten sam przebieg zwojów: faza gwintu anteny jest częścią standardu
        zwoje.Placement = ustaw.multiply(zwoje.Placement)
        try:
            wynik = bryla.cut(zwoje)
        except BLAD_JADRA:
            continue
        if wynik.isValid() and len(wynik.Solids) == 1 and bryla.cut(rdzen).Volume - wynik.cut(rdzen).Volume >= potrzeba:
            return wynik
    raise BladBryly(T("{0}: nie udało się naciąć zwojów").format(k.opis))


# ------------------------------------------------------------------ gwint na wałku

def narzedzie_zewnetrzne(r_dno, r_szczyt, skok, dlugosc, zaklad):
    """Bryła śrubowa bruzdy ISO wchodząca w wałek z zewnątrz, od z = 0 do z = `dlugosc`."""
    na_zewnatrz = zaklad * skok     # zakład w pustą przestrzeń, jak przy gwincie wewnętrznym
    dno = skok / 12
    bok = (r_szczyt + na_zewnatrz - r_dno) * math.tan(math.radians(30))
    polowa = min(dno + bok, 0.495 * skok)
    zarys = [(r_dno, -dno), (r_szczyt + na_zewnatrz, -polowa), (r_szczyt + na_zewnatrz, polowa), (r_dno, dno)]
    sciezka = Part.makeHelix(skok, dlugosc + 2 * skok, (r_dno + r_szczyt) / 2)
    sciezka.translate(W(0, 0, -skok))
    punkty = [W(r, 0, t - skok) for r, t in zarys]
    zwoje = Part.Wire(sciezka.Edges).makePipeShell([Part.makePolygon(punkty + punkty[:1])], True, True)
    zwoje = zwoje.common(Part.makeCylinder(r_szczyt + 2 * skok, dlugosc))
    if zwoje.isNull() or not zwoje.isValid() or len(zwoje.Solids) != 1:
        raise BladBryly(T("nie udało się utworzyć bruzd gwintu na wałku"))
    return zwoje


def ubytek_walka(r_dno, r_szczyt, skok, dlugosc):
    """Objętość bruzd w wałku z twierdzenia Pappusa."""
    h, dno = r_szczyt - r_dno, skok / 12
    gora = dno + h * math.tan(math.radians(30))
    pole = h * (dno + gora)
    srodek = r_dno + h * (dno + 2 * gora) / (3 * (dno + gora))
    return pole * 2 * math.pi * srodek * dlugosc / skok


def natnij_na_walku(bryla, k, faza):
    """Nacina gwint zewnętrzny na pełnym wałku; ubytek objętości potwierdza, że zwoje naprawdę powstały.

    Pierścień `faza` ścina krawędź czoła w tym samym cięciu: wycinany po zwojach
    gubi całą bryłę przy wielu średnicach od 95 mm wzwyż, a wycięty przed nimi nie daje ich naciąć.
    """
    _, _, r_dno, r_szczyt, skok = k.dane
    od, do = min(k.z0, k.z1), max(k.z0, k.z1)
    ustaw = polozenie(k.uklad)
    ustaw.Base = ustaw.multVec(W(0, 0, od))
    # Koniec gwintu wystaje poza wałek o ok. jeden zwój, dlatego próg liczymy bez niego.
    potrzeba = NAJMNIEJSZY_UBYTEK * ubytek_walka(r_dno, r_szczyt, skok, do - od - skok)
    bez_zwojow = bryla.cut(faza).Volume
    # Jądro geometrii czasem oddaje nietknięty wałek bez błędu; wtedy pomaga minimalnie inne narzędzie albo inny początek zwoju.
    for zaklad, kat in ((0.05, 0), (0.02, 0), (0.05, 45), (0.02, 90), (0.1, 0), (0.1, 217), (0.05, 130)):
        try:
            zwoje = narzedzie_zewnetrzne(r_dno, r_szczyt, skok, do - od, zaklad)
            zwoje.rotate(W(), W(0, 0, 1), kat)
            zwoje.translate(W(0, 0, skok * kat / 360))
            zwoje.Placement = ustaw.multiply(zwoje.Placement)
            wynik = bryla.cut([zwoje, faza])
        except BLAD_JADRA:
            continue
        if wynik.isValid() and len(wynik.Solids) == 1 and bez_zwojow - wynik.Volume >= potrzeba:
            return wynik
    raise BladBryly(T("{0}: nie udało się naciąć zwojów").format(k.opis))
