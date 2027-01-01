"""Gałki luzem: zaprojektowane, ale jeszcze nie założone na żadną oś, i przekładanie ich między elementami.

Gałka zawsze jest osobną częścią do druku. Dopóki nikt jej nie założy, stoi obok obudowy albo na tym, co ma pod sobą,
więc nigdy w nic nie wchodzi. Położona na osi enkodera albo potencjometru staje się jego gałką.
"""

import copy
import math
from itertools import count
from string import ascii_uppercase

from . import galka, pietra, sterowanie, uklad_radia
from .ksztalty import DODAJ, OS
from .przestrzen import SWIAT, Uklad, pudlo_swiata

OBOK, NAD = 12.0, 0.5             # odstęp od obudowy i szczelina nad tym, na czym gałka stoi
SPOD = 0.6                        # od tej wysokości nad licem zaczyna się gałka z generatora
BEZ_GALKI = 0.0
OS_DOMYSLNA = {"sr": 6.0, "plaska": 4.5, "dl": 15.0, "komora_sr": 11.6, "komora_wys": 2.5}


def znajdz(projekt, ident):
    return next((g for g in projekt["galki"] if g["id"] == ident), None)


def identy(projekt):
    return {g["id"] for g in projekt["galki"]}


def nowa(projekt, sr, wys, ust, os_=None, x=0.0, y=0.0, scianka=None):
    """`scianka` to panel radiostacji, przed którym stoi gałka; w pozostałych obudowach położenie liczy się od początku obudowy."""
    numer = projekt["nastepny_numer"]
    projekt["nastepny_numer"] = numer + 1
    zajete = {g["nazwa"] for g in projekt["galki"]}
    # Litery, a nie liczby: FreeCAD gubi się w etykietach zakończonych cyfrą i przy następnej dopisuje „002”.
    nazwa = next(n for n in (litera * ile for ile in count(1) for litera in ascii_uppercase) if n not in zajete)
    g = {"id": f"g{numer}", "nazwa": nazwa, "sr": sr, "wys": wys, "ust": galka.pelne(ust), "os": {**OS_DOMYSLNA, **(os_ or {})}, "x": x, "y": y, "scianka": scianka}
    projekt["galki"].append(g)
    return g


def usun(projekt, ktore):
    projekt["galki"] = [g for g in projekt["galki"] if g["id"] not in set(ktore)]


# ------------------------------------------------------------------ bryły gałek luzem

def os_wlasna(opis):
    """Oś z suwmiarki; komora pod gałką ma sens tylko wtedy, gdy nakrętka jest szersza od osi."""
    return galka.Os(opis["sr"], min(opis["plaska"], opis["sr"]), opis["dl"], False, opis["komora_sr"], opis["komora_wys"] + 0.5 if opis["komora_sr"] > opis["sr"] else 0.0)


def policz(g):
    return galka.policz(g["ust"], g["sr"], g["wys"], SPOD, os_wlasna(g["os"]))


def promien(g):
    """Miejsce zajęte przez gałkę razem z oponą i obejmą."""
    gotowa = policz(g)[0]
    return max(galka.promien_calosci(gotowa), gotowa.obejma.r if gotowa.obejma else 0.0)


def _uklad_scianki(plan, g):
    """Panel radiostacji jest pokrywą własnego pudełka, więc „w górę” znaczy przy nim „przed panelem”."""
    return plan.szafka.panele[panel(plan.projekt, g)].uklad if pietra.radiowa(plan.projekt) else SWIAT


def panel(projekt, g):
    return g.get("scianka") if g.get("scianka") in pietra.PANELE else "przod"


def miejsce_w_sciance(plan, g, punkt):
    """(x, y) gałki zapisywane w projekcie dla punktu podanego we współrzędnych całej obudowy."""
    return _uklad_scianki(plan, g).odwrotnie(punkt)[:2]


def _pudla(plan, uklad, bez=()):
    """[(dół, góra)] wszystkiego, na czym gałka mogłaby stanąć, w układzie ścianki."""
    bryly = [k.bryla() for k in plan.ksztalty if k.dzialanie == DODAJ and k.wlasciciel not in bez] + [b for u in plan.umieszczone.values() for b in u.sztywne()]
    if not plan.szafka:
        (x0, y0, x1, y1), (z0, z1) = plan.obrys_z_uszami, plan.zakres_z      # ścianek pudełka i rury nie ma wśród kształtów, bo buduje je dopiero generator brył
        bryly.append(pudlo_swiata((x0, y0, z0), (x1, y1, z1 + plan.nad_pokrywa)))
    for b in bryly:
        n = [uklad.odwrotnie(p) for p in b.naroza()]
        yield tuple(min(p[i] for p in n) for i in range(3)), tuple(max(p[i] for p in n) for i in range(3))


