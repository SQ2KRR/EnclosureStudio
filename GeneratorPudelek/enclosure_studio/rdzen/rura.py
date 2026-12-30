"""Obudowa rurowa: walec z elektroniką w środku i dekielkami na obu końcach.

Oś rury biegnie wzdłuż X. Dzięki temu na planszy widać szufladę z góry,
a lewa i prawa ścianka to po prostu dwa dekielki. Średnica wynika z tego,
co ma się zmieścić: szukamy najmniejszego okręgu opisanego na przekroju.
"""

import math
from dataclasses import dataclass, field, replace

from . import dekielek, gniazdo_anteny, rura_boki, rura_wnetrze, umieszczenie, wnetrze, wyprowadzenia
from .biblioteka import Postac
from .konstrukcja import CZESCI_TPU, Plan, uwaga_szczelnosci
from .ksztalty import DODAJ
from .przestrzen import zderzenie
from .umieszczenie import Umieszczony
from enclosure_studio.jezyk import T

KONCE = ("x-", "x+")
LUZ_W_RURZE = 0.5        # między rogiem elementu a ścianką rury
KROK_SREDNICY = 0.5
NAJMNIEJSZY_PROMIEN = 10.0
PUSTA = (29.5, 100.0)    # promień i długość rury, w której jeszcze nic nie ma
NAJKROTSZE_WNETRZE = 20.0
ZA_ZLACZEM = 1.0
SZCZELNE_GWINTEM = {"antena": T("szczelność daje uszczelka w kołnierzu anteny dociśnięta do lica dekielka, a nie gwint"),
                    "dlawik": T("szczelność zależy od podkładki pod kołnierzem i od średnicy przewodu")}
KATY_ZEBRA = tuple(math.radians(k) for k in (90, 270, 60, 120, 240, 300, 75, 105, 255, 285, 45, 135, 225, 315, 30, 150, 210, 330, 0, 180))


@dataclass
class Rura:
    """Wymiary gotowej rury; z nich korzystają bryły, plansza i kontrola."""

    r: float                    # promień wnętrza
    sciana: float
    y: float                    # położenie osi
    z: float
    x0: float                   # wewnętrzne lica dekielków
    x1: float
    dekielki: dict
    uchwyt: str = "zlobki"
    kompensacja: float = 0.0
    kat_zebra: float = None
    szuflada: object = None
    szyny: list = field(default_factory=list)
    pola: list = field(default_factory=list)
    uchwyty: list = field(default_factory=list)     # położenia uchwytów do przykręcenia

    @property
    def rz(self):
        return self.r + self.sciana

    def czolo(self, koniec):
        """Położenie czoła rury; uszczelka odsuwa od niego dekielek."""
        d = self.dekielki[koniec]
        return self.x0 + d.tk if koniec == "x-" else self.x1 - d.tk

    @property
    def dlugosc(self):
        return self.czolo("x+") - self.czolo("x-")

    @property
    def zakres_x(self):
        """Skrajne lica dekielków."""
        return self.x0 - self.dekielki["x-"].grubosc - self.dekielki["x-"].dodatkowa_dl, self.x1 + self.dekielki["x+"].grubosc + self.dekielki["x+"].dodatkowa_dl

    @property
    def r_najwiekszy(self):
        return max([self.rz] + [d.r_najwiekszy for d in self.dekielki.values()] + [q.wysokosc for q in self.pola])


class PlanRury(Plan):
    """Ten sam plan co dla pudełka, tylko z gabarytami liczonymi z rury."""

    rura = None

    @property
    def obrys_zewnetrzny(self):
        q, (x0, x1) = self.rura, self.rura.zakres_x
        return x0, q.y - q.r_najwiekszy, x1, q.y + q.r_najwiekszy

    obrys_z_uszami = obrys_zewnetrzny

    @property
    def zakres_z(self):
        return self.rura.z - self.rura.r_najwiekszy, self.rura.z + self.rura.r_najwiekszy

    @property
    def wysokosc(self):
        return 2 * self.rura.r_najwiekszy

    @property
    def objetosc(self):
        q, (x0, x1) = self.rura, self.rura.zakres_x
        return math.pi * q.rz ** 2 * (x1 - x0) / 1000.0


# ------------------------------------------------------------------ najmniejszy okrąg

