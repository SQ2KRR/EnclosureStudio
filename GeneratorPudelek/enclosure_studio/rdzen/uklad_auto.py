"""Automatyczne rozmieszczanie elementów.

Deterministyczne przeszukiwanie wiązkowe: element po elemencie, na siatce,
w czterech obrotach. Szybko daje dobre układy, ale nie dowodzi, że są
najlepsze z możliwych — dlatego wynikiem jest kilka propozycji.

Funkcja szukaj() jest generatorem: interfejs wywołuje ją porcjami, więc
okno nie zamiera, a przerwanie to po prostu zaprzestanie iteracji.
"""

import copy
import heapq
import math
import time
from dataclasses import dataclass, field, replace

from . import konstrukcja, mocowania, na_wprost, trasowanie, walidacja
from .ksztalty import DODAJ
from .przestrzen import NAZWY_SCIAN, obejmij
from .projekt import element as _element
from .umieszczenie import W_POKRYWIE, ZARYS, umiesc
from .wnetrze import BOCZNE, luz_nad_elementami, obrys_elementu, pas_sruby, z_wierzchu_pokrywy
from enclosure_studio.jezyk import T

CELE = {
    "objetosc": T("Najmniejsza objętość"), "wysokosc": T("Najmniejsza wysokość"), "podstawa": T("Najmniejsza podstawa"),
    "montaz": T("Łatwy montaż"), "serwis": T("Dostęp serwisowy"), "gabaryty": T("Zadane gabaryty"),
    "przewody": T("Krótkie przewody"), "chlodzenie": T("Lepsze chłodzenie"), "material": T("Najmniej materiału"),
}
ODSTEPY = {"montaz": 3.0, "serwis": 4.0, "chlodzenie": 5.0}
KARA_BLEDU, KARA_OSTRZEZENIA = 1.0, 0.03
KARA_PRZEWODU = 0.0004       # na milimetr: przy równych układach wygrywa ten z krótszymi przewodami
KARA_ANTENY = 0.04
KARA_NAROZA = 0.10           # zajęte naroże między dwiema ściankami ze złączami: nie ma gdzie postawić śruby pokrywy
KARA_NAKRYCIA = {"serwis": 0.25, "montaz": 0.10, "chlodzenie": 0.15}


class BrakRozwiazania(ValueError):
    pass


@dataclass
class Zadanie:
    projekt: dict
    cel: str = "objetosc"
    sciany: dict = field(default_factory=dict)     # {(element, złącze): ściana}
    siatka: float = 1.0
    obracaj_ekran: bool = False
    limit_czasu: float = 20.0
    wiazka: int = 40
    ile: int = 4


@dataclass
class Propozycja:
    projekt: dict
    plan: object
    raport: object
    ocena: float
    przewody: float = 0.0       # łączna długość wiązek z zapasem, mm
    zmiany: dict = field(default_factory=dict)      # parametry obudowy, które trzeba zmienić razem z układem

    @property
    def opis(self):
        dx, dy, dz = self.plan.gabaryty
        return f"{dx:.1f} × {dy:.1f} × {dz:.1f} mm, {self.plan.objetosc:.0f} cm³"

    @property
    def ostrzezenia(self):
        """Ostrzeżenia wynikające z układu; wymiarów do zmierzenia i zasilania inny układ nie poprawi."""
        return [u for u in self.raport.ostrzezenia if u.kod not in ("niepotwierdzony", "zasilanie")]


@dataclass
class Wynik:
    propozycje: list = field(default_factory=list)
    przerwano_czasem: bool = False
    sprawdzono: int = 0


@dataclass(frozen=True)
class Postep:
    ulamek: float
    opis: str


# ------------------------------------------------------------------ przygotowanie elementów

