"""Zakładki „Obudowa” i „Uszczelka”: profil, parametry i wynik obliczeń."""

import os

from ..dokument import eksport, srodowisko
from ..rdzen import krawedzie, palety, pietra, podpowiedzi, radiator, radio_dodatki, styk, szafka_korpus, uklad_radia, uklad_rury, wkrety
from ..rdzen import akumulator as aku, projekt as pr
from ..rdzen import uszczelka as obl
from ..rdzen.pismo import CZCIONKI
from ..rdzen.walidacja import do_pokazania
from .kontrolki import Komunikat, Lista, PoleParametru, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, pl, poziom, przewijana
from .okno_poprawek import OknoPoprawek
from .panel_elementu import wiersz
from .panel_radia import SekcjeRadia, UstawieniaRadia
from .panel_rury import UstawieniaRury, sekcje_rury, wybor_ksztaltu
from .panel_wielkosci import UstawieniaWielkosci
from .panel_szafki import SekcjeSzafki, UstawieniaSzafki
from .panel_akumulatora import UstawieniaAkumulatora
from .qt import QtWidgets, Signal
from enclosure_studio.jezyk import T, znak

POKRYWY = {"wkrety": T("Wkręty"), "zatrzaski": T("Zatrzaski"), "wsuwana": T("Wsuwana")}
SRUBY = {"wewnatrz": T("Wewnątrz"), "na_zewnatrz": T("Na zewnątrz")}
WENTYLACJA = {"brak": T("Brak"), "sciany": T("Ścianki"), "pokrywa": T("Pokrywa"), "sciany_i_pokrywa": T("Obie")}
NAROZA = {"okragle": T("Zaokrąglone"), "kolnierz": T("Pełny kołnierz"), "pancerne": T("Słupy śrub")}
MOCOWANIE_SZYBKI = {"klejona": T("Wklejana"), "ramka": T("Przykręcana ramka")}
SZYBKI = {"pet": (T("PET z butelki, 0,3 mm"), 0.3), "1": ("1 mm", 1.0), "2": ("2 mm", 2.0), "3": (T("Pleksi 3 mm"), 3.0)}
USZY = {"brak": T("Brak"), "2": T("Dwa"), "4": T("Cztery")}
ZALEZNE = {"krawedz_dna_wym": ("krawedz_dna", "brak"), "krawedz_pokrywy_wym": ("krawedz_pokrywy", "brak"),
           "stopka_wym": ("stopki_slupkow", False), "pachwina_wym": ("pachwiny_dna", False), "kolnierz_wys": ("kolnierze_zlaczy", False),
           "zebro_wys": ("zebra", False), "zebro_szer": ("zebra", False), "zebro_rozstaw": ("zebra", False),
           "radiator_wys": ("radiator", "brak"), "radiator_gr": ("radiator", "brak"), "radiator_przerwa": ("radiator", "brak"),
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

    def wybor(self, nazwa, opcje, kolumny=0, zmiana=None):
        """`zmiana(projekt, wartość)` zastępuje zwykłe wpisanie parametru, gdy pociąga on za sobą inne."""
        w = Wybor(opcje, self.p[nazwa], kolumny, podpowiedz=podpowiedzi.tekst(nazwa), opis=podpowiedzi.NAZWY.get(nazwa, ""))
        w.wybrano.connect(lambda v, n=nazwa: self.sesja.zmien(lambda p: zmiana(p, v) if zmiana else p["parametry"].update({n: v})))
        self.wybory[nazwa] = w
        return w

    def lista(self, nazwa, opcje):
        w = Lista(opcje, self.p[nazwa], podpowiedzi.tekst(nazwa), podpowiedzi.NAZWY.get(nazwa, ""))
        w.wybrano.connect(lambda v, n=nazwa: self.sesja.zmien(lambda p: p["parametry"].update({n: v})))
        self.wybory[nazwa] = w
        return w

    def pstryczek(self, nazwa, opis):
        w = QtWidgets.QCheckBox(opis)
        dymek(w, podpowiedzi.tekst(nazwa))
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


# Radiostacja ma własne panele, wentylację i nóżki, a jej profil nie ma dna ani zakładki, więc tych ustawień pudełka nie pokazuje.
NIE_DLA_RADIA = ("dno", "pokrywa", "krawedz_dna", "krawedz_dna_wym", "rodzaj_pokrywy", "polozenie_srub", "zakladka", "luz_zakladki", "wentylacja", "stopki_slupkow", "stopka_wym", "pachwiny_dna", "pachwina_wym",
                 "kolnierze_zlaczy", "kolnierz_wys", "oslony_zlaczy", "oslona_wys", "narozniki_tpu", "naroznik_gr", "cokol", "cokol_wys", "ramka_okna", "ramka_okna_wys", "ramka_okna_szer", "uszy", "ucho_otwor", "styk_pokrywy")


class PanelObudowy(StronaParametrow):
    gotowe_akumulatory = Signal()

    def __init__(self, sesja, styl):
        super().__init__(sesja, styl)
        t, self.otwory, self.pudelkowe = self.tresc, {}, []
        self.rura, self.szafka, self.radio = UstawieniaRury(self, True), UstawieniaSzafki(self, True), UstawieniaRadia(self, True)
        t.addWidget(Sekcja(T("Kształt obudowy")).dodaj(wybor_ksztaltu(self), self.rura, self.szafka, self.radio))
        self.wielkosc = UstawieniaWielkosci(self)
        t.addWidget(Sekcja(T("Wielkość obudowy")).dodaj(self.wielkosc))
        self.rurowe, self.szafkowe, self.radiowe = sekcje_rury(self), SekcjeSzafki(self), SekcjeRadia(self)
        for s in self.rurowe + self.szafkowe.sekcje + self.radiowe.sekcje:
            t.addWidget(s)
        self.profil = Wybor({k: v[0] for k, v in pr.PROFILE.items()}, sesja.projekt["profil"], 2, opis=T("Profil obudowy"))
        self.profil.wybrano.connect(self._profil)
        self.uszczelnij = QtWidgets.QCheckBox(T("Uszczelnij"))
        self.wzmocnij = QtWidgets.QCheckBox(T("Wzmocnij"))
        for c in (self.uszczelnij, self.wzmocnij):
            c.clicked.connect(lambda _: self._profil(self.sesja.projekt["profil"]))
        for w, klucz in ((self.profil, "profil"), (self.uszczelnij, "uszczelnij"), (self.wzmocnij, "wzmocnij")):
            dymek(w, podpowiedzi.tekst(klucz))
        self._pudelkowa(Sekcja(T("Profil")).dodaj(self.profil, poziom(self.uszczelnij, self.wzmocnij, None)))
        self.akumulator = UstawieniaAkumulatora(self, self.gotowe_akumulatory.emit)
        self.sekcja_akumulatora = Sekcja(T("Akumulator z tyłu"), False).dodaj(self.akumulator)
        t.addWidget(self.sekcja_akumulatora)
        self._pudelkowa(Sekcja(T("Ścianki i naroża")).dodaj(*(self.pole(n) for n in ("sciana", "dno", "pokrywa", "promien"))))
        self.opis_spodu = etykieta(T("Spód podstawy"), "drugi")
        self._pudelkowa(Sekcja(T("Krawędzie"), False).dodaj(
            self.opis_spodu, self.wybor("krawedz_dna", krawedzie.RODZAJE), self.pole("krawedz_dna_wym"),
            etykieta(T("Góra pokrywy"), "drugi"), self.wybor("krawedz_pokrywy", krawedzie.RODZAJE), self.pole("krawedz_pokrywy_wym"),
            self.pole("krawedz_styku"),
            etykieta(T("Promień naroży pionowych jest niezależny; ustawisz go wyżej."), "trzeci", True)))
        self.tolerancje = Wybor({k: v[0] for k, v in pr.TOLERANCJE.items()}, self._biezaca_tolerancja(), podpowiedz=podpowiedzi.tekst("tolerancje"), opis=T("Dokładność drukarki"))
        self.tolerancje.wybrano.connect(lambda k: self.sesja.zmien(lambda p: p["parametry"].update(pr.TOLERANCJE[k][1])))
        t.addWidget(Sekcja(T("Luzy montażowe")).dodaj(self.tolerancje, *(self.pole(n) for n in ("luz_plytki", "odstep_elementow", "luz_pokrywy", "luz_prowadnicy", "luz_swiatlowodu"))))
        self.opis_wkreta, self.opis_polozenia = etykieta("", "trzeci", True), etykieta(T("Położenie śrub"), "drugi")
        self._pudelkowa(Sekcja(T("Pokrywa")).dodaj(self.wybor("rodzaj_pokrywy", POKRYWY), wiersz(T("Wkręt"), self.lista("wkret_pokrywy", self._wkrety())), self.opis_wkreta,
                                            self.opis_polozenia, self.wybor("polozenie_srub", SRUBY), self.pole("rozstaw_srub"),
                                            self.pole("zakladka"), self.pole("luz_zakladki")))
        self.napis = QtWidgets.QLineEdit(self.p["napis"])
        self.napis.setPlaceholderText(T("Tekst na pokrywie"))
        self.napis.editingFinished.connect(self._napis)
        dymek(self.napis, podpowiedzi.tekst("napis"))
        self.sekcja_napisu = Sekcja(T("Napis")).dodaj(self.napis, self.wybor("napis_czcionka", {k: v[0] for k, v in CZCIONKI.items()}), self.pole("napis_wys"), self.pole("napis_gleb"),
                                          self.pstryczek("napis_auto", T("Ustaw w wolnym miejscu")), etykieta(T("Napis można przeciągać na planszy w widoku z góry. Na rurze dostaje płaskie pole."), "trzeci", True))
        t.addWidget(self.sekcja_napisu)
        self.sekcja_wentylacji = Sekcja(T("Wentylacja"), False).dodaj(self.wybor("wentylacja", WENTYLACJA, 2), self.wybor("szafka_wentylacja", szafka_korpus.WENTYLACJA, 2), self.wybor("radio_wentylacja", radio_dodatki.WENTYLACJA, 2, uklad_radia.wybierz_wentylacje),
                                                                     *(self.pole(n) for n in ("szczelina_szer", "szczelina_dl", "szczelina_odstep")))
        t.addWidget(self.sekcja_wentylacji)
        self._pudelkowa(Sekcja(T("Wzmocnienia"), False).dodaj(self.pstryczek("stopki_slupkow", T("Stopki u nasady słupków")), self.pole("stopka_wym"),
                                                       self.pstryczek("pachwiny_dna", T("Skos w narożu ścianki i dna")), self.pole("pachwina_wym"),
                                                       self.pstryczek("kolnierze_zlaczy", T("Pogrubienie wokół złączy")), self.pole("kolnierz_wys"),
                                                       self.pstryczek("zebra", T("Żebra na ściankach")), self.pstryczek("zebra_pelne", T("Żebra na całą wysokość, omijające złącza")), *(self.pole(n) for n in ("zebro_wys", "zebro_szer", "zebro_rozstaw")),
                                                       self.pstryczek("oslony_zlaczy", T("Osłony złączy")), self.pole("oslona_wys"),
                                                       self.pstryczek("narozniki_tpu", T("Nakładki TPU na naroża")), self.pole("naroznik_gr")))
        self._pudelkowa(Sekcja(T("Styl terenowy"), False).dodaj(etykieta(T("Naroża"), "drugi"), self.wybor("naroza", NAROZA), self.pstryczek("cokol", T("Cokół ze skosem")), self.pole("cokol_wys"),
                                                         self.pstryczek("ramka_okna", T("Ramka ochronna wokół ekranu")), self.pole("ramka_okna_wys"), self.pole("ramka_okna_szer"),
                                                         etykieta(T("Cały zestaw włącza profil „Terenowa”."), "trzeci", True)))
        self.sekcja_radiatora = Sekcja(T("Żebra jak w radiatorze"), False).dodaj(self.wybor("radiator", radiator.MIEJSCA, 2), *(self.pole(n) for n in ("radiator_wys", "radiator_gr", "radiator_przerwa")),
                                                         etykieta(T("To wygląd i sztywność. Tworzywo słabo przewodzi ciepło, więc do chłodzenia włącz wentylację."), "trzeci", True))
        t.addWidget(self.sekcja_radiatora)
        t.addWidget(Sekcja(T("Kolory w widoku 3D"), False).dodaj(self.lista("barwy", palety.nazwy())))
        t.addWidget(Sekcja(T("Dławiki kablowe"), False).dodaj(self.pole("luz_gwintu"), self.pstryczek("podkladki_dlawikow", T("Podkładka TPU pod kołnierz")), self.pole("podkladka_gr"),
                                                           etykieta(T("Dławik dodasz z biblioteki, z grupy „Złącza panelowe”. Rozmiar wybierzesz w zakładce Element."), "trzeci", True)))
        t.addWidget(Sekcja(T("Gniazdo anteny"), False).dodaj(self.pole("luz_anteny"), etykieta(T("Gniazdo G 1/2 dodasz z biblioteki albo zamienisz na nie dławik: zakładka Element, „Przeznaczenie”."), "trzeci", True)))
        self.sekcja_uszu = Sekcja(T("Uszy do przykręcenia"), False)
        t.addWidget(self.sekcja_uszu.dodaj(self.wybor("uszy", USZY), self.wybor("szafka_mocowanie", szafka_korpus.MOCOWANIA, 2), self.pole("ucho_otwor")))
        self.wymiary_narzucone = Sekcja(T("Największe dozwolone wymiary"), False)
        self._pudelkowa(self.wymiary_narzucone.dodaj(*(self.pole(n, suwak=False) for n in ("max_dx", "max_dy", "max_dz"))))
        t.addWidget(self._drukarka())
        t.addStretch(1)
        self.odswiez()

    def _pokaz_zalezne(self):
        """Szafka ma własne rodzaje wentylacji i uchwytów, ale wymiary szczelin i uszu są wspólne ze zwykłym pudełkiem."""
        super()._pokaz_zalezne()
        szufladowa, radiowa, p = self.sesja.szufladowa, self.sesja.radiowa, self.p
        for w, tak in (("wentylacja", not szufladowa), ("szafka_wentylacja", szufladowa), ("radio_wentylacja", radiowa), ("uszy", not szufladowa), ("szafka_mocowanie", szufladowa)):
            self.wybory[w].setVisible(tak)
        zbiory = (self.pola, self.wybory, self.pstryczki)
        for n in NIE_DLA_RADIA:
            for w in (zbior[n] for zbior in zbiory if n in zbior):
                # Pola zależne pokazała już klasa bazowa; resztę trzeba przywrócić po wyjściu z radiostacji.
                w.setVisible(not radiowa and (n not in ZALEZNE or not w.isHidden()) and not (szufladowa and n in ("wentylacja", "uszy")))
        for w in (self.opis_spodu, self.opis_polozenia, self.sekcja_uszu):
            w.setVisible(not radiowa)
        if radiowa:
            for n in ("szczelina_szer", "szczelina_dl", "szczelina_odstep"):
                self.pola[n].setVisible(p["radio_wentylacja"] != "brak")
        if szufladowa:
            szczeliny = p["szafka_wentylacja"] != "brak" or any(pietra.ustawienie(self.sesja.projekt, nr, "pietro_dno") == "azurowe" for nr in range(1, pietra.ile(self.sesja.projekt) + 1))
            for n in ("szczelina_szer", "szczelina_dl", "szczelina_odstep"):
                self.pola[n].setVisible(szczeliny)
            self.pola["ucho_otwor"].setVisible(p["szafka_mocowanie"].startswith("uszy"))

    def _pudelkowa(self, sekcja):
        """Sekcja, która opisuje tylko pudełko i przy rurze znika."""
        self.pudelkowe.append(sekcja)
        self.tresc.addWidget(sekcja)

    def _wkrety(self):
        return wkrety.do_wyboru(self.sesja.projekt["wkrety"], self.p["wkret_pokrywy"])

    def _biezaca_tolerancja(self):
        return next((k for k, (_, v) in pr.TOLERANCJE.items() if all(abs(self.p[n] - w) < 1e-6 for n, w in v.items())), None)

    def _drukarka(self):
        self.profile = dymek(QtWidgets.QComboBox(), podpowiedzi.tekst("profil_drukarki"))
        self.profile.setEditable(True)
        self.profile.lineEdit().setPlaceholderText(T("Nazwa drukarki i materiału"))
        self._wczytaj_profile()
        return Sekcja(T("Drukarka i materiał"), False).dodaj(
            self.wybor("material", MATERIALY), self.pole("kompensacja_otworow"),
            self._otwor_wkreta("wkret_2x10"), self._otwor_wkreta("wkret_3x10"), self._otwor_wkreta("sruba_m3x10"), self.profile,
            poziom(guzik(T("Zapisz profil"), self._zapisz_profil, podpowiedz=podpowiedzi.tekst("zapisz_profil")), guzik(T("Zastosuj profil"), self._zastosuj_profil, podpowiedz=podpowiedzi.tekst("zastosuj_profil"))),
            etykieta(T("Profil pamięta luzy i średnice otworów dobrane na próbnikach."), "trzeci", True),
            guzik(T("Coś wyszło za ciasno albo za luźno…"), self.poprawki, podpowiedz=podpowiedzi.tekst("poprawki_z_wydruku")))

    def poprawki(self):
        OknoPoprawek(self.sesja, self.styl, self, self.profil.currentText().strip()).exec()
        self._wczytaj_profile()

    def _otwor_wkreta(self, ident):
        w = self.sesja.projekt["wkrety"][ident]
        pole = PoleParametru(self.styl, T("Otwór: {0}").format(w['nazwa'].split(',')[0]), "mm", 0.8, 3.4, w["otwor"], podpowiedzi.tekst("otwor_wkreta"), suwak=False)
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
        rurowa, szufladowa = self.sesja.rurowa, self.sesja.szufladowa
        for s in self.pudelkowe:
            s.setVisible(not rurowa and not szufladowa)
        self.wymiary_narzucone.setVisible(not rurowa and not self.sesja.pietrowa)
        for s in self.rurowe:
            s.setVisible(rurowa)
        for s in (self.sekcja_wentylacji, self.sekcja_radiatora):
            s.setVisible(not rurowa)
        self.sekcja_napisu.setVisible(not szufladowa)
        self.sekcja_akumulatora.setVisible(aku.dostepny(self.sesja.projekt))
        self.akumulator.odswiez()
        self.wielkosc.odswiez()
        self.rura.odswiez()
        self.szafka.odswiez()
        self.szafkowe.odswiez()
        self.radio.odswiez()
        self.radiowe.odswiez()
        self.profil.ustaw(self.sesja.projekt["profil"])
        self.tolerancje.ustaw(self._biezaca_tolerancja())
        w = self.sesja.projekt["wkrety"].get(self.p["wkret_pokrywy"])
        self.opis_wkreta.setText(T("{0}, otwór Ø{1} mm").format(wkrety.RODZAJE.get(w['rodzaj'], ''), pl(w['otwor'])) if w else "")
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
        self.wlacz = dymek(QtWidgets.QCheckBox(T("Uszczelka między korpusem a pokrywą")), podpowiedzi.tekst("uszczelnienie"))
        self.wlacz.clicked.connect(self._przelacz)
        self.wynik = pion(odstep=6)
        t.addWidget(self.wlacz)
        self.pudelkowe = []
        t.addWidget(Sekcja(T("Wynik")).dodaj(self.wynik))
        self._pudelkowa(Sekcja(T("Przekrój")).dodaj(self.wybor("uszczelka_przekroj", obl.PRZEKROJE, 2), *(self.pole(n) for n in ("uszczelka_szer", "uszczelka_wys", "uszczelka_scisk"))))
        t.addWidget(self._druk_tpu())
        self.sekcja_styku = Sekcja(T("Styk z pokrywą")).dodaj(self.wybor("styk_pokrywy", styk.STYKI, 1))
        self._pudelkowa(self.sekcja_styku)
        self._pudelkowa(Sekcja(T("Materiał")).dodaj(self.wybor("uszczelka_material", {k: v[0] for k, v in obl.MATERIALY.items()}),
                                             self.pole("uszczelka_gestosc")))
        self._pudelkowa(Sekcja(T("Rowek"), False).dodaj(self.pole("uszczelka_wypelnienie_rowka"), self.pole("rowek_brzeg")))
        self._pudelkowa(self._szybka())
        t.addWidget(Sekcja(T("Złącza")).dodaj(self.pstryczek("uszczelki_zlaczy", T("Uszczelki gniazd SMA od środka")), self.pstryczek("uszczelki_otworow", T("Uszczelki pozostałych otworów")), self.pstryczek("uszczelki_pokrywy", T("Także w pokrywie, z klapkami TPU na przyciskach")),
                                           guzik(T("Uszczelka złącza na wymiar…"), otworz_pierscienie, podpowiedz=podpowiedzi.tekst("uszczelka_na_wymiar")),
                                           etykieta(T("Kształt i grubość pojedynczej uszczelki zmienisz po kliknięciu złącza na planszy."), "trzeci", True)))
        t.addWidget(guzik(T("Uszczelka niezależna od obudowy…"), otworz_generator, podpowiedz=podpowiedzi.tekst("uszczelka_niezalezna")))
        t.addWidget(Komunikat(styl, "informacja", T("Szczelności nie da się obliczyć. Przed włożeniem elektroniki zrób próbę wodną pustej obudowy.")))
        t.addStretch(1)
        self.odswiez()

    def _pudelkowa(self, sekcja):
        self.pudelkowe.append(sekcja)
        self.tresc.addWidget(sekcja)

    def _szybka(self):
        self.szybki = Wybor({k: v[0] for k, v in SZYBKI.items()}, None, 2, podpowiedz=podpowiedzi.tekst("gotowa_szybka"), opis=T("Gotowe grubości szybki"))
        self.szybki.wybrano.connect(lambda k: self.sesja.zmien(lambda p: p["parametry"].update(szybka_gr=SZYBKI[k][1])))
        mocowanie = Wybor(MOCOWANIE_SZYBKI, self.p["mocowanie_szybki"], podpowiedz=podpowiedzi.tekst("mocowanie_szybki"), opis=T("Mocowanie szybki"))
        mocowanie.wybrano.connect(lambda v: self.sesja.zmien(lambda p: pr.przykrec_szybke(p, v == "ramka")))
        self.wybory["mocowanie_szybki"] = mocowanie
        wkret = self.lista("wkret_ramki", wkrety.do_wyboru(self.sesja.projekt["wkrety"], self.p["wkret_ramki"]))
        self.tylko_ramka = QtWidgets.QWidget()
        self.tylko_ramka.setLayout(pion(poziom(etykieta(T("Wkręt ramki")), wkret),
                                        etykieta(T("Po zmianie grubości szybki drukujesz od nowa tylko ramkę. Pokrywa i uszczelka zostają."), "trzeci", True), odstep=4))
        self.opis_uszczelki_szybki = etykieta("", "drugi", True)
        return Sekcja(T("Szybka wyświetlacza")).dodaj(self.pstryczek("szybka", T("Szybka z własną uszczelką")), mocowanie, self.szybki, self.pole("szybka_gr", suwak=False), self.tylko_ramka,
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
        plan = self.sesja.calosc.szafka.panele["przod"].plan if self.sesja.radiowa and self.sesja.calosc else self.sesja.plan
        oprawy = list(plan.oprawy.values()) if plan else []
        if not oprawy:
            return T("Wymiary uszczelki pojawią się po dodaniu wyświetlacza.")
        q, r = oprawy[0].uszczelka, oprawy[0].rowek
        return T("Uszczelka {0} × {1} mm wystaje z rowka {2} mm. Ścisk {3:.0f}%.").format(pl(q.szer, 2), pl(q.wys, 2), pl(q.wys - r.glebokosc, 2), q.scisk)

    def _druk_tpu(self):
        self.zapisz_tpu = guzik(T("Zapisz same części z TPU (3MF)…"), self._zapisz_tpu, "glowny", podpowiedzi.tekst("zapisz_tpu"))
        self.wynik_tpu = pion(odstep=4)
        return Sekcja(T("Druk uszczelki")).dodaj(self.pole("uszczelka_dodatek"), self.zapisz_tpu, self.wynik_tpu)

    def _zapisz_tpu(self):
        katalog = QtWidgets.QFileDialog.getExistingDirectory(self, T("Gdzie zapisać uszczelki"), srodowisko.katalog_eksportu())
        if katalog:
            srodowisko.zapamietaj_katalog_eksportu(katalog)
            self.zapisz_tpu_w(katalog)

    def zapisz_tpu_w(self, katalog):
        oproznij(self.wynik_tpu)
        try:
            pliki, kontrola = eksport.eksportuj_tpu(self.sesja.projekt, katalog)
        except (OSError, RuntimeError, ValueError) as blad:
            self.wynik_tpu.addWidget(Komunikat(self.styl, "blad", T("Nie zapisano: {0}").format(blad)))
            return []
        wiszace = [nazwa for nazwa, pole in kontrola if pole > 0.5]
        if wiszace:
            self.wynik_tpu.addWidget(Komunikat(self.styl, "ostrzezenie", T("Te części potrzebują podpór: {0}").format(', '.join(wiszace))))
        nazwy = "\n".join(os.path.basename(f) for f in pliki)
        self.wynik_tpu.addWidget(Komunikat(self.styl, "gotowe", T("Zapisano w {0}:\n{1}\nCzęści leżą płasko i nie potrzebują podpór.").format(katalog, nazwy) if not wiszace else T("Zapisano w {0}:\n{1}").format(katalog, nazwy)))
        return pliki

    def _przelacz(self, tak):
        if self.sesja.rurowa:
            self.sesja.zmien(lambda p: uklad_rury.uszczelnij(p, bool(tak)))
            return
        self.sesja.zmien(lambda p: pr.zastosuj_profil(p, p["profil"] if p["profil"] not in ("uszczelniana", "terenowa") or tak else "standardowa", bool(tak), p["parametry"]["zebra"]))

    def odswiez(self):
        super().odswiez()
        self.wlacz.setChecked(self.p["uszczelnienie"])
        self.wlacz.setText(T("Uszczelki dekielków i złączy") if self.sesja.rurowa else T("Uszczelki obu paneli i złączy") if self.sesja.radiowa else T("Uszczelka między korpusem a pokrywą"))
        for s in self.pudelkowe:
            s.setVisible(not self.sesja.rurowa and not self.sesja.szufladowa)
        self.sekcja_styku.setVisible(not self.sesja.rurowa and not self.sesja.pietrowa)
        self.wlacz.setVisible(not self.sesja.szufladowa)
        self.zapisz_tpu.setEnabled(self.p["uszczelnienie"])
        oproznij(self.wynik)
        if self.sesja.szufladowa:
            self.wynik.addWidget(etykieta(T("Obudowy z szufladami nie da się uszczelnić. Do pracy na deszczu wybierz pudełko albo rurę."), "drugi", True))
            return
        if self.sesja.rurowa:
            self._wynik_rury()
            return
        # W radiostacji oba panele mają ten sam obwód, a na planszy może być otwarta szuflada, która uszczelki nie ma.
        plan = self.sesja.calosc.szafka.panele["tyl"].plan if self.sesja.radiowa and self.sesja.calosc else self.sesja.plan
        o = plan.ocena_uszczelki if plan else None
        if not o:
            self.wynik.addWidget(etykieta(T("Włącz uszczelkę, żeby zobaczyć rowek, siłę docisku i ugięcie pokrywy."), "drugi", True))
            return
        wiersze = ((T("Uszczelka"), f"{o.przekroj.szer:.2f} × {o.przekroj.wys:.2f} mm"), (T("Ścisk"), f"{o.przekroj.scisk:.0f}%"), (T("Rowek"), f"{o.rowek.szerokosc:.2f} × {o.rowek.glebokosc:.2f} mm"), (T("Wysokość po ścisku"), f"{o.rowek.wysokosc_po:.2f} mm"),
                   (T("Wypełnienie rowka"), f"{o.rowek.wypelnienie:.0f}%"), (T("Obwód"), f"{o.obwod:.0f} mm"),
                   (T("Docisk, szacunek"), f"{o.sila:.0f} N"), (T("Na jeden wkręt"), f"{o.sila_na_srube:.0f} N"), (T("Ugięcie pokrywy, szacunek"), f"{o.ugiecie:.2f} mm"))
        for opis, wartosc in wiersze:
            w = poziom(etykieta(opis, "drugi"), None, etykieta(wartosc.replace(".", znak()), "liczba"))
            self.wynik.addLayout(w)
        for poziom_, tresc in o.uwagi:
            self.wynik.addWidget(Komunikat(self.styl, poziom_, do_pokazania(tresc)))

    def _wynik_rury(self):
        rura = self.sesja.plan.rura if self.sesja.plan else None
        if not rura or not self.p["uszczelnienie"]:
            self.wynik.addWidget(etykieta(T("Włącz uszczelki, a każdy dekielek dostanie płaski pierścień TPU, którego ścisk ustala stożkowy opór na rurze."), "drugi", True))
            return
        for d in rura.dekielki.values():
            wew, zew = d.r_uszczelki
            opis = T("Ø{0} / {1} × {2} mm, po dokręceniu {3} mm").format(pl(2 * wew), pl(2 * zew), pl(d.uszczelka), pl(d.tk))
            self.wynik.addLayout(poziom(etykieta(T("Dekielek {0}").format(T(d.nazwa)), "drugi"), None, etykieta(opis, "liczba")))
        self.wynik.addWidget(etykieta(T("Grubość i ścisk zmienisz w zakładce Obudowa, w sekcji „Uszczelka dekielków”."), "trzeci", True))
