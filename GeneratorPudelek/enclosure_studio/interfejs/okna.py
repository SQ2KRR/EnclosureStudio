"""Okna dialogowe: eksport i próbniki."""

import FreeCAD as App
import Mesh

from ..bryly import probniki
from ..bryly.prymitywy import granice
from ..dokument import eksport, srodowisko
from ..rdzen import wydruki
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Komunikat, dymek, etykieta, guzik, pion, poziom
from .qt import QtWidgets
from enclosure_studio.jezyk import T


DOKUMENT_PROBNIKOW = T("Próbniki")


class OknoEksportu(QtWidgets.QDialog):
    def __init__(self, sesja, styl, rodzic):
        super().__init__(rodzic)
        self.sesja, self.styl = sesja, styl
        self.setWindowTitle(T("Eksport obudowy"))
        self.setMinimumWidth(520)
        self.formaty = {k: dymek(QtWidgets.QCheckBox(v), podp(f"format_{k}")) for k, v in eksport.FORMATY.items()}
        ostatnie = srodowisko.ustawienia().GetString("FormatyEksportu", "step,stl,3mf").split(",")
        for k, c in self.formaty.items():
            c.setChecked(k in ostatnie)
        self.formaty["dxf"].setEnabled(any(k.startswith(("uszczelka", "szybka")) for k in sesja.zespol.czesci))
        self.katalog = dymek(QtWidgets.QLineEdit(srodowisko.katalog_eksportu()), podp("katalog_eksportu"))
        r = sesja.zespol.raport
        uklad = pion(etykieta(T("Każda część trafia do osobnego pliku, ułożona do druku. STEP zachowuje położenie w złożeniu."), "drugi", True), odstep=8, margines=14)
        for c in self.formaty.values():
            uklad.addWidget(c)
        self.tylko_nowe = dymek(QtWidgets.QCheckBox(T("Tylko części, których aktualnego wydruku jeszcze nie ma")), podp("eksport_tylko_nowe"))
        self.tylko_nowe.setVisible(bool(sesja.projekt.get("wydruki")))
        uklad.addWidget(self.tylko_nowe)
        uklad.addLayout(poziom(self.katalog, guzik(T("Wybierz…"), self._wybierz, podpowiedz=podp("wybierz_katalog"))))
        if sesja.zespol.faktury:
            uklad.addWidget(Komunikat(styl, "informacja", T("Faktury są w plikach STL i 3MF. STEP zawiera gładką bryłę, bo relief z tysięcy ścian byłby nie do edycji.")))
        uklad.addWidget(self._stan(r))
        self.koncowy = guzik(T("Eksport końcowy"), lambda: self._zapisz(True), "glowny" if r.mozna_zakonczyc else "", podp("eksport_koncowy"))
        self.koncowy.setEnabled(r.mozna_zakonczyc)
        uklad.addLayout(poziom(guzik(T("Zamknij"), self.reject, podpowiedz=podp("zamknij_okno")), None, guzik(T("Eksport próbny"), lambda: self._zapisz(False), "" if r.mozna_zakonczyc else "glowny", podp("eksport_probny")), self.koncowy))
        self.wynik = pion()
        uklad.addLayout(self.wynik)
        self.setLayout(uklad)
        self.adjustSize()

    def _stan(self, r):
        if r.bledy:
            return Komunikat(self.styl, "blad", T("Obudowa ma błędy ({0}), więc da się zapisać tylko wersję próbną. Pierwszy: {1}").format(len(r.bledy), r.bledy[0].tresc))
        if r.niepotwierdzone:
            return Komunikat(self.styl, "ostrzezenie", T("Do potwierdzenia zostały wymiary: {0}. Do tego czasu pliki mają dopisek PROBNY.").format(len(r.niepotwierdzone)))
        return Komunikat(self.styl, "gotowe", T("Wszystkie wymiary potwierdzone, brak zderzeń."))

    def _wybierz(self):
        k = QtWidgets.QFileDialog.getExistingDirectory(self, T("Katalog eksportu"), self.katalog.text())
        if k:
            self.katalog.setText(k)

    def _klucze(self):
        """Części do zapisania; None oznacza wszystkie."""
        odciski = self.sesja.odciski() if self.tylko_nowe.isChecked() else None
        return None if odciski is None else wydruki.do_druku(self.sesja.projekt, odciski)

    def _zapisz(self, koncowy):
        formaty = [k for k, c in self.formaty.items() if c.isChecked() and c.isEnabled()]
        katalog = self.katalog.text().strip()
        try:
            pliki = eksport.eksportuj(self.sesja.zastosowany, self.sesja.zespol, katalog, formaty, koncowy, self._klucze())
        except (OSError, RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", T("Nie zapisano: {0}").format(blad)))
            return
        srodowisko.zapamietaj_katalog_eksportu(katalog)
        srodowisko.ustawienia().SetString("FormatyEksportu", ",".join(formaty))
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", T("Zapisano pliki: {0}, w katalogu {1}").format(len(pliki), katalog)))
        zle = eksport.nieszczelne(pliki)
        if zle:
            self.wynik.addWidget(Komunikat(self.styl, "ostrzezenie", T("Te siatki mają szczeliny: {0}. Przed drukiem obejrzyj warstwy w slicerze albo użyj pliku STEP.").format(', '.join(zle))))


class OknoProbnikow(QtWidgets.QDialog):
    """Wstawia próbnik do osobnego dokumentu, żeby nie zaśmiecać projektu."""

    def __init__(self, projekt, zespol, styl, rodzic):
        super().__init__(rodzic)
        self.projekt, self.zespol, self.styl = projekt, zespol, styl
        self.setWindowTitle(T("Próbniki"))
        self.setMinimumWidth(420)
        uklad = pion(etykieta(T("Wydrukuj próbnik z tego samego materiału co obudowę. Dobraną wartość wpisz w zakładce Obudowa, w sekcji „Drukarka i materiał”. "
                              "Wieża faktur stoi na stole tak, jak ścianki korpusu; kawałek pokrywy postaw na krawędzi."), "drugi", True), odstep=6, margines=14)
        for rodzaj, opis in probniki.RODZAJE.items():
            g = guzik(opis, lambda r=rodzaj: self._zrob(r), podpowiedz=podp("probnik"))
            g.setEnabled(zespol is not None or rodzaj not in ("pokrywa", "zlacza"))
            if not g.isEnabled():
                dymek(g, T("Najpierw przelicz obudowę: ten próbnik to wycinek jej prawdziwej bryły."))
            uklad.addWidget(g)
        self.wynik = pion()
        uklad.addLayout(self.wynik)
        uklad.addLayout(poziom(None, guzik(T("Zamknij"), self.accept, podpowiedz=podp("zamknij_okno"))))
        self.setLayout(uklad)

    def _zrob(self, rodzaj):
        try:
            wstaw_probnik(rodzaj, self.projekt, self.zespol)
        except (RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", str(blad)))
            return
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", T("Dodano do dokumentu „Próbniki”: {0}").format(probniki.RODZAJE[rodzaj])))


def _geometria(o):
    return getattr(o, "Shape", None) or getattr(o, "Mesh", None)


def wstaw_probnik(rodzaj, projekt, zespol=None):
    czesci = probniki.zbuduj(rodzaj, projekt, zespol)
    poprzedni = App.ActiveDocument
    doc = next((d for d in App.listDocuments().values() if d.Label == DOKUMENT_PROBNIKOW), None) or App.newDocument("Probniki")
    doc.Label = DOKUMENT_PROBNIKOW
    odstep = max([_geometria(o).BoundBox.YMax for o in doc.Objects if _geometria(o)] + [0]) + 10
    for nazwa, bryla in czesci:
        siatka = isinstance(bryla, Mesh.Mesh)
        o = doc.addObject("Mesh::Feature" if siatka else "Part::Feature", "Probnik")
        o.Label = nazwa
        b = bryla.BoundBox if siatka else granice(bryla)
        bryla = bryla.copy()
        bryla.translate(-b.XMin, odstep - b.YMin, -b.ZMin) if siatka else bryla.translate(App.Vector(-b.XMin, odstep - b.YMin, -b.ZMin))
        setattr(o, "Mesh" if siatka else "Shape", bryla)
        odstep += b.YLength + 10
    doc.recompute()
    if poprzedni:
        App.setActiveDocument(poprzedni.Name)
    return doc
