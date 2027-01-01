"""Wybór akumulatora na plecach obudowy, wspólny dla trybu prostego i zaawansowanego."""

from ..rdzen import akumulator as aku
from ..rdzen.podpowiedzi import tekst as podp
from .galeria import Galeria, na_tle, obrazek
from .kontrolki import Komunikat, Wybor, etykieta, guzik, oproznij, pion
from .qt import QtWidgets
from enclosure_studio.jezyk import T

OBRAZ = 96, 72
TLO_ZDJECIA = "#98A1AD"      # ciemna obudowa nie ginie wtedy na ciemnym kafelku


def zdjecie(styl, klucz, rozmiar):
    obraz = obrazek("akumulatory", klucz, *rozmiar)
    return obraz if styl.nazwa == "jasny" else na_tle(obraz, TLO_ZDJECIA)


class UstawieniaAkumulatora(QtWidgets.QWidget):
    def __init__(self, strona, otworz_gotowe):
        super().__init__()
        self.strona, self.sesja = strona, strona.sesja
        kafelki = {aku.BRAK: (zdjecie(strona.styl, aku.BRAK, OBRAZ), T("Bez akumulatora"), podp("aku_rodzaj"), "")}
        kafelki.update({k: (zdjecie(strona.styl, k, OBRAZ), nazwa, podp("aku_rodzaj"), T(wariant)) for k, (_, wariant, nazwa) in aku.RODZAJE.items()})
        self.rodzaj = Galeria(kafelki, 2)
        self.rodzaj.wybrano.connect(lambda k: self._zaloz(k, self.sciana.biezaca))
        self.sciana = Wybor(aku.STRONY, "y+", 2, podpowiedz=podp("aku_strona"), opis=T("Strona, od której wsuwa się akumulator"))
        self.sciana.wybrano.connect(lambda s: self._zaloz(self.rodzaj.biezaca, s))
        self.wynik = pion(odstep=4)
        self.szczegoly = QtWidgets.QWidget()
        self.szczegoly.setLayout(pion(etykieta(T("Akumulator wsuwasz"), "drugi"), self.sciana, etykieta(T("Boki komory"), "drugi"), strona.wybor("aku_styl", aku.STYLE), self.wynik, odstep=6))
        self.setLayout(pion(etykieta(T("Komora trafia pod dno i ma ten sam obrys co obudowa. Obudowa sama urośnie do wielkości akumulatora."), "trzeci", True),
                            self.rodzaj, self.szczegoly, guzik(T("Gotowe obudowy z akumulatorem…"), otworz_gotowe, podpowiedz=podp("gotowe_akumulatory")), odstep=6))

    def _zaloz(self, klucz, sciana):
        self.sesja.zmien(lambda p: aku.zaloz(p, self.sesja.biblioteka, klucz or aku.BRAK, sciana or "y+"))

    def odswiez(self):
        projekt = self.sesja.projekt
        klucz = aku.rodzaj(projekt)
        self.rodzaj.ustaw(klucz)
        self.szczegoly.setVisible(klucz != aku.BRAK)
        oproznij(self.wynik)
        if klucz == aku.BRAK:
            return
        self.sciana.ustaw(aku.strona(projekt))
        element = aku.element(projekt)["id"]
        for u in (self.sesja.raport.bledy if self.sesja.raport else []):
            if u.element == element:
                self.wynik.addWidget(Komunikat(self.strona.styl, "blad", u.tresc))
        self.wynik.addWidget(Komunikat(self.strona.styl, "ostrzezenie", T("Komory nikt jeszcze nie wydrukował. Zacznij od kasety ze wsuwkami i przymierz ją do akumulatora.")))
