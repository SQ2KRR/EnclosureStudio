"""Niezależna uszczelka TPU jako parametryczny obiekt FreeCAD.

Kontur pochodzi z wymiarów albo z zamkniętego szkicu użytkownika. Obiekt
„Rowek” jest narzędziem do wycięcia rowka w dowolnym modelu.
"""

import FreeCAD as App
import Part

from ..bryly import uszczelki
from ..bryly.prymitywy import drut_prostokata
from ..rdzen import uszczelka as obl
from ..rdzen import uszczelka_zlacza
from ..rdzen.palety import BARWY
from .obiekty import WidokStudia, _Bezstanowy
from enclosure_studio.jezyk import T

GRUPA = T("Uszczelka")
MATERIALY = {v[0]: k for k, v in obl.MATERIALY.items()}
PRZEKROJE = {v: k for k, v in obl.PRZEKROJE.items()}


class UszczelkaTPU(_Bezstanowy):
    def __init__(self, obj):
        obj.Proxy = self
        self._wlasciwosci(obj)

    @staticmethod
    def _wlasciwosci(obj):
        dane = (("App::PropertyLink", "Szkic", T("Zamknięty kontur osi uszczelki; pusty = prostokąt z wymiarów"), None),
                ("App::PropertyLength", "Dlugosc", T("Długość osi uszczelki"), 80.0), ("App::PropertyLength", "Szerokosc", T("Szerokość osi uszczelki"), 50.0),
                ("App::PropertyLength", "Promien", T("Promień naroży osi"), 6.0), ("App::PropertyLength", "SzerokoscPrzekroju", T("Szerokość przekroju"), 2.4),
                ("App::PropertyLength", "WysokoscPrzekroju", T("Wysokość przekroju w stanie swobodnym"), 2.5),
                ("App::PropertyFloat", "Scisk", T("Nominalny ścisk w procentach"), 20.0),
                ("App::PropertyFloat", "WypelnienieRowka", T("Największe wypełnienie rowka w procentach"), 90.0),
                ("App::PropertyFloat", "UdzialMaterialu", T("Udział materiału w przekroju w procentach"), 40.0))
        for typ, nazwa, opis, wartosc in dane:
            obj.addProperty(typ, nazwa, GRUPA, opis)
            if wartosc is not None:
                setattr(obj, nazwa, wartosc)
        obj.addProperty("App::PropertyEnumeration", "Przekroj", GRUPA, T("Kształt przekroju"))
        obj.Przekroj = list(PRZEKROJE)
        obj.addProperty("App::PropertyEnumeration", "Material", GRUPA, T("Materiał uszczelki"))
        obj.Material = list(MATERIALY)
        for nazwa, opis in (("RowekSzerokosc", T("Szerokość rowka")), ("RowekGlebokosc", T("Głębokość rowka")), ("WysokoscPoScisku", T("Wysokość po ściśnięciu"))):
            obj.addProperty("App::PropertyLength", nazwa, T("Wynik"), opis)
            obj.setEditorMode(nazwa, 1)
        obj.addProperty("App::PropertyString", "Docisk", T("Wynik"), T("Szacowana siła docisku"))
        obj.setEditorMode("Docisk", 1)

    def execute(self, obj):
        drut = _os_uszczelki(obj)
        rodzaj = PRZEKROJE[obj.Przekroj]
        szer, wys = obj.SzerokoscPrzekroju.Value, obj.WysokoscPrzekroju.Value
        r = obl.rowek(rodzaj, szer, wys, _procent(obj.Scisk, 1, 60), _procent(obj.WypelnienieRowka, 50, 99))
        obj.Shape = uszczelki.wzdluz_drutu(drut, rodzaj, szer, wys)
        if obj.Szkic is not None:
            obj.Placement = obj.Szkic.Placement
        obj.RowekSzerokosc, obj.RowekGlebokosc, obj.WysokoscPoScisku = r.szerokosc, r.glebokosc, r.wysokosc_po
        q = obl.nacisk_liniowy(rodzaj, szer, wys, obj.Scisk, MATERIALY[obj.Material], _procent(obj.UdzialMaterialu, 10, 100))
        obj.Docisk = T("ok. {0:.0f} N na obwodzie {1:.0f} mm (szacunek)").format(q * drut.Length, drut.Length)


class RowekUszczelki(_Bezstanowy):
    """Bryła rowka powiązana z uszczelką; odejmij ją od swojego modelu poleceniem Part → Cięcie."""

    def __init__(self, obj, uszczelka):
        obj.Proxy = self
        obj.addProperty("App::PropertyLink", "Uszczelka", GRUPA, T("Uszczelka, dla której powstaje rowek")).Uszczelka = uszczelka

    def execute(self, obj):
        u = obj.Uszczelka
        if u.RowekGlebokosc.Value < 0.01:
            raise ValueError(T("uszczelka płaska nie potrzebuje rowka"))
        obj.Shape = uszczelki.rowek_narzedzie(_os_uszczelki(u), u.RowekSzerokosc.Value, u.RowekGlebokosc.Value)
        obj.Placement = u.Placement


