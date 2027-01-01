"""Akumulator od elektronarzędzi na plecach pudełka, zlicowany z jego ściankami.

Akumulator wsuwa się w osobną, drukowaną komorę przykręconą pod dno. Komora ma
ten sam obrys co obudowa, więc razem wyglądają jak jedna bryła, a tył
akumulatora kończy się równo ze ścianką, od której się go wkłada.

Moduł liczy położenia. Bryły komory buduje `bryly.akumulator`.

Układ szyny: X w poprzek, Y od czoła szyny ku przyciskowi zwalniającemu,
Z od górnej płyty akumulatora ku obudowie.
"""

import math
from dataclasses import dataclass, field

from . import pancerz, pietra
from .ksztalty import DODAJ, OTWOR, pudlo, walec
from .przestrzen import BOCZNE, SCIANY, SWIAT, Uklad, pudlo_swiata, wektorowy, zderzenie
from enclosure_studio.jezyk import T

RODZAJ = "akumulator"
BRAK = "brak"
# Kafelek w panelu → (podzespół z biblioteki, wariant).
RODZAJE = {
    "dcb182": ("akumulator_dewalt_dcb182", "DCB182, 4 Ah", "DeWalt XR 18 V"),
    "pap20b3": ("akumulator_parkside_x20v", "PAP 20 B3, 4 Ah", "Parkside X20V"),
    "pap204a1": ("akumulator_parkside_x20v", "PAP 204 A1, 4 Ah", "Parkside Performance"),
}
TYPY = tuple({typ for typ, *_ in RODZAJE.values()})
STRONY = {"y+": T("Od tyłu"), "y-": T("Od przodu"), "x-": T("Z lewej"), "x+": T("Z prawej")}
STYLE = {"gladki": T("Gładka"), "rowki": T("Z rowkami")}
DNO_MIN, DNO_MAX = 3.0, 4.0      # cieńsze dno ugina się pod ciężarem akumulatora, a w grubszym śruba M3×10 trzyma za krótko

PLYTA = 10.0                     # grzbiet komory: mieści ząb blokady i kołnierz kasety ze stykami
LUZ_OBOK, POLICZEK = 1.0, 5.0    # wokół korpusu akumulatora, który prowadzi dopiero szyna
ZAPAS_SPODU = 0.5                # obudowa stoi na komorze, a nie na akumulatorze
POL_KASETY = 15.0                # w Parkside wchodzi między ramiona szyny odległe o 31,2 mm
NAD_KASETA = 5.0                 # część płyty pod kołnierzem kasety
ZA_CZUBKIEM = 44.0               # od czubka wsuwki do tylnego końca komory: wsuwka, klamra, zgięcie przewodu i ścianka
OKNO_OD, OKNO_DO = -32.8, -28.1  # okno na przewody, względem czubka wsuwki
OKNO_POL = 13.0
DL_CHWYTU = 26.0                 # wycięcie na palce; krótkie, żeby pod nim zostało grube ramię policzka
WYS_PRZEWODOW = 9.0              # tyle potrzebuje przewód, żeby skręcić nad dnem
SRUBA = "sruba_m3x10"
ODSTEP_LBA = 0.6
BRZEG_SRUBY = 3.4                # materiał wokół otworu śruby w komorze
SPOD_GARBU = 8.0                 # wybranie nad obudową przycisku, liczone od płyty akumulatora


