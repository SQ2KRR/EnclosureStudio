"""Bieżniki opon na gałki: rowki narysowane na rozwiniętym boku opony.

Punkt rowka to (droga po obwodzie, wysokość). Bok jest walcem, więc drogę
zamienia na kąt dopiero generator brył, a wzór da się obejrzeć i sprawdzić
bez FreeCAD. Wzory wzięte ze ścianek obudowy (skóra, plaster miodu…) są zbyt
gęste na bryłę, więc taka opona powstaje od razu jako siatka: `opona_siatka`.
"""

import math
from dataclasses import dataclass

from enclosure_studio.jezyk import T

ZLOBKI = "zlobki"
# Bieżnik → (nazwa, głębokość, odstęp wzoru). Wartości dobrane tak, żeby żebra między rowkami miały co najmniej dwa ślady dyszy 0,4.
WZORY = {
    ZLOBKI: (T("Proste żłobki"), 0.8, 5.0),
    "kostka": (T("Kostka terenowa"), 1.6, 6.5),
    "jodelka": (T("Jodełka jak w traktorze"), 1.5, 8.0),
    "szosowa": (T("Szosowa z nacięciami"), 1.0, 7.0),
    "ukosne": (T("Ukośne rowki"), 1.0, 5.0),
    "romby": (T("Romby jak moletowanie"), 0.8, 4.0),
    "pierscienie": (T("Rowki dookoła"), 1.0, 3.5),
    "zabki": (T("Drobne ząbki"), 0.6, 2.0),
    "gladka": (T("Gładka guma"), 0.8, 5.0),
    "plaster_miodu": (T("Plaster miodu"), 0.7, 5.0),
    "kratka": (T("Kratka"), 0.6, 3.0),
    "skora_bydleca": (T("Skóra bydlęca"), 0.5, 3.5),
    "splot_techniczny": (T("Splot techniczny"), 0.5, 3.2),
    "drobne_ziarno": (T("Drobne ziarno"), 0.35, 1.4),
}
ZE_SCIANEK = ("plaster_miodu", "kratka", "skora_bydleca", "splot_techniczny", "drobne_ziarno")
WZOR_NAD_GALKA = 0.3         # wzór ze ścianki stoi na pierścieniu, który o tyle wystaje z gałki
NAZWY = {k: v[0] for k, v in WZORY.items()}
POD_ROWKIEM = 1.0            # tyle gumy zostaje pod rowkiem; cieńsza pęka przy naciąganiu na gałkę
POZA = 1.0                   # rowek wychodzi za krawędź opony, żeby cięcie nie trafiło w samą krawędź
SKOS = 30.0                  # stopni od osi gałki
NAJMNIEJ = 8                 # powtórzeń wzoru na obwodzie


@dataclass(frozen=True)
class Opona:
    r: float                 # promień zewnętrzny
    r_galki: float
    dno: float               # promień dna rowka w gałce
    dol: float
    gora: float
    wzor: str
    gl: float
    skok: float

    @property
    def u(self):
        """Ta sama nazwa co w `Galka`: ustawienia, które odróżniają kształt."""
        return {"wzor": self.wzor, "gl": self.gl, "skok": self.skok}


@dataclass(frozen=True)
class Rowek:
    punkty: tuple            # (droga po obwodzie, wysokość)
    szer: float              # przy powierzchni
    szer_dna: float


def ile_na_obwodzie(o):
    return max(int(round(2 * math.pi * o.r / o.skok)), NAJMNIEJ)


def zarys(o):
    """Wielokąt ząbkowanego boku widzianego z góry; pusty dla wzorów, które wycinają rowki."""
    if o.wzor != "zabki":
        return []
    n = ile_na_obwodzie(o)
    return [(q * math.cos(math.pi * k / n), q * math.sin(math.pi * k / n)) for k in range(2 * n) for q in ((o.r if k % 2 else o.r - o.gl),)]


