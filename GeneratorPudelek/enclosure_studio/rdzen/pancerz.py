"""Wzmocnienia zewnętrzne w stylu terenowym: fazowane słupy śrub, cokół, pełne żebra i ramka ekranu.

Wszystko stoi na stole drukarki albo na skosie 45°, więc korpus drukuje się
bez podpór. Kształty są wypukłymi wielokątami o płaskich ścianach: fazy robimy
z nich wprost, bez zawodnego zaokrąglania krawędzi gotowej bryły.
"""

from . import krawedzie, styk, wkrety
from .ksztalty import DODAJ, OTWOR, pudlo, slup, walec
from .przestrzen import BOCZNE, SWIAT
from enclosure_studio.jezyk import T

PRZY_LBIE = 1.2              # materiał wokół zagłębienia łba
LUZ_ZA_KOLNIERZEM = 0.2      # otwór śruby tuż za kołnierzem uszczelki
SCIECIE_NAROZA = 5.0
POCHYLENIE_SLUPA = 0.5       # o tyle słup rozszerza się przy ściance na każdy milimetr wysięgu
POCHYLENIE_ZEBRA = 0.35
ZATOPIENIE = 0.4             # zakład dodatku ze ścianką, żeby bryły miały wspólną objętość
PRZY_ZLACZU = 5.0            # tyle miejsca obok wtyczki zostawia żebro
NAJWEZSZE_POLE = 7.0         # węższe pole między żebrami nie zmieści już faktury


def promien_ucha(wkret):
    return wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA + PRZY_LBIE


def odsuniecie_sruby(wkret):
    """Odległość osi śruby pośredniej od lica kołnierza."""
    return wkret["przelot"] / 2 + LUZ_ZA_KOLNIERZEM


def wysieg(wkret):
    """O ile słupy śrub wystają przed kołnierz pokrywy, jednakowo w narożach i na bokach."""
    return odsuniecie_sruby(wkret) + promien_ucha(wkret)


def lico_boku(p, wkret):
    """Odległość najdalszego miejsca boku od wewnętrznego lica ścianki: z tym licem zlicowana jest komora akumulatora."""
    if p["naroza"] == "pancerne" and p["rodzaj_pokrywy"] == "wkrety" and p["polozenie_srub"] == "na_zewnatrz" and wkret:
        return styk.pas(p) + wysieg(wkret)
    return p["sciana"] + styk.wysieg_scianki(p)


# ------------------------------------------------------------------ słupy śrub pokrywy

def naroze(plan, sx, sy, wkret):
    """Zarys słupa narożnego i środek jego śruby; `sx`, `sy` to strona obudowy (−1 albo 1)."""
    w, s, pas, r = plan.wnetrze, plan.p["sciana"], plan.pas, promien_ucha(wkret)
    kraj = pas + wysieg(wkret)
    bok = pas - r - POCHYLENIE_SLUPA * (kraj - s)
    zarys = [(bok, s), (pas - r, kraj), (kraj - SCIECIE_NAROZA, kraj), (kraj, kraj - SCIECIE_NAROZA), (kraj, pas - r), (s, bok), (bok, bok)]
    x0, y0 = (w.x1 if sx > 0 else w.x0), (w.y1 if sy > 0 else w.y0)
    return [(x0 + sx * u, y0 + sy * v) for u, v in zarys], (x0 + sx * pas, y0 + sy * pas)


def zasieg_naroza(p, pas, wkret):
    """Jak daleko od naroża wnętrza sięga słup, mierząc wzdłuż ścianki."""
    return promien_ucha(wkret) + POCHYLENIE_SLUPA * (pas + wysieg(wkret) - p["sciana"]) - pas


def posredni(plan, sciana, a, wkret):
    """Zarys słupa na boku obudowy ze śrubą w położeniu `a` wzdłuż ścianki."""
    s, r, kraj = plan.p["sciana"], promien_ucha(wkret), plan.pas + wysieg(wkret)
    polowa = polowa_slupa(plan, wkret)
    return [na_scianie(plan, sciana, q, v) for q, v in ((a - polowa, s - ZATOPIENIE), (a - r, kraj), (a + r, kraj), (a + polowa, s - ZATOPIENIE))]