@dataclass
class Komora:
    """Położenie komory pod obudową i miejsca jej śrub."""

    element: str
    d: dict                      # wymiary akumulatora z elementu projektu
    uklad: Uklad                 # z układu szyny do układu obudowy
    dlugosc: float               # komory, wzdłuż szyny
    polowa: float                # połowa jej szerokości
    sruby: list = field(default_factory=list)      # w układzie szyny
    dno: float = DNO_MIN         # grubość ściany, do której przykręca się komorę

    @property
    def spod(self):
        return self.d["luz_pion"]

    @property
    def wierzch(self):
        return self.spod + PLYTA

    @property
    def glebokosc(self):
        """O ile komora schodzi pod dno obudowy."""
        return self.wierzch + self.d["korpus_wys"] + ZAPAS_SPODU

    @property
    def polka(self):
        return self.spod + NAD_KASETA

    @property
    def x_wkretu(self):
        return self.d["szer_polki"] / 2 + self.d["luz_bok"] + 2.5

    @property
    def pol_kolnierza(self):
        return self.x_wkretu + 4.2

    @property
    def przod_kolnierza(self):
        """Kołnierz kasety kończy się skosem 45°, bo przy druku na stojąco pionowa ściana byłaby mostem."""
        return self.d["dl_wsuniecia"] + 7.5

    @property
    def koniec_plyty(self):
        """Dalej nad płytą akumulatora podnosi się obudowa przycisku."""
        return self.d["y_konca_scian"] + self.d["skos_scian"]


def zlacze(u):
    return next((z for z in u.zlacza if z.rodzaj == RODZAJ), None)


def element(projekt):
    """Akumulator w projekcie albo None."""
    return next((e for e in projekt["elementy"] if e["typ"] in TYPY), None)


def rodzaj(projekt):
    """Klucz kafelka w panelu."""
    e = element(projekt)
    if e is None:
        return BRAK
    return next((k for k, (typ, wariant, _) in RODZAJE.items() if typ == e["typ"] and T(wariant) == e.get("wariant", T(wariant))), BRAK)


def strona(projekt):
    from .umieszczenie import umiesc      # ten moduł zna projekt, a projekt nie zna akumulatora
    e = element(projekt)
    return zlacze(umiesc(projekt, e)).sciana if e else "y+"


# ------------------------------------------------------------------ zmiany w projekcie

def dostepny(projekt):
    return projekt["parametry"]["ksztalt"] in ("prostokatna", "radiowa")


def strony(projekt):
    """W radiostacji akumulator leży w poprzek, więc wsuwa się go tylko z boku."""
    return {k: v for k, v in STRONY.items() if k[0] == "x" or not pietra.radiowa(projekt)}


def zaloz(projekt, biblioteka, klucz, sciana="y+"):
    """Wymienia akumulator na wybrany; BRAK tylko go zdejmuje. Nowy staje za tym, co już jest w obudowie."""
    from . import projekt as pr
    from .konstrukcja import ustal_wnetrze
    from .umieszczenie import dosun_do_sciany, kat_dla_sciany
    stary = element(projekt)
    if stary:
        pr.usun_elementy(projekt, [stary["id"]])
    if klucz == BRAK:
        return
    radio = pietra.radiowa(projekt)
    sciana = sciana if sciana in strony(projekt) else "x-"
    w = ustal_wnetrze(projekt)[0] if projekt["elementy"] and not radio else None
    typ, wariant, _ = RODZAJE[klucz]
    definicja = biblioteka.podzespoly[typ]
    e = pr.dodaj_element(projekt, definicja, kat=kat_dla_sciany(definicja, RODZAJ, sciana))
    if definicja.get("warianty"):
        pr.ustaw_wariant(projekt, e["id"], T(wariant))
    if radio:
        na_plecy(projekt, e)
    if w:
        _postaw_w_osi(projekt, e, w, sciana)
        dosun_do_sciany(projekt, e["id"], RODZAJ, {"x-": w.x0, "x+": w.x1, "y-": w.y0, "y+": w.y1}[sciana])


def na_plecy(projekt, e):
    """W radiostacji akumulator siedzi na tylnej ścianie, a jego położenie wynika z jej wielkości."""
    e.update(pietro=pietra.PLECY, x=0.0, y=0.0)
    e["blokady"]["pozycja"] = True      # na planszy nie ma go dokąd przesunąć
    if strona(projekt) not in strony(projekt):
        from .umieszczenie import kat_dla_sciany
        e["kat"] = kat_dla_sciany(projekt["definicje"][e["typ"]], RODZAJ, "x-")
    przygotuj_obudowe(projekt["parametry"])


