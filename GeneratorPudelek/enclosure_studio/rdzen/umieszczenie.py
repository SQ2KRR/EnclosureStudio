"""Ustawia elementy projektu w układzie obudowy.

Początek układu: górna powierzchnia dna to z = 0. Płytki mocowane do
pokrywy liczą odstęp od jej spodu, więc jadą razem z pokrywą, gdy zmienia
się wysokość wnętrza.
"""

from dataclasses import dataclass, field

from . import gniazdo_anteny
from .przestrzen import BOCZNE, POSTAWY, Bryla, Uklad, mnoz, obejmij, obrot_z, sciana_dla_osi, suma, uklad_osi
from .projekt import postac

SZTYWNE = ("plytka", "twarde", "przelotowe", "rezerwa")     # rezerwa: miejsce, które przy elemencie zajmie sama obudowa
ZARYS = "zarys"             # najmniejszy obrys wnętrza, np. nad komorą akumulatora; leży pod dnem i niczego nie zajmuje
NA_NAKRETKE = ("sma", "gwintowane")     # gniazda przekładane od środka przez ściankę i dokręcane z zewnątrz
W_POKRYWIE = ("okno", "dostep", "glosnik")      # wyprowadzenia, przez które nic nie wystaje


@dataclass(frozen=True)
class Zlacze:
    element: str
    ident: str
    nazwa: str
    rodzaj: str
    punkt: tuple
    os: tuple
    szerokosc: tuple     # kierunek szerokości wtyczki
    wysokosc: tuple
    sciana: str          # None, gdy złącze jest skośne do ścianek
    tryb: str            # auto, przelot, zatyczka, wewnatrz, brak
    gniazdo: dict
    wtyczka: dict
    sciana_od_czola: float
    wtyk_od_czola: float
    panelowe: bool = False      # przykręcane do ścianki, wkładane osobno
    panel: dict = None          # nakrętka, gałka, wnęka i blokada obrotu elementu sterującego
    ustawienia: dict = field(default_factory=dict)      # wybory użytkownika: margines okna, rozmiar przycisku…
    szklo: dict = None          # widoczna szybka wyświetlacza, której okno nie powinno przekraczać
    sygnal: str = ""            # "dioda": świeci do pokrywy zamiast być naciskana
    uszczelka: dict = None      # gwint i kołnierz, na które wchodzi pierścień TPU

    @property
    def otwarte(self):
        """Czy w obudowie jest otwór; wtyczka włożona w środku go nie potrzebuje."""
        return self.tryb not in ("brak", "wewnatrz")

    def plaszczyzna(self):
        """Współrzędna wewnętrznego lica ścianki, przy której złącze pasuje idealnie."""
        i = max(range(3), key=lambda n: abs(self.os[n]))
        return self.punkt[i] + self.os[i] * self.sciana_od_czola


class Umieszczony:
    def __init__(self, e, postac_, uklad):
        self.e, self.id, self.postac, self.uklad = e, e["id"], postac_, uklad
        self.bryly = postac_.bryly(uklad, e["id"])
        self.strefy = postac_.strefy(uklad, e["id"])
        self.zlacza = [_zlacze(e, postac_, uklad, z) for z in postac_.definicja.get("zlacza", [])]
        self.bryly += [_wtyczka_w_srodku(z) for z in self.zlacza if z.tryb == "wewnatrz" and z.wtyczka]
        self.przylacza = {p["id"]: (p["nazwa"], uklad.punkt(postac_.punkt(p["punkt"])))
                          for p in postac_.definicja.get("przylacza", [])}

    @property
    def na_pokrywie(self):
        return self.e["montaz"] == "pokrywa"

    @property
    def w_korpusie(self):
        """Czy element zostaje w korpusie po zdjęciu pokrywy."""
        return not self.na_pokrywie or self.postac.mocowanie(self.e["mocowanie"])["rodzaj"] in ("wsporniki", "ramka")

    def sztywne(self):
        return [b for b in self.bryly if b.rola in SZTYWNE]

    def wewnetrzne(self):
        """Bryły, które muszą się zmieścić w środku; złącza z otwartym wyprowadzeniem mogą wystawać."""
        wychodzi = any(z.otwarte and z.rodzaj not in W_POKRYWIE for z in self.zlacza)
        return [b for b in self.bryly if not (b.rola in ("przelotowe", "na_panelu") and wychodzi)]


