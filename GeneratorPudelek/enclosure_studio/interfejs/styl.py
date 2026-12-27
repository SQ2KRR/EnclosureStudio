"""Wygląd STUDIO „Kaliber”: grafit, akcent dodatku, cyfry stałej szerokości, podziałka noniusza.

Barwy tła, linii i stanów są te same co w Surface Studio i TechDraw Studio.
Generator Pudełek ma własny akcent „Trawa”.
"""

import os

from .. import sciezka
from .qt import Qt, QtGui, QtSvg, QtWidgets

MOTYWY = {
    "ciemny": {
        "tlo": "#1B1E23", "powierzchnia": "#121418", "podniesienie": "#23272D", "zaglebienie": "#0D0F12",
        "linia": "#30353D", "linia_pola": "#69727E", "tekst": "#E9ECF0", "tekst_drugi": "#B3BAC4", "tekst_trzeci": "#959EAA",
        "na_akcencie": "#0D0F12", "skala": "#5A626D", "ok": "#52C46E", "uwaga": "#F2B53C", "blad": "#FF6B6B",
        "akcent": "#B4D455", "scianka": "#4A515B", "wnetrze": "#1F2329", "siatka": "#262A31", "siatka_gruba": "#343A43",
    },
    "jasny": {
        "tlo": "#EEF0F3", "powierzchnia": "#FFFFFF", "podniesienie": "#F7F8FA", "zaglebienie": "#E4E7EB",
        "linia": "#D3D8DE", "linia_pola": "#77808C", "tekst": "#16191E", "tekst_drugi": "#4B535E", "tekst_trzeci": "#5F6874",
        "na_akcencie": "#FFFFFF", "skala": "#9AA3AE", "ok": "#1B7A33", "uwaga": "#8F5B00", "blad": "#BE1E2D",
        "akcent": "#4F6F10", "scianka": "#AEB6C0", "wnetrze": "#F4F6F8", "siatka": "#E6E9ED", "siatka_gruba": "#CFD5DB",
    },
}
ZNAKI = {"informacja": "○", "gotowe": "●", "ostrzezenie": "▲", "blad": "■"}
STANY = {"informacja": "tekst_drugi", "gotowe": "ok", "ostrzezenie": "uwaga", "blad": "blad"}
_czcionki_wczytane = False


def wczytaj_czcionki():
    global _czcionki_wczytane
    if _czcionki_wczytane:
        return
    katalog = sciezka("zasoby", "czcionki")
    for plik in sorted(os.listdir(katalog)):
        if plik.endswith(".ttf"):
            QtGui.QFontDatabase.addApplicationFont(os.path.join(katalog, plik))
    _czcionki_wczytane = True


def nazwa_motywu(wybor="system"):
    if wybor in MOTYWY:
        return wybor
    tlo = QtWidgets.QApplication.palette().color(QtGui.QPalette.Window)
    return "ciemny" if tlo.lightness() < 128 else "jasny"


class Styl:
    """Bieżący motyw; barwy dostępne przez styl["akcent"], pióra i pisma przez metody."""

    def __init__(self, wybor="system"):
        self.ustaw(wybor)

    def ustaw(self, wybor):
        wczytaj_czcionki()
        self.nazwa = nazwa_motywu(wybor)
        self.barwy = MOTYWY[self.nazwa]

    def __getitem__(self, klucz):
        return QtGui.QColor(self.barwy[klucz])

    def polprzezroczysta(self, klucz, alfa):
        c = self[klucz]
        c.setAlpha(alfa)
        return c

    @property
    def lico(self):
        """Barwa gładkiej powierzchni w podglądzie faktur: z zapasem na światła i cienie w obu motywach."""
        return self["scianka"].lighter(135) if self.nazwa == "ciemny" else self["scianka"].darker(106)

    @staticmethod
    def pismo(rozmiar=9.0, grube=False, liczby=False):
        f = QtGui.QFont("IBM Plex Mono" if liczby else "IBM Plex Sans")
        f.setPointSizeF(rozmiar)
        if grube:
            f.setWeight(QtGui.QFont.DemiBold)
        return f

    def arkusz(self):
        # Qt oczekuje ukośników „/” także w Windows.
        return ARKUSZ % {**self.barwy, "strzalka": sciezka("zasoby", "ikony", "rozwin.svg").replace("\\", "/")}


