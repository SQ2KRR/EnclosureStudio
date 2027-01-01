"""Przeciąganie gałek myszą na gotowym modelu: jadą po ściance, a blisko osi enkodera albo potencjometru same na nią wskakują.

Zdarzenia myszy bierze filtr na oknie 3D, zanim dostanie je FreeCAD. Dzięki temu gałkę da się złapać w każdym stylu
nawigacji, także w tych, w których lewy przycisk obraca widok. Mysz poza gałką działa jak zwykle.
"""

import copy
import math

import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin

from ..bryly.prymitywy import polozenie
from ..rdzen import galki
from ..rdzen.przestrzen import Uklad, iloczyn
from .qt import Qt, QtCore, QtWidgets
from .rysunek_galek import KOLEJNOSC
from .widok_3d import PRZECIETA, WNETRZE, ZLOZONA
from enclosure_studio.jezyk import T

RUCH, ZNACZNIKI = "ES_ruch_galki", "ES_osie"
PROG, ZASIEG = 4, 34.0             # piksele: od kiedy to przeciąganie i z jak daleka łapie oś
ZLOZONE = (ZLOZONA, WNETRZE, PRZECIETA)      # w rozłożonej obudowie osie nie są na swoich miejscach
BARWA_OSI, BARWA_CELU, BOKI = (0.37, 0.55, 0.07), (0.94, 0.54, 0.14), 48


