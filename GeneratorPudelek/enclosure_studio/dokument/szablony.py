"""Gotowe projekty do otwarcia: dołączone do dodatku i zapisane przez użytkownika.

Lista powstaje z zawartości katalogów. Wersja publiczna może więc nie mieć
ani jednego szablonu, a każdy użytkownik dokłada własne bez zmiany kodu.
"""

import json
import os
from dataclasses import dataclass

from .. import sciezka
from ..rdzen.biblioteka import w_jezyku
from . import eksport, srodowisko
from enclosure_studio.jezyk import T


@dataclass(frozen=True)
class Szablon:
    klucz: str
    nazwa: str
    opis: str
    plik: str
    wlasny: bool = False


def katalog_uzytkownika():
    return os.path.join(srodowisko.katalog_danych(), "szablony")


def lista():
    """Najpierw dołączone, potem własne; uszkodzony plik nie blokuje pozostałych."""
    wynik = []
    for katalog, wlasny in ((sciezka("szablony"), False), (katalog_uzytkownika(), True)):
        for plik in sorted(os.listdir(katalog)) if os.path.isdir(katalog) else ():
            s = _opis(os.path.join(katalog, plik), wlasny) if plik.endswith(".json") else None
            if s:
                wynik.append(s)
    return sorted(wynik, key=lambda s: s.wlasny)


def _opis(plik, wlasny):
    try:
        with open(plik, encoding="utf-8") as f:
            dane = json.load(f)
        o = dane.get("szablon", {})
        return Szablon(os.path.splitext(os.path.basename(plik))[0], T(o.get("nazwa", dane["nazwa"])), T(o.get("opis", "")), plik, wlasny)
    except (OSError, ValueError, KeyError, AttributeError):
        return None


def wczytaj(klucz):
    s = next((s for s in lista() if s.klucz == klucz), None)
    if s is None:
        raise ValueError(T("nie ma szablonu „{0}”").format(klucz))
    projekt = eksport.wczytaj_projekt(s.plik)
    return projekt if s.wlasny else w_jezyku(projekt)


def zapisz(projekt, nazwa, opis=""):
    """Zapisuje bieżący projekt jako własny szablon i zwraca ścieżkę pliku."""
    os.makedirs(katalog_uzytkownika(), exist_ok=True)
    plik = os.path.join(katalog_uzytkownika(), eksport.bezpieczna_nazwa(nazwa) + ".json")
    return eksport.zapisz_projekt({**projekt, "wydruki": {}, "nazwa": nazwa, "szablon": {"nazwa": nazwa, "opis": opis}}, plik)
