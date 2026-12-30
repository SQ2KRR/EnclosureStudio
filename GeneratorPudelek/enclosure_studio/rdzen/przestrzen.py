"""Układy współrzędnych, bryły zastępcze i zderzenia.

Moduł nie zna FreeCAD: dzięki temu edytor, układ automatyczny i testy
liczą dokładnie to samo co generator brył.
"""

import math
from dataclasses import dataclass, field
from enclosure_studio.jezyk import T

TOLERANCJA = 0.01
OSIE = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
SCIANY = {
    "x-": (-1, 0, 0), "x+": (1, 0, 0),
    "y-": (0, -1, 0), "y+": (0, 1, 0),
    "dno": (0, 0, -1), "pokrywa": (0, 0, 1),
}
BOCZNE = ("x-", "x+", "y-", "y+")
NAZWY_SCIAN = {
    "x-": T("lewa"), "x+": T("prawa"), "y-": T("przednia"), "y+": T("tylna"),
    "dno": T("dno"), "pokrywa": T("pokrywa"),
}


def iloczyn(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def wektorowy(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def suma(a, b, k=1.0):
    return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])


def _czysty(x):
    """Usuwa szum zmiennoprzecinkowy, żeby obrót o 90° dawał dokładnie 0 i 1."""
    return round(x, 12) + 0.0


def obrot_z(stopnie):
    c, s = _czysty(math.cos(math.radians(stopnie))), _czysty(math.sin(math.radians(stopnie)))
    return ((c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0))


# Każda postawa to obrót (wyznacznik +1), nigdy odbicie: odbita płytka
# miałaby złącza po niewłaściwej stronie, a błąd wyszedłby dopiero po wydruku.
POSTAWY = {
    "lezy": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "odwrocony": ((1, 0, 0), (0, -1, 0), (0, 0, -1)),
    "na_dlugim_boku": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "na_krotkim_boku": ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
    "na_drugim_krotkim_boku": ((0, 0, 1), (0, 1, 0), (-1, 0, 0)),
}
NAZWY_POSTAW = {
    "lezy": T("leży, elementy do góry"),
    "odwrocony": T("leży, elementy w dół"),
    "na_dlugim_boku": T("stoi na długim boku"),
    "na_krotkim_boku": T("stoi na krótkim boku"),
    "na_drugim_krotkim_boku": T("stoi na drugim krótkim boku"),
}


