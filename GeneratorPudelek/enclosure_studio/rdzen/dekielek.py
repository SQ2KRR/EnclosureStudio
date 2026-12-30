"""Dekielki rury: nakręcany w jednej części, tarcza z nakrętką oraz płaski na wkręty.

Wszystko liczymy wzdłuż osi `a` jednego końca: zero to czoło rury, plus
prowadzi na zewnątrz. Gwint jest na zewnątrz rury, więc nic nie zwęża otworu,
przez który wsuwa się szufladę. Dokręcanie kończy stożkowy opór na rurze:
to on, a nie siła ręki, ustala ścisk uszczelki.
"""

import math
from dataclasses import dataclass, field

from . import wkrety
from .ksztalty import DODAJ, OTWOR, PODCIECIE, gwint, gwint_zewnetrzny, pudlo, walec, kopula
from .przestrzen import Uklad
from enclosure_studio.jezyk import T

RODZAJE = {"auto": T("Dobierz"), "wkrecany": T("Nakręcany"), "dwuczesciowy": T("Tarcza i nakrętka"), "wkrety": T("Na wkręty — szeroki kołnierz"), "kompaktowy": T("Na wkręty — kompaktowy płaski"), "stozkowy": T("Na wkręty — stożek"), "sonda": T("Na wkręty — końcówka sondy"), "kopula": T("Na wkręty — półkulisty")}
KOMPAKTOWE = ("kompaktowy", "stozkowy", "sonda", "kopula")
SRUBOWE = ("wkrety", *KOMPAKTOWE)
KONCE = {"x-": "lewy", "x+": "prawy"}
SKOK = 1.5               # ten skok wychodzi Stefanowi z drukarki dobrze
GLEBOKOSC_WEWN, GLEBOKOSC_ZEWN = 0.5413 * SKOK, 0.6134 * SKOK      # ISO 68-1: gwint wewnętrzny i zewnętrzny
FAZA_RURY = 1.0
OPOR = 1.6               # wysokość stożkowego kołnierza, na którym zatrzymuje się nakrętka
WEJSCIE_OPORU = 1.0
POCZATEK_GWINTU = 0.5    # zwoje rury kończą się tyle przed oporem
PODTOCZENIE = 2.0          # pełna średnica rury przy oporze nie ma zwojów, więc nakrętka też ich tam nie ma
SCIANKA_NAKRETKI = 2.4
GLEBOKOSC_ZLOBKA, PROMIEN_ZLOBKA, ROZSTAW_ZLOBKOW = 0.8, 2.2, 9.0
RANT_TARCZY = 1.6        # walcowa część tarczy; dalej jest stożek, na który naciska nakrętka
LUZ_TARCZY = 0.2
UCHWYTY = {"zlobki": T("Żłobki"), "gladki": T("Gładki")}
FAZA_LICA = 0.8
SZER_USZCZELKI_KOLNIERZA = 3.0      # uszczelka dekielka na wkręty leży na kołnierzu, więc może być szersza niż ścianka
WCHODZI, POD_USZCZELKA = 0.3, 0.2
ROZSTAW_WKRETOW = 48.0
NA_KONCACH = (T("opór dekielka"), T("kołnierz rury"), T("nakrętka"), "tarcza", "dekielek", T("uszczelka dekielka"), T("ząb tarczy"))      # to, co stoi poza wnętrzem rury
ZEBRO_SZER, ZEBRO_WYS, LUZ_ZEBRA = 2.4, 2.4, 0.3
ZAB, ZAB_DL = 2.4, 3.5   # para zębów tarczy obejmuje żebro rury


