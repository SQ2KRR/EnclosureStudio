"""Zakładka „Faktura”: wybór powierzchni, galeria wzorów, gładkie obramowania i ramki."""

import copy

from ..dokument import srodowisko
from ..rdzen import faktury, powierzchnie as pw
from ..rdzen.podpowiedzi import tekst as podp
from .galeria import Galeria
from .kontrolki import Komunikat, PoleParametru, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, pl, poziom
from .panel_obudowy import StronaParametrow
from .podglad_faktury import miniatura
from .qt import QtCore, QtGui, QtWidgets, Signal
from enclosure_studio.jezyk import T

W_RADIU = {"pokrywa": T("Góra"), "lewa": T("Lewy bok"), "prawa": T("Prawy bok")}
SKROTY = {"pokrywa": T("Pokrywa"), "przod": T("Przód"), "tyl": T("Tył"), "lewa": T("Lewa"), "prawa": T("Prawa"), "dno": T("Dno")}
BOKI = ("przod", "tyl", "lewa", "prawa")
DOKLADNOSCI = {"szkic": T("Szkic"), "normalna": T("Normalna"), "wysoka": T("Wysoka")}
ORIENTACJE = {"auto": T("Automatycznie"), "na_krawedzi": T("Na krawędzi"), "licem_w_dol": T("Licem w dół"), "licem_w_gore": T("Licem w górę")}
LOSOWE = ("skora_bydleca", "drobne_ziarno")
KAFELEK = (76, 54)


class GaleriaWzorow(Galeria):
    """Wzory powierzchni w jednej skali, więc widać też, który jest drobny, a który gruby."""

    def __init__(self, styl):
        opisy = {pw.GLADKA: (T("Gładka"), T("Bez faktury")), **{k: (w.nazwa, w.opis) for k, w in faktury.WZORY.items()}}
        super().__init__({k: (_kafelek(k, styl), nazwa, opis, "") for k, (nazwa, opis) in opisy.items()}, 4)
        self.styl, self._motyw = styl, styl.nazwa

    def odswiez(self):
        """Obrazki mają barwę obudowy z bieżącego motywu."""
        if self._motyw == self.styl.nazwa:
            return
        self._motyw = self.styl.nazwa
        for kod, k in self.kafelki.items():
            k.pokaz(_kafelek(kod, self.styl))


def _kafelek(kod, styl):
    szer, wys = 2 * KAFELEK[0], 2 * KAFELEK[1]
    if kod != pw.GLADKA:
        return miniatura(kod, styl.lico, szer, wys, mm=13.0)
    obraz = QtGui.QImage(szer, wys, QtGui.QImage.Format_ARGB32)
    obraz.fill(styl.lico)
    return obraz


