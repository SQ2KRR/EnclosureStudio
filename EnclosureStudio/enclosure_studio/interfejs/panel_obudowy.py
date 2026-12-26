"""Zakładki „Obudowa” i „Uszczelka”: profil, parametry i wynik obliczeń."""

import os

from ..dokument import eksport, srodowisko
from ..rdzen import krawedzie, podpowiedzi, styk, wkrety
from ..rdzen import projekt as pr
from ..rdzen import uszczelka as obl
from ..rdzen.pismo import CZCIONKI
from ..rdzen.walidacja import po_polsku
from .kontrolki import Komunikat, Lista, PoleParametru, Sekcja, Wybor, etykieta, guzik, oproznij, pion, pl, poziom, przewijana
from .panel_elementu import wiersz
from .qt import QtWidgets

POKRYWY = {"wkrety": "Wkręty", "zatrzaski": "Zatrzaski", "wsuwana": "Wsuwana"}
SRUBY = {"wewnatrz": "Wewnątrz", "na_zewnatrz": "Na zewnątrz"}
WENTYLACJA = {"brak": "Brak", "sciany": "Ścianki", "pokrywa": "Pokrywa", "sciany_i_pokrywa": "Obie"}
NAROZA = {"okragle": "Zaokrąglone", "pancerne": "Słupy śrub"}
MOCOWANIE_SZYBKI = {"klejona": "Wklejana", "ramka": "Przykręcana ramka"}
SZYBKI = {"pet": ("PET z butelki, 0,3 mm", 0.3), "1": ("1 mm", 1.0), "2": ("2 mm", 2.0), "3": ("Pleksi 3 mm", 3.0)}
USZY = {"brak": "Brak", "2": "Dwa", "4": "Cztery"}
ZALEZNE = {"krawedz_dna_wym": ("krawedz_dna", "brak"), "krawedz_pokrywy_wym": ("krawedz_pokrywy", "brak"),
           "stopka_wym": ("stopki_slupkow", False), "pachwina_wym": ("pachwiny_dna", False), "kolnierz_wys": ("kolnierze_zlaczy", False),
           "zebro_wys": ("zebra", False), "zebro_szer": ("zebra", False), "zebro_rozstaw": ("zebra", False),
           "cokol_wys": ("cokol", False), "ramka_okna_wys": ("ramka_okna", False), "ramka_okna_szer": ("ramka_okna", False),
           "oslona_wys": ("oslony_zlaczy", False), "naroznik_gr": ("narozniki_tpu", False), "ucho_otwor": ("uszy", "brak"),
           "szczelina_szer": ("wentylacja", "brak"), "szczelina_dl": ("wentylacja", "brak"), "szczelina_odstep": ("wentylacja", "brak"),
           "szybka_gr": ("szybka", False), "szybka_zakladka": ("szybka", False), "szybka_uszczelka": ("szybka", False)}
USZCZELKA_SZYBKI = ("szybka_usz_szer", "szybka_usz_wys", "szybka_usz_scisk", "szybka_usz_dodatek")
MATERIALY = {m: m for m in ("PETG", "PLA", "ASA", "ABS")}