def najmniejszy_okrag(punkty):
    """(y, z, r) najmniejszego okręgu mieszczącego punkty (y, z, zapas).

    Największa z odległości jest funkcją wypukłą, więc wystarcza dzielenie
    przedziału najpierw w jednej, a potem w drugiej osi.
    """
    punkty = _skrajne(punkty)

    def promien(y, z):
        return max(math.hypot(y - a, z - b) + zapas for a, b, zapas in punkty)

    zakres_y = min(q[0] for q in punkty), max(q[0] for q in punkty)
    zakres_z = min(q[1] for q in punkty), max(q[1] for q in punkty)

    def najlepsze_z(y):
        return _minimum(lambda z: promien(y, z), *zakres_z)

    y = _minimum(lambda v: promien(v, najlepsze_z(v)), *zakres_y)
    z = najlepsze_z(y)
    return y, z, promien(y, z)


def _skrajne(punkty):
    """Tylko punkty wysunięte najdalej w którymś z 48 kierunków: reszta nie może zmienić wyniku o więcej niż kilka setnych."""
    wynik = set()
    for k in range(48):
        c, s = math.cos(k * math.pi / 24), math.sin(k * math.pi / 24)
        wynik.add(max(punkty, key=lambda q: q[0] * c + q[1] * s + q[2]))
    return list(wynik)


ZLOTY = (math.sqrt(5) - 1) / 2


def _minimum(f, a, b):
    c, d = b - ZLOTY * (b - a), a + ZLOTY * (b - a)
    fc, fd = f(c), f(d)
    while b - a > 0.005:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - ZLOTY * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + ZLOTY * (b - a)
            fd = f(d)
    return (a + b) / 2


def _rogi(b, zapas):
    return [(y, z, zapas) for y in (b.dol[1], b.gora[1]) for z in (b.dol[2], b.gora[2])]


# ------------------------------------------------------------------ plan

def zbuduj(projekt):
    return Budowa(projekt).plan


