"""Sześć powierzchni zewnętrznych obudowy: układy, zarysy i ustawienia faktur.

Faktura jest przypisana do nazwy powierzchni („przod”, „pokrywa”…), a nie do
numeru ściany bryły. Numery zmieniają się przy każdej zmianie wymiarów,
nazwa zostaje, więc faktura przeżywa każdą przebudowę.
"""

import copy
import math
from dataclasses import dataclass

import numpy as np

from . import faktury, pietra, radiator, radio, radio_dodatki, relief, sterowanie
from .ksztalty import DODAJ, NA_ZEWNATRZ, OTWOR, TLOCZENIE, odsun_wielokat
from .przestrzen import SCIANY, iloczyn
from enclosure_studio.jezyk import T

MIN_SCIANKA = 1.2             # tyle materiału musi zostać pod wgłębieniem
MAKS_WYPUKLOSC = 1.5
GLADKA = "gladka"
WIEKSZY_WZOR, GLEBSZY_WZOR = 1.8, 1.4
RAMKI = {"plaska": T("Płaska"), "wypukla": T("Wypukła"), "zaglebiona": T("Zagłębiona")}
KIERUNKI = {"wypukla": T("Wypukła"), "wklesla": T("Wklęsła")}
ZAKONCZENIA = {"sciete": T("Równo ścięte"), "cale_komorki": T("Tylko całe pola"), "lagodne": T("Łagodne")}
PASY = {
    "krawedzie": (T("Obrys, fazy i zaokrąglenia"), 3.0), "styk": (T("Styk podstawy z pokrywą"), 2.5), "okno": (T("Wyświetlacz"), 4.0),
    "sterowanie": (T("Przyciski i pokrętła"), 4.0), "zlacza": (T("Złącza"), 3.0), "sruby": (T("Otwory montażowe"), 2.0),
    "napis": (T("Napisy i oznaczenia"), 2.5), "wentylacja": (T("Szczeliny wentylacyjne"), 2.0),
}


@dataclass(frozen=True)
class Powierzchnia:
    nazwa: str
    czesc: str
    sciana: str
    w_prawo: tuple      # kierunek „w prawo” dla patrzącego z zewnątrz
    w_gore: tuple

    @property
    def normalna(self):
        return SCIANY[self.sciana]

    def rzut(self, p):
        return iloczyn(self.w_prawo, p), iloczyn(self.w_gore, p)

    def punkt(self, a, b, c):
        """Punkt obudowy o współrzędnych (a, b) na powierzchni odległej o `c` od początku układu."""
        return tuple(a * self.w_prawo[i] + b * self.w_gore[i] + c * self.normalna[i] for i in range(3))


POWIERZCHNIE = {
    "pokrywa": Powierzchnia(T("Pokrywa (czoło)"), "pokrywa", "pokrywa", (1, 0, 0), (0, 1, 0)),
    "przod": Powierzchnia(T("Ścianka przednia"), "korpus", "y-", (1, 0, 0), (0, 0, 1)),
    "tyl": Powierzchnia(T("Ścianka tylna"), "korpus", "y+", (-1, 0, 0), (0, 0, 1)),
    "lewa": Powierzchnia(T("Ścianka lewa"), "korpus", "x-", (0, -1, 0), (0, 0, 1)),
    "prawa": Powierzchnia(T("Ścianka prawa"), "korpus", "x+", (0, 1, 0), (0, 0, 1)),
    "dno": Powierzchnia(T("Dno"), "korpus", "dno", (-1, 0, 0), (0, 1, 0)),
}


# Profil radiostacji drukuje się na stojąco, więc wzór dostają jego trzy widoczne ścianki. Panele leżą w druku licem na stole i zostają gładkie.
RADIOWE = {
    "pokrywa": Powierzchnia(T("Góra radiostacji"), "korpus", "pokrywa", (1, 0, 0), (0, 1, 0)),
    "lewa": Powierzchnia(T("Lewy bok radiostacji"), "korpus", "x-", (0, -1, 0), (0, 0, 1)),
    "prawa": Powierzchnia(T("Prawy bok radiostacji"), "korpus", "x+", (0, 1, 0), (0, 0, 1)),
}
SCIANKI_RADIA = {"pokrywa": "gora", "lewa": "lewo", "prawa": "prawo"}


def dostepne(projekt):
    """Powierzchnie, które w tym kształcie obudowy mogą mieć wzór."""
    return RADIOWE if pietra.radiowa(projekt) else POWIERZCHNIE


# ------------------------------------------------------------------ ustawienia

