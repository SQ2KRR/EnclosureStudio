"""Wielkość obudowy: sama idzie za zawartością, a wymiar wpisany przez użytkownika jest trzymany.

Parametry wielkości (`min_dx`, `radio_szer`…) mówią, od ilu milimetrów obudowa zaczyna; gdy zawartość potrzebuje
więcej, obudowa i tak rośnie. `projekt["trzymane"]` pamięta liczbę wpisaną przez człowieka, czyli prawdziwy wymiar
z zewnątrz, razem z brzegiem paneli i uszami. Parametr dobiera się do niej, bo sam tych brzegów nie liczy.
"""

import copy
import json

from . import pietra, uklad_radia
from .konstrukcja import zbuduj
from enclosure_studio.jezyk import T

DOKLADNOSC, PRZYBLIZENIA = 0.05, 3
NAJWEZEJ = 0.85              # część zgrabnej szerokości, do której wolno ścisnąć zestaw
SZER, GL, WYS = T("Szerokość"), T("Głębokość"), T("Wysokość")
# Kształt → {parametr: opis}; kolejność jak w opisie gabarytów na planszy.
WYMIARY = {
    "prostokatna": {"min_dx": SZER, "min_dy": GL, "min_dz": WYS},
    "szufladowa": {"szafka_szer": SZER, "szafka_gl": GL},
    "rurowa": {"rura_sr": T("Średnica"), "rura_dl": T("Długość")},
    "radiowa": {"radio_szer": SZER, "radio_gl": GL, "radio_wys": WYS},
}
_policzone = {}
WSZYSTKIE = tuple(n for zestaw in WYMIARY.values() for n in zestaw)


def dostepne(projekt):
    return WYMIARY[projekt["parametry"]["ksztalt"]]


def zmierz(plan):
    """{parametr: milimetry z zewnątrz} samej obudowy, bez gałek, nóżek i rączek."""
    if plan.rura:
        return {"rura_sr": 2 * plan.rura.rz, "rura_dl": plan.rura.dlugosc}
    if not plan.szafka:
        return dict(zip(WYMIARY["prostokatna"], plan.gabaryty))
    wym = plan.szafka
    if not wym.radio:
        x0, x1 = wym.obrys_x
        return {"szafka_szer": x1 - x0, "szafka_gl": wym.yz + wym.czola}
    obrysy = [wym.panele[nr].plan.obrys_zewnetrzny for nr in pietra.KONCE]
    return {"radio_szer": max(q[2] - q[0] for q in obrysy), "radio_gl": wym.dl + wym.p["radio_panel_przod"] + wym.p["radio_panel_tyl"], "radio_wys": max(q[3] - q[1] for q in obrysy)}


def trzymany(projekt, nazwa):
    """Liczba, której obudowa ma się trzymać, albo None, gdy wielkość wynika z zawartości."""
    return projekt.get("trzymane", {}).get(nazwa)


def trzymaj(projekt, nazwa, mm):
    """`mm` równe None puszcza wymiar: obudowa od razu robi się najmniejsza, jaka się da."""
    trzymane = projekt.setdefault("trzymane", {})
    trzymane.pop(nazwa, None)
    projekt["parametry"][nazwa] = float(mm or 0.0)
    if mm:
        trzymane[nazwa] = float(mm)


def _przybliz(projekt):
    """Jeden krok do wymiarów trzymanych; fałsz, gdy nic już nie trzeba albo nie da się poprawić."""
    p, trzymane = projekt["parametry"], {n: mm for n, mm in projekt.get("trzymane", {}).items() if n in dostepne(projekt)}
    if not trzymane:
        return False
    jest = zmierz(zbuduj(projekt))
    nowe = {n: round(max(p[n] + mm - jest[n], 0.0), 2) for n, mm in trzymane.items() if abs(mm - jest[n]) > DOKLADNOSC}
    zmiana = any(p[n] != v for n, v in nowe.items())
    p.update(nowe)
    return zmiana