class Wariant:
    """Element w jednym obrocie, ustawiony w początku układu."""

    def __init__(self, zadanie, e, kat, ostroznie=False):
        self.kat = kat
        proba = _pod_okno({**e, "kat": kat, "x": 0.0, "y": 0.0}, zadanie.projekt)
        u = umiesc(zadanie.projekt, proba, 0.0)
        self.na_pokrywie = u.na_pokrywie
        self.twarde = [_krotka(b) for b in u.wewnetrzne() if b.rola not in ("przewody", ZARYS)]
        self.miekkie = [_krotka(b) for b in u.wewnetrzne() if b.rola == "przewody"]
        ruchome, konstrukcja_, podpory = _bryly_mocowan(zadanie.projekt, u)
        self.twarde += [_krotka(b) for b in ruchome + konstrukcja_]
        self.slupy = _slupy(zadanie.projekt, u) if proba["montaz"] != e["montaz"] else []
        if ostroznie:
            # Z dala od ścianki wspornik staje się słupem do dna, u dołu o tyle szerszym.
            r = mocowania.ROZSZERZENIE_SLUPA
            self.slupy += [(b.dol[0] - r, b.dol[1] - r, -1e4, b.gora[0] + r, b.gora[1] + r, 1e4) for b in podpory]
        # Gałka, nakrętka, tulejka i ramka szybki zajmują pokrywę szerzej niż sam element, ale tylko tam, więc nie liczą się do wysokości.
        self.czolo = [(x0, y0, -1e4, x1, y1, 1e4) for x0, y0, x1, y1 in z_wierzchu_pokrywy(zadanie.projekt, u)]
        self.anteny = [_krotka(b) for b in u.strefy if b.rola == "antena"]
        self.sciany = [(z, z.plaszczyzna()) for z in u.zlacza if z.otwarte and z.sciana in BOCZNE]
        self.zlacza = u.zlacza
        # Zaślepione gniazdo USB z narzuconą ścianką czeka na wtyczkę przełożoną przez dławik w tej samej ściance.
        self.do_dlawika = [z for z in u.zlacza if na_wprost.zaslepione_usb(z) and zadanie.sciany.get((e["id"], z.ident)) == z.sciana][:1]
        self.dlawiki = [z for z in u.zlacza if z.rodzaj == "dlawik" and z.otwarte]
        self.obrys = _obrys(zadanie.projekt, u, ruchome)
        # Sąsiad staje obok szyn i słupków, a nie obok samej płytki.
        self.zasieg = tuple(f([b[i] for b in self.twarde] + [self.obrys[k]]) for k, (f, i) in enumerate(((min, 0), (min, 1), (max, 3), (max, 4))))
        self.gora = max([b[5] for b in self.twarde + self.miekkie])
        self.dol = min([b[2] for b in self.twarde + self.miekkie])


def _pod_okno(e, projekt):
    """Wyświetlacz na wysokich słupkach dna wisi pod pokrywą tak samo jak przykręcony do niej, więc tak go ustawiamy."""
    if e["montaz"] != "dno" or not e["mocowanie"].get("dopasuj_okno"):
        return e
    okno = next((z for z in umiesc(projekt, e).zlacza if z.rodzaj == "okno" and z.otwarte), None)
    return {**e, "montaz": "pokrywa", "z": okno.sciana_od_czola, "mocowanie": {"rodzaj": "brak"}} if okno else e


def _slupy(projekt, u):
    """Rzuty słupków sięgających dna: pod płytką wolno stawiać elementy, ale nie w tych miejscach."""
    m = {**u.postac.definicja["mocowanie"], **_element(projekt, u.id)["mocowanie"]}
    wkret, p = projekt["wkrety"].get(m.get("wkret") or "wkret_2x10"), projekt["parametry"]
    r = (wkret["slupek"] if wkret else 5.0) / 2 + (p["stopka_wym"] if p["stopki_slupkow"] else 0.0)
    srodki = [u.uklad.punkt((x, y, 0)) for x, y, _ in u.postac.otwory()]
    return [(x - r, y - r, -1e4, x + r, y + r, 1e4) for x, y, _ in srodki]


def _krotka(b):
    return (*b.dol, *b.gora)


def _obrys(projekt, u, ruchome):
    """Obrys z luzami; słupki na pokrywie też muszą minąć ścianki korpusu."""
    o, m = obrys_elementu(projekt, u), projekt["parametry"]["luz_plytki"]
    if not ruchome:
        return tuple(o)
    (x0, y0, _), (x1, y1, _) = obejmij(ruchome)
    return min(o[0], x0 - m), min(o[1], y0 - m), max(o[2], x1 + m), max(o[3], y1 + m)