def mnoz(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


@dataclass(frozen=True)
class Uklad:
    """Przekształcenie sztywne z układu elementu do układu obudowy."""

    obrot: tuple = POSTAWY["lezy"]
    przesuniecie: tuple = (0.0, 0.0, 0.0)

    def wektor(self, v):
        return tuple(iloczyn(w, v) for w in self.obrot)

    def punkt(self, p):
        return suma(self.wektor(p), self.przesuniecie)

    def odwrotnie(self, p):
        q = suma(p, self.przesuniecie, -1.0)
        return tuple(sum(self.obrot[k][i] * q[k] for k in range(3)) for i in range(3))

    def przesuniety(self, v):
        return Uklad(self.obrot, suma(self.przesuniecie, v))

    def zloz(self, wewnetrzny):
        """Układ `wewnetrzny` opisany względem tego układu, wyrażony w układzie obudowy."""
        return Uklad(mnoz(self.obrot, wewnetrzny.obrot), self.punkt(wewnetrzny.przesuniecie))

    @property
    def prosty(self):
        """Czy osie elementu są równoległe do osi obudowy."""
        return all(min(abs(abs(x) - 1), abs(x)) < 1e-9 for w in self.obrot for x in w)


SWIAT = Uklad()


@dataclass(frozen=True)
class Bryla:
    """Prostopadłościan lub walec opisany w układzie własnym elementu."""

    nazwa: str
    rola: str
    od: tuple
    do: tuple
    uklad: Uklad = SWIAT
    ksztalt: str = "pudlo"
    os: int = 2
    barwa: str = "#808080"
    wlasciciel: str = ""
    promien: float = 0.0     # zaokrąglenie krawędzi równoległych do osi `os`
    granice: tuple = field(default=None, compare=False)

    def __post_init__(self):
        if self.granice is None:
            object.__setattr__(self, "granice", self._policz_granice())

    def naroza(self):
        return [self.uklad.punkt((x, y, z))
                for x in (self.od[0], self.do[0])
                for y in (self.od[1], self.do[1])
                for z in (self.od[2], self.do[2])]

    def _policz_granice(self):
        n = self.naroza()
        return (tuple(min(p[i] for p in n) for i in range(3)),
                tuple(max(p[i] for p in n) for i in range(3)))

    @property
    def dol(self):
        return self.granice[0]

    @property
    def gora(self):
        return self.granice[1]

    @property
    def wymiary(self):
        return tuple(self.do[i] - self.od[i] for i in range(3))

    def przesunieta(self, v):
        """Kopia przesunięta; granice przeliczane bez ponownego obracania naroży."""
        g = (suma(self.granice[0], v), suma(self.granice[1], v))
        return Bryla(self.nazwa, self.rola, self.od, self.do, self.uklad.przesuniety(v), self.ksztalt,
                     self.os, self.barwa, self.wlasciciel, self.promien, g)

    def powiekszona(self, d):
        return Bryla(self.nazwa, self.rola, tuple(x - d for x in self.od), tuple(x + d for x in self.do),
                     self.uklad, self.ksztalt, self.os, self.barwa, self.wlasciciel, self.promien)


def uklad_osi(poczatek, u, v, a):
    """Układ o osi z skierowanej wzdłuż `a`; kierunek `u` może zostać odwrócony, żeby nie powstało odbicie."""
    if iloczyn(wektorowy(u, v), a) < 0:
        u = tuple(-x for x in u)
    return Uklad(tuple((u[i], v[i], a[i]) for i in range(3)), tuple(poczatek))


def pudlo_swiata(od, do, nazwa="", rola="twarde", wlasciciel=""):
    return Bryla(nazwa, rola, tuple(od), tuple(do), wlasciciel=wlasciciel)


def _rozdzielone_osiowo(a, b, luz):
    return any(a.dol[i] >= b.gora[i] + luz - TOLERANCJA or b.dol[i] >= a.gora[i] + luz - TOLERANCJA
               for i in range(3))


def _rozdzielone_osia(a, b, os, luz):
    dl = math.sqrt(iloczyn(os, os))
    if dl < 1e-9:
        return False
    ra = [iloczyn(os, p) / dl for p in a.naroza()]
    rb = [iloczyn(os, p) / dl for p in b.naroza()]
    return min(ra) >= max(rb) + luz - TOLERANCJA or min(rb) >= max(ra) + luz - TOLERANCJA


def zderzenie(a, b, luz=0.0):
    """Czy bryły zachodzą na siebie bliżej niż `luz` (twierdzenie o osi rozdzielającej)."""
    if _rozdzielone_osiowo(a, b, luz):
        return False
    if a.uklad.prosty and b.uklad.prosty:
        return True
    osie_a = [a.uklad.wektor(o) for o in OSIE]
    osie_b = [b.uklad.wektor(o) for o in OSIE]
    krzyzowe = [wektorowy(u, v) for u in osie_a for v in osie_b]
    return not any(_rozdzielone_osia(a, b, os, luz) for os in osie_a + osie_b + krzyzowe)


def obejmij(bryly):
    """Wspólny prostopadłościan otaczający; None dla pustej listy."""
    bryly = list(bryly)
    if not bryly:
        return None
    return (tuple(min(b.dol[i] for b in bryly) for i in range(3)),
            tuple(max(b.gora[i] for b in bryly) for i in range(3)))


def sciana_dla_osi(os, tolerancja=1e-4):
    """Nazwa ściany, na którą wskazuje oś; None, gdy oś jest skośna o więcej niż ok. 0,8°."""
    for nazwa, normalna in SCIANY.items():
        if iloczyn(os, normalna) > 1 - tolerancja:
            return nazwa
    return None


def otoczka(punkty):
    """Otoczka wypukła punktów 2D (rzut bryły na widok edytora)."""
    p = sorted(set((round(x, 6), round(y, 6)) for x, y in punkty))
    if len(p) < 3:
        return p

    def polowa(kolejne):
        w = []
        for q in kolejne:
            while len(w) > 1 and ((w[-1][0] - w[-2][0]) * (q[1] - w[-2][1])
                                  - (w[-1][1] - w[-2][1]) * (q[0] - w[-2][0])) <= 0:
                w.pop()
            w.append(q)
        return w[:-1]

    return polowa(p) + polowa(reversed(p))
