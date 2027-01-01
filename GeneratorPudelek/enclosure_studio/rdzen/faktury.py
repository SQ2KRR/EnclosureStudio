"""Faktury obudowy i opon na gałkach jako pola wysokości, niezależne od FreeCAD.

Algorytmy pochodzą z Surface Studio: molet i kratka mają jego dokładny profil
zęba (RGE i RKE), splot skośny jego macierz przeplotu, a skóra rozwija jego
lico bydlęce. Tutaj są zapisane na tablicach numpy, żeby cała ścianka
liczyła się w ułamku sekundy, a dodatek nie wymagał Surface Studio.

Każdy wzór dostaje współrzędne w milimetrach i oddaje wysokość od 0 do 1.
Podziałka jest wymiarem fizycznym: wzoru nigdy nie rozciągamy do ściany.
"""

import math
from dataclasses import dataclass

import numpy as np
from enclosure_studio.jezyk import T

KAT_ZEBA = 90.0              # kąt wierzchołkowy zęba moletu, jak w Surface Studio
KAT_POCHYLENIA = 30.0        # pochylenie rowków moletu rombowego od pionu
PIERWIASTEK3 = math.sqrt(3.0)
WYSOKOSC_KOSTKI = 0.75       # wysokość klocka jako część jego szerokości


@dataclass(frozen=True)
class Wzor:
    nazwa: str
    opis: str
    funkcja: object
    podzialka: float         # typowa, mm
    glebokosc: float         # typowa, mm
    zakres: tuple            # dopuszczalna podziałka, mm
    probki: int              # ile oczek siatki przypada na podziałkę
    szczegol: float          # najmniejszy istotny szczegół jako ułamek podziałki
    komorkowy: bool = False  # czy ma sens zostawianie tylko całych komórek


# ------------------------------------------------------------------ klocki

def glad(t):
    """Gładki próg 0…1 o zerowym nachyleniu na końcach."""
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _skrot(i, j, ziarno):
    """Powtarzalna liczba pseudolosowa 0…1 dla komórki (i, j); ta sama na każdym komputerze."""
    h = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + int(ziarno) * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def szum(x, y, ziarno):
    """Szum wartości 0…1 o oczku 1."""
    i, j = np.floor(x), np.floor(y)
    s, t = x - i, y - j
    s, t = s ** 3 * (s * (6 * s - 15) + 10), t ** 3 * (t * (6 * t - 15) + 10)     # gładkie do drugiej pochodnej
    a, b = _skrot(i, j, ziarno), _skrot(i + 1, j, ziarno)
    c, d = _skrot(i, j + 1, ziarno), _skrot(i + 1, j + 1, ziarno)
    return (a + (b - a) * s) * (1 - t) + (c + (d - c) * s) * t


def szum_warstwowy(x, y, ziarno, warstwy=3):
    """Suma kilku szumów o malejącym oczku; każda warstwa obrócona, żeby nie było widać siatki."""
    wynik, waga, suma = 0.0, 1.0, 0.0
    x, y = 0.8 * x + 0.6 * y, -0.6 * x + 0.8 * y      # kierunek siatki nie może iść wzdłuż ścianki
    for n in range(warstwy):
        wynik = wynik + waga * szum(x, y, ziarno + 17 * n)
        suma += waga
        waga *= 0.5
        x, y = 1.6 * x + 1.2 * y + 3.1, -1.2 * x + 1.6 * y + 7.7
    return wynik / suma


def _punkty_komorki(i, j, ziarno, rozrzut):
    return (i + 0.5 + rozrzut * (_skrot(i, j, ziarno) - 0.5), j + 0.5 + rozrzut * (_skrot(i, j, ziarno + 1) - 0.5))


