"""Automatyczne prowadzenie przewodów wewnątrz obudowy.

Szukamy najkrótszej drogi A* na rzadkiej siatce 3D z ominięciem płytek,
słupków i ścianek, a potem usuwamy zbędne załamania. Mało punktów to
długie odcinki, w których mieszczą się łuki o wymaganym promieniu.
"""

import heapq
import math
from itertools import product

from . import przewody
from .ksztalty import DODAJ

KROK = 2.5
LUZ = 0.4                # wolne miejsce wokół przewodu
PRZY_KONCU = 5.0         # tak blisko przyłącza przewód może mijać własne piny
KARA_POD_POKRYWA = 0.6   # przewód na wierzchu łatwo przyciąć, więc chętniej idzie niżej
SASIEDZI = [d for d in product((-1, 0, 1), repeat=3) if any(d)]


def popraw(plan, tylko_automatyczne=True):
    """Wyznacza od nowa trasy w projekcie planu; zwraca nazwy przewodów, których nie dało się poprowadzić."""
    nieudane, przeszkody = [], None
    for p in plan.projekt["przewody"]:
        if tylko_automatyczne and not p.get("auto"):
            continue
        przeszkody = przeszkody if przeszkody is not None else _przeszkody(plan)
        punkty = wyznacz(plan, p, przeszkody)
        if punkty is None:
            nieudane.append(p["nazwa"])
        else:
            p["punkty"] = [[round(v, 1) for v in q] for q in punkty]
    return nieudane


def dlugosc(plan):
    """Suma długości wszystkich przewodów razem z zapasami."""
    trasy = [(p, przewody.trasa(p, plan.umieszczone)) for p in plan.projekt["przewody"]]
    return sum(przewody.ocen(p, t)[0] for p, t in trasy if t)


def _przeszkody(plan):
    """Pudła (dolny róg, górny róg) wszystkiego, przez co przewód nie przejdzie."""
    wynik = [(b.dol, b.gora) for u in plan.umieszczone.values() for b in u.sztywne()]
    for k in plan.ksztalty:
        if k.dzialanie == DODAJ and k.czesc.split("_")[0] in ("korpus", "pokrywa", "polka", "ramka", "listwa"):
            b = k.bryla()
            wynik.append((b.dol, b.gora))
    return wynik


def wyznacz(plan, przewod, przeszkody=None):
    """Punkty pośrednie trasy albo None, gdy końce są zamurowane."""
    konce = przewody.trasa({**przewod, "punkty": []}, plan.umieszczone)
    if konce is None:
        return None
    przeszkody = _przeszkody(plan) if przeszkody is None else przeszkody
    mapa = _Mapa(plan.wnetrze, przeszkody, przewod["srednica"] / 2 + LUZ, konce)
    komorki = mapa.droga()
    if komorki is None:
        return None
    return _wygladz(mapa, [konce[0], *(mapa.punkt(k) for k in komorki), konce[1]], przewod)[1:-1]


class _Mapa:
    def __init__(self, wnetrze, przeszkody, zapas, konce):
        w, self.konce = wnetrze, konce
        self.od = (w.x0 + zapas, w.y0 + zapas, zapas)
        self.do = (w.x1 - zapas, w.y1 - zapas, w.h - zapas)
        self.ile = tuple(max(int((b - a) / KROK), 0) + 1 for a, b in zip(self.od, self.do))
        self.pudla = [(tuple(v - zapas for v in a), tuple(v + zapas for v in b)) for a, b in przeszkody]
        self.zajete = set()
        for a, b in self.pudla:
            zakresy = [range(max(math.ceil((a[i] - self.od[i]) / KROK), 0), min(math.floor((b[i] - self.od[i]) / KROK), self.ile[i] - 1) + 1) for i in range(3)]
            self.zajete.update(product(*zakresy))

    def punkt(self, k):
        return tuple(self.od[i] + k[i] * KROK for i in range(3))

    def _przy_koncu(self, q):
        return any(math.dist(q, k) < PRZY_KONCU for k in self.konce)

    def wolny(self, q):
        """Punkt poza przeszkodami; tuż przy przyłączu wolno mijać własne piny i płytkę."""
        if self._przy_koncu(q):
            return True
        return not any(a[0] < q[0] < b[0] and a[1] < q[1] < b[1] and a[2] < q[2] < b[2] for a, b in self.pudla)

    def odcinek_wolny(self, a, b):
        n = max(int(math.dist(a, b) / 1.0), 1)
        return all(self.wolny(tuple(a[i] + (b[i] - a[i]) * t / n for i in range(3))) for t in range(n + 1))

    def _wezel(self, q):
        """Najbliższa wolna komórka przy końcu przewodu."""
        s = tuple(min(max(round((q[i] - self.od[i]) / KROK), 0), self.ile[i] - 1) for i in range(3))
        kandydaci = [tuple(s[i] + d[i] for i in range(3)) for d in product((0, 1, -1, 2, -2), repeat=3)]
        kandydaci = [k for k in kandydaci if all(0 <= k[i] < self.ile[i] for i in range(3)) and k not in self.zajete]
        return min(kandydaci, key=lambda k: math.dist(self.punkt(k), q), default=None)

    def droga(self):
        start, cel = (self._wezel(k) for k in self.konce)
        if start is None or cel is None:
            return None
        kolejka, koszt, skad = [(0.0, start)], {start: 0.0}, {start: None}
        while kolejka:
            _, k = heapq.heappop(kolejka)
            if k == cel:
                return self._odtworz(skad, k)
            for d in SASIEDZI:
                n = (k[0] + d[0], k[1] + d[1], k[2] + d[2])
                if n in self.zajete or not all(0 <= n[i] < self.ile[i] for i in range(3)):
                    continue
                nowy = koszt[k] + math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) + (KARA_POD_POKRYWA if n[2] == self.ile[2] - 1 else 0.0)
                if nowy < koszt.get(n, math.inf) - 1e-9:
                    koszt[n], skad[n] = nowy, k
                    heapq.heappush(kolejka, (nowy + math.dist(n, cel), n))
        return None

    @staticmethod
    def _odtworz(skad, k):
        wynik = []
        while k is not None:
            wynik.append(k)
            k = skad[k]
        return wynik[::-1]


def _wygladz(mapa, punkty, przewod):
    """Zostawia tylko potrzebne załamania, a z nich usuwa te, przy których nie mieści się łuk."""
    wynik, i = [punkty[0]], 0
    while i < len(punkty) - 1:
        j = next((n for n in range(len(punkty) - 1, i + 1, -1) if mapa.odcinek_wolny(punkty[i], punkty[n])), i + 1)
        wynik.append(punkty[j])
        i = j
    while len(wynik) > 2 and przewody.ocen(przewod, wynik)[1]:
        zbedne = next((n for n in range(1, len(wynik) - 1) if mapa.odcinek_wolny(wynik[n - 1], wynik[n + 1])), None)
        if zbedne is None:
            break
        del wynik[zbedne]
    return wynik