@dataclass
class Dekielek:
    """Wymiary jednego końca rury."""

    koniec: str                 # "x-" albo "x+"
    rodzaj: str                 # wkrecany, dwuczesciowy, wkrety
    rw: float                   # promień wnętrza rury
    rz: float                   # promień zewnętrzny rury
    grubosc: float
    uszczelka: float            # grubość TPU przed ściśnięciem; 0 = bez uszczelki
    scisk: float
    dl_gwintu: float
    luz: float
    polaczenie: object = None
    wglebienie: float = 0.0
    wkrety: list = field(default_factory=list)      # [(y, z)] we własnym układzie końca

    nos_sr: float = 8.0
    nos_dl: float = 8.0
    nos_otwor: float = 5.0
    stozek_dl: float = 0.0

    @property
    def r_nosa(self):
        return min(self.nos_sr / 2, self.rz - 1.0, max(2.0, self.r_wkretow - self.r_lba - 0.5))

    @property
    def r_kieszeni(self):
        return min(self.nos_otwor / 2, self.r_nosa - 1.2)

    @property
    def dl_stozka(self):
        return self.stozek_dl or self.rz - self.r_nosa

    @property
    def kompaktowy(self):
        return self.rodzaj in KOMPAKTOWE

    @property
    def r_slupka(self):
        return max(self.polaczenie.wkret["slupek"] / 2, self.polaczenie.wkret["przelot"] / 2 + 1.0)

    @property
    def r_lba(self):
        return self.polaczenie.wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA

    @property
    def dodatkowa_dl(self):
        return self.dl_stozka if self.rodzaj == "stozkowy" else self.dl_stozka + self.nos_dl if self.rodzaj == "sonda" else self.rz if self.rodzaj == "kopula" else 0.0

    @property
    def nazwa(self):
        return KONCE[self.koniec]

    @property
    def tk(self):
        """Grubość uszczelki po dokręceniu, czyli odstęp czoła rury od dekielka."""
        return self.uszczelka * (1 - self.scisk / 100)

    @property
    def rdzen(self):
        """Promień między wierzchołkami gwintu nakrętki."""
        return self.rz - GLEBOKOSC_WEWN + self.luz

    @property
    def r_tarczy(self):
        return self.rdzen - LUZ_TARCZY

    @property
    def r_nakretki(self):
        return self.rz + self.luz + SCIANKA_NAKRETKI + GLEBOKOSC_ZLOBKA

    @property
    def r_uszczelki(self):
        """(promień wewnętrzny, zewnętrzny) uszczelki."""
        if self.kompaktowy:
            return self.rw + 0.25, self.rz - 0.35
        if self.rodzaj == "wkrety":
            return self.rw - WCHODZI, self.rw + SZER_USZCZELKI_KOLNIERZA - POD_USZCZELKA
        return self.rw - WCHODZI, self.rdzen - POD_USZCZELKA

    @property
    def r_wkretow(self):
        w = self.polaczenie.wkret
        if self.kompaktowy:
            return min(self.rz - max(self.r_slupka, self.r_lba) - 0.3, self.rw - w["przelot"] / 2 - 0.45)
        return max(self.rw + SZER_USZCZELKI_KOLNIERZA + 1.2 + w["przelot"] / 2, self.rz + w["otwor"] / 2 + 0.6)

    @property
    def r_kolnierza(self):
        if self.kompaktowy:
            return self.rz
        w = self.polaczenie.wkret
        return self.r_wkretow + max(w["slupek"] / 2, w["srednica_lba"] / 2 + wkrety.LUZ_LBA + 0.8)

    @property
    def r_najwiekszy(self):
        return self.r_kolnierza if self.rodzaj in SRUBOWE else self.r_nakretki

    @property
    def r_plaski(self):
        """Promień płaskiego lica, na którym mogą stać złącza."""
        if self.rodzaj in SRUBOWE:
            return self.r_wkretow - self.polaczenie.wkret["srednica_lba"] / 2 - 1.5
        return self.r_tarczy - (self.grubosc - RANT_TARCZY) if self.rodzaj == "dwuczesciowy" else self.r_nakretki - FAZA_LICA

    @property
    def lico(self):
        """Położenie zewnętrznego lica dekielka na osi `a`."""
        return self.tk + self.grubosc + self.dodatkowa_dl

    @property
    def na_rurze(self):
        """Jak daleko od czoła rury sięgają gwint z oporem albo kołnierz ze skosem."""
        if self.kompaktowy:
            return self.wys_kolnierza
        if self.rodzaj == "wkrety":
            return self.wys_kolnierza + self.r_kolnierza - self.rz
        return self.dl_gwintu + 2 * OPOR + 0.8

    @property
    def wys_kolnierza(self):
        return self.polaczenie.glebokosc + 1.5

    def uklad(self, rura):
        """Oś z na zewnątrz rury, y w górę; zero na czole rury."""
        z = 1.0 if self.koniec == "x+" else -1.0
        x = rura.x1 - self.tk if self.koniec == "x+" else rura.x0 + self.tk
        return Uklad(((0.0, 0.0, z), (z, 0.0, 0.0), (0.0, 1.0, 0.0)), (x, rura.y, rura.z))


