"""Obserwowany katalog na nowe podzespoły i zapis do biblioteki użytkownika.

Plik wrzucony do katalogu sam pojawia się w oknie podglądu, ale do biblioteki
trafia dopiero po zgodzie. Dodany plik przenosimy do „dodane”, odrzucony do
„odrzucone”, więc program nie pyta dwa razy o to samo i niczego nie kasuje.
"""

import os
import shutil

from ..rdzen import paczki
from . import srodowisko
from enclosure_studio.jezyk import T

DODANE, ODRZUCONE = "dodane", "odrzucone"
OPIS = T("Wrzuć tutaj pliki JSON albo ZIP z podzespołami. Generator Pudełek pokaże je w oknie podglądu i zapyta, czy dodać je do biblioteki.\n")


def katalog():
    return srodowisko.ustawienia().GetString("KatalogNowychPodzespolow", "") or os.path.join(srodowisko.katalog_danych(), "nowe_podzespoly")


def ustaw_katalog(sciezka):
    srodowisko.ustawienia().SetString("KatalogNowychPodzespolow", sciezka)


def zaloz():
    """Katalog z krótkim opisem w środku, żeby było wiadomo, do czego służy."""
    os.makedirs(katalog(), exist_ok=True)
    opis = os.path.join(katalog(), "CZYTAJ.txt")
    if not os.path.exists(opis):
        with open(opis, "w", encoding="utf-8") as f:
            f.write(OPIS)
    return katalog()


def oczekujace():
    """[(ścieżka, czas zmiany)] plików, o które trzeba zapytać; czas wykrywa poprawiony plik o tej samej nazwie."""
    try:
        with os.scandir(katalog()) as wpisy:
            return sorted((w.path, w.stat().st_mtime) for w in wpisy if w.is_file() and w.name.lower().endswith((".json", ".zip")))
    except OSError:
        return []


def odloz(sciezka, dodany):
    """Przenosi rozpatrzony plik; poza obserwowanym katalogiem niczego nie ruszamy, bo to plik użytkownika."""
    if os.path.dirname(os.path.abspath(sciezka)) != os.path.abspath(katalog()):
        return
    cel = os.path.join(katalog(), DODANE if dodany else ODRZUCONE)
    os.makedirs(cel, exist_ok=True)
    rdzen, rozszerzenie = os.path.splitext(os.path.basename(sciezka))
    nazwa, numer = rdzen + rozszerzenie, 2
    while os.path.exists(os.path.join(cel, nazwa)):
        nazwa, numer = f"{rdzen} ({numer}){rozszerzenie}", numer + 1
    shutil.move(sciezka, os.path.join(cel, nazwa))


def dodaj(biblioteka, pozycja, zdjecia, pomiary_potwierdzone=False):
    """Zapisuje podzespół i jego zdjęcia; od tej chwili jest w bibliotece tak samo jak fabryczne."""
    definicja, pliki = paczki.przygotuj(pozycja, zdjecia, pomiary_potwierdzone)
    zapisz_zdjecia(pliki)
    biblioteka.zapisz_podzespol(definicja)
    return definicja


def zapisz_zdjecia(pliki):
    cel = os.path.join(srodowisko.katalog_danych(), "biblioteka", "zdjecia")
    if pliki:
        os.makedirs(cel, exist_ok=True)
    for nazwa, tresc in pliki.items():
        with open(os.path.join(cel, os.path.basename(nazwa)), "wb") as f:
            f.write(tresc)


def zdjecia_podzespolu(definicja):
    """{plik: bajty} zdjęć podzespołu, do zapisania w paczce."""
    wynik = {}
    for plik in {n["plik"] for n in (definicja.get("nakladki") or {}).values()} | ({definicja["miniatura"]} if definicja.get("miniatura") else set()):
        try:
            with open(srodowisko.sciezka_zdjecia(plik), "rb") as f:
                wynik[plik] = f.read()
        except OSError:
            continue
    return wynik
