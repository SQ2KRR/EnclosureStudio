"""Generator uszczelki niezależnej od obudowy."""

import FreeCAD as App
import FreeCADGui as Gui

from ..dokument import uszczelka_obiekt as uo
from ..rdzen import uszczelka as obl
from .kontrolki import Komunikat, Lista, PoleParametru, Wybor, etykieta, guzik, oproznij, pion, pl, poziom
from .panel_elementu import wiersz
from .qt import QtWidgets


def zaznaczony_szkic():
    """Zaznaczony obiekt z dokładnie jednym zamkniętym konturem albo None."""
    for o in Gui.Selection.getSelection():
        s = getattr(o, "Shape", None)
        if s is not None and not s.Faces and len([w for w in s.Wires if w.isClosed()]) == 1:
            return o
    return None


class OknoUszczelki(QtWidgets.QDialog):
    POLA = (("Dlugosc", "Długość osi", 10, 400, 80), ("Szerokosc", "Szerokość osi", 10, 400, 50), ("Promien", "Promień naroży", 0, 100, 6),
            ("SzerokoscPrzekroju", "Szerokość przekroju", 1, 10, 2.4), ("WysokoscPrzekroju", "Wysokość przekroju", 0.6, 10, 2.5))
    PROCENTY = (("Scisk", "Nominalny ścisk", 5, 40, 20), ("WypelnienieRowka", "Wypełnienie rowka", 70, 98, 90), ("UdzialMaterialu", "Udział materiału", 15, 100, 40))

    def __init__(self, styl, rodzic):
        super().__init__(rodzic)
        self.styl, self.szkic = styl, zaznaczony_szkic()
        self.setWindowTitle("Uszczelka TPU")
        self.setMinimumWidth(420)
        self.setStyleSheet(styl.arkusz())
        self.pola, uklad = {}, pion(odstep=6, margines=14)
        zrodlo = f"Kontur ze szkicu: {self.szkic.Label}" if self.szkic else "Kontur prostokątny. Żeby użyć własnego, zaznacz najpierw zamknięty szkic."
        uklad.addWidget(etykieta(zrodlo, "drugi", True))
        self.przekroj = Wybor(obl.PRZEKROJE, "prostokatny", 2)
        self.przekroj.wybrano.connect(self._policz)
        uklad.addWidget(self.przekroj)
        for (nazwa, opis, od, do, w), jednostka in [(q, "mm") for q in self.POLA] + [(q, "%") for q in self.PROCENTY]:
            pole = PoleParametru(styl, opis, jednostka, od, do, w)
            pole.zmieniono.connect(self._policz)
            pole.setVisible(not (self.szkic and nazwa in ("Dlugosc", "Szerokosc", "Promien")))
            self.pola[nazwa] = pole
            uklad.addWidget(pole)
        self.material = Lista({k: v[0] for k, v in obl.MATERIALY.items()}, "tpu95a")
        self.material.wybrano.connect(self._policz)
        self.rowek = QtWidgets.QCheckBox("Dodaj też bryłę rowka do wycięcia")
        self.rowek.setChecked(True)
        self.wynik = pion(odstep=4)
        uklad.addLayout(wiersz("Materiał", self.material))
        uklad.addWidget(self.rowek)
        uklad.addLayout(self.wynik)
        uklad.addLayout(poziom(None, guzik("Zamknij", self.reject), guzik("Utwórz uszczelkę", self._utworz, "glowny")))
        self.setLayout(uklad)
        self._policz()

    def showEvent(self, zdarzenie):
        """Qt nie dolicza zawiniętych wierszy tekstu, a adjustSize obcina okno do 2/3 ekranu: przyciski nachodziły na siebie."""
        super().showEvent(zdarzenie)
        self.setMinimumHeight(self.layout().totalHeightForWidth(self.width()))

    def _w(self, nazwa):
        return self.pola[nazwa].pole.value()

    def _policz(self, *_):
        oproznij(self.wynik)
        rodzaj = next(k for k, g in self.przekroj.przyciski.items() if g.isChecked())
        r = obl.rowek(rodzaj, self._w("SzerokoscPrzekroju"), self._w("WysokoscPrzekroju"), self._w("Scisk"), self._w("WypelnienieRowka"))
        q = obl.nacisk_liniowy(rodzaj, self._w("SzerokoscPrzekroju"), self._w("WysokoscPrzekroju"), self._w("Scisk"), self.material.currentData(), self._w("UdzialMaterialu"))
        rowek = f"Rowek {pl(r.szerokosc, 2)} × {pl(r.glebokosc, 2)} mm." if r.glebokosc else "Bez rowka."
        tekst = f"Po ścisku {pl(r.wysokosc_po, 2)} mm. {rowek} Docisk ok. {pl(q, 1)} N/mm (szacunek)."
        self.wynik.addWidget(etykieta(tekst, "drugi", True))
        if not self.szkic and self._w("Promien") < self._w("SzerokoscPrzekroju"):
            self.wynik.addWidget(Komunikat(self.styl, "ostrzezenie", "Promień naroży mniejszy od szerokości uszczelki: naroże się pofałduje."))

    def _utworz(self):
        doc = App.ActiveDocument or App.newDocument("Uszczelka")
        wartosci = {n: p.pole.value() for n, p in self.pola.items()}
        wartosci["Przekroj"] = next(g.text() for g in self.przekroj.przyciski.values() if g.isChecked())
        wartosci["Material"] = self.material.currentText()
        try:
            uo.utworz(doc, self.szkic, self.rowek.isChecked(), **wartosci)
        except (RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", str(blad)))
            return
        Gui.SendMsgToActiveView("ViewFit")
        self.accept()
