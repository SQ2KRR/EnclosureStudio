"""Polecenia FreeCAD widoczne na pasku i w menu."""

import FreeCAD as App
import FreeCADGui as Gui

from .. import sciezka
from ..dokument import eksport, szablony
from ..rdzen.projekt import BladProjektu


def _studio():
    try:
        from . import studio
    except ImportError as blad:
        if "numpy" not in str(blad):
            raise
        from .qt import QtWidgets
        QtWidgets.QMessageBox.critical(Gui.getMainWindow(), "Enclosure Studio", "Dodatek potrzebuje biblioteki numpy. W Linux Mint i Ubuntu zainstaluj pakiet python3-numpy.")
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


def otworz_szablon(klucz):
    projekt = szablony.wczytaj(klucz)
    doc = App.newDocument(eksport.bezpieczna_nazwa(projekt["nazwa"]))
    doc.Label = projekt["nazwa"]
    return _studio().otworz(doc, projekt)


def _polecenia_szablonow():
    """Osobne polecenie dla każdego szablonu znalezionego przy starcie; bez szablonów menu jest po prostu krótsze."""
    return {f"ES_Szablon_{s.klucz}": Polecenie(s.nazwa, s.opis or "Otwiera gotowy projekt", "szablon", lambda k=s.klucz: otworz_szablon(k))
            for s in szablony.lista()}


def _w_studiu(metoda):
    def akcja():
        s = _studio()
        getattr(s.biezace() or s.otworz(), metoda)()
    return akcja


def _uszczelka():
    from .okno_uszczelki import OknoUszczelki
    from .styl import Styl
    from ..dokument import srodowisko
    OknoUszczelki(Styl(srodowisko.ustawienia().GetString("Motyw", "ciemny")), Gui.getMainWindow()).exec()


def _pierscien():
    from .okno_pierscieni import OknoPierscieni
    from .styl import Styl
    from ..dokument import srodowisko
    OknoPierscieni(Styl(srodowisko.ustawienia().GetString("Motyw", "ciemny")), Gui.getMainWindow()).exec()


def _powierzchnie():
    from .powierzchnie import przekaz
    przekaz()


def _faktura():
    s = _studio()
    (s.biezace() or s.otworz()).panel.pokaz_strone("faktura")


POLECENIA = {
    "ES_Faktura": Polecenie("Faktury powierzchni", "Siedem wzorów z gładkimi obramowaniami, z podglądem na planszy", "faktura", _faktura),
    "ES_Surface": Polecenie("Kopia do Surface Studio", "Przekazuje kopię zaznaczonej części do fakturowania", "kopia", _powierzchnie, True),
    "ES_Studio": Polecenie("Otwórz edytor", "Otwiera edytor obudowy dla bieżącego dokumentu", "obudowa", lambda: _studio().otworz()),
    "ES_Uszczelka": Polecenie("Uszczelka TPU", "Uszczelka z wymiarów albo z zaznaczonego szkicu", "uszczelka", _uszczelka),
    "ES_Pierscien": Polecenie("Uszczelka złącza panelowego", "Pierścień TPU do SMA, RP-SMA, N, BNC i innych gniazd: średnica wewnętrzna, zewnętrzna i grubość", "pierscien", _pierscien),
    "ES_Probniki": Polecenie("Próbniki", "Próbniki otworów, szyn, zatrzasków, uszczelki i faktur", "probnik", _w_studiu("probniki")),
    "ES_Eksport": Polecenie("Eksport", "Zapisuje części do STEP, STL, 3MF i DXF", "eksport", _w_studiu("eksportuj"), True),
    "ES_OtworzJSON": Polecenie("Otwórz projekt JSON", "Wczytuje przenośny projekt obudowy", "wczytaj", _w_studiu("otworz_json")),
    "ES_ZapiszJSON": Polecenie("Zapisz projekt JSON", "Zapisuje przenośny projekt obudowy", "zapisz", _w_studiu("zapisz_json"), True),
    "ES_Instrukcja": Polecenie("Instrukcja (PDF)", "Otwiera instrukcję: pierwsza obudowa krok po kroku i opis każdej zakładki", "instrukcja", lambda: _studio().otworz_instrukcje()),
}
PASEK = ["ES_Studio", "Separator", "ES_Uszczelka", "ES_Pierscien", "ES_Probniki", "ES_Faktura", "ES_Eksport"]
_MENU = ["ES_Studio", "Separator", "ES_Faktura", "ES_Surface", "ES_Uszczelka", "ES_Pierscien", "ES_Probniki", "Separator", "ES_OtworzJSON", "ES_ZapiszJSON", "ES_Eksport", "Separator", "ES_Instrukcja"]


def menu():
    z_szablonow = list(_polecenia_szablonow())
    return _MENU[:2] + z_szablonow + (["Separator"] if z_szablonow else []) + _MENU[2:]


def zarejestruj():
    for nazwa, polecenie in {**POLECENIA, **_polecenia_szablonow()}.items():
        Gui.addCommand(nazwa, polecenie)