ARKUSZ = """
* { font-family: "IBM Plex Sans"; font-size: 9pt; color: %(tekst)s; }
QWidget#Studio, QWidget#Panel, QScrollArea, QWidget#Strona, QDialog { background: %(tlo)s; }
QLabel { background: transparent; }
QLabel[rola="tytul"] { font-size: 12pt; font-weight: 600; }
QLabel[rola="podtytul"], QLabel[rola="drugi"] { color: %(tekst_drugi)s; }
QLabel[rola="trzeci"] { color: %(tekst_trzeci)s; font-size: 8pt; }
QLabel[rola="liczba"] { font-family: "IBM Plex Mono"; }
QPushButton, QToolButton { min-width: 0; background: %(podniesienie)s; border: 1px solid %(linia)s; border-radius: 4px; padding: 5px 10px; min-height: 18px; }
QPushButton:hover, QToolButton:hover { border-color: %(akcent)s; }
QPushButton:pressed, QToolButton:pressed { background: %(zaglebienie)s; }
QPushButton:disabled, QToolButton:disabled { color: %(skala)s; border-color: %(linia)s; }
QPushButton:checked, QToolButton:checked { background: %(akcent)s; color: %(na_akcencie)s; border-color: %(akcent)s; }
QPushButton[rola="glowny"] { background: %(akcent)s; color: %(na_akcencie)s; border-color: %(akcent)s; font-weight: 600; }
QPushButton[rola="glowny"]:disabled { background: %(zaglebienie)s; color: %(skala)s; border-color: %(linia)s; }
QPushButton[rola="sekcja"] { background: transparent; border: none; border-bottom: 1px solid %(linia)s; border-radius: 0; text-align: left; font-weight: 600; padding: 7px 2px; }
QPushButton[rola="sekcja"]:hover { color: %(akcent)s; }
QPushButton[rola="podsekcja"] { background: transparent; border: none; text-align: left; color: %(tekst_drugi)s; padding: 3px 2px; }
QPushButton[rola="podsekcja"]:hover { color: %(akcent)s; }
QPushButton[rola="lekki"] { background: transparent; border: 1px solid transparent; color: %(tekst_drugi)s; padding: 3px 6px; }
QPushButton[rola="lekki"]:hover { color: %(akcent)s; border-color: %(linia)s; }
QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox, QPlainTextEdit { background: %(powierzchnia)s; border: 1px solid %(linia_pola)s; border-radius: 4px; padding: 3px 6px; min-height: 18px; selection-background-color: %(akcent)s; selection-color: %(na_akcencie)s; }
QDoubleSpinBox, QSpinBox { font-family: "IBM Plex Mono"; }
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border-color: %(akcent)s; }
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button { subcontrol-origin: border; width: 0; height: 0; border: none; }
QDoubleSpinBox::up-arrow, QDoubleSpinBox::down-arrow { width: 0; height: 0; image: none; }
QComboBox::drop-down { width: 18px; border: none; }
QComboBox QAbstractItemView { background: %(powierzchnia)s; border: 1px solid %(linia_pola)s; selection-background-color: %(akcent)s; selection-color: %(na_akcencie)s; outline: none; }
QListWidget { background: %(powierzchnia)s; border: 1px solid %(linia_pola)s; border-radius: 4px; outline: none; }
QListWidget::item { padding: 4px 6px; border-bottom: 1px solid %(linia)s; }
QListWidget::item:hover, QListWidget::item:selected { background: %(podniesienie)s; color: %(akcent)s; }
QCheckBox { background: transparent; spacing: 7px; }
QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid %(linia_pola)s; border-radius: 3px; background: %(powierzchnia)s; }
QCheckBox::indicator:checked { background: %(akcent)s; border-color: %(akcent)s; }
QScrollArea { border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: %(linia)s; border-radius: 4px; min-height: 30px; margin: 1px; }
QScrollBar::handle:vertical:hover { background: %(skala)s; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; border: none; background: none; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
QFrame[rola="karta"] { background: %(podniesienie)s; border: 1px solid %(linia)s; border-radius: 6px; }
QFrame[rola="karta"][wybrana="tak"] { border: 1px solid %(akcent)s; }
QFrame[rola="wskazanie"] { background: transparent; border: 2px solid %(akcent)s; border-radius: 5px; }
QFrame[rola="linia"] { background: %(linia)s; border: none; max-height: 1px; min-height: 1px; }
QProgressBar { background: %(zaglebienie)s; border: 1px solid %(linia)s; border-radius: 4px; text-align: center; min-height: 16px; }
QProgressBar::chunk { background: %(akcent)s; border-radius: 3px; }
QToolTip { background: %(powierzchnia)s; color: %(tekst)s; border: 1px solid %(linia_pola)s; padding: 4px; }
QMenu { background: %(powierzchnia)s; border: 1px solid %(linia_pola)s; padding: 4px; }
QMenu::item { padding: 5px 18px; border-radius: 3px; }
QMenu::item:selected { background: %(akcent)s; color: %(na_akcencie)s; }
QMenu::item:disabled { color: %(tekst_trzeci)s; background: none; }
QMenu::right-arrow { image: url("%(strzalka)s"); width: 12px; height: 12px; }
"""


def ikona_studia(rozmiar=26, plik="obudowa.svg"):
    """Znak dodatku: płytka ze ściętym narożem, jak w całej rodzinie STUDIO."""
    mapa = QtGui.QPixmap(2 * rozmiar, 2 * rozmiar)
    mapa.fill(Qt.transparent)
    p = QtGui.QPainter(mapa)
    QtSvg.QSvgRenderer(sciezka("zasoby", "ikony", plik)).render(p)
    p.end()
    mapa.setDevicePixelRatio(2.0)
    return mapa