def _bryly_mocowan(projekt, u):
    """Szyny i słupki też zajmują miejsce, więc sąsiad musi je ominąć."""
    # Wnętrza jeszcze nie ma: wsporniki liczymy tak, jakby ścianki stały tuż przy płytce, a dno było daleko.
    x0, y0, x1, y1 = obrys_elementu(projekt, u)
    granice = {"dno": 1e3 if u.na_pokrywie else 0.0, "pokrywa": 0.0, "x-": -x0, "x+": x1, "y-": -y0, "y+": y1}
    try:
        m = mocowania.zbuduj(projekt, u.e, u.postac, u.uklad, granice, projekt["wkrety"])
    except mocowania.BladMocowania:
        return [], [], []
    bryly = [k.bryla("ruchome" if k.czesc != "korpus" else "konstrukcja") for k in m.ksztalty if k.dzialanie == DODAJ]
    podpory = [k.bryla() for k in m.ksztalty if k.dzialanie == DODAJ and k.opis in ("wspornik", "słupek ramki")]
    # Wspornik z dala od ścianek sięga dna, którego położenia jeszcze nie znamy, więc go pomijamy.
    return [b for b in bryly if b.rola == "ruchome"], [b for b in bryly if b.rola != "ruchome" and b.dol[2] > -500], podpory


def _warianty(zadanie, e, ostroznie):
    blokady, wynik = e["blokady"], []
    katy = [e["kat"]] if blokady.get("kat") or blokady.get("pozycja") else [e["kat"] % 360] + [k for k in (0, 90, 180, 270) if k != e["kat"] % 360]
    biezace = {z.ident: z.sciana for z in umiesc(zadanie.projekt, e).zlacza}
    for kat in katy:
        w = Wariant(zadanie, e, kat, ostroznie)
        ekran = any(z.rodzaj == "okno" for z in w.zlacza)
        if ekran and kat != e["kat"] and not zadanie.obracaj_ekran:
            continue
        if all(_sciana_pasuje(zadanie, e, z, biezace) for z in w.zlacza if z.rodzaj not in W_POKRYWIE and (z.otwarte or (e["id"], z.ident) in zadanie.sciany)):
            wynik.append(w)
    if not wynik:
        raise BrakRozwiazania(T("{0}: żaden dozwolony obrót nie kieruje złączy na wybrane ścianki").format(e['nazwa']))
    return wynik


def _wspolna_os(w, b):
    """(złącze w, złącze b, ściana, czy `w` to płytka), gdy jeden z wariantów ma gniazdo USB dla dławika drugiego."""
    for gniazda, dlawiki, plytka in ((w.do_dlawika, b.dlawiki, True), (b.do_dlawika, w.dlawiki, False)):
        for g in gniazda:
            for d in dlawiki:
                if g.sciana == d.sciana:
                    return (g, d, g.sciana, True) if plytka else (d, g, g.sciana, False)
    return None


def _sciana_pasuje(zadanie, e, z, biezace):
    narzucona = zadanie.sciany.get((e["id"], z.ident))
    if narzucona is None and e["blokady"].get("zlacza"):
        narzucona = biezace[z.ident]
    return z.sciana is not None if narzucona is None else z.sciana == narzucona


def _kolejnosc(e, warianty, przez_dlawik=False):
    """Najpierw elementy najmniej swobodne: zablokowane, z ekranem, dławik z płytką na swojej osi, ze złączami; potem od największych."""
    w = warianty[0]
    ekran = any(z.rodzaj == "okno" for z in w.zlacza)
    pole = (w.obrys[2] - w.obrys[0]) * (w.obrys[3] - w.obrys[1])
    para = przez_dlawik and (w.dlawiki or w.do_dlawika)
    return (not e["blokady"].get("pozycja"), not ekran, not para, not w.sciany, -pole, e["id"])


# ------------------------------------------------------------------ stan przeszukiwania

@dataclass(frozen=True)
class Stan:
    miejsca: tuple = ()          # (indeks elementu, indeks wariantu, x, y)
    obrys: tuple = (math.inf, math.inf, -math.inf, -math.inf)
    sciany: tuple = ()           # ((ściana, współrzędna), …)
    wysokosc: float = 0.0
    kara: float = 0.0
    naroza: float = 0.0          # kara liczona od nowa po każdym elemencie, dlatego osobno


def _przesun(b, x, y):
    return (b[0] + x, b[1] + y, b[2], b[3] + x, b[4] + y, b[5])


