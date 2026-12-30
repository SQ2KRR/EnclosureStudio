"""Pierścień TPU na okrągłe złącze: między kołnierzem gniazda a ścianką, od środka obudowy.

Uszczelnia w dwóch miejscach. Otwór ciaśniejszy od gwintu zamyka drogę wzdłuż
złącza, a obwód wciśnięty we wnękę ścianki drogę dookoła. Dlatego działa też
z gniazdem na płytce, którego kołnierz jest prawie tak mały jak gwint i sam
nie docisnąłby zwykłej podkładki na całym obwodzie.
"""

import math
from dataclasses import dataclass

from .ksztalty import DODAJ, OTWOR, walec
from .przestrzen import BOCZNE
from enclosure_studio.jezyk import T

OBCISK = 0.055           # o tyle otwór pierścienia jest ciaśniejszy od gwintu
SCISK = 20.0
WCISK = 0.2              # o tyle wnęka jest węższa od pierścienia, na średnicy
SZEROKOSC = 2.8          # typowa szerokość pierścienia: siedem ścieżek dyszy 0,4 mm
NAJWEZSZY, NAJCIENSZY = 1.6, 0.8
LUZ_NAKRETKI = 0.1       # nakrętka wtyku ma dojść do ścianki i razem z kołnierzem ścisnąć pierścień
BRZEG_WNEKI, SCIANKA_WNEKI, FAZA = 0.3, 1.8, 0.5
POD_ROWKIEM = 1.2        # tyle ścianki musi zostać między wnęką a rowkiem uszczelki pokrywy
ZAKRESY = {"wew": (2.0, 60.0), "zew": (5.0, 80.0), "gr": (0.6, 6.0)}
OPIS_WNEKI = T("wnęka uszczelki złącza")


@dataclass(frozen=True)
class Pierscien:
    wew: float
    zew: float
    gr: float

    @property
    def szerokosc(self):
        return (self.zew - self.wew) / 2

    @property
    def po_dociskach(self):
        return self.gr * (1 - SCISK / 100)


@dataclass(frozen=True)
class Ramka:
    """Uszczelka na złącze prostokątne albo owalne: `szer` i `wys` to otwór, `r` promień jego naroży, `pas` szerokość gumy."""

    szer: float
    wys: float
    r: float
    pas: float
    gr: float

    @property
    def szerokosc(self):
        return self.pas

    @property
    def po_dociskach(self):
        return self.gr * (1 - SCISK / 100)


# Gwint i kołnierz: SMA, N i BNC z kart katalogowych, metryczne z nazwy. Kołnierze GX i M są typowe, więc przed drukiem trzeba je zmierzyć.
GOTOWE = {
    "sma": ("SMA", 6.35, 12.0, 1.4), "rp_sma": ("RP-SMA", 6.35, 12.0, 1.4), "bnc": ("BNC", 12.7, 19.0, 1.5), "n": ("N", 15.88, 23.0, 2.0),
    "gx12": ("GX12", 12.0, 17.0, 1.5), "gx16": ("GX16", 16.0, 21.0, 1.5),
    "m8": ("M8", 8.0, 13.0, 1.5), "m12": ("M12", 12.0, 17.0, 1.5), "m16": ("M16", 16.0, 22.0, 1.5),
}


# Obudowa gniazda i promień naroży z biblioteki podzespołów: USB-C jest owalne, starsze USB mają prawie ostre rogi.
GOTOWE_RAMKI = {"usb_c": ("USB-C", 9.0, 3.3, 1.65), "usb_micro": ("micro-USB", 8.0, 3.0, 0.6), "usb_mini": ("mini-USB", 7.5, 3.6, 0.6)}
ZAKRESY_RAMKI = {"szer": (2.0, 80.0), "wys": (2.0, 60.0), "pas": (1.0, 12.0), "gr": (0.6, 6.0)}


def na_obudowe(szer, wys, r, pas=2.0, gr=1.2):
    """Ramka ciaśniejsza od złącza tak samo jak pierścień od gwintu; promień naroży idzie za otworem."""
    otwor = [math.floor(v * (1 - OBCISK) * 10 + 1e-6) / 10 for v in (szer, wys)]
    return Ramka(*otwor, round(min(r, min(otwor) / 2), 2), pas, gr)


def na_gwint(gwint, zew=None, gr=1.4):
    """Pierścień dobrany do średnicy gwintu; otwór zaokrąglony w dół do 0,1 mm, bo ma obciskać."""
    wew = math.floor(gwint * (1 - OBCISK) * 10 + 1e-6) / 10
    return Pierscien(wew, round(zew or wew + 2 * SZEROKOSC, 1), gr)


def gotowy(klucz):
    _, gwint, zew, gr = GOTOWE[klucz]
    return na_gwint(gwint, zew, gr)


