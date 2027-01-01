"""Generator gałek i pokręteł: do elementu z planszy albo niezależnie od obudowy, na oś z suwmiarki."""

import os

from ..bryly import galka as bryly_galki, zespol
from ..dokument import eksport, srodowisko
from ..rdzen import bieznik, galka, galki, obejma
from ..rdzen.podpowiedzi import tekst as podp
from ..rdzen.przestrzen import SWIAT
from ..rdzen.walidacja import do_pokazania
from .galeria import Galeria, obrazek
from .kontrolki import Komunikat, Lista, PoleParametru, Sekcja, dymek, etykieta, guzik, oproznij, pion, pl, poziom, przewijana
from .panel_diod import wiersz
from .podglad_bryly import PodgladBryly
from .qt import Qt, QtCore, QtWidgets
from enclosure_studio.jezyk import T

BARWY = {"galka": "#8A929C", "opona": "#3A3F46", "korbka": "#C9CDD2", "wskaznik": "#F08A24", "kolnierz_galki": "#5B636E", "swiecace_luki": "#59ADFA", "swiecacy_znak": "#59ADFA"}
TROJKATY_PODGLADU = 9000     # podgląd rysuje się w Pythonie, a przy tylu trójkątach gałka jeszcze płynnie się obraca
LUZEM = "luzem"
IDENT = "g"                  # koniec nazw części gałki, która nie należy do żadnego elementu
ZAKRES_SR, ZAKRES_WYS = (10.0, 120.0), (8.0, 60.0)
OSIE_DL = 6.0, 40.0
OBRAZ, MALY_OBRAZ = (92, 74), (72, 54)
CALKOWITE = ("boki", "obejma_luki")


