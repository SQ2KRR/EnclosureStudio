"""Żebrowanie jak w radiatorze: gęste, cienkie żebra na ściankach i na pokrywie.

To wygląd i większa sztywność, a nie chłodzenie: tworzywo przewodzi ciepło setki
razy gorzej od aluminium. Żebra ścianek stoją na stole drukarki i biegną do góry,
więc drukują się bez podpór.
"""

import math

from . import klapka, pancerz, pismo, wyprowadzenia
from .ksztalty import slup
from .przestrzen import BOCZNE
from enclosure_studio.jezyk import T

BRAK = "brak"
MIEJSCA = {BRAK: T("Brak"), "sciany": T("Ścianki"), "pokrywa": T("Pokrywa"), "sciany_i_pokrywa": T("Obie")}
OPIS = T("żebro radiatora")
FAZA = 0.4                   # stępiona krawędź, żeby czubki żeber nie były ostre
PRZY_OTWORZE = 2.5           # gładki pas wokół okien, śrub i otworów pokrywy
PRZY_WTYCZCE = 4.0           # tyle miejsca obok wtyczki potrzebują palce
NAJKROTSZE = 8.0             # krótszy kawałek żebra wygląda jak pomyłka i łatwo się wyłamuje


def na_scianach(p):
    return p["radiator"] in ("sciany", "sciany_i_pokrywa")


def na_pokrywie(p):
    return p["radiator"] in ("pokrywa", "sciany_i_pokrywa") and p["rodzaj_pokrywy"] != "wsuwana"


def ustap(p, sciany, pokrywa):
    """Zdejmuje żebra ze ścianek albo z pokrywy, na które wchodzi wzór powierzchni."""
    zostaja = na_scianach(p) and not sciany, na_pokrywie(p) and not pokrywa
    p["radiator"] = {(True, True): "sciany_i_pokrywa", (True, False): "sciany", (False, True): "pokrywa"}.get(zostaja, BRAK)


def pozycje(od, do, p):
    """Osie żeber rozłożone równo i symetrycznie między `od` i `do`."""
    podzialka, miejsce = p["radiator_gr"] + p["radiator_przerwa"], do - od - p["radiator_gr"]
    if miejsce < 0:
        return []
    ile = int(miejsce / podzialka + 1e-9)
    poczatek = (od + do - ile * podzialka) / 2
    return [poczatek + k * podzialka for k in range(ile + 1)]


# ------------------------------------------------------------------ ścianki

def scianki(plan, zajete):
    """`zajete` to {ścianka: [(od, do)]} miejsc na słupy śrub, wtyczki i uszy."""
    p, w = plan.p, plan.wnetrze
    gora = w.h - plan.szczelina - (4.0 + plan.pas - p["sciana"] if p["uszczelnienie"] else p["krawedz_styku"] + 0.5)
    polowa = p["radiator_gr"] / 2
    r = max(p["promien"] - p["sciana"], 0.0) + (13.0 if p["narozniki_tpu"] else 0.0)
    for sciana in BOCZNE:
        a0, a1 = (w.y0, w.y1) if sciana[0] == "x" else (w.x0, w.x1)
        for a in pozycje(a0 + r, a1 - r, p):
            if any(od - polowa < a < do + polowa for od, do in zajete[sciana]):
                continue
            zarys = [pancerz.na_scianie(plan, sciana, q, v) for q, v in _przekroj(a, p, p["sciana"])]
            plan.ksztalty += slup("korpus", zarys, -p["dno"], gora, OPIS, faza_dol=max(plan.krawedz_dna if plan.krawedz_dna < polowa else 0.0, FAZA), faza_gora=FAZA)


def _przekroj(a, p, lico):
    b = p["radiator_gr"] / 2
    return (a - b, lico - pancerz.ZATOPIENIE), (a - b, lico + p["radiator_wys"]), (a + b, lico + p["radiator_wys"]), (a + b, lico - pancerz.ZATOPIENIE)


# ------------------------------------------------------------------ pokrywa

def pokrywa(plan, napis):
    """Żebra wzdłuż dłuższego boku, przerwane przy oknach, śrubach, złączach i napisie."""
    p, w = plan.p, plan.wnetrze
    d = plan.pas - plan.krawedz_pokrywy - 0.5
    pole = w.x0 - d, w.y0 - d, w.x1 + d, w.y1 + d
    wzdluz = wzdluz_x(plan)
    a0, a1, b0, b1 = (pole[0], pole[2], pole[1], pole[3]) if wzdluz else (pole[1], pole[3], pole[0], pole[2])
    przeszkody = [q if wzdluz else (q[1], q[0], q[3], q[2]) for q in _zajete_pokrywy(plan, napis)]
    promien, polowa, z = max(p["promien"] - plan.krawedz_pokrywy, 0.0), p["radiator_gr"] / 2, w.h + p["pokrywa"]
    for b in pozycje(b0, b1, p):
        cofniecie = _przy_narozu(promien, min(b - polowa - b0, b1 - b - polowa))
        zajete = [(q[0], q[2]) for q in przeszkody if q[1] < b + polowa and q[3] > b - polowa]
        for od, do in wolne(a0 + cofniecie, a1 - cofniecie, zajete):
            zarys = [(od, b - polowa), (do, b - polowa), (do, b + polowa), (od, b + polowa)]
            plan.ksztalty += slup("pokrywa", zarys if wzdluz else [(y, x) for x, y in zarys], z - pancerz.ZATOPIENIE, z + p["radiator_wys"], OPIS, faza_gora=FAZA)


def wzdluz_x(plan):
    return plan.wnetrze.x1 - plan.wnetrze.x0 >= plan.wnetrze.y1 - plan.wnetrze.y0


def _przy_narozu(r, od_brzegu):
    """O ile skrócić żebro, żeby nie wystawało poza zaokrąglone naroże pokrywy."""
    if od_brzegu >= r:
        return 0.0
    return r - math.sqrt(max(r * r - (r - max(od_brzegu, 0.0)) ** 2, 0.0))


def _zajete_pokrywy(plan, napis):
    prostokaty = [(q, PRZY_OTWORZE) for q in pismo.przeszkody(plan)]
    prostokaty += [((b.dol[0], b.dol[1], b.gora[0], b.gora[1]), PRZY_OTWORZE) for b in [napis] if b]
    for z in plan.zlacza():
        if z.otwarte and z.sciana == "pokrywa" and z.rodzaj != "okno":
            b = wyprowadzenia.obwiednia_wtyczki(z)
            r = max(plan.p["radiator_wys"], PRZY_WTYCZCE) if z.panelowe or z.tryb == "przycisk" or klapka.wystepuje(plan.p, z) else PRZY_OTWORZE
            prostokaty.append(((z.punkt[0], z.punkt[1], z.punkt[0], z.punkt[1]), r + 4.0))
            prostokaty += [((b.dol[0], b.dol[1], b.gora[0], b.gora[1]), PRZY_WTYCZCE)] if b else []
    return [(x0 - m, y0 - m, x1 + m, y1 + m) for (x0, y0, x1, y1), m in prostokaty]


def wolne(od, do, zajete):
    """Odcinki między przeszkodami, na których mieści się rozsądnie długie żebro."""
    wynik = []
    for a, b in sorted(zajete) + [(do, do)]:
        if min(a, do) - od >= NAJKROTSZE:
            wynik.append((od, min(a, do)))
        od = max(od, b)
    return wynik
