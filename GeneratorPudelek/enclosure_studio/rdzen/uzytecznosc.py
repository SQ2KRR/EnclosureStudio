"""Kontrola użyteczności: czy gotową obudowę da się podłączyć, złożyć i obsłużyć.

Kontrola geometrii mówi, że nic na siebie nie zachodzi. To za mało: w pierwszym
wydruku wszystko się mieściło, a wtyczka i tak wchodziła skosem, bo gniazdo
leżało 7 mm pod osią dławika. Tutaj sprawdzamy ruchy i miejsce na ręce:
wtyczkę, zgięcie przewodu, klucz, wkrętak i antenę.
"""

import math
from dataclasses import dataclass

from . import gniazdo_anteny, na_wprost, wyprowadzenia
from .ksztalty import DODAJ
from .przestrzen import BOCZNE, SWIAT, Bryla, uklad_osi, zderzenie
from .wnetrze import sciany_zderzenia

GOTOWE, INFORMACJA, OSTRZEZENIE = "gotowe", "informacja", "ostrzezenie"
KROTNOSC_ZGIECIA = 3.0       # promień gięcia miękkiego przewodu względem jego średnicy
NAJDALEJ = 120.0
TRZON_WKRETAKA, DLUGOSC_TRZONU = 4.0, 75.0      # typowy PH1 × 75
PLYTKO = 12.0                # tak blisko brzegu wkrętak można lekko pochylić, więc ścianka nie przeszkadza
PALCE = 3.0                  # luz wokół nakrętki dławika na klucz
STALE_NA_ZEWNATRZ = ("ucho śruby", "ucho montażowe", "osłona złącza", "ramka okna", "ramka szybki", "pole anteny")


@dataclass(frozen=True)
class Ocena:
    poziom: str
    element: str
    tytul: str
    opis: str


def ocen(plan):
    """Lista ocen, także tych dobrych: użytkownik ma widzieć, co zostało sprawdzone."""
    wynik = []
    for kontrola in (_wtyczki, _w_srodku, _dlawiki, _anteny, _wkretak):
        wynik += kontrola(plan)
    return wynik


def _nazwa(plan, z):
    return f"{plan.umieszczone[z.element].e['nazwa']}: {z.nazwa}"


def _na_zewnatrz(plan, bez=""):
    return [(k.opis, k.bryla()) for k in plan.ksztalty if k.dzialanie == DODAJ and k.opis in STALE_NA_ZEWNATRZ and k.wlasciciel != (bez or None)]


# ------------------------------------------------------------------ wtyczki z zewnątrz

def _wtyczki(plan):
    """Wtyczka wkładana z zewnątrz: czy nic stałego nie stoi jej na drodze."""
    for z in plan.zlacza():
        if not z.otwarte or z.sciana not in BOCZNE or not z.wtyczka or z.rodzaj in ("dlawik", "sterowanie", gniazdo_anteny.RODZAJ):
            continue
        wtyczka = wyprowadzenia.obwiednia_wtyczki(z)
        zawada = next((opis for opis, b in _na_zewnatrz(plan, z.element) if zderzenie(wtyczka, b, -0.05)), None)
        if zawada:
            yield Ocena(OSTRZEZENIE, z.element, _nazwa(plan, z), f"wtyczka nie wejdzie do końca, bo zahacza o część „{zawada}”")
            continue
        bok, wys = (z.wtyczka.get(k, z.wtyczka.get("srednica")) for k in ("szer", "wys"))
        yield Ocena(GOTOWE, z.element, _nazwa(plan, z), f"wtyczka do {bok:g} × {wys:g} mm dochodzi do gniazda" if bok != wys else f"wtyczka do Ø{bok:g} mm dochodzi do gniazda")


# ------------------------------------------------------------------ wtyczki i przewody w środku

def _tunel(z, promien, od, do):
    return Bryla("droga", "serwis", (-promien[0], -promien[1], min(od, do)), (promien[0], promien[1], max(od, do)), uklad_osi(z.punkt, z.szerokosc, z.wysokosc, z.os))


def _wolna_droga(plan, z, promien, od, znak):
    """(długość wolnego tunelu od położenia `od` wzdłuż osi złącza, co go kończy)."""
    przeszkody = [(u.e["nazwa"], b) for u in plan.umieszczone.values() if u.id != z.element for b in u.sztywne()]
    przeszkody += [("ścianka", b) for n, b in sciany_zderzenia(plan.wnetrze).items() if n in BOCZNE]
    krok, d = 1.0, 0.0
    while d < NAJDALEJ:
        tunel = _tunel(z, promien, od + znak * d, od + znak * (d + krok))
        trafiona = next((nazwa for nazwa, b in przeszkody if zderzenie(tunel, b, -0.05)), None)
        if trafiona:
            return d, trafiona
        d += krok
    return NAJDALEJ, ""


