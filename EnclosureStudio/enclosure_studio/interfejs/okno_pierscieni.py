"""Generator uszczelek pod okrągłe złącza panelowe: SMA, RP-SMA, N, BNC i dowolne inne."""

import os

import FreeCAD as App
import FreeCADGui as Gui

from ..dokument import eksport, srodowisko, uszczelka_obiekt as uo
from ..rdzen import podpowiedzi
from ..rdzen import uszczelka_zlacza as uz
from ..rdzen.walidacja import po_polsku
from .kontrolki import Komunikat, PoleParametru, Wybor, etykieta, guzik, oproznij, pion, pl, poziom
from .okno_uszczelki import Okno
from .qt import QtWidgets

WLASNA = "wlasna"
NAJWIECEJ_SZTUK = 30


class OknoPierscieni(Okno):
    def __init__(self, styl, rodzic, klucz="sma"):
        super().__init__(styl, rodzic, "Uszczelka złącza panelowego")
        uklad = pion(odstep=6, margines=14)
        uklad.addWidget(etykieta("Pierścień TPU na gwint gniazda. Wkładasz go od środka obudowy, między kołnierz a ściankę.", "drugi", True))
        self.rodzaj = Wybor({**{k: v[0] for k, v in uz.GOTOWE.items()}, WLASNA: "Własna"}, klucz, 5)
        self.rodzaj.wybrano.connect(self._wybrano)
        uklad.addWidget(self.rodzaj)
        self.gwint = self._pole(uklad, "Gwint złącza", uz.GOTOWE[klucz][1], 2.0, 60.0, self._z_gwintu)
        opisy = (("wew", "Średnica wewnętrzna"), ("zew", "Średnica zewnętrzna"), ("gr", "Grubość"))
        q = uz.gotowy(klucz)
        self.pola = {k: self._pole(uklad, opis, getattr(q, k), *uz.ZAKRESY[k], self._policz, podpowiedzi.tekst(f"pierscien_{k}")) for k, opis in opisy}
        self.sztuk = PoleParametru(styl, "Ile sztuk na stole", "", 1, NAJWIECEJ_SZTUK, 4, suwak=False)
        self.sztuk.pole.setDecimals(0)
        self.sztuk.pole.setSingleStep(1)
        uklad.addWidget(self.sztuk)
        self.wynik = pion(odstep=4)
        uklad.addLayout(self.wynik)
        self.zapis = guzik("Zapisz 3MF…", self._zapisz)
        uklad.addLayout(poziom(None, guzik("Zamknij", self.reject), self.zapis, guzik("Utwórz w dokumencie", self._utworz, "glowny")))
        self.setLayout(uklad)
        self._policz()

    def _pole(self, uklad, opis, wartosc, od, do, akcja, podpowiedz=""):
        pole = PoleParametru(self.styl, opis, "mm", od, do, wartosc, podpowiedz, suwak=False)
        pole.zmieniono.connect(lambda *_: akcja())
        uklad.addWidget(pole)
        return pole

    @property
    def klucz(self):
        return next(k for k, g in self.rodzaj.przyciski.items() if g.isChecked())

    def pierscien(self):
        return uz.Pierscien(*(self.pola[k].pole.value() for k in ("wew", "zew", "gr")))

    def _wybrano(self, klucz):
        if klucz != WLASNA:
            self.gwint.ustaw(uz.GOTOWE[klucz][1])
            self._ustaw(uz.gotowy(klucz))
        self._policz()

    def _z_gwintu(self):
        """Nowy gwint oznacza inne złącze: otwór i obwód idą za nim, grubość zostaje."""
        self.rodzaj.ustaw(WLASNA)
        self._ustaw(uz.na_gwint(self.gwint.pole.value(), gr=self.pola["gr"].pole.value()))
        self._policz()

    def _ustaw(self, q):
        for k, pole in self.pola.items():
            pole.ustaw(getattr(q, k))

    def _policz(self):
        oproznij(self.wynik)
        q, gwint = self.pierscien(), self.gwint.pole.value()
        self.wynik.addWidget(etykieta(f"Szerokość pierścienia {pl(q.szerokosc)} mm. Po dociśnięciu o {uz.SCISK:.0f}% ma {pl(q.po_dociskach, 2)} mm. "
                                      f"Gwint obciska o {pl(100 * (1 - q.wew / gwint))}%.", "drugi", True))
        if self.klucz not in ("sma", "rp_sma", "bnc", "n"):
            self.wynik.addWidget(etykieta("Kołnierze tych złączy różnią się między producentami. Zmierz swój i ustaw średnicę zewnętrzną większą od niego.", "trzeci", True))
        lista = list(uz.uwagi(q, gwint))
        for poziom_, tresc in lista:
            self.wynik.addWidget(Komunikat(self.styl, poziom_, po_polsku(tresc)))
        self.zapis.setEnabled(q.szerokosc > 0.4)

    def _nazwa(self):
        q = self.pierscien()
        zlacze = uz.GOTOWE[self.klucz][0] if self.klucz != WLASNA else "wlasna"
        return f"Uszczelka {zlacze} {pl(q.wew)}x{pl(q.zew)}x{pl(q.gr)}"

    def _zapisz(self):
        start = os.path.join(srodowisko.katalog_eksportu(), eksport.bezpieczna_nazwa(self._nazwa()) + ".3mf")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Zapisz uszczelkę", start, "3MF (*.3mf);;STL (*.stl);;STEP (*.step)")
        if plik:
            srodowisko.zapamietaj_katalog_eksportu(os.path.dirname(plik))
            self.zapisz_w(plik)

    def zapisz_w(self, plik):
        try:
            zapisany = eksport.zapisz_pierscienie(self.pierscien(), int(self.sztuk.pole.value()), plik)
        except (OSError, RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", f"Nie zapisano: {blad}"))
            return None
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", f"Zapisano: {zapisany}"))
        return zapisany

    def _utworz(self):
        try:
            uo.utworz_pierscien(App.ActiveDocument or App.newDocument("Uszczelka"), self.pierscien(), int(self.sztuk.pole.value()), self._nazwa())
        except (RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", str(blad)))
            return
        Gui.SendMsgToActiveView("ViewFit")
        self.accept()
