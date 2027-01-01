"""Opis kształtów konstrukcyjnych niezależny od FreeCAD.

Z tego samego opisu korzysta edytor (rysunek), walidacja (zderzenia)
i generator brył, więc to, co widać na planszy, jest tym, co powstanie.
Każdy kształt jest wyciągnięty wzdłuż osi z własnego układu.
"""

import math
from dataclasses import dataclass

from .przestrzen import SWIAT, Bryla, Uklad
from enclosure_studio.jezyk import T

DODAJ, PODCIECIE, OTWOR = "dodaj", "podciecie", "otwor"
OS, CZESC_OSI = "os", "os_galki"      # znacznik miejsca na gałkę: sam nie jest bryłą, ale przenosi się razem ze ścianką tak jak one
# Kształty stojące na zewnątrz obudowy: nie zajmują wnętrza, a faktura omija je gładkim pasem.
NA_ZEWNATRZ = (T("ucho śruby"), T("ucho montażowe"), T("żebro"), T("żebro radiatora"), T("osłona złącza"), T("kołnierz złącza"), T("kołnierz dławika"), T("pole anteny"), T("cokół pola anteny"), T("ramka okna"),
               T("czoło szuflady"), T("uchwyt szuflady"), T("skrzydło szuflady"), T("tłoczenie"))
TLOCZENIE = T("tłoczenie")


# Gotowe bryły opisane w `dane` przez `rdzen.galka.Galka`, `rdzen.bieznik.Opona` albo `rdzen.obejma.Obejma`.
GALKI = "galka", "wskaznik_galki", "opona_galki", "swiecacy_znak", "obejma", "swiecace_luki", "rowek_obejmy"


@dataclass(frozen=True)
class Ksztalt:
    czesc: str          # korpus, pokrywa, polka_e3…
    dzialanie: str      # DODAJ, PODCIECIE (tylko własna grupa) albo OTWOR (cała część)
    rodzaj: str         # walec, pudlo, pryzmat, otoczka (dwóch okręgów), gwint, gwint_zewn, kopula, obrecz (rowek), tekst, galka, moletka
    dane: tuple
    z0: float
    z1: float
    uklad: Uklad
    opis: str = ""
    wlasciciel: str = ""
    rozszerzenie: float = 0.0   # poszerzenie końca z1, daje fazę lub stożek

    def granice_lokalne(self):
        d = max(self.rozszerzenie, 0.0)
        if self.rodzaj in GALKI:
            r = self.dane[0].r
            return (-r, -r), (r, r)
        if self.rodzaj == "moletka":
            r = self.dane[0]
            return (-(self.dane[4] or r), -r), (r, r)
        if self.rodzaj in ("walec", "kopula"):
            x, y, r = self.dane
            return (x - r - d, y - r - d), (x + r + d, y + r + d)
        if self.rodzaj == "pudlo":
            x0, y0, x1, y1, _ = self.dane
            return (x0 - d, y0 - d), (x1 + d, y1 + d)
        if self.rodzaj == "obrecz":
            return self.dane[:2], self.dane[2:4]
        if self.rodzaj == "otoczka":
            xa, ya, ra, xb, yb, rb = self.dane
            return (min(xa - ra, xb - rb), min(ya - ra, yb - rb)), (max(xa + ra, xb + rb), max(ya + ra, yb + rb))
        if self.rodzaj == "tekst":
            x, y, szer, wys, _ = self.dane
            return (x - szer / 2, y - wys / 2), (x + szer / 2, y + wys / 2)
        if self.rodzaj in ("gwint", "gwint_zewn"):
            x, y, _, r, *_ = self.dane
            return (x - r, y - r), (x + r, y + r)
        xs, ys = [p[0] for p in self.dane], [p[1] for p in self.dane]
        return (min(xs) - d, min(ys) - d), (max(xs) + d, max(ys) + d)

    def bryla(self, rola="konstrukcja"):
        """Prostopadłościan otaczający, używany do zderzeń i rzutów."""
        (x0, y0), (x1, y1) = self.granice_lokalne()
        ksztalt = "walec" if self.rodzaj in ("walec", "gwint", "gwint_zewn", "kopula", *GALKI) else "pudlo"
        return Bryla(self.opis, rola, (x0, y0, min(self.z0, self.z1)), (x1, y1, max(self.z0, self.z1)),
                     self.uklad, ksztalt, 2, "#8A929C", self.wlasciciel)


def odsun_wielokat(punkty, d):
    """Wypukły wielokąt (przeciwnie do zegara) z bokami odsuniętymi na zewnątrz o `d`; ujemne d zmniejsza."""
    n, proste = len(punkty), []
    for i in range(n):
        (x0, y0), (x1, y1) = punkty[i], punkty[(i + 1) % n]
        dl = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / dl, -(x1 - x0) / dl
        proste.append((nx, ny, nx * x0 + ny * y0 + d))
    wynik = []
    for i in range(n):
        (a1, b1, c1), (a2, b2, c2) = proste[i - 1], proste[i]
        w = a1 * b2 - a2 * b1
        wynik.append(((c1 * b2 - c2 * b1) / w, (a1 * c2 - a2 * c1) / w))
    return wynik