class OknoGalki(QtWidgets.QDialog):
    """`osadzenie` to (spód gałki, oś) elementu z planszy; bez niego oś wybiera się z listy, a gałka staje luzem na planszy.

    `miejsca` to {element: (nazwa, osadzenie)} osi, na które można ją założyć od razu, a `os_luzem` wymiary osi poprawianej gałki.
    """

    def __init__(self, styl, rodzic, ust=None, sr=None, wys=None, osadzenie=None, nazwa="", miejsca=None, na=None, os_luzem=None):
        super().__init__(rodzic)
        self.miejsca, self.element, self.os_luzem, self.stala = miejsca or {}, None, os_luzem, osadzenie is not None
        self.styl, self.osadzenie, self.nazwa, self.czesci, self.ksztalty, self.szkice = styl, osadzenie, nazwa, {}, [], {}
        gotowe = galka.gotowa("strojenie")
        self.ust, self.sr, self.wys = galka.pelne(ust) if ust else gotowe[2], sr or gotowe[0], wys or gotowe[1]
        self.setWindowTitle(T("Gałka: {0}").format(nazwa) if nazwa else T("Generator gałek"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(860, 620)
        self.pola, self.wybory, self.pstryczki = {}, {}, {}
        self.podglad, self.wynik = PodgladBryly(styl), pion(odstep=4)
        self.zegar = QtCore.QTimer(self, singleShot=True, interval=300, timeout=self._przelicz)
        lewa = pion(self.podglad, self.wynik, odstep=8)
        lewa.setStretch(0, 1)
        prawa = QtWidgets.QWidget()
        prawa.setLayout(pion(przewijana(self._ustawienia())))
        prawa.setMinimumWidth(430)
        srodek = poziom(lewa, prawa, odstep=12)
        srodek.setStretch(0, 1)
        self.setLayout(pion(srodek, self._przyciski(), odstep=10, margines=14))
        self.layout().setStretch(0, 1)
        if na in self.miejsca:
            self.gdzie.ustaw(na)
            self._wybrano_miejsce(na)
        self._odswiez()
        self._przelicz()

    # ---- budowa okna

    def _ustawienia(self):
        t = pion(odstep=6)
        self.gotowe = Galeria({k: (obrazek("galki", k, *OBRAZ), v[0], podp("galka_gotowe"), "") for k, v in galka.GOTOWE.items()}, 4)
        self.gotowe.wybrano.connect(self._gotowa)
        t.addWidget(Sekcja(T("Wzór")).dodaj(self.gotowe))
        self.sekcja_opony = Sekcja(T("Opona i bieżnik")).dodaj(self._pstryczek("opona", T("Miękka opona TPU na boku gałki"), self._wlacz_opone), self._bieznik(), self._pole("opona_gr"), self._pole("bieznik_gl"), self._pole("bieznik_skok"))
        self.pole_sr, self.pole_wys = self._wymiar(T("Średnica"), self.sr, ZAKRES_SR, "sr"), self._wymiar(T("Wysokość"), self.wys, ZAKRES_WYS, "wys")
        t.addWidget(Sekcja(T("Wielkość")).dodaj(self.pole_sr, self.pole_wys))
        t.addWidget(self.sekcja_opony)
        t.addWidget(self._obejma())
        self.sekcja_osi = self._os()
        t.addWidget(self.sekcja_osi)
        self.wszystko = dymek(QtWidgets.QCheckBox(T("Wszystkie ustawienia")), podp("galka_wszystko"))
        self.wszystko.toggled.connect(lambda _: self._odswiez())
        t.addWidget(self.wszystko)
        self.dokladne = [
            Sekcja(T("Kształt i bok")).dodaj(wiersz(T("Kształt"), self._lista("ksztalt", galka.KSZTALTY, T("Kształt gałki")), "galka_ksztalt"), wiersz(T("Bok"), self._lista("chwyt", galka.CHWYTY, T("Bok gałki")), "galka_chwyt"),
                                             self._pole("boki"), self._pole("zwezenie"), self._pole("kolnierz_szer"), self._pole("kolnierz_wys")),
            Sekcja(T("Czoło")).dodaj(wiersz(T("Czoło"), self._lista("czolo", galka.CZOLA, T("Czoło gałki")), "galka_czolo"), self._pole("wypuklosc"), self._pole("krawedz"),
                                     wiersz(T("Dla palca"), self._lista("palec", galka.PALCE, T("Dołek albo korbka")), "galka_palec"), self._pole("palec_sr")),
            Sekcja(T("Wskaźnik i skala")).dodaj(wiersz(T("Wskaźnik"), self._lista("wskaznik", galka.WSKAZNIKI, T("Wskaźnik na gałce")), "galka_wskaznik"),
                                               self._pstryczek("wskaznik_osobno", T("Wskaźnik jako osobna część w innym kolorze")), wiersz(T("Skala"), self._lista("skala", galka.SKALE, T("Skala na kołnierzu")), "galka_skala")),
            Sekcja(T("Światło")).dodaj(wiersz(T("Podświetlenie"), self._lista("swiatlo", galka.SWIATLA, T("Podświetlenie gałki")), "galka_swiatlo"), self._pole("swiatlo_sr")),
            Sekcja(T("Trzymanie na osi")).dodaj(wiersz(T("Mocowanie"), self._lista("mocowanie", galka.MOCOWANIA, T("Mocowanie gałki na osi")), "galka_mocowanie"), self._pole("luz"),
                                               self._pstryczek("rowki", T("Oś z 18 rowkami")), self._pstryczek("obciaznik", T("Komora na obciążnik"))),
        ]
        for s in self.dokladne:
            t.addWidget(s)
        t.addStretch(1)
        return t

    def _os(self):
        """Oś do gałki bez elementu z biblioteki: gotowy rozmiar albo własne wymiary."""
        self.rodzaj_osi = Lista(galka.OSIE, "d6", podp("galka_os"), T("Oś gałki"))
        self.rodzaj_osi.wybrano.connect(self._wybrano_os)
        o = {**galki.OS_DOMYSLNA, **(self.os_luzem or {})}
        self.rodzaj_osi.ustaw(next((k for k, v in galka.WYMIARY_OSI.items() if v == (o["sr"], o["plaska"]) and (k == "rowki6") == bool(self.ust["rowki"])), "wlasna"))
        zakresy = {"os_sr": (T("Średnica osi"), 2.0, 12.0, o["sr"]), "os_plaska": (T("Grubość w miejscu ścięcia"), 1.5, 12.0, o["plaska"]), "os_dl": (T("Oś nad panelem"), *OSIE_DL, o["dl"]),
                   "komora_sr": (T("Nakrętka pod gałką: średnica"), 0.0, 40.0, o["komora_sr"]), "komora_wys": (T("Nakrętka pod gałką: wysokość"), 0.0, 10.0, o["komora_wys"])}
        self.pola_osi = {}
        for k, (opis, od, do, wartosc) in zakresy.items():
            w = self.pola_osi[k] = PoleParametru(self.styl, opis, "mm", od, do, wartosc, podp(f"galka_{k}"), suwak=False)
            w.zmieniono.connect(lambda *_, n=k: self._zmieniono_os(n))
        return Sekcja(T("Oś")).dodaj(wiersz(T("Rodzaj osi"), self.rodzaj_osi, "galka_os"), *self.pola_osi.values())

    def _wymiar(self, opis, wartosc, zakres, pole):
        w = PoleParametru(self.styl, opis, "mm", *zakres, wartosc, podp(f"galka_{pole}"))
        w.zmieniono.connect(lambda v, _: (setattr(self, pole, v), self.zegar.start()))
        return w

    def _pole(self, nazwa):
        opis, jednostka, od, do = galka.OPISY[nazwa]
        w = PoleParametru(self.styl, opis, jednostka, od, do, self.ust[nazwa], podp(f"galka_{nazwa}"))
        if nazwa in CALKOWITE:
            w.pole.setDecimals(0)
        w.zmieniono.connect(lambda v, _, n=nazwa: self._zmien(n, int(round(v)) if n in CALKOWITE else v))
        self.pola[nazwa] = w
        return w

    def _lista(self, nazwa, opcje, opis):
        w = Lista(opcje, self.ust[nazwa], podp(f"galka_{nazwa}"), opis)
        w.wybrano.connect(lambda v, n=nazwa: self._zmien(n, v))
        self.wybory[nazwa] = w
        return w

    def _pstryczek(self, nazwa, opis, akcja=None):
        w = dymek(QtWidgets.QCheckBox(opis), podp(f"galka_{nazwa}"))
        w.clicked.connect(lambda v, n=nazwa: akcja(bool(v)) if akcja else self._zmien(n, bool(v)))
        self.pstryczki[nazwa] = w
        return w

    def _przyciski(self):
        self.zapis = guzik(T("Zapisz do druku…"), self._zapisz, podpowiedz=podp("galka_zapisz"))
        if self.stala or self.os_luzem:
            return poziom(None, guzik(T("Anuluj"), self.reject, podpowiedz=podp("anuluj")), self.zapis, guzik(T("Załóż na oś") if self.stala else T("Zmień gałkę"), self.accept, "glowny", podp("galka_zaloz" if self.stala else "galka_zmien")))
        self.gdzie = Lista({LUZEM: T("Luzem, obok obudowy"), **{i: q[0] for i, q in self.miejsca.items()}}, LUZEM, podp("galka_gdzie"), T("Gdzie postawić gałkę"))
        self.gdzie.wybrano.connect(self._wybrano_miejsce)
        self.gdzie.setMinimumContentsLength(20)      # w oknie jest miejsce na całą nazwę, inaczej niż w wąskim panelu
        self.postaw = guzik(T("Postaw na planszy"), self.accept, "glowny", podp("galka_utworz"))
        return poziom(etykieta(T("Gdzie"), "drugi"), self.gdzie, None, guzik(T("Zamknij"), self.reject, podpowiedz=podp("zamknij_okno")), self.zapis, self.postaw)

    def _obejma(self):
        """Pierścień na panelu wokół gałki, z własnym zestawem wymiarów."""
        self.obejma = Galeria({k: (obrazek("obejmy", k, *MALY_OBRAZ), nazwa, podp("galka_obejma"), "") for k, nazwa in obejma.RODZAJE.items()}, 5)
        self.obejma.wybrano.connect(self._wybrano_obejme)
        self.skala_obejmy = self._lista("obejma_skala", obejma.SKALE, T("Skala na obejmie"))
        self.wiersz_skali = QtWidgets.QWidget()
        self.wiersz_skali.setLayout(pion(wiersz(T("Podziałka"), self.skala_obejmy, "galka_obejma_skala")))
        return Sekcja(T("Obejma na panelu")).dodaj(self.obejma, self.wiersz_skali, *(self._pole(n) for n in ("obejma_szer", "obejma_wys", "obejma_luki", "obejma_luk")))

    def _wybrano_obejme(self, rodzaj):
        """Tarcza ze skalą i świecące łuki potrzebują innej szerokości niż zwykły pierścień."""
        if rodzaj in obejma.WIELKOSCI:
            self.ust["obejma_szer"], self.ust["obejma_wys"] = obejma.WIELKOSCI[rodzaj]
        self._zmien("obejma", rodzaj)

    def _bieznik(self):
        self.bieznik = Galeria({k: (obrazek("biezniki", k, *MALY_OBRAZ), nazwa, podp("galka_bieznik"), "") for k, nazwa in bieznik.NAZWY.items()}, 5)
        self.bieznik.wybrano.connect(self._wybrano_bieznik)
        return self.bieznik

    # ---- zmiany

    def _wlacz_opone(self, tak):
        """Opona pasuje do prostego boku, więc przy innym kształcie jej włączenie wybiera walec."""
        if tak and self.ust["ksztalt"] not in galka.Z_OPONA:
            self.ust["ksztalt"] = "walec"
        self._zmien("opona", tak)

    def _wybrano_bieznik(self, wzor):
        """Każdy bieżnik ma własną głębokość i odstęp, przy których żebra są dość grube do druku."""
        _, gl, skok = bieznik.WZORY[wzor]
        self.ust.update(bieznik_gl=gl, bieznik_skok=skok, opona_gr=max(self.ust["opona_gr"], galka.najciensza_opona(wzor)))
        self._zmien("bieznik", wzor)

    def _gotowa(self, nazwa):
        self.sr, self.wys, self.ust = galka.gotowa(nazwa)
        self._odswiez()
        self.zegar.start()

    def _wybrano_miejsce(self, klucz):
        """Na osi elementu z planszy wymiary osi zna już biblioteka."""
        self.element = None if klucz == LUZEM else klucz
        self.osadzenie = self.miejsca[klucz][1] if self.element else None
        self.postaw.setText(T("Załóż na oś") if self.element else T("Postaw na planszy"))
        self._odswiez()
        self.zegar.start()

    @property
    def os_wybrana(self):
        v = {k: w.pole.value() for k, w in self.pola_osi.items()}
        return {"sr": v["os_sr"], "plaska": v["os_plaska"], "dl": v["os_dl"], "komora_sr": v["komora_sr"], "komora_wys": v["komora_wys"]}

    def _zmien(self, nazwa, wartosc):
        self.ust[nazwa] = wartosc
        self._odswiez()
        self.zegar.start()

    def _wybrano_os(self, rodzaj):
        if rodzaj in galka.WYMIARY_OSI:
            sr, plaska = galka.WYMIARY_OSI[rodzaj]
            self.pola_osi["os_sr"].ustaw(sr)
            self.pola_osi["os_plaska"].ustaw(plaska)
            self.ust["rowki"] = rodzaj == "rowki6"
        self._odswiez()
        self.zegar.start()

    def _zmieniono_os(self, nazwa):
        if nazwa in ("os_sr", "os_plaska"):
            self.rodzaj_osi.ustaw("wlasna")
        self.zegar.start()

    def _odswiez(self):
        u, pelne = self.ust, self.wszystko.isChecked()
        self.gotowe.ustaw(next((k for k in galka.GOTOWE if galka.gotowa(k) == (self.sr, self.wys, u)), None))
        self.pole_sr.ustaw(self.sr)
        self.pole_wys.ustaw(self.wys)
        for zbior in (self.pola, self.wybory):
            for n, w in zbior.items():
                w.ustaw(u[n])
        for n, w in self.pstryczki.items():
            w.setChecked(bool(u[n]))
        for s in self.dokladne:
            s.setVisible(pelne)
        z_opona = u["opona"] and u["ksztalt"] in galka.Z_OPONA
        stopien, okragla = u["ksztalt"] == "stopien", u["ksztalt"] in ("walec", "stozek", "stopien")
        for n, widac in (("boki", u["ksztalt"] in ("gwiazda", "wielokat")), ("zwezenie", u["ksztalt"] == "stozek"), ("kolnierz_szer", stopien), ("kolnierz_wys", stopien), ("wypuklosc", u["czolo"] != "plaskie"), ("palec_sr", u["palec"] == "dolek"),
                         ("opona_gr", z_opona), ("bieznik_gl", z_opona and u["bieznik"] != "gladka"), ("bieznik_skok", z_opona and u["bieznik"] != "gladka")):
            self.pola[n].setVisible(widac)
        for n, widac in (("obejma_szer", u["obejma"] != "brak"), ("obejma_wys", u["obejma"] != "brak"), ("obejma_luki", u["obejma"] == "swiatlo"), ("obejma_luk", u["obejma"] == "swiatlo"), ("swiatlo_sr", u["swiatlo"] != "brak")):
            self.pola[n].setVisible(widac)
        self.sekcja_osi.setVisible(self.osadzenie is None)
        self.wiersz_skali.setVisible(u["obejma"] == "skala")
        self.obejma.ustaw(u["obejma"])
        self.bieznik.setVisible(z_opona)
        self.bieznik.ustaw(u["bieznik"])
        self.wybory["chwyt"].setEnabled(okragla and not u["opona"])
        self.wybory["skala"].setEnabled(stopien)
        self.wybory["palec"].setEnabled(u["ksztalt"] not in ("strzalka", "gwiazda"))
        self.pstryczki["opona"].setChecked(bool(z_opona))
        self.pstryczki["wskaznik_osobno"].setEnabled(u["wskaznik"] != "brak")

    # ---- wynik

    def _miejsce(self):
        if self.osadzenie is not None:
            return self.osadzenie
        return galki.SPOD, galki.os_wlasna(self.os_wybrana)

    def _przelicz(self):
        dol, os_ = self._miejsce()
        g, uwagi = galka.policz(self.ust, self.sr, self.wys, dol, os_)
        self.ksztalty = galka.ksztalty(g, IDENT, SWIAT)
        QtWidgets.QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.czesci, self.szkice = bryly_galki.czesci(self.ksztalty), bryly_galki.siatki(self.ksztalty, TROJKATY_PODGLADU)
        except (RuntimeError, ValueError, ArithmeticError) as blad:      # błędy jądra brył dziedziczą po RuntimeError
            self.czesci, uwagi = {}, uwagi + [("blad", T("tej gałki nie da się zbudować: {0}").format(blad))]
        finally:
            QtWidgets.QApplication.restoreOverrideCursor()
        self.podglad.pokaz([(self._szkic(k, s), BARWY[zespol.rodzaj_czesci(k)]) for k, s in self.czesci.items()])
        oproznij(self.wynik)
        self.wynik.addWidget(etykieta(self._opis(g), "drugi", True))
        for poziom_, tresc in uwagi:
            self.wynik.addWidget(Komunikat(self.styl, poziom_, do_pokazania(tresc)))
        self.zapis.setEnabled(bool(self.czesci))

    def _szkic(self, klucz, bryla):
        """Opona ze wzorem ze ścianki jest siatką; w podglądzie rzadszą niż w pliku."""
        siatka = self.szkice.get(klucz)
        return (siatka.punkty.tolist(), siatka.trojkaty.tolist()) if siatka else bryla

    def _opis(self, g):
        wynik = T("Ø{0} × {1} mm.").format(pl(2 * g.r), pl(g.gora - g.dol))
        if g.sruba_z:
            wynik += T(" Do kupienia: śruba dociskowa M3{0}.").format(T(" i nakrętka M3") if g.u["mocowanie"] == "nakretka" else "")
        if g.palec and g.u["palec"] == "korbka":
            wynik += T(" Korbka: śruba M3 × {0} mm.").format(galka.dlugosc_sruby_korbki(g))
        if g.obciaznik:
            wew, zew, wierzch = g.obciaznik
            wynik += T(" Komora obciążnika: {0} cm³, na śrut albo podkładki zalane żywicą.").format(pl(3.14159 * (zew ** 2 - wew ** 2) * (wierzch - g.dol) / 1000))
        return wynik

    def _zapisz(self):
        nazwa = T("Gałka {0}x{1}").format(pl(self.sr), pl(self.wys))
        start = os.path.join(srodowisko.katalog_eksportu(), eksport.nazwa_pliku(nazwa) + ".3mf")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, T("Zapisz gałkę"), start, "3MF (*.3mf);;STL (*.stl);;STEP (*.step)")
        if plik:
            srodowisko.zapamietaj_katalog_eksportu(os.path.dirname(plik))
            self.zapisz_w(plik)

    def zapisz_w(self, plik):
        try:
            pliki = eksport.zapisz_galke(self.ksztalty, self.czesci, plik, bryly_galki.siatki(self.ksztalty))
        except (OSError, RuntimeError, ValueError) as blad:
            self.wynik.addWidget(Komunikat(self.styl, "blad", T("Nie zapisano: {0}").format(blad)))
            return []
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", T("Zapisano: {0}").format("\n".join(os.path.basename(f) for f in pliki))))
        return pliki
