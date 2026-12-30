"""Generator uszczelki niezależnej od obudowy."""

import FreeCAD as App
import FreeCADGui as Gui

from ..dokument import uszczelka_obiekt as uo
from ..rdzen import uszczelka as obl
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Komunikat, Lista, PoleParametru, Wybor, dymek, etykieta, guzik, oproznij, pion, pl, poziom
from .panel_elementu import wiersz
from .qt import QtCore, QtWidgets
from enclosure_studio.jezyk import T


def zaznaczony_szkic():
    """Zaznaczony obiekt z dokładnie jednym zamkniętym konturem albo None."""
    for o in Gui.Selection.getSelection():
        s = getattr(o, "Shape", None)
        if s is not None and not s.Faces and len([w for w in s.Wires if w.isClosed()]) == 1:
            return o
    return None


class Okno(QtWidgets.QDialog):
    """Okno z zawijanym tekstem, które samo rośnie do potrzebnej wysokości."""

    def __init__(self, styl, rodzic, tytul):
        super().__init__(rodzic)
        self.styl = styl
        self.setWindowTitle(tytul)
        self.setMinimumWidth(420)
        self.setStyleSheet(styl.arkusz())

    def showEvent(self, zdarzenie):
        super().showEvent(zdarzenie)
        self._dopasuj_wysokosc()

    def event(self, zdarzenie):
        """Komunikaty przybywają też w otwartym oknie, a każda zmiana układu przychodzi jako LayoutRequest."""
        wynik = super().event(zdarzenie)
        if zdarzenie.type() == QtCore.QEvent.LayoutRequest and self.isVisible():
            self._dopasuj_wysokosc()
        return wynik

    def _dopasuj_wysokosc(self):
        """Qt nie dolicza zawiniętych wierszy tekstu, a adjustSize obcina okno do 2/3 ekranu: przyciski nachodziły na siebie."""
        self.setMinimumHeight(self.layout().totalHeightForWidth(self.width()))


class OknoUszczelki(Okno):
    POLA = (("Dlugosc", T("Długość osi"), 10, 400, 80), ("Szerokosc", T("Szerokość osi"), 10, 400, 50), ("Promien", T("Promień naroży"), 0, 100, 6),
            ("SzerokoscPrzekroju", T("Szerokość przekroju"), 1, 10, 2.4), ("WysokoscPrzekroju", T("Wysokość przekroju"), 0.6, 10, 2.5))
    PODPOWIEDZI = {"SzerokoscPrzekroju": "uszczelka_szer", "WysokoscPrzekroju": "uszczelka_wys", "Scisk": "uszczelka_scisk", "WypelnienieRowka": "uszczelka_wypelnienie_rowka", "UdzialMaterialu": "uszczelka_gestosc"}
    PROCENTY = (("Scisk", T("Nominalny ścisk"), 5, 40, 20), ("WypelnienieRowka", T("Wypełnienie rowka"), 70, 98, 90), ("UdzialMaterialu", T("Udział materiału"), 15, 100, 40))

    def __init__(self, styl, rodzic):
        super().__init__(styl, rodzic, T("Uszczelka TPU"))
        self.szkic = zaznaczony_szkic()
        self.pola, uklad = {}, pion(odstep=6, margines=14)
        zrodlo = T("Kontur ze szkicu: {0}").format(self.szkic.Label) if self.szkic else T("Kontur prostokątny. Żeby użyć własnego, zaznacz najpierw zamknięty szkic.")
        uklad.addWidget(etykieta(zrodlo, "drugi", True))
        self.przekroj = Wybor(obl.PRZEKROJE, "prostokatny", 2, podpowiedz=podp("uszczelka_przekroj"))
        self.przekroj.wybrano.connect(self._policz)
        uklad.addWidget(self.przekroj)
        for (nazwa, opis, od, do, w), jednostka in [(q, "mm") for q in self.POLA] + [(q, "%") for q in self.PROCENTY]:
            pole = PoleParametru(styl, opis, jednostka, od, do, w, podp(self.PODPOWIEDZI.get(nazwa, "kontur_uszczelki")))
            pole.zmieniono.connect(self._policz)
            pole.setVisible(not (self.szkic and nazwa in ("Dlugosc", "Szerokosc", "Promien")))
            self.pola[nazwa] = pole
            uklad.addWidget(pole)
        self.material = Lista({k: v[0] for k, v in obl.MATERIALY.items()}, "tpu95a")
        self.material.wybrano.connect(self._policz)
        self.rowek = dymek(QtWidgets.QCheckBox(T("Dodaj też bryłę rowka do wycięcia")), podp("rowek_do_wyciecia"))
        self.rowek.setChecked(True)
        self.wynik = pion(odstep=4)
        uklad.addLayout(wiersz(T("Materiał"), self.material, "material_uszczelki"))
        uklad.addWidget(self.rowek)
        uklad.addLayout(self.wynik)
        uklad.addLayout(poziom(None, guzik(T("Zamknij"), self.reject, podpowiedz=podp("zamknij_okno")), guzik(T("Utwórz uszczelkę"), self._utworz, "glowny", podp("utworz_uszczelke"))))
        self.setLayout(uklad)
        self._policz()

    def _w(self, nazwa):
        return self.pola[nazwa].pole.value()

    def _policz(self, *_):
        oproznij(self.wynik)
        rodzaj = next(k for k, g in self.przekroj.przyciski.items() if g.isChecked())
        r = obl.rowek(rodzaj, self._w("SzerokoscPrzekroju"), self._w("WysokoscPrzekroju"), self._w("Scisk"), self._w("WypelnienieRowka"))
        q = obl.nacisk_liniowy(rodzaj, self._w("SzerokoscPrzekroju"), self._w("WysokoscPrzekroju"), self._w("Scisk"), self.material.currentData(), self._w("UdzialMaterialu"))
        rowek = T("Rowek {0} × {1} mm.").format(pl(r.szerokosc, 2), pl(r.glebokosc, 2)) if r.glebokosc else T("Bez rowka.")
        tekst = T("Po ścisku {0} mm. {1} Docisk ok. {2} N/mm (szacunek).").format(pl(r.wysokosc_po, 2), rowek, pl(q, 1))
        self.wynik.addWidget(etykieta(tekst, "drugi", True))
        if not self.szkic and self._w("Promien") < self._w("SzerokoscPrzekroju"):
            self.wynik.addWidget(Komunikat(self.styl, "ostrzezenie", T("Promień naroży mniejszy od szerokości uszczelki: naroże się pofałduje.")))

    def _utworz(self):
        doc = App.ActiveDocument or App.newDocument(T("Uszczelka"))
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