class StronaParametrow(QtWidgets.QWidget):
    """Strona z polami powiązanymi z parametrami projektu; wartości odświeżają się po każdej zmianie."""

    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl, self.pola, self.wybory, self.pstryczki = sesja, styl, {}, {}, {}
        self.tresc = pion(odstep=4)
        self.setLayout(pion(przewijana(self.tresc)))
        sesja.zmieniono.connect(self.odswiez)

    @property
    def p(self):
        return self.sesja.projekt["parametry"]

    def pole(self, nazwa, podpowiedz="", suwak=True):
        opis, jednostka, od, do = pr.OPISY[nazwa]
        w = PoleParametru(self.styl, opis, jednostka, od, do, self.p[nazwa], podpowiedz or podpowiedzi.tekst(nazwa), suwak)
        w.zmieniono.connect(lambda v, ostatecznie, n=nazwa: self.sesja.zmien(lambda p: p["parametry"].update({n: v}), ostatecznie))
        self.pola[nazwa] = w
        return w

    def wybor(self, nazwa, opcje, kolumny=0):
        w = Wybor(opcje, self.p[nazwa], kolumny)
        w.setToolTip(podpowiedzi.tekst(nazwa))
        w.wybrano.connect(lambda v, n=nazwa: self.sesja.zmien(lambda p: p["parametry"].update({n: v})))
        self.wybory[nazwa] = w
        return w

    def lista(self, nazwa, opcje):
        w = Lista(opcje, self.p[nazwa])
        w.setToolTip(podpowiedzi.tekst(nazwa))
        w.wybrano.connect(lambda v, n=nazwa: self.sesja.zmien(lambda p: p["parametry"].update({n: v})))
        self.wybory[nazwa] = w
        return w

    def pstryczek(self, nazwa, opis):
        w = QtWidgets.QCheckBox(opis)
        w.setToolTip(podpowiedzi.tekst(nazwa))
        w.setChecked(self.p[nazwa])
        w.clicked.connect(lambda v, n=nazwa: self.sesja.zmien(lambda p: p["parametry"].update({n: bool(v)})))
        self.pstryczki[nazwa] = w
        return w

    def odswiez(self):
        self._pokaz_zalezne()
        for n, w in self.pola.items():
            w.ustaw(self.p[n])
        for n, w in self.wybory.items():
            w.ustaw(self.p[n])
        for n, w in self.pstryczki.items():
            w.setChecked(self.p[n])


    def _pokaz_zalezne(self):
        """Pole wymiaru znika, gdy rozwiązanie, którego dotyczy, jest wyłączone."""
        for pole, (parametr, wylaczone) in ZALEZNE.items():
            if pole in self.pola:
                self.pola[pole].setVisible(self.p[parametr] != wylaczone)