def czesc_tarczy(koniec):
    return f"dekielek_{KONCE[koniec]}"


def czesc_nakretki(koniec):
    return f"nakretka_{'lewa' if koniec == 'x-' else 'prawa'}"


def czesc_uszczelki(koniec):
    return f"uszczelka_{'lewa' if koniec == 'x-' else 'prawa'}"


def dobierz_rodzaj(wybor, ma_zlacza):
    """Złącza nie mogą się kręcić razem z dekielkiem: skręciłyby przewody, a otwór minąłby gniazdo płytki."""
    if wybor == "auto":
        return ("dwuczesciowy" if ma_zlacza else "wkrecany"), ""
    if wybor in ("stozkowy", "sonda", "kopula") and ma_zlacza:
        return "kompaktowy", T("ma złącza; zastosowano płaskie lico kompaktowe zamiast stożka")
    if wybor == "wkrecany" and ma_zlacza:
        return "dwuczesciowy", T("ma złącza, a nakręcany skręciłby przewody; program wziął tarczę z nakrętką")
    return wybor, ""


def policz(p, koniec, rodzaj, rw, wkret):
    d = Dekielek(koniec, rodzaj, rw, rw + p["rura_sciana"], p["dekielek_gr"], p["rura_usz_gr"] if p["uszczelnienie"] else 0.0, p["rura_usz_scisk"], p["dekielek_gwint"], p["luz_dekielka"])
    if rodzaj not in SRUBOWE:
        return d
    if not wkret:
        raise ValueError(T("nieznany wkręt pokrywy „{0}”").format(p['wkret_pokrywy']))
    # Łeb schodzi tak głęboko, żeby śruba złapała w kołnierzu pełne zazębienie, a nie tylko tyle, ile wystaje spod grubego dekielka.
    calosc = d.tk + d.grubosc
    zeby_zlapal = calosc - (wkret["dlugosc"] - wkret["min_zazebienie"] - 0.3)
    d.wglebienie = min(max(wkrety.zaglebienie_lba(wkret, d.grubosc), zeby_zlapal), calosc - wkrety.MIN_POD_LBEM)
    pod_lbem = calosc - d.wglebienie
    d.nos_sr, d.nos_dl, d.nos_otwor, d.stozek_dl = (p.get("dekielek_nos_sr", 8.0), p.get("dekielek_nos_dl", 8.0), p.get("dekielek_nos_otwor", 5.0), p.get("dekielek_stozek_dl", 0.0))
    d.polaczenie = wkrety.dobierz(wkret, pod_lbem, wkrety.potrzebny_material(wkret, pod_lbem) + 0.01)
    r = d.r_wkretow
    ile = max(3 if d.kompaktowy else 4, math.ceil(2 * math.pi * r / ROZSTAW_WKRETOW))
    d.wkrety = [(r * math.cos(t), r * math.sin(t)) for t in (math.pi / ile + 2 * math.pi * k / ile for k in range(ile))]
    return d


def odjecie_promienia(p, rodzaj, wkret):
    """O ile płaskie lico jest mniejsze od wnętrza rury; stałe dla wszystkich średnic."""
    d = policz(p, "x-", rodzaj, 100.0, wkret)
    return d.rw - d.r_plaski


# ------------------------------------------------------------------ rura

