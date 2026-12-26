"""Główne okno edytora: plansza jako karta obok widoku 3D i panel po prawej stronie."""

import os

import FreeCAD as App
import FreeCADGui as Gui

from .. import WERSJA, sciezka
from ..dokument import eksport, srodowisko, szablony, zapis
from ..rdzen import biblioteka as bib
from . import okna
from .biblioteka_panel import OknoWymiarow, PanelBiblioteki
from .kontrolki import Komunikat, Wybor, etykieta, guzik, linia, oproznij, pion, pl, poziom
from .okno_pierscieni import OknoPierscieni
from .okno_uszczelki import OknoUszczelki
from .panel_elementu import PanelElementu
from .panel_faktury import PanelFaktury, PasekPodgladu
from .panel_obudowy import PanelObudowy, PanelUszczelki
from .panel_raportu import PanelRaportu
from .panel_ukladu import PanelUkladu
from .plansza import Plansza
from .przekroj import Przekroj
from .qt import Qt, QtCore, QtGui, QtWidgets
from .rysunek_planszy import WARSTWY
from .sesja import Sesja
from .styl import Styl, ikona_studia

WIDOKI = {"gora": "Góra", "dol": "Dół", "przod": "Przód", "tyl": "Tył", "lewo": "Lewo", "prawo": "Prawo", "izo": "Szkic 3D"}
TRYBY = {"rysunek": "Rysunek", "zdjecie": "Zdjęcie", "bryla": "Bryła"}
SIATKI = {"0.5": "0,5", "1.0": "1", "5.0": "5"}
FILTR_PROJEKTU = "Projekt Enclosure Studio (*.json)"
_studio = None


def otworz(doc=None, projekt=None):
    """Otwiera edytor dla dokumentu; ponowne wywołanie przywołuje istniejące okno."""
    global _studio
    doc = doc or App.ActiveDocument or App.newDocument("Obudowa")
    if _studio is not None and _studio.zyje() and _studio.sesja.doc == doc and projekt is None:
        _studio.pokaz()
        return _studio
    if _studio is not None:
        _studio.zamknij()
    _studio = Studio(doc, projekt)
    _studio.pokaz()
    return _studio


def otworz_instrukcje():
    """Otwiera instrukcję PDF w programie, którego użytkownik używa do takich plików."""
    plik = sciezka("dokumentacja", "INSTRUKCJA.pdf")
    if not QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(plik)):
        QtWidgets.QMessageBox.information(Gui.getMainWindow(), "Enclosure Studio", f"Nie udało się otworzyć instrukcji. Plik jest tutaj:\n{plik}")


def biezace():
    return _studio if _studio is not None and _studio.zyje() else None


