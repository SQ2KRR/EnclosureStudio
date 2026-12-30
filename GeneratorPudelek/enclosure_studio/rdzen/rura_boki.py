"""Płaskie pola na boku rury: przyciski, kontrolki, przepusty i napis, a do tego uchwyty na ścianę.

Pole wystaje minimalnie ponad rurę, a od środka ścianka jest pod nim wybrana,
więc wszędzie ma tę samą grubość. Oba końce są ścięte pod 45°, bo rura
drukuje się na stojąco i pole nie może wisieć w powietrzu.
"""

import math
from dataclasses import dataclass, replace

from . import dlawik, gniazdo_anteny, pismo, sterowanie, uszczelki_otworow, wyprowadzenia
from .ksztalty import DODAJ, OTWOR, Ksztalt, pryzmat, pudlo, walec
from .przestrzen import SCIANY, SWIAT, Uklad, wektorowy
from .rura_wnetrze import WZDLUZ
from .umieszczenie import Umieszczony
from enclosure_studio.jezyk import T

BOKI = ("pokrywa", "y-", "y+")
NAZWY = {"pokrywa": T("z góry"), "y-": T("z przodu"), "y+": T("z tyłu")}
NAD_RURA = 0.6
LUZ_NAKRETKI = 0.8
BRZEG = 2.0              # płaskie miejsce dookoła złącza
SCIANKA_UCHWYTU, SZER_UCHWYTU, PODSTAWA_UCHWYTU, LUZ_UCHWYTU = 3.6, 14.0, 5.0, 0.25
OTWARCIE_UCHWYTU = math.radians(62)      # połowa kąta, pod którym uchwyt jest otwarty: rura wchodzi z zatrzaskiem
UCHWYTY_PRZY = (0.22, 0.78, 0.3, 0.7, 0.15, 0.85, 0.4, 0.6, 0.5)


@dataclass(frozen=True)
class Pole:
    """Płaskie pole na boku rury, opisane wzdłuż osi X i w poprzek."""

    sciana: str
    x: float
    polowa_x: float
    polowa_w: float          # w poprzek rury
    wysokosc: float          # odległość lica od osi rury
    element: str = ""

    def skos(self, rz):
        """Ile wzdłuż rury zajmuje ścięcie pod 45°, zanim zejdzie do jej powierzchni."""
        return self.wysokosc - math.sqrt(max(rz * rz - self.polowa_w ** 2, 0.0))


def promien_lica(z):
    """Promień koła, które złącze zajmuje na zewnętrznym licu ścianki."""
    if z.rodzaj == gniazdo_anteny.RODZAJ:
        return max(z.panel["kolnierz_sr"], z.panel["pole_sr"]) / 2 + 0.3
    if z.rodzaj == "dlawik":
        return dlawik.promien_czola(z.panel)
    if z.rodzaj == "sterowanie":
        return sterowanie.zasieg(z)
    if uszczelki_otworow.rodzaj({"uszczelki_otworow": True, "uszczelki_pokrywy": True}, z) == "mankiet":
        return math.hypot(*uszczelki_otworow.zasieg_mankietu(z))
    k = z.wtyczka or z.gniazdo
    return max(k.get("srednica", 0.0), math.hypot(k.get("szer", 0.0), k.get("wys", 0.0))) / 2 + 1.0


def promienie(u):
    """(promień na zewnętrznym licu, promień części wewnątrz rury) złącza panelowego."""
    z = u.zlacza[0]
    lico, os = z.plaszczyzna(), max(range(3), key=lambda n: abs(z.os[n]))
    w_poprzek = [n for n in range(3) if n != os]
    w_srodku = [b for b in u.bryly if (b.gora[os] > lico + 0.1 if z.os[os] < 0 else b.dol[os] < lico - 0.1)]
    # Tylne części złączy panelowych są okrągłe, więc liczy się połowa boku, a nie przekątna.
    wewn = max((max(z.punkt[n] - b.dol[n], b.gora[n] - z.punkt[n]) for b in w_srodku for n in w_poprzek), default=0.0)
    return promien_lica(z), wewn + (gniazdo_anteny.STOZEK if z.rodzaj == gniazdo_anteny.RODZAJ else 0.0)


def polowa_pola(u, sciana):
    """Pole mieści z zewnątrz główkę, a od środka nakrętkę, która musi wejść w wybranie ścianki."""
    zewn, wewn = promienie(u)
    return max(zewn + BRZEG, wewn + LUZ_NAKRETKI + sciana)


