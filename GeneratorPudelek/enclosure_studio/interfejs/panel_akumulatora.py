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
        self.w_pudelku, self.w_radiu = (self._strony(opcje) for opcje in (aku.STRONY, {k: aku.STRONY[k] for k in ("x-", "x+")}))
        self.opis = etykieta("", "trzeci", True)
        self.wynik = pion(odstep=4)
        self.szczegoly = QtWidgets.QWidget()
        self.szczegoly.setLayout(pion(etykieta(T("Akumulator wsuwasz"), "drugi"), self.w_pudelku, self.w_radiu, etykieta(T("Boki komory"), "drugi"), strona.wybor("aku_styl", aku.STYLE), self.wynik, odstep=6))
        self.setLayout(pion(self.opis,
                            self.rodzaj, self.szczegoly, guzik(T("Gotowe obudowy z akumulatorem…"), otworz_gotowe, podpowiedz=podp("gotowe_akumulatory")), odstep=6))

    def _strony(self, opcje):
        w = Wybor(opcje, next(iter(opcje)), 2, podpowiedz=podp("aku_strona"), opis=T("Strona, od której wsuwa się akumulator"))
        w.wybrano.connect(lambda s: self._zaloz(self.rodzaj.biezaca, s))
        return w

    @property
    def sciana(self):
        return self.w_radiu if self.sesja.radiowa else self.w_pudelku

    def _zaloz(self, klucz, sciana):
        self.sesja.zmien(lambda p: aku.zaloz(p, self.sesja.biblioteka, klucz or aku.BRAK, sciana or "y+"))

    def odswiez(self):
        projekt = self.sesja.projekt
        klucz = aku.rodzaj(projekt)
        self.opis.setText(T("Akumulator leży w tylnym narożu radiostacji, równo z bokiem, górą i tyłem. Obok powstaje skrzynka na złącza i radiator.") if self.sesja.radiowa
                          else T("Komora trafia pod dno i ma ten sam obrys co obudowa. Obudowa sama urośnie do wielkości akumulatora."))
        self.w_radiu.setVisible(self.sesja.radiowa)
        self.w_pudelku.setVisible(not self.sesja.radiowa)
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
