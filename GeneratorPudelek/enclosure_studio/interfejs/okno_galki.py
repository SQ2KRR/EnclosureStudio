"""Generator gałek i pokręteł: do elementu z planszy albo niezależnie od obudowy, na oś z suwmiarki."""

import os

import FreeCAD as App
import FreeCADGui as Gui

from ..bryly import galka as bryly_galki
from ..dokument import eksport, galka_obiekt, srodowisko
from ..rdzen import galka
from ..rdzen.podpowiedzi import tekst as podp
from ..rdzen.przestrzen import SWIAT
from ..rdzen.walidacja import do_pokazania
from .kontrolki import Komunikat, Lista, PoleParametru, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, pl, poziom, przewijana
from .panel_diod import wiersz
from .podglad_bryly import PodgladBryly
from .qt import Qt, QtCore, QtWidgets
from enclosure_studio.jezyk import T

BARWY = {"galka": "#8A929C", "opona": "#3A3F46", "korbka": "#C9CDD2", "wskaznik": "#F08A24"}
IDENT = "g"                  # koniec nazw części gałki, która nie należy do żadnego elementu
ZAKRES_SR, ZAKRES_WYS = (10.0, 120.0), (8.0, 60.0)
OSIE_DL = 6.0, 40.0


class OknoGalki(QtWidgets.QDialog):
    """`osadzenie` to (spód gałki, oś) elementu z planszy; bez niego oś wybiera się z listy, a gałkę zapisuje do pliku."""

    def __init__(self, styl, rodzic, ust=None, sr=None, wys=None, osadzenie=None, nazwa=""):
        super().__init__(rodzic)
        self.styl, self.osadzenie, self.nazwa, self.czesci, self.ksztalty = styl, osadzenie, nazwa, {}, []
        gotowe = galka.gotowa("strojenie")
        self.ust, self.sr, self.wys = galka.pelne(ust) if ust else gotowe[2], sr or gotowe[0], wys or gotowe[1]
        self.setWindowTitle(T("Gałka: {0}").format(nazwa) if nazwa else T("Generator gałek"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(860, 620)
        self.pola, self.wybory, self.pstryczki = {}, {}, {}
        self.podglad, self.wynik = PodgladBryly(styl), pion(odstep=4)
        self.zegar = QtCore.QTimer(self, singleShot=True, interval=300, timeout=self._przelicz)
        lewa = pion(self.podglad, self.wynik, odstep=8)
        lewa.setStretch(0, 1)
        prawa = QtWidgets.QWidget()
        prawa.setLayout(pion(przewijana(self._ustawienia())))
        prawa.setMinimumWidth(430)
        srodek = poziom(lewa, prawa, odstep=12)
        srodek.setStretch(0, 1)
        self.setLayout(pion(srodek, self._przyciski(), odstep=10, margines=14))
        self.layout().setStretch(0, 1)
        self._odswiez()
        self._przelicz()

    # ---- budowa okna

    def _ustawienia(self):
        t = pion(odstep=6)
        self.gotowe = Wybor({k: v[0] for k, v in galka.GOTOWE.items()}, None, 2, podpowiedz=podp("galka_gotowe"), opis=T("Gotowe gałki"))
        self.gotowe.wybrano.connect(self._gotowa)
        t.addWidget(Sekcja(T("Wzór")).dodaj(self.gotowe))
        self.pole_sr, self.pole_wys = self._wymiar(T("Średnica"), self.sr, ZAKRES_SR, "sr"), self._wymiar(T("Wysokość"), self.wys, ZAKRES_WYS, "wys")
        t.addWidget(Sekcja(T("Wielkość")).dodaj(self.pole_sr, self.pole_wys))
        if self.osadzenie is None:
            t.addWidget(self._os())
        self.wszystko = dymek(QtWidgets.QCheckBox(T("Wszystkie ustawienia")), podp("galka_wszystko"))
        self.wszystko.toggled.connect(lambda _: self._odswiez())
        t.addWidget(self.wszystko)
        self.dokladne = [
            Sekcja(T("Kształt i bok")).dodaj(wiersz(T("Kształt"), self._lista("ksztalt", galka.KSZTALTY, T("Kształt gałki")), "galka_ksztalt"), wiersz(T("Bok"), self._lista("chwyt", galka.CHWYTY, T("Bok gałki")), "galka_chwyt"),
                                             self._pole("boki"), self._pole("zwezenie"), self._pole("kolnierz_szer"), self._pole("kolnierz_wys"), self._pstryczek("opona", T("Miękka opona TPU"))),
            Sekcja(T("Czoło")).dodaj(wiersz(T("Czoło"), self._lista("czolo", galka.CZOLA, T("Czoło gałki")), "galka_czolo"), self._pole("wypuklosc"), self._pole("krawedz"),
                                     wiersz(T("Dla palca"), self._lista("palec", galka.PALCE, T("Dołek albo korbka")), "galka_palec"), self._pole("palec_sr")),
            Sekcja(T("Wskaźnik i skala")).dodaj(wiersz(T("Wskaźnik"), self._lista("wskaznik", galka.WSKAZNIKI, T("Wskaźnik na gałce")), "galka_wskaznik"),
                                               self._pstryczek("wskaznik_osobno", T("Wskaźnik jako osobna część w innym kolorze")), wiersz(T("Skala"), self._lista("skala", galka.SKALE, T("Skala na kołnierzu")), "galka_skala")),
            Sekcja(T("Trzymanie na osi")).dodaj(wiersz(T("Mocowanie"), self._lista("mocowanie", galka.MOCOWANIA, T("Mocowanie gałki na osi")), "galka_mocowanie"), self._pole("luz"),
                                               self._pstryczek("rowki", T("Oś z 18 rowkami")), self._pstryczek("obciaznik", T("Komora na obciążnik"))),
        ]
        for s in self.dokladne:
            t.addWidget(s)
        t.addStretch(1)
        return t

    def _os(self):
        """Oś do gałki bez elementu z biblioteki: gotowy rozmiar albo własne wymiary."""
        self.rodzaj_osi = Lista(galka.OSIE, "d6", podp("galka_os"), T("Oś gałki"))
        self.rodzaj_osi.wybrano.connect(self._wybrano_os)
        zakresy = {"os_sr": (T("Średnica osi"), 2.0, 12.0, 6.0), "os_plaska": (T("Grubość w miejscu ścięcia"), 1.5, 12.0, 4.5), "os_dl": (T("Oś nad panelem"), *OSIE_DL, 15.0),
                   "komora_sr": (T("Nakrętka pod gałką: średnica"), 0.0, 40.0, 11.6), "komora_wys": (T("Nakrętka pod gałką: wysokość"), 0.0, 10.0, 2.5)}
        self.pola_osi = {}
        for k, (opis, od, do, wartosc) in zakresy.items():
            w = self.pola_osi[k] = PoleParametru(self.styl, opis, "mm", od, do, wartosc, podp(f"galka_{k}"), suwak=False)
            w.zmieniono.connect(lambda *_, n=k: self._zmieniono_os(n))
        return Sekcja(T("Oś")).dodaj(wiersz(T("Rodzaj osi"), self.rodzaj_osi, "galka_os"), *self.pola_osi.values())

    def _wymiar(self, opis, wartosc, zakres, pole):
        w = PoleParametru(self.styl, opis, "mm", *zakres, wartosc, podp(f"galka_{pole}"))
        w.zmieniono.connect(lambda v, _: (setattr(self, pole, v), self.zegar.start()))
        return w

    def _pole(self, nazwa):
        opis, jednostka, od, do = galka.OPISY[nazwa]
        w = PoleParametru(self.styl, opis, jednostka, od, do, self.ust[nazwa], podp(f"galka_{nazwa}"))
        if nazwa == "boki":
            w.pole.setDecimals(0)
        w.zmieniono.connect(lambda v, _, n=nazwa: self._zmien(n, int(round(v)) if n == "boki" else v))
        self.pola[nazwa] = w
        return w

    def _lista(self, nazwa, opcje, opis):
        w = Lista(opcje, self.ust[nazwa], podp(f"galka_{nazwa}"), opis)
        w.wybrano.connect(lambda v, n=nazwa: self._zmien(n, v))
        self.wybory[nazwa] = w
        return w

    def _pstryczek(self, nazwa, opis):
        w = dymek(QtWidgets.QCheckBox(opis), podp(f"galka_{nazwa}"))
        w.clicked.connect(lambda v, n=nazwa: self._zmien(n, bool(v)))
        self.pstryczki[nazwa] = w
        return w

    def _przyciski(self):
        if self.osadzenie is not None:
            return poziom(None, guzik(T("Anuluj"), self.reject, podpowiedz=podp("anuluj")), guzik(T("Załóż na oś"), self.accept, "glowny", podp("galka_zaloz")))
        self.zapis = guzik(T("Zapisz do druku…"), self._zapisz, podpowiedz=podp("galka_zapisz"))
        return poziom(None, guzik(T("Zamknij"), self.reject, podpowiedz=podp("zamknij_okno")), self.zapis, guzik(T("Utwórz w dokumencie"), self._utworz, "glowny", podp("galka_utworz")))

    # ---- zmiany

    def _gotowa(self, nazwa):
        self.sr, self.wys, self.ust = galka.gotowa(nazwa)
        self._odswiez()
        self.zegar.start()

    def _zmien(self, nazwa, wartosc):
        self.ust[nazwa] = wartosc
        self._odswiez()
        self.zegar.start()

    def _wybrano_os(self, rodzaj):
        if rodzaj in galka.WYMIARY_OSI:
            sr, plaska = galka.WYMIARY_OSI[rodzaj]
            self.pola_osi["os_sr"].ustaw(sr)
            self.pola_osi["os_plaska"].ustaw(plaska)
            self.ust["rowki"] = rodzaj == "rowki6"
        self._odswiez()
        self.zegar.start()

    def _zmieniono_os(self, nazwa):
        if nazwa in ("os_sr", "os_plaska"):
            self.rodzaj_osi.ustaw("wlasna")
        self.zegar.start()

    def _odswiez(self):
        u, pelne = self.ust, self.wszystko.isChecked()
        self.gotowe.ustaw(next((k for k in galka.GOTOWE if galka.gotowa(k) == (self.sr, self.wys, u)), None))
        self.pole_sr.ustaw(self.sr)
        self.pole_wys.ustaw(self.wys)
        for zbior in (self.pola, self.wybory):
            for n, w in zbior.items():
                w.ustaw(u[n])
        for n, w in self.pstryczki.items():
            w.setChecked(bool(u[n]))
        for s in self.dokladne:
            s.setVisible(pelne)
        stopien, okragla = u["ksztalt"] == "stopien", u["ksztalt"] in ("walec", "stozek", "stopien")
        for n, widac in (("boki", u["ksztalt"] in ("gwiazda", "wielokat")), ("zwezenie", u["ksztalt"] == "stozek"), ("kolnierz_szer", stopien), ("kolnierz_wys", stopien), ("wypuklosc", u["czolo"] != "plaskie"), ("palec_sr", u["palec"] == "dolek")):
            self.pola[n].setVisible(widac)
        self.wybory["chwyt"].setEnabled(okragla and not u["opona"])
        self.wybory["skala"].setEnabled(stopien)
        self.wybory["palec"].setEnabled(u["ksztalt"] not in ("strzalka", "gwiazda"))
        self.pstryczki["opona"].setEnabled(u["ksztalt"] == "walec")
        self.pstryczki["wskaznik_osobno"].setEnabled(u["wskaznik"] != "brak")

    # ---- wynik

    def _miejsce(self):
        if self.osadzenie is not None:
            return self.osadzenie
        v = {k: w.pole.value() for k, w in self.pola_osi.items()}
        return 0.6, galka.Os(v["os_sr"], min(v["os_plaska"], v["os_sr"]), v["os_dl"], False, v["komora_sr"], v["komora_wys"] + 0.5 if v["komora_sr"] > v["os_sr"] else 0.0)

    def _przelicz(self):
        dol, os_ = self._miejsce()
        g, uwagi = galka.policz(self.ust, self.sr, self.wys, dol, os_)
        self.ksztalty = galka.ksztalty(g, IDENT, SWIAT)
        QtWidgets.QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.czesci = bryly_galki.czesci(self.ksztalty)
        except (RuntimeError, ValueError, ArithmeticError) as blad:      # błędy jądra brył dziedziczą po RuntimeError
            self.czesci, uwagi = {}, uwagi + [("blad", T("tej gałki nie da się zbudować: {0}").format(blad))]
        finally:
            QtWidgets.QApplication.restoreOverrideCursor()
        self.podglad.pokaz([(s, BARWY[k.partition("_")[0]]) for k, s in self.czesci.items()])
        oproznij(self.wynik)
        self.wynik.addWidget(etykieta(self._opis(g), "drugi", True))
        for poziom_, tresc in uwagi:
            self.wynik.addWidget(Komunikat(self.styl, poziom_, do_pokazania(tresc)))
        if self.osadzenie is None:
            self.zapis.setEnabled(bool(self.czesci))

    def _opis(self, g):
        wynik = T("Ø{0} × {1} mm.").format(pl(2 * g.r), pl(g.gora - g.dol))
        if g.sruba_z:
            wynik += T(" Do kupienia: śruba dociskowa M3{0}.").format(T(" i nakrętka M3") if g.u["mocowanie"] == "nakretka" else "")
        if g.palec and g.u["palec"] == "korbka":
            wynik += T(" Korbka: śruba M3 × {0} mm.").format(galka.dlugosc_sruby_korbki(g))
        if g.obciaznik:
            wew, zew, wierzch = g.obciaznik
            wynik += T(" Komora obciążnika: {0} cm³, na śrut albo podkładki zalane żywicą.").format(pl(3.14159 * (zew ** 2 - wew ** 2) * (wierzch - g.dol) / 1000))
        return wynik

    def _zapisz(self):
        nazwa = T("Gałka {0}x{1}").format(pl(self.sr), pl(self.wys))
        start = os.path.join(srodowisko.katalog_eksportu(), eksport.nazwa_pliku(nazwa) + ".3mf")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, T("Zapisz gałkę"), start, "3MF (*.3mf);;STL (*.stl);;STEP (*.step)")
        if plik:
            srodowisko.zapamietaj_katalog_eksportu(os.path.dirname(plik))
            self.zapisz_w(plik)

    def zapisz_w(self, plik):
        try:
            pliki = eksport.zapisz_galke(self.ksztalty, self.czesci, plik)
        except (OSError, RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", T("Nie zapisano: {0}").format(blad)))
            return []
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", T("Zapisano: {0}").format("\n".join(os.path.basename(f) for f in pliki))))
        return pliki

    def _utworz(self):
        if not self.czesci:
            return
        try:
            galka_obiekt.utworz(App.ActiveDocument or App.newDocument(T("Gałka")), self.czesci, T("Gałka {0}x{1}").format(pl(self.sr), pl(self.wys)))
        except (RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", str(blad)))
            return
        Gui.SendMsgToActiveView("ViewFit")
        self.accept()