def ustaw(u, y, z, r):
    """Element na boku: wzdłuż rury tam, gdzie postawił go użytkownik, w poprzek zawsze na osi."""
    q = u.zlacza[0]
    lico, i = r + NAD_RURA, 1 if q.sciana[0] == "y" else 2
    znak = 1.0 if q.sciana in ("pokrywa", "y+") else -1.0
    v = [0.0, y - q.punkt[1], z - q.punkt[2]]
    v[i] = (y, z)[i - 1] + znak * lico - q.plaszczyzna()
    return Umieszczony(u.e, u.postac, u.uklad.przesuniety(v))


# ------------------------------------------------------------------ otwory w dowolnej ściance rury

def otwory(plan, z, grubosc, zlacza):
    """Kształty i uwagi złącza w ściance o podanej grubości; wspólne dla dekielków i pól na boku."""
    p, rura = plan.p, plan.rura
    # Rura nie ma dna ani stołu pod złączem, więc ograniczenia płaskiej obudowy odsuwamy poza zasięg.
    warunki = {**p, "sciana": grubosc, "pokrywa": grubosc, "dno": 1e3, "zakladka": 0.0}
    granice = {"x-": -rura.x0, "x+": rura.x1, "y-": rura.r + NAD_RURA - rura.y, "y+": rura.r + NAD_RURA + rura.y, "pokrywa": rura.r + NAD_RURA + rura.z, "dno": 1e3}
    wew, _ = wyprowadzenia.licowania(z, granice, grubosc)
    if z.rodzaj == gniazdo_anteny.RODZAJ:
        # „pokrywa” znaczy tu tyle, co ścianka bez wystającego pola: kołnierz anteny leży na licu dekielka.
        wynik = gniazdo_anteny.ksztalty(warunki, z, wew, "pokrywa") + (gniazdo_anteny.uszczelka(z, wew) if p["uszczelnienie"] else [])
        return wynik, [("informacja", T("{0}: przewód podłącz do płytki dopiero po wkręceniu anteny, bo obraca się razem z nią").format(z.nazwa))]
    if z.rodzaj == "dlawik":
        warunki["sciana"] = grubosc - dlawik.MIN_WYSUNIECIE      # kołnierz chowa się w ściance, więc lico zostaje płaskie do druku
        return dlawik.ksztalty(warunki, grubosc, z, wew, wyprowadzenia.uklad_zlacza(z))
    return wyprowadzenia.otwory(warunki, z, granice, plan.projekt["wkrety"], zlacza)


# ------------------------------------------------------------------ pola

def dodaj(plan, elementy):
    """Pola pod elementami boku, napis i uchwyty do przykręcenia."""
    zlacza = plan.zlacza()
    for u in elementy:
        z = plan.umieszczone[u.id].zlacza[0]
        if not z.otwarte:
            continue
        a = polowa_pola(plan.umieszczone[u.id], plan.rura.sciana)
        _pole(plan, Pole(z.sciana, z.punkt[0], a, a, plan.rura.rz + NAD_RURA, u.id), wybranie=True)
        ksztalty, uwagi = otwory(plan, z, plan.rura.sciana, zlacza)
        plan.ksztalty += [replace(k, czesc="korpus") if k.czesc == "pokrywa" else k for k in ksztalty]
        plan.uwagi += [(poziom, u.id, tresc) for poziom, tresc in uwagi]
    _napis(plan)
    _sprawdz(plan)
    _uchwyty(plan)


def _uklad_pola(rura, sciana):
    """x wzdłuż rury, y od osi na zewnątrz, z w poprzek."""
    n = SCIANY[sciana]
    poprzek = wektorowy((1.0, 0.0, 0.0), n)
    return Uklad(tuple(((1.0, 0.0, 0.0)[i], n[i], poprzek[i]) for i in range(3)), (0.0, rura.y, rura.z))