class Studio(QtCore.QObject):
    def __init__(self, doc, projekt=None):
        super().__init__(Gui.getMainWindow())
        self.styl = Styl(srodowisko.ustawienia().GetString("Motyw", "ciemny"))
        self.sesja = Sesja(doc, projekt)
        self.obszar = Gui.getMainWindow().findChild(QtWidgets.QMdiArea)
        self.okno = OknoPlanszy(self)
        self.podokno = self.obszar.addSubWindow(self.okno)
        self.podokno.setWindowTitle("Enclosure Studio")
        self.podokno.setAttribute(Qt.WA_DeleteOnClose)
        self.podokno.installEventFilter(self)
        self.obszar.installEventFilter(self)
        self.dok = QtWidgets.QDockWidget("Enclosure Studio", Gui.getMainWindow())
        self.dok.setObjectName("EnclosureStudioPanel")
        self.panel = PanelBoczny(self)
        self.dok.setWidget(self.panel)
        self.dok.setTitleBarWidget(QtWidgets.QWidget())
        Gui.getMainWindow().addDockWidget(Qt.RightDockWidgetArea, self.dok)
        szerokosc = srodowisko.stan_okna().get("szerokosc", 0)
        if szerokosc:
            Gui.getMainWindow().resizeDocks([self.dok], [int(szerokosc)], Qt.Horizontal)
        self.podglad_faktur = PasekPodgladu(self.okno, self.panel.faktury)
        self.panel.pokaz_strone(srodowisko.stan_okna().get("zakladka", "element"))
        self._otwarte, self._schowane = True, False
        self.zadania = Gui.getMainWindow().findChild(QtWidgets.QDockWidget, "Tasks")
        self._pojemniki = [q for q in Gui.getMainWindow().findChildren(QtWidgets.QTabWidget) if q.objectName().startswith("Overlay")]
        if self.zadania:
            self.zadania.installEventFilter(self)
        self.obszar.subWindowActivated.connect(self._zmieniono_karte)
        App.addDocumentObserver(self)

    # ---- panel zadań FreeCAD

    def _plansza_aktywna(self):
        return self._otwarte and self.obszar.activeSubWindow() is self.podokno

    def _zmieniono_karte(self, *_):
        """Pływający panel zadań zasłaniałby planszę, więc znika z nią na wierzchu i wraca przy widoku 3D."""
        if not self.zadania or not self._otwarte:
            return
        if self._plansza_aktywna():
            self._schowaj_zadania()
        elif self._schowane:
            self._pokaz_zadania()

    def _schowaj_zadania(self):
        if not self._plansza_aktywna():
            return
        nakladka = self._nakladka_zadan()
        if self.zadania.isVisible() or (nakladka and nakladka.isVisible()):
            self._schowane = True
            self.zadania.hide()
            if nakladka:
                nakladka.hide()

    def _pokaz_zadania(self):
        self._schowane = False
        nakladka = self._nakladka_zadan()
        if nakladka:
            nakladka.show()
        self.zadania.show()

    def _nakladka_zadan(self):
        """Przezroczysty pojemnik FreeCAD, w którym leży panel zadań; sam panel schowany zostawia po sobie pasek tytułu.

        Gdy użytkownik trzyma w pojemniku także inne panele, nie ruszamy go.
        """
        # parentWidget() unieważniłby w PySide uchwyt panelu, więc szukamy od góry.
        w = next((q for q in self._pojemniki if q.isAncestorOf(self.zadania)), None)
        inne = [d for d in w.findChildren(QtWidgets.QDockWidget) if d.objectName() != "Tasks" and d.isVisible()] if w else []
        return None if inne else w

    def eventFilter(self, obiekt, zdarzenie):
        if obiekt is self.podokno:
            if zdarzenie.type() == QtCore.QEvent.Close:
                self._zamknieto()
        elif obiekt is self.obszar:
            if zdarzenie.type() == QtCore.QEvent.Resize and self._otwarte:
                QtCore.QTimer.singleShot(0, self._zmiesc)
        elif zdarzenie.type() == QtCore.QEvent.Show and self._otwarte:
            QtCore.QTimer.singleShot(0, self._schowaj_zadania)
        return False

    def _zmiesc(self):
        if self._otwarte:
            self.okno.zmiesc_biblioteke(self.obszar.viewport().width())
            if self.podokno.isMaximized() and self.podokno.width() > self.obszar.viewport().width():
                # Zmaksymalizowane okno nie zmniejsza się samo, gdy zmaleje jego najmniejszy rozmiar.
                self.podokno.showNormal()
                self.podokno.showMaximized()

    def zyje(self):
        return self._otwarte

    def pokaz(self):
        self._zmiesc()
        self.obszar.setActiveSubWindow(self.podokno)
        self.podokno.showMaximized()
        self.dok.show()
        self.dok.raise_()
        self.okno.plansza.setFocus()

    def zamknij(self):
        if self._otwarte:
            self.podokno.close()

    def _zamknieto(self):
        if not self._otwarte:
            return
        self._otwarte = False
        self.obszar.removeEventFilter(self)
        self.panel.przerwij()
        srodowisko.zapisz_stan_okna(self._stan_okna())
        App.removeDocumentObserver(self)
        self.obszar.subWindowActivated.disconnect(self._zmieniono_karte)
        if self.zadania:
            self.zadania.removeEventFilter(self)
            if self._schowane:
                self._pokaz_zadania()
        Gui.getMainWindow().removeDockWidget(self.dok)
        self.dok.deleteLater()

    def _stan_okna(self):
        """Wybory, które mają wrócić przy następnym otwarciu: karta, warstwy, siatka i tryb rysunku."""
        plansza = self.okno.plansza
        return {"zakladka": self.panel.biezaca, "warstwy": plansza.warstwy, "siatka": plansza.siatka,
                "przyciaganie": plansza.przyciaganie, "tryb": plansza.tryb, "szerokosc": self.dok.width()}

    # ---- obserwator dokumentu

    def slotDeletedDocument(self, doc):
        if doc == self.sesja.doc:
            QtCore.QTimer.singleShot(0, self.zamknij)

    # ---- polecenia wspólne

    def zastosuj(self):
        """Buduje bryły z paskiem postępu; błąd albo przerwanie zostawia dokument i projekt w edytorze bez zmian."""
        if self.panel.liczy:
            return False
        self.panel.zajety(True)
        try:
            for ulamek, opis in self.sesja.kroki_zastosowania():
                self.panel.pokaz_postep(ulamek, opis)
                QtWidgets.QApplication.processEvents()
                if self.panel.przerwane:
                    if self.zyje():
                        self.panel.komunikat("ostrzezenie", "Przerwano. W dokumencie została poprzednia wersja obudowy.")
                    return False
        except Exception as blad:  # noqa: BLE001 — każdy błąd geometrii ma trafić do użytkownika, nie zamknąć edytor
            App.Console.PrintError(f"Enclosure Studio: {type(blad).__name__}: {blad}\n")
            self.panel.komunikat("blad", f"Nie przeliczono obudowy: {blad}. Poprzednia wersja w dokumencie została bez zmian.")
            return False
        finally:
            if self.zyje():
                self.panel.zajety(False)
        if not self.zyje():
            return False
        r = self.sesja.raport
        self.panel.komunikat("blad" if r.bledy else "gotowe", f"Obudowa przeliczona, błędy: {len(r.bledy)}." if r.bledy else "Obudowa przeliczona.")
        return True

    def pokaz_3d(self):
        if self.sesja.niezastosowane and not self.zastosuj():
            return
        widok = self._okno_3d()
        if widok:
            self.obszar.setActiveSubWindow(widok)
            widok.showMaximized()
        self._ustaw_3d()

    def bryly_do_przekroju(self):
        """Aktualny zespół brył; gdy projekt się zmienił, liczy go bez faktur i bez ruszania dokumentu."""
        s = self.sesja
        if s.zespol is not None and not s.niezastosowane:
            return s.zespol
        if s.braki or self.panel.liczy:
            return None
        self.panel.zajety(True)
        try:
            for ulamek, opis in s.kroki_podgladu():
                self.panel.pokaz_postep(ulamek, f"przekrój: {opis}")
                QtWidgets.QApplication.processEvents()
                if self.panel.przerwane:
                    return None
        except Exception as blad:  # noqa: BLE001 — przekrój jest tylko podglądem, więc błąd kończy się komunikatem
            self.panel.komunikat("blad", f"Nie policzono przekroju: {blad}")
            return None
        finally:
            if self.zyje():
                self.panel.zajety(False)
        return s.zespol_podgladu

    def _okno_3d(self):
        return next((w for w in self.obszar.subWindowList() if w is not self.podokno and self.sesja.doc.Label in w.windowTitle()), None)

    def _ustaw_3d(self):
        widok = Gui.getDocument(self.sesja.doc.Name).ActiveView
        widok.viewIsometric()
        widok.fitAll()

    def obok_siebie(self):
        """Plansza po lewej, widok 3D po prawej; bibliotekę chowamy, żeby plansza miała miejsce."""
        widok = self._okno_3d()
        if not widok:
            return
        self.okno.przelacznik_biblioteki.setChecked(False)
        r = self.obszar.viewport().rect()
        polowa = r.width() * 6 // 10
        for w, x, szer in ((widok, polowa, r.width() - polowa), (self.podokno, 0, polowa)):
            w.showNormal()
            w.setGeometry(x, 0, szer, r.height())
        # Dopiero po ułożeniu okien znane są ich rozmiary, więc dopasowanie widoków czeka.
        QtCore.QTimer.singleShot(50, self._ustaw_3d)
        QtCore.QTimer.singleShot(50, self.okno.plansza.dopasuj)

    def eksportuj(self):
        if self.sesja.niezastosowane and not self.zastosuj():
            return
        if self.sesja.zespol is None and not self.zastosuj():
            return
        okna.OknoEksportu(self.sesja, self.styl, self.panel).exec()

    def probniki(self):
        zespol = self.sesja.zespol if not self.sesja.niezastosowane else None
        okna.OknoProbnikow(self.sesja.projekt, zespol, self.styl, self.panel).exec()

    def uszczelka(self):
        OknoUszczelki(self.styl, Gui.getMainWindow()).exec()

    def pierscienie(self):
        OknoPierscieni(self.styl, Gui.getMainWindow()).exec()

    def zapisz_json(self):
        start = os.path.join(srodowisko.katalog_projektow(), eksport.bezpieczna_nazwa(self.sesja.projekt["nazwa"]) + ".json")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self.panel, "Zapisz projekt", start, FILTR_PROJEKTU)
        if plik:
            self.zapisz_json_w(plik if plik.endswith(".json") else plik + ".json")

    def zapisz_json_w(self, plik):
        try:
            eksport.zapisz_projekt(self.sesja.projekt, plik)
        except OSError as blad:
            self._ostrzez("Nie zapisano projektu", f"{plik}\n\n{blad}")
            return
        srodowisko.zapamietaj_projekt(plik)
        self.panel.komunikat("gotowe", f"Zapisano: {plik}")

    def zapisz_szablon(self):
        nazwa, tak = QtWidgets.QInputDialog.getText(self.panel, "Zapisz jako szablon", "Nazwa szablonu:", text=self.sesja.projekt["nazwa"])
        if tak and nazwa.strip():
            szablony.zapisz(self.sesja.projekt, nazwa.strip())
            self.panel.komunikat("gotowe", f"Szablon „{nazwa.strip()}” pojawi się w menu Enclosure Studio po ponownym uruchomieniu FreeCAD.")

    def otworz_json(self):
        plik, _ = QtWidgets.QFileDialog.getOpenFileName(self.panel, "Otwórz projekt", srodowisko.katalog_projektow(), FILTR_PROJEKTU)
        if plik:
            self.wczytaj_json(plik)

    def wczytaj_json(self, plik):
        """Odmowę pokazuje osobne okno: komunikat na dole panelu ginął poza ekranem i wyglądało to, jakby nic się nie stało."""
        try:
            projekt = eksport.wczytaj_projekt(plik)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as blad:
            powod = str(blad) if isinstance(blad, (OSError, ValueError)) else "plik jest uszkodzony albo niekompletny"
            self._ostrzez("Nie otwarto projektu", f"{os.path.basename(plik)}\n\n{powod[:1].upper()}{powod[1:]}.")
            return
        self.sesja.podmien(projekt)
        srodowisko.zapamietaj_projekt(plik)
        self.okno.plansza.dopasuj()
        self.panel.komunikat("gotowe", f"Otwarto: {projekt['nazwa']}. Naciśnij „Przelicz bryły”, żeby zbudować części.")

    def _ostrzez(self, tytul, tresc):
        QtWidgets.QMessageBox.warning(self.panel, tytul, tresc)

    def zmien_motyw(self):
        nowy = "jasny" if self.styl.nazwa == "ciemny" else "ciemny"
        srodowisko.ustawienia().SetString("Motyw", nowy)
        self.styl.ustaw(nowy)
        self.okno.setStyleSheet(self.styl.arkusz())
        self.panel.setStyleSheet(self.styl.arkusz())
        self.sesja.zmieniono.emit()
        self.sesja.zaznaczono.emit()

    def dodaj_element(self, typ, x=None, y=None):
        """Dodaje podzespół; brakujące wymiary trzeba podać, zanim trafi na planszę."""
        definicja, wymiary = self.sesja.biblioteka.podzespoly[typ], None
        if bib.brakujace(definicja):
            pytanie = OknoWymiarow(definicja, self.panel)
            pytanie.setStyleSheet(self.styl.arkusz())
            if not pytanie.exec():
                return
            wymiary = pytanie.zmienione()
        if x is None:
            x, y = self.sesja.plan.wnetrze.srodek if self.sesja.plan else (0.0, 0.0)
        self.sesja.dodaj(typ, round(x, 1), round(y, 1), wymiary)