def _zderza(a, b, dx, dy, luz):
    """Zderzenie dwóch zestawów pudeł; `a` jest przesunięte o (dx, dy)."""
    for a0, a1, a2, a3, a4, a5 in a:
        a0, a1, a3, a4 = a0 + dx - luz, a1 + dy - luz, a3 + dx + luz, a4 + dy + luz
        for b0, b1, b2, b3, b4, b5 in b:
            if a0 < b3 - 0.01 and b0 < a3 - 0.01 and a1 < b4 - 0.01 and b1 < a4 - 0.01 and a2 < b5 - 0.01 and b2 < a5 - 0.01:
                return True
    return False


class Szukacz:
    def __init__(self, zadanie, ostroznie=False):
        self.z, self.p, self.ostroznie = zadanie, zadanie.projekt["parametry"], ostroznie
        self.pas = pas_sruby(zadanie.projekt) if self.p["rodzaj_pokrywy"] == "wkrety" and self.p["polozenie_srub"] == "wewnatrz" else 0.0
        self.odstep = max(self.p["odstep_elementow"], ODSTEPY.get(zadanie.cel, 0.0))
        pary = [(e, _warianty(zadanie, e, ostroznie)) for e in zadanie.projekt["elementy"]]
        przez_dlawik = any(w.do_dlawika for _, warianty in pary for w in warianty)
        self.elementy = sorted(pary, key=lambda para: _kolejnosc(*para, przez_dlawik))
        self.koniec = time.monotonic() + zadanie.limit_czasu
        self.wynik = Wynik()

    def czas_minal(self):
        if time.monotonic() > self.koniec:
            self.wynik.przerwano_czasem = True
        return self.wynik.przerwano_czasem

    # ---- ocena

    def ocena(self, obrys, wysokosc, kara=0.0):
        s = 2 * self.p["sciana"]
        dx, dy = obrys[2] - obrys[0] + s, obrys[3] - obrys[1] + s
        dz = wysokosc + self.p["dno"] + self.p["pokrywa"]
        smukly = 1 + 0.05 * max(0.0, max(dx, dy) / max(min(dx, dy), 1) - 2)
        if self.z.cel == "wysokosc":
            wynik = dz * 1000 + dx * dy * 0.05
        elif self.z.cel == "podstawa":
            wynik = dx * dy + dz
        else:
            wynik = dx * dy * dz
        return wynik * smukly * (1 + kara)

    def w_gabarytach(self, obrys, wysokosc):
        p, s = self.p, 2 * self.p["sciana"]
        wymiary = (obrys[2] - obrys[0] + s, obrys[3] - obrys[1] + s, wysokosc + p["dno"] + p["pokrywa"])
        return all(not p[k] or w <= p[k] + 0.01 for w, k in zip(wymiary, ("max_dx", "max_dy", "max_dz")))

    # ---- rozwijanie

    def rozwin(self, stan, i):
        """Kandydaci położenia elementu `i`: (dolna granica oceny, stan, wariant, x, y)."""
        e, warianty = self.elementy[i]
        for nr, w in enumerate(warianty):
            if e["blokady"].get("pozycja"):
                miejsca = [(e["x"], e["y"])]
            elif not stan.miejsca:
                miejsca = [(0.0, 0.0)]
            else:
                miejsca = self._miejsca(stan, w)
            for x, y in miejsca:
                obrys = self._nowy_obrys(stan, w, x, y)
                if self._sciany(stan, w, x, y, obrys) is None:
                    continue
                h = max(stan.wysokosc, self._wlasna_wysokosc(w))
                if self.w_gabarytach(obrys, h):
                    yield self.ocena(obrys, h, stan.kara), nr, x, y

    def _wlasna_wysokosc(self, w):
        return 0.5 - w.dol if w.na_pokrywie else w.gora + luz_nad_elementami(self.p)

    @staticmethod
    def _nowy_obrys(stan, w, x, y):
        o, b = stan.obrys, w.obrys
        return (min(o[0], b[0] + x), min(o[1], b[1] + y), max(o[2], b[2] + x), max(o[3], b[3] + y))

    def _miejsca(self, stan, w):
        """Położenia przylegające do już ustawionych: wyrównane do krawędzi, osi albo tuż obok."""
        xs, ys, g = set(), set(), self.z.siatka
        for j, nr, px, py in stan.miejsca:
            b = self.elementy[j][1][nr]
            for zbior, k, p in ((xs, 0, px), (ys, 1, py)):
                a0, a1, b0, b1 = w.obrys[k], w.obrys[k + 2], b.obrys[k] + p, b.obrys[k + 2] + p
                obok = b.zasieg[k + 2] + p + self.odstep - w.zasieg[k], b.zasieg[k] + p - self.odstep - w.zasieg[k + 2]
                for v in (b0 - a0, b1 - a1, *obok, (b0 + b1 - a0 - a1) / 2):
                    zbior.update((math.floor(v / g) * g, math.ceil(v / g) * g))
        self._miejsca_przy_scianach(stan, w, xs, ys)
        self._miejsca_na_osi(stan, w, xs, ys)
        return [(x, y) for x in sorted(xs) for y in sorted(ys)]

    def _miejsca_na_osi(self, stan, w, xs, ys):
        """Gniazdo USB i dławik, przez który idzie wtyczka, stoją tuż przy sobie na jednej osi."""
        for j, nr, px, py in stan.miejsca:
            b = self.elementy[j][1][nr]
            osie = _wspolna_os(w, b)
            if not osie:
                continue
            swoje, cudze, sciana, w_glab = osie
            k, na_zewnatrz = (1 if sciana[0] == "x" else 0), (sciana[1] == "+")
            wzdluz, glab = ((ys, xs) if k else (xs, ys))
            wzdluz.clear()
            wzdluz.add(cudze.punkt[k] + (px, py)[k] - swoje.punkt[k])
            if w_glab:
                g, p = 1 - k, (px, py)[1 - k]
                glab.clear()      # liczą się twarde części: zapas na zgięcie przewodu dławika jest tu niepotrzebny
                glab.add(min(q[g] for q in b.twarde) + p - self.odstep - max(q[g + 3] for q in w.twarde) if na_zewnatrz else
                         max(q[g + 3] for q in b.twarde) + p + self.odstep - min(q[g] for q in w.twarde))

    def _miejsca_przy_scianach(self, stan, w, xs, ys):
        """Złącze wyznacza położenie dokładnie, poza siatką: ścianka jest jedna dla wszystkich."""
        for z, plaszczyzna in w.sciany:
            i = BOCZNE.index(z.sciana)
            zbior = xs if i < 2 else ys
            ustalona = dict(stan.sciany).get(z.sciana)
            skraj = stan.obrys[(0, 2, 1, 3)[i]]
            zbior.clear()
            zbior.add((skraj if ustalona is None else ustalona) - plaszczyzna)
            nadmiar = w.obrys[(0, 2, 1, 3)[i]] - plaszczyzna
            if ustalona is None and abs(nadmiar) > 0.01:
                zbior.add(skraj - plaszczyzna - nadmiar)
            if ustalona is None and self.ostroznie:
                # Ścianka odsunięta o szerokość słupka robi w narożu miejsce na śrubę pokrywy.
                zbior.add(skraj - plaszczyzna + (self.pas if z.sciana[1] == "+" else -self.pas))

    def _sciany(self, stan, w, x, y, obrys):
        """Aktualizuje położenie ścianek ze złączami; None, gdy coś by przez nie przechodziło."""
        sciany = dict(stan.sciany)
        for z, plaszczyzna in w.sciany:
            s = plaszczyzna + (x if z.sciana[0] == "x" else y)
            if abs(sciany.setdefault(z.sciana, s) - s) > 0.05:
                return None
        for sciana, s in sciany.items():
            skraj = obrys[(0, 2, 1, 3)[BOCZNE.index(sciana)]]
            if (skraj - s) * (1 if sciana[1] == "+" else -1) > 0.05:
                return None
        return tuple(sorted(sciany.items()))

    def sprawdz(self, stan, i, nr, x, y):
        """Pełna kontrola kandydata; zwraca nowy stan albo None."""
        self.wynik.sprawdzono += 1
        w = self.elementy[i][1][nr]
        h, kara = max(stan.wysokosc, self._wlasna_wysokosc(w)), stan.kara
        for j, nj, px, py in stan.miejsca:
            b = self.elementy[j][1][nj]
            dx, dy = x - px, y - py
            if w.na_pokrywie != b.na_pokrywie:
                dolny, gorny, px_, py_ = (w, b, dx, dy) if not w.na_pokrywie else (b, w, -dx, -dy)
                if _zderza(dolny.czolo, gorny.twarde + gorny.czolo, px_, py_, 0):
                    return None      # wyświetlacz zasłoniłby diodę, która ma świecić przez pokrywę
                if gorny.slupy and _zderza(dolny.twarde + dolny.miekkie, gorny.slupy, px_, py_, self.p["luz_plytki"]):
                    return None
                nakrycie = self._wysokosc_pary(dolny, gorny, px_, py_)
                if nakrycie:
                    h, kara = max(h, nakrycie), kara + KARA_NAKRYCIA.get(self.z.cel, 0.0)
            elif w.na_pokrywie and (_zderza(w.czolo, b.twarde + b.czolo, dx, dy, 0) or _zderza(w.twarde, b.czolo, dx, dy, 0)):
                return None
            elif _wspolna_os(w, b):
                if _zderza(w.twarde, b.twarde, dx, dy, 0):      # przewód dławika ma sięgać gniazda, więc liczą się tylko twarde części
                    return None
            elif (_zderza(w.twarde, b.twarde, dx, dy, self.odstep) or _zderza(w.twarde, b.miekkie, dx, dy, 0)
                  or _zderza(w.miekkie, b.twarde, dx, dy, 0) or _zderza(w.miekkie, b.miekkie, dx, dy, 0)):
                return None
            if _zderza(w.anteny, b.twarde, dx, dy, 0) or _zderza(w.twarde, b.anteny, dx, dy, 0):
                kara += KARA_ANTENY
        obrys = self._nowy_obrys(stan, w, x, y)
        if not self.w_gabarytach(obrys, h):
            return None
        miejsca, sciany = stan.miejsca + ((i, nr, x, y),), self._sciany(stan, w, x, y, obrys)
        naroza = self._kara_narozy(miejsca, sciany)
        return None if naroza and self.ostroznie else Stan(miejsca, obrys, sciany, h, kara, naroza)

    def _kara_narozy(self, miejsca, sciany):
        """Ścianek ze złączami nie wolno odsunąć, więc naroże między nimi musi mieć miejsce na słupek śruby."""
        s, kara = dict(sciany), 0.0
        for a, zx in (("x-", 1), ("x+", -1)):
            for b, zy in (("y-", 1), ("y+", -1)):
                if not self.pas or a not in s or b not in s:
                    continue
                (x0, x1), (y0, y1) = sorted((s[a], s[a] + zx * self.pas)), sorted((s[b], s[b] + zy * self.pas))
                slupek = [(x0, y0, -1e4, x1, y1, 1e4)]
                if any(_zderza(self.elementy[j][1][nr].twarde, slupek, x, y, 0) for j, nr, x, y in miejsca):
                    kara += KARA_NAROZA
        return kara

    def _wysokosc_pary(self, dolny, gorny, dx, dy):
        """Wysokość wymuszona przez element dna stojący pod elementem pokrywy (0, gdy się mijają)."""
        h = 0.0
        for miekki_d, zestaw_d in ((False, dolny.twarde), (True, dolny.miekkie)):
            for miekki_g, zestaw_g in ((False, gorny.twarde), (True, gorny.miekkie)):
                luz = 0.0 if miekki_d or miekki_g else self.odstep
                for a in zestaw_d:
                    a = _przesun(a, dx, dy)
                    for b in zestaw_g:
                        if a[0] < b[3] - 0.01 and b[0] < a[3] - 0.01 and a[1] < b[4] - 0.01 and b[1] < a[4] - 0.01:
                            h = max(h, a[5] - b[2] + luz)
        return h