def domyslna(wzor):
    """Ustawienia startowe wzoru: jego typowa podziałka i głębokość, płaska ramka."""
    w = faktury.WZORY[wzor]
    return {"wzor": wzor, "podzialka": w.podzialka, "glebokosc": w.glebokosc, "kierunek": "wypukla",
            "zakonczenie": "cale_komorki" if w.komorkowy else "sciete", "ziarno": 7,
            "ramka": "plaska", "ramka_szer": 1.2, "ramka_wys": 0.4, "tabliczka": True, "najwezej": 5.0, "pasy": {k: v for k, (_, v) in PASY.items()}}


def przypisz(projekt, wzor, nazwy):
    """Ten sam wzór na podanych powierzchniach, a reszta gładka. Żebra radiatora schodzą z miejsc, na które wchodzi wzór, bo jedno zasłania drugie."""
    projekt["faktury"] = {} if wzor == GLADKA else {n: startowa(projekt, wzor) for n in nazwy}
    if projekt["faktury"]:
        radiator.ustap(projekt["parametry"], sciany=any(dostepne(projekt)[n].sciana != "pokrywa" for n in nazwy), pokrywa="pokrywa" in nazwy)


def startowa(projekt, wzor):
    """Na dużej radiostacji drobny wzór z pudełka zlałby się w szum, więc zaczyna się od większego i głębszego."""
    f = domyslna(wzor)
    if pietra.radiowa(projekt):
        # Między tłoczeniami zostają tylko trójkąty, więc duże pola wzoru by się w nich nie zmieściły.
        razy = WIEKSZY_WZOR if projekt["parametry"]["radio_tloczenia"] == "brak" else 1.0
        f.update(podzialka=min(round(f["podzialka"] * razy, 1), faktury.WZORY[wzor].zakres[1]), glebokosc=min(round(f["glebokosc"] * GLEBSZY_WZOR, 1), MAKS_WYPUKLOSC))
    return f


def uzupelnij(faktura):
    """Dopisuje brakujące pola i przycina liczby do bezpiecznych zakresów; None dla powierzchni gładkiej."""
    if not faktura or faktura.get("wzor") not in faktury.WZORY:
        return None
    wynik = {**domyslna(faktura["wzor"]), **copy.deepcopy(faktura)}
    wynik["pasy"] = {**{k: v for k, (_, v) in PASY.items()}, **{k: min(max(float(v), 1.0), 30.0) for k, v in faktura.get("pasy", {}).items()}}
    od, do = faktury.WZORY[wynik["wzor"]].zakres
    for pole, a, b in (("podzialka", od, do), ("glebokosc", 0.1, MAKS_WYPUKLOSC), ("ramka_szer", 0.6, 6.0), ("ramka_wys", 0.1, 1.2), ("najwezej", 0.0, 20.0)):
        wynik[pole] = min(max(float(wynik[pole]), a), b)
    return wynik


def przypisane(projekt):
    """Powierzchnie z fakturą: {nazwa: pełne ustawienia}."""
    zapis = projekt.get("faktury", {})
    return {n: f for n in dostepne(projekt) if (f := uzupelnij(zapis.get(n)))}


def dopasuj(plan, nazwa, faktura):
    """Ogranicza głębokość do grubości ścianki i poszerza pas przy styku; zwraca (ustawienia, uwagi)."""
    f, uwagi, pow_ = copy.deepcopy(faktura), [], dostepne(plan.projekt)[nazwa]
    p, radio_ = plan.p, pietra.radiowa(plan.projekt)
    grubosc = p["sciana"] if radio_ else {"pokrywa": p["pokrywa"], "dno": p["dno"]}.get(nazwa, p["sciana"])
    zapas = round(max(grubosc - MIN_SCIANKA, 0.0), 2)
    if f["kierunek"] == "wklesla" and f["glebokosc"] > zapas:
        uwagi.append(("ostrzezenie", "", T("faktura „{0}”: wgłębienie zmniejszono z {1:.2f} do {2:.2f} mm, żeby zostało {3:g} mm ścianki; pogrub ją, jeśli wzór ma być głębszy").format(pow_.nazwa, f['glebokosc'], zapas, MIN_SCIANKA)))
        f["glebokosc"] = zapas
    if f["ramka"] == "zaglebiona" and f["ramka_wys"] > zapas:
        f["ramka_wys"] = zapas
    boczna = pow_.sciana not in ("pokrywa", "dno") and not radio_
    if boczna and not p["uszczelnienie"] and "wklesla" in (f["kierunek"], "wklesla" if f["ramka"] == "zaglebiona" else ""):
        # Przy zakładce pokrywy ścianka ma tylko połowę grubości, więc wgłębienie nie może tam sięgać.
        f["pasy"]["styk"] = max(f["pasy"]["styk"], p["zakladka"] + 0.4)
    if boczna and p["narozniki_tpu"]:
        f["pasy"]["krawedzie"] = max(f["pasy"]["krawedzie"], 13.0)
    if min(f["glebokosc"], f["ramka_wys"] if f["ramka"] != "plaska" else 1.0) < 0.1:
        uwagi.append(("ostrzezenie", "", T("faktura „{0}”: ścianka jest za cienka na wgłębienie, powierzchnia zostaje gładka").format(pow_.nazwa)))
        return None, uwagi
    return f, uwagi


