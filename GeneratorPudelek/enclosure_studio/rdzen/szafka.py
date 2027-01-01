"""Szafka z szufladami: do dziesięciu pięter, każde z własną szufladą na płytki.

Każda szuflada jest zwykłym pudełkiem bez pokrywy i liczy ją ten sam kod co
pozostałe obudowy. Szafka wyrównuje szerokość i głębokość wszystkich szuflad,
ustawia je jedna nad drugą i dodaje wokół nich korpus z prowadnicami.

Układ szafki: x w prawo, y od czoła do tyłu, z do góry; zero leży przy lewym
boku skrzynki, na wewnętrznym licu czoła i na spodzie najniższej szuflady.
"""

import dataclasses
import math
from dataclasses import dataclass, field

from . import pietra, przewody, szafka_korpus, szuflada, wyprowadzenia
from .konstrukcja import Plan, ustal_wnetrze, zbuduj as zbuduj_pudelko
from .ksztalty import DODAJ, OTWOR, PODCIECIE
from .przestrzen import zderzenie
from .umieszczenie import W_POKRYWIE, kopia_przesunieta
from .wnetrze import BOCZNE, Wnetrze
from enclosure_studio.jezyk import T

PROWADZENIA = {"rowki": T("Rowki w bokach"), "polki": T("Pełne półki"), "listwy": T("Listwy po bokach")}
CZOLA = {"wspolna": T("Jedna pokrywa"), "nakladane": T("Osobne czoła, nakładane"), "wpuszczane": T("Osobne czoła, wpuszczane")}
DROGI = {"tyl": T("Z tyłu"), "prawa": T("Z prawej"), "lewa": T("Z lewej"), "obie": T("Po obu stronach"), "dna": T("Przez dna szuflad"), "czola": T("Przez przód"), "brak": T("Bez przewodów")}
BOKI_DROG = {"tyl": ("y+",), "dna": ("y+",), "lewa": ("x-",), "prawa": ("x+",), "obie": ("x-", "x+"), "czola": ("y-",), "brak": ()}
PRZODY = {"y-": T("Przód"), "x+": T("Prawo"), "x-": T("Lewo"), "y+": T("Tył")}
LUZ_TYL = 0.6                # szuflada opiera się o prowadnice albo o czoło, a nie o tylną ściankę
PUSTE = 60.0, 40.0
NAJMNIEJSZE = 45.0, 35.0     # w węższej szufladzie nie mieszczą się obok siebie uchwyt, numer i przepust
NAJMNIEJSZA_TACKA = 30.0, 30.0
NA_UCHWYT = 28.0             # razem z obu stron; resztę dokłada nakładane czoło, bo jest szersze od szuflady
NAJWEZSZY_SZYB = 15.0        # tyle potrzebuje kilka przewodów zgiętych pod kątem prostym
ZAPAS_NA_WYSUNIECIE = 40.0   # przewód ma sięgać także wtedy, gdy szuflada leży obok szafki


