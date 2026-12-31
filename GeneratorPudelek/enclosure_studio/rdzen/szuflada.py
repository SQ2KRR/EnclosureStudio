"""Wykończenie jednej szuflady: czoło, uchwyt, napis, przepust na przewody, zatrzask i niskie boki.

Sama skrzynka jest zwykłym pudełkiem. Tutaj dostaje to, co robi z niej szufladę.
Wymiary podajemy w jej własnym układzie: x od lewego boku, y od wewnętrznego lica
czoła do tyłu, z od spodu dna.
"""

from dataclasses import dataclass, field

from . import pismo, wkrety, wyprowadzenia
from .konstrukcja import pozycje
from .ksztalty import DODAJ, OTWOR, Ksztalt, pryzmat, pudlo, walec
from .pietra import nazwa, sciana_lokalna, ustawienie, wolne_miejsce
from .przestrzen import Uklad, zderzenie
from enclosure_studio.jezyk import T

# Kształt rysowany w płaszczyźnie czoła (x, z) i wyciągany na zewnątrz szuflady oraz rysowany z boku (y, z) i wyciągany w poprzek.
NA_CZOLE = Uklad(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
Z_BOKU = Uklad(((0, 0, 1), (1, 0, 0), (0, 1, 0)))
CZOLO, UCHWYT, SKRZYDLO = T("czoło szuflady"), T("uchwyt szuflady"), T("skrzydło szuflady")
OBNIZENIE, TOR, NAPIS, KOSTKA, PRZEPUST = T("obniżony bok"), T("tor zatrzasku"), T("napis na czole"), T("kostka blokady"), T("przepust na przewody")
UCHWYTY = {"wyciecie": T("Wycięcie na palec"), "listwa": T("Listwa u dołu"), "otwor": T("Otwór na palec"), "galka": T("Drukowana gałka"), "kupiona": T("Otwór na kupioną gałkę"), "brak": T("Bez uchwytu")}
ETYKIETY = {"brak": T("Brak"), "numer": T("Numer"), "nazwa": T("Nazwa")}
BLOKADY = {"zatrzask": T("Zatrzask"), "wkret": T("Wkręt z boku"), "brak": T("Bez blokady")}
CZOLA_PIETRA = {"pelne": T("Pełne"), "niskie": T("Niskie, otwarte od góry")}
DNA = {"pelne": T("Pełne"), "azurowe": T("Ażurowe")}
PRZEPUSTY = {"wyciecie": T("Wycięcie od góry"), "otwor": T("Zamknięty otwór"), "brak": T("Brak")}
LISTWA_WYSIEG, LISTWA_WYS, LISTWA_GR = 13.0, 8.0, 2.4      # tyle miejsca potrzebują palce włożone za listwę
OTWOR_PALCA, GALKA_R, GALKA_DL = 11.0, 7.0, 13.0
WKRET_BLOKADY = "wkret_2x10"
ZATRZASK_OD_CZOLA, GRZBIET, ZAPAS_TORU, OD_TYLU = 10.0, 0.6, 0.15, 6.0
ZWEZANIE, NAJWEZSZY_UCHWYT, NAJWEZSZY_PRZEPUST = (1.0, 0.75, 0.5, 0.4), 14.0, 8.0      # jaką część zadanej szerokości próbować po kolei
ZAPASOWE = ("wyciecie", "listwa", "otwor")
PRZY_OTWORZE = 2.0          # gładki pas czoła wokół otworów
NA_SKRET_PRZEWODU = 6.0      # tyle miejsca od środka potrzebuje przewód, żeby skręcić do przepustu
MIN_SCIANKA = 0.8
ZAKLAD = 0.5                 # skrzydło wchodzi w bok szuflady, żeby bryły miały wspólną objętość
PALEC, PRZY_KRAWEDZI = (18.0, 9.0), 3.5
NAD_BOKIEM = 5.0             # tyle wolnej wysokości wystarcza przewodom, żeby przejść nad obniżonym bokiem


@dataclass
class Pietro:
    projekt: dict
    nr: int
    plan: object                # szuflada we współrzędnych piętra, czyli takich jak na planszy
    uklad: Uklad                # z układu szuflady do współrzędnych piętra
    szer: float                 # skrzynki, razem z bokami
    gl: float                   # od wewnętrznego lica czoła do tyłu skrzynki
    z: float = 0.0              # wysokość spodu w szafce
    wys: float = 0.0            # od spodu szuflady do spodu następnej półki
    przesuniecie: tuple = (0.0, 0.0, 0.0)      # ze współrzędnych piętra do złożonej szafki
    czolo: tuple = ()           # (x0, z0, x1, z1)
    przepusty: list = field(default_factory=list)      # środki przepustów (x, y, z)
    kostka: tuple = ()          # (bok, y, z, wkręt) blokady

    def u(self, nazwa_):
        return ustawienie(self.projekt, self.nr, nazwa_)

    @property
    def scianka(self):
        return self.plan.p["sciana"]

    @property
    def dno(self):
        return self.plan.p["dno"]

    @property
    def wys_skrzynki(self):
        return self.dno + self.plan.wnetrze.h

    def lokalnie(self, b):
        """(dolny róg, górny róg) bryły w układzie szuflady."""
        n = [self.uklad.odwrotnie(q) for q in b.naroza()]
        return tuple(min(q[i] for q in n) for i in range(3)), tuple(max(q[i] for q in n) for i in range(3))

    def dodaj(self, *ksztalty):
        self.plan.ksztalty += ksztalty

    def uwaga(self, poziom, tresc, element=""):
        self.plan.uwagi.append((poziom, element, tresc))

    def pudlo(self, dzialanie, x0, y0, z0, x1, y1, z1, opis, r=0.0):
        """Prostopadłościan w układzie szuflady."""
        self.dodaj(pudlo("korpus", dzialanie, x0, y0, x1, y1, z0, z1, self.uklad, opis, r=r))

    @property
    def na_czole(self):
        return self.uklad.zloz(NA_CZOLE)


def wykoncz(q, wym):
    """`wym` to wymiary szafki, w której szuflada ma jeździć."""
    if wym.wspolna:
        _kawalek_pokrywy(q, wym)
    else:
        _czolo(q, wym)
    _skrzydla(q, wym)
    _boki(q, wym)
    _przepusty(q, wym)
    if wym.wspolna:
        _otwor_na_palec(q)
    else:
        # Uchwyt, numer i blokada mają sens tylko wtedy, gdy szufladę otwiera się bez zdejmowania pokrywy.
        _uchwyt(q)
        _etykieta(q)
        _tory(q, wym)
        _blokada(q, wym)
    _azurowe_dno(q)


def wykoncz_radiowa(q, wym, od, do):
    """Szuflada w profilu radiostacji: skrzydła biegną od panelu do panelu, więc po zamknięciu obu nie ma jak się ruszyć."""
    for x0, x1 in ((-wym.skrzydlo, ZAKLAD), (q.szer - ZAKLAD, q.szer + wym.skrzydlo)):
        q.pudlo(DODAJ, x0, od, 0.0, x1, do, q.dno, SKRZYDLO)
    _sciete_skrzydla(q, wym, od, do)
    _boki(q, wym)
    dol = wys_boku(q, "y-")
    if dol < q.wys_skrzynki - 0.05:
        q.pudlo(OTWOR, -1.0, -q.scianka - 1.0, dol, q.szer + 1.0, 0.0, q.wys_skrzynki + 1.0, OBNIZENIE)
    _otwor_na_palec(q)
    _azurowe_dno(q)


def _sciete_skrzydla(q, wym, od, do):
    """Najniższa szuflada leży w zaokrąglonych narożach profilu, więc jej skrzydła mają fazę, która omija ten łuk."""
    faza = min(0.6 * wym.r_wew + 0.8 - q.z, q.dno + 0.5)
    if wym.r_wew < 0.1 or faza < 0.1:
        return
    for x, znak in ((-wym.skrzydlo, 1), (q.szer + wym.skrzydlo, -1)):
        q.dodaj(pryzmat("korpus", OTWOR, [(x - znak, -1.0), (x + znak * (faza + 1.0), -1.0), (x - znak, faza + 1.0)][::znak], -do - 1.0, -od + 1.0, q.na_czole, SKRZYDLO))


# ------------------------------------------------------------------ czoło

def _czolo(q, wym):
    """Dół czoła licuje z dnem, więc szuflada stoi płasko na stole drukarki."""
    x0, x1, gora = wym.zakres_czola(q)
    if q.u("pietro_czolo") == "niskie":
        otwory = [r[3] + PRZY_OTWORZE for r in zajete_na_czole(q)]
        gora = min(max([q.dno + (q.u("pietro_bok_wys") or q.plan.wnetrze.h)] + otwory), gora)
        q.dodaj(pudlo("korpus", OTWOR, -1, gora, q.szer + 1, q.wys_skrzynki + 1, -0.01, q.scianka + 1, q.na_czole, OBNIZENIE))
    q.czolo = x0, 0.0, x1, gora
    s, r = q.scianka, min(q.projekt["parametry"]["szafka_czolo_r"], gora / 3)
    faza = min(q.projekt["parametry"]["szafka_czolo_faza"], s - MIN_SCIANKA)
    q.dodaj(pudlo("korpus", DODAJ, x0, 0.0, x1, gora, 0.0, s - faza, q.na_czole, CZOLO, r=r))
    if faza > 0.05:
        q.dodaj(pudlo("korpus", DODAJ, x0 + faza, faza, x1 - faza, gora - faza, s, s - faza, q.na_czole, CZOLO, r=max(r - faza, 0.0), rozszerzenie=faza))


def _kawalek_pokrywy(q, wym):
    """Część wspólnej pokrywy naprzeciw tej szuflady; złącza, okna i pokrętła przechodzą przez nią tak samo jak przez czoło."""
    x0, x1, gora = wym.zakres_czola(q)
    q.czolo = x0, -wym.scianka if q.nr == 1 else 0.0, x1, gora
    q.dodaj(pudlo("korpus", DODAJ, x0, q.czolo[1], x1, gora, 0.0, q.scianka, q.na_czole, CZOLO))


def _otwor_na_palec(q):
    """Otwór w dnie przy przedniej krawędzi: po zdjęciu pokrywy jest za co wyciągnąć szufladę."""
    dl, szer = PALEC
    if q.szer < dl + 12.0:
        return
    od, do = PRZY_KRAWEDZI, PRZY_KRAWEDZI + szer
    stoja = [q.lokalnie(k.bryla()) for k in q.plan.ksztalty if k.czesc == "korpus" and k.opis not in (OBNIZENIE, CZOLO, SKRZYDLO)]
    zajete = [(a[0] - 1.5, 0.0, b[0] + 1.5, 1.0) for a, b in stoja if a[2] < q.dno + 0.5 and a[1] < do + 1.5 and b[1] > od - 1.5]
    miejsce = wolne_miejsce((q.scianka + 2.0, 0.0, q.szer - q.scianka - 2.0, 1.0), dl, 1.0, zajete, (q.szer / 2, 0.5))
    if miejsce:
        q.dodaj(pudlo("korpus", OTWOR, miejsce[0] - dl / 2, od, miejsce[0] + dl / 2, do, -1.0, q.dno + 1.0, q.uklad, T("otwór na palec"), r=szer / 2 - 0.05))


def zajete_na_czole(q):
    """Prostokąty (x0, z0, x1, z1), których nie mogą przykryć uchwyt i napis: otwory, wtyczki i to, co wystaje przed czoło."""
    bryly = [k.bryla() for k in q.plan.ksztalty if k.czesc == "korpus" and k.dzialanie == OTWOR and k.opis not in (OBNIZENIE, TOR)]
    bryly += [b for z in q.plan.zlacza() if z.otwarte and z.sciana for b in [wyprowadzenia.obwiednia_wtyczki(z)] if b]
    bryly += [b for u in q.plan.umieszczone.values() for b in u.sztywne()]
    wynik = []
    for od, do in map(q.lokalnie, bryly):
        if od[1] < -0.3 and do[1] > -q.scianka - 40.0:
            wynik.append((od[0] - PRZY_OTWORZE, od[2] - PRZY_OTWORZE, do[0] + PRZY_OTWORZE, do[2] + PRZY_OTWORZE))
    return wynik


def _skrzydla(q, wym):
    """Dno wystające na boki jedzie w rowkach, więc wysunięta szuflada się nie przechyla."""
    if wym.skrzydlo:
        for x0, x1 in ((-wym.skrzydlo, 0.5), (q.szer - 0.5, q.szer + wym.skrzydlo)):
            q.pudlo(DODAJ, x0, -0.3, 0.0, x1, q.gl, q.dno, SKRZYDLO)


# ------------------------------------------------------------------ boki

def sciany_pelne(q):
    """Boki, na których coś stoi albo przez które coś wychodzi, zostają na całą wysokość."""
    return {sciana_lokalna(q.projekt, s) for s in q.plan.wnetrze.zajete}


def wys_boku(q, bok):
    niski = q.u("pietro_bok_wys")
    return q.wys_skrzynki if not niski or bok in sciany_pelne(q) else min(q.dno + niski, q.wys_skrzynki)


def _boki(q, wym):
    """Obniżone boki przechodzą w czoło skosem 45°, który je podpiera; szuflada bez czoła ma je równe."""
    s, gora = q.scianka, q.wys_skrzynki
    for bok, x0, x1 in (("x-", -1.0, s), ("x+", q.szer - s, q.szer + 1.0)):
        dol = wys_boku(q, bok)
        if dol < gora - 0.05:
            przod, skos = (-s - 1.0, 0.01) if wym.wspolna else (1.0, min(gora - dol, q.gl / 3))
            q.dodaj(pryzmat("korpus", OTWOR, [(przod, gora + 1), (przod, gora), (przod + skos, dol), (q.gl + 1, dol), (q.gl + 1, gora + 1)], x0, x1, q.uklad.zloz(Z_BOKU), OBNIZENIE))
    dol = wys_boku(q, "y+")
    if dol < gora - 0.05:
        q.pudlo(OTWOR, -1.0, q.gl - s, dol, q.szer + 1.0, q.gl + 1.0, gora + 1.0, OBNIZENIE)


# ------------------------------------------------------------------ przewody

def _przepusty(q, wym):
    rodzaj = q.u("pietro_przepust")
    if rodzaj == "brak":
        return
    for bok in wym.boki_przewodow:
        _przepust(q, wym, bok, rodzaj)


def _przepust(q, wym, bok, rodzaj):
    s, dl = q.scianka, q.szer if bok[0] == "y" else q.gl
    zadana = min(q.u("pietro_przepust_szer"), dl - 2 * s - 4.0)
    dol, gora = _wysokosc_przepustu(q, bok, rodzaj)
    cel = dl / 2 + q.u("pietro_przepust_x")
    a, szer = next(((a, b) for b in dict.fromkeys(max(zadana * c, min(NAJWEZSZY_PRZEPUST, zadana)) for c in ZWEZANIE)
                    for a in [_wolny_odcinek(q, wym, bok, b, dol, gora, cel, dl)] if a is not None), (None, 0.0))
    if a is None and bok != "y-" and q.wys_skrzynki - wys_boku(q, bok) >= NAD_BOKIEM:
        q.przepusty.append({"y+": (dl / 2, q.gl), "x-": (0.0, dl / 2), "x+": (q.szer, dl / 2)}[bok] + (wys_boku(q, bok) + NAD_BOKIEM / 2,))
        return      # przewód przejdzie nad niskim bokiem
    if a is None:
        q.uwaga("ostrzezenie", T("nie ma miejsca na przepust {0:g} mm; zmniejsz go albo odsuń płytki od ścianki").format(zadana))
        return
    if szer < zadana - 0.05:
        q.uwaga("informacja", T("przepust na przewody ma {0:g} zamiast {1:g} mm, bo obok stoją płytki").format(szer, zadana))
    if bok == "y-":
        q.dodaj(pudlo("korpus", OTWOR, a - szer / 2, dol, a + szer / 2, gora, -1.0, s + 1.0, q.na_czole, PRZEPUST, r=min(2.0, (gora - dol) / 2.1)))
        srodek = a, -s, (dol + gora) / 2
    elif bok == "y+":
        r = min(2.0, (gora - dol) / 2.1) if gora < wys_boku(q, bok) else 0.0
        q.dodaj(pudlo("korpus", OTWOR, a - szer / 2, dol, a + szer / 2, gora, -q.gl - 1.0, -q.gl + s + 0.5, q.na_czole, PRZEPUST, r=r))
        srodek = a, q.gl, (dol + min(gora, wys_boku(q, bok))) / 2
    else:
        r = min(2.0, (gora - dol) / 2.1) if gora < wys_boku(q, bok) else 0.0
        x0, x1 = (-1.0, s + 0.5) if bok == "x-" else (q.szer - s - 0.5, q.szer + 1.0)
        q.dodaj(pudlo("korpus", OTWOR, a - szer / 2, dol, a + szer / 2, gora, x0, x1, q.uklad.zloz(Z_BOKU), PRZEPUST, r=r))
        srodek = 0.0 if bok == "x-" else q.szer, a, (dol + min(gora, wys_boku(q, bok))) / 2
    if wym.przez_dna:
        q.pudlo(OTWOR, a - szer / 2, q.gl - s - wym.GL_PRZEZ_DNO, -1.0, a + szer / 2, q.gl + 1.0, q.dno + 1.0, PRZEPUST)
    q.przepusty.append(srodek)


def _wysokosc_przepustu(q, bok, rodzaj):
    """Wycięcie od góry pozwala wyjąć przewód z wtyczką; w zamkniętym otworze przewód się nie podnosi."""
    wys, dol = q.u("pietro_przepust_wys"), q.dno + 2.0
    gora = q.wys_skrzynki if bok == "y-" else wys_boku(q, bok)
    if (rodzaj == "otwor" or bok == "y-") and dol + wys + 2.0 <= gora:
        return dol, dol + wys
    if bok == "y-":
        return dol, max(gora - 2.0, dol + 2.0)
    return max(gora - wys, dol), gora + 1.0


def _wolny_odcinek(q, wym, bok, szer, dol, gora, cel, dl):
    """Miejsce wzdłuż boku; najpierw takie, przed którym nic nie stoi, a w ostateczności tylko bez otworów i słupków w ściance."""
    # Przepust przez dno wycina też kawałek podłogi, więc nie może trafić pod słupek ani zaczep.
    dol, podloga = (-1.0, wym.GL_PRZEZ_DNO + 1.0) if wym.przez_dna else (dol, 1.0)
    def zakres(b):
        od, do = q.lokalnie(b)
        i = 0 if bok[0] == "y" else 1
        return (od[i], do[i], od[2], do[2], od[1 - i], do[1 - i])

    skraj = {"x-": 0.0, "x+": q.szer, "y-": 0.0, "y+": q.gl}[bok]

    def przy_boku(b, glebokosc):
        od, do = b[4], b[5]
        return od < glebokosc if bok[1] == "-" else do > skraj - glebokosc

    ksztalty = [zakres(k.bryla()) for k in q.plan.ksztalty if k.czesc == "korpus" and k.opis not in (OBNIZENIE, CZOLO, SKRZYDLO, PRZEPUST)]
    elementy = [zakres(b) for u in q.plan.umieszczone.values() for b in u.sztywne()]
    for przeszkody, glebokosc in ((ksztalty + elementy, q.scianka + max(NA_SKRET_PRZEWODU, podloga)), (ksztalty, q.scianka + podloga)):
        zajete = [(b[0] - 1.0, 0.0, b[1] + 1.0, 1.0) for b in przeszkody if b[2] < gora and b[3] > dol and przy_boku(b, glebokosc)]
        miejsce = wolne_miejsce((q.scianka + 2.0, 0.0, dl - q.scianka - 2.0, 1.0), szer, 1.0, zajete, (cel, 0.5))
        if miejsce:
            return miejsce[0]
    return None


# ------------------------------------------------------------------ uchwyt i napis

def _uchwyt(q):
    """Gdy złącza nie zostawiają miejsca, uchwyt najpierw się zwęża, a potem ustępuje innemu: szufladę trzeba mieć za co wysunąć."""
    wybrany, szer = q.u("pietro_uchwyt"), q.u("pietro_uchwyt_szer")
    if wybrany == "brak":
        return
    rysuj = {"wyciecie": _wyciecie, "listwa": _listwa, "otwor": _otwor_palca, "galka": _galka, "kupiona": _otwor_galki}
    for rodzaj in dict.fromkeys((wybrany, *ZAPASOWE)):
        if any(rysuj[rodzaj](q, max(szer * czesc, NAJWEZSZY_UCHWYT)) for czesc in ZWEZANIE):
            if rodzaj != wybrany:
                q.uwaga("informacja", T("na czole nie ma miejsca na uchwyt „{0}”, więc szuflada dostała „{1}”").format(UCHWYTY[wybrany].lower(), UCHWYTY[rodzaj].lower()))
            return
    q.uwaga("ostrzezenie", T("na czole nie ma miejsca na żaden uchwyt; podwyższ szufladę albo przesuń złącza"))


def _miejsce_uchwytu(q, szer, wys, z=None):
    """Najbliżej środka czoła. `z` narzuca wysokość środka, gdy uchwyt musi stać przy krawędzi."""
    x0, z0, x1, z1 = q.czolo
    cel = (x0 + x1) / 2 + q.u("pietro_uchwyt_x"), z if z is not None else z0 + 0.6 * (z1 - z0)
    obszar = (x0 + 3.0, z0 + 2.0, x1 - 3.0, z1 - 2.0) if z is None else (x0 + 3.0, z - wys / 2, x1 - 3.0, z + wys / 2)
    return wolne_miejsce(obszar, szer, wys, zajete_na_czole(q), cel)


def _wyciecie(q, szer):
    """Półkole przy górnej krawędzi: palec łapie czoło od środka."""
    gora = q.czolo[3]
    r = min(szer / 2, 0.45 * gora)
    miejsce = _miejsce_uchwytu(q, 2 * r, r, gora - r / 2)
    if miejsce:
        q.dodaj(walec("korpus", OTWOR, miejsce[0], gora, r, -0.01, q.scianka + 1.0, q.na_czole, T("wycięcie na palec")))
    return bool(miejsce)


def _listwa(q, szer):
    """Listwa zaczyna się na stole drukarki, więc nie potrzebuje podpór; palce wchodzą za nią od góry."""
    miejsce = _miejsce_uchwytu(q, szer, LISTWA_WYS, LISTWA_WYS / 2)
    if miejsce:
        a, b, s = miejsce[0] - szer / 2, miejsce[0] + szer / 2, q.scianka
        q.dodaj(pudlo("korpus", DODAJ, a, 0.0, b, LISTWA_GR, s - 0.3, s + LISTWA_WYSIEG, q.na_czole, UCHWYT),
                pudlo("korpus", DODAJ, a, 0.0, b, LISTWA_WYS, s + LISTWA_WYSIEG - LISTWA_GR, s + LISTWA_WYSIEG, q.na_czole, UCHWYT, r=1.0))
    return bool(miejsce)


def _otwor_palca(q, szer):
    szer = max(szer, OTWOR_PALCA + 0.1)
    wys = min(OTWOR_PALCA, q.czolo[3] - 6.0)
    miejsce = _miejsce_uchwytu(q, szer, wys) if wys >= 7.0 else None
    if miejsce:
        x, z = miejsce
        q.dodaj(pudlo("korpus", OTWOR, x - szer / 2, z - wys / 2, x + szer / 2, z + wys / 2, -0.01, q.scianka + 1.0, q.na_czole, T("otwór na palec"), r=wys / 2 - 0.05))
    return bool(miejsce)


def _otwor_galki(q, _):
    r = q.u("pietro_uchwyt_sr") / 2
    miejsce = _miejsce_uchwytu(q, 2 * GALKA_R, 2 * GALKA_R)
    if miejsce:
        q.dodaj(walec("korpus", OTWOR, *miejsce, r, -0.01, q.scianka + 1.0, q.na_czole, T("otwór gałki")))
    return bool(miejsce)


def _galka(q, _):
    """Osobna część, bo gałka zrośnięta z pionowym czołem wisiałaby w powietrzu. Śruba wchodzi od środka szuflady."""
    miejsce, wkret, s = _miejsce_uchwytu(q, 2 * GALKA_R, 2 * GALKA_R), q.projekt["wkrety"].get(q.projekt["parametry"]["wkret_pokrywy"]), q.scianka
    if not miejsce or not wkret:
        return False
    polaczenie = wkrety.dobierz(wkret, s, GALKA_DL)
    if not polaczenie.poprawne:
        q.uwaga("ostrzezenie", T("gałka: {0}").format(polaczenie.komunikat))
    otwor, czesc = wkrety.srednica_otworu(wkret, q.projekt["parametry"]["kompensacja_otworow"]) / 2, f"uchwyt_{q.nr}"
    q.dodaj(walec("korpus", OTWOR, *miejsce, wkret["przelot"] / 2, -0.01, s + 1.0, q.na_czole, T("otwór gałki")),
            walec(czesc, DODAJ, *miejsce, GALKA_R - 1.6, s, s + GALKA_DL - 4.0, q.na_czole, UCHWYT),
            walec(czesc, DODAJ, *miejsce, GALKA_R - 1.6, s + GALKA_DL - 6.0, s + GALKA_DL - 4.4, q.na_czole, UCHWYT, rozszerzenie=1.6),
            walec(czesc, DODAJ, *miejsce, GALKA_R, s + GALKA_DL - 4.4, s + GALKA_DL, q.na_czole, UCHWYT),
            walec(czesc, OTWOR, *miejsce, otwor, s - 0.01, s + polaczenie.glebokosc, q.na_czole, T("otwór pod wkręt")))
    q.plan.wkrety_szuflady.append(wkret)
    return True


def tekst_etykiety(q):
    rodzaj = q.u("pietro_etykieta")
    return "" if rodzaj == "brak" else nazwa(q.projekt, q.nr) or str(q.nr) if rodzaj == "nazwa" else str(q.nr)


def _etykieta(q):
    """Napis z lewej strony czoła; gdy coś tam stoi, przesuwa się w najbliższe wolne miejsce."""
    tekst, wys = tekst_etykiety(q), min(q.u("pietro_etykieta_wys"), q.czolo[3] - 4.0)
    if not tekst or wys < 2.5:
        return
    x0, z0, x1, z1 = q.czolo
    szer, dol, gora = pismo.obrys(tekst, wys)
    pelna = max(gora, wys) - min(dol, 0.0)
    zajete = zajete_na_czole(q) + [_prostokat(q, k) for k in q.plan.ksztalty if k.opis == UCHWYT and k.czesc.startswith("uchwyt")]
    miejsce = wolne_miejsce((x0 + 3.0, z0 + 1.5, x1 - 3.0, z1 - 1.5), szer, pelna, zajete, (x0 + 4.0 + szer / 2, (z0 + z1) / 2))
    if miejsce is None:
        q.uwaga("ostrzezenie", T("napis „{0}” nie mieści się na czole; zmniejsz litery albo skróć nazwę").format(tekst))
        return
    glebokosc = min(q.projekt["parametry"]["napis_gleb"], q.scianka - MIN_SCIANKA)
    srodek = miejsce[0], miejsce[1] + (wys - max(gora, wys) - min(dol, 0.0)) / 2
    q.dodaj(Ksztalt("korpus", OTWOR, "tekst", (*srodek, szer, wys, tekst), q.scianka - glebokosc, q.scianka + 1.0, q.na_czole, NAPIS))


def _prostokat(q, k):
    od, do = q.lokalnie(k.bryla())
    return od[0], od[2], do[0], do[2]


# ------------------------------------------------------------------ zatrzask i ogranicznik

def tor(q, wym):
    """(od y, do y, z0, z1, głębokość) rowka, w którym jedzie garb szafki; None, gdy szuflada ma jeździć swobodnie."""
    if wym.wspolna:
        return None      # szufladę trzyma pokrywa
    zatrzask, stop = q.u("pietro_blokada") == "zatrzask", q.u("pietro_stop")
    if not zatrzask and not stop:
        return None
    glebokosc = q.projekt["parametry"]["szafka_zatrzask"] + ZAPAS_TORU
    z0, z1 = (0.0, q.dno) if wym.skrzydlo else (0.4, 5.6)      # nisko, gdzie za cienkim bokiem jest jeszcze dno
    return ZATRZASK_OD_CZOLA, q.gl - OD_TYLU if stop else q.gl + 1.0, z0, z1, glebokosc


def _tory(q, wym):
    """Garb szafki siedzi w dołku przy czole, a potem jedzie rowkiem aż do jego końca: tam szuflada się zatrzymuje."""
    t = tor(q, wym)
    if t is None:
        return
    y0, y1, z0, z1, gleb = t
    polowa, f = gleb + 0.7, wym.skrzydlo
    material = f if f else q.scianka
    if material - gleb < MIN_SCIANKA - 1e-6:
        q.uwaga("ostrzezenie", T("tor zatrzasku zostawia tylko {0:.1f} mm materiału; pogrub ścianki szuflady albo zmniejsz siłę zatrzasku").format(max(material - gleb, 0.0)))
    dol, gora = (z0 - 1.0, z1 + 1.0) if f else (z0, z1)
    zarysy = [[(-1.0, y0 - polowa), (gleb, y0 - polowa), (gleb, y1), (-1.0, y1)]]
    if q.u("pietro_blokada") == "zatrzask":
        # Grzbiet między dołkiem a rowkiem ma skośne boki, więc klika w obie strony; koniec rowka jest prosty i zatrzymuje szufladę.
        a, b = y0 + polowa, y0 + polowa + GRZBIET
        zarysy = [[(-1.0, y0 - polowa), (gleb, y0 - polowa), (gleb, a - gleb), (0.0, a), (-1.0, a)], [(-1.0, b), (0.0, b), (gleb, b + gleb), (gleb, y1), (-1.0, y1)]]
    for zarys in zarysy:
        q.dodaj(pryzmat("korpus", OTWOR, [(x - f, y) for x, y in zarys], dol, gora, q.uklad, TOR),
                pryzmat("korpus", OTWOR, [(q.szer + f - x, y) for x, y in zarys[::-1]], dol, gora, q.uklad, TOR))


def _blokada(q, wym):
    """Kostka w środku szuflady i wkręt przez bok szafki: szuflady nie da się otworzyć bez wkrętaka."""
    if q.u("pietro_blokada") != "wkret":
        return
    wkret, boki = q.projekt["wkrety"].get(WKRET_BLOKADY), [b for b in ("x+", "x-") if b not in wym.boki_przewodow]
    if not boki or not wkret:
        q.uwaga("blad", T("wkręt blokady nie dojdzie do szuflady, bo po obu stronach jest szyb na przewody; wybierz zatrzask"))
        return
    przed = wym.scianka + wym.luz + wym.skrzydlo + q.scianka
    a = max(wkret["slupek"], wkret["otwor"] + 2.4)
    gl = wkrety.potrzebny_material(wkret, przed)
    polaczenie = wkrety.dobierz(wkret, przed, gl)
    if not polaczenie.poprawne:
        q.uwaga("blad", T("{0} ma za daleko do szuflady; wybierz zatrzask albo prowadzenie na półkach lub listwach").format(wkret["nazwa"]))
        return
    miejsce = next(((bok, y) for y in _kroki(6.0, q.gl - q.scianka - a) for bok in boki if _kostka_wolna(q, bok, y, a, gl)), None)
    if miejsce is None:
        q.uwaga("blad", T("nie ma miejsca na kostkę blokady przy boku szuflady; odsuń płytki o {0:.0f} mm albo wybierz zatrzask").format(gl))
        return
    bok, y = miejsce
    x0, x1 = _zakres_kostki(q, bok, gl)
    q.pudlo(DODAJ, x0, y - a / 2, q.dno - 0.4, x1, y + a / 2, q.dno + a, KOSTKA)
    otwor = wkrety.srednica_otworu(wkret, q.projekt["parametry"]["kompensacja_otworow"]) / 2
    od, do = (-1.0, q.scianka + polaczenie.glebokosc) if bok == "x-" else (q.szer - q.scianka - polaczenie.glebokosc, q.szer + 1.0)
    q.dodaj(walec("korpus", OTWOR, y, q.dno + a / 2, otwor, od, do, q.uklad.zloz(Z_BOKU), T("otwór pod wkręt")))
    q.kostka = bok, y, q.dno + a / 2, wkret
    q.plan.wkrety_szuflady.append(wkret)


def _kroki(od, do, krok=2.0):
    return [od + n * krok for n in range(int(max(do - od, 0.0) / krok) + 1)]


def _zakres_kostki(q, bok, gl):
    return (q.scianka - 0.4, q.scianka + gl) if bok == "x-" else (q.szer - q.scianka - gl, q.szer - q.scianka + 0.4)


def _kostka_wolna(q, bok, y, a, gl):
    x0, x1 = _zakres_kostki(q, bok, gl)
    proba = pudlo("korpus", DODAJ, x0 + 0.5, y - a / 2, x1 - 0.5, y + a / 2, q.dno, q.dno + a, q.uklad).bryla()
    zajete = [k.bryla() for k in q.plan.ksztalty if k.czesc == "korpus" and k.opis not in (OBNIZENIE, CZOLO, SKRZYDLO, TOR)]
    zajete += [b for u in q.plan.umieszczone.values() for b in u.wewnetrzne()]
    return not any(zderzenie(proba, b, 0.5) for b in zajete)


# ------------------------------------------------------------------ dno

def _azurowe_dno(q):
    """Szczeliny w dnie wszędzie tam, gdzie nic na nim nie stoi."""
    if q.u("pietro_dno") != "azurowe":
        return
    p, w = q.plan.p, q.plan.wnetrze
    b, dl = max(p["szczelina_szer"], 1.2) / 2, p["szczelina_dl"]
    zajete = [k.bryla() for k in q.plan.ksztalty if k.czesc == "korpus" and k.opis not in (OBNIZENIE, CZOLO, SKRZYDLO, TOR) and k.bryla().dol[2] < 0.5]
    for y in pozycje(w.y0 + 4, w.y1 - 4, 2 * b + p["szczelina_odstep"], [], b):
        for x in pozycje(w.x0 + 4 + dl / 2, w.x1 - 4 - dl / 2, dl + 4, [], 0):
            if not any(z.dol[0] < x + dl / 2 + 1.5 and z.gora[0] > x - dl / 2 - 1.5 and z.dol[1] < y + b + 1.5 and z.gora[1] > y - b - 1.5 for z in zajete):
                q.dodaj(pudlo("korpus", OTWOR, x - dl / 2, y - b, x + dl / 2, y + b, -q.dno - 1, 1.0, Uklad(), T("szczelina dna"), r=b * 0.98))


def wystaje(q):
    """O ile sztywne części elementów wystają poza skrzynkę: {bok: (mm, element)}; czoło się nie liczy, bo jest na wierzchu."""
    wynik = {}
    for ident, u in q.plan.umieszczone.items():
        granice = [g for g in map(q.lokalnie, u.sztywne()) if g[1][1] > 0.3]      # to, co stoi przed czołem, nie wjeżdża do szafki
        if not granice:
            continue
        lewo, prawo, tyl = -min(od[0] for od, _ in granice), max(do[0] for _, do in granice) - q.szer, max(do[1] for _, do in granice) - q.gl
        for bok, ile in (("x-", lewo), ("x+", prawo), ("y+", tyl)):
            if ile > wynik.get(bok, (0.05, ""))[0]:
                wynik[bok] = ile, ident
    return wynik
