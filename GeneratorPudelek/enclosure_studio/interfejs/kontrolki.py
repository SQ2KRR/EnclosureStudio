"""Wspólne kontrolki paneli: pole z podziałką, wybór segmentowy, sekcja, karta, komunikat."""

import html
import math
import re

from .qt import Qt, QtCore, QtGui, QtWidgets, Signal
from .styl import STANY, ZNAKI
from enclosure_studio.jezyk import T, jezyk, znak
from enclosure_studio.panel_wspolny import oznacz_krok


def wielka(tekst):
    """Pierwsza litera wielka; reszta zostaje, bo w nazwach złączy są skróty."""
    return tekst[:1].upper() + tekst[1:]


def pl(wartosc, miejsca=1):
    """Liczba ze znakiem dziesiętnym języka sesji."""
    return f"{wartosc:.{miejsca}f}".replace(".", znak())


PODPOWIEDZ = "podpowiedz"      # własność z treścią dymka: zostaje także wtedy, gdy dymki są wyłączone, i czyta ją wyszukiwarka
OPIS = "opis"                  # własność z nazwą ustawienia, po której znajduje je wyszukiwarka
_dymki = {"wlaczone": True}


def z_przecinkami(tekst):
    """Znak dziesiętny tylko w liczbach: kropka po skrócie „ok.” i na końcu zdania zostaje kropką."""
    return re.sub(r"(?<=\d)\.(?=\d)", znak(), tekst)


def nazwij(widzet, opis):
    widzet.setProperty(OPIS, opis)
    return widzet


def dymek(widzet, tekst):
    """Podpowiedź po najechaniu myszą. Tekst sformatowany Qt łamie na wiersze, a zwykły ciągnąłby przez cały ekran."""
    widzet.setProperty(PODPOWIEDZ, tekst)
    widzet.setToolTip(_tresc_dymka(tekst))
    return widzet


def _w_dymku(tekst):
    return f"<qt>{html.escape(tekst)}</qt>".replace("\n", "<br>")


def _tresc_dymka(tekst):
    return _w_dymku(tekst) if tekst and _dymki["wlaczone"] else ""


def wlacz_dymki(tak):
    _dymki["wlaczone"] = bool(tak)
    for w in QtWidgets.QApplication.allWidgets():
        for cel in (w, *(w.actions() if isinstance(w, QtWidgets.QMenu) else ())):
            tekst = cel.property(PODPOWIEDZ)
            if tekst:
                cel.setToolTip(_tresc_dymka(tekst))


def dymki_wlaczone():
    return _dymki["wlaczone"]


def etykieta(tekst, rola="", zawijaj=False):
    e = QtWidgets.QLabel(tekst)
    if rola:
        e.setProperty("rola", rola)
    e.setWordWrap(zawijaj)
    return e


def guzik(tekst, akcja=None, rola="", podpowiedz="", wlacznik=False):
    g = QtWidgets.QPushButton(tekst)
    if rola:
        g.setProperty("rola", rola)
    if podpowiedz:
        dymek(g, podpowiedz)
    g.setCheckable(wlacznik)
    g.setAutoDefault(False)
    if akcja:
        g.clicked.connect(lambda *_: akcja())
    return g


def miejsce_na_pogrubienie(g):
    """Wybrany przycisk ma grubsze litery. Szerokość musi być w arkuszu, bo styl okna nadpisuje setMinimumWidth."""
    pismo = QtGui.QFont(g.font())
    pismo.setBold(True)
    return f"min-width: {QtGui.QFontMetrics(pismo).horizontalAdvance(g.text()) + 2}px;"


def menu(rodzic, pozycje):
    """Menu z listy (nazwa, podpowiedź, akcja); None wstawia linię, a lista zamiast akcji otwiera podmenu."""
    m = QtWidgets.QMenu(rodzic)
    m.setToolTipsVisible(True)
    for pozycja in pozycje:
        if pozycja is None:
            m.addSeparator()
            continue
        nazwa, podpowiedz, akcja = pozycja
        if isinstance(akcja, list):
            pod = menu(m, akcja)
            pod.setTitle(nazwa)
            m.addMenu(pod)
            continue
        a = m.addAction(nazwa)
        a.setToolTip(_tresc_dymka(podpowiedz))
        a.setProperty(PODPOWIEDZ, podpowiedz)
        a.triggered.connect(lambda *_, f=akcja: f())
    return m