class PrzesuwanieGalek(QtCore.QObject):
    def __init__(self, studio):
        super().__init__(studio)
        self.studio, self.okno, self.gest = studio, None, None

    def podepnij(self, podokno):
        """`podokno` to karta z widokiem 3D tej obudowy; to samo okno podpina się tylko raz."""
        widok = podokno.findChild(QtWidgets.QGraphicsView) if podokno else None
        nowe = widok.viewport() if widok else None
        if nowe is None or nowe is self.okno:
            return
        self.okno = nowe
        nowe.installEventFilter(self)

    # ---- zdarzenia

    def eventFilter(self, _okno, z):
        """Wyjątek w filtrze zablokowałby mysz w całym widoku, więc błąd kończy przeciąganie, a nie program."""
        try:
            return self._obsluz(z)
        except Exception as blad:  # noqa: BLE001
            App.Console.PrintWarning(f"{T('Przeciąganie gałki')}: {type(blad).__name__}: {blad}\n")
            self._sprzatnij()
            return False

    def _obsluz(self, z):
        rodzaj = z.type()
        if rodzaj == QtCore.QEvent.MouseButtonPress and z.button() == Qt.LeftButton and not z.modifiers():
            return self._chwyc(self._piksel(z))
        if self.gest is None:
            return False
        if rodzaj == QtCore.QEvent.MouseMove:
            self._przesun(self._piksel(z))
            return True
        if rodzaj == QtCore.QEvent.MouseButtonRelease:
            self._pusc()
            return True
        return rodzaj == QtCore.QEvent.MouseButtonDblClick

    def _piksel(self, z):
        """Widok 3D liczy piksele od lewego dolnego rogu i bez skalowania ekranu."""
        p, skala = z.position() if hasattr(z, "position") else z.pos(), self.okno.devicePixelRatioF()
        return p.x() * skala, (self.okno.height() - 1 - p.y()) * skala

    # ---- chwyt

    def _chwyc(self, q):
        s = self.studio.sesja
        if s.doc is None or s.calosc is None or self.studio.widok_3d.tryb not in ZLOZONE or self.studio.panel.liczy:
            return False
        trafienie = self._widok().getObjectInfo((int(q[0]), int(q[1])))
        o = s.doc.getObject(trafienie["Object"]) if trafienie else None
        klucz = getattr(o, "Klucz", "")
        ident = klucz.rpartition("_")[2]
        if not klucz.startswith(KOLEJNOSC) or not (ident in s.calosc.luzem or ident in s.calosc.umieszczone):
            return False
        if s.niezastosowane:
            self.studio.panel.komunikat("ostrzezenie", T("Projekt zmienił się od ostatniego przeliczenia. Naciśnij „Przelicz bryły”, a potem przesuń gałkę."))
            return True
        self.gest = self._przygotuj(ident, trafienie, q)
        return self.gest is not None

    def _przygotuj(self, ident, trafienie, q):
        """Wszystko, co liczy się raz, żeby ruch myszy był płynny."""
        s, luzem = self.studio.sesja, ident in self.studio.sesja.calosc.luzem
        if luzem:
            ksztalty, g, plan = s.calosc.luzem[ident], galki.znajdz(s.projekt, ident), s.calosc
        else:
            # Gałka ściągnięta z osi zachowa się tak, jak zdjęta przyciskiem, więc jej podłoże liczymy na kopii projektu.
            ksztalty, proba = [k for k in s.calosc.ksztalty if k.wlasciciel == ident and k.czesc.startswith(KOLEJNOSC)], copy.deepcopy(s.projekt)
            g, plan = galki.zdejmij(proba, ident, s.calosc, 0.0, 0.0), s.calosc
        galka = next((k for k in ksztalty if k.czesc.startswith("galka_")), None)
        if galka is None or g is None:
            return None
        uklad = galka.uklad
        punkt = (trafienie["x"], trafienie["y"], trafienie["z"])
        kluczowe = {k.czesc for k in ksztalty}
        return {"ident": ident, "luzem": luzem, "g": g, "uklad": uklad, "spod": min(galka.z0, galka.z1), "srodek": (galka.z0 + galka.z1) / 2,
                "podloze": galki.Podloze(plan, g), "punkt": punkt, "q": q, "ruszony": False, "cel": None, "xy": None, "nowy": uklad,
                "obiekty": [o for k, lista in self.studio.widok_3d.obiekty(s.doc).items() if k in kluczowe for o in lista],
                "osie": [k for k in galki.osie(s.calosc)], "r": g["sr"] / 2}

    # ---- ruch

    def _przesun(self, q):
        gest = self.gest
        if not gest["ruszony"]:
            if math.dist(q, gest["q"]) < PROG * self.okno.devicePixelRatioF():
                return
            gest["ruszony"] = True
            self.okno.setCursor(Qt.ClosedHandCursor)
        punkt = self._na_plaszczyznie(q, gest["punkt"], gest["podloze"].scianka.wektor((0, 0, 1)) if gest["luzem"] else gest["uklad"].wektor((0, 0, 1)))
        v = tuple(a - b for a, b in zip(punkt, gest["punkt"]))
        srodek = tuple(a + b for a, b in zip(gest["uklad"].przesuniecie, v))
        gest["xy"] = x, y = gest["podloze"].scianka.odwrotnie(srodek)[:2]
        wolny = gest["podloze"].uklad(x, y)
        wolny = wolny.zloz(Uklad(przesuniecie=(0.0, 0.0, gest["podloze"].spod - self._spod_obejmy(gest))))
        gest["cel"] = self._os_przy(q)
        gest["nowy"] = gest["cel"].uklad.zloz(Uklad(przesuniecie=(0.0, 0.0, min(gest["cel"].z0, gest["cel"].z1) - gest["spod"]))) if gest["cel"] else wolny
        ruch = polozenie(gest["nowy"]).multiply(polozenie(gest["uklad"]).inverse())
        for o in gest["obiekty"]:
            _ustaw_ruch(o.ViewObject.RootNode, ruch)
        self._pokaz_osie()

    @staticmethod
    def _spod_obejmy(gest):
        """Gałka zdjęta z osi ma ten sam kształt, tylko liczony od innego zera."""
        return gest["podloze"].spod if gest["luzem"] else gest["podloze"].spod + gest["spod"] - galki.SPOD

    def _na_plaszczyznie(self, q, punkt, normalna):
        """Punkt pod kursorem na płaszczyźnie ścianki; gdy patrzy się na nią z boku, na płaszczyźnie ekranu."""
        poczatek, kierunek = self._promien(q)
        if abs(iloczyn(kierunek, normalna)) < 0.12:
            normalna = kierunek
        t = iloczyn(tuple(a - b for a, b in zip(punkt, poczatek)), normalna) / iloczyn(kierunek, normalna)
        return tuple(a + t * b for a, b in zip(poczatek, kierunek))

    def _promien(self, q):
        widok = self._widok()
        na_ekranie = tuple(widok.getPointOnFocalPlane(int(q[0]), int(q[1])))
        kamera = widok.getCameraNode()
        if kamera.isOfType(coin.SoPerspectiveCamera.getClassTypeId()):
            oko = tuple(kamera.position.getValue().getValue())
            d = tuple(a - b for a, b in zip(na_ekranie, oko))
            dl = math.sqrt(iloczyn(d, d))
            return oko, tuple(a / dl for a in d)
        return na_ekranie, tuple(widok.getViewDirection())

    def _os_przy(self, q):
        """Liczy się miejsce pod kursorem: nim użytkownik celuje w oś."""
        widok, najblizsza = self._widok(), (math.inf, None)
        for k in self.gest["osie"]:
            a, b = (widok.getPointOnViewport(App.Vector(*k.uklad.punkt((0.0, 0.0, z)))) for z in (min(k.z0, k.z1), max(k.z0, k.z1)))
            d = _do_odcinka(q, a, b)
            if d < najblizsza[0]:
                najblizsza = d, k
        return najblizsza[1] if najblizsza[0] < ZASIEG * self.okno.devicePixelRatioF() else None

    # ---- koniec

    def _pusc(self):
        gest = self.gest
        self._sprzatnij(zostaw_ruch=gest["ruszony"])
        if not gest["ruszony"]:
            self.studio.sesja.zaznacz([gest["ident"]])
            return
        # Przeliczanie brył ma ruszyć po obsłudze myszy, inaczej okno 3D czekałoby w połowie zdarzenia.
        QtCore.QTimer.singleShot(0, lambda: self._zapisz(gest))

    def _zapisz(self, gest):
        s, cel, ident = self.studio.sesja, gest["cel"].wlasciciel if gest["cel"] else None, gest["ident"]
        przed = copy.deepcopy(s.projekt["galki"])
        x, y = (round(v, 1) for v in gest["xy"])
        co = None
        if cel == ident:
            pass
        elif gest["luzem"]:
            co = s.zaloz_galke(ident, cel) if cel else s.zmien_galke(ident, x=x, y=y)
        else:
            co = s.przeloz_galke(ident, cel) if cel else s.zdejmij_galke(ident, x, y)
        try:
            if cel != ident:
                self.studio.odswiez_model(przed, co)
        finally:
            for o in gest["obiekty"]:
                _zdejmij_ruch(o)

    def _sprzatnij(self, zostaw_ruch=False):
        gest, self.gest = self.gest, None
        if self.okno is not None:
            self.okno.unsetCursor()
        if gest is None:
            return
        for o in gest["obiekty"] if not zostaw_ruch else ():
            _zdejmij_ruch(o)
        _usun(self._scena(), ZNACZNIKI)

    # ---- scena

    def _widok(self):
        return Gui.getDocument(self.studio.sesja.doc.Name).ActiveView

    def _scena(self):
        return self._widok().getSceneGraph()

    def _pokaz_osie(self):
        """Pierścienie na wszystkich osiach, rysowane na wierzchu; ten, na który gałka trafi, ma inną barwę i jest grubszy."""
        _usun(self._scena(), ZNACZNIKI)
        wezel = coin.SoAnnotation()
        wezel.setName(ZNACZNIKI)
        for k in self.gest["osie"]:
            wezel.addChild(_pierscien(k, k is self.gest["cel"]))
        self._scena().addChild(wezel)