def przygotuj_obudowe(p):
    """Usuwa z obudowy to, co nie może stać razem z komorą."""
    if p["ksztalt"] == "radiowa":
        # Tylne nóżki stoją pod komorą i skrzynką, a tam nie ma głębokiego słupka na śrubę.
        p["radio_podpora"] = BRAK if p["radio_podpora"] == BRAK else "klejone"
        return
    p["dno"] = min(max(p["dno"], DNO_MIN), DNO_MAX)
    p.update(uszy=BRAK, narozniki_tpu=False)


def _postaw_w_osi(projekt, e, w, sciana):
    from .umieszczenie import umiesc
    i = 1 if sciana[0] == "x" else 0
    e["xy"[i]] += w.srodek[i] - zlacze(umiesc(projekt, e)).punkt[i]


def uklad_szyny(u):
    """Z układu szyny do układu obudowy, liczone z samego elementu: on patrzy tyłem wzdłuż osi x, a szyna wzdłuż y."""
    w = u.postac.w
    return u.uklad.zloz(Uklad(((0, 1, 0), (-1, 0, 0), (0, 0, 1)), (w["tyl_x"] - w["tyl_od_czola"], 0.0, w["plyta_z"])))


def odwrotnosc(uklad):
    return Uklad(tuple(zip(*uklad.obrot)), uklad.odwrotnie((0.0, 0.0, 0.0)))


# ------------------------------------------------------------------ wpływ na wnętrze

def symetria(umieszczone):
    """(oś, współrzędna), względem której obudowa ma być symetryczna, żeby akumulator wypadł na środku; None bez akumulatora."""
    for u in umieszczone.values():
        z = zlacze(u)
        if z and z.otwarte and z.sciana in BOCZNE:
            i = 1 if z.sciana[0] == "x" else 0
            return i, z.punkt[i]
    return None


def wysrodkuj(g, umieszczone):
    """Odsuwa bliższą ściankę tak, żeby obie były równo daleko od osi akumulatora; `g` to [x0, y0, x1, y1]."""
    os = symetria(umieszczone)
    if os:
        i, s = os
        r = max(s - g[i], g[i + 2] - s)
        g[i], g[i + 2] = s - r, s + r


# ------------------------------------------------------------------ plan

def dodaj_do_planu(plan):
    """Ustala położenie komory, wycina w dnie okno i otwory na śruby."""
    moje = [(u, zlacze(u)) for u in plan.umieszczone.values() if zlacze(u)]
    if not moje:
        return
    u, z = moje[0]
    blad = _przeszkoda(plan, moje, z)
    if blad:
        plan.uwagi.append(("blad", u.id, blad))
        return
    k = plan.komora = _ustaw(plan, u, z)
    nowe = [_okno(plan, k)]
    k.sruby = _sruby_w_dnie(plan, k)
    przelot = plan.projekt["wkrety"][SRUBA]["przelot"] / 2
    nowe += [walec("korpus", OTWOR, x, y, przelot, -plan.p["dno"] - 1, 1.0, SWIAT, T("otwór śruby komory"), u.id) for x, y, _ in (k.uklad.punkt((x, y, 0.0)) for x, y in k.sruby)]
    plan.uwagi += [(poziom, u.id, tresc) for poziom, tresc in _uwagi(plan, k)]
    plan.ksztalty += nowe


def _przeszkoda(plan, moje, z):
    p = plan.p
    if len(moje) > 1:
        return T("obudowa może mieć tylko jeden akumulator na plecach; usuń pozostałe")
    if p["rodzaj_pokrywy"] == "brak" or p.get("panel"):
        return T("komora akumulatora działa tylko w zwykłym pudełku i w radiostacji; zmień kształt obudowy albo usuń akumulator")
    if z.sciana in BOCZNE and abs(z.plaszczyzna() - plan.wnetrze.granice[z.sciana] * (1 if z.sciana[1] == "+" else -1)) > 0.3:
        return T("akumulator nie dochodzi do ścianki, od której się go wkłada; wybierz go jeszcze raz w kroku „Akumulator z tyłu” albo ułóż płytki automatycznie")
    if z.sciana not in BOCZNE:
        return T("akumulator musi leżeć równolegle do ścianek; ustaw obrót 0, 90, 180 albo 270 stopni")
    if p["uszy"] != BRAK:
        return T("uszy do ściany stoją w miejscu komory akumulatora; wyłącz je")
    if p["narozniki_tpu"]:
        return T("nakładki TPU na naroża nie zmieszczą się na komorze akumulatora; wyłącz je")
    if not DNO_MIN - 0.05 <= p["dno"] <= DNO_MAX + 0.05:
        return T("dno nad komorą akumulatora musi mieć od {0:g} do {1:g} mm").format(DNO_MIN, DNO_MAX)
    return ""