class Budowa:
    """Kolejne etapy liczenia rury; każdy korzysta z wyników poprzednich."""

    def __init__(self, projekt):
        self.projekt, self.p, self.uwagi = projekt, projekt["parametry"], []
        self.gr = rura_wnetrze.grubosc_szuflady(projekt)
        self.umieszczone, self.mocowania, self.panelowe, self.plyty = {}, {}, [], {}
        self._rozdziel()
        self._plytki()
        self.w_dekielkach = {k: [u for u in self.panelowe if u.zlacza[0].sciana == k] for k in KONCE}
        self.w_bokach = [u for u in self.panelowe if u.zlacza[0].sciana not in KONCE]
        self.wkret = projekt["wkrety"].get(self.p["wkret_pokrywy"])
        self.rodzaje = {k: self._rodzaj(k) for k in KONCE}
        self.szyny, uwagi = rura_wnetrze.szyny(self.umieszczone, self.plyty)
        self.uwagi += uwagi
        self.przeszkody = [b for u in self.umieszczone.values() for b in u.wewnetrzne()] + self._bryly_mocowan() + rura_wnetrze.bryly_sanek(self.plyty)
        self.y, self.z, self.r = self._przekroj()
        self._ustaw_bok()
        self._ustaw_konce()
        self.plan = self._zloz()

    # ---- elementy

    def _rozdziel(self):
        """Złącza panelowe idą do dekielków i na boki rury, płytki do środka."""
        self.do_srodka = []
        for e in self.projekt["elementy"]:
            lico = self.p["dekielek_gr"]
            postac = Postac(self.projekt["definicje"][e["typ"]], e.get("wymiary"), {"lico_dlawika": lico, "lico_anteny": lico, "mufa_na_zewnatrz": 0.0})
            if _panelowy(postac.definicja):
                self.panelowe.append(umieszczenie.umiesc(self.projekt, {**e, "montaz": "dno"}, 0.0, postac))
            else:
                self.do_srodka.append((e, postac))

    def _plytki(self):
        # Szyny biegną do samego końca rury, więc muszą minąć tylne części złączy, które stoją na osi dekielka.
        najwezej = max((rura_boki.promienie(u)[1] + ZA_ZLACZEM + rura_wnetrze.ZACHODZI for u in self.panelowe if u.zlacza[0].sciana in KONCE and u.e["mocowanie"].get("na_osi", True)), default=0.0)
        for e, postac in self.do_srodka:
            u, uwagi = rura_wnetrze.bez_otworow_w_boku(rura_wnetrze.umiesc_plytke(self.projekt, e, postac, self.gr))
            u, m, plyta, wiecej = rura_wnetrze.zamocuj(self.projekt, u, self.gr, najwezej)
            self.umieszczone[e["id"]], self.mocowania[e["id"]] = u, m
            if plyta:
                self.plyty[e["id"]] = plyta
            self.uwagi += [(poziom, e["id"], tresc) for poziom, tresc in uwagi + wiecej]
        # Złącze skośne do rury nie trafiłoby ani w dekielek, ani w pole na boku.
        for u in [u for u in self.panelowe if u.zlacza[0].sciana in (None, "dno")]:
            self.uwagi.append(("blad", u.id, T("ustaw ten element w dekielku albo na boku rury")))
            self.panelowe.remove(u)
            self.umieszczone[u.id], self.mocowania[u.id] = u, rura_wnetrze.mocowania.Mocowanie()

    def _bryly_mocowan(self):
        return [k.bryla() for m in self.mocowania.values() for k in m.ksztalty if k.dzialanie == DODAJ] + [w.bryla_lba() for m in self.mocowania.values() for w in m.wkrety]

    def _rodzaj(self, koniec):
        zlacza = bool(self.w_dekielkach[koniec]) or bool(self._wtyczki(koniec))
        rodzaj, uwaga = dekielek.dobierz_rodzaj(self.p[f"dekielek_{dekielek.KONCE[koniec]}"], zlacza)
        if uwaga:
            self.uwagi.append(("informacja", "", T("dekielek {0} {1}").format(T(dekielek.KONCE[koniec]), uwaga)))
        if rodzaj in dekielek.SRUBOWE and not self.wkret:
            self.uwagi.append(("blad", "", T("nieznany wkręt pokrywy „{0}”").format(self.p['wkret_pokrywy'])))
            return "dwuczesciowy"
        return rodzaj

    def _wtyczki(self, koniec):
        """Złącza płytek; to one, a nie elementy samego dekielka, wyznaczają jego położenie."""
        return [z for u in self.umieszczone.values() for z in u.zlacza if z.otwarte and z.sciana == koniec and not z.panelowe]

    # ---- przekrój

    def _przekroj(self):
        punkty = [q for b in self.przeszkody for q in _rogi(b, 0.0 if b.rola == "przewody" else LUZ_W_RURZE)]
        if self.p["rura_wnetrze"] == "szuflada":
            punkty += [(y, z, LUZ_W_RURZE) for y, z in rura_wnetrze.punkty_szuflady(self.gr, self.przeszkody)]
        punkty += [(y, z, 0.0) for y, z in rura_wnetrze.punkty_szyn(self.szyny, self.p["luz_szyn"])]
        for koniec in KONCE:
            zapas = dekielek.odjecie_promienia(self.p, self.rodzaje[koniec], self.wkret) + 1.0
            for z in self._wtyczki(koniec):
                b = wyprowadzenia.obwiednia_wtyczki(z)
                punkty += _rogi(b, max(zapas, 0.0)) if b else []
        if not self.umieszczone:
            y, z, r = 0.0, 0.0, PUSTA[0] if not self.panelowe and not (self.p["rura_sr"] and any(k in dekielek.KOMPAKTOWE for k in self.rodzaje.values())) else NAJMNIEJSZY_PROMIEN
        else:
            y, z, r = najmniejszy_okrag(punkty)
        return y, z, self._promien(max(r, NAJMNIEJSZY_PROMIEN, self._dla_dekielkow(y, z), self._dla_bokow()))

    def _promien(self, potrzebny):
        """Średnica wpisana przez użytkownika, a gdy jest za mała albo jej nie ma, najmniejsza pasująca."""
        s, zadana = self.p["rura_sciana"], self.p["rura_sr"]
        najmniejsza = math.ceil(2 * (potrzebny + s) / KROK_SREDNICY - 1e-6) * KROK_SREDNICY
        if zadana and zadana < najmniejsza - 0.01:
            self.uwagi.append(("ostrzezenie", "", T("w rurze Ø{0:g} mm to się nie zmieści; program wziął najmniejszą pasującą, Ø{1:g} mm").format(zadana, najmniejsza)))
        return max(zadana, najmniejsza) / 2 - s

    def _dla_dekielkow(self, y, z):
        """Promień wnętrza, przy którym złącza zmieszczą się na płaskim licu dekielków."""
        self.miejsca, wynik = {}, 0.0
        for koniec in KONCE:
            if not self.w_dekielkach[koniec]:
                continue
            zapas = dekielek.odjecie_promienia(self.p, self.rodzaje[koniec], self.wkret)
            zajete = [wyprowadzenia.obwiednia_wtyczki(q) for q in self._wtyczki(koniec)]
            miejsca, r = rozmiesc(self.w_dekielkach[koniec], [b for b in zajete if b] + self._tuz_za(koniec), y, z, zapas)
            self.miejsca.update(miejsca)
            wynik = max(wynik, r)
        return wynik

    def _tuz_za(self, koniec):
        """Płytka ze złączem w dekielku stoi zaraz za nim, więc tylna część innych złączy musi ją ominąć w przekroju."""
        if not self._wtyczki(koniec):
            return []
        plaszczyzna = _plaszczyzna(self._wtyczki(koniec), koniec)
        glebokosc = max(glebokosc_w_srodku(u) for u in self.w_dekielkach[koniec]) + ZA_ZLACZEM
        blisko = (lambda b: b.dol[0] < plaszczyzna + glebokosc) if koniec == "x-" else (lambda b: b.gora[0] > plaszczyzna - glebokosc)
        return [b for b in self.przeszkody if blisko(b)]

    def _dla_bokow(self):
        return max((rura_boki.polowa_pola(u, self.p["rura_sciana"]) + 2.0 - self.p["rura_sciana"] for u in self.w_bokach), default=0.0)

    # ---- długość

    def _ustaw_konce(self):
        self.stale = {k: bool(self._wtyczki(k)) for k in KONCE}
        for u in self.panelowe:
            if u.id in self.miejsca:
                self.umieszczone[u.id], self.mocowania[u.id] = _przesun_na(u, 0.0, *self.miejsca[u.id]), rura_wnetrze.mocowania.Mocowanie()
        x0, x1 = self._koniec("x-", 1), self._koniec("x+", -1)
        brak = self._zadane_wnetrze() - (x1 - x0)
        wolne = [k for k in KONCE if not self.stale[k]]
        if self.p["rura_dl"] and brak < -0.05:
            self.uwagi.append(("ostrzezenie", "", T("elektronika potrzebuje rury dłuższej niż {0:g} mm; program wydłużył ją do {1:.0f} mm").format(self.p['rura_dl'], x1 - x0)))
        if brak > 0 and not wolne:
            self.uwagi.append(("ostrzezenie", "", T("rury nie można wydłużyć, bo złącza płytek są w obu dekielkach")))
        for k in wolne if brak > 0 else ():
            x0, x1 = (x0 - brak / len(wolne), x1) if k == "x-" else (x0, x1 + brak / len(wolne))
        self.x0, self.x1 = x0, x1
        for koniec, lico in (("x-", x0), ("x+", x1)):
            for u in self.w_dekielkach[koniec]:
                self.umieszczone[u.id] = _przesun_na(self.umieszczone[u.id], lico)

    def _zadane_wnetrze(self):
        dl = self.p["rura_dl"]
        if dl and any(k in dekielek.KOMPAKTOWE for k in self.rodzaje.values()):
            # Wymiar rury to odległość jej czołowych powierzchni, nie wewnętrznych lic dekielków.
            uszczelki = sum(dekielek.policz(self.p, k, rodzaj, self.r, self.wkret).tk for k, rodzaj in self.rodzaje.items())
            return max(NAJKROTSZE_WNETRZE, dl + uszczelki)
        return max(NAJKROTSZE_WNETRZE, dl - 2.0)

    def _koniec(self, koniec, znak):
        """Wewnętrzne lico dekielka: przy złączu płytki dokładnie tam, gdzie każe złącze, w innym razie najbliżej, jak się da."""
        wtyczki = self._wtyczki(koniec)
        if wtyczki:
            return _plaszczyzna(wtyczki, koniec)
        luz = self.p["luz_plytki"]
        skrajne = [(b.dol[0] if znak > 0 else b.gora[0]) - znak * (0.0 if b.rola == "przewody" else luz + 0.2) for b in self.przeszkody]
        boki = [self.umieszczone[u.id] for u in self.w_bokach]
        for u in boki:
            # Pole przycisku musi się zmieścić za gwintem dekielka, więc rura sama się wydłuża.
            d = dekielek.policz(self.p, koniec, self.rodzaje[koniec], self.r, self.wkret)
            skrajne.append(u.zlacza[0].punkt[0] - znak * (rura_boki.polowa_pola(u, self.p["rura_sciana"]) + 1.0 + d.na_rurze + d.tk))
        for u in self.w_dekielkach[koniec]:
            glebokosc = glebokosc_w_srodku(self.umieszczone[u.id]) + ZA_ZLACZEM
            for b in self.przeszkody + [b for q in boki for b in q.sztywne()]:
                if any(_zachodza(b, c) for c in self.umieszczone[u.id].bryly):
                    skrajne.append((b.dol[0] if znak > 0 else b.gora[0]) - znak * glebokosc)
        if self.rodzaje[koniec] in dekielek.KOMPAKTOWE:
            d = dekielek.policz(self.p, koniec, self.rodzaje[koniec], self.r, self.wkret)
            skrajne.extend((b.dol[0] if znak > 0 else b.gora[0]) - znak * (d.na_rurze + d.tk + 0.8) for b in self.przeszkody)
        if not skrajne:
            return -znak * (self._zadane_wnetrze() if self.p["rura_dl"] and any(k in dekielek.KOMPAKTOWE for k in self.rodzaje.values()) else PUSTA[1]) / 2
        return min(skrajne) if znak > 0 else max(skrajne)

    # ---- boki

    def _ustaw_bok(self):
        for u in self.w_bokach:
            self.umieszczone[u.id] = rura_boki.ustaw(u, self.y, self.z, self.r)
            self.mocowania[u.id] = rura_wnetrze.mocowania.Mocowanie()

    # ---- całość

    def _zloz(self):
        p = self.p
        w = wnetrze.Wnetrze(self.x0, self.y - self.r, self.x1, self.y + self.r, self.z + self.r, zajete=tuple(k for k in KONCE if self.stale[k]))
        plan = PlanRury(self.projekt, w, self.umieszczone, self.mocowania, uwagi=self.uwagi)
        dekielki = {k: dekielek.policz(p, k, self.rodzaje[k], self.r, self.wkret) for k in KONCE}
        plan.rura = rura = Rura(self.r, p["rura_sciana"], self.y, self.z, self.x0, self.x1, dekielki, p["dekielek_uchwyt"], p["kompensacja_otworow"], szyny=self.szyny)
        plan.pas, plan.r_wew = p["rura_sciana"], self.r
        for m in self.mocowania.values():
            plan.ksztalty += m.ksztalty
        plan.ksztalty += rura_wnetrze.ksztalty_szyn(rura, p["luz_szyn"]) + rura_wnetrze.ksztalty_sanek(self.plyty)
        plan.ksztalty += rura_wnetrze.dystanse(rura, self.plyty, [b for u in self.umieszczone.values() for b in u.sztywne()]) if self.szyny else []
        self._otwory(plan)
        self._szuflada(plan)
        self._zebro(plan)
        for k in KONCE:
            self._ustaw_slupki(plan, dekielki[k])
            plan.ksztalty += dekielek.na_rurze(dekielki[k], rura) + dekielek.ksztalty(dekielki[k], rura)
        self._omin_dekielki(plan)
        rura_boki.dodaj(plan, self.w_bokach)
        plan.uwagi += [q for q in rura_wnetrze.kolizje_wsuwania(rura, self.umieszczone)] if self.szyny else []
        self._uwagi_ogolne(plan)
        return plan

    def _ustaw_slupki(self, plan, d):
        """Szukaj obrotu słupków, przy którym wsuwane elementy i szuflada mają wolny przekrój."""
        if not d.kompaktowy:
            return
        rura = plan.rura
        przeszkody = list(self.przeszkody)
        przeszkody += [k.bryla() for k in plan.ksztalty if k.dzialanie == DODAJ and k.czesc == "szuflada"]
        # Szyny pozostają częścią rury, ale nie powinny być przedziurawione przez wkręty.
        przeszkody += [k.bryla() for k in plan.ksztalty if k.dzialanie == DODAJ and k.opis in ("szyna płytki", "szyna szuflady", "półka szyny")]
        osie = d.uklad(rura)
        n = len(d.wkrety)
        for krok in range(72):
            faza = math.pi / n + math.radians(krok * 5)
            os = [(d.r_wkretow * math.cos(faza + 2 * math.pi * i/n), d.r_wkretow * math.sin(faza + 2 * math.pi * i/n)) for i in range(n)]
            if not any(_kolo_w_prostokacie(y, z, d.r_slupka + 0.3, b)
                       for x, q in os for _, y, z in [osie.punkt((x, q, 0))] for b in przeszkody):
                d.wkrety = os
                return
        if przeszkody:
            plan.uwagi.append(("ostrzezenie", "", T("dekielek {0}: słupki mogą utrudnić wsunięcie podzespołów; sprawdź przekrój i w razie potrzeby zwiększ średnicę rury lub użyj innego dekielka").format(T(d.nazwa))))

    def _szuflada(self, plan):
        rura, luz = plan.rura, self.p["luz_szyn"]
        if self.p["rura_wnetrze"] != "szuflada":
            return
        rura.szuflada = s = rura_wnetrze.Szuflada(self.gr, rura_wnetrze.polowa_szuflady(self.r, self.z, self.gr, luz),
                                                  rura.x0 + rura_wnetrze.OD_DEKIELKA, rura.x1 - rura_wnetrze.OD_DEKIELKA)
        for k in KONCE:
            for u in self.w_dekielkach[k]:
                s.wciecia += _wciecie(self.umieszczone[u.id], k, s)
        plan.ksztalty += rura_wnetrze.ksztalty_szuflady(rura, luz) + rura_wnetrze.wyciecia_plyty("szuflada", (s.x0, s.x1), (-s.gr, 0.0), self._wystajace(plan))
        wybor = {"lewy": "x-", "prawy": "x+"}.get(self.p["szuflada_przy"])
        if not wybor:
            return
        if rura.dekielki[wybor].rodzaj == "wkrecany":
            plan.uwagi.append(("ostrzezenie", "", T("dekielek {0} obraca się przy wkręcaniu, więc szuflada nie może być do niego przykręcona; wybierz tarczę z nakrętką albo dekielek na wkręty").format(rura.dekielki[wybor].nazwa)))
            return
        inne = [b for u in self.umieszczone.values() for b in u.bryly if b.rola != "rezerwa"] + self._bryly_mocowan()
        ksztalty, plan.wkrety_szuflady, uwagi = rura_wnetrze.chwyt_dekielka(self.projekt, rura, rura.dekielki[wybor], inne)
        plan.ksztalty += ksztalty
        plan.uwagi += uwagi

    def _omin_dekielki(self, plan):
        """Sanki dochodzą prawie do dekielka, więc dostają wycięcie wszędzie tam, gdzie coś z niego wystaje do środka."""
        for ident, q in self.plyty.items():
            if q.sanki:
                plan.ksztalty += rura_wnetrze.wyciecia_plyty(f"sanki_{ident}", (q.x0, q.x1), (q.z0, q.z1), self._wystajace(plan))

    def _wystajace(self, plan):
        czesci = {dekielek.czesc_tarczy(k) for k in KONCE}
        bryly = [k.bryla() for k in plan.ksztalty if k.czesc in czesci and k.dzialanie == DODAJ and k.opis not in ("ząb tarczy", "chwyt szuflady")]
        return [b for b in bryly if b.dol[0] < plan.rura.x1 - 0.05 and b.gora[0] > plan.rura.x0 + 0.05]

    def _zebro(self, plan):
        """Żebro staje w pierwszym wolnym miejscu przy ściance; potrzebuje go tylko tarcza z nakrętką."""
        rura = plan.rura
        if all(d.rodzaj != "dwuczesciowy" for d in rura.dekielki.values()):
            return
        zajete = [b for u in self.umieszczone.values() for b in u.bryly if b.dol[0] < rura.x1 and b.gora[0] > rura.x0]
        zajete += [k.bryla() for k in plan.ksztalty if k.dzialanie == DODAJ and k.czesc in ("szuflada", "korpus") or k.opis in ("chwyt szuflady", "tulejka dystansowa", "dystans", "sanki")]
        rura.kat_zebra = next((kat for kat in KATY_ZEBRA if not any(_przy_sciance(b, rura, kat) for b in zajete)), None)
        if rura.kat_zebra is None:
            plan.uwagi.append(("ostrzezenie", "", T("nie ma miejsca na żebro, które trzyma tarczę dekielka; przy dokręcaniu nakrętki przytrzymaj ją ręką albo zwiększ średnicę")))
            return
        plan.ksztalty += dekielek.zebro(rura)

    def _otwory(self, plan):
        """Otwory złączy w dekielkach; te same kształty co w płaskiej ściance, tylko trafiają do innej części."""
        zlacza = plan.zlacza()
        for z in zlacza:
            if not z.otwarte or z.sciana not in KONCE:
                continue
            czesc = dekielek.czesc_tarczy(z.sciana)
            ksztalty, uwagi = rura_boki.otwory(plan, z, plan.rura.dekielki[z.sciana].grubosc, zlacza)
            plan.ksztalty += [replace(k, czesc=czesc) if k.czesc in ("korpus", "pokrywa") else k for k in ksztalty]
            plan.uwagi += [(poziom, z.element, tresc) for poziom, tresc in uwagi]
            if self.p["uszczelnienie"] and z.rodzaj in SZCZELNE_GWINTEM:
                plan.uwagi.append(("informacja", z.element, f"{z.nazwa}: {SZCZELNE_GWINTEM[z.rodzaj]}"))
            elif self.p["uszczelnienie"]:
                plan.uwagi.append(uwaga_szczelnosci(self.p, z, any(k.czesc.startswith(CZESCI_TPU) for k in ksztalty)))

    def _uwagi_ogolne(self, plan):
        p, rura = self.p, plan.rura
        for d in rura.dekielki.values():
            if d.rodzaj in ("stozkowy", "sonda") and d.r_nosa * 2 < d.nos_sr - 0.05:
                plan.uwagi.append(("ostrzezenie", "", T("dekielek {0}: średnica końcówki ograniczona do {1:.2f} mm, aby ominąć wkręty").format(T(d.nazwa), 2*d.r_nosa)))
            if d.rodzaj == "sonda" and d.r_kieszeni * 2 < d.nos_otwor - 0.05:
                plan.uwagi.append(("ostrzezenie", "", T("dekielek {0}: kieszeń ograniczona do Ø{1:.2f} mm, aby zachować ściankę").format(T(d.nazwa), 2*d.r_kieszeni)))
            if d.polaczenie and not d.polaczenie.poprawne:
                plan.uwagi.append(("blad", "", T("dekielek {0}: {1}").format(T(d.nazwa), d.polaczenie.komunikat)))
        if rura.sciana - dekielek.GLEBOKOSC_ZEWN < 1.6 and any(d.rodzaj not in dekielek.SRUBOWE for d in rura.dekielki.values()):
            plan.uwagi.append(("ostrzezenie", "", T("pod gwintem rury zostaje {0:.1f} mm ścianki; daj ściankę co najmniej 2,6 mm").format(rura.sciana - dekielek.GLEBOKOSC_ZEWN)))
        if p["rura_wnetrze"] == "pusta" and any(u.id not in self.miejsca for u in self.umieszczone.values() if u not in self.w_bokach):
            luzne = [u.e["nazwa"] for i, u in self.umieszczone.items() if i not in self.miejsca and not _panelowy(u.postac.definicja)]
            if luzne:
                plan.uwagi.append(("ostrzezenie", "", T("bez prowadnic nic nie trzyma: {0}; obłóż je pianką albo wybierz szufladę").format(', '.join(luzne))))
        if rura.szuflada and rura.szuflada.gr > p["szuflada_gr"] + 0.05:
            plan.uwagi.append(("informacja", "", T("szuflada ma {0:g} zamiast {1:g} mm, bo wkręty płytek pod nią potrzebują tyle materiału").format(rura.szuflada.gr, p['szuflada_gr'])))