class PanelObudowy(StronaParametrow):
    def __init__(self, sesja, styl):
        super().__init__(sesja, styl)
        t, self.otwory = self.tresc, {}
        self.profil = Wybor({k: v[0] for k, v in pr.PROFILE.items()}, sesja.projekt["profil"], 2)
        self.profil.wybrano.connect(self._profil)
        self.uszczelnij = QtWidgets.QCheckBox("Uszczelnij")
        self.wzmocnij = QtWidgets.QCheckBox("Wzmocnij")
        for c in (self.uszczelnij, self.wzmocnij):
            c.clicked.connect(lambda _: self._profil(self.sesja.projekt["profil"]))
        for w, klucz in ((self.profil, "profil"), (self.uszczelnij, "uszczelnij"), (self.wzmocnij, "wzmocnij")):
            w.setToolTip(podpowiedzi.tekst(klucz))
        t.addWidget(Sekcja("Profil").dodaj(self.profil, poziom(self.uszczelnij, self.wzmocnij, None)))
        t.addWidget(Sekcja("Ścianki i naroża").dodaj(*(self.pole(n) for n in ("sciana", "dno", "pokrywa", "promien"))))
        t.addWidget(Sekcja("Krawędzie", False).dodaj(
            etykieta("Spód podstawy", "drugi"), self.wybor("krawedz_dna", krawedzie.RODZAJE), self.pole("krawedz_dna_wym"),
            etykieta("Góra pokrywy", "drugi"), self.wybor("krawedz_pokrywy", krawedzie.RODZAJE), self.pole("krawedz_pokrywy_wym"),
            self.pole("krawedz_styku"),
            etykieta("Promień naroży pionowych jest niezależny; ustawisz go wyżej.", "trzeci", True)))
        self.tolerancje = Wybor({k: v[0] for k, v in pr.TOLERANCJE.items()}, self._biezaca_tolerancja())
        self.tolerancje.wybrano.connect(lambda k: self.sesja.zmien(lambda p: p["parametry"].update(pr.TOLERANCJE[k][1])))
        t.addWidget(Sekcja("Luzy montażowe").dodaj(self.tolerancje, *(self.pole(n) for n in ("luz_plytki", "odstep_elementow", "luz_pokrywy", "luz_prowadnicy", "luz_swiatlowodu"))))
        self.opis_wkreta = etykieta("", "trzeci", True)
        t.addWidget(Sekcja("Pokrywa").dodaj(self.wybor("rodzaj_pokrywy", POKRYWY), wiersz("Wkręt", self.lista("wkret_pokrywy", self._wkrety())), self.opis_wkreta,
                                            etykieta("Położenie śrub", "drugi"), self.wybor("polozenie_srub", SRUBY), self.pole("rozstaw_srub"),
                                            self.pole("zakladka"), self.pole("luz_zakladki")))
        self.napis = QtWidgets.QLineEdit(self.p["napis"])
        self.napis.setPlaceholderText("Tekst na pokrywie")
        self.napis.editingFinished.connect(self._napis)
        self.napis.setToolTip(podpowiedzi.tekst("napis"))
        t.addWidget(Sekcja("Napis").dodaj(self.napis, self.wybor("napis_czcionka", {k: v[0] for k, v in CZCIONKI.items()}), self.pole("napis_wys"), self.pole("napis_gleb"),
                                          self.pstryczek("napis_auto", "Ustaw w wolnym miejscu"), etykieta("Napis można przeciągać na planszy w widoku z góry.", "trzeci", True)))
        t.addWidget(Sekcja("Wentylacja", False).dodaj(self.wybor("wentylacja", WENTYLACJA, 2), *(self.pole(n) for n in ("szczelina_szer", "szczelina_dl", "szczelina_odstep"))))
        t.addWidget(Sekcja("Wzmocnienia", False).dodaj(self.pstryczek("stopki_slupkow", "Stopki u nasady słupków"), self.pole("stopka_wym"),
                                                       self.pstryczek("pachwiny_dna", "Skos w narożu ścianki i dna"), self.pole("pachwina_wym"),
                                                       self.pstryczek("kolnierze_zlaczy", "Pogrubienie wokół złączy"), self.pole("kolnierz_wys"),
                                                       self.pstryczek("zebra", "Żebra na ściankach"), self.pstryczek("zebra_pelne", "Żebra na całą wysokość, omijające złącza"), *(self.pole(n) for n in ("zebro_wys", "zebro_szer", "zebro_rozstaw")),
                                                       self.pstryczek("oslony_zlaczy", "Osłony złączy"), self.pole("oslona_wys"),
                                                       self.pstryczek("narozniki_tpu", "Nakładki TPU na naroża"), self.pole("naroznik_gr")))
        t.addWidget(Sekcja("Styl terenowy", False).dodaj(etykieta("Naroża", "drugi"), self.wybor("naroza", NAROZA), self.pstryczek("cokol", "Cokół ze skosem"), self.pole("cokol_wys"),
                                                         self.pstryczek("ramka_okna", "Ramka ochronna wokół ekranu"), self.pole("ramka_okna_wys"), self.pole("ramka_okna_szer"),
                                                         etykieta("Cały zestaw włącza profil „Terenowa”.", "trzeci", True)))
        t.addWidget(Sekcja("Dławiki kablowe", False).dodaj(self.pole("luz_gwintu"), self.pstryczek("podkladki_dlawikow", "Podkładka TPU pod kołnierz"), self.pole("podkladka_gr"),
                                                           etykieta("Dławik dodasz z biblioteki, z grupy „Złącza panelowe”. Rozmiar wybierzesz w zakładce Element.", "trzeci", True)))
        t.addWidget(Sekcja("Uszy do przykręcenia", False).dodaj(self.wybor("uszy", USZY), self.pole("ucho_otwor")))
        t.addWidget(Sekcja("Wymiary narzucone", False).dodaj(*(self.pole(n, suwak=False) for n in ("min_dx", "min_dy", "min_dz", "max_dx", "max_dy", "max_dz"))))
        t.addWidget(self._drukarka())
        t.addStretch(1)
        self.odswiez()

    def _wkrety(self):
        return wkrety.do_wyboru(self.sesja.projekt["wkrety"], self.p["wkret_pokrywy"])

    def _biezaca_tolerancja(self):
        return next((k for k, (_, v) in pr.TOLERANCJE.items() if all(abs(self.p[n] - w) < 1e-6 for n, w in v.items())), None)

    def _drukarka(self):
        self.profile = QtWidgets.QComboBox()
        self.profile.setEditable(True)
        self.profile.lineEdit().setPlaceholderText("Nazwa drukarki i materiału")
        self._wczytaj_profile()
        return Sekcja("Drukarka i materiał", False).dodaj(
            self.wybor("material", MATERIALY), self.pole("kompensacja_otworow"),
            self._otwor_wkreta("wkret_2x10"), self._otwor_wkreta("wkret_3x10"), self._otwor_wkreta("sruba_m3x10"), self.profile,
            poziom(guzik("Zapisz profil", self._zapisz_profil), guzik("Zastosuj profil", self._zastosuj_profil)),
            etykieta("Profil pamięta luzy i średnice otworów dobrane na próbnikach.", "trzeci", True))

    def _otwor_wkreta(self, ident):
        w = self.sesja.projekt["wkrety"][ident]
        pole = PoleParametru(self.styl, f"Otwór: {w['nazwa'].split(',')[0]}", "mm", 0.8, 3.4, w["otwor"], suwak=False)
        pole.zmieniono.connect(lambda v, _: self.sesja.zmien(lambda p: p["wkrety"][ident].update(otwor=v)))
        self.otwory[ident] = pole
        return pole

    def _wczytaj_profile(self):
        self.profile.clear()
        self.profile.addItems(sorted(srodowisko.profile_druku()))
        self.profile.setEditText("")

    def _zapisz_profil(self):
        nazwa = self.profile.currentText().strip()
        if nazwa:
            srodowisko.zapisz_profil_druku(nazwa, self.sesja.projekt)
            self._wczytaj_profile()
            self.profile.setEditText(nazwa)

    def _zastosuj_profil(self):
        nazwa = self.profile.currentText().strip()
        if nazwa in srodowisko.profile_druku():
            self.sesja.zmien(lambda p: srodowisko.zastosuj_profil_druku(nazwa, p))

    def _profil(self, profil):
        self.sesja.zmien(lambda p: pr.zastosuj_profil(p, profil, self.uszczelnij.isChecked(), self.wzmocnij.isChecked()))

    def _napis(self):
        if self.napis.text() != self.p["napis"]:
            self.sesja.zmien(lambda p: p["parametry"].update(napis=self.napis.text()))

    def odswiez(self):
        super().odswiez()
        self.profil.ustaw(self.sesja.projekt["profil"])
        self.tolerancje.ustaw(self._biezaca_tolerancja())
        w = self.sesja.projekt["wkrety"].get(self.p["wkret_pokrywy"])
        self.opis_wkreta.setText(f"{wkrety.RODZAJE.get(w['rodzaj'], '')}, otwór Ø{pl(w['otwor'])} mm" if w else "")
        self.uszczelnij.setChecked(self.p["uszczelnienie"])
        self.wzmocnij.setChecked(self.p["zebra"] and self.p["oslony_zlaczy"])
        for ident, pole in self.otwory.items():
            pole.ustaw(self.sesja.projekt["wkrety"][ident]["otwor"])
        if not self.napis.hasFocus():
            self.napis.setText(self.p["napis"])


