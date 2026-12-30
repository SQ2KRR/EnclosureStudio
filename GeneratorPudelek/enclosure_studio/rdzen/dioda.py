"""Dioda z płytki widoczna przez pokrywę: prześwit, światłowód albo okienko.

Sąsiednie diody tworzą jedną grupę: mają wspólną tulejkę, a w niej
przegrodę, żeby kolory się nie mieszały. Tulejka zwisa z pokrywy i kończy
się nad najwyższym elementem pod nią, więc elektronika zostaje w korpusie,
a pokrywę zdejmuje się bez odłączania czegokolwiek.

Zero osi leży na czubku diody, a oś biegnie do pokrywy.
"""

import math
from dataclasses import dataclass

from . import pismo, styk
from .ksztalty import DODAJ, OTWOR, Ksztalt, obrecz, pryzmat, pudlo, walec
from .przestrzen import SWIAT, Uklad, pudlo_swiata, uklad_osi, wektorowy, zderzenie
from enclosure_studio.jezyk import T, znak

TRYBY = ("przeswit", "swiatlowod", "okienko")
DOMYSLNE = {"przeswit_gr": 0.6, "pret": "filament", "pret_sr": 2.4, "okno_szer": 3.0, "okno_dl": 0.0, "wkladka": True, "wkladka_gr": 1.0,
            "przegroda": True, "znak": "brak", "znak_tekst": "", "znak_wys": 4.5}
PRETY = {"filament": T("Filament 1,75 mm"), "drukowany": T("Drukowany pręt"), "pusty": T("Pusty tunel")}
ZNAKI = {"brak": T("Bez znaku"), "blyskawica": T("Błyskawica"), "bateria": T("Bateria"), "tekst": T("Napis")}
BARWY = {"nieznana": T("Nie wiem"), "jasna": T("Jasny"), "ciemna": T("Ciemny")}
FILAMENT = 1.75
ZASIEG_GRUPY = 5.0           # dalsze diody dostają osobne światła
PRZERWA = 0.5                # tyle zostaje między diodą a tulejką
PRZERWA_PRETA = 0.7
NAD_ELEMENTEM = 0.4
SCIANKA, PRZEGRODA = 1.2, 0.8
NAJKROTSZA_TULEJKA = 1.0
STOPIEN = 0.8                # brzeg, na którym leży wkładka, głowa pręta albo koniec filamentu
LUZ_WKLADKI = 0.1
OD_SCIANKI = 0.25
DALEKO, DALEKO_BEZ_TULEJKI = 12.0, 4.0      # dalej światło się rozlewa i prześwit jest słaby; tulejka trochę je prowadzi


@dataclass(frozen=True)
class Grupa:
    zlacza: tuple
    tryb: str
    q: dict
    uklad: Uklad
    a: tuple                 # położenia diod wzdłuż osi grupy
    wew: float               # lico pokrywy od środka i z zewnątrz, licząc od czubka diody
    zew: float
    dol: float               # dolny koniec tulejki; równy `wew`, gdy jej nie ma
    komory: tuple            # prostokąty światła, po jednym na diodę albo jeden wspólny
    obrys: tuple             # prostokąt zajęty na licu pokrywy, w układzie obudowy

    @property
    def element(self):
        return self.zlacza[0].element

    @property
    def nazwa(self):
        return self.zlacza[0].nazwa if len(self.zlacza) == 1 else self.zlacza[0].nazwa + T(" i ") + self.zlacza[-1].nazwa.rsplit(' ', 1)[-1]

    @property
    def tulejka(self):
        return self.wew - self.dol >= NAJKROTSZA_TULEJKA


def ustawienia(z):
    return {**DOMYSLNE, **z.ustawienia.get("dioda", {})}


def wystepuje(z):
    return z.sygnal == "dioda" and z.tryb in TRYBY


# ------------------------------------------------------------------ grupy i ich wymiary

