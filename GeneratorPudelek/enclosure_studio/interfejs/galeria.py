"""Kafelki z obrazkiem i podpisem: wzory powierzchni, gotowe gałki i gotowe radiostacje."""

import os

from .. import sciezka
from .kontrolki import Karta, dymek, etykieta, pion
from .qt import Qt, QtGui, QtWidgets, Signal


class Kafelek(Karta):
    """Wybiera się go myszą albo klawiaturą; dwuklik od razu zatwierdza."""

    zatwierdzono = Signal()

    def __init__(self, obraz, nazwa, opis, dopisek=""):
        podpis = etykieta(nazwa, "" if dopisek else "trzeci", True)
        podpis.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.rysunek = QtWidgets.QLabel()
        self.rysunek.setAlignment(Qt.AlignCenter)
        srodek = pion(self.rysunek, podpis, odstep=3)
        if dopisek:
            drobny = etykieta(dopisek, "trzeci", True)
            drobny.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
            srodek.addWidget(drobny)
            srodek.addStretch(1)
        else:
            podpis.setMinimumHeight(26)
        super().__init__(srodek, 4)
        self.setCursor(Qt.PointingHandCursor)
        dymek(self, opis)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAccessibleName(nazwa)
        self.pokaz(obraz)

    def pokaz(self, obraz):
        mapa = QtGui.QPixmap.fromImage(obraz)
        mapa.setDevicePixelRatio(2.0)
        self.rysunek.setPixmap(mapa)

    def keyPressEvent(self, z):
        if z.key() == Qt.Key_Space:
            self.klik.emit()
        elif z.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.klik.emit()
            self.zatwierdzono.emit()
        else:
            super().keyPressEvent(z)

    def mouseDoubleClickEvent(self, z):
        self.zatwierdzono.emit()
        super().mouseDoubleClickEvent(z)


class Galeria(QtWidgets.QWidget):
    """`pozycje` to {klucz: (obraz, nazwa, opis w dymku, dopisek pod nazwą)}."""

    wybrano = Signal(str)
    zatwierdzono = Signal(str)

    def __init__(self, pozycje, kolumny):
        super().__init__()
        self.kafelki, self.biezaca = {}, None
        siatka = QtWidgets.QGridLayout(self)
        siatka.setContentsMargins(0, 0, 0, 0)
        siatka.setSpacing(5)
        for i, (klucz, (obraz, nazwa, opis, dopisek)) in enumerate(pozycje.items()):
            k = self.kafelki[klucz] = Kafelek(obraz, nazwa, opis, dopisek)
            k.klik.connect(lambda c=klucz: self._klik(c))
            k.zatwierdzono.connect(lambda c=klucz: self.zatwierdzono.emit(c))
            siatka.addWidget(k, i // kolumny, i % kolumny)
        for k in range(kolumny):
            siatka.setColumnStretch(k, 1)

    def _klik(self, klucz):
        self.ustaw(klucz)
        self.wybrano.emit(klucz)

    def ustaw(self, klucz):
        self.biezaca = klucz
        for k, kafelek in self.kafelki.items():
            kafelek.zaznacz(k == klucz)


def na_tle(obraz, barwa):
    """Ten sam rysunek na jednolitym polu; ciemna obudowa nie ginie wtedy na ciemnym kafelku."""
    wynik = QtGui.QImage(obraz.size(), QtGui.QImage.Format_ARGB32_Premultiplied)
    wynik.fill(Qt.transparent)
    malarz = QtGui.QPainter(wynik)
    malarz.setRenderHints(QtGui.QPainter.Antialiasing | QtGui.QPainter.SmoothPixmapTransform)
    malarz.setPen(Qt.NoPen)
    malarz.setBrush(QtGui.QColor(barwa))
    malarz.drawRoundedRect(wynik.rect(), 10, 10)
    dx, dy = obraz.width() // 25, obraz.height() // 25
    malarz.drawImage(wynik.rect().adjusted(dx, dy, -dx, -dy), obraz)
    malarz.end()
    return wynik


def obrazek(katalog, klucz, szer, wys):
    """Gotowy rysunek z zasobów dodatku; gdy pliku nie ma, zostaje puste pole tej samej wielkości."""
    obraz = QtGui.QImage(sciezka("zasoby", katalog, klucz + ".png")) if os.path.exists(sciezka("zasoby", katalog, klucz + ".png")) else QtGui.QImage()
    if obraz.isNull():
        obraz = QtGui.QImage(2 * szer, 2 * wys, QtGui.QImage.Format_ARGB32)
        obraz.fill(Qt.transparent)
        return obraz
    return obraz.scaled(2 * szer, 2 * wys, Qt.KeepAspectRatio, Qt.SmoothTransformation)