# ------------------------------------------------------------------ pomocnicze

def _panelowy(definicja):
    zlacza = definicja.get("zlacza", [])
    return bool(zlacza) and all(z.get("panelowe") for z in zlacza)


def _plaszczyzna(wtyczki, koniec):
    """Lico wyznacza złącze wysunięte najdalej; pozostałe płytki trzeba do niego dosunąć."""
    return min(z.plaszczyzna() for z in wtyczki) if koniec == "x-" else max(z.plaszczyzna() for z in wtyczki)


def _zachodza(a, b, zapas=0.5):
    """Czy przekroje brył w płaszczyźnie YZ zachodzą na siebie."""
    return all(a.dol[i] < b.gora[i] + zapas and b.dol[i] < a.gora[i] + zapas for i in (1, 2))


def glebokosc_w_srodku(u):
    """Jak daleko od wewnętrznego lica sięga do środka to, co jest za złączem panelowym."""
    z = u.zlacza[0]
    lico = z.plaszczyzna()
    if z.sciana == "x-":
        return max(b.gora[0] for b in u.bryly) - lico
    return lico - min(b.dol[0] for b in u.bryly)


def rozmiesc(elementy, zajete, y, z, zapas):
    """({element: (y, z)}, potrzebny promień wnętrza): złącza jednego dekielka na osi albo wokół niej.

    `zapas` mówi, o ile płaskie lico dekielka jest mniejsze od wnętrza rury.
    Element z wyłączonym ustawieniem „na osi” zostaje tam, gdzie postawił go użytkownik.
    """
    wlasne = {u.id: (u.zlacza[0].punkt[1], u.zlacza[0].punkt[2]) for u in elementy if not u.e["mocowanie"].get("na_osi", True)}
    kola = [(*wlasne[u.id], max(rura_boki.promienie(u))) for u in elementy if u.id in wlasne]
    potrzeba = max((math.hypot(a - y, b - z) + max(q[0] + zapas, q[1] + 0.7) for u in elementy if u.id in wlasne for (a, b), q in [(wlasne[u.id], rura_boki.promienie(u))]), default=0.0)
    wolne = sorted((u for u in elementy if u.id not in wlasne), key=lambda u: -max(rura_boki.promienie(u)))
    najmniej = max((max(q[0] + zapas, q[1] + 0.7) for q in map(rura_boki.promienie, wolne)), default=0.0)
    r = max(potrzeba, najmniej)
    while r < potrzeba + najmniej + 150.0:
        gotowe = _ustaw_kola(wolne, kola, zajete, y, z, r, zapas)
        if gotowe is not None:
            return {**wlasne, **gotowe}, r
        r += 1.0
    return {**wlasne, **{u.id: (y, z) for u in wolne}}, potrzeba