def na_rurze(d, rura):
    """Gwint z oporem albo kołnierz: kształty dodawane do pełnego walca rury i zwoje do nacięcia."""
    u = d.uklad(rura)
    if d.kompaktowy:
        return _slupki(d, rura, u)
    if d.rodzaj == "wkrety":
        return _kolnierz(d, rura, u)
    dol = -d.dl_gwintu
    return [walec("korpus", DODAJ, 0, 0, d.rz, dol, dol - OPOR, u, T("opór dekielka"), rozszerzenie=OPOR),
            walec("korpus", DODAJ, 0, 0, d.rz + OPOR, dol - OPOR - 0.8, dol - OPOR, u, T("opór dekielka")),
            walec("korpus", DODAJ, 0, 0, d.rz, dol - 2 * OPOR - 0.8, dol - OPOR - 0.8, u, T("opór dekielka"), rozszerzenie=OPOR),
            gwint_zewnetrzny("korpus", d.rz - GLEBOKOSC_ZEWN, d.rz, SKOK, dol + POCZATEK_GWINTU, 1.0, u, T("gwint rury"))]


def _kolnierz(d, rura, u):
    rk, h, skos = d.r_kolnierza, d.wys_kolnierza, d.r_kolnierza - d.rz
    r = wkrety.srednica_otworu(d.polaczenie.wkret, rura.kompensacja) / 2
    return [walec("korpus", DODAJ, 0, 0, rk, -h, 0, u, T("kołnierz rury")),
            walec("korpus", DODAJ, 0, 0, d.rz, -h - skos, -h, u, T("kołnierz rury"), rozszerzenie=skos),
            *(walec("korpus", OTWOR, x, y, r, -d.polaczenie.glebokosc, 0.01, u, T("otwór śruby dekielka")) for x, y in d.wkrety)]


def _slupki(d, rura, u):
    """Słupki od środka, miejscowo połączone ze ścianką. Nie powiększają obrysu rury."""
    wynik = []
    r_otworu = wkrety.srednica_otworu(d.polaczenie.wkret, rura.kompensacja) / 2
    for x, y in d.wkrety:
        # Most łączy słupek ze ścianką również przy grubych rurach.
        kat = math.atan2(y, x)
        a = (x, y)
        b = ((d.rw + 0.75) * math.cos(kat), (d.rw + 0.75) * math.sin(kat))
        from .ksztalty import otoczka
        wynik += [otoczka("korpus", DODAJ, a, d.r_slupka, b, 0.5,
                          -d.wys_kolnierza, 0, u, T("słupek kompaktowego dekielka")),
                  walec("korpus", OTWOR, x, y, r_otworu, -d.polaczenie.glebokosc, 0.05, u, T("otwór śruby dekielka"))]
    return wynik


# ------------------------------------------------------------------ części dekielka

def ksztalty(d, rura):
    """Dekielek, jego nakrętka i uszczelka w położeniu zmontowanym."""
    u = d.uklad(rura)
    wynik = (_kompaktowy if d.kompaktowy else {"wkrecany": _nakrecany, "dwuczesciowy": _z_nakretka, "wkrety": _na_wkrety}[d.rodzaj])(d, rura, u)
    if d.uszczelka:
        nazwa, (od, do) = czesc_uszczelki(d.koniec), d.r_uszczelki
        # Rysujemy ją w grubości przed ściśnięciem, bo taka trafia do druku.
        wynik += [walec(nazwa, DODAJ, 0, 0, do, 0.0, d.uszczelka, u, T("uszczelka dekielka")), walec(nazwa, OTWOR, 0, 0, od, -1.0, d.uszczelka + 1.0, u, T("światło uszczelki"))]
    return wynik


def _nakrecany(d, rura, u):
    czesc = czesc_tarczy(d.koniec)
    return _obudowa_nakretki(d, rura, u, czesc) + [walec(czesc, OTWOR, 0, 0, d.rdzen, _dol(d) - 1, d.tk, u, T("wnętrze dekielka"))]