def granice_komorek(x, y, ziarno, rozrzut=0.9, zaokraglenie=0.0):
    """Podział na nieregularne komórki: (odległość od granicy, wskaźniki komórki).

    Odległość liczymy do prawdziwej krawędzi, a nie jako różnicę dwóch
    najbliższych punktów, więc bruzdy mają wszędzie tę samą szerokość.
    `zaokraglenie` łączy krawędzie gładkim minimum: komórki tracą ostre naroża.
    """
    i0, j0 = np.floor(x), np.floor(y)
    najblizej, wx, wy = np.full(x.shape, 1e9), np.zeros(x.shape), np.zeros(x.shape)
    wi, wj = np.zeros(x.shape), np.zeros(x.shape)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            px, py = _punkty_komorki(i0 + di, j0 + dj, ziarno, rozrzut)
            d = (px - x) ** 2 + (py - y) ** 2
            blizej = d < najblizej
            najblizej = np.where(blizej, d, najblizej)
            wx, wy = np.where(blizej, px, wx), np.where(blizej, py, wy)
            wi, wj = np.where(blizej, i0 + di, wi), np.where(blizej, j0 + dj, wj)
    granica, suma = np.full(x.shape, 1e9), np.zeros(x.shape)
    for di in (-2, -1, 0, 1, 2):
        for dj in (-2, -1, 0, 1, 2):
            if not di and not dj:
                continue
            px, py = _punkty_komorki(wi + di, wj + dj, ziarno, rozrzut)
            nx, ny = px - wx, py - wy
            dl = np.maximum(np.hypot(nx, ny), 1e-9)
            d = ((wx + px) / 2 - x) * nx / dl + ((wy + py) / 2 - y) * ny / dl
            granica = np.minimum(granica, d)
            if zaokraglenie:
                suma += np.exp(-np.maximum(d, 0.0) / zaokraglenie)
    if zaokraglenie:
        granica = np.maximum(-zaokraglenie * np.log(suma), 0.0)
    return np.maximum(granica, 0.0), (wi, wj)


# ------------------------------------------------------------------ molet i kratka

def _zab(faza, bieg):
    """Profil zęba Surface Studio: proste boki i ścięty wierzchołek; `bieg` to część podziałki na jeden bok."""
    s = np.abs(faza - np.floor(faza) - 0.5) * 2.0       # 0 w środku zęba, 1 w dnie rowka
    return np.clip((1.0 - s) / (2.0 * bieg), 0.0, 1.0)


def _bieg(podzialka, glebokosc):
    """Bok zęba o stałym kącie: płytszy molet ma szersze, ścięte wierzchołki, jak po rolce."""
    return min(max(glebokosc * math.tan(math.radians(KAT_ZEBA / 2)) / podzialka, 0.05), 0.5)


def molet_rombowy(x, y, p):
    """RGE: dwie rodziny skośnych rowków, z których zostają wypukłe romby."""
    t, c, s = p["podzialka"], math.cos(math.radians(KAT_POCHYLENIA)), math.sin(math.radians(KAT_POCHYLENIA))
    bieg = _bieg(t, p["glebokosc"])
    return np.minimum(_zab((c * x + s * y) / t + 0.5, bieg), _zab((c * x - s * y) / t + 0.5, bieg))


def _srodki_rombow(x, y, p):
    t, c, s = p["podzialka"], math.cos(math.radians(KAT_POCHYLENIA)), math.sin(math.radians(KAT_POCHYLENIA))
    a, b = np.round((c * x + s * y) / t) * t, np.round((c * x - s * y) / t) * t
    return (a + b) / (2 * c), (a - b) / (2 * s)


def kratka(x, y, p):
    """RKE: rowki pionowe i poziome, z których zostają wypukłe kwadraty."""
    t = p["podzialka"]
    bieg = _bieg(t, p["glebokosc"])
    return np.minimum(_zab(x / t + 0.5, bieg), _zab(y / t + 0.5, bieg))


def _srodki_kratki(x, y, p):
    t = p["podzialka"]
    return np.round(x / t) * t, np.round(y / t) * t


def zebra_pionowe(x, y, p):
    """Zaokrąglone żebra pionowe rozdzielone rowkiem o jednej trzeciej podziałki."""
    s = np.abs(x / p["podzialka"] - np.round(x / p["podzialka"])) * 2.0     # 0 na grzbiecie, 1 w rowku
    return glad((0.86 - s) / 0.42)


# ------------------------------------------------------------------ bieżniki

def _garb(s):
    """Klocek o skośnych bokach: 0 w rowku, 1 na wierzchu; `s` to 0 w środku klocka i 1 w środku rowka."""
    return np.clip((0.80 - s) / 0.24, 0.0, 1.0)