class PierscienTPU(_Bezstanowy):
    """Uszczelka pod okrągłe złącze panelowe; wymiary zmienisz w panelu danych."""

    def __init__(self, obj):
        obj.Proxy = self
        for nazwa, opis in (("SrednicaWewnetrzna", T("Otwór na gwint złącza; o ok. 5% mniejszy od gwintu")), ("SrednicaZewnetrzna", T("Średnica zewnętrzna, większa od kołnierza")),
                            ("Grubosc", T("Grubość przed dociśnięciem"))):
            obj.addProperty("App::PropertyLength", nazwa, GRUPA, opis)
        obj.addProperty("App::PropertyInteger", "Sztuk", GRUPA, T("Ile sztuk ułożyć na stole"))

    def execute(self, obj):
        q = uszczelka_zlacza.Pierscien(obj.SrednicaWewnetrzna.Value, obj.SrednicaZewnetrzna.Value, obj.Grubosc.Value)
        obj.Shape = uszczelki.pierscienie(q, max(obj.Sztuk, 1))


class RamkaTPU(_Bezstanowy):
    """Uszczelka pod złącze prostokątne albo owalne; wymiary zmienisz w panelu danych."""

    def __init__(self, obj):
        obj.Proxy = self
        for nazwa, opis in (("SzerokoscOtworu", T("Otwór na złącze: szerokość")), ("WysokoscOtworu", T("Otwór na złącze: wysokość")), ("PromienNaroza", T("Promień naroży otworu; połowa wysokości daje owal")),
                            ("SzerokoscGumy", T("Szerokość gumy wokół otworu")), ("Grubosc", T("Grubość przed dociśnięciem"))):
            obj.addProperty("App::PropertyLength", nazwa, GRUPA, opis)
        obj.addProperty("App::PropertyInteger", "Sztuk", GRUPA, T("Ile sztuk ułożyć na stole"))

    def execute(self, obj):
        q = uszczelka_zlacza.Ramka(*(getattr(obj, n).Value for n in ("SzerokoscOtworu", "WysokoscOtworu", "PromienNaroza", "SzerokoscGumy", "Grubosc")))
        obj.Shape = uszczelki.pierscienie(q, max(obj.Sztuk, 1))


def _procent(wartosc, od, do):
    return min(max(float(wartosc), od), do)


def _os_uszczelki(obj):
    """Oś w płaszczyźnie XY własnego układu; szkic sprowadzamy do niej jego położeniem."""
    if obj.Szkic is None:
        dx, dy = obj.Dlugosc.Value / 2, obj.Szerokosc.Value / 2
        return drut_prostokata(-dx, -dy, dx, dy, obj.Promien.Value)
    druty = [w for w in obj.Szkic.Shape.Wires if w.isClosed()]
    if len(druty) != 1:
        raise ValueError(T("szkic uszczelki musi zawierać dokładnie jeden zamknięty kontur"))
    s = druty[0].copy()
    s.Placement = obj.Szkic.Placement.inverse().multiply(s.Placement)
    return Part.Wire(Part.sortEdges(s.Edges)[0])


class WidokUszczelki(WidokStudia):
    IKONA = "uszczelka.svg"

    def doubleClicked(self, _vobj):
        return False


def utworz(doc, szkic=None, z_rowkiem=True, **wartosci):
    """Dodaje uszczelkę (i narzędzie rowka) jako jedną operację do cofnięcia."""
    doc.openTransaction(T("Generator Pudełek: uszczelka TPU"))
    try:
        u = doc.addObject("Part::FeaturePython", "UszczelkaTPU")
        UszczelkaTPU(u)
        u.Label = T("Uszczelka TPU")
        u.Szkic = szkic
        for nazwa, wartosc in wartosci.items():
            setattr(u, nazwa, wartosc)
        doc.recompute()
        if "Invalid" in u.State or u.Shape.isNull():
            raise RuntimeError(T("z tego konturu nie da się zbudować uszczelki; zwiększ promień naroży albo zmniejsz przekrój"))
        rowek = _dodaj_rowek(doc, u) if z_rowkiem and PRZEKROJE[u.Przekroj] != "plaski" else None
        doc.recompute()
    except Exception:
        doc.abortTransaction()
        raise
    doc.commitTransaction()
    _ubierz(u, rowek)
    return u, rowek


def utworz_pierscien(doc, q, sztuk, nazwa):
    doc.openTransaction(T("Generator Pudełek: uszczelka złącza"))
    try:
        u = doc.addObject("Part::FeaturePython", "UszczelkaZlacza")
        if isinstance(q, uszczelka_zlacza.Ramka):
            RamkaTPU(u)
            u.SzerokoscOtworu, u.WysokoscOtworu, u.PromienNaroza, u.SzerokoscGumy = q.szer, q.wys, q.r, q.pas
        else:
            PierscienTPU(u)
            u.SrednicaWewnetrzna, u.SrednicaZewnetrzna = q.wew, q.zew
        u.Label, u.Grubosc, u.Sztuk = nazwa, q.gr, sztuk
        doc.recompute()
        if "Invalid" in u.State or u.Shape.isNull():
            raise RuntimeError(T("średnica zewnętrzna musi być większa od wewnętrznej"))
    except Exception:
        doc.abortTransaction()
        raise
    doc.commitTransaction()
    _ubierz(u, None)
    return u


def _dodaj_rowek(doc, u):
    r = doc.addObject("Part::FeaturePython", "RowekUszczelki")
    RowekUszczelki(r, u)
    r.Label = T("Rowek uszczelki (narzędzie)")
    return r


def _ubierz(u, rowek):
    if not App.GuiUp:
        return
    WidokUszczelki(u.ViewObject)
    u.ViewObject.ShapeColor = BARWY["uszczelka"]
    if rowek:
        WidokUszczelki(rowek.ViewObject)
        rowek.ViewObject.Transparency = 70
        rowek.ViewObject.Visibility = False
