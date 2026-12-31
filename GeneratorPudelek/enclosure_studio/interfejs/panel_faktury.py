"""Zakładka „Faktura”: wybór powierzchni, galeria wzorów, gładkie obramowania i ramki."""

import copy

from ..dokument import srodowisko
from ..rdzen import faktury, powierzchnie as pw
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Karta, Komunikat, PoleParametru, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, pl, poziom
from .panel_obudowy import StronaParametrow
from .podglad_faktury import miniatura
from .qt import Qt, QtCore, QtGui, QtWidgets, Signal
from enclosure_studio.jezyk import T

SKROTY = {"pokrywa": T("Pokrywa"), "przod": T("Przód"), "tyl": T("Tył"), "lewa": T("Lewa"), "prawa": T("Prawa"), "dno": T("Dno")}
BOKI = ("przod", "tyl", "lewa", "prawa")
DOKLADNOSCI = {"szkic": T("Szkic"), "normalna": T("Normalna"), "wysoka": T("Wysoka")}
ORIENTACJE = {"auto": T("Automatycznie"), "na_krawedzi": T("Na krawędzi"), "licem_w_dol": T("Licem w dół"), "licem_w_gore": T("Licem w górę")}
LOSOWE = ("skora_bydleca", "drobne_ziarno")
KAFELEK = (76, 54)


class KafelekWzoru(Karta):
    """Kawałek ścianki w powiększeniu, oświetlony z lewej u góry."""

    def __init__(self, obraz, nazwa, opis):
        podpis = etykieta(nazwa, "trzeci", True)
        podpis.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        podpis.setMinimumHeight(26)
        self.rysunek = QtWidgets.QLabel()
        self.rysunek.setAlignment(Qt.AlignCenter)
        super().__init__(pion(self.rysunek, podpis, odstep=3), 4)
        self.setCursor(Qt.PointingHandCursor)
        dymek(self, opis)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAccessibleName(nazwa)
        self.pokaz(obraz)

    def pokaz(self, obraz):
        mapa = QtGui.QPixmap.fromImage(obraz)
        mapa.setDevicePixelRatio(2.0)
        self.rysunek.setPixmap(mapa)

    def keyPressEvent(self, z):
        if z.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.klik.emit()
        else:
            super().keyPressEvent(z)


class PanelFaktury(StronaParametrow):
    wybrano_powierzchnie = Signal(str)

    def __init__(self, sesja, styl):
        super().__init__(sesja, styl)
        self.nazwa, self._stan, self._motyw = "pokrywa", None, None
        t = self.tresc
        self.wybor_powierzchni = Wybor(SKROTY, self.nazwa, 3, podpowiedz=podp("powierzchnia"), opis=T("Powierzchnia z fakturą"))
        self.wybor_powierzchni.wybrano.connect(self._wybierz_powierzchnie)
        self.tylko_pudelko = etykieta(T("Faktury działają na pudełku. Rura i obudowa z szufladami zostają gładkie, a wybrane wzory wrócą po zmianie kształtu."), "drugi", True)
        t.addWidget(self.tylko_pudelko)
        t.addWidget(Sekcja(T("Powierzchnia")).dodaj(self.wybor_powierzchni))
        t.addWidget(Sekcja(T("Wzór")).dodaj(self._galeria()))
        self.ustawienia = pion(odstep=4)
        t.addLayout(self.ustawienia)
        t.addWidget(self._druk())
        t.addStretch(1)
        self.odswiez()

    # ---- galeria

    def _galeria(self):
        self.kafelki = {}
        siatka = QtWidgets.QGridLayout()
        siatka.setSpacing(5)
        opisy = {pw.GLADKA: (T("Gładka"), T("Bez faktury"))}
        opisy.update({k: (w.nazwa, w.opis) for k, w in faktury.WZORY.items()})
        for i, (kod, (nazwa, opis)) in enumerate(opisy.items()):
            k = KafelekWzoru(self._obraz_kafelka(kod), nazwa, opis)
            k.klik.connect(lambda c=kod: self._wybierz_wzor(c))
            self.kafelki[kod] = k
            siatka.addWidget(k, i // 4, i % 4)
        w = QtWidgets.QWidget()
        w.setLayout(siatka)
        siatka.setContentsMargins(0, 0, 0, 0)
        self._motyw = self.styl.nazwa
        return w

    def _obraz_kafelka(self, kod):
        szer, wys = 2 * KAFELEK[0], 2 * KAFELEK[1]
        if kod == pw.GLADKA:
            obraz = QtGui.QImage(szer, wys, QtGui.QImage.Format_ARGB32)
            obraz.fill(self.styl.lico)
            return obraz
        # Wszystkie kafelki w tej samej skali, więc widać też, który wzór jest drobny, a który gruby.
        return miniatura(kod, self.styl.lico, szer, wys, mm=13.0)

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
        nowa = pw.domyslna(kod)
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
        self.tylko_pudelko.setVisible(self.sesja.rurowa or self.sesja.szufladowa)
        super().odswiez()
        f = self.faktura
        for kod, k in self.kafelki.items():
            k.zaznacz(kod == (f["wzor"] if f else pw.GLADKA))
        if self._motyw != self.styl.nazwa:
            self._motyw = self.styl.nazwa
            for kod, k in self.kafelki.items():
                k.pokaz(self._obraz_kafelka(kod))
        z_faktura = pw.przypisane(self.sesja.projekt)
        for n, g in self.wybor_powierzchni.przyciski.items():
            g.setText(SKROTY[n] + ("  ▦" if n in z_faktura else ""))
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
        self.sesja.zmien(lambda p: p["faktury"].update({n: copy.deepcopy(wzor) for n in nazwy}))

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