def polowa_slupa(plan, wkret):
    return promien_ucha(wkret) + POCHYLENIE_SLUPA * (plan.pas + wysieg(wkret) - plan.p["sciana"])


def na_scianie(plan, sciana, a, v):
    """Punkt w rzucie z góry: `a` wzdłuż ścianki, `v` od jej wewnętrznego lica na zewnątrz."""
    w = plan.wnetrze
    return {"x-": (w.x0 - v, a), "x+": (w.x1 + v, a), "y-": (a, w.y0 - v), "y+": (a, w.y1 + v)}[sciana]


def sruby(plan, wkret, posrednie):
    """Śruby pokrywy: cztery w narożach i pośrednie z `posrednie(ścianka, od, do)`."""
    naroza = {(sx, sy): naroze(plan, sx, sy, wkret)[1] for sx in (-1, 1) for sy in (-1, 1)}
    wynik, linia = list(naroza.values()), plan.pas + odsuniecie_sruby(wkret)
    for sciana in BOCZNE:
        os, strona = (1 if sciana[0] == "x" else 0), (1 if sciana[1] == "+" else -1)
        od, do = (naroza[(strona, k) if os else (k, strona)][os] for k in (-1, 1))
        wynik += [na_scianie(plan, sciana, a, linia) for a in posrednie(sciana, od, do)]
    return wynik


def slupy(plan, wkret):
    """Słupy od stołu do styku oraz ich zwieńczenia w pokrywie."""
    p, w = plan.p, plan.wnetrze
    brzeg, szczyt = w.h - plan.szczelina, w.h + p["pokrywa"]
    for zarys in _zarysy(plan, wkret):
        plan.ksztalty += slup("korpus", zarys, -p["dno"], brzeg, T("ucho śruby"), faza_dol=plan.krawedz_dna)
        plan.ksztalty += slup("pokrywa", zarys, w.h, szczyt, T("ucho śruby"), faza_gora=plan.krawedz_pokrywy)


def _zarysy(plan, wkret):
    for sx in (-1, 1):
        for sy in (-1, 1):
            yield naroze(plan, sx, sy, wkret)[0]
    for x, y in plan.sruby[4:]:
        sciana, a = strona_sruby(plan, x, y)
        yield posredni(plan, sciana, a, wkret)


def strona_sruby(plan, x, y):
    w = plan.wnetrze
    if x < w.x0 or x > w.x1:
        return ("x-" if x < w.x0 else "x+"), y
    return ("y-" if y < w.y0 else "y+"), x


# ------------------------------------------------------------------ żebra

def zebra(plan, zlacza, wkret):
    """Żebra dzielą każdy wolny odcinek ścianki na równe pola i stają po obu stronach złączy.

    `zlacza` to {ścianka: [(od, do)]} miejsc zajętych przez wtyczki i kołnierze dławików.
    """
    p = plan.p
    dol = -p["dno"] + (p["cokol_wys"] - 0.5 if p["cokol"] else 0.0)
    gora = plan.wnetrze.h - plan.szczelina - (3.0 if p["uszczelnienie"] else 1.5 + p["krawedz_styku"])
    for sciana in BOCZNE:
        for a in _miejsca_zeber(plan, sciana, zlacza.get(sciana, []), wkret):
            plan.ksztalty += slup("korpus", _zarys_zebra(plan, sciana, a), dol, gora, T("żebro"), faza_dol=0.0 if p["cokol"] else plan.krawedz_dna)


def _zarys_zebra(plan, sciana, a):
    p, b = plan.p, plan.p["zebro_szer"] / 2
    g, s = wysokosc_zebra(plan), p["sciana"]
    return [na_scianie(plan, sciana, q, v) for q, v in ((a - b - POCHYLENIE_ZEBRA * g, s - ZATOPIENIE), (a - b, s + g), (a + b, s + g), (a + b + POCHYLENIE_ZEBRA * g, s - ZATOPIENIE))]


