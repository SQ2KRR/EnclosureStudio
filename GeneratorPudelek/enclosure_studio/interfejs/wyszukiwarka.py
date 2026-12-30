"""Szukanie ustawień: jedno pole, które zna wszystkie zakładki, listy i narzędzia.

Spisu ustawień nie ma nigdzie w kodzie. Powstaje z kontrolek, które naprawdę są
w panelu, więc nowe pole samo trafia do wyników razem ze swoją podpowiedzią.
"""

from dataclasses import dataclass

from .kontrolki import OPIS, PODPOWIEDZ, Lista, PoleParametru, Sekcja, Wybor, dymek
from .qt import Qt, QtCore, QtWidgets, Signal
from ..rdzen.podpowiedzi import tekst as podp
from enclosure_studio.jezyk import T

NAJWIECEJ = 7
OGONKI = str.maketrans("ąćęłńóśźż", "acelnoszz")


@dataclass
class Trafienie:
    nazwa: str
    gdzie: str
    tresc: str                  # wszystko, po czym można znaleźć to ustawienie
    strona: str = ""
    sekcja: object = None
    widzet: object = None
    akcja: object = None        # zamiast pola: polecenie z menu


def _uprosc(tekst):
    return tekst.lower().translate(OGONKI)


def spis(strony, narzedzia):
    """Wszystkie trafienia: pola z podanych stron {klucz: (nazwa, widzet)} i polecenia [(nazwa, podpowiedź, akcja)]."""
    wynik = [Trafienie(nazwa.rstrip("…"), T("Narzędzia"), f"{nazwa} {podpowiedz}", akcja=akcja) for nazwa, podpowiedz, akcja in narzedzia]
    for klucz, (tytul, strona) in strony.items():
        for sekcja in strona.findChildren(Sekcja):
            wynik += [_trafienie(klucz, tytul, sekcja, w) for w in _kontrolki(sekcja)]
    return [t for t in wynik if t.nazwa]


def _kontrolki(sekcja):
    """Pola należące wprost do tej sekcji; przyciski wewnątrz `Wybor` opisuje on sam."""
    for w in sekcja.srodek.findChildren(QtWidgets.QWidget):
        if isinstance(w, (PoleParametru, Wybor, Lista)) or type(w) in (QtWidgets.QCheckBox, QtWidgets.QLineEdit) or type(w) is QtWidgets.QPushButton and not isinstance(w.parentWidget(), Wybor):
            yield w


def _trafienie(klucz, tytul, sekcja, w):
    nazwa = w.property(OPIS) or (w.text() if isinstance(w, QtWidgets.QAbstractButton) else w.placeholderText() if isinstance(w, QtWidgets.QLineEdit) else "")
    opcje = " ".join(g.text() for g in w.przyciski.values()) if isinstance(w, Wybor) else " ".join(w.itemText(i) for i in range(w.count())) if isinstance(w, Lista) else ""
    return Trafienie(nazwa.rstrip("…") or (sekcja.tytul if opcje else ""), f"{tytul} › {sekcja.tytul}", f"{nazwa} {sekcja.tytul} {opcje} {w.property(PODPOWIEDZ) or ''}", klucz, sekcja, w)


def znajdz(trafienia, fraza):
    """Najpierw te, które mają frazę w nazwie, potem w tytule sekcji, a na końcu w podpowiedzi."""
    slowa = _uprosc(fraza).split()
    pasujace = [t for t in trafienia if slowa and all(s in _uprosc(t.tresc) for s in slowa)]

    def waga(t):
        nazwa, gdzie = _uprosc(t.nazwa), _uprosc(t.gdzie)
        return (0 if all(s in nazwa for s in slowa) else 1 if all(s in nazwa + gdzie for s in slowa) else 2, not nazwa.startswith(slowa[0]))
    return sorted(pasujace, key=waga)[:NAJWIECEJ]


class Wyszukiwarka(QtWidgets.QWidget):
    wybrano = Signal(object)

    def __init__(self, zrodlo):
        """`zrodlo()` zwraca aktualny spis; liczymy go dopiero przy szukaniu, bo strona elementu zmienia się z zaznaczeniem."""
        super().__init__()
        self.zrodlo, self.trafienia, self._spis = zrodlo, [], None
        self.pole = dymek(QtWidgets.QLineEdit(), podp("szukaj_ustawienia"))
        self.pole.setPlaceholderText(T("Szukaj ustawienia, np. luz"))
        self.pole.setClearButtonEnabled(True)
        self.pole.textChanged.connect(self._szukaj)
        self.pole.returnPressed.connect(lambda: self._otworz(0))
        self.wyniki = QtWidgets.QListWidget()
        self.wyniki.setVisible(False)
        self.wyniki.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.wyniki.itemClicked.connect(lambda _: self._otworz(self.wyniki.currentRow()))
        uklad = QtWidgets.QVBoxLayout(self)
        uklad.setContentsMargins(0, 0, 0, 0)
        uklad.setSpacing(2)
        uklad.addWidget(self.pole)
        uklad.addWidget(self.wyniki)

    def _szukaj(self, fraza):
        if not fraza.strip():
            self._spis, self.trafienia = None, []
            self.wyniki.setVisible(False)
            return
        self._spis = self._spis or self.zrodlo()
        self.trafienia = znajdz(self._spis, fraza)
        self.wyniki.clear()
        for t in self.trafienia:
            self.wyniki.addItem(f"{t.nazwa}\n{t.gdzie}")
        if not self.trafienia:
            self.wyniki.addItem(T("Nic nie pasuje. Spróbuj innego słowa."))
        wysokosc = self.wyniki.sizeHintForRow(0) * self.wyniki.count() + 2 * self.wyniki.frameWidth() + 4
        self.wyniki.setFixedHeight(wysokosc)
        self.wyniki.setVisible(True)

    def _otworz(self, i):
        if not 0 <= i < len(self.trafienia):
            return
        trafienie = self.trafienia[i]
        self.pole.clear()
        QtCore.QTimer.singleShot(0, self, lambda: self.wybrano.emit(trafienie))
