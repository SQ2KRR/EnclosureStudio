"""Zakładka „Kontrola”: błędy, ostrzeżenia i wymiary do potwierdzenia."""

from ..rdzen import montaz, uzytecznosc
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Karta, Komunikat, Sekcja, dymek, etykieta, oproznij, pion, przewijana, z_przecinkami
from .panel_wydrukow import SekcjaWydrukow
from .qt import Qt, QtWidgets
from enclosure_studio.jezyk import T

TYTULY = {"blad": T("Do poprawienia"), "ostrzezenie": T("Ostrzeżenia"), "informacja": T("Informacje")}


class PanelRaportu(QtWidgets.QWidget):
    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl, self._pokazane = sesja, styl, None
        self.tresc, self.wydruki = pion(odstep=6), SekcjaWydrukow(sesja, styl)
        self.setLayout(pion(przewijana(pion(self.tresc, self.wydruki, None))))
        for sygnal in (sesja.zmieniono, sesja.zastosowano):
            sygnal.connect(self.odswiez)
        self.odswiez()

    def odswiez(self):
        self.wydruki.odswiez()
        r = self.sesja.raport
        kroki = montaz.kroki(self.sesja.calosc) if self.sesja.calosc else []
        inne = montaz.lista_innych(self.sesja.calosc) if self.sesja.calosc else []
        notatki = list(self.sesja.projekt.get("uwagi") or [])
        oceny = uzytecznosc.ocen(self.sesja.calosc) if self.sesja.calosc else []
        if self._pokazane == (r.uwagi, kroki, inne, notatki, oceny):
            return
        self._pokazane = (r.uwagi, kroki, inne, notatki, oceny)
        oproznij(self.tresc)
        self.tresc.addWidget(self._stan(r))
        if notatki:
            self.tresc.addWidget(etykieta(T("Uwagi do projektu"), "drugi"))
            for tekst in notatki:
                self.tresc.addWidget(Karta(pion(Komunikat(self.styl, "informacja", tekst)), 6))
        for poziom, tytul in TYTULY.items():
            uwagi = [u for u in r.uwagi if u.poziom == poziom and u.kod not in ("niepotwierdzony", "uzytecznosc")]
            self._grupa(tytul, uwagi)
        self._uzytecznosc(oceny)
        self._grupa(T("Wymiary do potwierdzenia"), r.niepotwierdzone)
        self._montaz()
        if inne:
            s = Sekcja(T("Do kupienia albo ucięcia"), False)
            self.tresc.addWidget(s.dodaj(*(etykieta(z_przecinkami(f"{ile} × {opis}"), zawijaj=True) for ile, opis in inne)))

    def _uzytecznosc(self, oceny):
        """Także dobre wyniki: brak uwag nie mówi, czy coś w ogóle sprawdzono."""
        if not oceny:
            return
        s = Sekcja(T("Czy da się tego używać"))
        for o in oceny:
            karta = Karta(pion(Komunikat(self.styl, o.poziom, f"{o.tytul}: {o.opis}")), 6)
            karta.setCursor(Qt.PointingHandCursor)
            dymek(karta, podp("zaznacz_na_planszy"))
            karta.klik.connect(lambda i=o.element: self.sesja.zaznacz([i]))
            s.dodaj(karta)
        self.tresc.addWidget(s.dodaj(etykieta(T("Sprawdzone na wymiarach z biblioteki: wtyczki, zgięcie przewodów, klucz, wkrętak i antena."), "trzeci", True)))

    def _montaz(self):
        s = Sekcja(T("Kolejność montażu"), False)
        for i, k in enumerate(self._pokazane[1], 1):
            s.dodaj(pion(etykieta(f"{i}. {k.tytul}", zawijaj=True), etykieta(k.opis, "trzeci", True), odstep=0))
        self.tresc.addWidget(s.dodaj(etykieta(T("Demontaż w odwrotnej kolejności."), "trzeci", True)))

    def _stan(self, r):
        if r.bledy:
            return Komunikat(self.styl, "blad", T("Eksport końcowy zablokowany, błędy: {0}. Eksport próbny jest możliwy.").format(len(r.bledy)))
        if r.niepotwierdzone:
            return Komunikat(self.styl, "ostrzezenie", T("Geometria jest kompletna. Eksport końcowy odblokuje potwierdzenie wymiarów: {0}.").format(len(r.niepotwierdzone)))
        return Komunikat(self.styl, "gotowe", T("Obudowa gotowa do eksportu końcowego."))

    def _grupa(self, tytul, uwagi):
        if not uwagi:
            return
        self.tresc.addWidget(etykieta(f"{tytul} ({len(uwagi)})", "drugi"))
        for u in uwagi:
            karta = Karta(pion(Komunikat(self.styl, u.poziom, u.tresc)), 6)
            if u.element:
                karta.setCursor(Qt.PointingHandCursor)
                dymek(karta, podp("zaznacz_na_planszy"))
                karta.klik.connect(lambda i=u.element: self.sesja.zaznacz([i]))
            self.tresc.addWidget(karta)