def _na_grupy(zlacza):
    """Diody jednego elementu o tych samych ustawieniach, stojące blisko siebie na jednej linii."""
    wynik = []
    for z in zlacza:
        q = {k: v for k, v in ustawienia(z).items() if k != "znak_tekst"}
        for g in wynik:
            if g[0].element == z.element and g[0].tryb == z.tryb and q == {k: v for k, v in ustawienia(g[0]).items() if k != "znak_tekst"} \
                    and min(math.dist(z.punkt, x.punkt) for x in g) <= ZASIEG_GRUPY and _na_linii(g + [z]):
                g.append(z)
                break
        else:
            wynik.append([z])
    return wynik


def _na_linii(zlacza):
    p, q = zlacza[0].punkt, zlacza[-1].punkt
    dx, dy = q[0] - p[0], q[1] - p[1]
    dl = math.hypot(dx, dy)
    return dl > 0.1 and all(abs((z.punkt[0] - p[0]) * dy - (z.punkt[1] - p[1]) * dx) / dl < 0.3 for z in zlacza)


def _uklad(zlacza):
    """Oś x układu biegnie przez diody; początek leży na środku grupy, na wysokości najwyższej diody."""
    a, b = zlacza[0], zlacza[-1]
    srodek = ((a.punkt[0] + b.punkt[0]) / 2, (a.punkt[1] + b.punkt[1]) / 2, max(z.punkt[2] for z in zlacza))
    dl = math.dist(a.punkt[:2], b.punkt[:2])
    u = ((b.punkt[0] - a.punkt[0]) / dl, (b.punkt[1] - a.punkt[1]) / dl, 0.0) if dl > 0.1 else a.szerokosc
    return uklad_osi(srodek, u, wektorowy((0.0, 0.0, 1.0), u), (0.0, 0.0, 1.0))


def grupy(plan):
    zlacza = [z for z in plan.zlacza() if wystepuje(z) and z.sciana == "pokrywa"]
    return [_grupa(plan, tuple(g)) for g in _na_grupy(zlacza)]


def _grupa(plan, zlacza):
    p, u, q = plan.p, _uklad(zlacza), ustawienia(zlacza[0])
    wew = plan.wnetrze.h - u.przesuniecie[2]
    a = tuple(sorted(u.odwrotnie(z.punkt)[0] for z in zlacza))
    komory = tuple(_komory(p, zlacza[0].tryb, q, a, _wnetrze_lokalnie(plan, u)))
    g = Grupa(zlacza, zlacza[0].tryb, q, u, a, wew, wew + p["pokrywa"], wew, komory, ())
    dol = _dol_tulejki(plan, g)
    return Grupa(**{**g.__dict__, "dol": dol, "obrys": _w_swiecie(u, _na_licu(p, g))})


def _wnetrze_lokalnie(plan, u):
    """Granice wnętrza w układzie grupy; przy skośnie ustawionej płytce bez ograniczenia, bo pilnują tego bryły."""
    if not u.prosty:
        return -1e3, -1e3, 1e3, 1e3
    w = plan.wnetrze
    a, b = u.odwrotnie((w.x0, w.y0, 0)), u.odwrotnie((w.x1, w.y1, 0))
    return tuple(min(a[i], b[i]) + OD_SCIANKI for i in range(2)) + tuple(max(a[i], b[i]) - OD_SCIANKI for i in range(2))


def _promien_otworu(p, q):
    """Otwór na pręt razem z luzem dobranym na próbniku."""
    srednica = {"filament": FILAMENT, "pusty": 2.0}.get(q["pret"], q["pret_sr"])
    return srednica / 2 + (0.0 if q["pret"] == "pusty" else p["luz_swiatlowodu"]) + p["kompensacja_otworow"] / 2


