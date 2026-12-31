"""Obliczenia uszczelki: rowek, ścisk, siła docisku i ugięcie pokrywy.

Wyniki siły i ugięcia są szacunkami rzędu wielkości. Mają ostrzec przed
uszczelką zbyt sztywną dla cienkiej pokrywy, nie zastępują próby.
"""

import math
from dataclasses import dataclass, replace
from enclosure_studio.jezyk import T

# Moduł Younga litego materiału w MPa; wartości typowe, do szacunku siły.
MATERIALY = {
    "tpu95a": ("TPU 95A", 26.0),
    "tpu85a": ("TPU 85A", 12.0),
    "silikon": (T("Silikon 40A"), 1.7),
}
MODUL_OBUDOWY = {"PLA": 2800.0, "PETG": 1900.0, "ASA": 1900.0, "ABS": 1900.0}
PRZEKROJE = {
    "prostokatny": T("Prostokątna"), "daszkowy": T("Z daszkiem"), "plaski": T("Płaska (bez rowka)"), "okragly": T("Okrągła"), "owalny": T("Owalna"),
}
PODSTAWA_DASZKA, GRZBIET_DASZKA = 0.5, 0.35     # ułamek wysokości prostej części i ułamek szerokości grzbietu
SILA_WKRETA = {2.0: 90.0, 2.5: 200.0, 3.0: 220.0}   # N, ostrożnie, dla wkręta w tworzywie
DOPUSZCZALNE_UGIECIE = 0.15
PELNY_ROWEK = 95.0       # % przekroju; więcej i materiał nie ma gdzie się rozejść
NAJWEZSZA = 1.2          # trzy ścieżki dyszy 0,4 mm


@dataclass(frozen=True)
class Rowek:
    szerokosc: float
    glebokosc: float          # równa wysokości uszczelki po dociśnięciu, gdy pokrywa siada na brzegach rowka
    wysokosc_po: float
    wypelnienie: float        # % przekroju rowka zajęty przez uszczelkę
    pole: float


def pole_przekroju(rodzaj, szer, wys):
    if rodzaj == "daszkowy":
        return szer * wys * (PODSTAWA_DASZKA + (1 - PODSTAWA_DASZKA) * (1 + GRZBIET_DASZKA) / 2)
    if rodzaj in ("okragly", "owalny"):
        return math.pi / 4 * szer * wys
    return szer * wys


def wysokosc_po_scisku(wys, scisk):
    """h_po = h · (1 − s): odległość powierzchni docisku."""
    return wys * (1 - scisk / 100)


def rowek(rodzaj, szer, wys, scisk, wypelnienie):
    """Dobiera rowek tak, żeby nieściśliwy materiał miał gdzie się rozejść na boki."""
    if rodzaj == "okragly":
        wys = szer
    h_po = wysokosc_po_scisku(wys, scisk)
    pole = pole_przekroju(rodzaj, szer, wys)
    if rodzaj == "plaski":
        return Rowek(szer, 0.0, h_po, 0.0, pole)
    potrzebna = pole / (h_po * wypelnienie / 100)
    szerokosc = max(potrzebna, szer + 0.3)
    return Rowek(szerokosc, h_po, h_po, 100 * pole / (szerokosc * h_po), pole)


@dataclass(frozen=True)
class Przekroj:
    """Uszczelka w stanie swobodnym, taka jaką się drukuje."""

    rodzaj: str
    szer: float
    wys: float
    scisk: float             # % po dociśnięciu


def do_rowka(rodzaj, szer, wys, scisk, r, dodatek=0.0):
    """Przekrój do gotowego rowka `r`: z `dodatkiem` wyższy, ale tyle węższy, żeby rowek się nie przepełnił.

    Dzięki temu do wydrukowanej już pokrywy wystarczy nowa uszczelka.
    """
    if rodzaj == "okragly":
        wys = szer
    if dodatek <= 0:
        return Przekroj(rodzaj, szer, wys, scisk)
    if rodzaj == "okragly":
        rodzaj = "owalny"
    nowa = wys + dodatek
    po = 100 * (1 - r.wysokosc_po / nowa)
    if rodzaj == "plaski":
        return Przekroj(rodzaj, szer, nowa, po)
    miejsce = PELNY_ROWEK / 100 * r.szerokosc * r.glebokosc
    wezsza = szer * min(1.0, miejsce / pole_przekroju(rodzaj, szer, nowa))
    return Przekroj(rodzaj, math.floor(wezsza * 20 + 1e-6) / 20, nowa, po)