def uwagi(q, gwint=0.0):
    """[(poziom, treść)] dla pierścienia albo ramki, niezależnie od obudowy."""
    if q.szerokosc < NAJWEZSZY - 1e-6:
        yield "blad" if q.szerokosc < 0.8 else "ostrzezenie", T("uszczelka ma tylko {0:.1f} mm szerokości; daj co najmniej {1:g} mm").format(max(q.szerokosc, 0), NAJWEZSZY)
    if q.gr < NAJCIENSZY - 1e-6:
        yield "ostrzezenie", T("uszczelka {0:.1f} mm to za mało warstw, żeby się ścisnąć; daj co najmniej {1:g} mm").format(q.gr, NAJCIENSZY)
    if isinstance(q, Ramka):
        return
    if gwint and q.wew > gwint - 0.1:
        yield "ostrzezenie", T("otwór {0:.1f} mm nie obciśnie gwintu {1:.2f} mm; woda przejdzie wzdłuż złącza").format(q.wew, gwint)
    if gwint and q.wew < 0.8 * gwint:
        yield "ostrzezenie", T("otwór {0:.1f} mm jest za ciasny na gwint {1:.2f} mm; pierścień może pęknąć przy nakładaniu").format(q.wew, gwint)


# ------------------------------------------------------------------ w ściance obudowy

def wystepuje(p, z):
    return bool(p["uszczelki_zlaczy"] and z.uszczelka and z.ustawienia.get("uszczelka", {}).get("rodzaj") != "brak" and z.tryb == "auto" and (z.sciana in BOCZNE or z.sciana == "pokrywa" and p["uszczelki_pokrywy"]) and z.gniazdo["ksztalt"] == "okrag")


def dla_zlacza(z):
    """Wymiary wpisane przy złączu mają pierwszeństwo przed dobranymi do gwintu i kołnierza."""
    dobrany = na_gwint(z.uszczelka["gwint"], max(z.uszczelka["kolnierz"] + 2.6, z.uszczelka["gwint"] + 2 * SZEROKOSC))
    wpisane = z.ustawienia.get("uszczelka", {})
    return Pierscien(*(float(wpisane.get(k, getattr(dobrany, k))) for k in ("wew", "zew", "gr")))


def dno_wneki(z, q):
    """Położenie oparcia pierścienia na osi złącza, liczone od jego czoła."""
    return z.uszczelka["kolnierz_od_czola"] + q.po_dociskach


def ksztalty(z, q, wew, u):
    """Wnęka w ściance, jej kołnierz od środka i sam pierścień; `wew` to położenie wewnętrznego lica ścianki.

    Pokrywa jest grubsza od ścianki i bywa drukowana spodem na stole, więc w niej kołnierza nie ma.
    """
    if z.sciana == "pokrywa":
        return _w_pokrywie(z, q, wew, u)
    e, dno, r = z.element, dno_wneki(z, q), (q.zew - WCISK) / 2
    wystaje = wew - (dno - q.gr) + BRZEG_WNEKI      # ścianka jest cieńsza od pierścienia, więc obwód trzyma niski kołnierz
    wynik = [walec("korpus", OTWOR, 0, 0, r, min(wew, wew - wystaje) - 0.5, dno, u, OPIS_WNEKI, e)]
    if wystaje > 0.4:
        wynik = [walec("korpus", DODAJ, 0, 0, r + SCIANKA_WNEKI, wew - wystaje, wew + 0.3, u, OPIS_WNEKI, e, wystaje),
                 *wynik, walec("korpus", OTWOR, 0, 0, r, wew - wystaje + FAZA, wew - wystaje - 0.01, u, T("faza wnęki"), e, FAZA)]
    nazwa = f"uszczelka_zlacza_{e}"
    return wynik + [walec(nazwa, DODAJ, 0, 0, q.zew / 2, dno - q.gr, dno, u, T("pierścień złącza"), e),
                    walec(nazwa, OTWOR, 0, 0, q.wew / 2, dno - q.gr - 1, dno + 1, u, T("otwór pierścienia"), e)]


def _w_pokrywie(z, q, wew, u):
    e, dno, nazwa = z.element, dno_wneki(z, q), f"uszczelka_zlacza_{z.element}"
    return [walec("pokrywa", OTWOR, 0, 0, (q.zew - WCISK) / 2, wew - 0.5, dno, u, OPIS_WNEKI, e),
            walec(nazwa, DODAJ, 0, 0, q.zew / 2, dno - q.gr, dno, u, T("pierścień złącza"), e),
            walec(nazwa, OTWOR, 0, 0, q.wew / 2, dno - q.gr - 1, dno + 1, u, T("otwór pierścienia"), e)]


def miejsce_nad_osia(z, rowek, listwa):
    """Odległość osi złącza od brzegu korpusu: nad wnęką leży rowek uszczelki pokrywy, a przy samej ściance listwa pokrywy."""
    return dla_zlacza(z).zew / 2 + max(POD_ROWKIEM + rowek, SCIANKA_WNEKI + listwa)


def za_gruba(z, q, przegroda, najmniej):
    """Uwaga, gdy pierścień zabiera miejsce ściance, o którą opiera się nakrętka."""
    if przegroda >= najmniej - 1e-6:
        return []
    zmiesci = math.floor((q.po_dociskach + przegroda - najmniej) / (1 - SCISK / 100) * 10 + 1e-6) / 10
    rada = T("zmniejsz jej grubość z {0:.1f} do {1:.1f} mm").format(q.gr, zmiesci) if zmiesci >= NAJCIENSZY else T("pogrub ściankę")
    return [("ostrzezenie", T("{0}: uszczelka zostawia tylko {1:.1f} mm ścianki pod nakrętką; {2}").format(z.nazwa, max(przegroda, 0), rada))]
