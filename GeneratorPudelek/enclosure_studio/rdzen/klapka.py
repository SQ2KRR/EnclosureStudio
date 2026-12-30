"""Szczelny przycisk: elastyczna klapka z TPU wciśnięta w otwór pokrywy.

Jedna część zastępuje sztywny przycisk z pierścieniem. Kołnierz leży na
pokrywie, rurka wypełnia otwór, a zadzior od środka nie pozwala jej wypaść.
Cienka błona ugina się pod palcem i przesuwa trzpień do mikroprzycisku, więc
nic się nie ślizga w otworze i nie ma szczeliny, którą weszłaby woda.

Dwa mikroprzyciski tuż obok siebie dostają wspólną klapkę z dwoma trzpieniami.
Drukuje się ją licem na stole, bez podpór. Zero osi leży na czubku mikroprzycisku.
"""

import math

from .ksztalty import DODAJ, OTWOR, obrecz, pudlo, walec
from .przestrzen import iloczyn
from enclosure_studio.jezyk import T

BLONA = 0.6                  # trzy warstwy: cieńsza bywa dziurawa, grubsza wymaga za dużej siły
KOLNIERZ_GR, KOLNIERZ = 1.2, 1.6
SCIANKA_RURKI, WCISK = 1.0, 0.1
ZADZIOR, ZADZIOR_WYS = 0.35, 0.8
WOLNY, NAJMNIEJ_WOLNY = 4.6, 3.4      # promień błony; przy mniejszym przycisk jest za twardy
R_SZYJKI, R_TRZPIENIA, NAJGRUBSZY = 1.25, 2.0, 2.8      # cienka szyjka mięknie w zgięciu, grubszy trzpień się nie wygina
KROTKI = 10.0
# Szacunek z wyboczenia pręta z TPU 95A (ok. 40 MPa) naciskanego siłą 4 N: najdłuższy trzpień to 4,4·r².
SMUKLOSC = 4.4
LUZ_SPOCZYNKOWY = 0.3
POD_ZADZIOREM = 0.5
RAZEM = 2 * (WOLNY + SCIANKA_RURKI + KOLNIERZ) + 0.6      # bliżej siebie osobne kołnierze by się nie zmieściły
RODZAJ = "klapka"


def wystepuje(p, z):
    return bool(p["uszczelki_pokrywy"] and z.rodzaj == "dostep" and z.tryb == "przycisk" and z.sciana == "pokrywa" and not z.sygnal and z.ustawienia.get("uszczelka", {}).get("rodzaj") != "brak")


def grupa(p, z, zlacza):
    """Mikroprzyciski tego samego elementu, które muszą dostać jedną klapkę; pierwszy z nich ją buduje."""
    razem = [z]
    for inny in sorted((q for q in zlacza if q.element == z.element and q.ident != z.ident and wystepuje(p, q)), key=lambda q: _odstep(z, q)):
        if any(_odstep(inny, q) < RAZEM for q in razem):
            razem.append(inny)
    return sorted(razem, key=lambda q: q.ident)


def _odstep(a, b):
    return math.dist(a.punkt[:2], b.punkt[:2])


def zasieg(wolny=WOLNY):
    return wolny + SCIANKA_RURKI + KOLNIERZ


def nazwa_czesci(z):
    return f"klapka_{z.ident}_{z.element}"


def brak(wew):
    """O ile podnieść pokrywę, żeby zadzior nie oparł się o mikroprzycisk."""
    return max(round(ZADZIOR_WYS + POD_ZADZIOREM - wew + 0.049, 1), 0.0) if wew < ZADZIOR_WYS + POD_ZADZIOREM - 1e-6 else 0.0


def ksztalty(p, z, zlacza, wew, zew, u, miejsce):
    """(kształty, uwagi) wspólnej klapki; `miejsce` to odległość osi od najbliższej ścianki korpusu."""
    razem = grupa(p, z, zlacza)
    if razem[0].ident != z.ident:
        return [], []
    if brak(wew):
        return [], [("blad", T("{0}: brakuje {1:.1f} mm wysokości na szczelną klapkę; zwiększ luz pod pokrywą").format(z.nazwa, brak(wew)))]
    wolny = min(WOLNY, miejsce - SCIANKA_RURKI - ZADZIOR - 0.25)
    if wolny < NAJMNIEJ_WOLNY - 1e-6:
        return [], [("blad", T("{0}: do ścianki jest {1:.1f} mm, a szczelna klapka potrzebuje {2:.1f} mm; odsuń płytkę od ścianki albo wybierz przy tym przycisku „Bez uszczelki”").format(z.nazwa, miejsce, NAJMNIEJ_WOLNY + SCIANKA_RURKI + ZADZIOR + 0.25))]
    punkty = [_lokalnie(z, q) for q in razem]
    dlugosc = zew - LUZ_SPOCZYNKOWY - min(q[2] for q in punkty)
    r = _promien_trzpienia(punkty, wolny, dlugosc)
    uwagi = [("ostrzezenie", T("{0}: trzpień klapki ma {1:.0f} mm i może się wygiąć zamiast nacisnąć; podnieś płytkę bliżej pokrywy").format(z.nazwa, dlugosc))] if dlugosc > SMUKLOSC * r * r else []
    return _w_pokrywie(p, z, punkty, wolny, wew, zew, u) + _czesc(z, punkty, wolny, r, wew, zew, u), uwagi