@dataclass
class Wymiary:
    """Położenia ścian w układzie szafki; szuflady korzystają z nich, zanim powstanie jej korpus."""

    GL_PRZEZ_DNO = 10.0

    p: dict
    szer: float                 # skrzynki szuflady
    gl: float                   # najgłębsza szuflada, od lica czoła do tyłu
    czola: float                # najgrubsze czoło albo wspólna pokrywa
    wtyczki: dict = field(default_factory=dict)      # {bok: ile miejsca za szufladą potrzebują wtyczki}
    slupek: float = 0.0         # szerokość kostki, w którą wchodzi śruba wspólnej pokrywy
    sruby: list = field(default_factory=list)        # śruby wspólnej pokrywy
    pietra: list = field(default_factory=list)

    radio = False               # radiostacja ma własne wymiary, w `radio.Wymiary`

    @property
    def scianka(self):
        return self.p["szafka_sciana"]

    @property
    def polka(self):
        return self.p["szafka_polka"]

    @property
    def tyl(self):
        return 0.0 if self.p["szafka_tyl"] == "otwarty" else self.p["szafka_tyl_gr"]

    @property
    def luz(self):
        return self.p["szafka_luz_bok"]

    @property
    def skrzydlo(self):
        return max(self.p["szafka_listwa"], self.strefa) if self.p["szafka_prowadzenie"] == "rowki" else 0.0

    @property
    def wspolna(self):
        return self.p["szafka_czola"] == "wspolna"

    @property
    def strefa(self):
        """Pas między szufladą a bokiem obudowy, w którym stoją kostki na śruby wspólnej pokrywy."""
        return max(self.slupek - min(self.scianka, self.polka), 4.0) if self.wspolna else 0.0

    @property
    def boki_przewodow(self):
        return BOKI_DROG[self.p["szafka_przewody"]]

    @property
    def przez_dna(self):
        return self.p["szafka_przewody"] == "dna"

    @property
    def wpuszczane(self):
        return self.p["szafka_czola"] == "wpuszczane"

    def szyb(self, bok):
        """Szerokość kanału na przewody przy wskazanym boku; przewody przez dna i czoła nie potrzebują osobnego kanału."""
        if self.p["szafka_przewody"] in ("dna", "czola") or bok not in self.boki_przewodow:
            return 0.0
        return self.p["szafka_szyb"] or max(NAJWEZSZY_SZYB, self.wtyczki.get(bok, 0.0), self.p["szafka_wyjscie_sr"] + 3.0)

    @property
    def xl(self):
        """Lewa ściana komory szuflad."""
        return -self.luz - max(self.skrzydlo, self.strefa)

    @property
    def xp(self):
        return self.szer + self.luz + max(self.skrzydlo, self.strefa)

    @property
    def wnetrze_x(self):
        """Wnętrze szafki razem z szybami po bokach, za przegrodą grubości półki."""
        lewy, prawy = self.szyb("x-"), self.szyb("x+")
        return self.xl - (lewy + self.polka if lewy else 0.0), self.xp + (prawy + self.polka if prawy else 0.0)

    @property
    def obrys_x(self):
        a, b = self.wnetrze_x
        return a - self.scianka, b + self.scianka

    @property
    def yf(self):
        """Przednia krawędź korpusu: za nakładanym czołem albo równo z wpuszczanym."""
        return -self.czola if self.wpuszczane else 0.0

    @property
    def yt(self):
        """Wewnętrzne lico tylnej ścianki."""
        za_szufladami = max(self.szyb("y+"), szafka_korpus.gl_kostek(self.p["szafka_tyl_gr"]) if self.p["szafka_tyl"] == "zdejmowany" else 0.0)
        return self.gl + LUZ_TYL + za_szufladami

    @property
    def yz(self):
        return self.yt + self.tyl

    @property
    def ztop(self):
        q = self.pietra[-1]
        return q.z + q.wys

    def zakres_czola(self, q):
        """(x0, x1, z1) czoła w układzie szuflady; zakrywa też krawędź półki nad sobą."""
        szczelina = self.p["szafka_szczelina"]
        if self.wpuszczane:
            return self.xl + szczelina, self.xp - szczelina, max(q.wys - szczelina, q.dno + 4.0)
        ostatnie = q.nr == len(self.pietra)
        return (*self.obrys_x, q.wys + (self.scianka if ostatnie else self.polka - (0.0 if self.wspolna else szczelina)))


class PlanSzafki(Plan):
    """Plan całej szafki; plan pojedynczej szuflady, taki jak na planszy, jest w `szafka.pietra`."""

    @property
    def _zakresy(self):
        """Granice szafki z czołami, uchwytami, uszami i żebrami, we współrzędnych złożenia."""
        bryly = [k.bryla() for k in self.ksztalty if k.dzialanie in (DODAJ, PODCIECIE) and k.wlasciciel not in self.luzem]
        return tuple(min(b.dol[i] for b in bryly) for i in range(3)), tuple(max(b.gora[i] for b in bryly) for i in range(3))

    @property
    def obrys_zewnetrzny(self):
        od, do = self._zakresy
        return od[0], od[1], do[0], do[1]

    @property
    def obrys_z_uszami(self):
        return self.obrys_zewnetrzny

    @property
    def zakres_z(self):
        od, do = self._zakresy
        return od[2], do[2]

    @property
    def nad_pokrywa(self):
        return 0.0

    @property
    def wysokosc(self):
        od, do = self._zakresy
        return do[2] - od[2]