def walec(czesc, dzialanie, x, y, r, z0, z1, uklad, opis="", wlasciciel="", rozszerzenie=0.0):
    return Ksztalt(czesc, dzialanie, "walec", (x, y, r), z0, z1, uklad, opis, wlasciciel, rozszerzenie)


def pudlo(czesc, dzialanie, x0, y0, x1, y1, z0, z1, uklad, opis="", wlasciciel="", r=0.0, rozszerzenie=0.0):
    return Ksztalt(czesc, dzialanie, "pudlo", (x0, y0, x1, y1, r), z0, z1, uklad, opis, wlasciciel, rozszerzenie)


def otoczka(czesc, dzialanie, a, ra, b, rb, z0, z1, uklad, opis="", wlasciciel="", rozszerzenie=0.0):
    """Przy `rozszerzenie` > 0 okrąg `a` na wysokości z0 jest cofnięty o tyle w stronę `b` (skos bez podpór)."""
    return Ksztalt(czesc, dzialanie, "otoczka", (*a, ra, *b, rb), z0, z1, uklad, opis, wlasciciel, rozszerzenie)


def pryzmat(czesc, dzialanie, punkty, z0, z1, uklad, opis="", wlasciciel="", rozszerzenie=0.0):
    """`rozszerzenie` odsuwa boki na końcu z1; zarys musi być wtedy wypukły i podany przeciwnie do zegara."""
    return Ksztalt(czesc, dzialanie, "pryzmat", tuple(punkty), z0, z1, uklad, opis, wlasciciel, rozszerzenie)


def obrecz(czesc, dzialanie, x0, y0, x1, y1, r, szer, z0, z1, uklad, opis="", wlasciciel=""):
    """Zamknięty pas szerokości `szer` wzdłuż zaokrąglonego prostokąta, mierzony od niego do środka."""
    return Ksztalt(czesc, dzialanie, "obrecz", (x0, y0, x1, y1, r, szer), z0, z1, uklad, opis, wlasciciel)


def kopula(czesc, x, y, r, z0, z1, uklad, opis="", wlasciciel=""):
    """Czasza kuli o promieniu podstawy `r` na z0 i szczycie na z1."""
    return Ksztalt(czesc, DODAJ, "kopula", (x, y, r), z0, z1, uklad, opis, wlasciciel)


def gwint(czesc, x, y, r_rdzen, r_szczyt, skok, z0, z1, uklad, opis="", wlasciciel="", zarys=None):
    """Zwoje gwintu wewnętrznego wycinane od promienia rdzenia do `r_szczyt`; `zarys` to (kąt, połowa dna bruzdy).

    Środek bruzdy przecina kierunek +x układu na wysokości mniejszej z liczb z0 i z1.
    """
    return Ksztalt(czesc, OTWOR, "gwint", (x, y, r_rdzen, r_szczyt, skok, zarys), z0, z1, uklad, opis, wlasciciel)


def gwint_zewnetrzny(czesc, r_dno, r_szczyt, skok, z0, z1, uklad, opis="", wlasciciel=""):
    """Bruzdy gwintu na wałku o promieniu `r_szczyt`, wycinane z zewnątrz do promienia `r_dno`."""
    return Ksztalt(czesc, OTWOR, "gwint_zewn", (0.0, 0.0, r_dno, r_szczyt, skok), z0, z1, uklad, opis, wlasciciel)


def _w_lewo(punkty):
    """Kolejność przeciwna do ruchu wskazówek zegara, której wymaga odsuwanie boków."""
    pole = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(punkty, punkty[1:] + punkty[:1]))
    return punkty if pole > 0 else punkty[::-1]


def slup(czesc, punkty, z0, z1, opis, faza_dol=0.0, faza_gora=0.0, uklad=SWIAT, wlasciciel=""):
    """Graniastosłup z fazami 45° na obu końcach."""
    punkty = _w_lewo(list(punkty))
    wynik = [pryzmat(czesc, DODAJ, punkty, z0 + faza_dol, z1 - faza_gora, uklad, opis, wlasciciel)]
    if faza_dol > 0.05:
        wynik.append(pryzmat(czesc, DODAJ, odsun_wielokat(punkty, -faza_dol), z0, z0 + faza_dol, uklad, opis, wlasciciel, rozszerzenie=faza_dol))
    if faza_gora > 0.05:
        wynik.append(pryzmat(czesc, DODAJ, odsun_wielokat(punkty, -faza_gora), z1, z1 - faza_gora, uklad, opis, wlasciciel, rozszerzenie=faza_gora))
    return wynik
