"""Stan pracy w edytorze: projekt, zaznaczenie, historia i bieżący plan.

Panele i plansza nie znają się nawzajem. Zmieniają projekt wyłącznie przez
sesję, a ta rozsyła jeden sygnał, po którym wszyscy odczytują stan od nowa.
"""

import copy
import datetime

import FreeCAD as App

from ..bryly import odcisk, zespol as zs
from ..dokument import eksport, srodowisko, zapis
from ..rdzen import biblioteka as bib
from ..rdzen import konstrukcja, kreator, na_wprost, pietra, projekt as pr, trasowanie, uklad_auto, uklad_pieter, uklad_radia, uklad_rury, umieszczenie, walidacja, wydruki
from ..rdzen.przestrzen import obejmij
from .qt import QtCore, Signal


TYP_ANTENY = "gniazdo_anteny_g12"


class Sesja(QtCore.QObject):
    zmieniono = Signal()
    zaznaczono = Signal()
    zastosowano = Signal()
    wskazano_zlacze = Signal(str, str)      # (element, złącze) kliknięte na planszy

    def __init__(self, doc=None, projekt=None):
        """Bez dokumentu też da się projektować: powstanie dopiero przy pierwszym przeliczeniu brył."""
        super().__init__()
        self.doc = doc
        self.biblioteka = srodowisko.biblioteka(odswiez=True)
        self.projekt = projekt or zapis.wczytaj(doc) or self.nowy_projekt()
        self._uzupelnij_wkrety()
        self.historia = pr.Historia(self.projekt)
        self.zastosowany = copy.deepcopy(self.projekt) if zapis.znajdz_projekt(doc) else None
        self.zespol = self.zespol_podgladu = self._odciski = None
        self.zaznaczenie = []
        self.pietro, self.cala_szafka = self._pierwsze_pietro(self.projekt), False      # co widać na planszy; to widok, a nie część projektu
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

    @property
    def pusta(self):
        """Nic tu jeszcze nie zaprojektowano, więc edytor można bez straty przełączyć na inny dokument."""
        return not self.projekt["elementy"] and self.zastosowany is None and not self.historia.mozna_cofnac

    @property
    def rurowa(self):
        return self.projekt["parametry"]["ksztalt"] == "rurowa"

    @property
    def szufladowa(self):
        return self.projekt["parametry"]["ksztalt"] == "szufladowa"

    @property
    def radiowa(self):
        return self.projekt["parametry"]["ksztalt"] == "radiowa"

    @property
    def pietrowa(self):
        """Szafka albo radiostacja: obudowa z kilku pudełek, z których na planszy widać jedno."""
        return self.projekt["parametry"]["ksztalt"] in pietra.KSZTALTY

    @staticmethod
    def _pierwsze_pietro(projekt):
        return "przod" if pietra.radiowa(projekt) else 1

    def ustaw_ksztalt(self, ksztalt):
        self.zaznaczenie = []
        self.pietro, self.cala_szafka = ("przod" if ksztalt == "radiowa" else 1), False
        self.zmien(lambda p: uklad_rury.ustaw_ksztalt(p, ksztalt))
        self.zaznaczono.emit()

    # ---- piętra szafki

    @property
    def plan_planszy(self):
        """Plansza pokazuje jedną szufladę, w której się pracuje, albo całą złożoną szafkę."""
        return self.calosc if self.cala_szafka and self.pietrowa else self.plan

    @property
    def elementy_planszy(self):
        """Elementy, które widać w edytorze: w szafce tylko z otwartej szuflady."""
        return pietra.elementy(self.projekt, self.pietro) if self.pietrowa else self.projekt["elementy"]

    def pokaz_pietro(self, nr):
        """`nr` równe None pokazuje całą szafkę."""
        self.cala_szafka = nr is None
        if nr is not None:
            self.pietro = nr
            self.zaznaczenie = [i for i in self.zaznaczenie if self._na_pietrze(i)]
        self._wybierz_plan()
        self.zmieniono.emit()
        self.zaznaczono.emit()

    def _na_pietrze(self, ident):
        e = self.element(ident)
        return e is None or pietra.pietro(self.projekt, e) == self.pietro

    def ustaw_szafki(self, nazwa, wartosc, nr=None, ostatecznie=True):
        """Ustawienie szuflady: wspólne albo tylko dla jednego piętra."""
        self.zmien(lambda p: pietra.ustaw(p, nazwa, wartosc, nr), ostatecznie)

    def rozloz_na_pietra(self, sposob, kierunek):
        self.zmien(lambda p: uklad_pieter.rozloz(p, sposob, kierunek))

    def ustaw_pietro_w_rzedzie(self, kierunek):
        self.zmien(lambda p: uklad_pieter.ustaw_rzad(p, self.pietro, kierunek))

    def przenies_na_pietro(self, nr):
        """Zaznaczone elementy jadą na inne piętro i stają tam za ostatnim; plansza idzie za nimi."""
        def zmiana(p):
            for e in self.zaznaczone_elementy:
                self._dostaw(p, e, nr)
        self.pietro = nr
        self.zmien(zmiana)
        self.zaznaczono.emit()

    @staticmethod
    def _dostaw(projekt, e, nr, cel=(0.0, 0.0)):
        """Stawia element na piętrze szafki, na szufladzie albo na panelu radiostacji."""
        if pietra.radiowa(projekt):
            uklad_radia.dostaw(projekt, e, nr, cel)
            return
        e["pietro"] = nr
        uklad_pieter.dostaw(projekt, e)

    def rozloz_radio(self, nr=None):
        """Układa od nowa jeden panel albo całą radiostację; po ułożeniu całości program pilnuje jej dalej sam."""
        def zmiana(p):
            if nr is None:
                uklad_radia.rozloz(p)
                p["parametry"]["radio_samouklad"] = True
            else:
                uklad_radia.rozloz_panel(p, nr)
                uklad_radia.wyrownaj_panele(p, (nr,))
        self.zmien(zmiana, uklada=True)

    def ustaw_sztuki(self, typ, sciana, ile, rozmiar):
        """Wentylatory z tyłu i głośnik wybiera się wprost z listy, bez szukania ich w bibliotece."""
        self.zmien(lambda p: uklad_radia.ustaw_sztuki(p, self.biblioteka.podzespoly[typ], sciana, ile, rozmiar))

    def _wybierz_plan(self):
        """Edytor pracuje na planie jednej szuflady; w pozostałych obudowach to po prostu cały plan."""
        if not self.calosc or not self.calosc.szafka:
            self.plan = self.calosc
            return
        wskazane = [pietra.pietro(self.projekt, e) for e in self.zaznaczone_elementy]
        if wskazane and self.pietro not in wskazane:
            self.pietro = wskazane[0]
        if self.pietro in pietra.PANELE and not self.radiowa:
            self.pietro = 1
        if self.pietro not in pietra.PANELE:
            self.pietro = min(max(self.pietro, 1), pietra.ile(self.projekt))
        self.zaznaczenie = [i for i in self.zaznaczenie if self._na_pietrze(i)]
        szafka = self.calosc.szafka
        self.plan = (szafka.panele[self.pietro] if self.pietro in pietra.PANELE else szafka.pietra[self.pietro - 1]).plan

    def uloz_w_rurze(self):
        self.zmien(uklad_rury.uloz)

    def uwolnij_z_osi(self, ident):
        """Złącze przeciągane po dekielku przestaje trzymać się osi i zaczyna od miejsca, w którym je widać."""
        e = self.element(ident)
        if not self.rurowa or not self.plan or uklad_rury.na_szufladzie(self.projekt["definicje"][e["typ"]]) or not e["mocowanie"].get("na_osi", True):
            return
        x, y, z = uklad_rury.polozenie_na_planszy(self.projekt, self.plan, ident)
        e.update(x=x, y=y, z=z)
        e["mocowanie"]["na_osi"] = False

    # ---- przeliczanie

    def przelicz(self):
        self.braki = walidacja.braki(self.projekt)
        if self.braki:
            self.plan = self.calosc = None
            self.raport = walidacja.Raport(self.braki)
            return
        self.calosc = konstrukcja.zbuduj(self.projekt)
        self._wybierz_plan()
        self.raport = walidacja.sprawdz(self.calosc)

    def zmien(self, funkcja, ostatecznie=True, uklada=False):
        """Wykonuje zmianę na projekcie; zmiana przejściowa (przeciąganie) nie trafia do historii. `uklada` mówi, że funkcja sama rozstawiła elementy."""
        funkcja(self.projekt)
        if ostatecznie and not uklada:
            uklad_radia.po_zmianie(self.historia.ostatni, self.projekt)
        self.przelicz()
        if ostatecznie:
            self._popraw_przewody()
            self.historia.zapisz(self.projekt)
        self.zmieniono.emit()

    def _popraw_przewody(self):
        """Trasy automatyczne idą za elementami; ręcznie ułożonych nie ruszamy."""
        if self.plan and any(q.get("auto") for q in self.projekt["przewody"]):
            trasowanie.popraw(self.plan)
            self.raport = walidacja.sprawdz(self.calosc)

    def zatwierdz(self):
        """Kończy zmianę przejściową jednym wpisem w historii."""
        uklad_radia.po_zmianie(self.historia.ostatni, self.projekt)
        self.przelicz()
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

    def odlacz_dokument(self):
        """Następny projekt dostanie własny dokument; obudowa w dotychczasowym zostaje taka, jak jest.

        Dokument bez obudowy zostaje przy edytorze, bo użytkownik otworzył go właśnie po to, żeby do niego trafiła.
        """
        if self.zastosowany is not None:
            self.doc, self.zastosowany, self.zespol = None, None, None

    def _po_podmianie(self):
        istniejace = {e["id"] for e in self.projekt["elementy"]} | {p["id"] for p in self.projekt["przewody"]}
        self.zaznaczenie = [i for i in self.zaznaczenie if i in istniejace]
        if self.radiowa != (self.pietro in pietra.PANELE):
            self.pietro = self._pierwsze_pietro(self.projekt)      # wczytany projekt może mieć inny kształt niż poprzedni
        self.przelicz()
        self.zmieniono.emit()
        self.zaznaczono.emit()

    def cofnij(self):
        if self.historia.mozna_cofnac:
            self._z_wydrukami(self.historia.cofnij())
            self._po_podmianie()

    def _z_wydrukami(self, projekt):
        projekt["wydruki"], self.projekt = copy.deepcopy(self.projekt.get("wydruki", {})), projekt

    def ponow(self):
        if self.historia.mozna_ponowic:
            self._z_wydrukami(self.historia.ponow())
            self._po_podmianie()

    # ---- zaznaczenie

    def zaznacz(self, identy):
        identy = list(dict.fromkeys(identy))
        if identy == self.zaznaczenie:
            return
        self.zaznaczenie, poprzednie = identy, self.pietro
        self._wybierz_plan()
        if self.pietro != poprzednie:
            self.cala_szafka = False
            self.zmieniono.emit()      # zaznaczono element z innej szuflady, więc wszystkie widoki przechodzą do niej
        self.zaznaczono.emit()

    def element(self, ident):
        return next((e for e in self.projekt["elementy"] if e["id"] == ident), None)

    @property
    def zaznaczone_elementy(self):
        return [e for e in (self.element(i) for i in self.zaznaczenie) if e]

    # ---- działania na elementach

    def _start(self, x, y):
        """Element dodany bez wskazania miejsca zaczyna od środka planu."""
        if x is not None:
            return x, y
        return tuple(round(v, 1) for v in self.plan.wnetrze.srodek) if self.plan else (0.0, 0.0)

    def dodaj(self, typ, x=None, y=None, wymiary=None):
        definicja = self.biblioteka.podzespoly[typ]
        nowy = {}

        def zmiana(p):
            e = pr.dodaj_element(p, definicja, *self._start(x, y))
            e["wymiary"].update(wymiary or {})
            nowy.update(id=e["id"])
            if typ == TYP_ANTENY:
                kreator.sma_do_srodka(p)
            if self.rurowa:
                uklad_rury.dostaw(p, e["id"])
            elif self.pietrowa:
                self._dostaw(p, e, *self._cel_nowego(definicja, x, y))
        self.zmien(zmiana)
        self.zaznacz([nowy["id"]])

    def _cel_nowego(self, definicja, x, y):
        """(piętro, punkt): w radiostacji element upuszczony na planszę zostaje na otwartej ściance, a dodany bez wskazania miejsca trafia na swoją: głośnik na górę, gniazdo na tył."""
        if not self.radiowa:
            return (self.pietro,)
        zwykle, na_panel = uklad_radia.gdzie(definicja), self.pietro in pietra.PANELE
        if (zwykle in pietra.PANELE) == na_panel and (x is not None or not na_panel):
            return self.pietro, self._start(x, y)
        return (zwykle,)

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
        if self.pietrowa:
            bez = pietra.podprojekt(bez, self.pietro)
        w = konstrukcja.zbuduj(bez).wnetrze if bez["elementy"] else self.plan.wnetrze
        return getattr(w, i + ("0" if z.sciana[1] == "-" else "1"))

    def przenies_sterowanie(self, ident, sciana):
        """Przestawia element sterujący albo antenę z pokrywy na ściankę boczną albo z powrotem, razem z ułożeniem."""
        e = self.element(ident)
        if self.rurowa:
            self.zmien(lambda p: uklad_rury.ustaw_w_scianie(e, p["definicje"][e["typ"]], sciana))
            return
        zlacze = self.projekt["definicje"][e["typ"]]["zlacza"][0]
        # Elementy sterujące opisano w bibliotece osią w górę, a gniazda i dławiki osią w bok.
        w_pokrywie, w_sciance = ("lezy", "na_krotkim_boku") if zlacze["os"][2] else ("na_krotkim_boku", "lezy")
        zlacze = zlacze["id"]
        if sciana == "pokrywa":
            self.zmien(lambda _: e.update(montaz="pokrywa", postawa=w_pokrywie, kat=0, z=0.0))
            return
        kat = umieszczenie.kat_dla_sciany(self.projekt["definicje"][e["typ"]], zlacze, sciana, w_sciance)
        z = e["z"] if e["montaz"] == "dno" else 6.0
        self.zmien(lambda _: e.update(montaz="dno", postawa=w_sciance, kat=kat, z=z), ostatecznie=False)
        self.dosun_do_sciany(ident, zlacze)

    def przeznacz_przepust(self, ident, typ):
        """Zamienia przepust na inny, np. dławik na wyjście antenowe; zostaje w tym samym miejscu ścianki."""
        definicja = self.biblioteka.podzespoly[typ]

        def zmiana(p):
            pr.wymien_typ(p, ident, definicja)
            e = pr.element(p, ident)
            if typ != TYP_ANTENY and e["montaz"] == "pokrywa":
                e.update(montaz="dno", postawa="lezy", z=definicja["mocowanie"]["odstep"])      # dławik działa tylko w ściance
            if typ == TYP_ANTENY:
                kreator.sma_do_srodka(p)
        self.zmien(zmiana)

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
        if self.zastosowany is None:
            return True
        # Oznaczenie wydrukowanej części nie zmienia brył, więc nie wymaga przeliczenia.
        return any(self.projekt.get(k) != self.zastosowany.get(k) for k in {*self.projekt, *self.zastosowany} - {"wydruki"})

    def kroki_zastosowania(self):
        """Generator: liczy bryły krok po kroku, na końcu jednym ruchem wpisuje je do dokumentu."""
        if self.braki:
            raise ValueError(self.braki[0].tresc)
        if self.doc is None:
            self.doc = App.newDocument(eksport.bezpieczna_nazwa(self.projekt["nazwa"]))
            self.doc.Label = self.projekt["nazwa"]
        projekt, zespol = copy.deepcopy(self.projekt), zs.Zespol(None)
        for ulamek, opis in zs.kroki(projekt, zespol):
            yield 0.85 * ulamek, opis
        zapis.zastosuj(self.doc, projekt, zespol)
        self.zastosowany, self.zespol, self.raport = projekt, zespol, zespol.raport
        self.zastosowano.emit()
        yield 1.0, "gotowe"

    # ---- wydrukowane części

    def odciski(self):
        """Odciski części z ostatniego przeliczenia; None, gdy projekt zmienił się od tamtej pory."""
        if self.zespol is None or self.niezastosowane:
            return None
        if self._odciski is None or self._odciski[0] is not self.zespol:
            self._odciski = self.zespol, odcisk.z_zespolu(self.zespol)
        return self._odciski[1]

    def oznacz_wydruki(self, klucze, wydrukowane=True):
        """Zapisuje oznaczenie w projekcie i w dokumencie, ale nie w historii: cofnięcie zmiany nie cofa wydruku."""
        odciski = self.odciski()
        if odciski is None:
            return
        for p in (self.projekt, self.zastosowany):
            if wydrukowane:
                wydruki.oznacz(p, {k: odciski[k] for k in klucze if k in odciski}, datetime.date.today().isoformat())
            else:
                wydruki.odznacz(p, klucze)
        self.historia.nadpisz(self.projekt)
        if self.doc is not None:
            zapis.zapisz_wydruki(self.doc, self.zastosowany, self.zespol)
        self.zmieniono.emit()

    def kroki_podgladu(self):
        """Generator brył do przekroju: bieżący projekt bez faktur, które w przekroju byłyby niewidoczne."""
        zespol = zs.Zespol(None)
        yield from zs.kroki({**copy.deepcopy(self.projekt), "faktury": {}}, zespol)
        self.zespol_podgladu = zespol

    def przywroc_zastosowany(self):
        if self.zastosowany is not None:
            self.podmien(copy.deepcopy(self.zastosowany))

    def zadanie_auto(self, cel, sciany, siatka, obracaj_ekran):
        projekt = pietra.podprojekt(self.projekt, self.pietro) if self.pietrowa else self.projekt
        return uklad_auto.Zadanie(copy.deepcopy(projekt), cel, sciany, siatka, obracaj_ekran)