def zbuduj(projekt):
    gotowe, wym = _pietra(projekt)
    for q in gotowe:
        szuflada.wykoncz(q, wym)
    v = pietra.obrot(projekt)
    x0, x1 = wym.wnetrze_x
    naroza = [v.punkt((x, y, 0.0)) for x in (x0, x1) for y in (0.0, wym.yt)]
    srodek = Wnetrze(min(n[0] for n in naroza), min(n[1] for n in naroza), max(n[0] for n in naroza), max(n[1] for n in naroza), wym.ztop)
    plan = PlanSzafki(projekt, srodek, {}, {}, pas=wym.scianka)
    plan.szafka = wym
    for q in gotowe:
        _wstaw(plan, q)
    plan.projekt = {**projekt, "przewody": _przewody(plan)}
    szafka_korpus.zbuduj(plan, wym, v)
    _uwagi(plan, wym)
    return plan


# ------------------------------------------------------------------ wspólne wymiary

def _pietra(projekt):
    """Najpierw najmniejsza szuflada dla każdego piętra, potem wszystkie jeszcze raz, już w jednakowej wielkości."""
    p, numery, poprzek = projekt["parametry"], range(1, pietra.ile(projekt) + 1), pietra.w_poprzek(projekt)
    wspolna, wkret = p["szafka_czola"] == "wspolna", projekt["wkrety"].get(p["wkret_pokrywy"], {})
    najmniejsze, wtyczki = {}, {}
    for nr in numery:
        surowy = pietra.podprojekt(projekt, nr)
        w, umieszczone, _, _ = ustal_wnetrze(surowy) if surowy["elementy"] else (None, {}, None, None)
        for bok, mm in _za_scianka(projekt, w, umieszczone, surowy["parametry"]["sciana"]):
            wtyczki[bok] = max(wtyczki.get(bok, 0.0), mm)
        dx, dy = (w.x1 - w.x0, w.y1 - w.y0) if w else PUSTE
        najmniejsze[nr] = _z_zapasem(projekt, umieszczone, (dy, dx) if poprzek else (dx, dy)), surowy["parametry"]["sciana"], w
    # Puste szuflady dopasowują się do pozostałych; o wielkości szafki decydują dopiero, gdy wszystkie są puste.
    wazne = [m for m in najmniejsze.values() if m[2]] or list(najmniejsze.values())
    czola, (min_x, min_y) = max(s for _, s, _ in najmniejsze.values()), NAJMNIEJSZA_TACKA if wspolna else NAJMNIEJSZE
    wym = Wymiary(p, max(max(d[0], min_x) + 2 * s for d, s, _ in wazne), max(max(d[1], min_y) + s for d, s, _ in wazne), czola, wtyczki, wkret.get("slupek", 8.0))
    _narzuc(wym)
    z = 0.0
    for nr in numery:
        q = _pietro(projekt, nr, wym, najmniejsze[nr], poprzek)
        q.z = z
        z += q.wys + wym.polka
        o = pietra.obrot(projekt).punkt((0.0, 0.0, q.z))
        q.przesuniecie = tuple(a - b for a, b in zip(o, q.uklad.przesuniecie))
        wym.pietra.append(q)
    return wym.pietra, wym