def linia():
    f = QtWidgets.QFrame()
    f.setProperty("rola", "linia")
    return f


def pion(*widzety, odstep=6, margines=0):
    return _uloz(QtWidgets.QVBoxLayout(), widzety, odstep, margines)


def poziom(*widzety, odstep=6, margines=0):
    return _uloz(QtWidgets.QHBoxLayout(), widzety, odstep, margines)


def _uloz(uklad, widzety, odstep, margines):
    uklad.setSpacing(odstep)
    uklad.setContentsMargins(margines, margines, margines, margines)
    for w in widzety:
        if isinstance(w, QtWidgets.QLayout):
            uklad.addLayout(w)
        elif w is None:
            uklad.addStretch(1)
        else:
            uklad.addWidget(w)
    return uklad


def oproznij(uklad):
    while uklad.count():
        poz = uklad.takeAt(0)
        if poz.widget():
            poz.widget().hide()
            poz.widget().deleteLater()
        elif poz.layout():
            oproznij(poz.layout())


def _po_swojemu(tekst):
    """Kropka i przecinek znaczą to samo, niezależnie od języka."""
    return tekst.replace(",", ".").replace(".", znak())


class Liczba(QtWidgets.QDoubleSpinBox):
    """Pole liczbowe: przyjmuje przecinek i kropkę, nie reaguje na kółko, dopóki nie jest aktywne."""

    poprawiono = Signal(str)

    def __init__(self, od=-1e4, do=1e4, wartosc=0.0, jednostka="mm", miejsca=2, krok=0.1):
        super().__init__()
        self.setLocale(QtCore.QLocale("en_US" if jezyk() == "en" else "pl_PL"))
        self.setRange(od, do)
        self.setDecimals(miejsca)
        self.setSingleStep(krok)
        self.setSuffix(f" {T(jednostka)}" if jednostka else "")
        self.setValue(wartosc)
        self.setKeyboardTracking(False)
        self.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumWidth(86)
        self.poprawiono.connect(self._pokaz_poprawke)

    def wheelEvent(self, zdarzenie):
        if self.hasFocus():
            super().wheelEvent(zdarzenie)
        else:
            zdarzenie.ignore()

    def valueFromText(self, tekst):
        return super().valueFromText(_po_swojemu(tekst))

    def validate(self, tekst, pozycja):
        """Liczbę spoza zakresu można dopisać do końca; poprawi ją `fixup`, zamiast po cichu nie przyjmować klawiszy."""
        wynik = super().validate(_po_swojemu(tekst), pozycja)
        poza_zakresem = wynik[0] == QtGui.QValidator.Invalid and self._liczba(tekst) is not None
        return (QtGui.QValidator.Intermediate, *wynik[1:]) if poza_zakresem else wynik

    def fixup(self, tekst):
        """Zła wartość staje się najbliższą dozwoloną, a przy polu widać dlaczego."""
        wartosc = self._liczba(tekst)
        if wartosc is None or self.minimum() <= wartosc <= self.maximum():
            return super().fixup(tekst)
        dobra = min(max(wartosc, self.minimum()), self.maximum())
        zakres = T("{0} do {1}{2}").format(self.textFromValue(self.minimum()), self.textFromValue(self.maximum()), self.suffix())
        self.poprawiono.emit(T("Dozwolone od {0}. Wpisano najbliższą wartość: {1}{2}.").format(zakres, self.textFromValue(dobra), self.suffix()))
        return self.textFromValue(dobra) + self.suffix()

    def _liczba(self, tekst):
        try:
            return float(tekst.replace(self.suffix(), "").replace(" ", "").replace(",", "."))
        except ValueError:
            return None

    def _pokaz_poprawke(self, tresc):
        QtWidgets.QToolTip.showText(self.mapToGlobal(QtCore.QPoint(0, self.height())), _w_dymku(tresc), self, QtCore.QRect(), 5000)

    def textFromValue(self, wartosc):
        """Bez zbędnych zer: 2,4 zamiast 2,40."""
        tekst = f"{wartosc:.{self.decimals()}f}"
        if "." in tekst:
            tekst = tekst.rstrip("0").rstrip(".")
        return ("0" if tekst in ("-0", "") else tekst).replace(".", znak())

    def ustaw_cicho(self, wartosc):
        self.blockSignals(True)
        self.setValue(wartosc)
        self.blockSignals(False)


