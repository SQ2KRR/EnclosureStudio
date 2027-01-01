"""Tłoczenia na ściankach radiostacji: krzyż, ramka albo pasy, jak na blasze kanistra.

To wypukłe listwy o skosach 45°. Profil drukuje się na stojąco, więc żadna nie
potrzebuje podpór, a duża płaska ścianka robi się wyraźnie sztywniejsza.
"""

import math

from . import pancerz, pietra
from .ksztalty import DODAJ, TLOCZENIE, pudlo
from .przestrzen import Uklad
from enclosure_studio.jezyk import T

RODZAJE = {"brak": T("Bez tłoczeń"), "plus": T("Krzyże proste"), "krzyz": T("Krzyż ukośny"), "krzyz_ramka": T("Krzyż ukośny w ramce"), "ramka": T("Ramka"), "pasy": T("Podłużne pasy")}
GDZIE = {"boki": T("Boki"), "gora": T("Góra"), "gora_boki": T("Boki i góra")}
SCIANKI = {"boki": ("lewo", "prawo"), "gora": ("gora",), "gora_boki": ("gora", "lewo", "prawo")}
PRZY_BRZEGU = 3.0            # gładki pas między listwą a kołnierzem panelu i zaokrągleniem profilu
NAJMNIEJ = 24.0              # na mniejszym polu tłoczenie wygląda jak przypadkowa grudka


def zbuduj(plan, wym, koniec):
    """`koniec(nr)` mówi, jaki pas przy panelu zajmują kołnierz uszczelki i uszy śrub."""
    p = plan.p
    if p["radio_tloczenia"] == "brak":
        return
    if p["naroza"] == "pancerne" or p["radiator"] != "brak":
        plan.uwagi.append(("informacja", "", T("tłoczenia potrzebują gładkich ścianek; przy słupach terenowych i żebrach radiatora zostały wyłączone")))
        return
    od, do = koniec("przod") + PRZY_BRZEGU, wym.dl - koniec("tyl") - PRZY_BRZEGU
    brzeg = pietra.naroze(p) - wym.scianka + PRZY_BRZEGU
    for nr in SCIANKI[p["radio_tloczenia_gdzie"]]:
        w_poprzek = wym.w if nr == "gora" else wym.h
        a, b = (do - od) / 2, w_poprzek / 2 - brzeg
        if min(a, b) * 2 < NAJMNIEJ:
            continue
        u = _uklad(wym, nr, (od + do) / 2, w_poprzek / 2)
        plan.ksztalty += [_listwa(p, u, *odcinek) for odcinek in odcinki(p["radio_tloczenia"], a, b, p["radio_tloczenia_szer"])]


def odcinki(rodzaj, a, b, szer):
    """[(x0, y0, x1, y1)] osi listew na polu o połowach boków `a` i `b`; końce mają zapas na zaokrąglenie."""
    x, y = a - szer / 2, b - szer / 2
    ramka = [(-x, -y, x, -y), (-x, y, x, y), (-x, -y, -x, y), (x, -y, x, y)]
    krzyz = [(-x, -y, x, y), (-x, y, x, -y)]
    if rodzaj == "plus":
        return _krzyze_proste(x, y)
    if rodzaj == "pasy":
        ile = max(int((2 * y) / (3 * szer)), 1)
        return [(-x, -y + 2 * y * k / ile, x, -y + 2 * y * k / ile) for k in range(ile + 1)]
    return {"ramka": ramka, "krzyz": krzyz}.get(rodzaj, ramka + krzyz)


def _krzyze_proste(x, y):
    """Po jednym krzyżu na każdy mniej więcej kwadratowy kawałek ścianki, z ramionami bliskimi jego brzegów."""
    wzdluz_x, ile = x >= y, min(max(round(max(x, y) / min(x, y)), 1), 3)
    pole = max(x, y) / ile
    ramie_a, ramie_b, wynik = 0.86 * pole, 0.86 * min(x, y), []
    for k in range(ile):
        c = -max(x, y) + pole * (2 * k + 1)
        poziomo, pionowo = (c - ramie_a, 0.0, c + ramie_a, 0.0), (c, -ramie_b, c, ramie_b)
        wynik += [poziomo, pionowo] if wzdluz_x else [(b, a, d, c_) for a, b, c_, d in (poziomo, pionowo)]
    return wynik


def _uklad(wym, nr, y, w_poprzek):
    """Układ na licu ścianki: x wzdłuż radiostacji, z na zewnątrz, zero pośrodku pola."""
    s = wym.scianka
    if nr == "gora":
        return Uklad(((0, -1, 0), (1, 0, 0), (0, 0, 1)), (w_poprzek, y, wym.h + s))
    znak = -1 if nr == "lewo" else 1
    return Uklad(((0, 0, znak), (znak, 0, 0), (0, 1, 0)), (-s if nr == "lewo" else wym.w + s, y, w_poprzek))


def _listwa(p, u, x0, y0, x1, y1):
    """Listwa o zaokrąglonych końcach; u podstawy jest szersza o tyle, ile ma wysokości, stąd skos 45°."""
    wys, szer, dl = p["radio_tloczenia_wys"], p["radio_tloczenia_szer"], math.hypot(x1 - x0, y1 - y0)
    c, s = (x1 - x0) / dl, (y1 - y0) / dl
    swoj = u.zloz(Uklad(((c, -s, 0), (s, c, 0), (0, 0, 1)), ((x0 + x1) / 2, (y0 + y1) / 2, 0.0)))
    pol, dalej = szer / 2 - wys / 2, dl / 2 + szer / 2 - wys / 2
    return pudlo("korpus", DODAJ, -dalej, -pol, dalej, pol, wys, -pancerz.ZATOPIENIE, swoj, TLOCZENIE, r=pol * 0.98, rozszerzenie=wys + pancerz.ZATOPIENIE)


def omija(ksztalty, osie):
    """Funkcja mówiąca, czy szczelina wentylacyjna nie tnie listwy; prostokąt otaczający ukośną listwę zająłby całą ściankę."""
    listwy = []
    for k in (k for k in ksztalty if k.opis == TLOCZENIE):
        x0, y0, x1, y1, _ = k.dane
        a, b = (k.uklad.punkt((x, 0.0, 0.0)) for x in (x0, x1))
        listwy.append(([a[i] for i in osie], [b[i] for i in osie], (y1 - y0) / 2 + k.rozszerzenie + 1.0))
    return lambda x0, y0, x1, y1: all(_odleglosc((x0 + (x1 - x0) * t / 6, y0 + (y1 - y0) * t / 6), a, b) > pol + min(x1 - x0, y1 - y0) / 2 for a, b, pol in listwy for t in range(7))


def _odleglosc(q, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(max(((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0.0), 1.0)
    return math.hypot(q[0] - a[0] - t * dx, q[1] - a[1] - t * dy)