def _z_nakretka(d, rura, u):
    nakretka, tarcza = czesc_nakretki(d.koniec), czesc_tarczy(d.koniec)
    stozek = d.grubosc - RANT_TARCZY
    rant = d.tk + RANT_TARCZY
    return _obudowa_nakretki(d, rura, u, nakretka) + [
        walec(nakretka, OTWOR, 0, 0, d.rdzen, _dol(d) - 1, rant, u, T("wnętrze nakrętki")),
        walec(nakretka, OTWOR, 0, 0, d.r_tarczy - stozek, d.lico, rant, u, T("stożek nakrętki"), rozszerzenie=stozek),
        walec(nakretka, OTWOR, 0, 0, d.r_tarczy - stozek, d.lico - 0.01, d.lico + 1, u, T("okno nakrętki")),
        walec(tarcza, DODAJ, 0, 0, d.r_tarczy, d.tk, rant, u, "tarcza"),
        walec(tarcza, DODAJ, 0, 0, d.r_tarczy - stozek, d.lico, rant, u, "tarcza", rozszerzenie=stozek),
        *_zeby(d, rura, tarcza)]


def _dol(d):
    return -d.dl_gwintu - WEJSCIE_OPORU


def _obudowa_nakretki(d, rura, u, czesc):
    """Pełny walec z gwintem, podcięciem i wejściem na opór rury; rdzeń wycina dopiero dana część."""
    r, dol = d.r_nakretki, _dol(d)
    wynik = [walec(czesc, DODAJ, 0, 0, r, dol, d.lico - FAZA_LICA, u, T("nakrętka")),
             walec(czesc, DODAJ, 0, 0, r - FAZA_LICA, d.lico, d.lico - FAZA_LICA, u, T("nakrętka"), rozszerzenie=FAZA_LICA),
             # Pół skoku różnicy względem gwintu rury: w złożeniu wierzchołek wypada wtedy w bruździe.
             gwint(czesc, 0, 0, d.rdzen, d.rz + d.luz, SKOK, -d.dl_gwintu + POCZATEK_GWINTU - 2.5 * SKOK, d.tk - 0.2, u, T("gwint nakrętki"), zarys=(60.0, None)),
             walec(czesc, OTWOR, 0, 0, d.rz + d.luz + 0.05, dol - 1, dol + WEJSCIE_OPORU + PODTOCZENIE, u, T("podcięcie gwintu")),
             walec(czesc, OTWOR, 0, 0, d.rz, -d.dl_gwintu, dol, u, T("wejście na opór"), rozszerzenie=WEJSCIE_OPORU)]
    if rura.uchwyt == "zlobki":
        ile = round(2 * math.pi * r / ROZSTAW_ZLOBKOW)
        osie = [(r + PROMIEN_ZLOBKA - GLEBOKOSC_ZLOBKA, 2 * math.pi * k / ile) for k in range(ile)]
        wynik += [walec(czesc, OTWOR, q * math.cos(t), q * math.sin(t), PROMIEN_ZLOBKA, dol - 1, d.lico + 1, u, T("żłobek")) for q, t in osie]
    return wynik


def _na_wkrety(d, rura, u):
    # Własna grupa kształtów: gniazdo uszczelki ma wybrać sam dekielek, a nie mufę anteny, która z niego wyrasta.
    czesc, r, w, grupa = czesc_tarczy(d.koniec), d.r_kolnierza, d.polaczenie.wkret, "dekielek"
    wynik = [walec(czesc, DODAJ, 0, 0, r, 0.0, d.lico - FAZA_LICA, u, "dekielek", grupa),
             walec(czesc, DODAJ, 0, 0, r - FAZA_LICA, d.lico, d.lico - FAZA_LICA, u, "dekielek", grupa, FAZA_LICA)]
    if d.tk:
        wynik.append(walec(czesc, PODCIECIE, 0, 0, d.rw + SZER_USZCZELKI_KOLNIERZA, -1.0, d.tk, u, T("gniazdo uszczelki"), grupa))
    for x, y in d.wkrety:
        wynik += [walec(czesc, OTWOR, x, y, w["przelot"] / 2, -1.0, d.lico + 1, u, T("przelot śruby dekielka")),
                  walec(czesc, OTWOR, x, y, w["srednica_lba"] / 2 + wkrety.LUZ_LBA, d.lico - d.wglebienie, d.lico + 1, u, T("zagłębienie łba"))]
    return wynik


