"""Zasilanie z ogniwa: wybrane napięcie przetwornicy i ochrona ogniwa.

Dodatek nie liczy obwodów. Pilnuje dwóch pomyłek, które niszczą sprzęt:
przetwornicy ustawionej na inne napięcie niż wejście płytki oraz ogniwa,
którego przy zwarciu nic nie odłączy.
"""

from . import biblioteka

ROZNICA = 0.25      # zasilanie 5 V z tolerancją 5% nie jest jeszcze pomyłką


def liczba(v):
    return f"{v:g}".replace(".", ",")


def napiecie(e, definicja):
    """Napięcie wybrane dla przetwornicy; None, gdy podzespół go nie wytwarza."""
    n = definicja.get("napiecie")
    if not n:
        return None
    v = float(e.get("napiecie", n["domyslne"]))
    if "zakres" in n:
        od, do = n["zakres"]
        return min(max(v, od), do)
    # Po zamianie na inny moduł w projekcie może zostać napięcie, którego ten nie ma.
    return v if v in [u for u, _ in n["nastawy"]] else float(n["domyslne"])


def jak_ustawic(e, definicja):
    n = definicja["napiecie"]
    return n["jak"] if "zakres" in n else dict(n["nastawy"])[napiecie(e, definicja)]


def bez_ochrony(e, definicja):
    """Czy wybrano ogniwo bez zabezpieczenia i nikt nie potwierdził osobnej płytki ochronnej."""
    return biblioteka.wariant(definicja, e).get("ochrona") is False and not e.get("osobna_ochrona")


def ustawienia(plan):
    """[(element, tytuł, opis)]: co ustawić i zmierzyć, zanim płytki się połączą."""
    wynik = []
    for u in plan.umieszczone.values():
        v = napiecie(u.e, u.postac.definicja)
        if v is None:
            continue
        nastawy = u.postac.definicja["napiecie"].get("nastawy", [])
        czynnosc = "Sprawdź" if len(nastawy) == 1 else "Ustaw"
        wynik.append((u.id, f"{czynnosc} {liczba(v)} V: {u.e['nazwa']}",
                      jak_ustawic(u.e, u.postac.definicja) + " Zasil samo wejście i zmierz wyjście miernikiem, zanim podłączysz resztę."))
    return wynik


def uwagi(plan):
    """[(poziom, element, treść)] do kontroli projektu."""
    return _o_ogniwach(plan) + _o_napieciach(plan)


def _o_ogniwach(plan):
    wynik = []
    for u in plan.umieszczone.values():
        wariant = biblioteka.wariant(u.postac.definicja, u.e)
        opis = wariant.get("uwaga")
        if opis and _z_zalozenia(u, wariant):
            wynik.append(("informacja", u.id, f"{u.e['nazwa']}: {opis[:1].lower()}{opis[1:]}"))
        if bez_ochrony(u.e, u.postac.definicja):
            wynik.append(("ostrzezenie", u.id, f"{u.e['nazwa']}: ogniwo bez zabezpieczenia wymaga osobnej płytki ochronnej 1S (np. z układem DW01), "
                                               "która odłączy je przy zwarciu i nadmiernym rozładowaniu. Jeśli ją masz, zaznacz to w panelu koszyka"))
    return wynik


def _z_zalozenia(u, wariant):
    return any(biblioteka.zrodlo_wymiaru(u.postac.definicja, u.e["wymiary"], k) == "zalozenie" for k in wariant.get("wymiary", {}))


def _o_napieciach(plan):
    wynik = []
    for p in plan.projekt["przewody"]:
        for z, do in ((p["od"], p["do"]), (p["do"], p["od"])):
            zrodlo, wejscie = plan.umieszczone[z[0]], plan.umieszczone[do[0]]
            oczekiwane = _przylacze(wejscie, do[1]).get("napiecie")
            if not oczekiwane or not _przylacze(zrodlo, z[1]).get("wyjscie"):
                continue
            v = napiecie(zrodlo.e, zrodlo.postac.definicja)
            if v is not None and abs(v - oczekiwane) > ROZNICA:
                wynik.append(("ostrzezenie", zrodlo.id, f"{zrodlo.e['nazwa']} da {liczba(v)} V, a wejście „{_przylacze(wejscie, do[1])['nazwa']}” "
                                                        f"w {wejscie.e['nazwa']} jest opisane jako {liczba(oczekiwane)} V. Zmień napięcie albo sprawdź, czy płytka je wytrzyma"))
    return wynik


def _przylacze(u, ident):
    return next((q for q in u.postac.definicja.get("przylacza", []) if q["id"] == ident), {})