# ------------------------------------------------------------------ okno planszy

class OknoPlanszy(QtWidgets.QWidget):
    def __init__(self, studio):
        super().__init__()
        self.studio, sesja, styl = studio, studio.sesja, studio.styl
        self.setObjectName("Studio")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(styl.arkusz())
        self.setWindowTitle("Enclosure Studio")
        self.plansza = Plansza(sesja, styl)
        self.plansza.prosba_o_dodanie.connect(studio.dodaj_element)
        self.biblioteka = PanelBiblioteki(sesja, styl)
        self.biblioteka.dodaj.connect(studio.dodaj_element)
        self._przywroc_stan(srodowisko.stan_okna())
        self.widoki = Wybor(WIDOKI, "gora", ciasny=True)
        self.widoki.wybrano.connect(self.plansza.ustaw_widok)
        self.widoki.wybrano.connect(lambda _: self._opis_przekroju())
        self.stan = etykieta("", "drugi")
        self.przelacznik_biblioteki = guzik("Biblioteka", wlacznik=True, podpowiedz="Pokazuje i chowa listę podzespołów")
        self.przelacznik_biblioteki.setChecked(True)
        self.przelacznik_biblioteki.toggled.connect(self.biblioteka.setVisible)
        self._schowana_z_braku_miejsca = False
        zawartosc = pion(self._gorny_pasek(), self.plansza, self._dolny_pasek(), odstep=0)
        zawartosc.setStretch(1, 1)
        self.srodek = QtWidgets.QWidget()
        self.srodek.setLayout(zawartosc)
        uklad = poziom(self.biblioteka, self.srodek, odstep=0)
        uklad.setStretch(1, 1)
        self.setLayout(uklad)
        sesja.zmieniono.connect(self._odswiez)
        self.plansza.komunikat.connect(self.stan.setText)
        self._odswiez()

    def zmiesc_biblioteke(self, szerokosc):
        """Na wąskim ekranie pierwszeństwo ma plansza: biblioteka chowa się sama i wraca, gdy jest na nią miejsce."""
        potrzeba = self.srodek.minimumSizeHint().width() + self.biblioteka.sizeHint().width()
        if szerokosc < potrzeba and self.przelacznik_biblioteki.isChecked() and not self._schowana_z_braku_miejsca:
            self._schowana_z_braku_miejsca = True
            self.przelacznik_biblioteki.setChecked(False)
        elif szerokosc >= potrzeba and self._schowana_z_braku_miejsca:
            self._schowana_z_braku_miejsca = False
            self.przelacznik_biblioteki.setChecked(True)

    def _przywroc_stan(self, stan):
        self.plansza.warstwy.update({k: bool(v) for k, v in stan.get("warstwy", {}).items() if k in WARSTWY})
        self.plansza.tryb = stan["tryb"] if stan.get("tryb") in TRYBY else self.plansza.tryb
        self.plansza.siatka = float(stan["siatka"]) if str(stan.get("siatka")) in SIATKI else self.plansza.siatka
        self.plansza.przyciaganie = bool(stan.get("przyciaganie", True))

    # ---- przekrój

    def _pasek_przekroju(self):
        self.przekroj = Przekroj()
        self.wlacz_przekroj = guzik("Przekrój", wlacznik=True, podpowiedz="Tnie bryły płaszczyzną równoległą do bieżącego widoku")
        self.wlacz_przekroj.toggled.connect(self._przelacz_przekroj)
        self.suwak_przekroju = QtWidgets.QSlider(Qt.Horizontal)
        self.suwak_przekroju.setRange(0, 1000)
        self.suwak_przekroju.setValue(500)
        self.suwak_przekroju.valueChanged.connect(self._przesun_przekroj)
        self.opis_przekroju = etykieta("", "liczba")
        # Przeliczenie brył trwa sekundy, więc po zmianie projektu czekamy, aż użytkownik przestanie klikać.
        self.zegar_przekroju = QtCore.QTimer(self)
        self.zegar_przekroju.setSingleShot(True)
        self.zegar_przekroju.setInterval(700)
        self.zegar_przekroju.timeout.connect(self._odswiez_przekroj)
        for w in (self.suwak_przekroju, self.opis_przekroju):
            w.setVisible(False)
        return self.wlacz_przekroj, self.suwak_przekroju, self.opis_przekroju

    def _przelacz_przekroj(self, tak):
        for w in (self.suwak_przekroju, self.opis_przekroju):
            w.setVisible(tak)
        self.stan.setVisible(not tak)
        if tak:
            self._odswiez_przekroj()
        else:
            self.plansza.przekroj = None
            self.plansza.update()

    def _odswiez_przekroj(self):
        if not self.wlacz_przekroj.isChecked():
            return
        zespol = self.studio.bryly_do_przekroju()
        if zespol is None:
            self.wlacz_przekroj.setChecked(False)
            return
        self.przekroj.zespol = zespol
        self.plansza.przekroj = self.przekroj
        self._opis_przekroju()

    def _przesun_przekroj(self, wartosc):
        self.przekroj.ulamek = wartosc / 1000
        self._opis_przekroju()

    def _opis_przekroju(self):
        if self.plansza.przekroj and self.plansza.rzut.osie:
            self.opis_przekroju.setText(self.przekroj.opis(self.plansza.rzut))
            self.przekroj.kontury(self.plansza.rzut)
        self.plansza.update()

    def _gorny_pasek(self):
        self.cofnij = guzik("Cofnij", self.studio.sesja.cofnij, podpowiedz="Ctrl+Z")
        self.ponow = guzik("Ponów", self.studio.sesja.ponow, podpowiedz="Ctrl+Y")
        dopasuj = guzik("Dopasuj", self.plansza.dopasuj, podpowiedz="Cała obudowa w oknie (F)")
        obok = guzik("Obok 3D", self.studio.obok_siebie, podpowiedz="Plansza i widok 3D obok siebie")
        widok = guzik("Widok 3D", self.studio.pokaz_3d, podpowiedz="Przelicza bryły i pokazuje je w widoku FreeCAD")
        tryb = Wybor(TRYBY, self.plansza.tryb, ciasny=True)
        tryb.wybrano.connect(self._ustaw_tryb)
        warstwy = QtWidgets.QPushButton("Warstwy")
        warstwy.setMenu(self._menu_warstw())
        p = QtWidgets.QWidget()
        p.setLayout(pion(poziom(self.widoki, None, obok, widok), poziom(self.przelacznik_biblioteki, tryb, warstwy, None, self.cofnij, self.ponow, dopasuj), odstep=6, margines=8))
        return p

    def _dolny_pasek(self):
        siatka = Wybor(SIATKI, str(self.plansza.siatka), ciasny=True)
        siatka.wybrano.connect(lambda v: setattr(self.plansza, "siatka", float(v)))
        przyciagaj = QtWidgets.QCheckBox("Przyciągaj")
        przyciagaj.setChecked(self.plansza.przyciaganie)
        przyciagaj.toggled.connect(lambda v: setattr(self.plansza, "przyciaganie", v))
        p = QtWidgets.QWidget()
        uklad = poziom(etykieta("Siatka mm", "drugi"), siatka, przyciagaj, *self._pasek_przekroju(), self.stan, odstep=8, margines=8)
        uklad.setStretch(4, 1)
        self.suwak_przekroju.setMinimumWidth(140)
        self.stan.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.stan.setSizePolicy(QtWidgets.QSizePolicy.MinimumExpanding, QtWidgets.QSizePolicy.Preferred)
        p.setLayout(uklad)
        return p

    def _menu_warstw(self):
        menu = QtWidgets.QMenu(self)
        for klucz, (opis, _) in WARSTWY.items():
            a = menu.addAction(opis)
            a.setCheckable(True)
            a.setChecked(self.plansza.warstwy[klucz])
            a.toggled.connect(lambda v, k=klucz: self._warstwa(k, v))
        return menu

    def _warstwa(self, klucz, widoczna):
        self.plansza.warstwy[klucz] = widoczna
        self.plansza.update()

    def _ustaw_tryb(self, tryb):
        self.plansza.tryb = tryb
        self.plansza.update()

    def _odswiez(self):
        s = self.studio.sesja
        if self.wlacz_przekroj.isChecked():
            self.zegar_przekroju.start()
        self.cofnij.setEnabled(s.historia.mozna_cofnac)
        self.ponow.setEnabled(s.historia.mozna_ponowic)
        if not s.plan:
            self.stan.setText("Brakuje wymiarów")
            return
        dx, dy, dz = s.plan.gabaryty
        self.stan.setText(f"{pl(dx)} × {pl(dy)} × {pl(dz)} mm   {pl(s.plan.objetosc, 0)} cm³")