# ------------------------------------------------------------------ przebieg

def szukaj(zadanie, wynik):
    """Generator postępu; gotowe propozycje dopisuje do `wynik`.

    Pierwsza próba zakłada, że wsporniki wyświetlacza oprą się o ścianki. Gdy nie da ona
    poprawnego układu, druga zostawia pod nimi miejsce aż do dna, kosztem trochę większej obudowy.
    """
    if not zadanie.projekt["elementy"]:
        raise BrakRozwiazania(T("projekt nie ma elementów"))
    if walidacja.braki(zadanie.projekt):
        raise BrakRozwiazania(T("uzupełnij najpierw brakujące wymiary elementów"))
    yield from _przebieg(zadanie, wynik)
    zapasowe = wynik.propozycje
    if not any(q.raport.bledy for q in zapasowe):
        return
    try:
        yield from _przebieg(zadanie, wynik, ostroznie=True)
    except BrakRozwiazania:
        return
    if any(q.raport.bledy for q in wynik.propozycje):
        wynik.propozycje = sorted(zapasowe + wynik.propozycje, key=lambda q: q.ocena)[:zadanie.ile]
        yield from _sruby_na_zewnatrz(zadanie, wynik)


def _sruby_na_zewnatrz(zadanie, wynik):
    """Gdy żaden układ nie jest poprawny ze śrubami w środku, proponuje przeniesienie ich na zewnątrz; decyduje użytkownik."""
    p = zadanie.projekt["parametry"]
    if p["rodzaj_pokrywy"] != "wkrety" or p["polozenie_srub"] != "wewnatrz":
        return
    dotychczasowe, zmiany = wynik.propozycje, {"polozenie_srub": "na_zewnatrz"}
    projekt = copy.deepcopy(zadanie.projekt)
    projekt["parametry"].update(zmiany)
    try:
        yield from _przebieg(replace(zadanie, projekt=projekt), wynik)
    except BrakRozwiazania:
        pass
    poprawne = [q for q in wynik.propozycje if q not in dotychczasowe and not q.raport.bledy]
    for q in poprawne:
        q.zmiany = zmiany
    wynik.propozycje = poprawne or dotychczasowe


