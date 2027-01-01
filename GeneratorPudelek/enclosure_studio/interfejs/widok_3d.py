"""Sposoby oglądania gotowych brył: złożone, z przezroczystą skorupą, rozłożone i przecięte.

Zmienia się tylko to, co widać. Rozłożenie to przesunięcie dodane do sceny 3D,
więc bryły, eksport i zapisany plik zostają takie same.
"""

import FreeCAD as App
import FreeCADGui as Gui
from pivy import coin

from ..dokument import zapis
from ..rdzen import rozstrzelenie
from enclosure_studio.jezyk import T

PLANSZA, ZLOZONA, WNETRZE, ROZLOZONA, PRZECIETA = "plansza", "zlozona", "wnetrze", "rozlozona", "przecieta"      # klucze trybów
TRYBY = {PLANSZA: T("Plansza"), ZLOZONA: T("Złożona"), WNETRZE: T("Wnętrze"), ROZLOZONA: T("Rozłożona"), PRZECIETA: T("Przecięta")}
Z_SUWAKIEM = (ROZLOZONA, PRZECIETA)
SKORUPA = ("korpus", "pokrywa", "tyl_szafki", "dekielek", "nakretka")
PRZEZROCZYSTOSC = 82
WEZEL = "ES_przesuniecie"


class Widok3D:
    def __init__(self):
        self.tryb, self.suwak, self._pierwotna = ZLOZONA, {ROZLOZONA: 1.0, PRZECIETA: 0.5}, {}

    def obiekty(self, doc):
        """{klucz: [obiekty]}: część, jej siatka z fakturą albo podgląd elementu."""
        dane, wynik = zapis.znajdz_projekt(doc) if doc else None, {}
        for o in (zapis.czesci(dane) + zapis.faktury(dane) + zapis.podglady(dane)) if dane else ():
            wynik.setdefault(o.Klucz, []).append(o)
        return wynik

    def granice(self, obiekty):
        wynik = {}
        for klucz, lista in obiekty.items():
            b = lista[0].Shape.BoundBox
            if not _przewod(klucz) and b.isValid():
                wynik[klucz] = (b.XMin, b.YMin, b.ZMin), (b.XMax, b.YMax, b.ZMax)
        return wynik

    def przesuniecia(self, plan, obiekty):
        return rozstrzelenie.przesuniecia(plan, self.granice(obiekty))

    def pokaz(self, doc, plan, tryb=None):
        """Nakłada tryb na wszystkie obiekty obudowy; bez `tryb` powtarza bieżący, np. po przeliczeniu brył."""
        self.tryb = tryb or self.tryb
        if doc is None or plan is None:
            return
        obiekty = self.obiekty(doc)
        ile = self.suwak[ROZLOZONA] if self.tryb == ROZLOZONA else 0.0
        ruch = self.przesuniecia(plan, obiekty) if ile else {}
        for klucz, lista in obiekty.items():
            for o in lista:
                self._przesun(o, tuple(ile * v for v in ruch.get(klucz, (0.0, 0.0, 0.0))))
                if klucz.startswith(SKORUPA):
                    self._przeswiec(o, self.tryb == WNETRZE)
                elif _przewod(klucz):
                    # Przewód ułożony w złożonej obudowie wisiałby po rozłożeniu w powietrzu.
                    self._schowaj(o, self.tryb == ROZLOZONA)
        self._przetnij(doc, obiekty)

    def przywroc(self, doc, plan):
        self.pokaz(doc, plan, ZLOZONA)

    def _przesun(self, o, wektor):
        wezel = _wezel(o.ViewObject.RootNode, any(wektor))
        if wezel is not None:
            wezel.translation.setValue(*wektor)

    def _przeswiec(self, o, tak):
        """Przezroczystość wraca do tej, którą część miała przed włączeniem widoku wnętrza."""
        klucz = o.Document.Name, o.Name
        if tak and klucz not in self._pierwotna:
            self._pierwotna[klucz] = o.ViewObject.Transparency
            o.ViewObject.Transparency = PRZEZROCZYSTOSC
        elif not tak and klucz in self._pierwotna:
            o.ViewObject.Transparency = self._pierwotna.pop(klucz)

    def _schowaj(self, o, tak):
        klucz = o.Document.Name, o.Name
        if tak and klucz not in self._pierwotna:
            self._pierwotna[klucz] = o.ViewObject.Visibility
            o.ViewObject.Visibility = False
        elif not tak and klucz in self._pierwotna:
            o.ViewObject.Visibility = self._pierwotna.pop(klucz)

    def _przetnij(self, doc, obiekty):
        """Płaszczyzna wzdłuż głębokości obudowy; znika prawa część, bo z tej strony patrzy się w widoku izometrycznym."""
        widok = Gui.getDocument(doc.Name).ActiveView
        if not hasattr(widok, "toggleClippingPlane"):
            return
        if widok.hasClippingPlane():
            widok.toggleClippingPlane(0)
        if self.tryb != PRZECIETA:
            return
        granice = self.granice(obiekty)
        od, do = min(q[0][0] for q in granice.values()), max(q[1][0] for q in granice.values())
        x = od + (do - od) * self.suwak[PRZECIETA]
        widok.toggleClippingPlane(1, False, True, App.Placement(App.Vector(x, 0, 0), App.Rotation(App.Vector(0, 0, 1), App.Vector(1, 0, 0))))


def _przewod(klucz):
    return klucz[:1] == "p" and klucz[1:].isdigit()


def _wezel(korzen, potrzebny):
    """Przesunięcie jest pierwszym dzieckiem korzenia obiektu; powstaje dopiero, gdy jest do czego."""
    for i in range(korzen.getNumChildren()):
        if korzen.getChild(i).getName().getString() == WEZEL:
            return korzen.getChild(i)
    if not potrzebny:
        return None
    wezel = coin.SoTranslation()
    wezel.setName(WEZEL)
    korzen.insertChild(wezel, 0)
    return wezel