def _zachodzi(x, y, r, od, do):
    return math.hypot(max(od[0] - x, 0.0, x - do[0]), max(od[1] - y, 0.0, y - do[1])) < r


def _podloga(plan, g, pudla):
    """Stół, na którym stoi obudowa, a przy radiostacji lico panelu: gałka wisi wtedy obok niego, zwrócona tak samo."""
    if pietra.radiowa(plan.projekt):
        q = plan.szafka.panele[panel(plan.projekt, g)].plan
        return q.wnetrze.h + q.p["pokrywa"]
    return min((od[2] for od, _ in pudla), default=0.0)


class Podloze:
    """Na czym stanie gałka w dowolnym miejscu; plan przegląda się raz, więc da się o to pytać przy każdym ruchu myszy."""

    def __init__(self, plan, g):
        self.scianka, self.r = _uklad_scianki(plan, g), promien(g)
        obce = {k.wlasciciel for k in plan.luzem.get(g["id"], ())}
        self.pudla = [] if plan.projekt.get("bez_obudowy") else list(_pudla(plan, self.scianka, obce))
        self.podloga = _podloga(plan, g, self.pudla) if self.pudla else 0.0
        self.spod = min(min(k.z0, k.z1) for k in galka.ksztalty(policz(g)[0], g["id"], SWIAT))

    def pod(self, x, y):
        """Wysokość tego, co jest pod gałką, albo None, gdy stoi na podłodze."""
        return max((do[2] for od, do in self.pudla if _zachodzi(x, y, self.r + NAD, od, do)), default=None)

    def uklad(self, x, y):
        pod = self.pod(x, y)
        return self.scianka.zloz(Uklad(przesuniecie=(x, y, (self.podloga if pod is None else pod + NAD) - self.spod)))


def dodaj_do_planu(plan):
    """Kształty gałek luzem na końcu planu, gdy cała reszta ma już swoje miejsca."""
    for g in plan.projekt.get("galki", ()):
        gotowa, uwagi = policz(g)
        podloze = Podloze(plan, g)
        if podloze.pod(g["x"], g["y"]) is not None:
            plan.na_obudowie.add(g["id"])
        plan.luzem[g["id"]] = galka.ksztalty(gotowa, g["id"], podloze.uklad(g["x"], g["y"]), g["id"])
        plan.ksztalty += plan.luzem[g["id"]]
        plan.uwagi += [(poziom_, "", f"{g['nazwa']}: {tresc}") for poziom_, tresc in uwagi]


def wolne_miejsce(plan, r, scianka=None):
    """Obok obudowy, z prawej, za gałkami, które już tam stoją."""
    if pietra.radiowa(plan.projekt):
        x0, y0, x1, y1 = plan.szafka.panele[scianka or "przod"].plan.obrys_z_uszami
    else:
        x0, y0, x1, y1 = (0.0,) * 4 if plan.projekt.get("bez_obudowy") else plan.obrys_z_uszami
    x = x1 + OBOK + r if x1 > x0 else 0.0
    for g in plan.projekt["galki"]:
        if not pietra.radiowa(plan.projekt) or panel(plan.projekt, g) == (scianka or "przod"):
            x = max(x, g["x"] + promien(g) + OBOK + r)
    return round(x, 1), round((y0 + y1) / 2, 1)


def odsun(przed, projekt, plan):
    """Obudowa urosła i weszła pod gałkę, która stała obok: gałka odsuwa się na wolne miejsce. `przed` to projekt i plan sprzed zmiany."""
    stary, stary_plan = przed
    staly_obok = {g["id"]: (g["x"], g["y"]) for g in stary["galki"] if stary_plan and g["id"] not in stary_plan.na_obudowie}
    do_odsuniecia = [g for g in projekt["galki"] if g["id"] in plan.na_obudowie and staly_obok.get(g["id"]) == (g["x"], g["y"])]
    for g in do_odsuniecia:
        g["x"] = g["y"] = -1e4      # na czas szukania nie zajmuje miejsca żadnej innej
        g["x"], g["y"] = wolne_miejsce(plan, promien(g), g.get("scianka"))
    return bool(do_odsuniecia)


# ------------------------------------------------------------------ osie i zakładanie

def osie(plan):
    """Znaczniki osi, na które da się założyć gałkę; `wlasciciel` to element."""
    return [k for k in plan.ksztalty if k.dzialanie == OS]


def ma_os(projekt, e):
    return "galka_sr" in projekt["definicje"][e["typ"]]["wymiary"]