# ------------------------------------------------------------------ panel boczny

class PanelBoczny(QtWidgets.QWidget):
    STRONY = {"element": "Element", "obudowa": "Obudowa", "faktura": "Faktura", "uklad": "Układ", "uszczelka": "Uszczelka", "kontrola": "Kontrola"}

    def __init__(self, studio):
        super().__init__()
        self.studio, sesja, styl = studio, studio.sesja, studio.styl
        self.setObjectName("Panel")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(styl.arkusz())
        self.setMinimumWidth(372)
        self.strony = QtWidgets.QStackedWidget()
        self.liczy, self.przerwane, self.biezaca = False, False, "element"
        self.faktury = PanelFaktury(sesja, styl)
        for strona in (PanelElementu(sesja, styl), PanelObudowy(sesja, styl), self.faktury, PanelUkladu(sesja, styl),
                       PanelUszczelki(sesja, styl, studio.uszczelka, studio.pierscienie), PanelRaportu(sesja, styl)):
            self.strony.addWidget(strona)
        self.zakladki = Wybor(self.STRONY, "element", 3)
        for g in self.zakladki.przyciski.values():
            g.setStyleSheet("padding: 5px 2px;")
        self.zakladki.wybrano.connect(self.pokaz_strone)
        uklad = pion(self._naglowek(), self.zakladki, self.strony, linia(), self._stopka(), odstep=8)
        uklad.setContentsMargins(10, 10, 10, 10)
        uklad.setStretch(2, 1)
        self.setLayout(uklad)
        for sygnal in (sesja.zmieniono, sesja.zastosowano):
            sygnal.connect(self._odswiez)
        self._odswiez()

    def pokaz_strone(self, klucz):
        klucz = klucz if klucz in self.STRONY else "element"
        self.biezaca = klucz
        self.zakladki.ustaw(klucz)
        self.strony.setCurrentIndex(list(self.STRONY).index(klucz))
        self.studio.podglad_faktur.ustaw(klucz == "faktura")

    def _naglowek(self):
        znak = QtWidgets.QLabel()
        znak.setPixmap(ikona_studia(30))
        self.nazwa = QtWidgets.QLineEdit(self.studio.sesja.projekt["nazwa"])
        self.nazwa.editingFinished.connect(self._zmien_nazwe)
        self.nazwa.setToolTip("Nazwa projektu")
        menu = QtWidgets.QPushButton("Projekt")
        menu.setMenu(self._menu())
        tytul = pion(etykieta("Enclosure Studio", "tytul"), etykieta(f"wersja {WERSJA}", "trzeci"), odstep=0)
        gora = poziom(znak, tytul, None, menu, odstep=10)
        p = QtWidgets.QWidget()
        p.setLayout(pion(gora, self.nazwa, odstep=8))
        return p

    def _menu(self):
        m = QtWidgets.QMenu(self)
        for opis, akcja in (("Otwórz projekt JSON…", self.studio.otworz_json), ("Zapisz projekt JSON…", self.studio.zapisz_json), ("Zapisz jako szablon…", self.studio.zapisz_szablon),
                            ("Zapisz parametry jako domyślne", self._zapisz_domyslne), ("Próbniki i próbki faktur…", self.studio.probniki), ("Niezależna kopia brył", self._kopia), ("Zmień motyw", self.studio.zmien_motyw),
                            ("Instrukcja (PDF)", otworz_instrukcje)):
            m.addAction(opis).triggered.connect(lambda *_, a=akcja: a())
        self.ostatnie = QtWidgets.QMenu("Ostatnie projekty", m)
        self.ostatnie.setToolTipsVisible(True)
        m.insertMenu(m.actions()[1], self.ostatnie)
        m.aboutToShow.connect(self._pokaz_ostatnie)
        return m

    def _pokaz_ostatnie(self):
        """Eksport nazywa pliki tak samo, więc odróżnia je dopiero katalog."""
        self.ostatnie.clear()
        for plik in srodowisko.ostatnie_projekty():
            katalog, nazwa = os.path.split(plik)
            a = self.ostatnie.addAction(f"{nazwa}   ({os.path.basename(katalog)})".replace("&", "&&"))
            a.setToolTip(plik)
            a.triggered.connect(lambda *_, p=plik: self.studio.wczytaj_json(p))
        self.ostatnie.setEnabled(not self.ostatnie.isEmpty())

    def _zapisz_domyslne(self):
        srodowisko.zapisz_domyslne_parametry(self.studio.sesja.projekt["parametry"])
        self.komunikat("gotowe", "Nowe obudowy zaczną od tych parametrów. Otwarte projekty się nie zmienią.")

    def _kopia(self):
        dane = zapis.znajdz_projekt(self.studio.sesja.doc)
        if dane is None:
            self.komunikat("ostrzezenie", "Najpierw przelicz obudowę.")
            return
        zapis.niezalezna_kopia(dane)
        self.komunikat("gotowe", "Dodano kopię brył bez związku z projektem.")

    def _zmien_nazwe(self):
        if self.nazwa.text().strip() and self.nazwa.text() != self.studio.sesja.projekt["nazwa"]:
            self.studio.sesja.zmien(lambda p: p.update(nazwa=self.nazwa.text().strip()))

    def _stopka(self):
        self.wiadomosc = pion()
        self.pasek = QtWidgets.QProgressBar()
        self.pasek.setVisible(False)
        self.przywroc = guzik("Anuluj zmiany", self.studio.sesja.przywroc_zastosowany, podpowiedz="Wraca do wersji zapisanej w dokumencie")
        self.eksport = guzik("Eksport…", self.studio.eksportuj)
        self.przelicz = guzik("Przelicz bryły", self._glowny, "glowny", "Buduje korpus, pokrywę i pozostałe części w dokumencie")
        p = QtWidgets.QWidget()
        p.setLayout(pion(self.wiadomosc, self.pasek, poziom(self.przywroc, self.eksport, self.przelicz), odstep=8))
        return p

    def _odswiez(self):
        if self.liczy:
            return
        s = self.studio.sesja
        self.przelicz.setEnabled(not s.braki)
        self.przelicz.setText("Przelicz bryły" if s.niezastosowane else "Bryły aktualne")
        self.przywroc.setEnabled(s.zastosowany is not None and s.niezastosowane)
        bledy = len(s.raport.bledy)
        self.zakladki.przyciski["kontrola"].setText(f"Kontrola {bledy}" if bledy else "Kontrola")
        if not self.nazwa.hasFocus():
            self.nazwa.setText(s.projekt["nazwa"])

    def komunikat(self, poziom_, tresc):
        oproznij(self.wiadomosc)
        self.wiadomosc.addWidget(Komunikat(self.studio.styl, poziom_, tresc))

    def zajety(self, tak):
        """Na czas obliczeń edycja jest wyłączona, a główny przycisk służy do przerwania."""
        self.liczy, self.przerwane = tak, False
        self.pasek.setVisible(tak)
        for w in (self.eksport, self.przywroc, self.strony, self.nazwa, self.studio.okno):
            w.setEnabled(not tak)
        self.przelicz.setEnabled(True)
        if tak:
            self.przelicz.setText("Przerwij")
        else:
            self._odswiez()

    def przerwij(self):
        self.przerwane = True

    def _glowny(self):
        self.przerwij() if self.liczy else self.studio.zastosuj()

    def pokaz_postep(self, ulamek, opis):
        self.pasek.setValue(int(100 * ulamek))
        self.pasek.setFormat(opis)


