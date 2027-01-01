"""Drukowane próbki faktur: jedna wieża ze wszystkimi wzorami i kawałek pokrywy z ramkami.

Wieża ma wzory na pionowych ściankach, czyli dokładnie tak, jak powstaną na
bokach korpusu, i drukuje się w całości bez podpór. Dzięki temu jeden wydruk
pokazuje, które wzory dana drukarka i filament oddają dobrze.
"""

import math
from dataclasses import dataclass

import Part

from ..rdzen import faktury, powierzchnie, relief
from ..rdzen.przestrzen import iloczyn, wektorowy
from . import napisy, relief_siatka
from .prymitywy import W, oczysc, slup_prostokata
from enclosure_studio.jezyk import T

BOK, WYSOKOSC, SCIANKA = 32.0, 40.0, 2.4
PAS_PODPISU = 8.0
PODPISY = {"molet_rombowy": "MOLET", "kratka": "KRATKA", "skora_bydleca": T("SKÓRA"), "plaster_miodu": "PLASTER",
           "zebra_pionowe": T("ŻEBRA"), "drobne_ziarno": "ZIARNO", "splot_techniczny": "SPLOT", "kostka_terenowa": "KOSTKA", "jodelka": T("JODEŁKA"), "ukosne_zebra": T("UKOŚNE")}


@dataclass(frozen=True)
class Plaszczyzna:
    w_prawo: tuple
    w_gore: tuple

    @property
    def normalna(self):
        return wektorowy(self.w_prawo, self.w_gore)

    def rzut(self, p):
        return iloczyn(self.w_prawo, p), iloczyn(self.w_gore, p)


def _klasy(punkty, zewnetrzna):
    return ["krawedzie" if zewnetrzna else "napis"] * len(punkty)


def _tabliczka(zarysy):
    """Gładkie pole pod podpisem; ta sama zasada co przy napisie na pokrywie."""
    litery = [z.punkty for z in zarysy if z.klasy[0] == "napis"]
    if not litery:
        return []
    x0, y0 = min(p[:, 0].min() for p in litery), min(p[:, 1].min() for p in litery)
    x1, y1 = max(p[:, 0].max() for p in litery), max(p[:, 1].max() for p in litery)
    return [relief.Tabliczka(x0, y0, x1, y1, "napis")]


def _wykonaj(generator):
    for _ in generator:
        pass


def wieza(projekt=None):
    """Wielokątna tuleja: po jednej ściance na wzór i jedna gładka; wynikiem jest SiatkaCzesci."""
    ustawienia = _ustawienia(projekt)
    ile = len(faktury.WZORY) + 1
    apotema = BOK / (2 * math.tan(math.pi / ile))
    promien = apotema / math.cos(math.pi / ile)
    wewn = (apotema - SCIANKA) / math.cos(math.pi / ile)

    def wielokat(r):
        p = [W(r * math.cos(2 * math.pi * (k + 0.5) / ile), r * math.sin(2 * math.pi * (k + 0.5) / ile), 0) for k in range(ile)]
        return Part.Face(Part.makePolygon(p + p[:1])).extrude(W(0, 0, WYSOKOSC))
    bryla = wielokat(promien).cut(wielokat(wewn))
    plaszczyzny = [_plaszczyzna(2 * math.pi * k / ile) for k in range(ile)]
    podpisy = [_podpis(PODPISY.get(kod, T("GŁADKA")), pl, apotema) for kod, pl in zip([*faktury.WZORY, ""], plaszczyzny)]
    bryla = oczysc(bryla.cut(podpisy), T("wieża faktur"))
    siatka = relief_siatka.z_bryly(bryla)
    for kod, pl in zip(faktury.WZORY, plaszczyzny):
        _wykonaj(relief_siatka.naloz_na_plaszczyzne(siatka, bryla, pl, apotema, kod, ustawienia[kod], _klasy, _tabliczka))
    return siatka


def _ustawienia(projekt):
    """Wzory użyte w projekcie próbujemy z jego wymiarami, resztę z typowymi."""
    wynik = {k: powierzchnie.domyslna(k) for k in faktury.WZORY}
    for f in powierzchnie.przypisane(projekt).values() if projekt else ():
        wynik[f["wzor"]] = {**f, "pasy": wynik[f["wzor"]]["pasy"]}
    return wynik


def _plaszczyzna(kat):
    return Plaszczyzna((-math.sin(kat), math.cos(kat), 0.0), (0.0, 0.0, 1.0))


def _podpis(tekst, pl, apotema):
    """Litery wgłębione o 0,5 mm w dolnym gładkim pasie ścianki."""
    s = napisy.bryla_napisu(tekst, 3.6, 0, PAS_PODPISU / 2 + 0.6, 0, 2.0)
    m = [pl.w_prawo, pl.w_gore, pl.normalna]
    macierz = W(*m[0]), W(*m[1]), W(*m[2])
    s.Placement = _polozenie(macierz, W(*(v * (apotema - 0.5) for v in pl.normalna)))
    return s


def _polozenie(osie, przesuniecie):
    import FreeCAD as App
    x, y, z = osie
    return App.Placement(App.Matrix(x.x, y.x, z.x, przesuniecie.x, x.y, y.y, z.y, przesuniecie.y, x.z, y.z, z.z, przesuniecie.z, 0, 0, 0, 1))


def kawalek_pokrywy(projekt=None):
    """Płytka 60 × 46 mm z oknem, otworem i ramką; stoi na krawędzi, tak jak pokrywa z fakturą na stole."""
    f = powierzchnie.przypisane(projekt).get("pokrywa") if projekt else None
    f = f or {**powierzchnie.domyslna("skora_bydleca"), "ramka": "wypukla"}
    gr = 3.0
    bryla = slup_prostokata(-30, -23, 30, 23, 4.0, 0, gr)
    bryla = bryla.makeChamfer(0.8, [e for e in bryla.Edges if e.BoundBox.ZMin > gr - 1e-4])
    bryla = oczysc(bryla.cut([slup_prostokata(-20, -4, 8, 14, 1.0, -1, gr + 1), Part.makeCylinder(1.7, 9, W(20, 12, -1)), Part.makeCylinder(3.1, 9, W(20, 12, gr - 1.6)),
                              napisy.bryla_napisu("RTK", 5.0, 0, -13, gr - 0.6, gr + 1)]), T("kawałek pokrywy"))

    def klasy(punkty, zewnetrzna):
        srodek = (punkty.min(axis=0) + punkty.max(axis=0)) / 2
        klasa = "krawedzie" if zewnetrzna else "napis" if srodek[1] < -8 else "okno" if srodek[0] < 10 else "sruby"
        return [klasa] * len(punkty)
    siatka = relief_siatka.z_bryly(bryla)
    pl = Plaszczyzna((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    _wykonaj(relief_siatka.naloz_na_plaszczyzne(siatka, bryla, pl, gr, "pokrywa", f, klasy, _tabliczka))
    return siatka