def _pole(plan, q, wybranie):
    rura = plan.rura
    rura.pola.append(q)
    u, h = _uklad_pola(rura, q.sciana), q.wysokosc
    dol = max(math.sqrt(max(rura.rz ** 2 - q.polowa_w ** 2, 0.0)) - 1.0, 0.0)
    plan.ksztalty.append(pryzmat("korpus", DODAJ, _trapez(q.x, q.polowa_x, dol, h), -q.polowa_w, q.polowa_w, u, T("pole na boku"), q.element))
    if not wybranie:
        return
    g, w = h - rura.sciana, q.polowa_w - rura.sciana
    if w <= 1.0:
        return
    dol = math.sqrt(max(rura.r ** 2 - w ** 2, 0.0)) - 1.0
    # Wybranie idzie od środka rury, więc rozszerza się w stronę osi tak samo, jak pole w stronę ścianki.
    plan.ksztalty.append(pryzmat("korpus", OTWOR, _trapez(q.x, max(q.polowa_x - rura.sciana, 1.0), min(dol, g - 0.5), g), -w, w, u, T("wybranie pola"), q.element))


def _trapez(x, polowa, dol, gora):
    d = gora - dol
    return [(x - polowa - d, dol), (x + polowa + d, dol), (x + polowa, gora), (x - polowa, gora)]


def _sprawdz(plan):
    rura = plan.rura
    od = rura.czolo("x-") + rura.dekielki["x-"].na_rurze
    do = rura.czolo("x+") - rura.dekielki["x+"].na_rurze
    for q in rura.pola:
        a, b = q.x - q.polowa_x - 1.0, q.x + q.polowa_x + 1.0
        if a < od - 0.05 or b > do + 0.05:
            plan.uwagi.append(("blad", q.element, T("pole na boku wchodzi na gwint albo kołnierz dekielka; przesuń je o {0:.0f} mm w stronę środka rury albo wydłuż rurę").format(max(od - a, b - do))))
    for i, a in enumerate(rura.pola):
        for b in rura.pola[i + 1:]:
            if a.sciana == b.sciana and abs(a.x - b.x) < a.polowa_x + b.polowa_x + min(a.skos(rura.rz), b.skos(rura.rz)):
                plan.uwagi.append(("blad", a.element or b.element, T("pola na boku rury zachodzą na siebie; rozsuń je wzdłuż rury")))


# ------------------------------------------------------------------ napis

def _napis(plan):
    p, rura = plan.p, plan.rura
    tekst = p["napis"].strip()
    if not tekst:
        return
    szer, dol, gora = pismo.obrys(tekst, p["napis_wys"], p["napis_czcionka"])
    a, b = p["napis_wys"] / 2 + 2.0 + max(-dol, 0.0), szer / 2 + 3.0
    if a > 0.75 * rura.rz:
        plan.uwagi.append(("ostrzezenie", "", T("litery {0:g} mm są za wysokie na bok tej rury; daj najwyżej {1:g} mm").format(p['napis_wys'], math.floor(1.5 * rura.rz - 4 - 2 * max(-dol, 0)))))
        return
    od = rura.czolo("x-") + rura.dekielki["x-"].na_rurze + b + 1.0
    do = rura.czolo("x+") - rura.dekielki["x+"].na_rurze - b - 1.0
    if od > do:
        plan.uwagi.append(("ostrzezenie", "", T("napis ma {0:.0f} mm i nie mieści się między dekielkami; skróć go, zmniejsz litery albo wydłuż rurę").format(szer)))
        return
    srodek = (rura.x0 + rura.x1) / 2
    miejsca = [srodek + p["napis_x"]] if not p["napis_auto"] else [srodek + s * k for k in range(int(do - od) + 1) for s in (1, -1)]
    zajete, skos = [q for q in rura.pola if q.sciana == "pokrywa"], Pole("pokrywa", 0.0, b, a, rura.rz + NAD_RURA).skos(rura.rz)
    x = next((m for m in miejsca if od - 0.01 <= m <= do + 0.01 and not any(abs(m - q.x) < b + q.polowa_x + q.skos(rura.rz) + skos for q in zajete)), None)
    if x is None:
        plan.uwagi.append(("ostrzezenie", "", T("na górze rury nie ma w tym miejscu wolnego pola na napis; przesuń go, przesuń przyciski albo skróć tekst")))
        return
    _pole(plan, Pole("pokrywa", x, b, a, rura.rz + NAD_RURA), wybranie=False)
    lico = rura.z + rura.rz + NAD_RURA
    plan.srodek_napisu = (x, rura.y)
    plan.napis_rury = Ksztalt("korpus", OTWOR, "tekst", (x, rura.y, szer, p["napis_wys"], tekst), lico - p["napis_gleb"], lico + 1.0, SWIAT, "napis")


# ------------------------------------------------------------------ uchwyty