def lico(plan):
    return pancerz.lico_boku(plan.p, plan.projekt["wkrety"].get(plan.p["wkret_pokrywy"]))


def _ustaw(plan, u, z):
    w, zew, i = plan.wnetrze, lico(plan), 1 if z.sciana[0] == "x" else 0
    os, gora = SCIANY[z.sciana], (0.0, 0.0, 1.0)
    bok = wektorowy(os, gora)
    obrot = tuple((bok[n], os[n], gora[n]) for n in range(3))
    d = {**u.postac.w}
    srodek = list(w.srodek)
    srodek[1 - i] = {"x-": w.x0, "x+": w.x1, "y-": w.y0, "y+": w.y1}[z.sciana] + sum(os) * (zew - d["tyl_od_czola"])
    wymiar = w.x1 - w.x0 + 2 * zew, w.y1 - w.y0 + 2 * zew
    k = Komora(u.id, d, SWIAT, wymiar[1 - i], wymiar[i] / 2, dno=plan.p["dno"])
    k.uklad = Uklad(obrot, (*srodek, -plan.p["dno"] - k.wierzch))
    return k


def okno(k):
    """(x0, y0, x1, y1) okna na przewody w układzie szyny."""
    czubek = k.d["dl_wsuniecia"]
    return -OKNO_POL, czubek + OKNO_OD, OKNO_POL, czubek + OKNO_DO


def _okno(plan, k):
    x0, y0, x1, y1 = okno(k)
    return pudlo("korpus", OTWOR, x0, y0, x1, y1, k.wierzch - 1, k.wierzch + plan.p["dno"] + 1, k.uklad, T("okno przewodów akumulatora"), k.element)


def _nad_oknem(plan, k):
    x0, y0, x1, y1 = okno(k)
    z = k.wierzch + plan.p["dno"]
    a, b = k.uklad.punkt((x0, y0, z)), k.uklad.punkt((x1, y1, z + WYS_PRZEWODOW))
    return pudlo_swiata([min(q) for q in zip(a, b)], [max(q) for q in zip(a, b)], T("przewody akumulatora"), "przewody", k.element)


def _stojace_na_dnie(plan):
    """Co zajmuje dno od środka: nad łbem śruby i nad oknem nie może stać ani słupek, ani element."""
    return [(q.opis, q.bryla()) for q in plan.ksztalty if q.czesc == "korpus" and q.dzialanie == DODAJ] + [
        (v.e["nazwa"], b) for v in plan.umieszczone.values() if zlacze(v) is None for b in v.sztywne()]


def w_plycie(k, x, y):
    """Czy śruba w tym miejscu trafi w pełny grzbiet komory, a nie w kasetę, zamek albo wybranie nad przyciskiem."""
    d, m = k.d, BRZEG_SRUBY
    przy_kasecie = abs(x) < k.pol_kolnierza + 0.3 + m and y < k.przod_kolnierza + PLYTA - NAD_KASETA + m
    w_zamku = abs(x) < d["szer_zeba"] / 2 + 0.6 + m and d["y_zeba"] - 2 - m < y < d["a_zab"] + m
    nad_garbem = abs(x) < d["pol_garbu"] + m and y > k.koniec_plyty - m
    return not (przy_kasecie or w_zamku or nad_garbem)