def nacisk_liniowy(rodzaj, szer, wys, scisk, material, gestosc):
    """Siła na milimetr obwodu [N/mm], z poprawką na kształt i na wydruk niepełny."""
    modul = MATERIALY[material][1] * (gestosc / 100) ** 2
    ksztalt = szer / (2 * wys)
    # Daszek i przekroje krągłe naciskają najpierw wąskim grzbietem; współczynniki to przybliżenie.
    czynna = szer * {"prostokatny": 1.0, "plaski": 1.0, "daszkowy": 0.7}.get(rodzaj, 0.6)
    return modul * (1 + 2 * ksztalt ** 2) * scisk / 100 * czynna


def ugiecie_pokrywy(nacisk, rozstaw, pokrywa, zakladka, pas, material):
    """Strzałka brzegu pokrywy między śrubami: belka teowa o końcach częściowo utwierdzonych.

    Z brzegiem współpracuje pas płyty tym szerszy, im rzadsze śruby; przyjęto ćwierć rozstawu.
    """
    e, pas = MODUL_OBUDOWY.get(material, 1900.0), pas + rozstaw / 4
    a1, a2 = pas * pokrywa, 1.0 * zakladka
    y1, y2 = pokrywa / 2, -zakladka / 2
    ys = (a1 * y1 + a2 * y2) / (a1 + a2)
    i = pas * pokrywa ** 3 / 12 + a1 * (y1 - ys) ** 2 + zakladka ** 3 / 12 + a2 * (y2 - ys) ** 2
    return 2.0 * nacisk * rozstaw ** 4 / (384 * e * i)


def obwod_zaokraglony(dx, dy, r):
    r = max(0.0, min(r, dx / 2, dy / 2))
    return 2 * (dx + dy) - 8 * r + 2 * math.pi * r


@dataclass(frozen=True)
class Ocena:
    rowek: Rowek
    nacisk: float
    obwod: float
    sila: float
    sila_na_srube: float
    ugiecie: float
    uwagi: tuple
    przekroj: Przekroj


def ocen(p, dx, dy, promien, liczba_srub, rozstaw, srednica_wkreta=3.0, pas=10.0):
    """Pełna ocena uszczelki o osi w kształcie zaokrąglonego prostokąta."""
    r = rowek(p["uszczelka_przekroj"], p["uszczelka_szer"], p["uszczelka_wys"], p["uszczelka_scisk"],
              p["uszczelka_wypelnienie_rowka"])
    q = do_rowka(p["uszczelka_przekroj"], p["uszczelka_szer"], p["uszczelka_wys"], p["uszczelka_scisk"], r, p["uszczelka_dodatek"])
    if p["uszczelka_dodatek"] and r.glebokosc:
        pole = pole_przekroju(q.rodzaj, q.szer, q.wys)
        r = replace(r, pole=pole, wypelnienie=100 * pole / (r.szerokosc * r.glebokosc))
    nacisk = nacisk_liniowy(q.rodzaj, q.szer, q.wys, q.scisk, p["uszczelka_material"], p["uszczelka_gestosc"])
    obwod = obwod_zaokraglony(dx, dy, promien)
    sila = nacisk * obwod
    na_srube = sila / max(liczba_srub, 1)
    ugiecie = ugiecie_pokrywy(nacisk, rozstaw, p["pokrywa"], p["zakladka"] if p["styk_pokrywy"] == "listwa" else 0.0, pas, p["material"]) if rozstaw else 0.0
    uwagi = _uwagi(p, r, q, na_srube, ugiecie, promien, srednica_wkreta, liczba_srub)
    return Ocena(r, nacisk, obwod, sila, na_srube, ugiecie, tuple(uwagi), q)


def _uwagi(p, r, q, na_srube, ugiecie, promien, srednica, liczba_srub):
    if promien < p["uszczelka_szer"]:
        yield "blad", (T("promień osi uszczelki {0:.1f} mm jest mniejszy od jej szerokości; uszczelka się pofałduje, zwiększ promień naroży").format(promien))
    if q.szer < NAJWEZSZA:
        yield "ostrzezenie", T("pogrubiona uszczelka ma tylko {0:.1f} mm szerokości, żeby zmieścić się w rowku; dodaj mniej wysokości").format(q.szer)
    if r.wypelnienie > PELNY_ROWEK + 0.5:
        yield "ostrzezenie", T("rowek jest wypełniony w {0:.0f}%, materiał nie ma gdzie się rozejść").format(r.wypelnienie)
    if liczba_srub and na_srube > SILA_WKRETA.get(srednica, 90.0):
        yield "ostrzezenie", (T("szacowana siła {0:.0f} N na wkręt jest za duża dla tworzywa; zmniejsz ścisk, udział materiału w przekroju lub dodaj śruby").format(na_srube))
    if ugiecie > DOPUSZCZALNE_UGIECIE:
        yield "ostrzezenie", (T("pokrywa ugnie się między śrubami o ok. {0:.2f} mm (dopuszczalne {1:g} mm); zmniejsz rozstaw śrub albo pogrub pokrywę").format(ugiecie, DOPUSZCZALNE_UGIECIE))