def _ustaw_kola(wolne, kola, zajete, y, z, r, zapas):
    if not wolne:
        return {}
    u, (zewn, wewn) = wolne[0], rura_boki.promienie(wolne[0])
    promien, najdalej = max(zewn, wewn), r - max(zewn + zapas, wewn + 0.7)
    for krok in range(int(max(najdalej, 0.0) / 2.0) + 2):
        q = min(krok * 2.0, max(najdalej, 0.0))
        for k in range(16 if q else 1):
            a, b = y + q * math.cos(k * math.pi / 8), z + q * math.sin(k * math.pi / 8)
            if any(math.hypot(a - c, b - d) < promien + e + 1.0 for c, d, e in kola) or any(_kolo_w_prostokacie(a, b, promien + 0.8, w) for w in zajete):
                continue
            reszta = _ustaw_kola(wolne[1:], [*kola, (a, b, promien)], zajete, y, z, r, zapas)
            if reszta is not None:
                return {u.id: (a, b), **reszta}
    return None


def _kolo_w_prostokacie(a, b, r, w):
    dy, dz = max(w.dol[1] - a, a - w.gora[1], 0.0), max(w.dol[2] - b, b - w.gora[2], 0.0)
    return math.hypot(dy, dz) < r


def _przesun_na(u, lico, y=None, z=None):
    """Przesuwa element panelowy tak, żeby przylegał do lica dekielka i stał w podanym miejscu przekroju."""
    q = u.zlacza[0]
    v = (lico - q.plaszczyzna(), 0.0 if y is None else y - q.punkt[1], 0.0 if z is None else z - q.punkt[2])
    return Umieszczony(u.e, u.postac, u.uklad.przesuniety(v))