def _przebieg(zadanie, wynik, ostroznie=False):
    s = Szukacz(zadanie, ostroznie)
    s.wynik = wynik
    stany, ile = [Stan()], len(s.elementy)
    for i in range(ile):
        nowe = []
        for postep in _poziom(s, stany, i, nowe):
            yield Postep(0.8 * (i + postep) / ile, f"ustawiam: {s.elementy[i][0]['nazwa']}")
        if not nowe:
            raise BrakRozwiazania(_wyjasnienie(s, i))
        stany = nowe
    yield from _dokoncz(s, stany)


def _poziom(s, stany, i, nowe):
    """Rozwija wiązkę o jeden element: kandydaci od najlepszych, kontrola zderzeń tylko tylu, ilu trzeba."""
    kolejka = []
    for n, stan in enumerate(stany):
        for ocena, nr, x, y in s.rozwin(stan, i):
            kolejka.append((ocena, n, nr, x, y))
        yield 0.3 * (n + 1) / len(stany)
    heapq.heapify(kolejka)
    gotowe, widziane, licznik = [], set(), 0
    while kolejka and len(gotowe) < s.z.wiazka * 3:
        if s.czas_minal() and gotowe:
            break
        ocena, n, nr, x, y = heapq.heappop(kolejka)
        if len(gotowe) >= s.z.wiazka and ocena > sorted(g[0] for g in gotowe)[s.z.wiazka - 1]:
            break
        stan = s.sprawdz(stany[n], i, nr, x, y)
        licznik += 1
        if licznik % 40 == 0:
            yield 0.3 + 0.7 * min(len(gotowe) / s.z.wiazka, 1.0)
        if stan is None:
            continue
        klucz = _klucz(stan)
        if klucz not in widziane:
            widziane.add(klucz)
            gotowe.append((s.ocena(stan.obrys, stan.wysokosc, stan.kara + stan.naroza), len(gotowe), stan))
    nowe += [g[2] for g in sorted(gotowe)[:s.z.wiazka]]