def _z_zapasem(projekt, umieszczone, wymiary):
    """Dokłada miejsce na uchwyt obok tego, co wychodzi przez czoło, i na cofnięcie płytki, której złącze wsuwa się w nie od środka."""
    v, na_czole, cofniecie = pietra.obrot(projekt), [], 0.0
    for z in (z for u in umieszczone.values() for z in u.zlacza if z.otwarte and z.sciana == projekt["parametry"]["szafka_przod"]):
        k = z.wtyczka or z.gniazdo
        srodek, polowa = v.odwrotnie(z.punkt)[0], k.get("szer", k.get("srednica")) / 2
        na_czole += [srodek - polowa, srodek + polowa]
        if not z.panelowe and not z.rodzaj.startswith("usb"):
            cofniecie = max(cofniecie, -z.sciana_od_czola + 0.5)
    szer = max(na_czole) - min(na_czole) + NA_UCHWYT if na_czole and projekt["parametry"]["szafka_czola"] != "wspolna" else 0.0
    return max(wymiary[0], szer), wymiary[1] + cofniecie


def _za_scianka(projekt, w, umieszczone, scianka):
    """[(bok, ile milimetrów za ścianką szuflady kończy się wtyczka)] dla złączy, które z niej wychodzą."""
    for z in (z for u in umieszczone.values() for z in u.zlacza if z.otwarte and z.sciana in BOCZNE):
        b = wyprowadzenia.obwiednia_wtyczki(z)
        if b:
            i, znak = "xy".index(z.sciana[0]), 1 if z.sciana[1] == "+" else -1
            yield pietra.sciana_lokalna(projekt, z.sciana), math.ceil(max(znak * b.dol[i], znak * b.gora[i]) - w.granice[z.sciana] - scianka)


def _narzuc(wym):
    """Szerokość i głębokość wpisane przez użytkownika powiększają szuflady, a nie puste miejsce obok nich."""
    x0, x1 = wym.obrys_x
    wym.szer += max(wym.p["szafka_szer"] - (x1 - x0), 0.0)
    wym.gl += max(wym.p["szafka_gl"] - (wym.yz + wym.czola), 0.0)


def _pietro(projekt, nr, wym, najmniejsza, poprzek):
    (_, _), s, w = najmniejsza
    zajete = {pietra.sciana_lokalna(projekt, b) for b in w.zajete} if w else set()
    # Złącza na dwóch przeciwległych ściankach wyznaczają wymiar same, więc niczego tu nie narzucamy.
    szer, gl = 0.0 if {"x-", "x+"} <= zajete else wym.szer, 0.0 if {"y-", "y+"} <= zajete else wym.gl + s
    wys, dno = pietra.ustawienie(projekt, nr, "pietro_wys"), pietra.ustawienie(projekt, nr, "pietro_dno_gr")
    plan = zbuduj_pudelko(pietra.podprojekt(projekt, nr, min_dx=gl if poprzek else szer, min_dy=szer if poprzek else gl, min_dz=wys + dno if wys else 0.0))
    plan.uwagi = [u for u in plan.uwagi if u[0] != "informacja" or u[1]]      # „projekt nie ma elementów” mówi o całym projekcie, a nie o pustej szufladzie
    v, w = pietra.obrot(projekt), plan.wnetrze
    rogi = [v.odwrotnie((x, y, 0.0)) for x in (w.x0, w.x1) for y in (w.y0, w.y1)]
    x0, y0, x1, y1 = min(r[0] for r in rogi), min(r[1] for r in rogi), max(r[0] for r in rogi), max(r[1] for r in rogi)
    q = szuflada.Pietro(projekt, nr, plan, v.przesuniety(v.wektor((x0 - s, y0, -dno))), x1 - x0 + 2 * s, y1 - y0 + s)
    q.wys = dno + w.h + projekt["parametry"]["szafka_luz_pion"]
    if q.szer < wym.szer - 0.05:
        q.uwaga("blad", T("złącza po obu bokach dają szufladę szeroką na {0:.1f} mm, a pozostałe mają {1:.1f} mm; przenieś jedno złącze na czoło").format(q.szer, wym.szer))
    for e in pietra.elementy(projekt, nr):
        if e["montaz"] == "pokrywa":
            q.uwaga("blad", T("w szufladzie nie ma pokrywy; ustaw element na dnie albo na czole"), e["id"])
    return q