def _zlacze(projekt, e):
    return projekt["definicje"][e["typ"]]["zlacza"][0]["id"]


def _element(projekt, ident):
    return next(e for e in projekt["elementy"] if e["id"] == ident)


def zalozona(projekt, e):
    """(średnica, wysokość, ustawienia) gałki elementu; ustawienia None oznaczają prostą gałkę, a średnica 0 jej brak."""
    from .projekt import postac
    w = postac(projekt, e).w
    return w["galka_sr"], w["galka_wys"], e["zlacza"].get(_zlacze(projekt, e), {}).get("galka")


def zdejmij_z(projekt, e):
    """Element zostaje bez gałki; można na niego założyć kupioną."""
    e["zlacza"].get(_zlacze(projekt, e), {}).pop("galka", None)
    e["wymiary"]["galka_sr"] = {"wartosc": BEZ_GALKI, "zrodlo": "potwierdzone"}


def prosta(projekt, e):
    """Zwykła gałka zamiast zaprojektowanej zachowuje jej wielkość; po zdjętej wraca wielkość z biblioteki."""
    if not zalozona(projekt, e)[0]:
        e["wymiary"].pop("galka_sr", None)
    e["zlacza"].get(_zlacze(projekt, e), {}).pop("galka", None)


def zaloz(projekt, ident, element):
    """Gałka luzem trafia na oś. Zaprojektowana gałka, która tam była, staje luzem na jej miejscu, więc nikt jej nie straci."""
    g, e = znajdz(projekt, ident), _element(projekt, element)
    sr, wys, ust = zalozona(projekt, e)
    uklad_radia.zaloz_galke(e, _zlacze(projekt, e), g["sr"], g["wys"], {**g["ust"], "rowki": False})
    if sr and ust:
        g.update(sr=sr, wys=wys, ust=galka.pelne(ust))
    else:
        usun(projekt, [ident])


def przeloz(projekt, z, na):
    """Zamienia gałki dwóch elementów."""
    a, b = _element(projekt, z), _element(projekt, na)
    zamiana = [zalozona(projekt, e) for e in (a, b)]
    for e, (sr, wys, ust) in zip((b, a), zamiana):
        if sr and ust:
            uklad_radia.zaloz_galke(e, _zlacze(projekt, e), sr, wys, copy.deepcopy(ust))
        elif sr:
            e["zlacza"].get(_zlacze(projekt, e), {}).pop("galka", None)
            e["wymiary"].update(galka_sr={"wartosc": sr, "zrodlo": "potwierdzone"}, galka_wys={"wartosc": wys, "zrodlo": "potwierdzone"})
        else:
            zdejmij_z(projekt, e)


def zdejmij(projekt, element, plan, x=None, y=None):
    """Gałka elementu staje luzem; bez podanego miejsca obok obudowy. Zwraca ją albo None, gdy element jej nie miał."""
    e = _element(projekt, element)
    sr, wys, ust = zalozona(projekt, e)
    if not sr:
        return None
    os_ = plan_osi(plan, element)
    scianka = pietra.pietro(projekt, e) if pietra.radiowa(projekt) else None
    g = nowa(projekt, sr, wys, ust or {"krawedz": 0.8}, os_, scianka=scianka if scianka in pietra.PANELE else None)
    usun(projekt, [g["id"]])      # wolnego miejsca szukamy bez niej samej
    g["x"], g["y"] = (x, y) if x is not None else wolne_miejsce(plan, promien(g), g["scianka"])
    projekt["galki"].append(g)
    zdejmij_z(projekt, e)
    return g


def plan_osi(plan, element):
    """Oś elementu jako wymiary do wpisania w generatorze, liczone od lica, pod którym siedzi nakrętka."""
    z = next(q for q in plan.umieszczone[element].zlacza if q.rodzaj == "sterowanie")
    k = next(k for k in osie(plan) if k.wlasciciel == element)
    lico = min(k.z0, k.z1) - sterowanie.NAD_WNEKA
    o = sterowanie.os_elementu(z, z.panel, lico)
    return {"sr": o.sr, "plaska": o.plaska, "dl": round(o.koniec - lico, 2), "komora_sr": o.komora_sr, "komora_wys": round(max(o.komora_wys - lico - 0.5, 0.0), 2)}


def osadzenie(plan, element):
    """(spód gałki, oś) dla okna generatora."""
    z = next(q for q in plan.umieszczone[element].zlacza if q.rodzaj == "sterowanie")
    k = next(k for k in osie(plan) if k.wlasciciel == element)
    dol = min(k.z0, k.z1)
    return dol, sterowanie.os_elementu(z, z.panel, dol - sterowanie.NAD_WNEKA)