def _promien_trzpienia(punkty, wolny, dlugosc):
    """Długi trzpień jest grubszy, o ile obok nie ma drugiego."""
    if dlugosc <= KROTKI:
        return R_TRZPIENIA
    do_sasiada = min((math.dist(a[:2], b[:2]) for i, a in enumerate(punkty) for b in punkty[i + 1:]), default=99.0)
    return max(min(NAJGRUBSZY, wolny - 0.8, do_sasiada / 2 - 0.4), R_TRZPIENIA)


def _lokalnie(z, q):
    d = [a - b for a, b in zip(q.punkt, z.punkt)]
    return iloczyn(d, z.szerokosc), iloczyn(d, z.wysokosc), iloczyn(d, z.os)


def _obrys(punkty, r):
    """Zaokrąglony prostokąt o promieniu `r` wokół wszystkich trzpieni."""
    xs, ys = [q[0] for q in punkty], [q[1] for q in punkty]
    return min(xs) - r, min(ys) - r, max(xs) + r, max(ys) + r


def _w_pokrywie(p, z, punkty, wolny, wew, zew, u):
    r = wolny + SCIANKA_RURKI - WCISK + p["kompensacja_otworow"] / 2
    return [pudlo("pokrywa", OTWOR, *_obrys(punkty, r), wew - 0.5, zew + 0.5, u, z.nazwa, z.element, r=r)]


def _czesc(z, punkty, wolny, r, wew, zew, u):
    czesc, e, lico, rurka = nazwa_czesci(z), z.element, zew + KOLNIERZ_GR, wolny + SCIANKA_RURKI
    kolnierz, spod = zasieg(wolny), lico - BLONA
    wynik = [pudlo(czesc, DODAJ, *_obrys(punkty, kolnierz), spod, lico, u, "klapka", e, r=kolnierz),
             obrecz(czesc, DODAJ, *_obrys(punkty, kolnierz), kolnierz, SCIANKA_RURKI + KOLNIERZ, zew, spod + 0.01, u, "klapka", e),
             obrecz(czesc, DODAJ, *_obrys(punkty, rurka), rurka, SCIANKA_RURKI, wew - ZADZIOR_WYS, zew + 0.01, u, "klapka", e),
             obrecz(czesc, DODAJ, *_obrys(punkty, rurka + ZADZIOR), rurka + ZADZIOR, SCIANKA_RURKI + ZADZIOR, wew - ZADZIOR_WYS, wew - 0.05, u, T("zadzior klapki"), e)]
    for x, y, dz in punkty:
        stopa, stozek = dz + LUZ_SPOCZYNKOWY, spod - 0.6
        szeroki = stozek - (r - R_SZYJKI)
        wynik += [walec(czesc, DODAJ, x, y, R_SZYJKI, stozek - 0.01, spod + 0.01, u, T("trzpień klapki"), e),
                  walec(czesc, DODAJ, x, y, R_SZYJKI, stozek, szeroki, u, T("trzpień klapki"), e, r - R_SZYJKI),
                  walec(czesc, DODAJ, x, y, r, stopa, szeroki + 0.01, u, T("trzpień klapki"), e)]
    return wynik


def kontrola(plan, przeszkody):
    """Kołnierz klapki musi leżeć cały na płaskiej pokrywie."""
    p, w = plan.p, plan.wnetrze
    brzeg, zlacza = plan.pas - plan.krawedz_pokrywy - 0.4, plan.zlacza()
    klapki = [k for k in plan.ksztalty if k.opis == "klapka" and k.rodzaj == "pudlo"]
    nazwy = {(q.element, q.nazwa) for q in zlacza if wystepuje(p, q)}
    zajete = przeszkody(plan, nazwy) if klapki else []
    for i, k in enumerate(klapki):
        b = k.bryla()
        z = next(q for q in zlacza if nazwa_czesci(q) == k.czesc)
        poza = max(w.x0 - brzeg - b.dol[0], b.gora[0] - w.x1 - brzeg, w.y0 - brzeg - b.dol[1], b.gora[1] - w.y1 - brzeg)
        if poza > 0.05:
            yield "blad", k.wlasciciel, T("{0}: kołnierz szczelnej klapki wystaje {1:.1f} mm poza pokrywę; odsuń płytkę od ścianki").format(z.nazwa, poza)
        inne = [(c.dol[0], c.dol[1], c.gora[0], c.gora[1]) for c in (m.bryla() for m in klapki[i + 1:])]
        if any(x0 < b.gora[0] + 0.3 and x1 > b.dol[0] - 0.3 and y0 < b.gora[1] + 0.3 and y1 > b.dol[1] - 0.3 for x0, y0, x1, y1 in zajete + inne):
            yield "blad", k.wlasciciel, T("{0}: szczelna klapka zachodzi na okno, śrubę albo inny otwór pokrywy; przesuń płytkę albo wybierz przy tym przycisku „Bez uszczelki”").format(z.nazwa)
