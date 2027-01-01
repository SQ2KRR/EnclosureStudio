"""Bryła opony TPU: obrócony przekrój i bieżnik wycięty wzdłuż walca, a romby złożone wprost z trójkątów, bo wycinanie krzyżujących się rowków trwałoby minutę."""

import dataclasses
import math

import Part

from ..rdzen import bieznik
from . import moletka
from .prymitywy import W

PONAD = 1.0
ODCINEK = 0.18               # rad; na takim łuku prosta odchyla się od walca o mniej niż 0,1 mm
FAZA = 0.3


def zbuduj(o):
    if o.wzor in bieznik.ZE_SCIANEK:
        # Gładki pierścień zastępuje oponę ze wzorem tam, gdzie potrzebna jest bryła: w kontroli zderzeń i w STEP.
        return _pierscien(dataclasses.replace(o, r=o.r - o.gl))
    if o.wzor == "romby":
        return moletka.zbuduj(bieznik.moletka(o), o.dol, o.gora).cut(_srodek(o))
    s = _pierscien(o)
    zarys = bieznik.zarys(o)
    if zarys:
        w = [W(x, y, o.dol) for x, y in zarys]
        s = s.common(Part.Face(Part.makePolygon(w + w[:1])).extrude(W(0, 0, o.gora - o.dol)))
    rowki = [_obwodowy(o, z, szer) for z, szer in bieznik.obwodowe(o)]
    if rowki:
        s = s.cut(rowki)
    for warstwa in bieznik.warstwy(o):
        s = s.cut([_rowek(o, q) for q in warstwa])
    return s


def _pierscien(o):
    """Od środka pasuje do rowka gałki o bokach pod 45°, więc sam się w nim środkuje."""
    return _obrot([(0, o.dol), (o.r - FAZA, o.dol), (o.r, o.dol + FAZA), (o.r, o.gora - FAZA), (o.r - FAZA, o.gora), (0, o.gora)]).cut(_srodek(o))


def _srodek(o):
    skos = o.r_galki - o.dno
    return _obrot([(0, o.dol - PONAD), (o.r_galki, o.dol - PONAD), (o.r_galki, o.dol), (o.dno, o.dol + skos), (o.dno, o.gora - skos), (o.r_galki, o.gora), (o.r_galki, o.gora + PONAD), (0, o.gora + PONAD)])


def _obrot(punkty):
    w = [W(r, 0, z) for r, z in punkty]
    return Part.Face(Part.makePolygon(w + w[:1])).revolve(W(), W(0, 0, 1), 360)


def _obwodowy(o, z, szer):
    """Boki rowka schodzą się ku dnu, dzięki czemu nic nie wisi w powietrzu podczas druku."""
    dno, polowa = o.r - o.gl, szer / 2
    waska = max(polowa - o.gl * 0.5, 0.2)
    return _obrot([(dno, z - waska), (o.r + PONAD, z - polowa - PONAD * 0.5), (o.r + PONAD, z + polowa + PONAD * 0.5), (dno, z + waska)])


def _rowek(o, q):
    """Rowek prowadzony po walcu jako ciąg przekrojów."""
    return Part.makeLoft([_przekroj(o, p, kierunek, q) for p, kierunek in _wzdluz(o, q.punkty)], True, True)


def _wzdluz(o, punkty):
    """[(punkt, kierunek)] gęsto na tyle, żeby proste między przekrojami trzymały się walca."""
    (s0, z0), (s1, z1) = punkty
    dl = math.hypot(s1 - s0, z1 - z0)
    ile = max(math.ceil(abs(s1 - s0) / o.r / ODCINEK), 1)
    kierunek = ((s1 - s0) / dl, (z1 - z0) / dl)
    return [((s0 + (s1 - s0) * k / ile, z0 + (z1 - z0) * k / ile), kierunek) for k in range(ile + 1)]


def _przekroj(o, p, kierunek, q):
    kat, (ds, dz) = p[0] / o.r, kierunek
    promien, styczna = W(math.cos(kat), math.sin(kat), 0), W(-math.sin(kat), math.cos(kat), 0)
    w_poprzek = styczna * dz - W(0, 0, 1) * ds
    # Nad powierzchnią rowek dalej się rozszerza; inaczej na samym walcu miałby inną szerokość niż w opisie.
    rozchylenie = (q.szer - q.szer_dna) / 2 / o.gl
    dno, gora = q.szer_dna / 2, q.szer / 2 + rozchylenie * PONAD
    naroza = [promien * r + w_poprzek * b + W(0, 0, p[1]) for r, b in ((o.r - o.gl, -dno), (o.r + PONAD, -gora), (o.r + PONAD, gora), (o.r - o.gl, dno))]
    return Part.makePolygon(naroza + naroza[:1])
