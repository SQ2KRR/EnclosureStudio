"""Napisy grawerowane na pokrywie i podpisy na próbnikach."""

import functools
import os

import FreeCAD as App
import Part

from .. import sciezka
from ..rdzen.pismo import CZCIONKI
from enclosure_studio.jezyk import T

MARGINES = 5.0


def _druty(tekst, stopien, czcionka):
    katalog, plik = os.path.split(sciezka("zasoby", "czcionki", CZCIONKI[czcionka][1]))
    return Part.makeWireString(tekst, katalog + os.sep, plik, stopien, 0.0)


@functools.lru_cache(maxsize=None)
def _wersalik(czcionka):
    """Wysokość litery H przy stopniu 1; mierzona, bo wersje FreeCAD różnie skalują czcionki."""
    return Part.makeCompound(_druty("H", 100.0, czcionka)[0]).BoundBox.YLength / 100.0


def _znaki(tekst, wysokosc, czcionka):
    return _druty(tekst, wysokosc / _wersalik(czcionka), czcionka)


def bryla_napisu(tekst, wysokosc, x, y, z0, z1, czcionka="plex"):
    """Bryła napisu wyśrodkowana w (x, y)."""
    lica = []
    for druty in _znaki(tekst, wysokosc, czcionka):
        zamkniete = [d for d in druty if d.isClosed()]
        if zamkniete:
            lica.append(Part.makeFace(zamkniete, "Part::FaceMakerBullseye"))
    if not lica:
        return None
    s = Part.makeCompound([f.extrude(App.Vector(0, 0, z1 - z0)) for f in lica])
    b = s.BoundBox
    # Pion środkujemy względem wersalików, żeby ogonki i przecinki nie przesuwały wiersza.
    s.translate(App.Vector(x - b.Center.x, y - wysokosc / 2, z0))
    return s


def do_wyciecia(plan, uwagi):
    p = plan.p
    if not p["napis"].strip():
        return []
    if p["napis_gleb"] > p["pokrywa"] - 0.8:
        uwagi.append(("blad", "", T("napis jest za głęboki: pod literami zostanie mniej niż 0,8 mm pokrywy")))
        return []
    szczyt = plan.wnetrze.h + p["pokrywa"]
    s = bryla_napisu(p["napis"], p["napis_wys"], *plan.srodek_napisu, szczyt - p["napis_gleb"], szczyt + 1, p["napis_czcionka"])
    if s is None:
        return []
    x0, y0, x1, y1 = plan.obrys_zewnetrzny
    b = s.BoundBox
    if b.XMin < x0 + MARGINES or b.XMax > x1 - MARGINES or b.YMin < y0 + 1.5 or b.YMax > y1 - 1.5:
        uwagi.append(("ostrzezenie", "", T("napis ma {0:.0f} mm szerokości i dochodzi do krawędzi pokrywy; zmniejsz litery").format(b.XLength)))
    return list(s.Solids)