def wysokosc_zebra(plan):
    return styk.wysokosc_zebra(plan.p)


def _miejsca_zeber(plan, sciana, zlacza, wkret):
    p, w, pol = plan.p, plan.wnetrze, plan.p["zebro_szer"] / 2 + POCHYLENIE_ZEBRA * wysokosc_zebra(plan)
    poczatek, koniec = (w.y0, w.y1) if sciana[0] == "x" else (w.x0, w.x1)
    zajete = [(od, do, True) for od, do in zlacza]
    if wkret:
        zasieg = zasieg_naroza(p, plan.pas, wkret)
        zajete += [(poczatek - 50, poczatek + zasieg, False), (koniec - zasieg, koniec + 50, False)]
        polowa = polowa_slupa(plan, wkret)
        zajete += [(a - polowa, a + polowa, False) for x, y in plan.sruby[4:] for s, a in [strona_sruby(plan, x, y)] if s == sciana]
    else:
        r = max(krawedzie.promien_zewnetrzny(p) - p["sciana"], 0.0) + 1.0
        zajete += [(poczatek - 50, poczatek + r, False), (koniec - r, koniec + 50, False)]
    return _podzial(sorted(zajete), pol, p["zebro_rozstaw"])


def _podzial(zajete, pol, rozstaw):
    wynik = []
    for (_, a, przy_a), (b, _, przy_b) in zip(zajete, zajete[1:]):
        if przy_a and b - a > 2 * pol:
            wynik.append(a + pol)
        if przy_b and b - a > 2 * pol and not (przy_a and b - a < 4 * pol + NAJWEZSZE_POLE):
            wynik.append(b - pol)
        od, do = a + (2 * pol if przy_a else 0), b - (2 * pol if przy_b else 0)
        ile = max(round((do - od) / rozstaw), 1)
        while ile > 1 and (do - od) / ile - 2 * pol < NAJWEZSZE_POLE:
            ile -= 1
        wynik += [od + (do - od) * k / ile for k in range(1, ile)]
    return wynik


# ------------------------------------------------------------------ ramka ekranu

def ramka_okna(p, z, otwor, zew, uklad):
    """Wał wokół okna chroni szybkę, gdy obudowa leży ekranem w dół. `otwor` to (połowa szer., połowa wys., promień)."""
    s, w, r = otwor
    b, h = p["ramka_okna_szer"], p["ramka_okna_wys"]
    skos = min(h * 0.8, b * 0.5)
    return [pudlo("pokrywa", DODAJ, -s - b + skos, -w - b + skos, s + b - skos, w + b - skos, zew + h, zew + h - skos, uklad, T("ramka okna"), z.element,
                  max(r + b - skos, 0.5), skos),
            pudlo("pokrywa", DODAJ, -s - b, -w - b, s + b, w + b, zew - ZATOPIENIE, zew + h - skos, uklad, T("ramka okna"), z.element, r + b)]


def ucho_montazowe(plan, os_x, a, lico, znak, dl, szer, gr):
    """Łapa do przykręcenia o ściętych rogach i sfazowanej górze."""
    p = plan.p
    z0, kraj, c = -p["dno"], dl, 2.5
    zarys = [(a - szer, -1.0), (a - szer, kraj - c), (a - szer + c, kraj), (a + szer - c, kraj), (a + szer, kraj - c), (a + szer, -1.0)]
    punkty = [(q, lico + znak * v) if os_x else (lico + znak * v, q) for q, v in zarys]
    srodek = (a, lico + znak * (dl - p["ucho_otwor"] / 2 - 4.0)) if os_x else (lico + znak * (dl - p["ucho_otwor"] / 2 - 4.0), a)
    ksztalty = slup("korpus", punkty, z0, z0 + gr, T("ucho montażowe"), faza_gora=1.0)
    return ksztalty + [walec("korpus", OTWOR, *srodek, p["ucho_otwor"] / 2, z0 - 1, z0 + gr + 1, SWIAT, T("otwór ucha"))]