def _komory(p, tryb, q, a, wnetrze):
    """Prostokąty, którymi biegnie światło; bez przegrody jest jeden wspólny."""
    if tryb == "swiatlowod":
        r = _promien_otworu(p, q)
        return [(x - r, -r, x + r, r) for x in a]
    s = q["okno_szer"] / 2
    x0, x1 = a[0] - s, a[-1] + s
    if q["okno_dl"] > x1 - x0:
        x0, x1 = (x0 + x1 - q["okno_dl"]) / 2, (x0 + x1 + q["okno_dl"]) / 2
    x0, y0, x1, y1 = max(x0, wnetrze[0]), max(-s, wnetrze[1]), min(x1, wnetrze[2]), min(s, wnetrze[3])
    podzial = [(u + v) / 2 for u, v in zip(a, a[1:])] if q["przegroda"] else []
    lewe, prawe = [x0] + [x + PRZEGRODA / 2 for x in podzial], [x - PRZEGRODA / 2 for x in podzial] + [x1]
    return [(u, y0, v, y1) for u, v in zip(lewe, prawe)]


def _obejmij(prostokaty, zapas=0.0):
    return (min(k[0] for k in prostokaty) - zapas, min(k[1] for k in prostokaty) - zapas,
            max(k[2] for k in prostokaty) + zapas, max(k[3] for k in prostokaty) + zapas)


def _na_licu(p, g):
    """Zarys zajęty na wierzchu pokrywy: prześwit, okienko z wkładką albo głowa pręta."""
    zapas = STOPIEN + LUZ_WKLADKI if g.tryb == "okienko" and g.q["wkladka"] or g.tryb == "swiatlowod" and g.q["pret"] == "drukowany" else 0.0
    return _obejmij(g.komory, zapas)


def _w_swiecie(u, prostokat, z0=0.0, z1=1.0):
    b = pudlo_swiata((prostokat[0], prostokat[1], z0), (prostokat[2], prostokat[3], z1))
    rogi = [u.punkt(n) for n in b.naroza()]
    return min(n[0] for n in rogi), min(n[1] for n in rogi), max(n[0] for n in rogi), max(n[1] for n in rogi)


def _obrys_tulejki(plan, g):
    x0, y0, x1, y1 = _obejmij(g.komory, SCIANKA)
    w = _wnetrze_lokalnie(plan, g.uklad)
    return max(x0, w[0]), max(y0, w[1]), min(x1, w[2]), min(y1, w[3])


def _dol_tulejki(plan, g):
    """Tulejka schodzi do diody, ale zatrzymuje się nad elementami, przewodami i słupkami, które ma po drodze."""
    if not _moze_miec_tulejke(plan.p):
        return g.wew
    x0, y0, x1, y1 = _w_swiecie(g.uklad, _obrys_tulejki(plan, g))
    slup, z0 = pudlo_swiata((x0, y0, -1e3), (x1, y1, plan.wnetrze.h)), g.uklad.przesuniecie[2]
    pod_nia = [b for u in plan.umieszczone.values() for b in u.wewnetrzne()]
    pod_nia += [k.bryla() for k in plan.ksztalty if k.dzialanie == DODAJ and k.czesc != "pokrywa"]
    return min(max([PRZERWA] + [b.gora[2] - z0 + NAD_ELEMENTEM for b in pod_nia if zderzenie(b, slup)]), g.wew)


def zajete(u):
    """Prostokąty na pokrywie, których nie może zająć śruba ani wyświetlacz; bez planu, bo korzysta z nich układ."""
    for z in (z for z in u.zlacza if wystepuje(z) and z.sciana == "pokrywa"):
        q = ustawienia(z)
        r = (q["pret_sr"] / 2 + STOPIEN if q["pret"] == "drukowany" else 1.0) if z.tryb == "swiatlowod" else q["okno_szer"] / 2 + (STOPIEN if z.tryb == "okienko" else 0.0)
        yield z.punkt[0] - r - SCIANKA, z.punkt[1] - r - SCIANKA, z.punkt[0] + r + SCIANKA, z.punkt[1] + r + SCIANKA


# ------------------------------------------------------------------ kształty

