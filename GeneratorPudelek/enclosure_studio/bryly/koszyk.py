"""Drukowany koszyk na jedno lub dwa ogniwa 18650: łoże V i obejmy na wkręty Ø2×10.

Przeniesiony z projektu Stefana dla CadQuery. Budujemy go tutaj, zamiast
dołączać gotowe pliki, bo długość ogniwa jest wymiarem projektu: gotowy
koszyk na 65 albo 70 mm nie trafiłby uszami w słupki dla ogniwa 68,5 mm.

Układ jak w bibliotece: X wzdłuż ogniwa, spód na Z = 0, początek w rogu.
"""

from dataclasses import dataclass
from math import sqrt

import Part

from .prymitywy import W, oczysc
from enclosure_studio.jezyk import T


@dataclass(frozen=True)
class Wymiary:
    ogniwa: int = 1
    ogniwo_dl: float = 65.2
    ogniwo_sr_min: float = 18.2
    ogniwo_sr_max: float = 18.9
    zapas_styku: float = 5.0         # miejsce na ugiętą sprężynę i wypukłość bieguna +
    luz_boczny: float = 0.15
    sciana: float = 1.6
    dno: float = 1.6
    pianka_scisnieta: float = 1.0    # pianka 2 mm przy najgrubszym ogniwie
    warga: float = 0.8               # cienka, bo styk + musi sięgnąć ogniwa z płaskim biegunem
    szczelina: float = 0.8           # blaszka stykowa 0,3 mm
    blaszka_szer: float = 19.0       # wchodzą blaszki 16,5×16 i 18,5×16
    czolo: float = 2.4
    obejma_dl: float = 10.0
    obejma_gr: float = 2.6
    obejma_ucho: float = 3.0
    wkret_otwor: float = 1.8
    wkret_przelot: float = 2.4
    wkret_leb: float = 3.9
    ucho_gr: float = 5.5             # wkręt 10 mm wchodzi wtedy 4,5 mm w słupek i nie przebija dna
    ucho_sr: float = 7.0

    @property
    def r(self):
        return self.ogniwo_sr_max / 2

    @property
    def pol_gniazda(self):
        return self.r + self.luz_boczny

    @property
    def osie(self):
        podzialka = 2 * self.pol_gniazda + self.sciana
        return [(i - (self.ogniwa - 1) / 2) * podzialka for i in range(self.ogniwa)]

    @property
    def skraj(self):
        return self.osie[-1] + self.pol_gniazda + self.sciana

    @property
    def z_osi(self):
        return self.dno + 0.4 + self.r

    @property
    def koniec(self):
        return self.warga + self.szczelina + self.czolo

    @property
    def komora(self):
        return self.ogniwo_dl + self.zapas_styku

    @property
    def dl(self):
        return self.komora + 2 * self.koniec

    @property
    def y_wkreta(self):
        return self.skraj + 3.2      # łeb mija łuk obejmy, więc go nie podcina

    @property
    def y_ucha(self):
        return self.skraj + 2.4

    @property
    def szer(self):
        return 2 * (self.y_ucha + self.ucho_sr / 2)

    @property
    def wys_czola(self):
        return self.dno + 16.5

    @property
    def r_luku(self):
        return self.r + self.pianka_scisnieta

    @property
    def x_obejm(self):
        return [self.koniec + self.komora * u for u in (0.2, 0.8)]

    @property
    def x_uszu(self):
        return [self.ucho_sr / 2, self.dl - self.ucho_sr / 2]


def wymiary(u):
    """Wymiary koszyka z elementu projektu: długość ogniwa i zapas na sprężynę wpisuje użytkownik."""
    return Wymiary(ogniwa=int(u.postac.definicja["wydruk"]["ogniwa"]), ogniwo_dl=u.postac.w["ogniwo_dl"], zapas_styku=u.postac.w["zapas_styku"])


def _pudlo(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, W(x0, y0, z0))


def _walec(x, y, r, z0, z1):
    return Part.makeCylinder(r, z1 - z0, W(x, y, z0))


def _walec_x(y, z, r, x0, x1):
    return Part.makeCylinder(r, x1 - x0, W(x0, y, z), W(1, 0, 0))


def koszyk(w):
    dodane, wyciete = _zewnatrz(w), []
    for y in w.osie:
        wyciete += [_loze(w, y), *_styki(w, y), *_bieguny(w, y)]
    for strona in (-1, 1):
        wyciete += [_walec(x, strona * w.y_wkreta, w.wkret_otwor / 2, w.z_osi - 8, w.z_osi + 1) for x in w.x_obejm]
        wyciete += [_walec(x, strona * w.y_ucha, w.wkret_przelot / 2, -1, w.ucho_gr + 1) for x in w.x_uszu]
    s = oczysc(dodane[0].multiFuse(dodane[1:]).cut(wyciete), "koszyk 18650")
    s.translate(W(0, w.szer / 2, 0))
    return s