# ------------------------------------------------------------------ złożenie

def _wstaw(plan, q):
    """Przenosi szufladę razem z zawartością na jej miejsce w szafce."""
    v = q.przesuniecie
    plan.umieszczone.update({i: kopia_przesunieta(u, *v) for i, u in q.plan.umieszczone.items()})
    plan.mocowania.update(q.plan.mocowania)
    # Wspólną pokrywę rysuje korpus; na planszy pojedynczej szuflady widać tylko jej kawałek.
    swoje = [k for k in q.plan.ksztalty if not (plan.szafka.wspolna and k.opis == szuflada.CZOLO)]
    plan.ksztalty += [dataclasses.replace(k, uklad=k.uklad.przesuniety(v), czesc=f"szuflada_{q.nr}" if k.czesc == "korpus" else k.czesc) for k in swoje]
    plan.wkrety_szuflady += q.plan.wkrety_szuflady + q.plan.wkrety_ramek


def _przewody(plan):
    """Trasy we współrzędnych złożenia; przewód między piętrami idzie przez przepusty i szyb."""
    projekt, wynik = plan.projekt, []
    gdzie = {e["id"]: pietra.pietro(projekt, e) for e in projekt["elementy"]}
    for k in projekt["przewody"]:
        a, b = gdzie.get(k["od"][0]), gdzie.get(k["do"][0])
        if a is None or b is None:
            continue
        qa, qb = plan.szafka.pietra[a - 1], plan.szafka.pietra[b - 1]
        punkty = [[c + d for c, d in zip(o, qa.przesuniecie)] for o in k["punkty"]] if a == b else _droga(plan, qa, qb)
        wynik.append({**k, "punkty": punkty, "zapas": k["zapas"] if a == b else k["zapas"] + plan.szafka.gl + ZAPAS_NA_WYSUNIECIE})
    return wynik


def _droga(plan, qa, qb):
    """Punkty: przepust pierwszego piętra, szyb na obu wysokościach, przepust drugiego piętra."""
    wym, v = plan.szafka, pietra.obrot(plan.projekt)
    if not qa.przepusty or not qb.przepusty:
        return []
    konce = [(x, y, z + q.z) for q in (qa, qb) for x, y, z in q.przepusty[:1]]
    w_szybie = [_w_szybie(wym, k) for k in konce]
    return [list(v.punkt(k)) for k in (konce[0], w_szybie[0], w_szybie[1], konce[1])]


def _w_szybie(wym, k):
    x, y, z = k
    bok = wym.boki_przewodow[0]
    if bok == "y+":
        return x, (wym.gl + wym.yt) / 2, z
    if bok == "y-":
        return x, y - 12.0, z
    return (wym.xl - wym.polka - wym.szyb(bok) / 2, y, z) if bok == "x-" else (wym.xp + wym.polka + wym.szyb(bok) / 2, y, z)


# ------------------------------------------------------------------ uwagi

def _uwagi(plan, wym):
    p = wym.p
    if p["uszczelnienie"]:
        plan.uwagi.append(("informacja", "", T("obudowy z szufladami nie da się uszczelnić; uszczelki wrócą po zmianie kształtu na pudełko")))
    for q in wym.pietra:
        _wystajace(plan, wym, q)
        _wtyczki_z_przodu(plan, q)
        _zlacza_z_boku(plan, wym, q)
    for k in pietra.miedzy_pietrami(plan.projekt):
        punkty = przewody.trasa(k, plan.umieszczone)
        if len(k["punkty"]) < 4:
            plan.uwagi.append(("ostrzezenie", "", T("{0}: łączy dwa piętra, a nie ma dla niego drogi; wybierz drogę przewodów i włącz przepusty obu szuflad").format(k["nazwa"])))
        elif punkty:
            plan.uwagi.append(("informacja", "", T("{0}: utnij ok. {1:.0f} mm, żeby szufladę dało się wysunąć bez odłączania").format(k["nazwa"], math.ceil(przewody.ocen(k, punkty)[0] / 10) * 10)))