class PanelUszczelki(StronaParametrow):
    def __init__(self, sesja, styl, otworz_generator, otworz_pierscienie):
        super().__init__(sesja, styl)
        t = self.tresc
        self.wlacz = QtWidgets.QCheckBox("Uszczelka między korpusem a pokrywą")
        self.wlacz.clicked.connect(self._przelacz)
        self.wynik = pion(odstep=6)
        t.addWidget(self.wlacz)
        t.addWidget(Sekcja("Wynik").dodaj(self.wynik))
        t.addWidget(Sekcja("Przekrój").dodaj(self.wybor("uszczelka_przekroj", obl.PRZEKROJE, 2), *(self.pole(n) for n in ("uszczelka_szer", "uszczelka_wys", "uszczelka_scisk"))))
        t.addWidget(self._druk_tpu())
        t.addWidget(Sekcja("Styk z pokrywą").dodaj(self.wybor("styk_pokrywy", styk.STYKI, 1)))
        t.addWidget(Sekcja("Materiał").dodaj(self.wybor("uszczelka_material", {k: v[0] for k, v in obl.MATERIALY.items()}),
                                             self.pole("uszczelka_gestosc")))
        t.addWidget(Sekcja("Rowek", False).dodaj(self.pole("uszczelka_wypelnienie_rowka"), self.pole("rowek_brzeg")))
        t.addWidget(self._szybka())
        t.addWidget(Sekcja("Złącza").dodaj(self.pstryczek("uszczelki_zlaczy", "Uszczelki gniazd SMA od środka"),
                                           guzik("Uszczelka złącza na wymiar…", otworz_pierscienie, podpowiedz="SMA, RP-SMA, N, BNC i inne: średnica wewnętrzna, zewnętrzna i grubość")))
        t.addWidget(guzik("Uszczelka niezależna od obudowy…", otworz_generator))
        t.addWidget(Komunikat(styl, "informacja", "Szczelności nie da się obliczyć. Przed włożeniem elektroniki zrób próbę wodną pustej obudowy."))
        t.addStretch(1)
        self.odswiez()

    def _szybka(self):
        self.szybki = Wybor({k: v[0] for k, v in SZYBKI.items()}, None, 2)
        self.szybki.wybrano.connect(lambda k: self.sesja.zmien(lambda p: p["parametry"].update(szybka_gr=SZYBKI[k][1])))
        mocowanie = Wybor(MOCOWANIE_SZYBKI, self.p["mocowanie_szybki"])
        mocowanie.setToolTip(podpowiedzi.tekst("mocowanie_szybki"))
        mocowanie.wybrano.connect(lambda v: self.sesja.zmien(lambda p: pr.przykrec_szybke(p, v == "ramka")))
        self.wybory["mocowanie_szybki"] = mocowanie
        wkret = self.lista("wkret_ramki", wkrety.do_wyboru(self.sesja.projekt["wkrety"], self.p["wkret_ramki"]))
        self.tylko_ramka = QtWidgets.QWidget()
        self.tylko_ramka.setLayout(pion(poziom(etykieta("Wkręt ramki"), wkret),
                                        etykieta("Po zmianie grubości szybki drukujesz od nowa tylko ramkę. Pokrywa i uszczelka zostają.", "trzeci", True), odstep=4))
        self.opis_uszczelki_szybki = etykieta("", "drugi", True)
        return Sekcja("Szybka wyświetlacza").dodaj(self.pstryczek("szybka", "Szybka z własną uszczelką"), mocowanie, self.szybki, self.pole("szybka_gr", suwak=False), self.tylko_ramka,
                                                   *(self.pole(n) for n in ("szybka_zakladka", "szybka_uszczelka", *USZCZELKA_SZYBKI)), self.opis_uszczelki_szybki, self.pole("okno_margines"))

    def _pokaz_zalezne(self):
        super()._pokaz_zalezne()
        szybka, ramka = self.p["szybka"], self.p["mocowanie_szybki"] == "ramka"
        for w in (self.wybory["mocowanie_szybki"], self.szybki):
            w.setVisible(szybka)
        self.tylko_ramka.setVisible(szybka and ramka)
        for n in ("szybka_zakladka", "szybka_uszczelka"):
            self.pola[n].setVisible(szybka and not ramka)
        for w in (*(self.pola[n] for n in USZCZELKA_SZYBKI), self.opis_uszczelki_szybki):
            w.setVisible(szybka and ramka)
        self.opis_uszczelki_szybki.setText(self._opis_uszczelki_szybki())
        self.szybki.ustaw(next((k for k, (_, gr) in SZYBKI.items() if abs(gr - self.p["szybka_gr"]) < 1e-6), None))

    def _opis_uszczelki_szybki(self):
        oprawy = list(self.sesja.plan.oprawy.values()) if self.sesja.plan else []
        if not oprawy:
            return "Wymiary uszczelki pojawią się po dodaniu wyświetlacza."
        q, r = oprawy[0].uszczelka, oprawy[0].rowek
        return f"Uszczelka {pl(q.szer, 2)} × {pl(q.wys, 2)} mm wystaje z rowka {pl(q.wys - r.glebokosc, 2)} mm. Ścisk {q.scisk:.0f}%."

    def _druk_tpu(self):
        self.zapisz_tpu = guzik("Zapisz same części z TPU (3MF)…", self._zapisz_tpu, "glowny", podpowiedzi.tekst("zapisz_tpu"))
        self.wynik_tpu = pion(odstep=4)
        return Sekcja("Druk uszczelki").dodaj(self.pole("uszczelka_dodatek"), self.zapisz_tpu, self.wynik_tpu)

    def _zapisz_tpu(self):
        ustawienia = srodowisko.ustawienia()
        katalog = QtWidgets.QFileDialog.getExistingDirectory(self, "Gdzie zapisać uszczelki", ustawienia.GetString("KatalogEksportu", ""))
        if katalog:
            ustawienia.SetString("KatalogEksportu", katalog)
            self.zapisz_tpu_w(katalog)

    def zapisz_tpu_w(self, katalog):
        oproznij(self.wynik_tpu)
        try:
            pliki, kontrola = eksport.eksportuj_tpu(self.sesja.projekt, katalog)
        except (OSError, RuntimeError, ValueError) as blad:
            self.wynik_tpu.addWidget(Komunikat(self.styl, "blad", f"Nie zapisano: {blad}"))
            return []
        wiszace = [nazwa for nazwa, pole in kontrola if pole > 0.5]
        if wiszace:
            self.wynik_tpu.addWidget(Komunikat(self.styl, "ostrzezenie", f"Te części potrzebują podpór: {', '.join(wiszace)}"))
        nazwy = "\n".join(os.path.basename(f) for f in pliki)
        self.wynik_tpu.addWidget(Komunikat(self.styl, "gotowe", f"Zapisano w {katalog}:\n{nazwy}\nCzęści leżą płasko i nie potrzebują podpór." if not wiszace else f"Zapisano w {katalog}:\n{nazwy}"))
        return pliki

    def _przelacz(self, tak):
        self.sesja.zmien(lambda p: pr.zastosuj_profil(p, p["profil"] if p["profil"] not in ("uszczelniana", "terenowa") or tak else "standardowa", bool(tak), p["parametry"]["zebra"]))

    def odswiez(self):
        super().odswiez()
        self.wlacz.setChecked(self.p["uszczelnienie"])
        self.zapisz_tpu.setEnabled(self.p["uszczelnienie"])
        oproznij(self.wynik)
        o = self.sesja.plan.ocena_uszczelki if self.sesja.plan else None
        if not o:
            self.wynik.addWidget(etykieta("Włącz uszczelkę, żeby zobaczyć rowek, siłę docisku i ugięcie pokrywy.", "drugi", True))
            return
        wiersze = (("Uszczelka", f"{o.przekroj.szer:.2f} × {o.przekroj.wys:.2f} mm"), ("Ścisk", f"{o.przekroj.scisk:.0f}%"), ("Rowek", f"{o.rowek.szerokosc:.2f} × {o.rowek.glebokosc:.2f} mm"), ("Wysokość po ścisku", f"{o.rowek.wysokosc_po:.2f} mm"),
                   ("Wypełnienie rowka", f"{o.rowek.wypelnienie:.0f}%"), ("Obwód", f"{o.obwod:.0f} mm"),
                   ("Docisk, szacunek", f"{o.sila:.0f} N"), ("Na jeden wkręt", f"{o.sila_na_srube:.0f} N"), ("Ugięcie pokrywy, szacunek", f"{o.ugiecie:.2f} mm"))
        for opis, wartosc in wiersze:
            w = poziom(etykieta(opis, "drugi"), None, etykieta(wartosc.replace(".", ","), "liczba"))
            self.wynik.addLayout(w)
        for poziom_, tresc in o.uwagi:
            self.wynik.addWidget(Komunikat(self.styl, poziom_, po_polsku(tresc)))
