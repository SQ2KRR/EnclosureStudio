"""Rysunki do przycisków wyboru kształtu i profilu.

Rysuje je program, w barwach bieżącego motywu. Przekrój profilu powstaje z jego liczb (ścianka, dno, pokrywa, promień),
więc po zmianie profilu w projekt.PROFILE rysunek nie może się z nim rozejść.
"""

from ..rdzen import projekt as pr
from .qt import Qt, QtCore, QtGui
from enclosure_studio import wyglad

ROZMIAR = (60, 40)
GESTOSC = 2          # rysunek dwa razy gęstszy niż przycisk: ostry także na ekranach o dużej gęstości


def _plotno():
    obraz = QtGui.QPixmap(ROZMIAR[0] * GESTOSC, ROZMIAR[1] * GESTOSC)
    obraz.setDevicePixelRatio(GESTOSC)
    obraz.fill(Qt.transparent)
    malarz = QtGui.QPainter(obraz)
    malarz.setRenderHint(QtGui.QPainter.Antialiasing)
    return obraz, malarz


def _pioro(malarz, barwa, grubosc=1.4):
    malarz.setPen(QtGui.QPen(QtGui.QColor(barwa), grubosc, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))


def _pudelko(m, k):
    m.setBrush(QtGui.QColor(k["podniesienie"]))
    m.drawRoundedRect(QtCore.QRectF(8, 14, 44, 20), 3, 3)
    m.setBrush(QtGui.QColor(k["odcien"]))
    m.drawRoundedRect(QtCore.QRectF(6, 8, 48, 8), 3, 3)
    m.setBrush(QtGui.QColor(k["akcent"]))
    for x in (11, 49):
        m.drawEllipse(QtCore.QPointF(x, 12), 1.5, 1.5)


def _rura(m, k):
    m.setBrush(QtGui.QColor(k["podniesienie"]))
    m.drawRect(QtCore.QRectF(12, 10, 36, 20))
    m.setBrush(QtGui.QColor(k["odcien"]))
    for x in (12, 48):
        m.drawEllipse(QtCore.QPointF(x, 20), 5, 10)
    m.setBrush(QtGui.QColor(k["akcent"]))
    m.drawEllipse(QtCore.QPointF(48, 20), 1.6, 3.2)


def _szuflady(m, k):
    m.setBrush(QtGui.QColor(k["podniesienie"]))
    m.drawRoundedRect(QtCore.QRectF(12, 4, 36, 32), 2, 2)
    for y in (7, 17, 27):
        m.setBrush(QtGui.QColor(k["odcien"]))
        m.drawRect(QtCore.QRectF(15, y, 30, 7))
        _pioro(m, k["akcent"], 1.8)
        m.drawLine(QtCore.QPointF(26, y + 3.5), QtCore.QPointF(34, y + 3.5))
        _pioro(m, k["tekst"])


def _radio(m, k):
    m.setBrush(Qt.NoBrush)
    m.drawArc(QtCore.QRectF(6, 2, 10, 14), 0, 180 * 16)
    m.drawArc(QtCore.QRectF(44, 2, 10, 14), 0, 180 * 16)
    m.setBrush(QtGui.QColor(k["podniesienie"]))
    m.drawRoundedRect(QtCore.QRectF(6, 9, 48, 26), 2, 2)
    m.setBrush(QtGui.QColor(k["odcien"]))
    m.drawRect(QtCore.QRectF(11, 14, 18, 9))
    m.setBrush(QtGui.QColor(k["akcent"]))
    m.drawEllipse(QtCore.QPointF(42, 20), 6, 6)
    m.setBrush(QtGui.QColor(k["podniesienie"]))
    for x in (13, 20, 27):
        m.drawEllipse(QtCore.QPointF(x, 29), 1.8, 1.8)


KSZTALTY = {"prostokatna": _pudelko, "rurowa": _rura, "szufladowa": _szuflady, "radiowa": _radio}


def ksztaltow():
    """{kształt: QPixmap}"""
    k, wynik = wyglad.barwy(), {}
    for klucz, rysuj in KSZTALTY.items():
        obraz, malarz = _plotno()
        _pioro(malarz, k["tekst"])
        rysuj(malarz, k)
        malarz.end()
        wynik[klucz] = obraz
    return wynik


def _przekroj(m, k, profil):
    """Przekrój przez pudełko w jednej skali dla wszystkich profili: widać, który ma grubsze ścianki, pokrywę i naroża."""
    wymiary = pr.PROFILE[profil][1]
    skala = 2.2                                  # px na milimetr ścianki; przekrój jest schematem, nie rysunkiem w skali
    sciana, dno, pokrywa = (wymiary[n] * skala for n in ("sciana", "dno", "pokrywa"))
    promien = wymiary["promien"] * 1.2
    wysokosc = 22 if profil == "plaska" else 30
    gora = (ROZMIAR[1] - wysokosc) / 2
    korpus = QtGui.QPainterPath()
    korpus.addRoundedRect(QtCore.QRectF(7, gora + pokrywa, 46, wysokosc - pokrywa), promien, promien)
    wnetrze = QtGui.QPainterPath()
    wnetrze.addRect(QtCore.QRectF(7 + sciana, gora + pokrywa - 1, 46 - 2 * sciana, wysokosc - pokrywa - dno + 1))
    m.setBrush(QtGui.QColor(k["podniesienie"]))
    m.drawPath(korpus.subtracted(wnetrze))
    m.setBrush(QtGui.QColor(k["odcien"]))
    m.drawRoundedRect(QtCore.QRectF(5, gora, 50, pokrywa), min(promien, pokrywa / 2), min(promien, pokrywa / 2))
    m.setPen(Qt.NoPen)
    m.setBrush(QtGui.QColor(k["akcent"]))
    if profil in ("uszczelniana", "terenowa"):     # uszczelka pod pokrywą
        for x in (7 + sciana / 2, 53 - sciana / 2):
            m.drawEllipse(QtCore.QPointF(x, gora + pokrywa), 1.9, 1.9)
    if profil in ("wzmocniona", "terenowa"):       # żebra przy dnie
        for x in (20, 30, 40):
            m.drawRect(QtCore.QRectF(x - .8, gora + wysokosc - dno - 5, 1.6, 5))
    if profil == "terenowa":                       # nakładki na naroża
        for x in (4, 51):
            m.drawRoundedRect(QtCore.QRectF(x, gora + wysokosc - 7, 5, 8), 2, 2)


def profili():
    """{profil: QPixmap}"""
    k, wynik = wyglad.barwy(), {}
    for klucz in pr.PROFILE:
        obraz, malarz = _plotno()
        _pioro(malarz, k["tekst"], 1.2)
        _przekroj(malarz, k, klucz)
        malarz.end()
        wynik[klucz] = obraz
    return wynik
