"""Numery na rysunku złożeniowym: wspólna lista pozycji i kółka ustawione tak, żeby linie się nie krzyżowały."""

from dataclasses import dataclass, field

PRZY_GORZE, PRZY_DOLE = "gora", "dol"


@dataclass
class Pozycja:
    numer: int
    nazwa: str
    material: str
    klucze: list = field(default_factory=list)

    @property
    def ile(self):
        return len(self.klucze)


def pozycje(czesci):
    """Jednakowe części dostają jeden numer; `czesci` to [(klucz, nazwa, materiał)] w kolejności listy."""
    wynik = {}
    for klucz, nazwa, material in czesci:
        wynik.setdefault((nazwa, material), Pozycja(len(wynik) + 1, nazwa, material)).klucze.append(klucz)
    return list(wynik.values())


def rozmiesc(zasiegi, szer, wys, odstep):
    """{klucz: (strona, x kółka, (x, y) końca linii)}.

    `zasiegi` to {klucz: (najwyższy punkt, najniższy punkt)} na obrazku o osi y w górę. Kółka stoją
    w dwóch rzędach, nad i pod rysunkiem, w tej samej kolejności co ich części, więc linie się nie krzyżują.
    """
    strony = {PRZY_GORZE: [], PRZY_DOLE: []}
    miesci_sie = max(int(szer / odstep), 1)
    # Części blisko brzegu wybierają pierwsze; dopiero gdy rząd się zapełni, reszta idzie do drugiego.
    for klucz, (gorny, dolny) in sorted(zasiegi.items(), key=lambda q: min(wys - q[1][0][1], q[1][1][1])):
        blizej = PRZY_GORZE if wys - gorny[1] <= dolny[1] else PRZY_DOLE
        dalej = PRZY_DOLE if blizej == PRZY_GORZE else PRZY_GORZE
        strona = blizej if len(strony[blizej]) < miesci_sie else dalej
        strony[strona].append((klucz, gorny if strona == PRZY_GORZE else dolny))
    wynik = {}
    for strona, lista in strony.items():
        lista.sort(key=lambda q: q[1][0])
        for (klucz, koniec), x in zip(lista, rozsun([q[1][0] for q in lista], odstep, szer)):
            wynik[klucz] = strona, x, koniec
    return wynik


def rozsun(xs, odstep, szer):
    """Rosnące położenia możliwie blisko `xs`, z odstępem co najmniej `odstep`, w granicach 0–szer."""
    if not xs:
        return []
    odstep = min(odstep, szer / len(xs))
    wynik = []
    for x in xs:
        wynik.append(max(x, wynik[-1] + odstep if wynik else odstep / 2))
    granica = szer - odstep / 2
    for i in range(len(wynik) - 1, -1, -1):
        wynik[i] = min(wynik[i], granica)
        granica = wynik[i] - odstep
    return wynik