def dopasuj(projekt):
    """Dobiera parametry tak, żeby z zewnątrz wyszło tyle, ile wpisano; za małego wymiaru zawartość i tak nie przepuści."""
    uklada = pietra.radiowa(projekt) and projekt["parametry"]["radio_samouklad"]
    for _ in range(PRZYBLIZENIA):
        if not _przybliz(projekt):
            return
        if uklada:
            uklad_radia.uloz(projekt, plytki=False)      # elementy rozstawione na szerszym panelu nie pozwoliłyby mu się zwęzić


def po_zmianie(przed, projekt, uklada=False):
    """Po każdej zmianie projektu: najpierw wielkość zestawu, potem układ paneli, a na końcu wymiary trzymane."""
    if not uklada:
        if pietra.radiowa(przed) and pietra.radiowa(projekt) and _zawartosc(przed) != _zawartosc(projekt):
            _razem_z_zawartoscia(przed, projekt)
        uklad_radia.po_zmianie(przed, projekt)
    dopasuj(projekt)


# ------------------------------------------------------------------ gotowa radiostacja

def _zawartosc(projekt):
    """Wszystko, od czego zależy potrzebne miejsce, oprócz samego położenia: przesuwanie nie ma zmieniać wielkości zestawu."""
    return projekt["parametry"]["szafka_pietra"], {e["id"]: {k: v for k, v in e.items() if k not in ("x", "y", "z", "nazwa", "blokady")} for e in projekt["elementy"]}


def _razem_z_zawartoscia(przed, projekt):
    """Zestaw ma trochę luzu dla wyglądu. Zostaje on taki sam, a obudowa rośnie i maleje o tyle, ile zajmuje to, co doszło albo ubyło."""
    p, stare = projekt["parametry"], przed["parametry"]
    wolne = [n for n in WYMIARY["radiowa"] if p[n] and p[n] == stare[n] and trzymany(projekt, n) is None]
    if not wolne:
        return
    _wysrodkuj(przed, projekt)
    bylo, jest = _najmniejsza(przed), _najmniejsza(projekt)
    for n in wolne:
        # Zbyt wąski przód program ułożyłby jedno nad drugim i radiostacja urosłaby w wieżę.
        najwezej = NAJWEZEJ * min(stare[n], jest[n]) if n == "radio_szer" else 0.0
        nowy = max(stare[n] + jest[n] - bylo[n], najwezej)
        p[n] = round(min(nowy, stare[n]) if _tylko_ubylo(przed, projekt) else nowy, 1)


def _tylko_ubylo(przed, projekt):
    """Po samym usunięciu elementów żaden wymiar nie ma prawa urosnąć, nawet gdy inny układ byłby zgrabniejszy."""
    dawne, nowe = _zawartosc(przed)[1], _zawartosc(projekt)[1]
    return all(dawne.get(i) == e for i, e in nowe.items())


def _najmniejsza(projekt):
    """{parametr: mm} radiostacji, w której nic nie ma luzu."""
    proba = copy.deepcopy({k: projekt[k] for k in projekt if k != "trzymane"})
    proba["parametry"].update({n: 0.0 for n in WYMIARY["radiowa"]})
    klucz = json.dumps([proba["parametry"], proba["elementy"], proba["pietra"]], sort_keys=True)
    if klucz not in _policzone:
        _policzone.clear()      # pytamy zawsze o stan przed zmianą i po niej, a stan po zmianie jest następnym „przed”
        _policzone[klucz] = _zmierz_bez_luzu(proba)
    return _policzone[klucz]


def _zmierz_bez_luzu(proba):
    if proba["parametry"]["radio_samouklad"]:
        proba["parametry"]["radio_szer"] = uklad_radia.zgrabna_szerokosc(proba)
        uklad_radia.uloz(proba)
    return zmierz(zbuduj(proba))


def _wysrodkuj(przed, projekt):
    """Zero panelu leży na jego środku, więc po usunięciu elementu z brzegu reszta wraca na środek; inaczej po drugiej stronie zostałoby puste miejsce."""
    if projekt["parametry"]["radio_samouklad"]:
        return
    for nr in pietra.KONCE:
        ubylo = {e["id"] for e in pietra.elementy(przed, nr)} - {e["id"] for e in pietra.elementy(projekt, nr)}
        if ubylo:
            uklad_radia.wysrodkuj_panel(projekt, nr)
