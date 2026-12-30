"""Zdjęcie płytki w kreatorze podzespołu: prostowanie po czterech narożach i wskazywanie elementów w milimetrach."""

import math

from ..rdzen import karta
from .qt import Qt, QtCore, QtGui, QtWidgets, Signal
from enclosure_studio.jezyk import T, znak

P, PF = QtCore.QPointF, QtGui.QPolygonF
MARGINES, UCHWYT, LUPA = 26, 9, 130
DLUZSZY_BOK = 1600           # px wyprostowanego zdjęcia; tyle wystarcza na planszy i nie rozdyma biblioteki
PROSTOKATY = {"elementy": ("dlugosc", "szerokosc"), "ekran": ("szerokosc", "wysokosc"), "antena": ("dlugosc", "szerokosc")}
BARWY = {"otwory": "#4FB3FF", "elementy": "#C9A227", "zlacza": "#FF8A3D", "przyciski": "#E8556D", "diody": "#7BD88F", "wyprowadzenia": "#B79CFF", "ekran": "#4FD1C5", "antena": "#D66BFF"}


def wyprostuj(obraz, naroza, dl, szer, odbij=False):
    """Zdjęcie przycięte do krawędzi laminatu i pozbawione perspektywy; `naroza` od lewego górnego, zgodnie z zegarem."""
    skala = DLUZSZY_BOK / max(dl, szer)
    w, h = max(round(dl * skala), 1), max(round(szer * skala), 1)
    t = QtGui.QTransform.quadToQuad(PF(naroza), PF([P(0, 0), P(w, 0), P(w, h), P(0, h)]))
    t = t[1] if isinstance(t, tuple) else t
    if t is None:
        return None
    wynik = QtGui.QImage(w, h, QtGui.QImage.Format_RGB32)
    wynik.fill(Qt.black)
    p = QtGui.QPainter(wynik)
    p.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
    if odbij:
        p.translate(w, 0)
        p.scale(-1, 1)
    p.setTransform(t, True)
    p.drawImage(0, 0, obraz)
    p.end()
    return wynik


def proporcja(naroza):
    """Szerokość płytki podzielona przez jej długość, ze średniej przeciwległych boków."""
    boki = [math.hypot(naroza[i].x() - naroza[(i + 1) % 4].x(), naroza[i].y() - naroza[(i + 1) % 4].y()) for i in range(4)]
    return (boki[1] + boki[3]) / max(boki[0] + boki[2], 1e-6)


