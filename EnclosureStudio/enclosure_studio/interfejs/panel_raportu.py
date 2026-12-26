"""Zakładka „Kontrola”: błędy, ostrzeżenia i wymiary do potwierdzenia."""

from ..rdzen import montaz
from .kontrolki import Karta, Komunikat, Sekcja, etykieta, oproznij, pion, przewijana
from .qt import Qt, QtWidgets

TYTULY = {"blad": "Do poprawienia", "ostrzezenie": "Ostrzeżenia", "informacja": "Informacje"}


class PanelRaportu(QtWidgets.QWidget):
    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl, self._pokazane = sesja, styl, None
        self.tresc = pion(odstep=6)
        self.setLayout(pion(przewijana(self.tresc)))
        for sygnal in (sesja.zmieniono, sesja.zastosowano):
            sygnal.connect(self.odswiez)
        self.odswiez()

    def odswiez(self):
        r = self.sesja.raport
        kroki = montaz.kroki(self.sesja.plan) if self.sesja.plan else []
        inne = montaz.lista_innych(self.sesja.plan) if self.sesja.plan else []
        notatki = list(self.sesja.projekt.get("uwagi") or [])
        if self._pokazane == (r.uwagi, kroki, inne, notatki):
            return
        self._pokazane = (r.uwagi, kroki, inne, notatki)
        oproznij(self.tresc)
        self.tresc.addWidget(self._stan(r))
        if notatki:
            self.tresc.addWidget(etykieta("Uwagi do projektu", "drugi"))
            for tekst in notatki:
                self.tresc.addWidget(Karta(pion(Komunikat(self.styl, "informacja", tekst)), 6))
        for poziom, tytul in TYTULY.items():
            uwagi = [u for u in r.uwagi if u.poziom == poziom and u.kod != "niepotwierdzony"]
            self._grupa(tytul, uwagi)
        self._grupa("Wymiary do potwierdzenia", r.niepotwierdzone)
        self._montaz()
        if inne:
            s = Sekcja("Do kupienia albo ucięcia", False)
            self.tresc.addWidget(s.dodaj(*(etykieta(f"{ile} × {opis}".replace(".", ","), zawijaj=True) for ile, opis in inne)))
        self.tresc.addStretch(1)

    def _montaz(self):
        s = Sekcja("Kolejność montażu", False)
        for i, k in enumerate(self._pokazane[1], 1):
            s.dodaj(pion(etykieta(f"{i}. {k.tytul}", zawijaj=True), etykieta(k.opis, "trzeci", True), odstep=0))
        self.tresc.addWidget(s.dodaj(etykieta("Demontaż w odwrotnej kolejności.", "trzeci", True)))

    def _stan(self, r):
        if r.bledy:
            return Komunikat(self.styl, "blad", f"Eksport końcowy zablokowany, błędy: {len(r.bledy)}. Eksport próbny jest możliwy.")
        if r.niepotwierdzone:
            return Komunikat(self.styl, "ostrzezenie", f"Geometria jest kompletna. Eksport końcowy odblokuje potwierdzenie wymiarów: {len(r.niepotwierdzone)}.")
        return Komunikat(self.styl, "gotowe", "Obudowa gotowa do eksportu końcowego.")

    def _grupa(self, tytul, uwagi):
        if not uwagi:
            return
        self.tresc.addWidget(etykieta(f"{tytul} ({len(uwagi)})", "drugi"))
        for u in uwagi:
            karta = Karta(pion(Komunikat(self.styl, u.poziom, u.tresc)), 6)
            if u.element:
                karta.setCursor(Qt.PointingHandCursor)
                karta.setToolTip("Kliknij, aby zaznaczyć element")
                karta.klik.connect(lambda i=u.element: self.sesja.zaznacz([i]))
            self.tresc.addWidget(karta)