def ksztalty(plan, g):
    wynik = {"przeswit": _przeswit, "swiatlowod": _swiatlowod, "okienko": _okienko}[g.tryb](plan.p, g)
    if g.tulejka:
        x0, y0, x1, y1 = _obrys_tulejki(plan, g)
        wynik.append(pudlo("pokrywa", DODAJ, x0, y0, x1, y1, g.dol, g.wew + 0.3, g.uklad, T("tulejka diody"), g.element, min(x1 - x0, y1 - y0) / 2))
    return wynik


def _od_dolu(g):
    return (g.dol if g.tulejka else g.wew) - 0.1


def _swiatlo(g, k, z0, z1, opis, r=0.6):
    return pudlo("pokrywa", OTWOR, *k, z0, z1, g.uklad, f"{opis}: {g.nazwa}", g.element, r)


def _przeswit(p, g):
    return [_swiatlo(g, k, _od_dolu(g), g.zew - g.q["przeswit_gr"], T("komora światła")) for k in g.komory]


def _okienko(p, g):
    if not g.q["wkladka"]:
        k = _obejmij(g.komory)
        r, faza = min(k[2] - k[0], k[3] - k[1]) / 2, min(0.6, p["pokrywa"] / 3)
        return [_swiatlo(g, q, _od_dolu(g), g.zew - faza - 0.6, T("komora światła")) for q in g.komory] + \
               [_swiatlo(g, k, g.zew - faza - 0.6, g.zew + 1, "okienko", r),
                pudlo("pokrywa", OTWOR, *k, g.zew - faza, g.zew + 0.001, g.uklad, f"faza: {g.nazwa}", g.element, r, faza)]
    gr, gniazdo, wkladka = g.q["wkladka_gr"], _obejmij(g.komory, STOPIEN + LUZ_WKLADKI), _obejmij(g.komory, STOPIEN)
    r = min(wkladka[2] - wkladka[0], wkladka[3] - wkladka[1]) / 2
    return [_swiatlo(g, k, _od_dolu(g), g.zew - gr + 0.1, T("komora światła")) for k in g.komory] + \
           [_swiatlo(g, gniazdo, g.zew - gr, g.zew + 1, T("gniazdo wkładki"), r + LUZ_WKLADKI),
            pudlo(f"wkladka_{g.zlacza[0].ident}_{g.element}", DODAJ, *wkladka, g.zew - gr, g.zew, g.uklad, T("wkładka okienka"), g.element, r)]


def _swiatlowod(p, g):
    q, r, e, wynik = g.q, _promien_otworu(p, g.q), g.element, []
    for x, z in zip(g.a, _wzdluz(g)):
        z_oporem = q["pret"] == "filament" and g.tulejka
        dol = g.dol + STOPIEN if z_oporem else _od_dolu(g)
        wynik.append(walec("pokrywa", OTWOR, x, 0, r, dol, g.zew + 1, g.uklad, T("otwór światłowodu: {0}").format(z.nazwa), e))
        if z_oporem:
            # Zwężenie zatrzymuje filament nad diodą, choćby klej puścił.
            wynik.append(walec("pokrywa", OTWOR, x, 0, r - 0.35, g.dol - 0.1, dol + 0.1, g.uklad, T("zwężenie: {0}").format(z.nazwa), e))
        if q["pret"] == "drukowany":
            wynik += _drukowany_pret(p, g, x, z)
    return wynik


def _wzdluz(g):
    return sorted(g.zlacza, key=lambda z: g.uklad.odwrotnie(z.punkt)[0])


def _drukowany_pret(p, g, x, z):
    """Pręt z głową: wkłada się go od zewnątrz, a głowa opiera się na stopniu i nie pozwala mu spaść na diodę."""
    r, czesc, glowa = g.q["pret_sr"] / 2, f"swiatlowod_{z.ident}_{g.element}", g.zew - STOPIEN
    return [walec("pokrywa", OTWOR, x, 0, r + STOPIEN + LUZ_WKLADKI, glowa, g.zew + 1, g.uklad, T("gniazdo głowy: {0}").format(z.nazwa), g.element),
            walec(czesc, DODAJ, x, 0, r + STOPIEN, glowa, g.zew, g.uklad, T("światłowód"), g.element),
            walec(czesc, DODAJ, x, 0, r, koniec_preta(g), glowa + 0.1, g.uklad, T("światłowód"), g.element)]


