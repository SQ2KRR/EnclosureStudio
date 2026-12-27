"""Generator uszczelek pod złącza: pierścienie na gwint oraz ramki prostokątne i owalne."""

import os

import FreeCAD as App
import FreeCADGui as Gui

from ..dokument import eksport, srodowisko, uszczelka_obiekt as uo
from ..rdzen import uszczelka_zlacza as uz
from ..rdzen.podpowiedzi import tekst as T
from ..rdzen.walidacja import po_polsku
from .kontrolki import Komunikat, PoleParametru, Wybor, etykieta, guzik, oproznij, pion, pl, poziom
from .okno_uszczelki import Okno
from .qt import QtWidgets

WLASNA, PROSTOKATNA, OWALNA = "wlasna", "prostokatna", "owalna"
WLASNE = {WLASNA: "Własna okrągła", PROSTOKATNA: "Prostokątna", OWALNA: "Owalna"}
NAJWIECEJ_SZTUK = 30


class OknoPierscieni(Okno):
    def __init__(self, styl, rodzic, klucz="sma"):
        super().__init__(styl, rodzic, "Uszczelka złącza na wymiar")
        uklad = pion(odstep=6, margines=14)
        uklad.addWidget(etykieta("Uszczelka TPU na jedno złącze, niezależna od projektu obudowy. Pierścień wkładasz między kołnierz gniazda a ściankę, ramkę nasuwasz na obudowę złącza.", "drugi", True))
        nazwy = {**{k: v[0] for k, v in (*uz.GOTOWE.items(), *uz.GOTOWE_RAMKI.items())}, **WLASNE}
        self.rodzaj = Wybor(nazwy, klucz, 5, podpowiedz=T("rodzaj_zlacza"))
        self.rodzaj.wybrano.connect(self._wybrano)
        uklad.addWidget(self.rodzaj)
        self.gwint = self._pole(uklad, "Gwint złącza", uz.GOTOWE[klucz][1], 2.0, 60.0, self._z_gwintu, T("gwint_zlacza"))
        q = uz.gotowy(klucz)
        opisy = (("wew", "Średnica wewnętrzna"), ("zew", "Średnica zewnętrzna"), ("gr", "Grubość"))
        self.pola = {k: self._pole(uklad, opis, getattr(q, k), *uz.ZAKRESY[k], self._policz, T(f"pierscien_{k}")) for k, opis in opisy}
        r = uz.na_obudowe(*uz.GOTOWE_RAMKI["usb_c"][1:])
        opisy = (("szer", "Szerokość otworu", "zlacze_szer"), ("wys", "Wysokość otworu", "zlacze_wys"), ("pas", "Szerokość gumy", "ramka_pas"))
        self.pola_ramki = {k: self._pole(uklad, opis, getattr(r, k), *uz.ZAKRESY_RAMKI[k], self._policz, T(podpowiedz)) for k, opis, podpowiedz in opisy}
        self.promien = r.r
        self.sztuk = PoleParametru(styl, "Ile sztuk na stole", "", 1, NAJWIECEJ_SZTUK, 4, T("ile_sztuk"), suwak=False)
        self.sztuk.pole.setDecimals(0)
        self.sztuk.pole.setSingleStep(1)
        uklad.addWidget(self.sztuk)
        self.wynik = pion(odstep=4)
        uklad.addLayout(self.wynik)
        self.zapis = guzik("Zapisz 3MF…", self._zapisz, podpowiedz=T("zapisz_uszczelke"))
        uklad.addLayout(poziom(None, guzik("Zamknij", self.reject, podpowiedz=T("zamknij_okno")), self.zapis, guzik("Utwórz w dokumencie", self._utworz, "glowny", T("utworz_uszczelke"))))
        self.setLayout(uklad)
        self._pokaz_pola()
        self._policz()

    def _pole(self, uklad, opis, wartosc, od, do, akcja, podpowiedz=""):
        pole = PoleParametru(self.styl, opis, "mm", od, do, wartosc, podpowiedz, suwak=False)
        pole.zmieniono.connect(lambda *_: akcja())
        uklad.addWidget(pole)
        return pole

    @property
    def klucz(self):
        return next(k for k, g in self.rodzaj.przyciski.items() if g.isChecked())

    @property
    def prostokatna(self):
        return self.klucz in (*uz.GOTOWE_RAMKI, PROSTOKATNA, OWALNA)

    def _promien(self, szer, wys):
        """Owal ma pełne półkola na końcach, prostokąt lekko zaokrąglone rogi, a gotowe złącze własny promień."""
        return {PROSTOKATNA: 0.6, OWALNA: min(szer, wys) / 2}.get(self.klucz, min(self.promien, szer / 2, wys / 2))

    def pierscien(self):
        if not self.prostokatna:
            return uz.Pierscien(*(self.pola[k].pole.value() for k in ("wew", "zew", "gr")))
        szer, wys, pas = (self.pola_ramki[k].pole.value() for k in ("szer", "wys", "pas"))
        return uz.Ramka(szer, wys, self._promien(szer, wys), pas, self.pola["gr"].pole.value())

    def _pokaz_pola(self):
        for pole in (self.gwint, self.pola["wew"], self.pola["zew"]):
            pole.setVisible(not self.prostokatna)
        for pole in self.pola_ramki.values():
            pole.setVisible(self.prostokatna)

    def _wybrano(self, klucz):
        self._pokaz_pola()
        if klucz in uz.GOTOWE:
            self.gwint.ustaw(uz.GOTOWE[klucz][1])
            self._ustaw(uz.gotowy(klucz))
        elif klucz in uz.GOTOWE_RAMKI:
            q = uz.na_obudowe(*uz.GOTOWE_RAMKI[klucz][1:])
            self.promien = q.r
            self.pola["gr"].ustaw(q.gr)
            for k, pole in self.pola_ramki.items():
                pole.ustaw(getattr(q, k))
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
        obcisk = "" if self.prostokatna else f" Gwint obciska o {pl(100 * (1 - q.wew / gwint))}%."
        self.wynik.addWidget(etykieta(f"Szerokość gumy {pl(q.szerokosc)} mm. Po dociśnięciu o {uz.SCISK:.0f}% ma {pl(q.po_dociskach, 2)} mm.{obcisk}", "drugi", True))
        if self.klucz not in ("sma", "rp_sma", "bnc", "n"):
            rada = "Otwór ma być o ok. 5% mniejszy od złącza, żeby guma je obciskała." if self.prostokatna else "Kołnierze tych złączy różnią się między producentami. Zmierz swój i ustaw średnicę zewnętrzną większą od niego."
            self.wynik.addWidget(etykieta(rada, "trzeci", True))
        for poziom_, tresc in uz.uwagi(q, gwint):
            self.wynik.addWidget(Komunikat(self.styl, poziom_, po_polsku(tresc)))
        self.zapis.setEnabled(q.szerokosc > 0.4)

    def _nazwa(self):
        q, zlacze = self.pierscien(), {**uz.GOTOWE, **uz.GOTOWE_RAMKI}.get(self.klucz, ("wlasna",))[0]
        wymiary = (q.szer, q.wys, q.pas, q.gr) if self.prostokatna else (q.wew, q.zew, q.gr)
        return f"Uszczelka {zlacze} " + "x".join(pl(w) for w in wymiary)

    def _zapisz(self):
        start = os.path.join(srodowisko.katalog_eksportu(), eksport.nazwa_pliku(self._nazwa()) + ".3mf")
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