def _wtyczka_w_srodku(z):
    """Miejsce na wtyczkę z zagiętym przewodem, gdy złącza używa się wewnątrz obudowy."""
    szer, wys = (z.wtyczka.get(k, z.wtyczka.get("srednica")) / 2 for k in ("szer", "wys"))
    od = max(z.wtyk_od_czola, 0.0)
    return Bryla(f"wtyczka: {z.nazwa}", "przewody", (-szer, -wys, od), (szer, wys, z.wtyk_od_czola + z.wtyczka["dlugosc"]),
                 uklad_osi(z.punkt, z.szerokosc, z.wysokosc, z.os), barwa="#1C1F23", wlasciciel=z.element)


def obrot_elementu(e):
    return mnoz(obrot_z(e["kat"]), POSTAWY[e["postawa"]])


def umiesc(projekt, e, wysokosc=0.0, postac_=None):
    p = postac_ or postac(projekt, e)
    obrot = obrot_elementu(e)
    od, do = p.baza()
    naroza = [Uklad(obrot).punkt((x, y, z)) for x in (od[0], do[0]) for y in (od[1], do[1]) for z in (od[2], do[2])]
    najnizej = min(n[2] for n in naroza)
    srodek = [(min(n[i] for n in naroza) + max(n[i] for n in naroza)) / 2 for i in range(2)]
    z = e["z"]
    if e["montaz"] == "pokrywa":
        z = wysokosc - e["z"] - _przy_pokrywie(p, e, obrot, najnizej)
    u = Umieszczony(e, p, Uklad(obrot, (e["x"] - srodek[0], e["y"] - srodek[1], z - najnizej)))
    _wysun_na_lico(projekt["parametry"], u)
    brak = max((gniazdo_anteny.brak_pod_osia(projekt["parametry"], q) for q in u.zlacza
                if q.rodzaj == gniazdo_anteny.RODZAJ and q.otwarte and q.sciana in BOCZNE), default=0.0)
    if brak:
        return Umieszczony(e, p, u.uklad.przesuniety((0, 0, brak)))
    if e["montaz"] == "dno" and e["mocowanie"].get("dopasuj_okno"):
        okna = [q for q in u.zlacza if q.rodzaj == "okno" and q.sciana == "pokrywa" and q.otwarte]
        if okna:
            # Najpierw zapewnij miejsce pod płytką i przewodami, następnie dosuń do pokrywy.
            dol = min(b.dol[2] for b in u.wewnetrzne())
            dz = max(0.0, 0.5 - dol)
            if wysokosc > 0:
                dz = max(dz, wysokosc - max(q.plaszczyzna() for q in okna))
            u = Umieszczony(e, p, u.uklad.przesuniety((0, 0, dz)))
    return u


def _wysun_na_lico(p, u):
    """Czoło miernika albo klawiatura leży na zewnętrznym licu, więc jej miejsce zależy od grubości ścianki, której definicja nie zna."""
    z = next((z for z in u.zlacza if z.panelowe and z.otwarte), None)
    if z is None or not any(b.rola == "na_panelu" for b in u.bryly):
        return
    grubosc = p["pokrywa"] if z.sciana == "pokrywa" else p["sciana"]
    u.bryly = [b.przesunieta(tuple(grubosc * q for q in z.os)) if b.rola == "na_panelu" else b for b in u.bryly]


def _przy_pokrywie(p, e, obrot, najnizej):
    """Wysokość miejsca, które ma dotknąć pokrywy: najwyższy element albo lico korpusu elementu sterującego."""
    antena = next((z for z in p.definicja.get("zlacza", []) if z["rodzaj"] == gniazdo_anteny.RODZAJ), None)
    if antena:
        return Uklad(obrot).punkt(p.punkt(antena["punkt"]))[2] - najnizej - e["z"]      # gniazdo jest częścią pokrywy, więc odstęp nic nie znaczy
    gniazdo = _gniazdo_na_nakretke(p, obrot)
    if gniazdo is not None:
        return gniazdo - najnizej - e["z"]      # nakrętka dociąga kołnierz do pokrywy, więc odstępu też tu nie ma
    plaszczyzna = p.definicja.get("plaszczyzna_montazu")
    if plaszczyzna is not None and e["postawa"] == "lezy":
        return p.liczba(plaszczyzna) - najnizej
    sztywne = [b for b in p.bryly(Uklad(obrot)) if b.rola in SZTYWNE]
    return obejmij(sztywne)[1][2] - najnizej