class PanelFaktury(StronaParametrow):
    wybrano_powierzchnie = Signal(str)

    def __init__(self, sesja, styl):
        super().__init__(sesja, styl)
        self.nazwa, self._stan = "pokrywa", None
        t = self.tresc
        self.wybor_powierzchni = Wybor(SKROTY, self.nazwa, 3, podpowiedz=podp("powierzchnia"), opis=T("Powierzchnia z fakturą"))
        self.wybor_powierzchni.wybrano.connect(self._wybierz_powierzchnie)
        self.tylko_pudelko = etykieta("", "drugi", True)
        t.addWidget(self.tylko_pudelko)
        t.addWidget(Sekcja(T("Powierzchnia")).dodaj(self.wybor_powierzchni))
        self.galeria = GaleriaWzorow(styl)
        self.galeria.wybrano.connect(self._wybierz_wzor)
        t.addWidget(Sekcja(T("Wzór")).dodaj(self.galeria))
        self.ustawienia = pion(odstep=4)
        t.addLayout(self.ustawienia)
        t.addWidget(self._druk())
        t.addStretch(1)
        self.odswiez()

    # ---- stan

    @property
    def faktura(self):
        """Pełne ustawienia bieżącej powierzchni albo None, gdy jest gładka."""
        return pw.przypisane(self.sesja.projekt).get(self.nazwa)

    def pokaz_powierzchnie(self, nazwa):
        self.nazwa = nazwa
        self.wybor_powierzchni.ustaw(nazwa)
        self.odswiez()

    def _wybierz_powierzchnie(self, nazwa):
        self.pokaz_powierzchnie(nazwa)
        self.wybrano_powierzchnie.emit(nazwa)

    def _wybierz_wzor(self, kod):
        if kod == pw.GLADKA:
            self.sesja.zmien(lambda p: p["faktury"].pop(self.nazwa, None))
            return
        stara = self.faktura or srodowisko.ostatnia_faktura()
        nowa = pw.startowa(self.sesja.projekt, kod)
        if stara:
            # Obramowania i ramka opisują obudowę, a nie wzór, więc zmiana wzoru ich nie zeruje.
            nowa.update({k: copy.deepcopy(stara[k]) for k in ("pasy", "ramka", "ramka_szer", "ramka_wys", "kierunek", "tabliczka", "najwezej") if k in stara})
        self.sesja.zmien(lambda p: p["faktury"].update({self.nazwa: nowa}))
        self._zapamietaj()

    def _ustaw(self, zmiany, ostatecznie=True):
        pelna = {**self.faktura, **zmiany}
        self.sesja.zmien(lambda p: p["faktury"].update({self.nazwa: pelna}), ostatecznie)
        if ostatecznie:
            self._zapamietaj()

    def _zapamietaj(self):
        if self.faktura:
            srodowisko.zapamietaj_fakture(self.faktura)

    # ---- odświeżanie

    def odswiez(self):
        dostepne, w_radiu = pw.dostepne(self.sesja.projekt), self.sesja.radiowa
        if self.nazwa not in dostepne:
            self.nazwa = "pokrywa"
            self.wybor_powierzchni.ustaw(self.nazwa)
        self.tylko_pudelko.setText(T("W radiostacji wzór dostają góra i oba boki. Panele leżą w druku licem na stole, a na spodzie stoją nóżki.") if w_radiu
                                   else T("Faktury działają na pudełku i na radiostacji. Rura i obudowa z szufladami zostają gładkie, a wybrane wzory wrócą po zmianie kształtu."))
        self.tylko_pudelko.setVisible(self.sesja.rurowa or self.sesja.pietrowa)
        super().odswiez()
        f = self.faktura
        self.galeria.ustaw(f["wzor"] if f else pw.GLADKA)
        self.galeria.odswiez()
        z_faktura = pw.przypisane(self.sesja.projekt)
        for n, g in self.wybor_powierzchni.przyciski.items():
            g.setVisible(n in dostepne)
            g.setText((W_RADIU if w_radiu else SKROTY).get(n, SKROTY[n]) + ("  ▦" if n in z_faktura else ""))
        # Struktura strony zależy tylko od wzoru i rodzaju ramki; liczby odświeżamy bez przebudowy, żeby suwak nie znikał spod myszy.
        stan = (self.nazwa, f and (f["wzor"], f["kierunek"], f["ramka"], f["zakonczenie"], f["tabliczka"]), bool(z_faktura), self.styl.nazwa)
        if stan != self._stan:
            self._stan = stan
            self._zbuduj_ustawienia(f)
        elif f:
            for klucz, pole in self.pola_faktury.items():
                pole.ustaw(f["pasy"][klucz[1]] if isinstance(klucz, tuple) else f[klucz])
        self._opis_szczegolu(f)

    def _zbuduj_ustawienia(self, f):
        self.pola_faktury = {}
        oproznij(self.ustawienia)
        self.szczegol = None
        if f is None:
            self.ustawienia.addWidget(etykieta(T("Ta powierzchnia zostaje gładka. Wybierz wzór, aby dodać fakturę."), "drugi", True))
            return
        w = faktury.WZORY[f["wzor"]]
        self.szczegol = etykieta("", "trzeci", True)
        wzor = Sekcja(T("Ustawienia wzoru")).dodaj(
            self._pole("podzialka", T("Podziałka"), *w.zakres, podpowiedz=podp("podzialka")),
            self._pole("glebokosc", T("Wysokość wzoru") if f["kierunek"] == "wypukla" else T("Głębokość wzoru"), 0.1, pw.MAKS_WYPUKLOSC, podpowiedz=podp("glebokosc_wzoru")),
            self.szczegol, self._wybor("kierunek", pw.KIERUNKI, f), etykieta(T("Zakończenie przy gładkim pasie"), "drugi"),
            self._wybor("zakonczenie", {k: v for k, v in pw.ZAKONCZENIA.items() if k != "cale_komorki" or w.komorkowy}, f, 2))
        if f["wzor"] in LOSOWE:
            wzor.dodaj(guzik(T("Inny układ"), lambda: self._ustaw({"ziarno": f["ziarno"] % 997 + 1}), podpowiedz=podp("inny_uklad")))
        self.ustawienia.addWidget(wzor)
        self.ustawienia.addWidget(self._sekcja_pasow(f))
        self.ustawienia.addWidget(self._sekcja_ramki(f))
        self.ustawienia.addWidget(Sekcja(T("Zastosuj ten zestaw"), False).dodaj(
            poziom(guzik(T("Do wszystkich boków"), lambda: self._powiel(BOKI), podpowiedz=podp("do_bokow")), guzik(T("Wszędzie poza dnem"), lambda: self._powiel((*BOKI, "pokrywa")), podpowiedz=podp("wszedzie"))),
            guzik(T("Usuń wszystkie faktury"), lambda: self.sesja.zmien(lambda p: p.update(faktury={})), podpowiedz=podp("usun_faktury"))))

    def _pole(self, klucz, opis, od, do, podpowiedz="", jednostka="mm"):
        f = self.faktura
        pasmo = isinstance(klucz, tuple)
        w = PoleParametru(self.styl, opis, jednostka, od, do, f["pasy"][klucz[1]] if pasmo else f[klucz], podpowiedz)
        if pasmo:
            w.zmieniono.connect(lambda v, o, k=klucz[1]: self._ustaw({"pasy": {**self.faktura["pasy"], k: v}}, o))
        else:
            w.zmieniono.connect(lambda v, o, k=klucz: self._ustaw({k: v}, o))
        self.pola_faktury[klucz] = w
        return w

    def _wybor(self, klucz, opcje, f, kolumny=0):
        opis, podpowiedz = {"kierunek": (T("Wzór wypukły albo wklęsły"), "kierunek_wzoru"), "zakonczenie": (T("Zakończenie wzoru"), "zakonczenie"), "ramka": (T("Ramka przy obramowaniach"), "ramka_faktury")}[klucz]
        w = Wybor(opcje, f[klucz], kolumny, podpowiedz=podp(podpowiedz), opis=opis)
        w.wybrano.connect(lambda v: self._ustaw({klucz: v}))
        return w

    def _sekcja_pasow(self, f):
        """Tylko obramowania, które na tej powierzchni coś zmieniają; reszta nie zaśmieca panelu."""
        s = Sekcja(T("Gładkie obramowania"))
        for k in self._obecne_klasy():
            s.dodaj(self._pole(("pasy", k), pw.PASY[k][0], 1.0, 20.0, podpowiedz=podp("pas_gladki")))
        s.dodaj(self._pole("najwezej", T("Najwęższy pas wzoru"), 0.0, 20.0, podpowiedz=podp("najwezej")))
        if "napis" in self._obecne_klasy():
            c = dymek(QtWidgets.QCheckBox(T("Jedno pole pod całym napisem")), podp("tabliczka"))
            c.setChecked(f["tabliczka"])
            c.clicked.connect(lambda v: self._ustaw({"tabliczka": bool(v)}))
            s.dodaj(c)
        return s

    def _obecne_klasy(self):
        plan = self.sesja.plan
        if not plan:
            return ["krawedzie"]
        obrys, wyciecia = pw.zarys(plan, self.nazwa)
        obecne = {k for z in (obrys, *wyciecia) for k in z.klasy} | {q.klasa for q in pw.przeszkody(plan, self.nazwa)}
        if self.nazwa == "pokrywa" and plan.p["napis"]:
            obecne.add("napis")
        return [k for k in pw.PASY if k in obecne]

    def _sekcja_ramki(self, f):
        s = Sekcja(T("Ramka przy obramowaniach")).dodaj(self._wybor("ramka", pw.RAMKI, f))
        if f["ramka"] == "plaska":
            return s.dodaj(etykieta(T("Sam gładki pas, bez krawędzi."), "trzeci", True))
        return s.dodaj(self._pole("ramka_szer", T("Szerokość ramki"), 0.6, 6.0, podpowiedz=podp("ramka_szer")),
                       self._pole("ramka_wys", T("Wysokość ramki") if f["ramka"] == "wypukla" else T("Głębokość ramki"), 0.1, 1.2, podpowiedz=podp("ramka_wys")))

    def _opis_szczegolu(self, f):
        if not f or self.szczegol is None:
            return
        szczegol, dysza = f["podzialka"] * faktury.WZORY[f["wzor"]].szczegol, self.p["dysza"]
        tekst = T("Najdrobniejszy szczegół: {0} mm przy dyszy {1} mm.").format(pl(szczegol, 2), pl(dysza))
        self.szczegol.setText(tekst + ("" if szczegol >= dysza - 1e-6 else T(" Za drobno, zwiększ podziałkę.")))
        self.szczegol.setStyleSheet("" if szczegol >= dysza - 1e-6 else f"color: {self.styl.barwy['uwaga']};")

    def _powiel(self, nazwy):
        wzor = self.faktura
        self.sesja.zmien(lambda p: p["faktury"].update({n: copy.deepcopy(wzor) for n in nazwy if n in pw.dostepne(p)}))

    # ---- druk

    def _druk(self):
        s = Sekcja(T("Siatka i druk"), False)
        return s.dodaj(etykieta(T("Dokładność siatki"), "drugi"), self.wybor("dokladnosc_faktur", DOKLADNOSCI), self.pole("limit_trojkatow", suwak=False), self.pole("dysza", suwak=False),
                       etykieta(T("Ułożenie pokrywy na stole"), "drugi"), self.wybor("orientacja_pokrywy", ORIENTACJE, 2),
                       Komunikat(self.styl, "informacja", T("Fakturę pokrywy najlepiej odda druk na krawędzi, z obramowaniem i podporami. Leżąca pokrywa ma na relief tylko dwie–trzy warstwy.")))