def _klucz(stan):
    """Układy różniące się tylko przesunięciem całości są tym samym układem."""
    x0, y0 = stan.obrys[0], stan.obrys[1]
    return tuple((i, nr, round(x - x0, 1), round(y - y0, 1)) for i, nr, x, y in stan.miejsca)


def _wyjasnienie(s, i):
    e = s.elementy[i][0]
    if any(s.p[k] for k in ("max_dx", "max_dy", "max_dz")):
        return T("nie ma układu mieszczącego się w zadanych gabarytach (zabrakło miejsca na: {0})").format(e['nazwa'])
    if any(x[0]["blokady"].get("pozycja") for x in s.elementy):
        return T("przy obecnych blokadach nie ma miejsca na: {0}").format(e['nazwa'])
    sciany = ", ".join(sorted({NAZWY_SCIAN[z.sciana] for w in s.elementy[i][1] for z, _ in w.sciany}))
    return T("nie ma miejsca na: {0}").format(e['nazwa']) + (T(" przy ściankach: {0}").format(sciany) if sciany else "")


def _dokoncz(s, stany):
    """Dokładna ocena najlepszych stanów: pełny plan z mocowaniami, śrubami i raportem."""
    propozycje, ksztalty, najpierw = [], set(), max(3 * s.z.ile, 10)
    for n, stan in enumerate(stany):
        # Dalsze stany są gorsze, więc sięgamy po nie tylko wtedy, gdy lepsze mają błędy.
        if n >= najpierw and s.z.cel != "przewody" and any(not q.raport.bledy for q in propozycje):
            break
        yield Postep(0.8 + 0.2 * n / len(stany), T("sprawdzam konstrukcję"))
        projekt, plan = _na_wprost_dlawikow(_zastosuj(s, stan))
        # Płytki się przesunęły, więc stare załamania przewodów straciły sens.
        trasowanie.popraw(plan, tylko_automatyczne=False)
        raport = walidacja.sprawdz(plan)
        dx, dy, dz = plan.gabaryty
        if any(b.kod == "gabaryt" for b in raport.bledy):
            continue
        # Ten sam rozmiar i te same ścianki złączy to dla użytkownika ten sam układ, nawet gdy płytka stoi odwrócona.
        klucz = tuple(round(v / 2) for v in (dx, dy, dz)) + tuple(z.sciana for z in plan.zlacza() if z.otwarte)
        if klucz in ksztalty:
            continue
        ksztalty.add(klucz)
        propozycje.append(_oceniona(s, stan, projekt, plan, raport))
    if not propozycje:
        raise BrakRozwiazania(T("po dodaniu ścianek i śrub żaden układ nie mieści się w zadanych gabarytach"))
    # Układ z błędem pokazujemy tylko wtedy, gdy nie ma żadnego poprawnego.
    poprawne = [q for q in propozycje if not q.raport.bledy] or propozycje
    s.wynik.propozycje = sorted(poprawne, key=lambda p: p.ocena)[:s.z.ile]
    yield Postep(1.0, "gotowe")