def kostka_terenowa(x, y, p):
    """Klocki w rzędach przesuniętych o pół, jak na oponie terenowej."""
    t, h = p["podzialka"], WYSOKOSC_KOSTKI * p["podzialka"]
    rzad = np.round(y / h)
    u = x / t + 0.5 * np.mod(rzad, 2)
    # Rowek ma w obu kierunkach tę samą szerokość w milimetrach, choć klocek jest szerszy niż wyższy.
    w_bok, w_gore = np.abs(u - np.round(u)) * 2.0, 1.0 - (1.0 - np.abs(y / h - rzad) * 2.0) * WYSOKOSC_KOSTKI
    return np.minimum(_garb(w_bok), _garb(w_gore))


def _srodki_kostki(x, y, p):
    t, h = p["podzialka"], WYSOKOSC_KOSTKI * p["podzialka"]
    rzad = np.round(y / h)
    pol = 0.5 * np.mod(rzad, 2)
    return (np.round(x / t + pol) - pol) * t, rzad * h


def jodelka(x, y, p):
    """Ukośne żebra zmieniające kierunek co kilka podziałek; razem tworzą strzałki."""
    t, okres = p["podzialka"], 6.0 * p["podzialka"]
    zygzak = np.abs(y / okres - np.floor(y / okres) - 0.5) * okres
    s = (x + zygzak) / t
    return _garb(np.abs(s - np.round(s)) * 2.0)


def ukosne_zebra(x, y, p):
    """Proste żebra pod kątem 45°."""
    s = (x - y) / (p["podzialka"] * math.sqrt(2.0))
    return _garb(np.abs(s - np.round(s)) * 2.0)


# ------------------------------------------------------------------ plaster miodu

def _sasiedni_szesciokat(x, y, t):
    """Środek najbliższego oczka sieci sześciokątnej o rozstawie `t`."""
    w = t * PIERWIASTEK3
    ax, ay = np.round(x / t) * t, np.round(y / w) * w
    bx, by = (np.floor(x / t) + 0.5) * t, (np.floor(y / w) + 0.5) * w
    a = (x - ax) ** 2 + (y - ay) ** 2 <= (x - bx) ** 2 + (y - by) ** 2
    return np.where(a, ax, bx), np.where(a, ay, by)


def plaster_miodu(x, y, p):
    """Regularne sześciokąty o fazowanych krawędziach, rozdzielone równym rowkiem."""
    t = p["podzialka"]
    cx, cy = _sasiedni_szesciokat(x, y, t)
    dx, dy = np.abs(x - cx), np.abs(y - cy)
    do_krawedzi = t / 2 - np.maximum(dx, dx / 2 + dy * PIERWIASTEK3 / 2)
    rowek = 0.11 * t
    return np.clip((do_krawedzi - rowek / 2) / max(0.6 * p["glebokosc"], 0.06 * t), 0.0, 1.0)


def _srodki_plastra(x, y, p):
    return _sasiedni_szesciokat(x, y, p["podzialka"])


# ------------------------------------------------------------------ splot techniczny

def splot_techniczny(x, y, p):
    """Splot skośny 2/2 z płaskich pasm, jak tkanina węglowa: każde pasmo wychodzi nad dwa i chowa się pod dwa."""
    t = p["podzialka"]                       # szerokość jednego pasma
    u, v = x / t, y / t
    i, j = np.floor(u), np.floor(v)
    osnowa = np.mod(i - j, 4) < 2             # macierz splotu skośnego z Surface Studio
    # Położenie wzdłuż widocznego odcinka pasma (0…1 na dwóch skrzyżowaniach) i w poprzek pasma.
    poczatek_v = np.where(np.mod(i - j, 4) < 1, j - 1, j)
    poczatek_u = np.where(np.mod(i - j, 4) < 3, i, i - 1)
    wzdluz = np.where(osnowa, (v - poczatek_v) / 2, (u - poczatek_u) / 2)
    w_poprzek = np.abs(np.where(osnowa, u - i, v - j) - 0.5) * 2
    luk = 1.0 - np.abs(2 * wzdluz - 1) ** 2.6            # pasmo unosi się na środku i nurkuje na końcach
    brzeg = 1.0 - 0.55 * w_poprzek ** 7                  # sąsiednie pasma dzieli tylko płytka bruzda
    return np.clip((0.30 + 0.70 * luk) * brzeg, 0.0, 1.0)