class PasekPodgladu(QtCore.QObject):
    """Pilnuje, żeby plansza pokazywała lico obudowy dokładnie wtedy, gdy otwarta jest zakładka „Faktura”."""

    WIDOK = {"pokrywa": "gora", "dno": "dol", "przod": "przod", "tyl": "tyl", "lewa": "lewo", "prawa": "prawo"}

    def __init__(self, okno, panel):
        super().__init__(okno)
        self.okno, self.panel, self.aktywny = okno, panel, False
        panel.wybrano_powierzchnie.connect(self._na_planszy)
        okno.widoki.wybrano.connect(self._z_planszy)

    def ustaw(self, aktywny):
        self.aktywny = aktywny
        self.okno.plansza.lico = aktywny
        if aktywny:
            self.okno.pokaz_calosc()
            self._na_planszy(self.panel.nazwa)
        self.okno.plansza.update()

    def _na_planszy(self, nazwa):
        if self.okno.plansza.nazwa_rzutu != self.WIDOK[nazwa]:
            self.okno.widoki.ustaw(self.WIDOK[nazwa])
            self.okno.plansza.ustaw_widok(self.WIDOK[nazwa])

    def _z_planszy(self, widok):
        nazwa = next((n for n, w in self.WIDOK.items() if w == widok), None)
        if self.aktywny and nazwa:
            self.panel.pokaz_powierzchnie(nazwa)
