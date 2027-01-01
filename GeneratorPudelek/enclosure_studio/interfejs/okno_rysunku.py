"""Rysunek złożeniowy: podgląd arkuszy, wybór formatu i zapis do PDF."""

import os

from ..dokument import eksport, srodowisko
from ..rdzen.podpowiedzi import tekst as podp
from . import rysunek_zlozeniowy as rysunek
from .kontrolki import Komunikat, Wybor, dymek, etykieta, guzik, oproznij, pion, poziom
from .qt import Qt, QtCore, QtGui, QtWidgets
from enclosure_studio.jezyk import T

ARKUSZE = {"rozlozony": T("Rozłożona obudowa z listą części"), "rzuty": T("Rzuty z wymiarami i wnętrze"), "montaz": T("Zakupy i kolejność montażu")}


class OknoRysunku(QtWidgets.QDialog):
    def __init__(self, studio, rodzic):
        super().__init__(rodzic)
        self.studio, self.styl, self.nr, self.format = studio, studio.styl, 0, "A3"
        self.setWindowTitle(T("Rysunek złożeniowy"))
        self.setStyleSheet(self.styl.arkusz())
        self.setMinimumSize(980, 680)
        self.dane = rysunek.zbierz(studio, self.format)
        self.obraz = QtWidgets.QLabel()
        self.obraz.setAlignment(Qt.AlignCenter)
        self.obraz.setMinimumSize(640, 460)
        self.obraz.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Ignored)
        self.arkusze = {}
        lewa = pion(etykieta(T("Format papieru"), "drugi"), self._format(), etykieta(T("Arkusze"), "drugi"), odstep=8)
        for klucz, nazwa in ARKUSZE.items():
            c = self.arkusze[klucz] = dymek(QtWidgets.QCheckBox(nazwa), podp("rysunek_arkusze"))
            c.setChecked(True)
            c.toggled.connect(lambda _: self._pokaz(0))
            lewa.addWidget(c)
        lewa.addWidget(etykieta(T("Numery na rysunku zgadzają się z listą części. Jednakowe części mają jeden numer."), "trzeci", True))
        self.wynik = pion()
        lewa.addLayout(self.wynik)
        lewa.addStretch(1)
        lewa.addWidget(guzik(T("Zapisz PDF…"), self._zapisz, "glowny", podp("rysunek_zapisz")))
        lewa.addWidget(guzik(T("Zamknij"), self.reject, podpowiedz=podp("zamknij_okno")))
        self.opis = etykieta("", "drugi")
        self.wstecz, self.dalej = guzik(T("Wstecz"), lambda: self._pokaz(self.nr - 1), podpowiedz=podp("rysunek_wstecz")), guzik(T("Dalej"), lambda: self._pokaz(self.nr + 1), podpowiedz=podp("rysunek_dalej"))
        prawa = pion(self.obraz, poziom(None, self.wstecz, self.opis, self.dalej, None), odstep=8)
        prawa.setStretch(0, 1)
        bok = QtWidgets.QWidget()
        bok.setLayout(lewa)
        bok.setFixedWidth(270)
        uklad = poziom(bok, prawa, odstep=14, margines=14)
        uklad.setStretch(1, 1)
        self.setLayout(uklad)
        self._pokaz(0)

    def _format(self):
        w = Wybor({k: k for k in rysunek.FORMATY}, self.format, 2, podpowiedz=podp("rysunek_format"), opis=T("Format papieru"))
        w.wybrano.connect(self._zmien_format)
        return w

    def _zmien_format(self, format_):
        self.format, self.dane = format_, rysunek.zbierz(self.studio, format_)
        self._pokaz(self.nr)

    @property
    def wybrane(self):
        return [k for k, c in self.arkusze.items() if c.isChecked()]

    def _pokaz(self, nr):
        ile = len(rysunek.strony(self.dane, self.format, self.wybrane))
        self.nr = min(max(nr, 0), max(ile - 1, 0))
        self.wstecz.setEnabled(self.nr > 0)
        self.dalej.setEnabled(self.nr < ile - 1)
        self.opis.setText(T("Arkusz {0} z {1}").format(self.nr + 1, ile) if ile else T("Wybierz choć jeden arkusz"))
        self._odswiez(ile)

    def _odswiez(self, ile):
        if not ile:
            self.obraz.clear()
            return
        a, b = rysunek.FORMATY[self.format]
        gestosc = self.devicePixelRatioF()
        szer = min(self.obraz.width(), int(self.obraz.height() * a / b))
        mapa = QtGui.QPixmap.fromImage(rysunek.podglad(self.dane, self.format, self.wybrane, self.nr, int(szer * gestosc)))
        mapa.setDevicePixelRatio(gestosc)
        self.obraz.setPixmap(mapa)

    def resizeEvent(self, z):
        super().resizeEvent(z)
        QtCore.QTimer.singleShot(0, self, lambda: self._pokaz(self.nr))

    def _zapisz(self):
        start = os.path.join(srodowisko.katalog_eksportu(), eksport.nazwa_pliku(self.dane.projekt["nazwa"] + " " + T("rysunek")) + ".pdf")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, T("Zapisz rysunek złożeniowy"), start, "PDF (*.pdf)")
        if plik:
            srodowisko.zapamietaj_katalog_eksportu(os.path.dirname(plik))
            self.zapisz_w(plik if plik.lower().endswith(".pdf") else plik + ".pdf")

    def zapisz_w(self, plik):
        oproznij(self.wynik)
        try:
            rysunek.zapisz_pdf(self.dane, self.format, self.wybrane, plik)
        except OSError as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", str(blad)))
            return
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", T("Zapisano: {0}").format(os.path.basename(plik))))