def koniec_preta(g):
    """Wysokość dolnego końca pręta nad diodą."""
    if g.q["pret"] == "filament" and g.tulejka:
        return g.dol + STOPIEN
    return max(PRZERWA_PRETA, g.dol if g.tulejka else 0.0)


def dlugosc_preta(g):
    """Długość do ucięcia, w dół do 0,1 mm: krótszy pręt można dokleić, dłuższy naciskałby diodę."""
    return math.floor((g.zew - koniec_preta(g)) * 10 + 1e-6) / 10


# ------------------------------------------------------------------ znak obok diody

def znaki(plan):
    """Kształty znaków i uwagi; znak stoi prosto względem obudowy, nawet gdy płytka jest obrócona."""
    wynik, uwagi = [], []
    for g in (g for g in plan.diody if g.q["znak"] != "brak"):
        szer, wys = _wymiar_znaku(g)
        if not szer:
            continue
        srodek = next((s for s in _miejsca(g, szer, wys) if _wolne(plan, g, s, szer, wys, wynik)), None)
        if srodek is None:
            uwagi.append(("ostrzezenie", g.element, T("{0}: obok nie ma miejsca na znak; zmniejsz go albo przesuń płytkę").format(g.nazwa)))
            continue
        gora = plan.wnetrze.h + plan.p["pokrywa"]
        gleb = min(plan.p["napis_gleb"], plan.p["pokrywa"] - 0.8)
        wynik += _rysunek_znaku(g, *srodek, szer, wys, gora - gleb, gora + 1)
    return wynik, uwagi


def _wymiar_znaku(g):
    h = g.q["znak_wys"]
    if g.q["znak"] == "tekst":
        tekst = g.q["znak_tekst"].strip()
        return (pismo.obrys(tekst, h)[0], h) if tekst else (0.0, h)
    return (0.6 * h, h) if g.q["znak"] == "blyskawica" else (1.45 * h, 0.75 * h)


def _miejsca(g, szer, wys):
    x0, y0, x1, y1 = g.obrys
    cx, cy, odstep = (x0 + x1) / 2, (y0 + y1) / 2, 1.2
    return ((cx, y0 - odstep - wys / 2), (cx, y1 + odstep + wys / 2), (x1 + odstep + szer / 2, cy), (x0 - odstep - szer / 2, cy))


def _wolne(plan, g, srodek, szer, wys, inne):
    x, y = srodek
    pole = (x - szer / 2 - 0.5, y - wys / 2 - 0.5, x + szer / 2 + 0.5, y + wys / 2 + 0.5)
    if not _na_plaskim(plan, pole):
        return False
    zajete_ = pismo.przeszkody(plan) + [(b.dol[0], b.dol[1], b.gora[0], b.gora[1]) for b in (k.bryla() for k in inne)]
    return not any(_zachodza(pole, q) for q in zajete_)


def _na_plaskim(plan, pole):
    """Czy prostokąt leży na płaskiej części pokrywy, przed fazą jej krawędzi."""
    w, d = plan.wnetrze, plan.pas - plan.krawedz_pokrywy
    return pole[0] >= w.x0 - d and pole[1] >= w.y0 - d and pole[2] <= w.x1 + d and pole[3] <= w.y1 + d


