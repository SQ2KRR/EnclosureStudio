"""Rozmiar i położenie napisu na pokrywie bez rysowania liter.

Szerokości znaków pochodzą z tabeli tych samych czcionek, których używa
generator brył, więc plansza i kontrola działają bez FreeCAD.
"""

import functools
import json

from .. import sciezka
from .ksztalty import DODAJ, OTWOR
from enclosure_studio.jezyk import T

CZCIONKI = {"plex": (T("Techniczna"), "IBMPlexSans-SemiBold.ttf"), "szablonowa": (T("Szablonowa, wojskowa"), "SairaStencilOne-Regular.ttf")}
OD_KRAWEDZI = 2.5       # odstęp napisu od krawędzi pokrywy i jej fazy
SWOBODNIE = 2.0         # poniżej tego odstępu szukamy miejsca także poza osią pokrywy


@functools.lru_cache(maxsize=1)
def _tabela():
    with open(sciezka("zasoby", "czcionki", "szerokosci.json"), encoding="utf-8") as f:
        return json.load(f)


def obrys(tekst, wysokosc, czcionka="plex"):
    """(szerokość, dół, góra) w milimetrach względem linii pisma; wersalik ma dokładnie `wysokosc`."""
    znane = _tabela()[czcionka]
    znaki = [znane.get(z, znane["M"]) for z in tekst]
    return (wysokosc * sum(z[0] for z in znaki), wysokosc * min(z[1] for z in znaki), wysokosc * max(z[2] for z in znaki))


def przeszkody(plan, pomin=(), bez_diod=False):
    """Prostokąty zajęte na licu pokrywy: okna, ramki, śruby, elementy sterujące i światła diod; `pomin` to pary (element, nazwa złącza)."""
    lico = plan.wnetrze.h + plan.p["pokrywa"]
    bryly = [k.bryla() for k in plan.ksztalty if k.czesc == "pokrywa" and (k.dzialanie == OTWOR or k.opis == "ramka okna")
             and (k.wlasciciel, k.opis.split(": ")[-1]) not in pomin]
    bryly += [k.bryla() for k in plan.ksztalty if k.opis == "ramka szybki" and k.dzialanie == DODAJ]
    # Prześwit nie przebija lica, więc nie widać go wśród otworów.
    swiatla = [] if bez_diod else [g.obrys for g in plan.diody]
    return [(b.dol[0], b.dol[1], b.gora[0], b.gora[1]) for b in bryly if b.gora[2] > lico - 0.1] + swiatla


def najlepszy_srodek(plan):
    """Środek największego wolnego pasa pokrywy; najpierw na jej osi, a gdy tam ciasno, także z boku."""
    (cx, cy), p = plan.wnetrze.srodek, plan.p
    szer, _, _ = obrys(p["napis"], p["napis_wys"], p["napis_czcionka"])
    w, brzeg = plan.wnetrze, plan.pas - plan.krawedz_pokrywy - OD_KRAWEDZI
    pole = w.x0 - brzeg, w.y0 - brzeg, w.x1 + brzeg, w.y1 + brzeg
    zajete, zapas_x = przeszkody(plan), (pole[2] - pole[0] - szer) / 2
    najlepszy = max(_na_osi(cx, szer, p["napis_wys"], pole, zajete), default=(-1e9, cx, cy))
    if najlepszy[0] >= SWOBODNIE or zapas_x <= 0:
        return najlepszy[1:]
    boki = [cx + zapas_x * k / 6 for k in range(-6, 7)]
    return max([najlepszy] + [q for x in boki for q in _na_osi(x, szer, p["napis_wys"], pole, zajete)], key=lambda q: q[0])[1:]


def _na_osi(x, szer, wys, pole, zajete):
    """[(odstęp nad i pod wierszem, x, y)] dla wolnych pasów na osi `x`."""
    kolejne = sorted((y0, y1) for x0, y0, x1, y1 in zajete if x0 < x + szer / 2 + 1 and x1 > x - szer / 2 - 1)
    dol = pole[1]
    for y0, y1 in kolejne + [(pole[3], pole[3])]:
        if y0 > dol:
            yield (y0 - dol - wys) / 2, x, (y0 + dol) / 2
        dol = max(dol, y1)