def _sruby_w_dnie(plan, k):
    wkret = plan.projekt["wkrety"][SRUBA]
    zew, r = lico(plan), wkret["srednica_lba"] / 2 + ODSTEP_LBA
    zajete = [b for _, b in _stojace_na_dnie(plan)] + [_nad_oknem(plan, k)]
    tyl = k.d["tyl_od_czola"]
    y0, y1, bok = tyl - k.dlugosc + zew + r, tyl - zew - r, k.polowa - zew - r

    def wolne(x, y):
        sx, sy, _ = k.uklad.punkt((x, y, 0))
        leb = pudlo_swiata((sx - r, sy - r, 0.05), (sx + r, sy + r, wkret["wysokosc_lba"] + 0.3))
        return not any(zderzenie(leb, b) for b in zajete)
    return rozstaw_sruby(k, (y0, y1, bok), wolne)


def rozstaw_sruby(k, zakres, wolny_leb):
    """Po trzy śruby na bok i dwie na środku, każda w najbliższym miejscu, gdzie komora jest pełna, a nad łbem nic nie stoi."""
    y0, y1, bok = zakres

    def wolne(x, y):
        return y0 <= y <= y1 and abs(x) <= bok + 1e-6 and w_plycie(k, x, y) and wolny_leb(x, y)

    srodek = (k.przod_kolnierza + PLYTA + k.d["y_zeba"]) / 2 - 2
    cele = [(s * bok, y) for y in (y0, (y0 + y1) / 2, y1) for s in (1, -1)] + [(12.0, srodek), (-12.0, srodek)]
    wynik = []
    for x, y in cele:
        miejsce = _najblizsze(wolne, x, y)
        if miejsce and all(math.dist(miejsce, q) > 12.0 for q in wynik):
            wynik.append(miejsce)
    return wynik


def _najblizsze(wolne, x, y, zasieg=24):
    """Szuka wzdłuż szyny, a gdy to za mało, także bliżej środka."""
    kroki = sorted(((dx, dy) for dx in range(0, 13, 2) for dy in range(-zasieg, zasieg + 1, 2)), key=lambda q: math.hypot(2 * q[0], q[1]))
    znak = 1 if x > 0 else -1
    return next(((x - znak * dx, y + dy) for dx, dy in kroki if wolne(x - znak * dx, y + dy)), None)


def _uwagi(plan, k):
    d = k.d
    # Trzy śruby po jednej stronie nie utrzymają akumulatora, więc liczy się każda ćwiartka.
    srodek = d["tyl_od_czola"] - k.dlugosc / 2
    cwiartki = {(x > 0, y > srodek) for x, y in k.sruby}
    if len(k.sruby) < 6 or len(cwiartki) < 4:
        yield "blad", T("na dnie jest miejsce tylko na {0} z co najmniej 6 śrub komory; odsuń płytki od ścianek albo powiększ obudowę").format(len(k.sruby))
    nad = _nad_oknem(plan, k)
    zawada = next((opis for opis, b in _stojace_na_dnie(plan) if zderzenie(b, nad)), None)
    if zawada:
        yield "blad", T("„{0}” stoi nad oknem na przewody akumulatora; przesuń element albo ułóż płytki automatycznie").format(zawada)
    for opis, brak in ((T("szerokości"), 2 * (d["korpus_szer"] / 2 + LUZ_OBOK + POLICZEK - k.polowa)), (T("długości"), d["tyl_od_czola"] + ZA_CZUBKIEM - d["dl_wsuniecia"] - k.dlugosc)):
        if brak > 0.1:
            yield "blad", T("obudowie brakuje {0:.1f} mm {1} na komorę akumulatora").format(brak, opis)
    if plan.p["uszczelnienie"]:
        yield "informacja", T("szczelność komory zależy od dwóch uszczelek TPU i od zalania wsuwek silikonem")
    yield "ostrzezenie", ostrzezenie_o_zabezpieczeniu()


def ostrzezenie_o_zabezpieczeniu():
    return T("akumulator od elektronarzędzi może nie mieć własnego zabezpieczenia: daj bezpiecznik tuż za stykami i odcięcie przy ok. 15 V")


# ------------------------------------------------------------------ co dokupić i jak złożyć

def nazwa_sruby(plan):
    return plan.projekt["wkrety"][SRUBA]["nazwa"]