def _zachodza(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _rysunek_znaku(g, x, y, szer, wys, z0, z1):
    opis, e = f"znak: {g.nazwa}", g.element
    if g.q["znak"] == "tekst":
        return [Ksztalt("pokrywa", OTWOR, "tekst", (x, y, szer, wys, g.q["znak_tekst"].strip()), z0, z1, SWIAT, opis, e)]
    if g.q["znak"] == "blyskawica":
        zarys = ((0.30, 1.0), (0.0, 0.45), (0.24, 0.45), (0.12, 0.0), (0.60, 0.60), (0.34, 0.60), (0.54, 1.0))
        return [pryzmat("pokrywa", OTWOR, [(x - szer / 2 + a * wys, y - wys / 2 + b * wys) for a, b in zarys], z0, z1, SWIAT, opis, e)]
    x0, y0, x1, y1, kreska = x - szer / 2, y - wys / 2, x + szer / 2 - 0.9, y + wys / 2, 0.7
    # Dwie kreski naładowania zamiast pełnego wnętrza, bo cienkie ścianki między polami muszą mieć szerokość dyszy.
    pole, wewn = (x1 - x0 - 2 * kreska - 1.8) / 2, kreska + 0.6
    paski = [(x0 + wewn + n * (pole + 0.6), y0 + wewn, x0 + wewn + n * (pole + 0.6) + pole, y1 - wewn) for n in range(2)]
    return [obrecz("pokrywa", OTWOR, x0, y0, x1, y1, 0.5, kreska, z0, z1, SWIAT, opis, e),
            pudlo("pokrywa", OTWOR, x1 - 0.1, y - wys / 5, x1 + 0.9, y + wys / 5, z0, z1, SWIAT, opis, e)] + \
           [pudlo("pokrywa", OTWOR, *q, z0, z1, SWIAT, opis, e) for q in paski if q[3] - q[1] > 0.5]


# ------------------------------------------------------------------ kontrola i podpowiedzi

def zalecany(plan, wew):
    """(tryb, uzasadnienie) dla diody oddalonej od pokrywy o `wew`."""
    odleglosc = T("Do pokrywy jest {0:.1f} mm").format(wew).replace(".", znak())
    if wew > _daleko(_moze_miec_tulejke(plan.p)):
        return "swiatlowod", T("{0}, więc najlepiej widać diodę przez światłowód.").format(odleglosc)
    if plan.p["barwa_pokrywy"] == "jasna":
        return "przeswit", T("{0}, a pokrywa jest jasna: wystarczy prześwit, bez otworu.").format(odleglosc)
    return "okienko", T("{0}: dobrze widać diodę przez okienko. W jasnej pokrywie wystarczy prześwit.").format(odleglosc)


def _daleko(z_tulejka):
    return DALEKO if z_tulejka else DALEKO_BEZ_TULEJKI


def _moze_miec_tulejke(p):
    """Płaski spód leży na stole drukarki, a wsuwana pokrywa zahaczyłaby tulejką o elementy."""
    return not styk.z_wpustem(p) and p["rodzaj_pokrywy"] != "wsuwana"


def kontrola(plan):
    p = plan.p
    for z in plan.zlacza():
        if wystepuje(z) and z.sciana != "pokrywa":
            yield "blad", z.element, T("{0}: dioda nie jest zwrócona do pokrywy").format(z.nazwa)
    for i, g in enumerate(plan.diody):
        yield from ((poziom, g.element, f"{g.nazwa}: {tresc}") for poziom, tresc in (*_przeszkadza(plan, g), *_wymiary_drukowalne(p, g), *_uwagi(p, g)))
        inna = next((x for x in plan.diody[i + 1:] if _zachodza(g.obrys, x.obrys)), None)
        if inna:
            yield "blad", g.element, T("{0}: zachodzi na {1}; zmniejsz jedno z nich").format(g.nazwa, inna.nazwa)


def _przeszkadza(plan, g):
    z0, pominiete = g.uklad.przesuniecie[2], {(g.element, z.nazwa) for z in g.zlacza} | {(g.element, g.nazwa)}
    for z in g.zlacza:
        x, y, _ = z.punkt
        promien = pudlo_swiata((x - 0.4, y - 0.4, z0 + 0.3), (x + 0.4, y + 0.4, plan.wnetrze.h))
        zaslona = next((b for u in plan.umieszczone.values() for b in u.sztywne() if zderzenie(b, promien)), None)
        if zaslona:
            nazwa = plan.umieszczone[zaslona.wlasciciel].e["nazwa"]
            yield "blad", T("zasłania ją {0} ({1}); przesuń płytkę").format(nazwa, zaslona.nazwa)
            break
    if not _na_plaskim(plan, g.obrys):
        yield "blad", T("światło wychodzi na krawędź pokrywy; odsuń płytkę od ścianki")
    elif any(_zachodza(g.obrys, q) for q in pismo.przeszkody(plan, pominiete, bez_diod=True)):
        yield "blad", T("światło trafia w okno, śrubę, przycisk albo inny otwór pokrywy; przesuń płytkę")


def _wymiary_drukowalne(p, g):
    q = g.q
    if g.tryb != "swiatlowod" and any(min(k[2] - k[0], k[3] - k[1]) < 0.8 for k in g.komory):
        yield "blad", T("na światło zostaje mniej niż 0,8 mm; poszerz okienko, wyłącz przegrodę albo odsuń płytkę od ścianki")
    if g.tryb == "przeswit" and p["pokrywa"] - q["przeswit_gr"] < 0.4:
        yield "blad", T("prześwit jest tak gruby jak pokrywa")
    if g.tryb == "okienko" and q["wkladka"] and p["pokrywa"] - q["wkladka_gr"] < 0.8:
        yield "blad", T("pod wkładką zostaje {0:.1f} mm pokrywy; daj cieńszą wkładkę").format(p['pokrywa'] - q['wkladka_gr'])
    if g.tryb == "swiatlowod" and len(g.a) > 1:
        rozstaw = min(b - a for a, b in zip(g.a, g.a[1:]))
        r = _promien_otworu(p, q) + (STOPIEN + LUZ_WKLADKI if q["pret"] == "drukowany" else 0.0)
        if rozstaw - 2 * r < 0.4:
            yield "blad", T("diody są co {0:.1f} mm, a otwory potrzebują {1:.1f} mm; wybierz filament 1,75 mm albo okienko").format(rozstaw, 2 * r + 0.4)
    if g.tryb == "swiatlowod" and p["rodzaj_pokrywy"] == "wsuwana" and q["pret"] != "pusty":
        yield "blad", T("wsuwana pokrywa zahaczy światłowodem o elementy; wybierz prześwit albo okienko")


def _uwagi(p, g):
    if g.tryb == "przeswit":
        if p["barwa_pokrywy"] == "ciemna":
            yield "ostrzezenie", T("przez ciemny materiał prześwitu nie będzie widać; wybierz światłowód albo okienko")
        elif g.wew > _daleko(g.tulejka):
            yield "ostrzezenie", T("do pokrywy jest {0:.1f} mm i prześwit może być słaby; lepszy będzie światłowód").format(g.wew)
        elif p["barwa_pokrywy"] == "nieznana":
            yield "informacja", T("prześwit działa tylko w jasnym materiale; grubość dobierz na próbniku")
        return
    if g.tryb == "swiatlowod" and not g.tulejka and len(g.a) > 1 and g.q["pret"] == "pusty":
        yield "ostrzezenie", T("bez tulejki puste tunele zmieszają kolory sąsiednich diod")
    if p["uszczelnienie"]:
        otwarte = g.tryb == "okienko" and not g.q["wkladka"] or g.tryb == "swiatlowod" and g.q["pret"] == "pusty"
        yield ("ostrzezenie", T("otwarty otwór nie jest szczelny; wybierz prześwit albo wklej wkładkę")) if otwarte else ("informacja", T("szczelność zależy od wklejenia"))


def grupa_diody(plan, element, ident):
    return next((g for g in plan.diody if g.element == element and any(z.ident == ident for z in g.zlacza)), None)
