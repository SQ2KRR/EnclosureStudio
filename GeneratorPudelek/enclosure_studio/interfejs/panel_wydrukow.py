"""Sekcja „Wydrukowane części”: co już leży na biurku i czy po zmianach nadal pasuje."""

from ..bryly import zespol as zs
from ..rdzen import wydruki
from ..rdzen.podpowiedzi import tekst as T
from .kontrolki import Komunikat, Sekcja, dymek, etykieta, guzik, oproznij, pion, poziom
from .qt import QtWidgets

POZIOMY = {wydruki.PASUJE: "gotowe", wydruki.ZMIENIONA: "ostrzezenie", wydruki.NIEWYDRUKOWANA: "informacja", wydruki.ZBEDNA: "informacja"}


class SekcjaWydrukow(Sekcja):
    def __init__(self, sesja, styl):
        super().__init__("Wydrukowane części", False)
        self.sesja, self.styl, self.pola = sesja, styl, {}
        self.lista = pion(odstep=4)
        self.dodaj(self.lista)
        self.odswiez()

    def odswiez(self):
        oproznij(self.lista)
        self.pola = {}
        odciski = self.sesja.odciski()
        if odciski is None:
            self.lista.addWidget(etykieta("Przelicz bryły, a zobaczysz, które wydruki nadal pasują do projektu.", "drugi", True))
            return
        pozycje = wydruki.stan(self.sesja.projekt, odciski)
        self.lista.addWidget(self._podsumowanie(pozycje))
        for q in pozycje:
            self._pozycja(q)
        self.lista.addLayout(poziom(guzik("Wszystkie wydrukowane", lambda: self.sesja.oznacz_wydruki(list(odciski)), podpowiedz=T("wydruki_wszystkie")),
                                    guzik("Wyczyść", lambda: self.sesja.oznacz_wydruki([q.klucz for q in pozycje], False), podpowiedz=T("wydruki_wyczysc"))))

    def _podsumowanie(self, pozycje):
        zmienione = sum(q.stan == wydruki.ZMIENIONA for q in pozycje)
        if zmienione:
            return Komunikat(self.styl, "ostrzezenie", f"Do ponownego wydruku: {zmienione}. Pozostałe oznaczone części nadal pasują.")
        if any(q.stan == wydruki.PASUJE for q in pozycje):
            return Komunikat(self.styl, "gotowe", "Oznaczone wydruki pasują do obecnego projektu.")
        return etykieta("Zaznacz części, które już wydrukowałeś. Po każdej zmianie projektu program powie, które trzeba wydrukować od nowa.", "drugi", True)

    def _pozycja(self, q):
        nazwa = zs.nazwa_czesci(q.klucz, self.sesja.projekt)
        if q.stan == wydruki.ZMIENIONA:
            self.lista.addWidget(Komunikat(self.styl, "ostrzezenie", f"{nazwa}: wydrukuj ponownie, {q.opis}. Poprzedni wydruk: {q.data}."))
        if q.stan == wydruki.ZBEDNA:
            self.lista.addWidget(Komunikat(self.styl, "informacja", f"{nazwa}: {q.opis}."))
            return
        pole = dymek(QtWidgets.QCheckBox(f"{nazwa}: nowa wersja wydrukowana" if q.stan == wydruki.ZMIENIONA else nazwa + (f", {q.data}" if q.data else "")), T("wydruk_czesci"))
        pole.setChecked(q.stan == wydruki.PASUJE)
        pole.clicked.connect(lambda tak, k=q.klucz: self.sesja.oznacz_wydruki([k], tak))
        self.pola[q.klucz] = pole
        self.lista.addWidget(pole)