def _w_srodku(plan):
    """Wtyczka używana wewnątrz potrzebuje miejsca na siebie i na zagięty przewód."""
    for z in plan.zlacza():
        if z.tryb != "wewnatrz" or not z.wtyczka:
            continue
        promien = tuple(z.wtyczka.get(k, z.wtyczka.get("srednica")) / 2 for k in ("szer", "wys"))
        od = max(z.wtyk_od_czola, 0.0) + 0.1
        miejsce, co = _wolna_droga(plan, z, promien, od, 1)
        trzeba = z.wtyk_od_czola + z.wtyczka["dlugosc"] - od
        if miejsce + 1.0 < trzeba:
            yield Ocena(OSTRZEZENIE, z.element, _nazwa(plan, z), f"wtyczka z zagiętym przewodem potrzebuje {trzeba:.0f} mm, a do „{co}” jest {miejsce:.0f} mm; odsuń płytkę albo użyj wtyczki kątowej")
        else:
            yield Ocena(GOTOWE, z.element, _nazwa(plan, z), f"wtyczka z zagiętym przewodem mieści się w środku; potrzebuje {trzeba:.0f} mm przed czołem gniazda")


# ------------------------------------------------------------------ dławiki

def _dlawiki(plan):
    pary = {d.element: g for g, d in na_wprost.pary(plan.zlacza())}
    for z in plan.zlacza():
        if z.rodzaj != "dlawik" or not z.otwarte or z.sciana not in BOCZNE:
            continue
        nakretka = Bryla("klucz", "serwis", *_kolo(z.panel["klucz"] / math.sqrt(3) + PALCE, z.wtyk_od_czola + 1.0, z.wtyk_od_czola + 20.0), uklad_osi(z.punkt, z.szerokosc, z.wysokosc, z.os))
        zawada = next((opis for opis, b in _na_zewnatrz(plan) if zderzenie(nakretka, b)), None)
        if zawada:
            yield Ocena(OSTRZEZENIE, z.element, _nazwa(plan, z), f"klucz {z.panel['klucz']:g} mm nie obejmie nakrętki, bo przeszkadza „{zawada}”")
        gniazdo = pary.get(z.element)
        if gniazdo is not None:
            if na_wprost.na_osi(gniazdo, z):
                yield Ocena(GOTOWE, z.element, _nazwa(plan, z), f"wtyczka przełożona przez dławik wchodzi prosto w {gniazdo.nazwa}")
            continue      # gniazdo obok osi zgłasza kontrola „przez dławik” z gotową poprawką
        yield _zgiecie(plan, z)


def _kolo(r, od, do):
    return (-r, -r, od), (r, r, do)


def _zgiecie(plan, z):
    """Przewód wchodzi prosto, a potem musi skręcić: potrzebuje promienia gięcia i połowy własnej grubości."""
    w = plan.umieszczone[z.element].postac.w
    kabel = (w.get("kabel_min", 5.0) + w.get("kabel_max", 10.0)) / 2
    tyl = -w.get("wsun", 2.0) - 0.1
    miejsce, co = _wolna_droga(plan, z, (kabel / 2, kabel / 2), tyl, -1)
    trzeba = KROTNOSC_ZGIECIA * kabel + kabel / 2
    if miejsce + 1.0 < trzeba:
        return Ocena(OSTRZEZENIE, z.element, _nazwa(plan, z), f"przewód Ø{kabel:g} mm potrzebuje za dławikiem ok. {trzeba:.0f} mm na zagięcie, a do „{co}” jest {miejsce:.0f} mm; przesuń dławik albo weź cieńszy przewód")
    return Ocena(GOTOWE, z.element, _nazwa(plan, z), f"za dławikiem jest miejsce na zagięcie przewodu Ø{kabel:g} mm")


# ------------------------------------------------------------------ anteny

def _anteny(plan):
    anteny = [z for z in plan.zlacza() if z.rodzaj == gniazdo_anteny.RODZAJ and z.otwarte]
    for z in anteny:
        bryla = _bryla_anteny(z)
        zawada = next((_nazwa(plan, q) for q in plan.zlacza() if q.element != z.element and q.otwarte and q.wtyczka and q.sciana in (*BOCZNE, "pokrywa")
                       and zderzenie(bryla, _bryla_anteny(q) if q in anteny else wyprowadzenia.obwiednia_wtyczki(q))), None)
        if zawada:
            yield Ocena(OSTRZEZENIE, z.element, _nazwa(plan, z), f"antena Ø{z.panel['antena_sr']:g} mm zasłania „{zawada}”; rozsuń je albo przenieś antenę na inną ściankę")
        else:
            yield Ocena(GOTOWE, z.element, _nazwa(plan, z), "antena wkręci się do oporu i niczego nie zasłania")
        yield from _sruby_przy_antenie(plan, z, bryla)
        yield from _polaczenie_anteny(plan, z)