class SuwakSkali(QtWidgets.QWidget):
    """Suwak z podziałką jak na suwmiarce."""

    przesuwano = Signal(float)
    puszczono = Signal()

    def __init__(self, styl, od, do, wartosc, krok=0.1):
        super().__init__()
        self.styl, self.od, self.do, self.krok, self.wartosc = styl, od, do, krok, wartosc
        self.setFixedHeight(20)
        self.setCursor(Qt.SizeHorCursor)

    def ustaw(self, wartosc):
        self.wartosc = wartosc
        self.update()

    def _x(self, wartosc):
        return 6 + (min(max(wartosc, self.od), self.do) - self.od) / (self.do - self.od) * (self.width() - 12)

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        x = self._x(self.wartosc)
        ile = max(10, min(60, int((self.width() - 12) / 6)))
        for i in range(ile + 1):
            xi = 6 + i * (self.width() - 12) / ile
            p.setPen(QtGui.QPen(self.styl["akcent"] if xi <= x else self.styl["skala"], 1))
            p.drawLine(QtCore.QPointF(xi, 18), QtCore.QPointF(xi, 10 if i % 5 == 0 else 14))
        p.setPen(Qt.NoPen)
        p.setBrush(self.styl["akcent"])
        p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(x - 5, 1), QtCore.QPointF(x + 5, 1), QtCore.QPointF(x, 9)]))

    def _z_myszy(self, zdarzenie):
        t = (zdarzenie.position().x() if hasattr(zdarzenie, "position") else zdarzenie.x()) - 6
        surowa = self.od + max(0.0, min(1.0, t / max(self.width() - 12, 1))) * (self.do - self.od)
        self.wartosc = round(round(surowa / self.krok) * self.krok, 6)
        self.update()
        self.przesuwano.emit(self.wartosc)

    def mousePressEvent(self, zdarzenie):
        if zdarzenie.button() == Qt.LeftButton:
            self._z_myszy(zdarzenie)

    def mouseMoveEvent(self, zdarzenie):
        if zdarzenie.buttons() & Qt.LeftButton:
            self._z_myszy(zdarzenie)

    def mouseReleaseEvent(self, _):
        self.puszczono.emit()


class PoleParametru(QtWidgets.QWidget):
    """Opis, pole z dokładną wartością i suwak z podziałką. `zmieniono` niesie (wartość, czy ostateczna)."""

    zmieniono = Signal(float, bool)

    def __init__(self, styl, opis, jednostka, od, do, wartosc, podpowiedz="", suwak=True):
        super().__init__()
        nazwij(self, opis)
        self.pole = Liczba(od, do, wartosc, jednostka)
        self.pole.setMinimumWidth(92)      # szerokość własna zależy od zakresu, a pola pod sobą mają się równać
        self.pole.valueChanged.connect(self._z_pola)
        self.suwak = SuwakSkali(styl, od, do, wartosc, 1.0 if do - od > 60 else 0.1) if suwak else None
        nazwa = etykieta(opis, zawijaj=True)
        uklad = pion(poziom(nazwa, self.pole), odstep=1)
        uklad.itemAt(0).layout().setStretch(0, 1)
        if self.suwak:
            self.suwak.przesuwano.connect(self._z_suwaka)
            self.suwak.puszczono.connect(lambda: self.zmieniono.emit(self.pole.value(), True))
            uklad.addWidget(self.suwak)
        if podpowiedz:
            dymek(self, podpowiedz)
        self.setLayout(uklad)

    def _z_pola(self, wartosc):
        if self.suwak:
            self.suwak.ustaw(wartosc)
        self.zmieniono.emit(wartosc, True)

    def _z_suwaka(self, wartosc):
        self.pole.ustaw_cicho(wartosc)
        self.zmieniono.emit(wartosc, False)

    def ustaw(self, wartosc):
        if abs(self.pole.value() - wartosc) > 1e-6:
            self.pole.ustaw_cicho(wartosc)
        if self.suwak:
            self.suwak.ustaw(wartosc)


