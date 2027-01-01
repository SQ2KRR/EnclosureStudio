"""Wielkość obudowy w milimetrach: wynika z zawartości albo jest trzymana; wspólna dla obu trybów i wszystkich kształtów."""

from ..rdzen import wielkosc
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Komunikat, Liczba, dymek, etykieta, nazwij, oproznij, pion, pl, poziom
from .qt import QtWidgets
from enclosure_studio.jezyk import T

ZAKRES = 5.0, 600.0


class UstawieniaWielkosci(QtWidgets.QWidget):
    """Wpisanie liczby samo włącza trzymanie, a odznaczenie oddaje wymiar programowi."""

    def __init__(self, strona):
        super().__init__()
        self.sesja, self.styl, self.wiersze, self.wynik = strona.sesja, strona.styl, {}, pion(odstep=4)
        uklad = pion(etykieta(T("Obudowa sama rośnie i maleje razem z zawartością. Wpisany wymiar jest trzymany."), "trzeci", True), odstep=4)
        for nazwa in wielkosc.WSZYSTKIE:
            uklad.addWidget(self._wiersz(nazwa))
        uklad.addLayout(self.wynik)
        self.setLayout(uklad)
        self.odswiez()

    def _wiersz(self, nazwa):
        opis = next(zestaw[nazwa] for zestaw in wielkosc.WYMIARY.values() if nazwa in zestaw)
        liczba = dymek(Liczba(*ZAKRES, 100.0, miejsca=1, krok=1.0), podp("wielkosc"))
        nazwij(liczba, opis)
        trzymaj = dymek(QtWidgets.QCheckBox(T("Trzymaj")), podp("wielkosc_trzymaj"))
        nazwij(trzymaj, T("Trzymaj: {0}").format(opis.lower()))
        liczba.valueChanged.connect(lambda v, n=nazwa: self.sesja.trzymaj_wymiar(n, v))
        trzymaj.clicked.connect(lambda tak, n=nazwa: self.sesja.trzymaj_wymiar(n, self.wiersze[n][1].value() if tak else None))
        w = QtWidgets.QWidget()
        uklad = poziom(dymek(etykieta(opis), podp("wielkosc")), liczba, trzymaj)
        uklad.setStretch(0, 1)
        w.setLayout(uklad)
        self.wiersze[nazwa] = w, liczba, trzymaj
        return w

    def odswiez(self):
        projekt, plan = self.sesja.projekt, self.sesja.calosc
        jest = wielkosc.zmierz(plan) if plan else {}
        oproznij(self.wynik)
        for nazwa, (w, liczba, trzymaj) in self.wiersze.items():
            w.setVisible(nazwa in wielkosc.dostepne(projekt))
            if nazwa not in jest:
                continue
            zadany = wielkosc.trzymany(projekt, nazwa)
            if not liczba.hasFocus() or zadany is None:
                liczba.ustaw_cicho(zadany or jest[nazwa])
            trzymaj.setChecked(zadany is not None)
            if zadany and jest[nazwa] > zadany + wielkosc.DOKLADNOSC:
                opis = wielkosc.dostepne(projekt)[nazwa]
                self.wynik.addWidget(Komunikat(self.styl, "ostrzezenie", T("{0}: w {1} mm zawartość się nie mieści, więc teraz jest {2} mm. Obudowa zmaleje do wpisanej liczby, gdy coś usuniesz albo przesuniesz.").format(opis, pl(zadany), pl(jest[nazwa]))))