def _uchwyty(plan):
    """Zatrzaskowe obejmy z płaską podstawą: przykręcasz je do ściany, a rurę wciskasz."""
    p, rura = plan.p, plan.rura
    if p["uszy"] == "brak":
        return
    od, do = rura.czolo("x-") + rura.dekielki["x-"].na_rurze + 1.0, rura.czolo("x+") - rura.dekielki["x+"].na_rurze - 1.0
    polowa, wolne = SZER_UCHWYTU / 2, []
    for t in UCHWYTY_PRZY:
        x = od + t * (do - od)
        obok_pol = all(q.sciana == "pokrywa" or abs(x - q.x) > polowa + q.polowa_x + q.wysokosc * 0.5 for q in rura.pola)
        if od + polowa <= x <= do - polowa and obok_pol and all(abs(x - inny) > SZER_UCHWYTU + 2 for inny in wolne):
            wolne.append(x)
    if len(wolne) < 2:
        plan.uwagi.append(("ostrzezenie", "", T("rura jest za krótka albo zajęta przez pola, więc mieści się ") + (T("tylko jeden uchwyt") if wolne else T("żaden uchwyt")) + T(" na ścianę")))
    rura.uchwyty = sorted(wolne[:2])
    for x, nazwa in zip(rura.uchwyty, ("uchwyt_lewy", "uchwyt_prawy")):
        plan.ksztalty += _uchwyt(rura, x, nazwa, p["ucho_otwor"])


def _uchwyt(rura, x, czesc, otwor):
    r, u = rura.rz + LUZ_UCHWYTU, Uklad(WZDLUZ.obrot, (x, rura.y, rura.z))
    z0, z1, zewn = -SZER_UCHWYTU / 2, SZER_UCHWYTU / 2, r + SCIANKA_UCHWYTU
    # Podstawa schodzi niżej niż dekielki, żeby rura nie opierała się nimi o ścianę.
    spod = -max(rura.r_najwiekszy + 1.0, zewn + 0.5)
    srodek_wkreta, szer = zewn + otwor / 2 + 2.5, zewn + otwor + 6.0
    s, c = math.sin(OTWARCIE_UCHWYTU), math.cos(OTWARCIE_UCHWYTU)
    daleko = 3 * zewn
    luk = [(0.0, 0.0), (daleko * s, daleko * c), (daleko * s, daleko), (-daleko * s, daleko), (-daleko * s, daleko * c)]
    pion = Uklad(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), (x, rura.y, rura.z))
    return [walec(czesc, DODAJ, 0, 0, zewn, z0, z1, u, "uchwyt"),
            pudlo(czesc, DODAJ, -szer, spod, szer, spod + PODSTAWA_UCHWYTU, z0, z1, u, T("podstawa uchwytu"), r=1.5),
            pudlo(czesc, DODAJ, -0.6 * zewn, spod + 0.5, 0.6 * zewn, -0.5 * r, z0, z1, u, T("podstawa uchwytu")),
            walec(czesc, OTWOR, 0, 0, r, z0 - 1, z1 + 1, u, T("miejsce na rurę")),
            pryzmat(czesc, OTWOR, luk, z0 - 1, z1 + 1, u, T("otwarcie uchwytu")),
            *(walec(czesc, OTWOR, 0.0, b * srodek_wkreta, otwor / 2, spod - 1, spod + PODSTAWA_UCHWYTU + 40, pion, T("otwór uchwytu")) for b in (1, -1))]


def _wystaje(b, rura):
    y, z = max(b.dol[1], min(rura.y, b.gora[1])) - rura.y, max(b.dol[2], min(rura.z, b.gora[2])) - rura.z
    return math.hypot(y, z) < rura.r - 0.2


def zaslania(plan, u):
    """Czy element boku stoi na drodze tego, co wysuwa się razem z szufladą: wtedy zakłada się go na końcu."""
    swoje = [b for b in u.bryly if _wystaje(b, plan.rura)]
    ruchome = [b for v in plan.umieszczone.values() if v.id != u.id and not any(z.panelowe for z in v.zlacza) for b in v.sztywne()]
    z_lewej = [b for b in ruchome if b.dol[0] < u.zlacza[0].punkt[0]]
    z_prawej = [b for b in ruchome if b.gora[0] > u.zlacza[0].punkt[0]]

    def trafia(bryly):
        return any(b.dol[1] < c.gora[1] and c.dol[1] < b.gora[1] and b.dol[2] < c.gora[2] and c.dol[2] < b.gora[2] for b in bryly for c in swoje)
    return trafia(z_lewej) and trafia(z_prawej)
