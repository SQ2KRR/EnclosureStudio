"""Poprawki z wydruku: z tego, co wyszło za ciasno albo za luźno, powstaje nowy luz.

Użytkownik podaje zmierzony wymiar albo ocenę na wyczucie. Program zmienia
jeden parametr i mówi, z ilu na ile. Nie zgaduje przyczyny i nie rusza innych luzów.
"""

from dataclasses import dataclass

from . import projekt as pr
from enclosure_studio.jezyk import T, znak

OTWOR, WALEK = "otwor", "walek"
OCENY = {"nie_wchodzi": (T("Nie wchodzi"), 0.10), "za_ciasno": (T("Wchodzi z trudem"), 0.05), "za_luzno": (T("Trochę lata"), -0.05), "duzo_za_luzno": (T("Bardzo luźne"), -0.10)}


@dataclass(frozen=True)
class Miejsce:
    nazwa: str
    parametr: str           # nazwa parametru albo „wkret:…” dla otworu pod wkręt
    na_strone: bool         # luz liczony na stronę, a nie na średnicy
    opis: str


MIEJSCA = {
    "otwory": Miejsce(T("Otwory na śruby i złącza"), "kompensacja_otworow", False, T("Zmienia średnicę wszystkich otworów przelotowych w obudowie.")),
    "wkret_2x10": Miejsce(T("Otwór pod wkręt Ø2×10"), "wkret:wkret_2x10", False, T("Za ciasny otwór rozrywa słupek, za luźny nie trzyma wkręta.")),
    "wkret_3x10": Miejsce(T("Otwór pod wkręt Ø3×10"), "wkret:wkret_3x10", False, T("Za ciasny otwór rozrywa słupek, za luźny nie trzyma wkręta.")),
    "sruba_m3x10": Miejsce(T("Otwór pod śrubę M3×10"), "wkret:sruba_m3x10", False, T("Śruba nacina gwint sama, więc otwór musi być od niej mniejszy.")),
    "zakladka": Miejsce(T("Pokrywa w korpusie"), "luz_zakladki", True, T("Szczelina między zakładką pokrywy a ścianką korpusu.")),
    "plytka": Miejsce(T("Płytka w mocowaniu"), "luz_plytki", True, T("Odstęp płytki od szyn, zatrzasków i ścianek.")),
    "antena": Miejsce(T("Gwint anteny G 1/2"), "luz_anteny", True, T("Gwint mufy, w którą wkręca się antena.")),
    "dlawik": Miejsce(T("Gwint dławika"), "luz_gwintu", True, T("Gwint w ściance, w który wkręca się dławik.")),
    "dekielek": Miejsce(T("Gwint dekielka rury"), "luz_dekielka", True, T("Gwint między nakrętką a rurą.")),
    "szyny": Miejsce(T("Szuflada i płytka w szynach rury"), "luz_szyn", True, T("Odstęp szuflady i płytek od szyn w rurze.")),
    "przycisk": Miejsce(T("Drukowany przycisk"), "luz_prowadnicy", True, T("Szczelina wokół trzpienia przycisku w pokrywie.")),
    "swiatlowod": Miejsce(T("Światłowód"), "luz_swiatlowodu", True, T("Szczelina wokół światłowodu diody.")),
}


@dataclass(frozen=True)
class Poprawka:
    miejsce: str
    bylo: float
    jest: float
    przycieta: bool

    @property
    def zmienia(self):
        return abs(self.jest - self.bylo) > 0.004


def biezaca(projekt, klucz):
    parametr = MIEJSCA[klucz].parametr
    if parametr.startswith("wkret:"):
        return projekt["wkrety"][parametr[6:]]["otwor"]
    return projekt["parametry"][parametr]


def ze_zmierzonego(projekt, klucz, mialo, wyszlo, co=OTWOR):
    """Otwór wydrukowany za ciasno trzeba poszerzyć o brakującą różnicę; wałek wydrukowany za cienko pozwala luz zmniejszyć."""
    roznica = mialo - wyszlo if co == OTWOR else wyszlo - mialo
    return _nowa(projekt, klucz, roznica / 2 if MIEJSCA[klucz].na_strone else roznica)


def z_oceny(projekt, klucz, ocena):
    krok = OCENY[ocena][1]
    return _nowa(projekt, klucz, krok if MIEJSCA[klucz].na_strone else 2 * krok)


def _nowa(projekt, klucz, zmiana):
    bylo, parametr = biezaca(projekt, klucz), MIEJSCA[klucz].parametr
    if parametr.startswith("wkret:"):
        srednica = projekt["wkrety"][parametr[6:]]["srednica"]
        jest = min(max(bylo + zmiana, 0.6 * srednica), 0.98 * srednica)      # szerszy otwór nie trzymałby gwintu wkręta
        return Poprawka(klucz, bylo, round(jest, 3), abs(jest - bylo - zmiana) > 1e-6)
    jest, przycieta = pr.ogranicz_parametr(parametr, bylo + zmiana)
    return Poprawka(klucz, bylo, round(jest, 3), przycieta)


def zastosuj(projekt, poprawka):
    parametr = MIEJSCA[poprawka.miejsce].parametr
    if parametr.startswith("wkret:"):
        projekt["wkrety"][parametr[6:]]["otwor"] = poprawka.jest
    else:
        projekt["parametry"][parametr] = poprawka.jest


def opis(poprawka):
    m, jednostka = MIEJSCA[poprawka.miejsce], T("mm na stronę") if MIEJSCA[poprawka.miejsce].na_strone else T("mm średnicy")
    if not poprawka.zmienia:
        return T("Bez zmian: różnica jest mniejsza niż to, co drukarka potrafi powtórzyć.")
    tekst = f"{m.nazwa}: {poprawka.bylo:.2f} → {poprawka.jest:.2f} {jednostka}".replace(".", znak())
    return tekst + (T(". To granica bezpiecznego zakresu, więc poprawka jest mniejsza od zmierzonej różnicy.") if poprawka.przycieta else ".")
