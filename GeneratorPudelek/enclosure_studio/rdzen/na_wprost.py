"""Wtyczka przełożona przez dławik: gniazdo płytki ma leżeć na osi dławika.

Obudowa wtyczki jest sztywna i siedzi w dławiku, więc nawet kilka milimetrów
różnicy ustawia ją skosem i wyłamuje gniazdo.
"""

import math

from .przestrzen import BOCZNE, pudlo_swiata
from enclosure_studio.jezyk import T

ZASIEG = 20.0            # dalej gniazdo nie ma już nic wspólnego z tym dławikiem
DOPUSZCZALNA = 1.0
LUZ_WTYCZKI = 0.3


def _wzdluz(z):
    """Numer osi biegnącej wzdłuż ścianki, w którą patrzy złącze."""
    return 1 if z.sciana[0] == "x" else 0


def odchylka(gniazdo, dlawik):
    """(w bok, w górę): o ile gniazdo trzeba przesunąć, żeby trafiło w oś dławika."""
    i = _wzdluz(dlawik)
    return dlawik.punkt[i] - gniazdo.punkt[i], dlawik.punkt[2] - gniazdo.punkt[2]


def zaslepione_usb(z):
    return bool(z.rodzaj.startswith("usb") and z.wtyczka and not z.otwarte and not z.panelowe and z.sciana in BOCZNE)


def dlawik_dla(gniazdo, zlacza):
    """Najbliższy dławik w ściance, w którą patrzy zaślepione gniazdo, albo None."""
    if not zaslepione_usb(gniazdo):
        return None
    dlawiki = [d for d in zlacza if d.rodzaj == "dlawik" and d.otwarte and d.sciana == gniazdo.sciana]
    blisko = [d for d in dlawiki if abs(odchylka(gniazdo, d)[0]) <= ZASIEG]
    return min(blisko, key=lambda d: abs(odchylka(gniazdo, d)[0]), default=None)


def pary(zlacza):
    """[(gniazdo, dławik)]: przez każdy dławik idzie jedna wtyczka, więc liczy się tylko najbliższe gniazdo."""
    najblizsze = {}
    for g in zlacza:
        d = dlawik_dla(g, zlacza)
        if d and (d.element not in najblizsze or abs(odchylka(g, d)[0]) < abs(odchylka(najblizsze[d.element][0], d)[0])):
            najblizsze[d.element] = (g, d)
    return list(najblizsze.values())


def na_osi(gniazdo, dlawik):
    return math.hypot(*odchylka(gniazdo, dlawik)) <= DOPUSZCZALNA


def droga_wtyczki(gniazdo):
    """Miejsce, które przed gniazdem zajmie obudowa wtyczki włożonej przez dławik."""
    szer, wys = (gniazdo.wtyczka[k] / 2 + LUZ_WTYCZKI for k in ("szer", "wys"))
    od, do = gniazdo.wtyk_od_czola, gniazdo.wtyk_od_czola + ZASIEG
    rogi = [[gniazdo.punkt[i] + t * gniazdo.os[i] + a * gniazdo.szerokosc[i] + b * gniazdo.wysokosc[i] for i in range(3)]
            for t in (od, do) for a in (-szer, szer) for b in (-wys, wys)]
    return pudlo_swiata([min(r[i] for r in rogi) for i in range(3)], [max(r[i] for r in rogi) for i in range(3)])


def opis_odchylki(gniazdo, dlawik):
    bok, gora = odchylka(gniazdo, dlawik)
    czesci = [T("{0:.1f} mm {1} osi").format(abs(gora), T('poniżej') if gora > 0 else T('powyżej'))] if abs(gora) > 0.05 else []
    return T(" i ").join(czesci + ([T("{0:.1f} mm w bok od osi").format(abs(bok))] if abs(bok) > 0.05 else []))


def ustaw(projekt, gniazdo, dlawik):
    """Zgrywa osie. W bok jedzie dławik, w górę to, co leży niżej: płytka albo dławik.

    Płytkę zwykle trzymają w miejscu sąsiednie elementy, a dławik ma wolną ściankę.
    Niżej nie ma miejsca, bo kołnierz dławika i szyny płytki stoją przy dnie.
    """
    elementy = {e["id"]: e for e in projekt["elementy"]}
    plytka, dl = elementy[gniazdo.element], elementy[dlawik.element]
    bok, gora = odchylka(gniazdo, dlawik)
    os = "xy"[_wzdluz(dlawik)]
    if not dl["blokady"].get("pozycja"):
        dl[os] = round(dl[os] - bok, 3)
    elif not plytka["blokady"].get("pozycja"):
        plytka[os] = round(plytka[os] + bok, 3)
    nizszy = plytka if gora > 0 else dl
    if not nizszy["blokady"].get("wysokosc"):
        znak = -1 if nizszy["montaz"] == "pokrywa" else 1      # na pokrywie wysokość liczy się w dół
        nizszy["z"] = round(max(nizszy["z"] + znak * abs(gora), 0.0), 3)
