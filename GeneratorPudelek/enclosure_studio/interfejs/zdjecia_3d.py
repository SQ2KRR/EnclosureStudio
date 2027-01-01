"""Obrazy gotowych brył z widoku FreeCAD: równoległy rzut z zadanego kierunku, wykadrowany co do milimetra."""

import math
import os
import tempfile
from dataclasses import dataclass

import FreeCAD as App
from pivy import coin

from .qt import QtGui

ZAPAS = 1.05                 # pas wokół brył, żeby nic nie dotykało brzegu obrazu
PROB = 14                    # tyle punktów części sprawdza się z każdej strony, zanim uzna się ją za schowaną
DALEKO, PRZY_POWIERZCHNI = 5000.0, 0.8
NAD_PUDLEM = 3.0             # wzór na ściance i bieżnik opony wystają poza pudło gładkiej części
KIERUNKI = {"izo": (0.62, -0.72, 0.42), "izo_lewo": (-0.72, -0.60, 0.42), "przod": (0, -1, 0), "tyl": (0, 1, 0), "prawo": (1, 0, 0), "gora": (0, 0, 1)}


@dataclass
class Zdjecie:
    obraz: object
    osie: tuple              # (w prawo, w górę) jako wektory
    srodek: tuple            # punkt w środku obrazu, w mm na osiach
    wysokosc: float          # tyle mm mieści się w pionie

    @property
    def mm_na_piksel(self):
        return self.wysokosc / self.obraz.height()

    def punkt(self, p):
        """Położenie punktu 3D na obrazie: ułamki szerokości i wysokości, od lewego górnego rogu."""
        szer = self.wysokosc * self.obraz.width() / self.obraz.height()
        u, v = (sum(a * b for a, b in zip(os, p)) for os in self.osie)
        return 0.5 + (u - self.srodek[0]) / szer, 0.5 - (v - self.srodek[1]) / self.wysokosc


class Aparat:
    """Na czas zdjęć ustawia kamerę po swojemu, a potem oddaje ją w tym samym położeniu."""

    def __init__(self, widok):
        self.widok = widok
        self.zaslony = []    # [(pudło, węzeł sceny)] tego, co może zasłonić inną część

    def __enter__(self):
        self._kamera, self._rodzaj = self.widok.getCamera(), self.widok.getCameraType()
        self.widok.setCameraType("Orthographic")
        return self

    def __exit__(self, *_):
        self.widok.setCameraType(self._rodzaj)
        self.widok.setCamera(self._kamera)

    def zrob(self, kierunek, granice, szer, wys, wysokosc=None):
        """`granice` to pudła wszystkiego, co ma być w kadrze; `wysokosc` narzuca skalę zamiast dopasowania."""
        z = App.Vector(*KIERUNKI[kierunek]).normalize()
        x = App.Vector(0, 0, 1).cross(z) if abs(z.z) < 0.99 else App.Vector(1, 0, 0)
        x.normalize()
        y = z.cross(x)
        naroza = [App.Vector(*(q[(n >> i) & 1][i] for i in range(3))) for q in granice for n in range(8)]
        us, vs, ws = ([n.dot(o) for n in naroza] for o in (x, y, z))
        srodek = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
        wysokosc = wysokosc or ZAPAS * max(max(vs) - min(vs), (max(us) - min(us)) * wys / szer)
        daleko = max(ws) - min(ws) + 100.0
        kamera = self.widok.getCameraNode()
        kamera.orientation.setValue(coin.SbRotation(*App.Rotation(x, y, z, "ZXY").Q))
        kamera.position.setValue(*(x * srodek[0] + y * srodek[1] + z * (max(ws) + daleko)))
        kamera.nearDistance, kamera.farDistance, kamera.focalDistance = daleko / 2, 3 * daleko, daleko
        kamera.height = wysokosc
        return Zdjecie(self._zapisz(szer, wys), (tuple(x), tuple(y)), srodek, wysokosc)

    def widoczne_konce(self, punkty, zdjecie):
        """Linia z numerem ma kończyć się na części, którą widać, a nie na takiej, którą w tym miejscu zasłania inna."""
        do_kamery = App.Vector(*zdjecie.osie[0]).cross(App.Vector(*zdjecie.osie[1]))
        krok = max(len(punkty) // PROB, 1)
        pierwszy = next((p for p in punkty[::krok] if self._widac(p, do_kamery)), None)
        if pierwszy is None:
            return punkty[0], punkty[-1]
        return pierwszy, next((p for p in punkty[::-krok] if self._widac(p, do_kamery)), pierwszy)

    def _widac(self, p, do_kamery):
        """Promień pyta tylko te części, przez których pudła przechodzi: siatka wzoru ma setki tysięcy trójkątów i pytana za każdym razem trwa pół minuty."""
        promien = coin.SoRayPickAction(coin.SbViewportRegion(100, 100))
        for pudlo, wezel in self.zaslony:
            if not _na_drodze(pudlo, p, do_kamery):
                continue
            promien.setRay(coin.SbVec3f(*(p + do_kamery * DALEKO)), coin.SbVec3f(*(do_kamery * -1.0)))
            promien.apply(wezel)
            trafienie = promien.getPickedPoint()
            if trafienie is not None and (App.Vector(*trafienie.getPoint().getValue()) - p).dot(do_kamery) >= PRZY_POWIERZCHNI:
                return False
        return True

    def _zapisz(self, szer, wys):
        katalog = tempfile.mkdtemp()
        plik = os.path.join(katalog, "widok.png")
        try:
            self.widok.saveImage(plik, szer, wys, "White")
            return QtGui.QImage(plik)
        finally:
            if os.path.exists(plik):
                os.remove(plik)
            os.rmdir(katalog)


def _na_drodze(pudlo, p, kierunek):
    """Czy półprosta z punktu `p` przechodzi przez pudło."""
    od, do = 0.0, DALEKO
    for a, b, x, v in zip(*pudlo, p, kierunek):
        a, b = a - NAD_PUDLEM - x, b + NAD_PUDLEM - x
        if abs(v) < 1e-9:
            if not a <= 0.0 <= b:
                return False
            continue
        od, do = max(od, min(a / v, b / v)), min(do, max(a / v, b / v))
    return od <= do


def skala(mm_na_mm_papieru):
    """Najbliższa zwykła podziałka, przy której rysunek się jeszcze mieści: 1:1, 1:2, 1:2,5…"""
    return next((s for s in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 7.5, 10.0) if s >= mm_na_mm_papieru - 1e-6), math.ceil(mm_na_mm_papieru))
