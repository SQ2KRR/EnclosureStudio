"""Stan pracy w edytorze: projekt, zaznaczenie, historia i bieżący plan.

Panele i plansza nie znają się nawzajem. Zmieniają projekt wyłącznie przez
sesję, a ta rozsyła jeden sygnał, po którym wszyscy odczytują stan od nowa.
"""

import copy

from ..bryly import zespol as zs
from ..dokument import srodowisko, zapis
from ..rdzen import biblioteka as bib
from ..rdzen import konstrukcja, na_wprost, projekt as pr, trasowanie, uklad_auto, umieszczenie, walidacja
from ..rdzen.przestrzen import obejmij
from .qt import QtCore, Signal


class Sesja(QtCore.QObject):
    zmieniono = Signal()
    zaznaczono = Signal()
    zastosowano = Signal()

    def __init__(self, doc=None, projekt=None):
        super().__init__()
        self.doc = doc
        self.biblioteka = srodowisko.biblioteka(odswiez=True)
        self.projekt = projekt or zapis.wczytaj(doc) or self.nowy_projekt()
        self._uzupelnij_wkrety()
        self.historia = pr.Historia(self.projekt)
        self.zastosowany = copy.deepcopy(self.projekt) if zapis.znajdz_projekt(doc) else None
        self.zespol = self.zespol_podgladu = None
        self.zaznaczenie = []
        self.przelicz()

    def nowy_projekt(self):
        """Nowa obudowa zaczyna od parametrów, które użytkownik zapisał jako swoje domyślne."""
        projekt = pr.nowy()
        projekt["parametry"].update({k: v for k, v in srodowisko.domyslne_parametry().items() if k in pr.PARAMETRY})
        return projekt

    def _uzupelnij_wkrety(self):
        """Projekt nosi własne kopie wkrętów, żeby po przeniesieniu dawał tę samą geometrię."""
        for ident, w in self.biblioteka.wkrety.items():
            self.projekt["wkrety"].setdefault(ident, copy.deepcopy(w))

    # ---- przeliczanie

    def przelicz(self):
        self.braki = walidacja.braki(self.projekt)
        if self.braki:
            self.plan, self.raport = None, walidacja.Raport(self.braki)
            return
        self.plan = konstrukcja.zbuduj(self.projekt)
        self.raport = walidacja.sprawdz(self.plan)

    def zmien(self, funkcja, ostatecznie=True):
        """Wykonuje zmianę na projekcie; zmiana przejściowa (przeciąganie) nie trafia do historii."""
        funkcja(self.projekt)
        self.przelicz()
        if ostatecznie:
            self._popraw_przewody()
            self.historia.zapisz(self.projekt)
        self.zmieniono.emit()

    def _popraw_przewody(self):
        """Trasy automatyczne idą za elementami; ręcznie ułożonych nie ruszamy."""
        if self.plan and any(q.get("auto") for q in self.projekt["przewody"]):
            trasowanie.popraw(self.plan)
            self.raport = walidacja.sprawdz(self.plan)

    def zatwierdz(self):
        """Kończy zmianę przejściową jednym wpisem w historii."""
        self._popraw_przewody()
        if self.historia.zapisz(self.projekt):
            self.zmieniono.emit()

    def podmien(self, projekt, wyczysc_historie=False):
        self.projekt = projekt
        self._uzupelnij_wkrety()
        if wyczysc_historie:
            self.historia = pr.Historia(self.projekt)
        else:
            self.historia.zapisz(self.projekt)
        self._po_podmianie()

    def _po_podmianie(self):
        istniejace = {e["id"] for e in self.projekt["elementy"]} | {p["id"] for p in self.projekt["przewody"]}
        self.zaznaczenie = [i for i in self.zaznaczenie if i in istniejace]
        self.przelicz()
        self.zmieniono.emit()
        self.zaznaczono.emit()

    def cofnij(self):
        if self.historia.mozna_cofnac:
            self.projekt = self.historia.cofnij()
            self._po_podmianie()

    def ponow(self):
        if self.historia.mozna_ponowic:
            self.projekt = self.historia.ponow()
            self._po_podmianie()

    # ---- zaznaczenie

    def zaznacz(self, identy):
        identy = list(dict.fromkeys(identy))
        if identy != self.zaznaczenie:
            self.zaznaczenie = identy
            self.zaznaczono.emit()

    def element(self, ident):
        return next((e for e in self.projekt["elementy"] if e["id"] == ident), None)

    @property
    def zaznaczone_elementy(self):
        return [e for e in (self.element(i) for i in self.zaznaczenie) if e]

    # ---- działania na elementach

    def dodaj(self, typ, x, y, wymiary=None):
        definicja = self.biblioteka.podzespoly[typ]
        nowy = {}

        def zmiana(p):
            e = pr.dodaj_element(p, definicja, x, y)
            e["wymiary"].update(wymiary or {})
            nowy.update(id=e["id"])
        self.zmien(zmiana)
        self.zaznacz([nowy["id"]])

    def usun_zaznaczone(self):
        identy = list(self.zaznaczenie)
        if not identy:
            return
        self.zaznaczenie = []

        def zmiana(p):
            pr.usun_elementy(p, identy)
            p["przewody"] = [q for q in p["przewody"] if q["id"] not in identy]
        self.zmien(zmiana)
        self.zaznaczono.emit()

    def powiel(self):
        nowe = []

        def zmiana(p):
            for e in self.zaznaczone_elementy:
                k = copy.deepcopy(e)
                k.update(id=f"e{p['nastepny_numer']}", x=e["x"] + 5, y=e["y"] + 5, blokady={})
                p["nastepny_numer"] += 1
                p["elementy"].append(k)
                nowe.append(k["id"])
        self.zmien(zmiana)
        self.zaznacz(nowe)

    def obroc(self, o_kat):
        def zmiana(_):
            for e in self.zaznaczone_elementy:
                if not e["blokady"].get("kat"):
                    e["kat"] = (e["kat"] + o_kat) % 360
        self.zmien(zmiana)

    def wyrownaj(self, sposob):
        """Wyrównuje zaznaczone elementy do skrajnej krawędzi albo wspólnej osi."""
        if not self.plan or len(self.zaznaczone_elementy) < 2:
            return
        i, strona = {"lewo": (0, 0), "srodek_x": (0, 0.5), "prawo": (0, 1), "dol": (1, 0), "srodek_y": (1, 0.5), "gora": (1, 1)}[sposob]
        granice = {e["id"]: self._granice_xy(e["id"]) for e in self.zaznaczone_elementy}
        skrajne = min(g[0][i] for g in granice.values()), max(g[1][i] for g in granice.values())
        cel = skrajne[0] + strona * (skrajne[1] - skrajne[0])

        def zmiana(_):
            for e in self.zaznaczone_elementy:
                if e["blokady"].get("pozycja"):
                    continue
                od, do = granice[e["id"]]
                e["xy"[i]] += cel - (od[i] + strona * (do[i] - od[i]))
        self.zmien(zmiana)

    def _granice_xy(self, ident):
        return obejmij(self.plan.umieszczone[ident].sztywne())

    def dosun_do_sciany(self, ident, zlacze):
        """Przesuwa element tak, żeby złącze pasowało do ścianki wyznaczonej przez pozostałe elementy."""
        z = next(q for q in self.plan.umieszczone[ident].zlacza if q.ident == zlacze)
        bez = copy.deepcopy(self.projekt)
        pr.usun_elementy(bez, [ident])
        cel = self._sciana_bez(bez, z)
        self.zmien(lambda p: umieszczenie.dosun_do_sciany(p, ident, zlacze, cel))

    def na_wprost_dlawika(self, ident, zlacze):
        """Zgrywa oś gniazda z osią dławika, przez który przejdzie wtyczka."""
        z = next(q for q in self.plan.umieszczone[ident].zlacza if q.ident == zlacze)
        dlawik = na_wprost.dlawik_dla(z, self.plan.zlacza())
        self.zmien(lambda p: na_wprost.ustaw(p, z, dlawik))

    def _sciana_bez(self, bez, z):
        i = "x" if z.sciana[0] == "x" else "y"
        w = konstrukcja.zbuduj(bez).wnetrze if bez["elementy"] else self.plan.wnetrze
        return getattr(w, i + ("0" if z.sciana[1] == "-" else "1"))

    def przenies_sterowanie(self, ident, sciana):
        """Przestawia element sterujący z pokrywy na ściankę boczną albo z powrotem, razem z ułożeniem."""
        e = self.element(ident)
        zlacze = self.projekt["definicje"][e["typ"]]["zlacza"][0]["id"]
        if sciana == "pokrywa":
            self.zmien(lambda _: e.update(montaz="pokrywa", postawa="lezy", kat=0, z=0.0))
            return
        kat = umieszczenie.kat_dla_sciany(self.projekt["definicje"][e["typ"]], zlacze, sciana, "na_krotkim_boku")
        z = e["z"] if e["montaz"] == "dno" else 6.0
        self.zmien(lambda _: e.update(montaz="dno", postawa="na_krotkim_boku", kat=kat, z=z), ostatecznie=False)
        self.dosun_do_sciany(ident, zlacze)

    def ustaw_sciane_zlacza(self, ident, zlacze, sciana):
        e = self.element(ident)
        kat = umieszczenie.kat_dla_sciany(self.projekt["definicje"][e["typ"]], zlacze, sciana, e["postawa"])
        if kat is None:
            return False
        self.zmien(lambda _: e.update(kat=kat))
        return True

    # ---- wymiary

    def ustaw_wymiar(self, ident, nazwa, wartosc, zrodlo="potwierdzone"):
        self.zmien(lambda p: pr.ustaw_wymiar(p, ident, nazwa, wartosc, zrodlo))

    def niepewne(self, ident):
        e = self.element(ident)
        return bib.niepewne(self.projekt["definicje"][e["typ"]], e["wymiary"], e["zlacza"])

    # ---- dokument

    @property
    def niezastosowane(self):
        return self.projekt != self.zastosowany

    def kroki_zastosowania(self):
        """Generator: liczy bryły krok po kroku, na końcu jednym ruchem wpisuje je do dokumentu."""
        if self.braki:
            raise ValueError(self.braki[0].tresc)
        projekt, zespol = copy.deepcopy(self.projekt), zs.Zespol(None)
        for ulamek, opis in zs.kroki(projekt, zespol):
            yield 0.85 * ulamek, opis
        zapis.zastosuj(self.doc, projekt, zespol)
        self.zastosowany, self.zespol, self.raport = projekt, zespol, zespol.raport
        self.zastosowano.emit()
        yield 1.0, "gotowe"

    def kroki_podgladu(self):
        """Generator brył do przekroju: bieżący projekt bez faktur, które w przekroju byłyby niewidoczne."""
        zespol = zs.Zespol(None)
        yield from zs.kroki({**copy.deepcopy(self.projekt), "faktury": {}}, zespol)
        self.zespol_podgladu = zespol

    def przywroc_zastosowany(self):
        if self.zastosowany is not None:
            self.podmien(copy.deepcopy(self.zastosowany))

    def zadanie_auto(self, cel, sciany, siatka, obracaj_ekran):
        return uklad_auto.Zadanie(copy.deepcopy(self.projekt), cel, sciany, siatka, obracaj_ekran)