def _kompaktowy(d, rura, u):
    czesc, w = czesc_tarczy(d.koniec), d.polaczenie.wkret
    baza = d.tk + d.grubosc
    wynik = [walec(czesc, DODAJ, 0, 0, d.rz, d.tk, baza, u, "dekielek")]
    if d.tk:
        # Pełne wewnętrzne lico opiera się o słupki, a zewnętrzny pierścień
        # pozostawia miejsce na TPU. Duże płaskie lico ułatwia druk od środka.
        wynik.append(walec(czesc, DODAJ, 0, 0, d.rw - 0.1, 0, d.tk + 0.05, u, T("opór ścisku dekielka")))
    if d.rodzaj == "kopula":
        wynik.append(kopula(czesc, 0, 0, d.rz, baza - 0.02, d.lico, u, "dekielek"))
    elif d.dodatkowa_dl:
        koniec = baza + d.dl_stozka
        wynik.append(walec(czesc, DODAJ, 0, 0, d.r_nosa, koniec, baza - 0.05, u, "dekielek", rozszerzenie=d.rz - d.r_nosa))
        if d.rodzaj == "sonda":
            wynik += [walec(czesc, DODAJ, 0, 0, d.r_nosa, koniec - 0.05, d.lico, u, "dekielek"),
                       walec(czesc, OTWOR, 0, 0, d.r_kieszeni, d.tk - 0.1, d.lico - 1.2, u, T("kieszeń czujnika sondy"))]
    for x, y in d.wkrety:
        wynik += [walec(czesc, OTWOR, x, y, w["przelot"] / 2, -1.0, d.lico + 1, u, T("przelot śruby dekielka")),
                  walec(czesc, OTWOR, x, y, d.r_lba, baza - d.wglebienie, d.lico + 1, u, T("zagłębienie łba"))]
    return wynik


# ------------------------------------------------------------------ żebro ustalające

def uklad_promienia(rura, kat, x=0.0):
    """Oś x układu wskazuje od osi rury na zewnątrz pod kątem `kat`, z biegnie wzdłuż rury."""
    c, s = math.cos(kat), math.sin(kat)
    return Uklad(((0.0, 0.0, 1.0), (c, -s, 0.0), (s, c, 0.0)), (x, rura.y, rura.z))


def zebro(rura):
    """Żebro wzdłuż rury, na które wchodzą zęby tarczy: bez niego tarcza obróciłaby się przy dokręcaniu nakrętki."""
    u = uklad_promienia(rura, rura.kat_zebra)
    return [pudlo("korpus", DODAJ, rura.r - ZEBRO_WYS, -ZEBRO_SZER / 2, rura.r + 1.0, ZEBRO_SZER / 2, rura.czolo("x-"), rura.czolo("x+"), u, T("żebro ustalające"))]


def _zeby(d, rura, czesc):
    if rura.kat_zebra is None:
        return []
    u, od = uklad_promienia(rura, rura.kat_zebra), ZEBRO_SZER / 2 + LUZ_ZEBRA
    czolo, znak = rura.czolo(d.koniec), 1.0 if d.koniec == "x+" else -1.0
    z0, z1 = sorted((czolo - znak * ZAB_DL, czolo + znak * (d.tk + 0.4)))
    return [pudlo(czesc, DODAJ, rura.r - ZEBRO_WYS, min(b * od, b * (od + ZAB)), rura.r - WCHODZI - 0.1, max(b * od, b * (od + ZAB)), z0, z1, u, T("ząb tarczy")) for b in (1, -1)]


def polowa_zeba():
    """Połowa szerokości, którą przy ściance rury zajmuje żebro razem z zębami."""
    return ZEBRO_SZER / 2 + LUZ_ZEBRA + ZAB