def _wystajace(plan, wym, q):
    for bok, (mm, ident) in szuflada.wystaje(q).items():
        nazwa = q.plan.umieszczone[ident].e["nazwa"]
        if bok == "y+":
            if q.gl + mm > wym.yt:
                plan.uwagi.append(("blad", ident, T("{0}: wystaje {1:.1f} mm za szufladę i uderza w tylną ściankę; pogłęb szyb albo obróć płytkę").format(nazwa, mm)))
        elif mm > wym.luz + 0.05:
            plan.uwagi.append(("blad", ident, T("{0}: wystaje {1:.1f} mm poza bok szuflady i zahaczy o prowadnice; obróć płytkę złączem do czoła albo do tyłu").format(nazwa, mm)))


def _wtyczki_z_przodu(plan, q):
    """Wtyczka w czole ma ominąć uchwyty wszystkich szuflad, także sąsiednich pięter."""
    uchwyty = [k.bryla() for k in plan.ksztalty if k.opis == szuflada.UCHWYT and k.dzialanie != OTWOR]
    for z in q.plan.zlacza():
        b = wyprowadzenia.obwiednia_wtyczki(z) if z.otwarte and z.sciana in BOCZNE else None
        if b and any(zderzenie(b.przesunieta(q.przesuniecie), u, -0.05) for u in uchwyty):
            plan.uwagi.append(("ostrzezenie", z.element, T("{0}: wtyczka zahacza o uchwyt szuflady; przesuń go albo wybierz wycięcie na palec").format(z.nazwa)))


def _zlacza_z_boku(plan, wym, q):
    """Złącze skierowane w bok albo do tyłu kończy się w szybie; gdy go tam nie ma, szafka dostaje otwór na wtyczkę."""
    for z in q.plan.zlacza():
        if z.otwarte and z.rodzaj not in W_POKRYWIE and z.sciana in ("pokrywa", "dno"):
            plan.uwagi.append(("ostrzezenie", z.element, T("{0}: patrzy w górę albo w dół, a nad szufladą i pod nią są inne; obróć płytkę albo wybierz „Wtyczka w środku obudowy”").format(z.nazwa)))
        if not z.otwarte or z.sciana not in BOCZNE:
            continue
        bok = pietra.sciana_lokalna(plan.projekt, z.sciana)
        if bok == "y-":
            continue
        if wym.szyb(bok):
            _miejsce_w_szybie(plan, wym, q, z, bok)
            continue
        od = wyprowadzenia.licowania(z, q.plan.wnetrze.granice, q.scianka)[1]
        k = wyprowadzenia.otwor_na_wtyczke(z, od - 0.5, od + 60.0)
        plan.ksztalty.append(dataclasses.replace(k, uklad=k.uklad.przesuniety(q.przesuniecie)))
        plan.uwagi.append(("informacja", z.element, T("{0}: w obudowie jest otwór na wtyczkę; szufladę wysuniesz dopiero po jej odłączeniu").format(z.nazwa)))


def _miejsce_w_szybie(plan, wym, q, z, bok):
    b = wyprowadzenia.obwiednia_wtyczki(z)
    if b is None:
        return
    od, do = q.lokalnie(b)
    miejsce = {"y+": wym.yt - do[1], "x-": od[0] - (wym.xl - wym.polka - wym.szyb("x-")), "x+": wym.xp + wym.polka + wym.szyb("x+") - do[0]}[bok]
    if miejsce < -0.5:
        plan.uwagi.append(("ostrzezenie", z.element, T("{0}: wtyczka z przewodem nie mieści się w szybie; ustaw jego głębokość na co najmniej {1:.0f} mm").format(z.nazwa, math.ceil(wym.szyb(bok) - miejsce))))