def _bryla_anteny(z):
    q = z.panel
    r, od = q["antena_sr"] / 2, z.wtyk_od_czola + q["kolnierz_gr"]
    return Bryla("antena", "serwis", *_kolo(r, od, od + q["antena_dl"]), uklad_osi(z.punkt, z.szerokosc, z.wysokosc, z.os))


def _sruby_przy_antenie(plan, z, bryla):
    if z.sciana not in BOCZNE:
        return
    gora, r = plan.wnetrze.h + plan.p["pokrywa"], TRZON_WKRETAKA / 2
    if any(zderzenie(bryla, Bryla("wkrętak", "serwis", (x - r, y - r, gora), (x + r, y + r, gora + DLUGOSC_TRZONU), SWIAT)) for x, y in plan.sruby):
        yield Ocena(INFORMACJA, z.element, _nazwa(plan, z), "antena zasłania śrubę pokrywy; przed otwarciem obudowy wykręć antenę")


def _polaczenie_anteny(plan, z):
    """Przewód anteny kończy się w środku, więc gniazdo SMA płytki nie potrzebuje już własnego otworu."""
    for q in plan.zlacza():
        if q.rodzaj == "sma" and not q.panelowe and q.tryb != "wewnatrz":
            yield Ocena(INFORMACJA, q.element, _nazwa(plan, q), "przewód z gniazda anteny podłączysz w środku; ustaw przy tym złączu „Wtyczka w środku obudowy”, żeby program zostawił miejsce")


# ------------------------------------------------------------------ wkrętak

def _wkretak(plan):
    """Trzon wkrętaka ma dojść pionowo do każdego wkręta podzespołu, gdy pokrywa jest zdjęta."""
    for ident, m in plan.mocowania.items():
        u = plan.umieszczone[ident]
        # Wkręty wkręcane od spodu albo z boku przykręca się na stole, zanim część trafi do korpusu.
        pionowe = [w for w in m.wkrety if u.w_korpusie and w.uklad.wektor((0, 0, w.zwrot))[2] < -0.99]
        if not pionowe:
            continue
        zawady = {opis for w in pionowe for opis in [_przy_trzonie(plan, u, w)] if opis}
        if zawady:
            yield Ocena(OSTRZEZENIE, ident, f"{u.e['nazwa']}: wkręty", f"wkrętak nie dojdzie pionowo, bo przeszkadza {', '.join(sorted(zawady))}")
            continue
        if plan.rura:
            yield Ocena(GOTOWE, ident, f"{u.e['nazwa']}: wkręty", "wkrętak dochodzi do każdego wkręta, gdy szuflada albo sanki leżą na stole")
            continue
        glebokosc = max(plan.wnetrze.h - w.bryla_lba(0.0).gora[2] for w in pionowe)
        if glebokosc > DLUGOSC_TRZONU:
            yield Ocena(OSTRZEZENIE, ident, f"{u.e['nazwa']}: wkręty", f"łby leżą {glebokosc:.0f} mm pod brzegiem; potrzebny wkrętak z trzonem dłuższym niż {DLUGOSC_TRZONU:.0f} mm")
        else:
            yield Ocena(GOTOWE, ident, f"{u.e['nazwa']}: wkręty", "wkrętak dochodzi do każdego wkręta")


def _przy_trzonie(plan, u, w):
    leb, r = w.bryla_lba(0.0), TRZON_WKRETAKA / 2
    x, y = ((leb.dol[i] + leb.gora[i]) / 2 for i in range(2))
    q = plan.wnetrze
    # Szufladę rury skręca się na stole, więc ścianka nie zasłania dojścia.
    if not plan.rura and q.h - leb.gora[2] > PLYTKO and min(x - q.x0, q.x1 - x, y - q.y0, q.y1 - y) < r - 0.05:
        return "ścianka"
    trzon = Bryla("trzon", "serwis", (x - r, y - r, leb.gora[2] + 0.1), (x + r, y + r, leb.gora[2] + DLUGOSC_TRZONU), SWIAT)
    return next((f"„{b.nazwa}”" for b in u.sztywne() if b.rola not in ("plytka", "przelotowe") and zderzenie(trzon, b, -0.3)), "")