# ------------------------------------------------------------------ skóra i ziarno

def skora_bydleca(x, y, p):
    """Lico skóry samochodowej: miękkie, nieregularne poduszki rozdzielone bruzdami o zmiennej głębokości.

    Od zwykłej siatki wielokątów odróżniają ją trzy rzeczy: zniekształcone
    współrzędne, zaokrąglone poduszki różnej wielkości oraz bruzdy, które
    miejscami zanikają i łączą poduszki. Wszystkie składniki są ciągłe,
    więc na styku bruzd nie powstają uskoki.
    """
    t, z = p["podzialka"], int(p.get("ziarno", 7))
    u, v = x / t, y / t
    u1 = u + 0.7 * (szum_warstwowy(u * 0.45, v * 0.45, z + 101, 2) - 0.5)
    v1 = v + 0.7 * (szum_warstwowy(u * 0.45 + 9.3, v * 0.45 + 4.1, z + 102, 2) - 0.5)
    d, wlasna = granice_komorek(u1, v1, z, 0.92, 0.055)
    poduszka = 1.0 - np.exp(-(d / 0.15) ** 1.5)
    glebokosc = 0.45 + 0.55 * glad(1.5 * szum_warstwowy(u * 0.9, v * 0.9, z + 6, 2) - 0.25)
    wysokosc = 0.80 + 0.20 * _skrot(wlasna[0], wlasna[1], z + 8)
    lico = 1.0 - glebokosc * (1.0 - poduszka * wysokosc)
    drobne, _ = granice_komorek(u1 * 2.9 + 5.2, v1 * 2.9 + 1.7, z + 11, 0.95, 0.06)
    zmarszczki = np.exp(-(drobne / 0.16) ** 1.3) * (0.3 + 0.7 * szum_warstwowy(u * 0.8, v * 0.8, z + 12, 2))
    return np.clip(lico - 0.13 * zmarszczki, 0.0, 1.0)


def drobne_ziarno(x, y, p):
    """Gęste ziarno jak na obudowach z formy po obróbce elektroiskrowej: ziarna różnej wielkości i wysokości."""
    t, z = p["podzialka"], int(p.get("ziarno", 7))
    u, v = x / t, y / t
    d, wlasna = granice_komorek(u, v, z + 21, 1.0, 0.07)
    ziarna = glad(d / 0.3) * (0.6 + 0.4 * _skrot(wlasna[0], wlasna[1], z + 22))
    return np.clip(0.85 * ziarna + 0.15 * szum(u * 2.1 + 3.3, v * 2.1 + 8.8, z + 23), 0.0, 1.0)


# ------------------------------------------------------------------ katalog

WZORY = {
    "molet_rombowy": Wzor(T("Molet rombowy"), T("Wypukłe romby po moletowaniu krzyżowym. Pewny chwyt na bokach."),
                          molet_rombowy, 2.0, 0.6, (1.0, 6.0), 12, 0.35, True),
    "kratka": Wzor(T("Kratka"), T("Wypukłe kwadraty w równych rzędach."), kratka, 2.4, 0.6, (1.0, 8.0), 12, 0.35, True),
    "skora_bydleca": Wzor(T("Skóra bydlęca"), T("Lico skóry jak w tapicerce samochodowej. Najlepsza na panel czołowy."),
                          skora_bydleca, 2.2, 0.35, (1.2, 6.0), 12, 0.22),
    "plaster_miodu": Wzor(T("Plaster miodu"), T("Regularne wypukłe sześciokąty z równym rowkiem."), plaster_miodu, 4.0, 0.6, (2.0, 12.0), 20, 0.11, True),
    "zebra_pionowe": Wzor(T("Żebra pionowe"), T("Zaokrąglone żebra od dołu do góry."), zebra_pionowe, 2.4, 0.7, (1.2, 8.0), 14, 0.35),
    "drobne_ziarno": Wzor(T("Drobne ziarno"), T("Równy mat jak na obudowach z formy; ukrywa warstwy druku."),
                          drobne_ziarno, 1.1, 0.25, (0.7, 3.0), 7, 0.4),
    "splot_techniczny": Wzor(T("Splot techniczny"), T("Płaskie pasma w splocie skośnym, jak tkanina węglowa."),
                             splot_techniczny, 2.6, 0.45, (1.4, 8.0), 14, 0.25),
    "kostka_terenowa": Wzor(T("Kostka terenowa"), T("Klocki jak na oponie terenowej, w rzędach przesuniętych o pół."), kostka_terenowa, 6.0, 0.8, (3.0, 16.0), 22, 0.2, True),
    "jodelka": Wzor(T("Jodełka"), T("Skośne żebra ułożone w strzałki, jak bieżnik traktora."), jodelka, 4.0, 0.7, (2.0, 12.0), 16, 0.2),
    "ukosne_zebra": Wzor(T("Ukośne żebra"), T("Równe żebra pod kątem 45°."), ukosne_zebra, 3.0, 0.7, (1.6, 10.0), 14, 0.2),
}
_SRODKI = {"molet_rombowy": _srodki_rombow, "kratka": _srodki_kratki, "plaster_miodu": _srodki_plastra, "kostka_terenowa": _srodki_kostki}


