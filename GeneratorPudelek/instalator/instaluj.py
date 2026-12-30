"""Instaluje Generator Pudełek z wnętrza FreeCAD.

O katalog pytamy sam FreeCAD, bo tylko on wie, gdzie go szuka: w pakiecie
systemowym, w AppImage, we Flatpaku i w Windows jest to inne miejsce,
a od wersji 1.1 zależy też od numeru wersji. Instalujemy dokładnie tam
i nigdzie więcej.
"""

import datetime
import os
import re
import shutil

import FreeCAD as App

NAZWA, DAWNA_NAZWA = "GeneratorPudelek", "EnclosureStudio"
KATALOG_DANYCH = "EnclosureStudio"      # biblioteka, profile i kopie zostają tam, gdzie były przed zmianą nazwy
NAJSTARSZY = (1, 1)
POTRZEBNE = ("Init.py", "InitGui.py", "package.xml", os.path.join("enclosure_studio", "__init__.py"), os.path.join("biblioteka", "podzespoly"))
POMIN = shutil.ignore_patterns("__pycache__", "*.pyc", "*.FCBak")


class BladInstalacji(RuntimeError):
    pass


def zrodlo():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def wersja(katalog):
    try:
        with open(os.path.join(katalog, "package.xml"), encoding="utf-8") as f:
            return re.search(r"<version>([^<]+)</version>", f.read()).group(1).removesuffix(".0")
    except (OSError, AttributeError):
        return "nieznana"


def sprawdz_freecad():
    numer = tuple(int(re.sub(r"\D.*", "", v) or 0) for v in App.Version()[:2])
    if numer < NAJSTARSZY:
        raise BladInstalacji(f"potrzebny jest FreeCAD 1.1 lub nowszy, a ten ma wersję {'.'.join(App.Version()[:2])}")


def sprawdz_zrodlo(skad):
    brak = [p for p in POTRZEBNE if not os.path.exists(os.path.join(skad, p))]
    if brak:
        raise BladInstalacji("paczka jest niekompletna, brakuje: " + ", ".join(brak) + ". Rozpakuj całe archiwum jeszcze raz")


def inne_kopie(cel):
    """Druga kopia w innym katalogu dodatków mogłaby się wczytać zamiast nowej, więc ostrzegamy o niej, ale jej nie ruszamy."""
    dane = os.path.normpath(App.getUserAppDataDir())
    miejsca = [os.path.join(App.getHomePath(), "Mod"), os.path.join(os.path.dirname(dane), "Mod")]
    return [k for k in (os.path.join(m, n) for m in miejsca for n in (NAZWA, DAWNA_NAZWA)) if os.path.isdir(k) and not _ten_sam(k, cel)]


def _ten_sam(a, b):
    return os.path.realpath(a) == os.path.realpath(b)


def zainstaluj(skad=None):
    """Kopiuje dodatek do katalogu wskazanego przez FreeCAD; zwraca wiersze podsumowania."""
    skad = skad or zrodlo()
    sprawdz_freecad()
    sprawdz_zrodlo(skad)
    dane = App.getUserAppDataDir()
    mod = os.path.join(dane, "Mod")
    cel, nowy = os.path.join(mod, NAZWA), os.path.join(mod, NAZWA + ".nowy")
    if any(_ten_sam(skad, os.path.join(mod, n)) for n in (NAZWA, DAWNA_NAZWA)):
        raise BladInstalacji("instalator uruchomiono z już zainstalowanego dodatku; użyj rozpakowanej paczki")
    os.makedirs(mod, exist_ok=True)
    shutil.rmtree(nowy, ignore_errors=True)
    # Najpierw pełna kopia obok, dopiero potem podmiana: przerwanie nie zostawi połowy dodatku.
    shutil.copytree(skad, nowy, ignore=POMIN)
    # Pod dawną nazwą dodatek nazywał się Enclosure Studio; dwa katalogi z tym samym pakietem gryzłyby się przy starcie FreeCAD.
    kopie = [(stary, _odloz_stara(stary, dane)) for stary in (cel, os.path.join(mod, DAWNA_NAZWA))]
    try:
        os.rename(nowy, cel)
    except OSError:
        for stary, kopia in kopie:
            if kopia:
                shutil.move(kopia, stary)
        raise
    wiersze = [f"Zainstalowano Generator Pudełek {wersja(cel)}", f"Katalog: {cel}"]
    wiersze += [f"Poprzednia wersja {wersja(kopia)}: {kopia}" for _, kopia in kopie if kopia]
    wiersze += [f"UWAGA: druga kopia dodatku w {k}. Usuń ją, żeby nie wczytała się zamiast nowej." for k in inne_kopie(cel)]
    return wiersze + ["Uruchom FreeCAD ponownie i wybierz środowisko Generator Pudełek."]


def _odloz_stara(cel, dane):
    """Stara wersja trafia do kopii poza katalogiem Mod, inaczej FreeCAD wczytałby obie."""
    if os.path.islink(cel):
        raise BladInstalacji(f"{cel} jest dowiązaniem do innego katalogu; usuń je i uruchom instalator jeszcze raz")
    if not os.path.isdir(cel):
        return None
    znacznik = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    kopia = os.path.join(dane, KATALOG_DANYCH, "kopie_dodatku", f"{re.sub(r'[^0-9A-Za-z.-]', '_', wersja(cel))}_{znacznik}")
    os.makedirs(os.path.dirname(kopia), exist_ok=True)
    try:
        shutil.move(cel, kopia)
    except OSError as blad:
        raise BladInstalacji(f"nie można przenieść poprzedniej wersji ({blad}); zamknij wszystkie okna FreeCAD i spróbuj ponownie") from blad
    return kopia


def _pokaz(wiersze, blad=False):
    tekst = "\n".join(wiersze)
    if not App.GuiUp:
        # Wprost do wyjścia: konsola FreeCAD nie zdąży opróżnić bufora, zanim zakończymy program.
        os.write(1, (tekst + "\n").encode("utf-8"))
        return
    (App.Console.PrintError if blad else App.Console.PrintMessage)(tekst + "\n")
    from PySide import QtWidgets
    import FreeCADGui as Gui
    okno = QtWidgets.QMessageBox.critical if blad else QtWidgets.QMessageBox.information
    okno(Gui.getMainWindow(), "Generator Pudełek", tekst)


def main():
    try:
        _pokaz(zainstaluj())
        return 0
    except (BladInstalacji, OSError) as blad:
        _pokaz([f"Nie zainstalowano: {blad}."], blad=True)
        return 1


# freecadcmd wykonuje plik pod nazwą modułu, a makro pod „__main__”, więc testy importują moduł przez zmienną.
if not os.environ.get("ES_BEZ_INSTALACJI"):
    _kod = main()
    if not App.GuiUp:
        os._exit(_kod)
