"""Plansza jako pełnoprawna karta FreeCAD: oryginalne przyciski widoku, Cofnij i Zapisz działają na edytorze.

FreeCAD pyta aktywną kartę, które polecenia obsługuje (`onHasMsg`), i wysyła jej
wybrane (`onMsg`). Zwykłe okno Qt w obszarze kart takich pytań nie dostaje,
więc lupa i kostka trafiały do schowanego widoku 3D.

FreeCAD 1.1 wyłącza przyciski kostki, gdy aktywna karta nie jest widokiem 3D,
i nie pyta jej o zdanie. Dlatego `KostkaWidokow` trzyma je włączone, dopóki
plansza jest na wierzchu, i sama wykonuje kliknięcie. FreeCAD 26.3 pyta już
o wszystko.
"""

import FreeCADGui as Gui

from .qt import QtCore

WIDOKI = {"ViewTop": "gora", "ViewBottom": "dol", "ViewFront": "przod", "ViewRear": "tyl", "ViewLeft": "lewo", "ViewRight": "prawo", "ViewAxo": "izo"}
POLECENIA_KOSTKI = {"Std_ViewTop": "ViewTop", "Std_ViewBottom": "ViewBottom", "Std_ViewFront": "ViewFront", "Std_ViewRear": "ViewRear",
                    "Std_ViewLeft": "ViewLeft", "Std_ViewRight": "ViewRight", "Std_ViewIsometric": "ViewAxo"}


class WidokFreeCAD:
    """Obiekt, z którego FreeCAD robi kartę; `obsluga` to {polecenie: (czy dostępne, akcja)}."""

    def __init__(self, okno, obsluga):
        self._okno, self._obsluga = okno, obsluga

    def widget(self):
        return self._okno

    def onHasMsg(self, polecenie):
        dostepne, _ = self._obsluga.get(polecenie, (lambda: False, None))
        return bool(dostepne())

    def onMsg(self, polecenie):
        if polecenie not in self._obsluga:
            return False
        self._obsluga[polecenie][1]()
        return True


class KostkaWidokow(QtCore.QObject):
    """Ożywia przyciski kostki tam, gdzie FreeCAD przeznaczył je tylko dla widoku 3D."""

    def __init__(self, widok, na_wierzchu, rodzic):
        super().__init__(rodzic)
        self.widok, self.na_wierzchu, self._akcje = widok, na_wierzchu, []
        for nazwa, polecenie in POLECENIA_KOSTKI.items():
            opis = Gui.Command.get(nazwa)
            for akcja in opis.getAction() if opis else []:
                self._podepnij(akcja, polecenie)
        grupa = Gui.Command.get("Std_ViewGroup")
        for akcja in grupa.getAction() if grupa else []:
            if akcja.objectName() in POLECENIA_KOSTKI and akcja not in [a for a, _, _ in self._akcje]:
                self._podepnij(akcja, POLECENIA_KOSTKI[akcja.objectName()])
        self.wlacz()

    def _podepnij(self, akcja, polecenie):
        klik = lambda *_, p=polecenie: self._kliknieto(p)
        akcja.triggered.connect(klik)
        akcja.changed.connect(self.wlacz)
        self._akcje.append((akcja, klik, polecenie))

    def wlacz(self):
        """FreeCAD co chwilę sprawdza dostępność poleceń i gasi te przyciski; zapalamy je z powrotem."""
        if self.na_wierzchu():
            for akcja, _, _ in self._akcje:
                if not akcja.isEnabled():
                    akcja.setEnabled(True)

    def _kliknieto(self, polecenie):
        # W 26.3 FreeCAD sam przekazuje to polecenie; ustawienie tego samego widoku drugi raz niczego nie zmienia.
        if self.na_wierzchu():
            self.widok.onMsg(polecenie)

    def odepnij(self):
        for akcja, klik, _ in self._akcje:
            akcja.triggered.disconnect(klik)
            akcja.changed.disconnect(self.wlacz)
        self._akcje = []
