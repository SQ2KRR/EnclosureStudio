"""Podgląd faktur na planszy i miniatury wzorów: ten sam rachunek, który tworzy siatkę do druku."""

import json

import numpy as np

from ..rdzen import faktury, powierzchnie, relief
from ..rdzen.konstrukcja import prostokat_napisu
from .qt import QtGui

NAJWIECEJ_WEZLOW = 420       # w dłuższym boku; gęściej nie widać, a suwak ma działać płynnie
WIDOKI = {"gora": "pokrywa", "dol": "dno", "przod": "przod", "tyl": "tyl", "lewo": "lewa", "prawo": "prawa"}


def _obraz(jasnosc, barwa, maska=None):
    """Barwna mapa bitowa z jasności 0…1; wiersze idą od dołu, a obraz od góry."""
    j = np.clip(0.30 + 1.25 * jasnosc, 0.0, 1.6)[::-1]
    kanaly = [np.clip(k * j, 0, 255).astype(np.uint8) for k in (barwa.blue(), barwa.green(), barwa.red())]
    alfa = np.full(j.shape, 255, np.uint8) if maska is None else np.where(maska[::-1], 255, 0).astype(np.uint8)
    dane = np.ascontiguousarray(np.stack([*kanaly, alfa], axis=-1))
    h, w = dane.shape[:2]
    # copy(): obraz nie może zależeć od tablicy, którą Python zaraz zwolni.
    return QtGui.QImage(dane.tobytes(), w, h, 4 * w, QtGui.QImage.Format_ARGB32).copy()


def miniatura(wzor, barwa, szer, wys, mm=13.0, ustawienia=None):
    """Kafelek wzoru w jego typowej podziałce; `mm` to szerokość pokazanego kawałka ścianki."""
    f = ustawienia or powierzchnie.domyslna(wzor)
    krok = mm / szer
    x, y = np.meshgrid((np.arange(szer) - szer / 2) * krok, (np.arange(wys) - wys / 2) * krok)
    h = faktury.wysokosci(f["wzor"], x, y, f) * f["glebokosc"]
    return _obraz(faktury.cieniowanie(h, krok), barwa)


class PodgladFaktur:
    """Obrazy lic obudowy; liczy tylko to, co się zmieniło od ostatniego rysowania."""

    def __init__(self):
        self._plan, self._zarysy, self._obrazy = None, {}, {}

    def lico(self, plan, nazwa, barwa):
        """(obraz, (x0, y0, x1, y1)) w układzie powierzchni."""
        if plan is not self._plan:
            self._plan, self._zarysy = plan, {}
        if nazwa not in self._zarysy:
            self._zarysy[nazwa] = powierzchnie.zarys(plan, nazwa, prostokat_napisu(plan))
        obrys, wyciecia = self._zarysy[nazwa]
        surowa = powierzchnie.przypisane(plan.projekt).get(nazwa)
        f = powierzchnie.dopasuj(plan, nazwa, surowa)[0] if surowa else None
        przeszkody = powierzchnie.przeszkody(plan, nazwa, wyciecia, f["tabliczka"] if f else True)
        klucz = (nazwa, barwa.rgb(), json.dumps(f, sort_keys=True), obrys.punkty.tobytes(), b"".join(w.punkty.tobytes() for w in wyciecia), repr(przeszkody))
        if klucz not in self._obrazy:
            if len(self._obrazy) > 24:
                self._obrazy.clear()
            self._obrazy[klucz] = _policz_lico(obrys, wyciecia, przeszkody, f, barwa)
        return self._obrazy[klucz]


    def otwory(self, nazwa):
        """Zarysy otworów ostatnio policzonego lica; dobudówki i napis nie są otworami."""
        return [w.punkty for w in self._zarysy[nazwa][1] if w.klasy[0] not in ("krawedzie", "napis")]


def _policz_lico(obrys, wyciecia, przeszkody, f, barwa):
    (x0, y0), (x1, y1) = obrys.punkty.min(axis=0), obrys.punkty.max(axis=0)
    krok = max(max(x1 - x0, y1 - y0) / NAJWIECEJ_WEZLOW, relief.krok_siatki(f, 0.8) if f else 0.25)
    siatka = relief.siatka_dla([obrys], krok)
    maska = relief.wewnatrz(siatka, [obrys])
    for w in wyciecia:
        if w.klasy[0] != "napis":
            maska &= ~relief.wewnatrz(siatka, [w])
    h = np.zeros(maska.shape)
    if f:
        h = relief.policz(siatka, [obrys], przeszkody, f, ((x0 + x1) / 2, (y0 + y1) / 2), wyciecia).wysokosc
    obraz = _obraz(faktury.cieniowanie(h, krok), barwa, maska)
    # Węzeł jest środkiem piksela, więc obraz sięga o pół kroku dalej niż skrajne węzły.
    return obraz, (siatka.x[0] - krok / 2, siatka.y[0] - krok / 2, siatka.x[-1] + krok / 2, siatka.y[-1] + krok / 2)
