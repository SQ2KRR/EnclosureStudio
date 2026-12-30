"""Przekrój prawdziwych brył na planszy: płaszczyzna równoległa do ekranu, przesuwana suwakiem."""

import FreeCAD as App
import MeshPart

from ..jezyk import znak
from ..bryly import elementy, zespol as zs
from ..bryly.prymitywy import granice
from .qt import QtCore, QtGui

ODCHYLKA = 0.05
BARWY = {"TPU": "akcent", "sztywny": "scianka", "przezroczysty": "tekst_drugi"}


class Przekroj:
    """Wycina kontury i pamięta je, dopóki nie zmieni się obudowa, widok albo położenie płaszczyzny.

    Cięcie brył nie może dziać się w trakcie malowania: nowsze jądro FreeCAD obsługuje wtedy zdarzenia okna,
    więc plansza malowałaby się wewnątrz własnego malowania. Dlatego `rysuj` korzysta tylko z gotowych konturów.
    """

    def __init__(self):
        self.zespol, self.ulamek, self._klucz, self._kontury, self._liczy = None, 0.5, None, [], False

    def zakres(self, rzut):
        """Najdalsza i najbliższa głębokość obudowy wzdłuż kierunku patrzenia."""
        plan = self.zespol.plan
        x0, y0, x1, y1 = plan.obrys_z_uszami
        z0, z1 = plan.zakres_z
        g = [rzut.glebokosc((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        return min(g), max(g)

    def glebokosc(self, rzut):
        a, b = self.zakres(rzut)
        # Dokładnie na licu przekrój jest nieokreślony, więc skrajne położenia lekko cofamy.
        return min(max(a + self.ulamek * (b - a), a + 0.05), b - 0.05)

    def opis(self, rzut):
        """Współrzędna płaszczyzny w układzie obudowy, np. „Z = 12,4 mm”."""
        i = next(n for n in range(3) if n not in rzut.osie)
        d = self.glebokosc(rzut) * rzut.ku_widzowi[i]
        return f"{'XYZ'[i]} = {d:.1f} mm".replace(".", znak())

    def _biezacy_klucz(self, rzut):
        return id(self.zespol), rzut.nazwa, round(self.glebokosc(rzut), 2)

    def gotowy(self, rzut):
        return self._klucz == self._biezacy_klucz(rzut)

    def kontury(self, rzut):
        """[(rodzaj, barwa, [wielokąty w układzie rzutu])] od części obudowy po podzespoły."""
        while not self.gotowy(rzut) and not self._liczy:
            klucz = self._biezacy_klucz(rzut)
            self._liczy = True
            try:
                self._kontury = list(self._policz(rzut, klucz[2]))
            finally:
                self._liczy = False
            self._klucz = klucz      # suwak mógł się w tym czasie przesunąć, wtedy pętla policzy jeszcze raz
        return self._kontury

    def _policz(self, rzut, d):
        n = App.Vector(*rzut.ku_widzowi)
        for u in self.zespol.plan.umieszczone.values():
            for s, barwa in zip(*elementy.model(u, True)):
                wielokaty = _przetnij(s, n, d, rzut)
                if wielokaty:
                    yield "element", barwa, wielokaty
        for klucz, s in self.zespol.czesci.items():
            wielokaty = _przetnij(s, n, d, rzut)
            if wielokaty:
                yield "czesc", BARWY[zs.material(klucz)], wielokaty

    def rysuj(self, p, rzut, na_ekran, styl):
        for rodzaj, barwa, wielokaty in self._kontury if self.gotowy(rzut) else ():
            s = QtGui.QPainterPath()
            s.setFillRule(QtCore.Qt.OddEvenFill)
            for w in wielokaty:
                s.addPolygon(QtGui.QPolygonF([na_ekran(u, v) for u, v in w]))
                s.closeSubpath()
            c = styl[barwa] if rodzaj == "czesc" else QtGui.QColor(barwa)
            p.setPen(QtGui.QPen(styl["tekst"] if rodzaj == "czesc" else c.lighter(150), 1.2 if rodzaj == "czesc" else 1))
            if rodzaj == "czesc":
                p.fillPath(s, c)
                p.fillPath(s, QtGui.QBrush(styl.polprzezroczysta("tekst", 70), QtCore.Qt.BDiagPattern))
                p.setBrush(QtCore.Qt.NoBrush)
            else:
                c.setAlpha(170)
                p.setBrush(c)
            p.drawPath(s)


def _przetnij(bryla, n, d, rzut):
    b = granice(bryla)
    rogi = [b.getPoint(i).dot(n) for i in range(8)]
    if not min(rogi) < d < max(rogi):
        return []
    druty = bryla.slice(n, d)
    # Płaszczyzna przecina spójną bryłę, więc brak konturów albo kontur w kawałkach to porażka jądra; zdarza się przy zwojach gwintu.
    udane = druty and all(len(drut.OrderedEdges) == len(drut.Edges) for drut in druty)
    lamane = [_lamana(drut) for drut in druty] if udane else _z_siatki(bryla, n, d)
    return [[rzut.punkt((q.x, q.y, q.z)) for q in punkty] for punkty in lamane if len(punkty) > 2]


def _z_siatki(bryla, n, d):
    siatka = MeshPart.meshFromShape(Shape=bryla, LinearDeflection=ODCHYLKA, AngularDeflection=0.5)
    # Małe odsunięcie, bo na płaszczyźnie leżącej dokładnie na ścianach siatka daje niedomknięte linie.
    return siatka.crossSections([(n * (d + 0.004), n)], 1e-3)[0]


def _lamana(drut):
    """Punkty kolejnych krawędzi; krawędź zapisaną w przeciwnym kierunku odwracamy po położeniu jej końców."""
    wynik = []
    for e in drut.OrderedEdges:
        punkty = e.discretize(QuasiDeflection=ODCHYLKA)
        if wynik and (punkty[0] - wynik[-1]).Length > (punkty[-1] - wynik[-1]).Length:
            punkty = punkty[::-1]
        elif not wynik and len(drut.Edges) > 1:
            nastepna = drut.OrderedEdges[1]
            konce = [v.Point for v in nastepna.Vertexes]
            if min((punkty[0] - k).Length for k in konce) < min((punkty[-1] - k).Length for k in konce):
                punkty = punkty[::-1]
        wynik += punkty[1:] if wynik else punkty
    return wynik