def _wciecie(u, koniec, s):
    """Miejsce w szufladzie na tył złącza, które wchodzi na jej wysokość."""
    lico = u.zlacza[0].plaszczyzna()
    tyl = [b for b in u.bryly if b.dol[2] < 0.6 and b.gora[2] > -s.gr - 0.6 and (b.gora[0] > lico + 0.1 if koniec == "x-" else b.dol[0] < lico - 0.1)]
    if not tyl:
        return []
    zapas = 1.0 + (gniazdo_anteny.STOZEK if u.zlacza[0].rodzaj == gniazdo_anteny.RODZAJ else 0.0)      # mufa jest przy licu grubsza niż jej koniec
    y0, y1, dl = min(b.dol[1] for b in tyl) - zapas, max(b.gora[1] for b in tyl) + zapas, glebokosc_w_srodku(u) + ZA_ZLACZEM * 0.5
    return [(s.x0 - 1, y0, lico + dl, y1)] if koniec == "x-" else [(lico - dl, y0, s.x1 + 1, y1)]


def _przy_sciance(b, rura, kat):
    """Czy bryła wchodzi w pas przy ściance rury zajęty przez żebro i zęby tarczy."""
    polowa, glebokosc = dekielek.polowa_zeba() + 0.4, dekielek.ZEBRO_WYS + 0.4
    c, s = math.cos(kat), math.sin(kat)
    for n in range(9):
        t = polowa * (n / 4 - 1)
        for q in (rura.r - glebokosc, rura.r - glebokosc / 2, rura.r - 0.1):
            y, z = rura.y + q * c - t * s, rura.z + q * s + t * c
            if b.dol[1] <= y <= b.gora[1] and b.dol[2] <= z <= b.gora[2]:
                return True
    rogi = [(y, z) for y in (b.dol[1], b.gora[1]) for z in (b.dol[2], b.gora[2])]
    return any(rura.r - glebokosc < (y - rura.y) * c + (z - rura.z) * s < rura.r + 1 and abs(-(y - rura.y) * s + (z - rura.z) * c) < polowa for y, z in rogi)