def _na_wprost_dlawikow(projekt):
    """Szukanie stawia gniazdo USB najwyżej w pobliżu dławika. Osie zgrywamy na koniec, o ile nie dokłada to błędów."""
    plan = konstrukcja.zbuduj(projekt)
    pary = na_wprost.pary(plan.zlacza())
    if not pary:
        return projekt, plan
    nowy = copy.deepcopy(projekt)
    for gniazdo, dlawik in pary:
        na_wprost.ustaw(nowy, gniazdo, dlawik)
    nowy_plan = konstrukcja.zbuduj(nowy)
    gorszy = len(walidacja.sprawdz(nowy_plan).bledy) > len(walidacja.sprawdz(plan).bledy)
    return (projekt, plan) if gorszy else (nowy, nowy_plan)


def _oceniona(s, stan, projekt, plan, raport):
    o, sciana = plan.obrys_zewnetrzny, s.p["sciana"]
    ocena = s.ocena((o[0] + sciana, o[1] + sciana, o[2] - sciana, o[3] - sciana), plan.wnetrze.h, stan.kara)
    q = Propozycja(projekt, plan, raport, 0.0, trasowanie.dlugosc(plan))
    if s.z.cel == "przewody":
        ocena = 1000.0 * q.przewody + ocena / 1000.0
    elif s.z.cel == "material":
        ocena = material_skorupy(plan) * (1 + stan.kara)
    q.ocena = ocena * (1 + KARA_BLEDU * len(raport.bledy) + KARA_OSTRZEZENIA * len(q.ostrzezenia) + KARA_PRZEWODU * q.przewody)
    return q


def material_skorupy(plan):
    """Objętość ścianek, dna i pokrywy w mm³; słupki i szyny są przy niej pomijalne."""
    w = plan.wnetrze
    return 1000.0 * plan.objetosc - (w.x1 - w.x0) * (w.y1 - w.y0) * w.h


def _zastosuj(s, stan):
    projekt = copy.deepcopy(s.z.projekt)
    elementy = {e["id"]: e for e in projekt["elementy"]}
    for i, nr, x, y in stan.miejsca:
        e = elementy[s.elementy[i][0]["id"]]
        if not e["blokady"].get("pozycja"):
            e.update(x=round(x, 3), y=round(y, 3), kat=s.elementy[i][1][nr].kat)
    return projekt


def rozwiaz(zadanie):
    """Wersja bez interfejsu: wykonuje całe szukanie i zwraca wynik."""
    wynik = Wynik()
    for _ in szukaj(zadanie, wynik):
        pass
    return wynik


