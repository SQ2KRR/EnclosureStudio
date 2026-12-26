"""Okna dialogowe: eksport i próbniki."""

import os

import FreeCAD as App
import Mesh

from ..bryly import probniki
from ..dokument import eksport, srodowisko
from .kontrolki import Komunikat, etykieta, guzik, pion, poziom
from .qt import QtWidgets


class OknoEksportu(QtWidgets.QDialog):
    def __init__(self, sesja, styl, rodzic):
        super().__init__(rodzic)
        self.sesja, self.styl = sesja, styl
        self.setWindowTitle("Eksport obudowy")
        self.setMinimumWidth(520)
        self.formaty = {k: QtWidgets.QCheckBox(v) for k, v in eksport.FORMATY.items()}
        ostatnie = srodowisko.ustawienia().GetString("FormatyEksportu", "step,stl,3mf").split(",")
        for k, c in self.formaty.items():
            c.setChecked(k in ostatnie)
        self.formaty["dxf"].setEnabled(any(k.startswith(("uszczelka", "szybka")) for k in sesja.zespol.czesci))
        ostatni = srodowisko.ustawienia().GetString("KatalogEksportu", os.path.expanduser("~"))
        self.katalog = QtWidgets.QLineEdit(ostatni)
        r = sesja.zespol.raport
        uklad = pion(etykieta("Każda część trafia do osobnego pliku, ułożona do druku. STEP zachowuje położenie w złożeniu.", "drugi", True), odstep=8, margines=14)
        for c in self.formaty.values():
            uklad.addWidget(c)
        uklad.addLayout(poziom(self.katalog, guzik("Wybierz…", self._wybierz)))
        if sesja.zespol.faktury:
            uklad.addWidget(Komunikat(styl, "informacja", "Faktury są w plikach STL i 3MF. STEP zawiera gładką bryłę, bo relief z tysięcy ścian byłby nie do edycji."))
        uklad.addWidget(self._stan(r))
        self.koncowy = guzik("Eksport końcowy", lambda: self._zapisz(True), "glowny" if r.mozna_zakonczyc else "")
        self.koncowy.setEnabled(r.mozna_zakonczyc)
        uklad.addLayout(poziom(guzik("Zamknij", self.reject), None, guzik("Eksport próbny", lambda: self._zapisz(False), "" if r.mozna_zakonczyc else "glowny"), self.koncowy))
        self.wynik = pion()
        uklad.addLayout(self.wynik)
        self.setLayout(uklad)
        self.adjustSize()

    def _stan(self, r):
        if r.bledy:
            return Komunikat(self.styl, "blad", f"Obudowa ma błędy ({len(r.bledy)}), więc da się zapisać tylko wersję próbną. Pierwszy: {r.bledy[0].tresc}")
        if r.niepotwierdzone:
            return Komunikat(self.styl, "ostrzezenie", f"Do potwierdzenia zostały wymiary: {len(r.niepotwierdzone)}. Do tego czasu pliki mają dopisek PROBNY.")
        return Komunikat(self.styl, "gotowe", "Wszystkie wymiary potwierdzone, brak zderzeń.")

    def _wybierz(self):
        k = QtWidgets.QFileDialog.getExistingDirectory(self, "Katalog eksportu", self.katalog.text())
        if k:
            self.katalog.setText(k)

    def _zapisz(self, koncowy):
        formaty = [k for k, c in self.formaty.items() if c.isChecked() and c.isEnabled()]
        katalog = self.katalog.text().strip()
        try:
            pliki = eksport.eksportuj(self.sesja.zastosowany, self.sesja.zespol, katalog, formaty, koncowy)
        except (OSError, RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", f"Nie zapisano: {blad}"))
            return
        srodowisko.ustawienia().SetString("KatalogEksportu", katalog)
        srodowisko.ustawienia().SetString("FormatyEksportu", ",".join(formaty))
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", f"Zapisano pliki: {len(pliki)}, w katalogu {katalog}"))


class OknoProbnikow(QtWidgets.QDialog):
    """Wstawia próbnik do osobnego dokumentu, żeby nie zaśmiecać projektu."""

    def __init__(self, projekt, zespol, styl, rodzic):
        super().__init__(rodzic)
        self.projekt, self.zespol, self.styl = projekt, zespol, styl
        self.setWindowTitle("Próbniki")
        self.setMinimumWidth(420)
        uklad = pion(etykieta("Wydrukuj próbnik z tego samego materiału co obudowę. Dobraną wartość wpisz w zakładce Obudowa, w sekcji „Drukarka i materiał”. "
                              "Wieża faktur stoi na stole tak, jak ścianki korpusu; kawałek pokrywy postaw na krawędzi.", "drugi", True), odstep=6, margines=14)
        for rodzaj, opis in probniki.RODZAJE.items():
            g = guzik(opis, lambda r=rodzaj: self._zrob(r))
            g.setEnabled(zespol is not None or rodzaj not in ("pokrywa", "zlacza"))
            if not g.isEnabled():
                g.setToolTip("Najpierw przelicz obudowę")
            uklad.addWidget(g)
        self.wynik = pion()
        uklad.addLayout(self.wynik)
        uklad.addLayout(poziom(None, guzik("Zamknij", self.accept)))
        self.setLayout(uklad)

    def _zrob(self, rodzaj):
        try:
            wstaw_probnik(rodzaj, self.projekt, self.zespol)
        except (RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", str(blad)))
            return
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", f"Dodano do dokumentu „Próbniki”: {probniki.RODZAJE[rodzaj]}"))


def _geometria(o):
    return getattr(o, "Shape", None) or getattr(o, "Mesh", None)


def wstaw_probnik(rodzaj, projekt, zespol=None):
    czesci = probniki.zbuduj(rodzaj, projekt, zespol)
    poprzedni = App.ActiveDocument
    doc = next((d for d in App.listDocuments().values() if d.Label == "Próbniki"), None) or App.newDocument("Probniki")
    doc.Label = "Próbniki"
    odstep = max([_geometria(o).BoundBox.YMax for o in doc.Objects if _geometria(o)] + [0]) + 10
    for nazwa, bryla in czesci:
        siatka = isinstance(bryla, Mesh.Mesh)
        o = doc.addObject("Mesh::Feature" if siatka else "Part::Feature", "Probnik")
        o.Label = nazwa
        b = bryla.BoundBox
        bryla = bryla.copy()
        bryla.translate(-b.XMin, odstep - b.YMin, -b.ZMin) if siatka else bryla.translate(App.Vector(-b.XMin, odstep - b.YMin, -b.ZMin))
        setattr(o, "Mesh" if siatka else "Shape", bryla)
        odstep = bryla.BoundBox.YMax + 10
    doc.recompute()
    if poprzedni:
        App.setActiveDocument(poprzedni.Name)
    return doc