def _zewnatrz(w):
    czesci = [_pudlo(0, w.dl, -w.skraj, w.skraj, 0, w.z_osi)]
    czesci += [_pudlo(x0, x0 + w.koniec, -w.skraj, w.skraj, 0, w.wys_czola) for x0 in (0, w.dl - w.koniec)]
    for strona in (-1, 1):
        for x in w.x_obejm:
            y0, y1 = sorted((strona * (w.skraj - 0.5), strona * w.y_wkreta))
            czesci += [_walec(x, strona * w.y_wkreta, 2.5, 0, w.z_osi), _pudlo(x - 2.5, x + 2.5, y0, y1, 0, w.z_osi)]
        for x in w.x_uszu:
            y0, y1 = sorted((strona * (w.skraj - 0.5), strona * w.y_ucha))
            czesci += [_walec(x, strona * w.y_ucha, w.ucho_sr / 2, 0, w.ucho_gr), _pudlo(x - w.ucho_sr / 2, x + w.ucho_sr / 2, y0, y1, 0, w.ucho_gr)]
    return czesci


def _loze(w, y):
    """Pryzma 90°: ogniwo dowolnej średnicy opiera się na dwóch liniach i samo się środkuje."""
    wierzcholek = w.z_osi - w.r * sqrt(2)
    prawa = [(w.dno - wierzcholek, w.dno), (w.pol_gniazda, wierzcholek + w.pol_gniazda), (w.pol_gniazda, w.wys_czola + 1)]
    punkty = [W(w.koniec, y + a, z) for a, z in prawa + [(-a, z) for a, z in reversed(prawa)]]
    return Part.Face(Part.makePolygon(punkty + punkty[:1])).extrude(W(w.komora, 0, 0))


def _styki(w, y):
    """Blaszka wsuwa się od góry; okno przepuszcza sprężynę, a wycięcie z tyłu końcówkę lutowniczą."""
    for lustro in (False, True):
        def x(a, b, lustro=lustro):
            return (w.dl - b, w.dl - a) if lustro else (a, b)
        yield _pudlo(*x(w.czolo, w.czolo + w.szczelina), y - w.blaszka_szer / 2, y + w.blaszka_szer / 2, w.dno, 40)
        yield _pudlo(*x(w.czolo, w.koniec + 1), y - 6.5, y + 6.5, w.z_osi - 6.5, 40)
        yield _pudlo(*x(-1, w.czolo + 0.1), y - 3, y + 3, w.z_osi - 2, 40)


def _bieguny(w, y):
    """Znaki są wgłębione w dnie łoża, więc widać je tylko przed włożeniem ogniwa, czyli wtedy, gdy są potrzebne."""
    x_plus, x_minus, z = w.koniec + 8, w.dl - w.koniec - 8, w.dno - 0.5
    kreski = [_pudlo(x - 2.5, x + 2.5, y - 0.6, y + 0.6, z, w.dno + 0.1) for x in (x_plus, x_minus)]
    return [*kreski, _pudlo(x_plus - 0.6, x_plus + 0.6, y - 2.5, y + 2.5, z, w.dno + 0.1)]


def obejma(w):
    """Twardy zderzak na słupkach ustala docisk: wkręt nie może zgnieść ogniwa, siłę daje pianka."""
    skraj, r_zewn = w.y_wkreta + 2.5, w.r_luku + w.obejma_gr
    czesci = [_pudlo(0, w.obejma_dl, -skraj, skraj, 0, w.obejma_ucho)] + [_walec_x(y, 0, r_zewn, 0, w.obejma_dl) for y in w.osie]
    if w.ogniwa > 1:
        # Wierzch między ogniwami jest pełny, bo obejma podwójna nie ma środkowego wkręta.
        czesci.append(_pudlo(0, w.obejma_dl, w.osie[0], w.osie[-1], 0, r_zewn))
    s = czesci[0].multiFuse(czesci[1:]).common(_pudlo(0, w.obejma_dl, -skraj, skraj, 0, r_zewn))
    wyciete = [_walec_x(y, 0, w.r_luku, -1, w.obejma_dl + 1) for y in w.osie]
    for y in (-w.y_wkreta, w.y_wkreta):
        wyciete += [_walec(w.obejma_dl / 2, y, w.wkret_leb / 2 + 0.3, w.obejma_ucho, 30), _walec(w.obejma_dl / 2, y, w.wkret_przelot / 2, -1, 30)]
    return oczysc(s.cut(wyciete), T("obejma koszyka"))


def czesci(u):
    """{klucz: bryła} koszyka i dwóch obejm w układzie obudowy."""
    from .prymitywy import polozenie, utrwal_polozenie
    w, wynik = wymiary(u), {}
    wynik[f"koszyk_{u.id}"] = koszyk(w)
    for nr, x in enumerate(w.x_obejm, 1):
        o = obejma(w)
        o.translate(W(x - w.obejma_dl / 2, w.szer / 2, w.z_osi))
        wynik[f"obejma_{nr}_{u.id}"] = o
    for klucz, s in wynik.items():
        s.Placement = polozenie(u.uklad).multiply(s.Placement)
        wynik[klucz] = utrwal_polozenie(s)
    return wynik


def probka(w=Wymiary()):
    """Kawałek łoża z parą słupków i jedna obejma: szybka próba średnicy, otworów i pianki."""
    x, pasek = w.x_obejm[0], obejma(w)
    kawalek = koszyk(w).common(_pudlo(x - 6, x + 6, -1, w.szer + 1, -1, 60))
    kawalek.translate(W(6 - x, 0, 0))
    # Obejma na boku: warstwy biegną wzdłuż łuku, więc docisk ich nie rozrywa.
    pasek.rotate(W(), W(0, 1, 0), -90)
    pasek.translate(W(0, 0, -pasek.BoundBox.ZMin))
    return oczysc(kawalek, T("próbka łoża")), oczysc(pasek, T("próbka obejmy"))