class Wybor(QtWidgets.QWidget):
    """Przyciski, z których wybrany jest dokładnie jeden; łamią się na kolejne wiersze."""

    wybrano = Signal(str)

    def __init__(self, opcje, biezaca=None, kolumny=0, ciasny=False, podpowiedz="", opis="", rysunki=None):
        """rysunki: {klucz: QPixmap} – obrazek przed nazwą opcji, tam gdzie wybór łatwiej rozpoznać wzrokiem niż przeczytać."""
        super().__init__()
        self.przyciski = {}
        nazwij(self, opis)
        if podpowiedz:
            dymek(self, podpowiedz)
        siatka = QtWidgets.QGridLayout(self)
        siatka.setContentsMargins(0, 0, 0, 0)
        siatka.setSpacing(4)
        kolumny = kolumny or len(opcje)
        for i, (klucz, opis) in enumerate(opcje.items()):
            g = guzik(opis, lambda k=klucz: self._klik(k), wlacznik=True)
            g.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
            if ciasny:
                g.setStyleSheet("padding: 5px;" + miejsce_na_pogrubienie(g))
            if rysunki and klucz in rysunki:
                g.setStyleSheet("padding-left: 3px; padding-right: 3px;")      # „Радиостанция” pogrubiona ledwo mieści się obok rysunku
                g.setIcon(QtGui.QIcon(rysunki[klucz]))
                g.setIconSize(rysunki[klucz].size() / rysunki[klucz].devicePixelRatio())
            self.przyciski[klucz] = g
            siatka.addWidget(g, i // kolumny, i % kolumny)
        self.ustaw(biezaca)

    @property
    def biezaca(self):
        return next((k for k, g in self.przyciski.items() if g.isChecked()), None)

    def _klik(self, klucz):
        self.ustaw(klucz)
        self.wybrano.emit(klucz)

    def ustaw(self, klucz):
        for k, g in self.przyciski.items():
            g.setChecked(k == klucz)


class Lista(QtWidgets.QComboBox):
    """Lista rozwijana z kluczami; kółko myszy nad nią przewija panel, a nie zmienia wartości."""

    wybrano = Signal(str)

    def __init__(self, opcje, biezaca=None, podpowiedz="", opis=""):
        super().__init__()
        nazwij(self, opis)
        if podpowiedz:
            dymek(self, podpowiedz)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setSizeAdjustPolicy(QtWidgets.QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(8)
        for klucz, opis in opcje.items():
            self.addItem(opis, klucz)
        self.ustaw(biezaca)
        self.activated.connect(lambda i: self.wybrano.emit(self.itemData(i)))

    def ustaw(self, klucz):
        i = self.findData(klucz)
        self.setCurrentIndex(max(i, 0))

    def wheelEvent(self, zdarzenie):
        zdarzenie.ignore()


class Sekcja(QtWidgets.QWidget):
    """Zwijana część panelu."""

    przelaczono = Signal(bool)

    def __init__(self, tytul, otwarta=True, podpowiedz=T("Zwija i rozwija tę część, żeby na ekranie zostało tylko to, czego teraz używasz.")):
        super().__init__()
        self.tytul, self.numer = tytul, 0      # numer nadaje tryb prosty; nagłówek rysuje moduł wspólny dodatków SQ2KRR
        self.naglowek = guzik("", self.przelacz, podpowiedz=podpowiedz)
        self.srodek = QtWidgets.QWidget()
        self.uklad = pion(odstep=8)
        self.uklad.setContentsMargins(0, 6, 0, 10)
        self.srodek.setLayout(self.uklad)
        self.setLayout(pion(self.naglowek, self.srodek, odstep=0))
        self.pokaz(otwarta)

    def pokaz(self, otwarta):
        self.otwarta = otwarta
        self.srodek.setVisible(otwarta)
        oznacz_krok(self.naglowek, self.tytul, self.numer, otwarta)

    def przelacz(self):
        self.pokaz(not self.otwarta)
        self.przelaczono.emit(self.otwarta)

    def dodaj(self, *widzety):
        for w in widzety:
            if isinstance(w, QtWidgets.QLayout):
                self.uklad.addLayout(w)
            else:
                self.uklad.addWidget(w)
        return self


class Karta(QtWidgets.QFrame):
    klik = Signal()

    def __init__(self, uklad=None, margines=8):
        super().__init__()
        self.setProperty("rola", "karta")
        if uklad:
            uklad.setContentsMargins(margines, margines, margines, margines)
            self.setLayout(uklad)

    def zaznacz(self, tak):
        self.setProperty("wybrana", "tak" if tak else "nie")
        self.style().unpolish(self)
        self.style().polish(self)

    def mouseReleaseEvent(self, zdarzenie):
        if zdarzenie.button() == Qt.LeftButton:
            self.klik.emit()
        super().mouseReleaseEvent(zdarzenie)


class Komunikat(QtWidgets.QWidget):
    """Treść ze znakiem stanu rozpoznawalnym po kształcie, nie tylko po barwie."""

    def __init__(self, styl, poziom_, tresc):
        super().__init__()
        znak = etykieta(ZNAKI[poziom_])
        znak.setStyleSheet(f"color: {styl.barwy[STANY[poziom_]]};")
        znak.setFixedWidth(14)
        self.tresc = etykieta(tresc, zawijaj=True)
        uklad = poziom(znak, self.tresc, odstep=6)
        uklad.setAlignment(znak, Qt.AlignTop)
        uklad.setStretch(1, 1)
        self.setLayout(uklad)


def przewijana(uklad):
    """Strona panelu z pionowym przewijaniem i bez poziomego."""
    srodek = QtWidgets.QWidget()
    srodek.setObjectName("Strona")
    uklad.setContentsMargins(12, 8, 12, 12)
    srodek.setLayout(uklad)
    obszar = QtWidgets.QScrollArea()
    obszar.setWidgetResizable(True)
    obszar.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    obszar.setWidget(srodek)
    return obszar


def wskaz(obszar, widzet, czas=1800):
    """Przewija stronę do kontrolki i na chwilę ją podświetla, żeby oko nie musiało jej szukać."""
    try:
        obszar.ensureWidgetVisible(widzet, 0, 60)
        strona = obszar.widget()      # ramka leży na przewijanej stronie, więc jedzie razem z kontrolką i dziedziczy jej styl
        ramka = QtWidgets.QFrame(strona)
        ramka.setAttribute(Qt.WA_TransparentForMouseEvents)
        ramka.setProperty("rola", "wskazanie")
        poczatek = widzet.mapTo(strona, QtCore.QPoint(-4, -3))
        ramka.setGeometry(QtCore.QRect(poczatek, widzet.size() + QtCore.QSize(8, 6)))
        ramka.show()
        # Zegar należy do ramki, więc znika razem z nią, gdy okno zostanie zamknięte wcześniej.
        QtCore.QTimer(ramka, singleShot=True, interval=czas, timeout=ramka.deleteLater).start()
    except RuntimeError:
        pass      # stronę przebudowano, zanim zdążyła się pokazać


def ladna_podzialka(zakres, ile=8):
    """Najbliższy krok 1/2/5·10ⁿ dający mniej więcej `ile` działek."""
    surowy = max(zakres / ile, 1e-6)
    rzad = 10 ** math.floor(math.log10(surowy))
    return next(k * rzad for k in (1, 2, 5, 10) if k * rzad >= surowy)