def wysokosci(kod, x, y, parametry):
    """Wysokość 0…1 w punktach (x, y) podanych w milimetrach."""
    return WZORY[kod].funkcja(np.asarray(x, dtype=float), np.asarray(y, dtype=float), parametry)


def srodki_komorek(kod, x, y, parametry):
    """Środek komórki, do której należy punkt; tylko dla wzorów złożonych z osobnych pól."""
    return _SRODKI[kod](np.asarray(x, dtype=float), np.asarray(y, dtype=float), parametry)


def sasiedztwo(kod, podzialka):
    """(wektory sieci komórek, najmniejsze kępy) — kępa to pola, które muszą wystąpić razem, żeby wzór nie wyglądał na urwany."""
    t, c, s = podzialka, math.cos(math.radians(KAT_POCHYLENIA)), math.sin(math.radians(KAT_POCHYLENIA))
    if kod == "plaster_miodu":
        return ((t, 0.0), (t / 2, t * PIERWIASTEK3 / 2)), (((0, 0), (1, 0), (0, 1)), ((1, 0), (0, 1), (1, 1)))
    if kod == "kostka_terenowa":
        return ((t, 0.0), (t / 2, t * WYSOKOSC_KOSTKI)), (((0, 0), (1, 0), (0, 1)), ((1, 0), (0, 1), (1, 1)))
    if kod == "molet_rombowy":
        # Romb styka się bokami tylko po skosie, więc kępą są trzy pola z dwóch sąsiednich rzędów; inaczej znikałyby naroża.
        kwadrat = ((0, 0), (1, 0), (0, 1), (1, 1))
        return ((t / (2 * c), t / (2 * s)), (t / (2 * c), -t / (2 * s))), tuple(tuple(q for q in kwadrat if q != bez) for bez in kwadrat)
    return ((t, 0.0), (0.0, t)), (((0, 0), (1, 0), (0, 1), (1, 1)),)


def promien_komorki(kod, podzialka):
    """Promień koła opisanego na komórce, potrzebny do sprawdzenia, czy mieści się w całości."""
    if kod == "molet_rombowy":
        kat = math.radians(KAT_POCHYLENIA)
        return podzialka / (2 * math.sin(kat))
    if kod == "kostka_terenowa":
        return math.hypot(podzialka, podzialka * WYSOKOSC_KOSTKI) / 2
    return podzialka / math.sqrt(2) if kod == "kratka" else podzialka / PIERWIASTEK3


def cieniowanie(wys, krok, swiatlo=(-0.55, 0.62, 0.56)):
    """Obraz 0…1 oświetlonego reliefu: tym samym rachunkiem rysujemy miniatury i podgląd na planszy."""
    dy, dx = np.gradient(wys, krok)
    dl = np.sqrt(dx * dx + dy * dy + 1.0)
    n = math.sqrt(sum(s * s for s in swiatlo))
    jasnosc = (-dx * swiatlo[0] - dy * swiatlo[1] + swiatlo[2]) / (dl * n)
    return np.clip(jasnosc, 0.0, 1.0)