# ------------------------------------------------------------------ zarysy z planu

def poziom(plan, nazwa):
    """Odległość powierzchni od początku układu wzdłuż jej normalnej."""
    if pietra.radiowa(plan.projekt):
        return {"pokrywa": plan.szafka.h, "lewa": 0.0, "prawa": plan.szafka.w}[nazwa] + plan.szafka.scianka
    pow_ = POWIERZCHNIE[nazwa]
    return plan.wnetrze.granice[pow_.sciana] + _grubosc(plan, pow_)


def _grubosc(plan, pow_):
    return plan.p[pow_.sciana] if pow_.sciana in ("pokrywa", "dno") else plan.p["sciana"]


def _prostokat(x0, y0, x1, y1, r=0.0, n=6):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    if r < 0.05:
        return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], dtype=float)
    katy = [math.pi * (0.5 * q + 0.5 * k / n) for q in range(4) for k in range(n + 1)]
    srodki = [(x1 - r, y1 - r), (x0 + r, y1 - r), (x0 + r, y0 + r), (x1 - r, y0 + r)]
    return np.array([(srodki[i // (n + 1)][0] + r * math.cos(k), srodki[i // (n + 1)][1] + r * math.sin(k)) for i, k in enumerate(katy)])


def promien_zewnetrzny(plan, odsuniecie):
    """Promień naroża pionowego w odległości `odsuniecie` od wnętrza; ta sama reguła co w generatorze brył."""
    r = max(plan.r_wew + odsuniecie, 0.0)
    return max(r, plan.p["promien"] + odsuniecie - plan.p["sciana"]) if odsuniecie > 0 else r


def _obrys_radia(plan, nazwa):
    """Ścianka profilu między kołnierzami uszczelek obu paneli, bez zaokrąglonych krawędzi."""
    wym, pow_ = plan.szafka, RADIOWE[nazwa]
    r = max(pietra.naroze(plan.p) - wym.scianka, 0.0)
    od, do = radio.kolnierz(wym.panele["przod"].plan), wym.dl - radio.kolnierz(wym.panele["tyl"].plan)
    a = [pow_.rzut(q) for q in ((r, od, r), (wym.w - r, do, wym.h - r))]
    (x0, x1), (y0, y1) = (sorted(q[i] for q in a) for i in range(2))
    return relief.Petla(np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), ["krawedzie"] * 4)


def _obrys(plan, nazwa):
    if pietra.radiowa(plan.projekt):
        return _obrys_radia(plan, nazwa)
    p, w, pow_ = plan.p, plan.wnetrze, POWIERZCHNIE[nazwa]
    if nazwa in ("pokrywa", "dno"):
        koniec = "pokrywy" if nazwa == "pokrywa" else "dna"
        d = (plan.pas if nazwa == "pokrywa" else p["sciana"] + (plan.wysieg_scianki if p["cokol"] else 0.0)) - getattr(plan, "krawedz_" + koniec)
        a = [pow_.rzut((x, y, 0)) for x, y in ((w.x0 - d, w.y0 - d), (w.x1 + d, w.y1 + d))]
        xs, ys = sorted(q[0] for q in a), sorted(q[1] for q in a)
        punkty = _prostokat(xs[0], ys[0], xs[1], ys[1], promien_zewnetrzny(plan, d))
        return relief.Petla(punkty, ["krawedzie"] * len(punkty))
    d = p["sciana"]
    r = promien_zewnetrzny(plan, d)
    a = [pow_.rzut((x, y, 0))[0] for x, y in ((w.x0 - d, w.y0 - d), (w.x1 + d, w.y1 + d))]
    gora = w.h - plan.szczelina - (4.0 + plan.pas - p["sciana"] if p["uszczelnienie"] else p["krawedz_styku"])
    dol = -p["dno"] + (p["cokol_wys"] + plan.wysieg_scianki if p["cokol"] else plan.krawedz_dna)
    punkty = np.array([(min(a) + r, dol), (max(a) - r, dol), (max(a) - r, gora), (min(a) + r, gora)])
    return relief.Petla(punkty, ["krawedzie", "krawedzie", "styk", "krawedzie"])


def _klasa(plan, k):
    if k.opis in ("przelot śruby", "zagłębienie łba", "otwór ucha"):
        return "sruby"
    if k.opis == "szczelina":
        return "wentylacja"
    if k.opis in ("faza okna", "gniazdo szybki", "ramka okna"):
        return "okno"
    rodzaj = next((z.rodzaj for z in plan.zlacza() if z.element == k.wlasciciel and z.nazwa in k.opis), "")
    return {"okno": "okno", "dostep": "sterowanie", "sterowanie": "sterowanie", "": "krawedzie" if not k.wlasciciel else "zlacza"}.get(rodzaj, "zlacza")


def _przekroj(k, pow_, c):
    """Zarys kształtu w płaszczyźnie powierzchni albo None, gdy jej nie przecina."""
    os = k.uklad.wektor((0, 0, 1))
    zwrot = iloczyn(os, pow_.normalna)
    if abs(abs(zwrot) - 1) > 1e-6:
        return None
    lokalnie = (c - iloczyn(k.uklad.przesuniecie, pow_.normalna)) * zwrot
    if not min(k.z0, k.z1) - 1e-6 <= lokalnie <= max(k.z0, k.z1) + 1e-6:
        return None
    wiecej = k.rozszerzenie * (lokalnie - k.z0) / (k.z1 - k.z0) if k.rozszerzenie else 0.0
    if k.rodzaj == "walec":
        x, y, r = k.dane
        punkty = _prostokat(x - r - wiecej, y - r - wiecej, x + r + wiecej, y + r + wiecej, r + wiecej, 9)
    elif k.rodzaj == "pudlo":
        x0, y0, x1, y1, r = k.dane
        punkty = _prostokat(x0 - wiecej, y0 - wiecej, x1 + wiecej, y1 + wiecej, r + wiecej)
    elif k.rodzaj == "pryzmat":
        punkty = odsun_wielokat(list(k.dane), wiecej) if wiecej else k.dane
    else:
        return None
    return np.array([pow_.rzut(k.uklad.punkt((a, b, lokalnie))) for a, b in punkty])


def _dobudowki(plan, pow_, lico):
    """Żebra, uszy, osłony i ramka ekranu: ich obrys też dostaje gładki pas. Oddaje (punkty, klasa)."""
    for k in plan.ksztalty:
        if k.czesc != pow_.czesc or k.dzialanie != DODAJ or k.opis not in NA_ZEWNATRZ:
            continue
        # Ukośne tłoczenie oddaje swój prawdziwy zarys, bo prostokąt wokół niego zająłby całą ściankę.
        w_plaszczyznie = _przekroj(k, pow_, lico) if k.wlasciciel or k.opis == TLOCZENIE else None
        if w_plaszczyznie is not None:
            yield w_plaszczyznie, _klasa(plan, k)
            continue
        b, i = k.bryla(), next(i for i in range(3) if pow_.normalna[i])
        znak = pow_.normalna[i]
        plaska = pow_.sciana in ("pokrywa", "dno") and not plan.szafka      # w pudełku pokrywa i dno nie mają żeber ani uszu na licu
        if plaska or max(b.dol[i] * znak, b.gora[i] * znak) < lico + 0.05 or min(b.dol[i] * znak, b.gora[i] * znak) > lico:
            continue
        a, c = pow_.rzut(b.dol), pow_.rzut(b.gora)
        yield _prostokat(min(a[0], c[0]), min(a[1], c[1]), max(a[0], c[0]), max(a[1], c[1])), "krawedzie"


def zarys(plan, nazwa, prostokat_napisu=None):
    """(obrys, wycięcia) powierzchni policzone z samego planu, bez brył — dla podglądu i rozpoznawania otworów."""
    pow_, c = dostepne(plan.projekt)[nazwa], poziom(plan, nazwa)
    wyciecia = []
    for k in plan.ksztalty:
        if k.czesc != pow_.czesc or k.dzialanie != OTWOR:
            continue
        punkty = _przekroj(k, pow_, c)
        if punkty is not None:
            wyciecia.append(relief.Petla(punkty, [_klasa(plan, k)] * len(punkty)))
    wyciecia += [relief.Petla(q, [klasa] * len(q)) for q, klasa in _dobudowki(plan, pow_, c)]
    if nazwa == "pokrywa" and prostokat_napisu is not None:
        b = prostokat_napisu
        punkty = _prostokat(b.dol[0], b.dol[1], b.gora[0], b.gora[1])
        wyciecia.append(relief.Petla(punkty, ["napis"] * 4))
    return _obrys(plan, nazwa), wyciecia


def przeszkody(plan, nazwa, zarysy=(), tabliczka=True):
    """Pola, które muszą zostać płaskie, choć otwór ich nie pokazuje: gniazda nakrętek, gałek i tło napisu."""
    if pietra.radiowa(plan.projekt):
        return _przeszkody_radia(plan, nazwa)
    pow_, wynik = POWIERZCHNIE[nazwa], []
    litery = [z.punkty for z in zarysy if z.klasy[0] == "napis"]
    if tabliczka and litery:
        (x0, y0), (x1, y1) = np.vstack(litery).min(axis=0), np.vstack(litery).max(axis=0)
        wynik.append(relief.Tabliczka(x0, y0, x1, y1, "napis"))
    if nazwa in ("pokrywa", "dno"):
        # Bez ram pole wchodziłoby na ucha śrub i zostawiało tam pojedyncze, krótkie rzędy wzoru.
        (x0, y0), (x1, y1) = (f(_obrys(plan, nazwa).punkty, axis=0) for f in (np.min, np.max))
        wynik.append(relief.Ramy(x0, y0, x1, y1, "krawedzie"))
    if nazwa == "pokrywa":
        # Ramka szybki leży na pokrywie, więc wzór musi się skończyć przed nią także wtedy, gdy nie ma podestu.
        for k in (k for k in plan.ksztalty if k.opis == "ramka szybki" and k.dzialanie == DODAJ):
            b = k.bryla()
            wynik.append(relief.Tabliczka(b.dol[0], b.dol[1], b.gora[0], b.gora[1], "okno"))
        # Prześwit nie przebija lica, więc bryła go nie pokazuje, a wzór rozpraszałby światło.
        wynik += [relief.Tabliczka(*g.obrys, "sterowanie") for g in plan.diody]
        for k in (k for k in plan.ksztalty if k.opis.startswith("znak: ")):
            b = k.bryla()
            wynik.append(relief.Tabliczka(b.dol[0], b.dol[1], b.gora[0], b.gora[1], "napis"))
    for z in plan.zlacza():
        if not z.otwarte or z.sciana != pow_.sciana or not z.panelowe:
            continue
        k = z.wtyczka or z.gniazdo
        promien = sterowanie.zasieg(z) if z.rodzaj == "sterowanie" else k.get("srednica", max(k.get("szer", 0), k.get("wys", 0))) / 2
        wynik.append(relief.Przeszkoda(*pow_.rzut(z.punkt), promien, "sterowanie" if z.rodzaj == "sterowanie" else "zlacza"))
    return wynik


def _przeszkody_radia(plan, nazwa):
    """Głośnik, pokrętło albo gniazdo na tej ściance razem z miejscem, które zajmuje przed nią."""
    pow_, panel = RADIOWE[nazwa], plan.szafka.panele[SCIANKI_RADIA[nazwa]]
    return [relief.Przeszkoda(*pow_.rzut(panel.uklad.punkt(z.punkt)), radio_dodatki.promien_czola(panel.plan, u, z), "sterowanie" if z.rodzaj == "sterowanie" else "zlacza")
            for u in panel.elementy.values() for z in u.zlacza if z.otwarte and z.sciana == "pokrywa"]


def rozpoznaj(punkty, zewnetrzna, obrys, wyciecia):
    """Klasy odcinków pętli odczytanej z prawdziwej bryły: porównanie z zarysami znanymi z planu."""
    (x0, y0), (x1, y1) = punkty.min(axis=0), punkty.max(axis=0)
    if zewnetrzna:
        gora = obrys.punkty[:, 1].max()
        nastepne = np.roll(punkty, -1, axis=0)
        ma_styk = "styk" in obrys.klasy
        przy_styku = np.minimum(punkty[:, 1], nastepne[:, 1]) > gora - 0.6
        return ["styk" if ma_styk and s else "krawedzie" for s in przy_styku]
    najlepsza, klasa = 0.0, "krawedzie"
    for w in wyciecia:
        (a0, b0), (a1, b1) = w.punkty.min(axis=0) - 0.6, w.punkty.max(axis=0) + 0.6
        wspolne = max(min(x1, a1) - max(x0, a0), 0) * max(min(y1, b1) - max(y0, b0), 0)
        miara = wspolne / max(min((x1 - x0) * (y1 - y0), (a1 - a0) * (b1 - b0)), 1e-9)
        if miara > najlepsza + 1e-9:
            najlepsza, klasa = miara, w.klasy[0]
    return [klasa if najlepsza > 0.3 else "krawedzie"] * len(punkty)
