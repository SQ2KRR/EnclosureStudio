"""Mały podgląd 3D bryły w oknie dialogowym: cieniowane trójkąty, które obraca się myszą."""

import math

from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import dymek
from .plansza import pozycja_myszy
from .qt import Qt, QtCore, QtGui, QtWidgets

SWIATLO = tuple(v / math.sqrt(0.3 ** 2 + 0.5 ** 2 + 0.81 ** 2) for v in (-0.3, 0.5, 0.81))      # z lewej, z góry i od widza
TLO, OTOCZENIE = 0.12, 0.38
OBEJMA, W_CZOLE = 1.2, 3.0   # o tyle szersza część otacza gałkę; tak głęboko sięga najbardziej wklęsłe czoło


class PodgladBryly(QtWidgets.QWidget):
    def __init__(self, styl):
        super().__init__()
        self.styl, self.trojkaty, self.obrot, self.pochylenie, self._od = styl, [], -30.0, 32.0, None
        self.setMinimumSize(300, 260)
        self.setCursor(Qt.OpenHandCursor)
        dymek(self, podp("podglad_bryly"))

    def pokaz(self, bryly):
        """`bryly` to [(kształt albo (punkty, trójkąty), barwa)], najpierw główna bryła; siatkę liczymy raz, obracanie tylko ją rzutuje."""
        self.trojkaty, glowna = [], bryly[0][0].BoundBox
        self.os = glowna.Center.x, glowna.Center.y
        siatki = [_siatka(s) for s, _ in bryly]
        szczyty, r_galki = [max(q[2] for q in punkty) for punkty, _ in siatki], max(glowna.XLength, glowna.YLength) / 2
        promienie = [max(math.hypot(q[0] - self.os[0], q[1] - self.os[1]) for q in punkty) for punkty, _ in siatki]
        # Opona też sięga prawie do czoła, ale jest pierścieniem dookoła gałki, a korbka i znak zajmują najwyżej jej promień.
        waskie = [max(max(q[i] for q in punkty) - min(q[i] for q in punkty) for i in (0, 1)) < 1.4 * r_galki for punkty, _ in siatki]
        self.na_wierzchu = [nr > 0 and szczyt > glowna.ZMax - W_CZOLE and waska for nr, (szczyt, waska) in enumerate(zip(szczyty, waskie))]
        # Świecący znak jest wpuszczony w czoło, więc widać tylko jego wierzch; korbka stoi nad czołem i widać ją całą.
        w_czole = [na_wierzchu and szczyt < glowna.ZMax + 0.5 for na_wierzchu, szczyt in zip(self.na_wierzchu, szczyty)]
        # Obejma otacza gałkę od dołu: jej tylna połowa jest za gałką, a przednia przed nią.
        self.dookola = [r > r_galki + OBEJMA and szczyt < glowna.ZMax - W_CZOLE for szczyt, r in zip(szczyty, promienie)]
        for nr, ((_, barwa), (punkty, scianki)) in enumerate(zip(bryly, siatki)):
            for a, b, c in scianki:
                n = _normalna(punkty[a], punkty[b], punkty[c])
                if w_czole[nr] and n and n[2] < 0.5:
                    continue
                if n and (nr == 0 or self.na_wierzchu[nr] or self.dookola[nr] or _z_zewnatrz(punkty[a], n, glowna.Center)):
                    self.trojkaty.append((punkty[a], punkty[b], punkty[c], n, QtGui.QColor(barwa), nr))
        self.update()

    def mousePressEvent(self, z):
        self._od = pozycja_myszy(z)

    def mouseMoveEvent(self, z):
        if self._od is None:
            return
        q = pozycja_myszy(z)
        self.obrot += (q.x() - self._od.x()) * 0.6
        self.pochylenie = min(max(self.pochylenie + (q.y() - self._od.y()) * 0.6, -89.0), 89.0)
        self._od = q
        self.update()

    def mouseReleaseEvent(self, _):
        self._od = None

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.fillRect(self.rect(), self.styl["powierzchnia"])
        if not self.trojkaty:
            p.end()
            return
        a, b = math.radians(self.obrot), math.radians(self.pochylenie)
        prawo = (math.cos(a), math.sin(a), 0.0)
        gora = (-math.sin(a) * math.sin(b), math.cos(a) * math.sin(b), math.cos(b))
        ku = (math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))
        rzut = lambda q, os: q[0] * os[0] + q[1] * os[1] + q[2] * os[2]
        srodek = [(min(q[i] for t in self.trojkaty for q in t[:3]) + max(q[i] for t in self.trojkaty for q in t[:3])) / 2 for i in range(3)]
        promien = max(math.dist(q, srodek) for t in self.trojkaty for q in t[:3])
        skala, x0, y0 = min(self.width(), self.height()) * 0.47 / promien, self.width() / 2, self.height() / 2
        widoczne = []
        # Długie trójkąty opony i gałki przeplatałyby się przy sortowaniu, więc oponę rysujemy całą po gałce, a korbkę po niej albo, od spodu, przed nią.
        warstwy = [0 if nr == 0 else 1 if ku[2] > 0 or not na_wierzchu else -1 for nr, na_wierzchu in enumerate(self.na_wierzchu)]
        for q1, q2, q3, n, barwa, nr in self.trojkaty:
            za_galka = warstwy[nr] and not self.na_wierzchu[nr] and (q1[0] - self.os[0]) * ku[0] + (q1[1] - self.os[1]) * ku[1] <= 0.0
            if rzut(n, ku) <= 0.0 or za_galka and not self.dookola[nr]:
                continue
            warstwa = -1 if za_galka else warstwy[nr]
            jasnosc = OTOCZENIE + (1 - OTOCZENIE) * max(rzut(n, prawo) * SWIATLO[0] + rzut(n, gora) * SWIATLO[1] + rzut(n, ku) * SWIATLO[2], 0.0) + TLO
            punkty = [QtCore.QPointF(x0 + rzut([u - v for u, v in zip(q, srodek)], prawo) * skala, y0 - rzut([u - v for u, v in zip(q, srodek)], gora) * skala) for q in (q1, q2, q3)]
            widoczne.append(((warstwa, rzut(q1, ku) + rzut(q2, ku) + rzut(q3, ku)), punkty, _cien(barwa, jasnosc)))
        # Cienka linia tej samej barwy zakrywa szpary między trójkątami, które zostawia wygładzanie.
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        for _, punkty, barwa in sorted(widoczne, key=lambda t: t[0]):
            p.setPen(QtGui.QPen(barwa, 0.8))
            p.setBrush(barwa)
            p.drawPolygon(QtGui.QPolygonF(punkty))
        p.end()


def _siatka(s):
    if isinstance(s, tuple):
        return s
    punkty, scianki = s.tessellate(0.15)
    return [(q.x, q.y, q.z) for q in punkty], scianki


def _normalna(a, b, c):
    u, v = [q - r for q, r in zip(b, a)], [q - r for q, r in zip(c, a)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    dl = math.sqrt(sum(q * q for q in n))
    return tuple(q / dl for q in n) if dl > 1e-9 else None


def _z_zewnatrz(punkt, n, srodek):
    """Fałsz dla ścian opony, które przylegają do gałki: spodu, wierzchu i wewnętrznego walca."""
    return abs(n[2]) < 0.9 and n[0] * (punkt[0] - srodek[0]) + n[1] * (punkt[1] - srodek[1]) > -0.3 * math.hypot(punkt[0] - srodek[0], punkt[1] - srodek[1])


def _cien(barwa, jasnosc):
    return QtGui.QColor(*(min(int(v * jasnosc), 255) for v in (barwa.red(), barwa.green(), barwa.blue())))