def obwodowe(o):
    """[(wysokość środka, szerokość)] rowków dookoła opony."""
    h = o.gora - o.dol
    if o.wzor == "pierscienie":
        ile = max(int((h - 2.0) / o.skok), 1)
        poczatek = (o.dol + o.gora) / 2 - (ile - 1) * o.skok / 2
        return [(poczatek + k * o.skok, o.skok * 0.45) for k in range(ile)]
    if o.wzor == "kostka":
        ile = _rzedy(h) - 1
        return [(o.dol + h * (k + 1) / (ile + 1), 2.0) for k in range(ile)]
    if o.wzor == "szosowa":
        return [(o.dol + h * u, 1.4) for u in ((0.3, 0.7) if h >= 12.0 else (0.5,))]
    return []


def _rzedy(h):
    """Kostki mają być mniej więcej tak wysokie jak szerokie."""
    return min(max(int(round(h / 6.0)), 2), 5)


def warstwy(o):
    """Grupy rowków; w jednej grupie żaden nie styka się z innym, więc każdą wycina się jednym cięciem."""
    rysuj = {"kostka": _kostka, "jodelka": _jodelka, "szosowa": _szosowa, "ukosne": _ukosne}.get(o.wzor)
    return rysuj(o) if rysuj else []


def _powtorz(o, rowek):
    """Jeden rowek powielony na całym obwodzie."""
    n = ile_na_obwodzie(o)
    krok = 2 * math.pi * o.r / n
    return [Rowek(tuple((s + k * krok, z) for s, z in rowek.punkty), rowek.szer, rowek.szer_dna) for k in range(n)]


def _krok(o):
    return 2 * math.pi * o.r / ile_na_obwodzie(o)


def _kostka(o):
    poziomy = [o.dol - POZA] + [z for z, _ in obwodowe(o)] + [o.gora + POZA]
    wynik = []
    for rzad, (od, do) in enumerate(zip(poziomy, poziomy[1:])):
        s = (rzad % 2) * _krok(o) / 2
        wynik += _powtorz(o, Rowek(((s, od), (s, do)), 2.2, 1.4))
    return [wynik]


def _jodelka(o):
    """Rowki z dołu i z góry mijają się na środku, a zostają po nich klocki w kształcie strzałek."""
    srodek, skos = (o.dol + o.gora) / 2, min((o.gora - o.dol) / 2 * 0.7, 6.0)
    dolny = Rowek(((0.0, o.dol - POZA), (skos, srodek + 0.6)), o.skok * 0.34, o.skok * 0.22)
    polowa = _krok(o) / 2
    gorny = Rowek(((polowa, o.gora + POZA), (polowa + skos, srodek - 0.6)), dolny.szer, dolny.szer_dna)
    return [_powtorz(o, dolny) + _powtorz(o, gorny)]


def _szosowa(o):
    rowki = [z for z, _ in obwodowe(o)]
    barki = [((0.0, o.dol - POZA), (2.0, rowki[0] - 1.6)), ((_krok(o) / 2, o.gora + POZA), (_krok(o) / 2 + 2.0, rowki[-1] + 1.6))]
    srodek = [((0.0, rowki[0] + 1.8), (-2.0, rowki[1] - 1.8))] if len(rowki) == 2 and rowki[1] - rowki[0] > 5.0 else []
    return [[q for punkty in barki + srodek for q in _powtorz(o, Rowek(punkty, 1.2, 0.8))]]


def _ukosne(o):
    h = o.gora - o.dol + 2 * POZA
    return [_powtorz(o, Rowek(((0.0, o.dol - POZA), (h * math.tan(math.radians(SKOS)), o.gora + POZA)), o.skok * 0.42, o.skok * 0.24))]


def moletka(o):
    """Romby jak na rękojeści pałąka: (promień, liczba dookoła, liczba w górę, głębokość, spód)."""
    return o.r, ile_na_obwodzie(o), max(int(round((o.gora - o.dol) / o.skok)), 1), o.gl, 0.0
