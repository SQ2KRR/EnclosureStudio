"""Sekcja „Wydrukowane części”: co już leży na biurku i czy po zmianach nadal pasuje."""

from ..bryly import zespol as zs
from ..rdzen import wydruki
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Komunikat, Sekcja, dymek, etykieta, guzik, oproznij, pion, poziom
from .qt import QtWidgets
from enclosure_studio.jezyk import T

POZIOMY = {wydruki.PASUJE: "gotowe", wydruki.ZMIENIONA: "ostrzezenie", wydruki.NIEWYDRUKOWANA: "informacja", wydruki.ZBEDNA: "informacja"}


class SekcjaWydrukow(Sekcja):
    def __init__(self, sesja, styl):
        super().__init__(T("Wydrukowane części"), False)
        self.sesja, self.styl, self.pola = sesja, styl, {}
        self.lista = pion(odstep=4)
        self.dodaj(self.lista)
        self.odswiez()

    def odswiez(self):
        oproznij(self.lista)
        self.pola = {}
        odciski = self.sesja.odciski()
        if odciski is None:
            self.lista.addWidget(etykieta(T("Przelicz bryły, a zobaczysz, które wydruki nadal pasują do projektu."), "drugi", True))
            return
        pozycje = wydruki.stan(self.sesja.projekt, odciski)
        self.lista.addWidget(self._podsumowanie(pozycje))
        for q in pozycje:
            self._pozycja(q)
        self.lista.addLayout(poziom(guzik(T("Wszystkie wydrukowane"), lambda: self.sesja.oznacz_wydruki(list(odciski)), podpowiedz=podp("wydruki_wszystkie")),
                                    guzik(T("Wyczyść"), lambda: self.sesja.oznacz_wydruki([q.klucz for q in pozycje], False), podpowiedz=podp("wydruki_wyczysc"))))

    def _podsumowanie(self, pozycje):
        zmienione = sum(q.stan == wydruki.ZMIENIONA for q in pozycje)
        if zmienione:
            return Komunikat(self.styl, "ostrzezenie", T("Do ponownego wydruku: {0}. Pozostałe oznaczone części nadal pasują.").format(zmienione))
        if any(q.stan == wydruki.PASUJE for q in pozycje):
            return Komunikat(self.styl, "gotowe", T("Oznaczone wydruki pasują do obecnego projektu."))
        return etykieta(T("Zaznacz części, które już wydrukowałeś. Po każdej zmianie projektu program powie, które trzeba wydrukować od nowa."), "drugi", True)

    def _pozycja(self, q):
        nazwa = zs.nazwa_czesci(q.klucz, self.sesja.projekt)
        if q.stan == wydruki.ZMIENIONA:
            self.lista.addWidget(Komunikat(self.styl, "ostrzezenie", T("{0}: wydrukuj ponownie, {1}. Poprzedni wydruk: {2}.").format(nazwa, q.opis, q.data)))
        if q.stan == wydruki.ZBEDNA:
            self.lista.addWidget(Komunikat(self.styl, "informacja", f"{nazwa}: {q.opis}."))
            return
        pole = dymek(QtWidgets.QCheckBox(T("{0}: nowa wersja wydrukowana").format(nazwa) if q.stan == wydruki.ZMIENIONA else nazwa + (f", {q.data}" if q.data else "")), podp("wydruk_czesci"))
        pole.setChecked(q.stan == wydruki.PASUJE)
        pole.clicked.connect(lambda tak, k=q.klucz: self.sesja.oznacz_wydruki([k], tak))
        self.pola[q.klucz] = pole
        self.lista.addWidget(pole)