class PlanszaKarty(QtWidgets.QWidget):
    dodano = Signal(str, object)         # (lista, {pole: wartość}) wskazane na zdjęciu
    wybrano = Signal(str, int)
    przesunieto = Signal(str, int, float, float)
    przesunieto_naroze = Signal()

    def __init__(self, styl):
        super().__init__()
        self.styl, self.k, self.strona = styl, karta.nowa(), "gora"
        self.zdjecia, self.proste, self.naroza = {}, {}, {}      # strona → surowe zdjęcie, wyprostowane, cztery naroża
        self.tryb, self.zaznaczone, self._chwyt, self._od, self._kursor = "zaznacz", None, None, None, None
        self.setMinimumSize(520, 420)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(T("Zdjęcie płytki"))

    # ---- stan

    def ustaw_zdjecie(self, strona, obraz):
        self.zdjecia[strona], self.strona = obraz, strona
        w, h = obraz.width(), obraz.height()
        self.naroza[strona] = [P(0.1 * w, 0.1 * h), P(0.9 * w, 0.1 * h), P(0.9 * w, 0.9 * h), P(0.1 * w, 0.9 * h)]
        self.proste.pop(strona, None)
        self.update()

    @property
    def zaznaczanie_narozy(self):
        return self.strona in self.zdjecia and self.strona not in self.proste

    @property
    def wymiary(self):
        """Płytka w mm; dopóki nie podano wymiarów, rysujemy umowną, żeby było na czym wskazywać."""
        dl, szer = (karta.wartosc(self.k["plytka"].get(n)) for n in ("dlugosc", "szerokosc"))
        return dl or 60.0, szer or 40.0

    def wyprostuj(self):
        obraz = wyprostuj(self.zdjecia[self.strona], self.naroza[self.strona], *self.wymiary, odbij=self.strona == "dol")
        if obraz is not None:
            self.proste[self.strona] = obraz
        self.update()

    def popraw_naroza(self):
        self.proste.pop(self.strona, None)
        self.update()

    # ---- przeliczanie

    def _obraz(self):
        """(skala, przesunięcie) surowego zdjęcia w oknie."""
        q = self.zdjecia[self.strona]
        s = min((self.width() - 2 * MARGINES) / q.width(), (self.height() - 2 * MARGINES) / q.height())
        return s, P((self.width() - s * q.width()) / 2, (self.height() - s * q.height()) / 2)

    def _uklad(self):
        dl, szer = self.wymiary
        s = min((self.width() - 6 * MARGINES) / dl, (self.height() - 4 * MARGINES) / szer)
        return s, (self.width() - s * dl) / 2, (self.height() + s * szer) / 2

    def na_ekran(self, x, y):
        s, x0, y0 = self._uklad()
        return P(x0 + s * (self.wymiary[0] - x if self.strona == "dol" else x), y0 - s * y)

    def na_mm(self, punkt):
        s, x0, y0 = self._uklad()
        x = (punkt.x() - x0) / s
        return self.wymiary[0] - x if self.strona == "dol" else x, (y0 - punkt.y()) / s

    # ---- mysz

    @staticmethod
    def _punkt(z):
        return z.position() if hasattr(z, "position") else P(z.pos())

    def mousePressEvent(self, z):
        punkt = self._punkt(z)
        if self.zaznaczanie_narozy:
            s, o = self._obraz()
            odleglosci = [math.hypot(q.x() * s + o.x() - punkt.x(), q.y() * s + o.y() - punkt.y()) for q in self.naroza[self.strona]]
            # Najbliższe naroże łapie się z każdego miejsca, więc nie trzeba trafić w mały kwadrat.
            self._chwyt = odleglosci.index(min(odleglosci))
            self._przesun_naroze(punkt)
            return
        self._od = self.na_mm(punkt)
        if self.tryb == "zaznacz":
            self._chwyt = self.zaznaczone = self._trafiony(punkt)
            self.wybrano.emit(*(self.zaznaczone or ("", -1)))
        self.update()

    def mouseMoveEvent(self, z):
        self._kursor = self._punkt(z)
        if self.zaznaczanie_narozy and self._chwyt is not None:
            self._przesun_naroze(self._kursor)
        elif self._chwyt is not None and self._od is not None:
            x, y = self.na_mm(self._kursor)
            self.przesunieto.emit(*self._chwyt, x - self._od[0], y - self._od[1])
            self._od = x, y
        self.update()

    def mouseReleaseEvent(self, z):
        punkt, chwyt, self._chwyt = self._punkt(z), self._chwyt, None
        if self.zaznaczanie_narozy:
            self.update()
            if chwyt is not None:
                self.przesunieto_naroze.emit()
            return
        if self.tryb != "zaznacz" and self._od is not None:
            self._wskaz(self._od, self.na_mm(punkt))
        self._od = None
        self.update()

    def _przesun_naroze(self, punkt):
        s, o = self._obraz()
        q = self.zdjecia[self.strona]
        self.naroza[self.strona][self._chwyt] = P(min(max((punkt.x() - o.x()) / s, 0), q.width()), min(max((punkt.y() - o.y()) / s, 0), q.height()))
        self._kursor = punkt
        self.update()

    def _wskaz(self, a, b):
        """Klik daje punkt, przeciągnięcie prostokąt; złącze przykleja się do najbliższej krawędzi."""
        dl, szer = self.wymiary
        if self.tryb in PROSTOKATY:
            x, y, w, h = min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1])
            if w < 0.5 or h < 0.5:
                return
            poziomo, pionowo = PROSTOKATY[self.tryb]
            self.dodano.emit(self.tryb, {"x": x, "y": y, poziomo: w, pionowo: h})
            return
        x, y = min(max(b[0], 0.0), dl), min(max(b[1], 0.0), szer)
        if self.tryb == "zlacza":
            krawedz = min((x, "lewa"), (dl - x, "prawa"), (y, "dolna"), (szer - y, "gorna"))[1]
            self.dodano.emit("zlacza", {"krawedz": krawedz, "srodek": y if krawedz in ("lewa", "prawa") else x})
            return
        self.dodano.emit(self.tryb, {"x": x, "y": y})

    def _trafiony(self, punkt):
        kandydaci = []
        for lista, i, q in self.pozycje():
            obszar = self._obszar(lista, q).adjusted(-6, -6, 6, 6)
            if obszar.contains(punkt):
                kandydaci.append((obszar.width() * obszar.height(), lista, i))
        return min(kandydaci)[1:] if kandydaci else None

    # ---- rysunek

    def pozycje(self):
        """(lista, numer, opis) wszystkiego, co widać z tej strony płytki."""
        for lista in ("elementy", "zlacza", "otwory", "przyciski", "diody", "wyprowadzenia"):
            for i, q in enumerate(self.k.get(lista) or []):
                if q.get("strona", "gora") == self.strona or lista in ("otwory", "zlacza", "wyprowadzenia"):
                    yield lista, i, q
        for lista in ("ekran", "antena"):
            if self.k.get(lista) and self.strona == "gora":
                yield lista, 0, self.k[lista]

    def _obszar(self, lista, q):
        w = lambda n, d=0.0: karta.wartosc(q.get(n)) if karta.wartosc(q.get(n)) is not None else d
        if lista == "zlacza":
            return self._obszar_zlacza(q, w)
        if lista in PROSTOKATY:
            dl, szer = (w(n, 1.0) for n in PROSTOKATY[lista])
            return QtCore.QRectF(self.na_ekran(w("x"), w("y")), self.na_ekran(w("x") + dl, w("y") + szer)).normalized()
        r = w("srednica", 2.0) / 2 if lista == "otwory" else 1.0
        return QtCore.QRectF(self.na_ekran(w("x") - r, w("y") - r), self.na_ekran(w("x") + r, w("y") + r)).normalized()

    def _obszar_zlacza(self, q, w):
        dl, szer = self.wymiary
        domyslna = karta.USB[q["rodzaj"]][1][0] if q["rodzaj"] in karta.USB else 7.0
        polowa, s, wystaje = w("szerokosc", w("srednica", domyslna)) / 2, w("srodek"), w("wystaje", 1.0)
        os_, zwrot = karta.KRAWEDZIE[q["krawedz"]]
        granica = (dl, szer)[os_] if zwrot > 0 else 0.0
        a, b = sorted((granica - zwrot * 5.0, granica + zwrot * max(wystaje, 0.3)))
        x0, x1, y0, y1 = (a, b, s - polowa, s + polowa) if os_ == 0 else (s - polowa, s + polowa, a, b)
        return QtCore.QRectF(self.na_ekran(x0, y0), self.na_ekran(x1, y1)).normalized()

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHints(QtGui.QPainter.Antialiasing | QtGui.QPainter.SmoothPixmapTransform)
        p.fillRect(self.rect(), self.styl["zaglebienie"])
        if self.zaznaczanie_narozy:
            self._rysuj_naroza(p)
        else:
            self._rysuj_plytke(p)
        p.end()

    def _rysuj_naroza(self, p):
        s, o = self._obraz()
        obraz = self.zdjecia[self.strona]
        p.drawImage(QtCore.QRectF(o.x(), o.y(), s * obraz.width(), s * obraz.height()), obraz)
        punkty = [P(q.x() * s + o.x(), q.y() * s + o.y()) for q in self.naroza[self.strona]]
        p.setPen(QtGui.QPen(self.styl["akcent"], 2))
        p.setBrush(self.styl.polprzezroczysta("akcent", 30))
        p.drawPolygon(PF(punkty))
        p.setBrush(self.styl["akcent"])
        for i, q in enumerate(punkty):
            r = UCHWYT if i == self._chwyt else UCHWYT - 3
            p.drawRect(QtCore.QRectF(q.x() - r, q.y() - r, 2 * r, 2 * r)) if self._chwyt is None else p.drawEllipse(q, 3, 3)
        if self._chwyt is not None:
            self._rysuj_lupe(p, obraz, self.naroza[self.strona][self._chwyt])

    def _rysuj_lupe(self, p, obraz, punkt):
        """Powiększenie miejsca pod kursorem, bo palec albo strzałka zasłania sam róg płytki."""
        s, _ = self._obraz()
        pole = LUPA / (4 * s)
        cel = QtCore.QRectF(8, 8, LUPA, LUPA) if self._kursor is None or self._kursor.x() > self.width() / 2 else QtCore.QRectF(self.width() - LUPA - 8, 8, LUPA, LUPA)
        p.fillRect(cel, self.styl["powierzchnia"])
        p.drawImage(cel, obraz, QtCore.QRectF(punkt.x() - pole / 2, punkt.y() - pole / 2, pole, pole))
        p.setPen(QtGui.QPen(self.styl["akcent"], 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(cel)
        c = cel.center()
        p.drawLine(P(c.x() - 14, c.y()), P(c.x() + 14, c.y()))
        p.drawLine(P(c.x(), c.y() - 14), P(c.x(), c.y() + 14))

    def _rysuj_plytke(self, p):
        dl, szer = self.wymiary
        cel = QtCore.QRectF(self.na_ekran(0, szer), self.na_ekran(dl, 0)).normalized()
        if self.strona in self.proste:
            p.save()
            if self.strona == "dol":
                # Zdjęcie spodu trzymamy odbite, w układzie płytki widzianej z góry, więc tu wraca do naturalnego widoku.
                p.translate(2 * cel.center().x(), 0)
                p.scale(-1, 1)
            p.drawImage(cel, self.proste[self.strona])
            p.restore()
        else:
            p.fillRect(cel, QtGui.QColor("#1F6B4A"))
        p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(cel)
        self._opisz_wymiary(p, cel)
        for lista, i, q in self.pozycje():
            self._rysuj_pozycje(p, lista, i, q)
        if self._od is not None and self.tryb in PROSTOKATY and self._kursor is not None:
            p.setPen(QtGui.QPen(QtGui.QColor(BARWY[self.tryb]), 2, Qt.DashLine))
            p.drawRect(QtCore.QRectF(self.na_ekran(*self._od), self._kursor).normalized())

    def _opisz_wymiary(self, p, cel):
        p.setPen(self.styl["tekst_drugi"])
        for n, prostokat in (("dlugosc", QtCore.QRectF(cel.left(), cel.bottom() + 6, cel.width(), 20)), ("szerokosc", QtCore.QRectF(cel.left() - 60, cel.top(), 54, cel.height()))):
            v = karta.wartosc(self.k["plytka"].get(n))
            tekst = f"{v:.1f} mm".replace(".", znak()) if v else T("podaj długość") if n == "dlugosc" else "?"
            p.drawText(prostokat, Qt.AlignCenter if n == "dlugosc" else Qt.AlignRight | Qt.AlignVCenter, tekst)

    def _rysuj_pozycje(self, p, lista, i, q):
        obszar, barwa, wybrany = self._obszar(lista, q), QtGui.QColor(BARWY[lista]), self.zaznaczone == (lista, i)
        wypelnienie = QtGui.QColor(barwa)
        wypelnienie.setAlpha(110 if wybrany else 55)
        p.setPen(QtGui.QPen(barwa, 3 if wybrany else 1.6))
        p.setBrush(wypelnienie)
        (p.drawEllipse if lista in ("otwory", "przyciski", "diody", "wyprowadzenia") else p.drawRect)(obszar)
        podpis = q.get("nazwa") or ("" if lista == "otwory" else karta.ZLACZA.get(q.get("rodzaj"), "ekran" if lista == "ekran" else "antena" if lista == "antena" else ""))
        if podpis:
            pole = QtCore.QRectF(p.fontMetrics().boundingRect(podpis)).adjusted(-4, -1, 4, 1)
            pole.moveCenter(P(obszar.center().x(), obszar.top() - pole.height() / 2 - 2))
            p.fillRect(pole, self.styl.polprzezroczysta("powierzchnia", 200))      # na jasnym zdjęciu sam tekst ginął
            p.setPen(self.styl["tekst"])
            p.drawText(pole, Qt.AlignCenter, podpis)
