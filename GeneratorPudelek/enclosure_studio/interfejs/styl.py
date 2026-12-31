"""Wygląd STUDIO „Kaliber”: grafit, akcent dodatku, cyfry stałej szerokości, podziałka noniusza.

Barwy tła, linii i stanów są te same co w Surface Studio i TechDraw Studio.
Generator Pudełek ma własny akcent „Trawa”. Zwykłe kontrolki opisuje moduł wspólny wszystkich dodatków.
"""

import os

from .. import sciezka, wyglad
from .qt import Qt, QtGui, QtSvg

# Barwy rysunku planszy; pozostałe pochodzą ze wspólnego wyglądu dodatków (enclosure_studio/wyglad.py).
PLANSZA = {
    "ciemny": {"scianka": "#4A515B", "wnetrze": "#1F2329", "siatka": "#262A31", "siatka_gruba": "#343A43"},
    "jasny": {"scianka": "#AEB6C0", "wnetrze": "#F4F6F8", "siatka": "#E6E9ED", "siatka_gruba": "#CFD5DB"},
    "kontrast": {"scianka": "#8A8A8A", "wnetrze": "#101010", "siatka": "#2A2A2A", "siatka_gruba": "#4A4A4A"},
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


class Styl:
    """Bieżący motyw; barwy dostępne przez styl["akcent"], pióra i pisma przez metody."""

    def __init__(self):
        wczytaj_czcionki()
        self.odswiez()

    def odswiez(self):
        k = wyglad.barwy()
        self.nazwa, self.barwy = k["nazwa"], {**k, **PLANSZA[k["nazwa"]]}

    def __getitem__(self, klucz):
        return QtGui.QColor(self.barwy[klucz])

    def polprzezroczysta(self, klucz, alfa):
        c = self[klucz]
        c.setAlpha(alfa)
        return c

    @property
    def lico(self):
        """Barwa gładkiej powierzchni w podglądzie faktur: z zapasem na światła i cienie w obu motywach."""
        return self["scianka"].darker(106) if self.nazwa == "jasny" else self["scianka"].lighter(135)

    @staticmethod
    def pismo(rozmiar=9.0, grube=False, liczby=False):
        f = QtGui.QFont("IBM Plex Mono" if liczby else "IBM Plex Sans")
        f.setPointSizeF(rozmiar)
        if grube:
            f.setWeight(QtGui.QFont.DemiBold)
        return f

    def arkusz(self):
        # Qt oczekuje ukośników „/” także w Windows.
        return wyglad.arkusz(self.barwy) + ROLE % {**self.barwy, "strzalka": sciezka("zasoby", "ikony", "rozwin.svg").replace("\\", "/")}


ROLE = """
QWidget#Studio, QWidget#Panel, QWidget#Strona { background: %(tlo)s; }
QLabel[rola="drugi"] { color: %(tekst_drugi)s; }
QLabel[rola="trzeci"] { color: %(tekst_trzeci)s; }
QLabel[rola="liczba"] { font-family: "IBM Plex Mono"; }
QPushButton[rola="sekcja"] { background: transparent; border: none; border-bottom: 1px solid %(linia)s; border-radius: 0; text-align: left; font-weight: 600; padding: 7px 2px; }
QPushButton[rola="sekcja"]:hover { color: %(akcent)s; }
QPushButton[rola="podsekcja"] { background: transparent; border: none; text-align: left; color: %(tekst_drugi)s; padding: 3px 2px; }
QPushButton[rola="podsekcja"]:hover { color: %(akcent)s; }
QPushButton[rola="lekki"] { background: transparent; border: 1px solid transparent; color: %(tekst_drugi)s; padding: 3px 6px; }
QPushButton[rola="lekki"]:hover { color: %(akcent)s; border-color: %(linia)s; }
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button { subcontrol-origin: border; width: 0; height: 0; border: none; }
QDoubleSpinBox::up-arrow, QDoubleSpinBox::down-arrow { width: 0; height: 0; image: none; }
QListWidget::item { padding: 4px 6px; border-bottom: 1px solid %(linia)s; }
QListWidget::item:hover, QListWidget::item:selected { background: %(podniesienie)s; color: %(akcent)s; }
QFrame[rola="karta"] { background: %(podniesienie)s; border: 1px solid %(linia)s; border-radius: 6px; }
QFrame[rola="karta"][wybrana="tak"] { border: 1px solid %(akcent)s; }
QFrame[rola="wskazanie"] { background: transparent; border: 2px solid %(akcent)s; border-radius: 5px; }
QFrame[rola="linia"] { background: %(linia)s; border: none; max-height: 1px; min-height: 1px; }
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