def _pierscien(k, trafiona):
    r, z = 7.0 if trafiona else 5.0, max(k.z0, k.z1)
    punkty = [k.uklad.punkt((r * math.cos(2 * math.pi * i / BOKI), r * math.sin(2 * math.pi * i / BOKI), z)) for i in range(BOKI + 1)]
    punkty += [k.uklad.punkt((0.0, 0.0, min(k.z0, k.z1))), k.uklad.punkt((0.0, 0.0, z + 8.0))]
    wynik, barwa, styl, wsp, linie = coin.SoSeparator(), coin.SoBaseColor(), coin.SoDrawStyle(), coin.SoCoordinate3(), coin.SoLineSet()
    barwa.rgb.setValue(*(BARWA_CELU if trafiona else BARWA_OSI))
    styl.lineWidth.setValue(5 if trafiona else 2)
    wsp.point.setValues(0, len(punkty), punkty)
    linie.numVertices.setValues(0, 2, [BOKI + 1, 2])
    for w in (barwa, styl, wsp, linie):
        wynik.addChild(w)
    return wynik


def _ustaw_ruch(korzen, ruch):
    """Podgląd przesunięcia żyje tylko w scenie: dokument i cofanie widzą dopiero wynik."""
    wezel = next((korzen.getChild(i) for i in range(korzen.getNumChildren()) if korzen.getChild(i).getName().getString() == RUCH), None)
    if wezel is None:
        wezel = coin.SoMatrixTransform()
        wezel.setName(RUCH)
        korzen.insertChild(wezel, 0)
    m = ruch.toMatrix()
    wezel.matrix.setValue(coin.SbMatrix(m.A11, m.A21, m.A31, m.A41, m.A12, m.A22, m.A32, m.A42, m.A13, m.A23, m.A33, m.A43, m.A14, m.A24, m.A34, m.A44))


def _zdejmij_ruch(o):
    """Obiekt mógł zniknąć razem z poprzednią wersją gałki."""
    try:
        _usun(o.ViewObject.RootNode, RUCH)
    except (ReferenceError, AttributeError, RuntimeError):
        pass


def _usun(korzen, nazwa):
    for i in reversed(range(korzen.getNumChildren())):
        if korzen.getChild(i).getName().getString() == nazwa:
            korzen.removeChild(i)


def _do_odcinka(q, a, b):
    d = (b[0] - a[0], b[1] - a[1])
    m = d[0] ** 2 + d[1] ** 2
    t = 0.0 if m < 1e-9 else max(0.0, min(1.0, ((q[0] - a[0]) * d[0] + (q[1] - a[1]) * d[1]) / m))
    return math.hypot(q[0] - a[0] - t * d[0], q[1] - a[1] - t * d[1])
