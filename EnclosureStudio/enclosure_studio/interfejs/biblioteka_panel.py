"""Biblioteka podzespołów z miniaturami i okno wymiarów podzespołu."""

import copy
import re

from ..dokument.srodowisko import sciezka_zdjecia
from ..rdzen import biblioteka as bib
from ..rdzen.przestrzen import obejmij
from .kontrolki import Liczba, Sekcja, etykieta, guzik, oproznij, pion, poziom, przewijana
from .plansza import MIME
from .qt import Qt, QtCore, QtGui, QtWidgets, Signal

MINIATURA = QtCore.QSize(74, 50)


def miniatura(definicja, styl):
    """Prawdziwe zdjęcie, jeśli jest w dodatku, a w przeciwnym razie zwymiarowany rysunek."""
    plik = definicja.get("miniatura") or definicja.get("nakladki", {}).get("gora", {}).get("plik")
    if plik:
        obraz = QtGui.QPixmap(sciezka_zdjecia(plik))
        if not obraz.isNull():
            return obraz.scaled(2 * MINIATURA, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return _rysunek(definicja, styl)


def _rysunek(definicja, styl):
    mapa = QtGui.QPixmap(2 * MINIATURA)
    mapa.fill(Qt.transparent)
    if bib.brakujace(definicja):
        return mapa
    bryly = bib.Postac(definicja).bryly()
    od, do = obejmij(bryly)
    skala = min((mapa.width() - 8) / max(do[0] - od[0], 1), (mapa.height() - 8) / max(do[1] - od[1], 1))
    p = QtGui.QPainter(mapa)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.translate(mapa.width() / 2, mapa.height() / 2)
    p.scale(skala, -skala)
    p.translate(-(od[0] + do[0]) / 2, -(od[1] + do[1]) / 2)
    for b in sorted(bryly, key=lambda x: x.gora[2]):
        if b.rola in ("przewody", "rezerwa"):
            continue
        p.setPen(QtGui.QPen(styl["tekst_drugi"], 0))
        p.setBrush(QtGui.QColor(b.barwa))
        p.drawRect(QtCore.QRectF(b.dol[0], b.dol[1], b.gora[0] - b.dol[0], b.gora[1] - b.dol[1]))
    p.end()
    return mapa


class Kafel(QtWidgets.QFrame):
    """Podzespół do przeciągnięcia na planszę; podwójne kliknięcie dodaje go na środek."""

    dodaj = Signal(str)
    edytuj = Signal(str)

    def __init__(self, definicja, styl):
        super().__init__()
        self.typ, self._start = definicja["id"], None
        self.setProperty("rola", "karta")
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip(definicja["opis"] + "\n\nPrzeciągnij na planszę albo kliknij dwukrotnie.\nPrawy przycisk: wymiary i kopia własna.")
        obraz = QtWidgets.QLabel()
        mapa = miniatura(definicja, styl).scaled(2 * MINIATURA, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        mapa.setDevicePixelRatio(2.0)
        obraz.setPixmap(mapa)
        obraz.setFixedSize(MINIATURA)
        obraz.setAlignment(Qt.AlignCenter)
        nazwa = etykieta(definicja["skrot"])
        nazwa.setFont(styl.pismo(9, grube=True))
        nazwa.setStyleSheet("font-weight: 600;")
        opis = etykieta(self._wymiary(definicja), "trzeci", zawijaj=True)
        self.setLayout(poziom(obraz, pion(nazwa, opis, None, odstep=1), odstep=8, margines=6))
        self.layout().setStretch(1, 1)

    @staticmethod
    def _wymiary(d):
        braki = bib.brakujace(d)
        if braki:
            return f"brakuje wymiarów: {len(braki)}"
        od, do = obejmij(bib.Postac(d).bryly())
        dopisek = " · własny" if d.get("wlasny") else ""
        return " × ".join(f"{do[i] - od[i]:.1f}".rstrip("0").rstrip(".").replace(".", ",") for i in range(3)) + " mm" + dopisek

    def mousePressEvent(self, z):
        if z.button() == Qt.LeftButton:
            self._start = z.pos()

    def mouseMoveEvent(self, z):
        if self._start is None or (z.pos() - self._start).manhattanLength() < 6:
            return
        self._start = None
        dane = QtCore.QMimeData()
        dane.setData(MIME, QtCore.QByteArray(self.typ.encode("utf-8")))
        ciag = QtGui.QDrag(self)
        ciag.setMimeData(dane)
        # Własną ikonę przeciągania zastępuje obrys elementu rysowany na planszy w skali.
        pusta = QtGui.QPixmap(1, 1)
        pusta.fill(Qt.transparent)
        ciag.setPixmap(pusta)
        ciag.exec_(Qt.CopyAction) if hasattr(ciag, "exec_") else ciag.exec(Qt.CopyAction)

    def mouseDoubleClickEvent(self, _):
        self.dodaj.emit(self.typ)

    def contextMenuEvent(self, _):
        self.edytuj.emit(self.typ)


class PanelBiblioteki(QtWidgets.QWidget):
    dodaj = Signal(str)

    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl = sesja, styl
        self.szukaj = QtWidgets.QLineEdit()
        self.szukaj.setPlaceholderText("Szukaj podzespołu")
        self.szukaj.setClearButtonEnabled(True)
        self.szukaj.textChanged.connect(self.odswiez)
        self.lista = pion(odstep=6)
        obszar = przewijana(self.lista)
        self.lista.setContentsMargins(10, 4, 10, 10)
        wlasny = guzik("Nowy własny podzespół…", self._nowy)
        gora = pion(etykieta("Biblioteka", "tytul"), self.szukaj, margines=10)
        dol = pion(wlasny, margines=10)
        self.setLayout(pion(gora, obszar, dol, odstep=0))
        self.setFixedWidth(226)
        self.odswiez()

    def odswiez(self, *_):
        oproznij(self.lista)
        fraza = self.szukaj.text().strip().lower()
        for kategoria, podzespoly in self.sesja.biblioteka.kategorie().items():
            pasujace = [d for d in podzespoly if fraza in (d["nazwa"] + d["skrot"] + d["opis"]).lower()]
            if not pasujace:
                continue
            sekcja = Sekcja(kategoria)
            for d in pasujace:
                k = Kafel(d, self.styl)
                k.dodaj.connect(self.dodaj)
                k.edytuj.connect(self._edytuj)
                sekcja.dodaj(k)
            self.lista.addWidget(sekcja)
        for plik, blad in self.sesja.biblioteka.pominiete:
            self.lista.addWidget(etykieta(f"Pominięto {plik}: {blad}", "trzeci", zawijaj=True))
        self.lista.addStretch(1)

    def _nowy(self):
        self._edytuj("plytka_wlasna")

    def _edytuj(self, typ):
        okno = OknoWymiarow(self.sesja.biblioteka.podzespoly[typ], self, zapis_do_biblioteki=True)
        if okno.exec():
            self.sesja.biblioteka.zapisz_podzespol(okno.wynik())
            self.odswiez()


class OknoWymiarow(QtWidgets.QDialog):
    """Edycja wymiarów podzespołu: uzupełnienie braków przed dodaniem albo zapis kopii w bibliotece."""

    def __init__(self, definicja, rodzic, zapis_do_biblioteki=False):
        super().__init__(rodzic)
        self.definicja, self.zapis = copy.deepcopy(definicja), zapis_do_biblioteki
        self.setWindowTitle("Wymiary: " + definicja["nazwa"])
        self.setMinimumWidth(480)
        self.pola = {}
        uklad = pion(odstep=8)
        if zapis_do_biblioteki:
            self._pola_nazwy(uklad)
        for nazwa, w in self.definicja["wymiary"].items():
            if not isinstance(w["wartosc"], str):
                uklad.addLayout(self._wiersz(nazwa, w))
        uklad.addStretch(1)
        obszar = przewijana(uklad)
        obszar.setMinimumHeight(420)
        self.ok = guzik("Zapisz w mojej bibliotece" if zapis_do_biblioteki else "Dodaj do projektu", self.accept, "glowny")
        self.setLayout(pion(obszar, poziom(None, guzik("Anuluj", self.reject), self.ok, margines=10), odstep=0))
        self._sprawdz()

    def _pola_nazwy(self, uklad):
        wlasna = self.definicja.get("wlasny")
        self.nazwa = QtWidgets.QLineEdit(self.definicja["nazwa"] + ("" if wlasna else " (moja)"))
        self.nazwa.textChanged.connect(self._sprawdz)
        uklad.addLayout(poziom(etykieta("Nazwa"), self.nazwa))

    def _wiersz(self, nazwa, w):
        # Zero w tym polu znaczy „nie podano”; żaden wymiar biblioteki nie przyjmuje tu znaczenia zera.
        pole = Liczba(0, 500, w["wartosc"] or 0.0)
        pole.setSpecialValueText("podaj" if w["wartosc"] is None else "")
        pole.valueChanged.connect(self._sprawdz)
        self.pola[nazwa] = pole
        opis = etykieta(w["opis"], zawijaj=True)
        dopisek = bib.ZRODLA[w["zrodlo"]] + (f" · {w['uwaga']}" if w.get("uwaga") else "")
        lewa = pion(opis, etykieta(dopisek, "trzeci", zawijaj=True), odstep=0)
        wiersz = poziom(lewa, pole)
        wiersz.setStretch(0, 1)
        return wiersz

    def _sprawdz(self, *_):
        braki = [n for n, p in self.pola.items() if self.definicja["wymiary"][n]["wartosc"] is None and p.value() <= 0]
        nazwa_ok = not self.zapis or bool(self.nazwa.text().strip())
        self.ok.setEnabled((self.zapis or not braki) and nazwa_ok)

    def zmienione(self):
        """Wymiary różne od wyjściowych, gotowe do wpisania w element projektu."""
        wynik = {}
        for nazwa, pole in self.pola.items():
            stara = self.definicja["wymiary"][nazwa]["wartosc"]
            if pole.value() > 0 and (stara is None or abs(stara - pole.value()) > 1e-6):
                wynik[nazwa] = {"wartosc": pole.value(), "zrodlo": "potwierdzone"}
        return wynik

    def wynik(self):
        d = self.definicja
        for nazwa, w in self.zmienione().items():
            d["wymiary"][nazwa].update(w)
        if not d.get("wlasny"):
            d["id"] = _identyfikator(self.nazwa.text())
            d["skrot"] = self.nazwa.text().strip()[:18]
        d["nazwa"] = self.nazwa.text().strip()
        return d


def _identyfikator(nazwa):
    zamiana = str.maketrans("ąćęłńóśźż", "acelnoszz")
    rdzen = re.sub(r"[^a-z0-9]+", "_", nazwa.lower().translate(zamiana)).strip("_") or "podzespol"
    return f"wlasny_{rdzen}"