def _gniazdo_na_nakretke(p, obrot):
    """Wysokość kołnierza SMA, N albo GX zwróconego do góry; None dla pozostałych elementów."""
    z = next((z for z in p.definicja.get("zlacza", []) if z.get("panelowe") and z["rodzaj"] in NA_NAKRETKE), None)
    if z is None or Uklad(obrot).wektor(z["os"])[2] < 0.99:
        return None
    return Uklad(obrot).punkt(p.punkt(z["punkt"]))[2] + p.liczba(z["sciana_od_czola"])


def umiesc_wszystkie(projekt, wysokosc=0.0):
    return {e["id"]: umiesc(projekt, e, wysokosc) for e in projekt["elementy"]}


def _zlacze(e, p, uklad, z):
    os_l = tuple(float(v) for v in z["os"])
    glowna = max(range(3), key=lambda n: abs(os_l[n]))
    szer, wys = {0: ((0, 1, 0), (0, 0, 1)), 1: ((1, 0, 0), (0, 0, 1)), 2: ((1, 0, 0), (0, 1, 0))}[glowna]
    os = uklad.wektor(os_l)
    tryb = e["zlacza"].get(z["id"], {}).get("tryb", z.get("domyslnie", "auto"))
    return Zlacze(e["id"], z["id"], z["nazwa"], z["rodzaj"], uklad.punkt(p.punkt(z["punkt"])), os,
                  uklad.wektor(szer), uklad.wektor(wys), sciana_dla_osi(os), tryb,
                  _policz(p, z["gniazdo"]), _policz(p, z.get("wtyczka")),
                  p.liczba(z["sciana_od_czola"]), p.liczba(z.get("wtyk_od_czola", 0)), bool(z.get("panelowe")),
                  _policz(p, z.get("panel")), {**({"margines": z["margines"]} if "margines" in z else {}), **e["zlacza"].get(z["id"], {})}, _policz(p, z.get("szklo")), z.get("sygnal", ""),
                  _policz(p, z.get("uszczelka")))


def _policz(p, opis):
    if not opis:
        return None
    return {k: v if k == "ksztalt" else p.liczba(v) for k, v in opis.items()}


def dosun_do_sciany(projekt, ident, zlacze_id, wspolrzedna):
    """Przesuwa element tak, żeby złącze trafiło dokładnie w ściankę o danej współrzędnej."""
    e = next(x for x in projekt["elementy"] if x["id"] == ident)
    z = next(x for x in umiesc(projekt, e).zlacza if x.ident == zlacze_id)
    i = max(range(2), key=lambda n: abs(z.os[n]))
    os = "xy"[i]
    e[os] = round(e[os] + wspolrzedna - z.plaszczyzna(), 3)


def kat_dla_sciany(definicja, zlacze_id, sciana, postawa="lezy"):
    """Kąt obrotu, przy którym złącze patrzy na wskazaną ściankę; None, gdy to niemożliwe."""
    z = next(x for x in definicja["zlacza"] if x["id"] == zlacze_id)
    for kat in (0, 90, 180, 270):
        os = Uklad(mnoz(obrot_z(kat), POSTAWY[postawa])).wektor(z["os"])
        if sciana_dla_osi(os) == sciana:
            return kat
    return None


def kopia_przesunieta(u, dx, dy, dz=0.0):
    """Tani odpowiednik umiesc() dla układu automatycznego i pięter szafki: sama zmiana położenia."""
    v = (dx, dy, dz)
    nowy = object.__new__(Umieszczony)
    nowy.e, nowy.id, nowy.postac, nowy.uklad = u.e, u.id, u.postac, u.uklad.przesuniety(v)
    nowy.bryly = [b.przesunieta(v) for b in u.bryly]
    nowy.strefy = [b.przesunieta(v) for b in u.strefy]
    nowy.zlacza = [Zlacze(**{**z.__dict__, "punkt": suma(z.punkt, v)}) for z in u.zlacza]
    nowy.przylacza = {k: (n, suma(p, v)) for k, (n, p) in u.przylacza.items()}
    return nowy
