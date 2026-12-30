"""Polecenia FreeCAD w górnym menu „Generator Pudełek”. Paska nie ma: wszystkie funkcje są w głównym oknie."""

import FreeCAD as App
import FreeCADGui as Gui

from .. import NAZWA, sciezka
from ..dokument import srodowisko, szablony
from ..rdzen.projekt import BladProjektu


def _studio():
    try:
        from . import studio
    except ImportError as blad:
        if "numpy" not in str(blad):
            raise
        from .qt import QtWidgets
        QtWidgets.QMessageBox.critical(Gui.getMainWindow(), NAZWA, "Dodatek potrzebuje biblioteki numpy. W Linux Mint i Ubuntu zainstaluj pakiet python3-numpy.")
        raise
    return studio


class Polecenie:
    """Polecenie z opisem i ikoną; `akcja` dostaje się leniwie, żeby start FreeCAD był szybki."""

    def __init__(self, tekst, opis, ikona, akcja, wymaga_dokumentu=False):
        self.tekst, self.opis, self.ikona, self.akcja, self.wymaga = tekst, opis, ikona, akcja, wymaga_dokumentu

    def GetResources(self):
        return {"MenuText": self.tekst, "ToolTip": self.opis, "Pixmap": sciezka("zasoby", "ikony", self.ikona + ".svg")}

    def Activated(self):
        """Plik FCStd z nowszej wersji dodatku też bywa odrzucany; wyjątek trafiłby tylko do okna raportu FreeCAD."""
        try:
            self.akcja()
        except BladProjektu as blad:
            from .qt import QtWidgets
            QtWidgets.QMessageBox.warning(Gui.getMainWindow(), "Nie otwarto projektu", f"Projekt w tym dokumencie: {blad}.")

    def IsActive(self):
        return not self.wymaga or App.ActiveDocument is not None


def _polecenia_szablonow():
    """Osobne polecenie dla każdego szablonu znalezionego przy starcie; bez szablonów menu jest po prostu krótsze."""
    return {f"ES_Szablon_{s.klucz}": Polecenie(s.nazwa, s.opis or "Otwiera gotowy projekt", "szablon", lambda k=s.klucz: _studio().otworz_szablon(k))
            for s in szablony.lista()}


def _w_studiu(metoda):
    def akcja():
        s = _studio()
        getattr(s.biezace() or s.otworz(), metoda)()
    return akcja


def _powierzchnie():
    from .powierzchnie import przekaz
    przekaz()


def _faktura():
    s = _studio()
    (s.biezace() or s.otworz()).panel.pokaz_strone("faktura")


def _komora():
    from .okno_komory import otworz
    otworz()


POLECENIA = {
    "ES_Komora": Polecenie("Komora bateryjna…", "Komora na 1–3 ogniwa, korek gwintowany lub bagnetowy", "obudowa", _komora),
    "ES_Studio": Polecenie("Otwórz edytor", "Wraca do planszy z obudową", "obudowa", lambda: _studio().otworz()),
    "ES_Nowa": Polecenie("Nowa obudowa", "Zaczyna pusty projekt; obudowa w otwartym dokumencie zostaje bez zmian", "obudowa", _w_studiu("nowy_projekt")),
    "ES_Kreator": Polecenie("Obudowa krok po kroku", "Kilka pytań o płytki, złącza i miejsce pracy, a potem automatyczny układ", "obudowa", _w_studiu("krok_po_kroku")),
    "ES_Podzespol": Polecenie("Nowy podzespół ze zdjęcia", "Zdjęcie płytki i kilka wymiarów zamiast pisania pliku", "wczytaj", _w_studiu("nowy_podzespol")),
    "ES_Faktura": Polecenie("Faktury powierzchni", "Siedem wzorów z gładkimi obramowaniami, z podglądem na planszy", "faktura", _faktura),
    "ES_Surface": Polecenie("Kopia do Wzorów Powierzchni", "Przekazuje kopię zaznaczonej części do fakturowania", "kopia", _powierzchnie, True),
    "ES_Uszczelka": Polecenie("Uszczelka z wymiarów albo szkicu", "Uszczelka TPU z wymiarów albo z zaznaczonego szkicu", "uszczelka", _w_studiu("uszczelka")),
    "ES_Pierscien": Polecenie("Uszczelka złącza na wymiar", "Pierścień albo ramka z TPU: okrągła, prostokątna lub owalna", "pierscien", _w_studiu("pierscienie")),
    "ES_Probniki": Polecenie("Próbniki i próbki faktur", "Małe wydruki do sprawdzenia luzów, otworów, zatrzasków, uszczelek i faktur", "probnik", _w_studiu("probniki")),
    "ES_Eksport": Polecenie("Eksport", "Zapisuje części do STEP, STL, 3MF i DXF", "eksport", _w_studiu("eksportuj")),
    "ES_OtworzJSON": Polecenie("Otwórz projekt JSON", "Wczytuje przenośny projekt obudowy", "wczytaj", _w_studiu("otworz_json")),
    "ES_ZapiszJSON": Polecenie("Zapisz projekt JSON", "Zapisuje przenośny projekt obudowy", "zapisz", _w_studiu("zapisz_json")),
    "ES_Instrukcja": Polecenie("Instrukcja (PDF)", "Otwiera instrukcję: pierwsza obudowa krok po kroku i opis każdej zakładki", "instrukcja", lambda: _studio().otworz_instrukcje()),
}
_MENU = ["ES_Studio", "ES_Nowa", "ES_Kreator", "Separator", "ES_Podzespol", "ES_Komora", "ES_Uszczelka", "ES_Pierscien", "ES_Probniki", "ES_Faktura", "ES_Surface", "Separator", "ES_OtworzJSON", "ES_ZapiszJSON", "ES_Eksport", "Separator", "ES_Instrukcja"]


def wejdz():
    """Wejście do środowiska od razu pokazuje edytor, z tą samą ochroną przed plikiem z nowszej wersji co w menu."""
    POLECENIA["ES_Studio"].Activated()


def wyjdz():
    _studio().opuszczono_srodowisko()


def menu():
    z_szablonow, polecenia = list(_polecenia_szablonow()), _MENU if srodowisko.instrukcja() else _MENU[:_MENU.index("ES_Instrukcja") - 1]
    return polecenia[:4] + z_szablonow + (["Separator"] if z_szablonow else []) + polecenia[4:]


def zarejestruj():
    for nazwa, polecenie in {**POLECENIA, **_polecenia_szablonow()}.items():
        Gui.addCommand(nazwa, polecenie)
