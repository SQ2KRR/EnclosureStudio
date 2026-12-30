"""Kreator podzespołu: zdjęcie płytki, kilka wymiarów i wskazane palcem złącza zamiast pisania pliku JSON.

Nie potrzebuje otwartej obudowy. Przez cały czas pokazuje, czego jeszcze
brakuje i jak to zmierzyć. Liczby wpisane ręcznie mają źródło „pomiar”,
a wskazane na zdjęciu „zdjecie”, więc program wie, którym może ufać.
"""

import copy
import json
import os

from ..dokument import skrzynka, srodowisko
from ..rdzen import karta, paczki
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Komunikat, Liczba, Lista, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, poziom, przewijana
from .panel_diod import wiersz
from .plansza_karty import PlanszaKarty, proporcja
from .qt import QtCore, QtGui, QtWidgets
from enclosure_studio.jezyk import T

ZRODLA = {"pomiar": T("zmierzone"), "karta": T("z karty katalogowej"), "zdjecie": T("ze zdjęcia"), "zalozenie": T("szacowane")}
NARZEDZIA = {"zaznacz": T("Zaznacz"), "otwory": T("Otwór"), "zlacza": T("Złącze"), "elementy": T("Element"), "przyciski": T("Przycisk"), "diody": T("Dioda"), "wyprowadzenia": T("Przewód"), "ekran": T("Ekran"), "antena": T("Antena")}
JAK_WSKAZAC = {
    "zaznacz": T("Kliknij coś na płytce, żeby to poprawić albo przesunąć."), "otwory": T("Kliknij środek otworu montażowego."), "zlacza": T("Kliknij gniazdo przy krawędzi płytki."),
    "elementy": T("Przeciągnij prostokąt wokół wysokiego elementu."), "przyciski": T("Kliknij mikroprzycisk, który ma być dostępny z zewnątrz."), "diody": T("Kliknij diodę, którą chcesz widzieć."),
    "wyprowadzenia": T("Kliknij pin, z którego wychodzi przewód."), "ekran": T("Przeciągnij prostokąt po świecącej części ekranu."), "antena": T("Przeciągnij prostokąt wokół anteny WiFi."),
}
POLA = {"x": T("Od lewej krawędzi"), "y": T("Od dolnej krawędzi"), "srednica": T("Średnica"), "dlugosc": T("Długość"), "szerokosc": T("Szerokość"), "wysokosc": T("Wysokość"), "srodek": T("Oś od początku krawędzi"), "wystaje": T("Wystaje poza płytkę"),
        "os_od_spodu": T("Oś od spodu płytki"), "grubosc": T("Szkło nad płytką"), "wtyczka_szerokosc": T("Szerokość wtyczki"), "wtyczka_wysokosc": T("Wysokość wtyczki"), "wtyczka_dlugosc": T("Długość wtyczki"),
        "szklo_x": T("Szkło od lewej"), "szklo_y": T("Szkło od dołu"), "szklo_szerokosc": T("Szerokość szkła"), "szklo_wysokosc": T("Wysokość szkła")}
NAZWY_OPCJI = {"gora": T("Od góry"), "dol": T("Od spodu"), "lewa": T("Lewa"), "prawa": T("Prawa"), "dolna": T("Dolna"), "gorna": T("Górna"), **karta.ZLACZA}
NOWE = {"otwory": {"srednica": (3.0, "zalozenie")}, "zlacza": {"rodzaj": "usb_c", "strona": "gora", "wystaje": (None, "")}, "elementy": {"nazwa": "element", "wysokosc": (None, "")},
        "przyciski": {"nazwa": "BOOT", "wysokosc": (2.0, "zalozenie")}, "diody": {"nazwa": "PWR", "wysokosc": (0.8, "zalozenie")}, "wyprowadzenia": {"nazwa": "GND", "strona": "dol"}, "ekran": {"grubosc": (None, "")}, "antena": {}}
JAKOSC_ZDJECIA = 88
FILTR_ZDJEC, FILTR_KARTY = T("Zdjęcia (*.jpg *.jpeg *.png)"), T("Karta podzespołu (*.json)")


def _zapis(liczba, zrodlo):
    return None if liczba is None else {"wartosc": round(float(liczba), 2), "zrodlo": zrodlo}


class PoleWymiaru(QtWidgets.QWidget):
    """Liczba i jej źródło. Wpisana ręcznie staje się pomiarem; „podaj” znaczy, że jeszcze jej nie ma."""

    def __init__(self, zakres, pole, zmieniono, pusta=T("podaj")):
        super().__init__()
        self.pusta = zakres[0] - 1.0
        self.liczba = dymek(Liczba(self.pusta, zakres[1], self.pusta), podp("karta_wymiar"))
        self.liczba.setSpecialValueText(pusta)
        self.zrodlo = Lista(ZRODLA, "pomiar", podpowiedz=podp("karta_zrodlo"))
        self.zrodlo.setMinimumContentsLength(4)
        self.setLayout(poziom(self.liczba, self.zrodlo, odstep=4))
        self.ustaw(pole)
        self.liczba.valueChanged.connect(lambda _: (self.zrodlo.ustaw("pomiar"), self.zrodlo.setEnabled(self.wartosc() is not None), zmieniono(self.zapis())))
        self.zrodlo.wybrano.connect(lambda _: zmieniono(self.zapis()))

    def ustaw(self, pole):
        v = karta.wartosc(pole)
        self.liczba.ustaw_cicho(self.pusta if v is None else v)
        self.zrodlo.ustaw(karta.zrodlo(pole) if v is not None else "pomiar")
        self.zrodlo.setEnabled(v is not None)

    def wartosc(self):
        return None if self.liczba.value() <= self.pusta + 1e-9 else self.liczba.value()

    def zapis(self):
        return _zapis(self.wartosc(), self.zrodlo.currentData())


class OknoKarty(QtWidgets.QDialog):
    def __init__(self, biblioteka, styl, rodzic, wczytana=None):
        super().__init__(rodzic)
        self.biblioteka, self.styl, self.k, self.zapisany, self.pliki_zdjec = biblioteka, styl, wczytana or karta.nowa(), None, {}
        self.setWindowTitle(T("Nowy podzespół ze zdjęcia"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(1080, 680)
        self.plansza = PlanszaKarty(styl)
        self.plansza.dodano.connect(self._dodaj)
        self.plansza.wybrano.connect(lambda *_: self._odswiez_wybrany())
        self.plansza.przesunieto.connect(self._przesun)
        self.plansza.przesunieto_naroze.connect(self._proporcja_ze_zdjecia)
        self.setLayout(poziom(self._lewa(), self._prawa(), odstep=10, margines=12))
        self.layout().setStretch(0, 1)
        skrot = QtGui.QShortcut(QtGui.QKeySequence(QtCore.Qt.Key_Delete), self.plansza)
        skrot.setContext(QtCore.Qt.WidgetShortcut)
        skrot.activated.connect(self._usun)
        self._odswiez()

    # ---- budowa okna

    def _lewa(self):
        self.strony = Wybor({"gora": T("Widok z góry"), "dol": T("Widok od spodu")}, "gora", podpowiedz=podp("karta_strona"), opis=T("Strona płytki"))
        self.strony.wybrano.connect(self._zmien_strone)
        self.zdjecie = guzik(T("Wczytaj zdjęcie…"), self._wczytaj_zdjecie, podpowiedz=podp("karta_zdjecie"))
        self.prostuj = guzik(T("Prostuj zdjęcie"), self._prostuj, "glowny", podp("karta_prostuj"))
        self.naroza = guzik(T("Popraw naroża"), self._popraw_naroza, podpowiedz=podp("karta_naroza"))
        self.narzedzia = Wybor(NARZEDZIA, "zaznacz", 9, ciasny=True, podpowiedz=podp("karta_narzedzia"), opis=T("Co wskazujesz na płytce"))
        self.narzedzia.wybrano.connect(self._zmien_narzedzie)
        self.wskazowka = etykieta("", "drugi", True)
        uklad = pion(poziom(self.strony, None, self.zdjecie, self.naroza, self.prostuj), self.narzedzia, self.wskazowka, self.plansza, odstep=6)
        uklad.setStretch(3, 1)
        return uklad

    def _prawa(self):
        k = self.k
        self.nazwa = dymek(QtWidgets.QLineEdit(k["nazwa"]), podp("karta_nazwa"))
        self.nazwa.setPlaceholderText(T("np. ESP32-C3 SuperMini"))
        self.nazwa.textChanged.connect(lambda t: self._ustaw(k, "nazwa", t, plansza=False))
        self.kategoria = Lista({q: T(q) for q in karta.KATEGORIE}, k["kategoria"])
        self.kategoria.wybrano.connect(lambda v: self._ustaw(k, "kategoria", v, plansza=False))
        plytka = Sekcja(T("1  Płytka")).dodaj(wiersz(T("Nazwa"), self.nazwa, "karta_nazwa"), wiersz(T("Grupa"), self.kategoria, "karta_kategoria"))
        self.pola = {}
        for obiekt, n, opis, zakres in ((k["plytka"], "dlugosc", T("Długość"), (5, 400)), (k["plytka"], "szerokosc", T("Szerokość"), (5, 400)), (k["plytka"], "grubosc", T("Grubość laminatu"), (0.4, 6)),
                                        (k, "gora", T("Najwyżej nad płytką"), (0, 100)), (k, "dol", T("Najniżej pod płytką"), (0, 100))):
            pole = PoleWymiaru(zakres, obiekt.get(n), lambda v, q=obiekt, m=n: self._ustaw(q, m, v))
            self.pola[n] = pole
            plytka.dodaj(wiersz(opis, pole, f"karta_{n}"))
        self.wybrany = Sekcja(T("2  Wskazany element"))
        self.srodek_wybranego = pion(odstep=5)
        self.wybrany.dodaj(self.srodek_wybranego)
        self.lista_brakow = pion(odstep=4)
        self.stan = Sekcja(T("3  Czego brakuje")).dodaj(self.lista_brakow)
        tresc = przewijana(pion(plytka, self.wybrany, self.stan, None, odstep=8))
        self.zapisz = guzik(T("Dodaj do mojej biblioteki"), self._zapisz, "glowny", podp("karta_zapisz"))
        self.paczka = guzik(T("Zapisz jako paczkę…"), self._zapisz_paczke, podpowiedz=podp("karta_paczka"))
        stopka = pion(poziom(guzik(T("Wczytaj kartę…"), self._wczytaj_karte, podpowiedz=podp("karta_wczytaj")), guzik(T("Zapisz kartę…"), self._zapisz_karte, podpowiedz=podp("karta_zapisz_plik"))), self.paczka,
                      poziom(guzik(T("Zamknij"), self.reject, podpowiedz=podp("zamknij_okno")), self.zapisz))
        prawa = QtWidgets.QWidget()
        prawa.setFixedWidth(400)
        prawa.setLayout(pion(tresc, stopka, odstep=8))
        return prawa

    # ---- stan

    def _ustaw(self, obiekt, pole, v, plansza=True):
        obiekt[pole] = v
        self._odswiez_stan()
        if plansza:
            self.plansza.update()

    def _odswiez(self):
        self.plansza.k = self.k
        for n, pole in self.pola.items():
            pole.ustaw(self.k["plytka"].get(n) if n in ("dlugosc", "szerokosc", "grubosc") else self.k.get(n))
        self.nazwa.setText(self.k["nazwa"])
        self.kategoria.ustaw(self.k["kategoria"])
        self._odswiez_wybrany()
        self._odswiez_stan()
        self._odswiez_zdjecie()

    def _odswiez_zdjecie(self):
        naroza = self.plansza.zaznaczanie_narozy
        self.prostuj.setVisible(naroza)
        self.narzedzia.setEnabled(not naroza)
        self.naroza.setVisible(self.plansza.strona in self.plansza.proste and self.plansza.strona in self.plansza.zdjecia)
        self.wskazowka.setText(T("Przeciągnij cztery znaczniki na rogi płytki, wpisz jej długość i naciśnij „Prostuj zdjęcie”.") if naroza else JAK_WSKAZAC[self.plansza.tryb])
        self.plansza.update()

    def _odswiez_stan(self):
        oproznij(self.lista_brakow)
        bledy, braki = karta.sprawdz(self.k), karta.braki(self.k)
        for b in bledy:
            self.lista_brakow.addWidget(Komunikat(self.styl, "blad", T("Wpisz nazwę podzespołu.") if "„nazwa”" in b else b[:1].upper() + b[1:] + "."))
        for _, jak in braki:
            self.lista_brakow.addWidget(Komunikat(self.styl, "ostrzezenie", jak[:1].upper() + jak[1:] + "."))
        if not bledy and not braki:
            self.lista_brakow.addWidget(Komunikat(self.styl, "gotowe", T("Komplet. Podzespół można dodać do biblioteki.")))
        if not self.k["otwory"] and not bledy:
            self.lista_brakow.addWidget(Komunikat(self.styl, "informacja", T("Bez otworów montażowych płytkę przytrzymają szyny. Przy dłuższych bokach, na 3 mm od krawędzi, od spodu nie może być pinów. Jeśli są, wskaż je w widoku od spodu narzędziem Element.")))
        for g in (self.zapisz, self.paczka):
            g.setEnabled(not bledy)

    def _obiekt(self):
        """Opis elementu zaznaczonego na planszy albo None."""
        if not self.plansza.zaznaczone:
            return None
        lista, i = self.plansza.zaznaczone
        if lista in ("ekran", "antena"):
            return self.k.get(lista)
        return self.k[lista][i] if i < len(self.k[lista]) else None

    def _odswiez_wybrany(self):
        oproznij(self.srodek_wybranego)
        q = self._obiekt()
        if q is None:
            ile = sum(len(self.k[n]) for n in ("otwory", "zlacza", "elementy", "przyciski", "diody", "wyprowadzenia"))
            self.srodek_wybranego.addWidget(etykieta(T("Wskazano: {0}. Wybierz narzędzie nad zdjęciem i kliknij na płytce. Położenia program odczyta ze zdjęcia, a dokładne liczby możesz wpisać tutaj.").format(ile), "drugi", True))
            return
        lista = self.plansza.zaznaczone[0]
        opisy = {"ekran": karta._EKRAN, "antena": karta._ANTENA}.get(lista) or karta._POLA[lista]
        for pole, opis in opisy.items():
            if self._zbedne(lista, q, pole):
                continue
            if opis == karta.TEKST:
                w = QtWidgets.QLineEdit(q.get(pole, ""))
                w.textChanged.connect(lambda t, n=pole: self._ustaw_nazwe(q, n, t))
                nazwa = T("Nazwa")
            elif opis[0] != karta.LICZBA:
                w = Lista({o: NAZWY_OPCJI[o] for o in opis}, q.get(pole, opis[0]))
                w.wybrano.connect(lambda v, n=pole: (self._ustaw(q, n, v), self._odswiez_wybrany()))
                nazwa = {"rodzaj": T("Rodzaj"), "krawedz": T("Krawędź"), "strona": T("Strona")}[pole]
            else:
                w, nazwa = PoleWymiaru(opis[1:], q.get(pole), lambda v, n=pole: self._ustaw_wymiar(q, n, v), T("podaj") if self._wymagane(pole) else T("typowo")), POLA[pole]
            self.srodek_wybranego.addLayout(wiersz(nazwa, w, "karta_pole"))
        self.srodek_wybranego.addWidget(guzik(T("Usuń"), self._usun, podpowiedz=podp("karta_usun")))

    @staticmethod
    def _zbedne(lista, q, pole):
        """Pola, które przy tym rodzaju złącza nic nie znaczą albo mają gotowe wymiary z normy."""
        if lista != "zlacza":
            return False
        rodzaj = q["rodzaj"]
        return {"srednica": rodzaj != "okragle", "szerokosc": rodzaj != "prostokatne", "wysokosc": rodzaj != "prostokatne", "strona": rodzaj == "sma"}.get(pole, pole.startswith("wtyczka") and rodzaj == "sma")

    def _ustaw_nazwe(self, q, pole, tekst):
        """Pusta nazwa złącza znaczy „tak jak rodzaj”, więc pola po prostu nie ma."""
        if tekst.strip():
            q[pole] = tekst
        else:
            q.pop(pole, None)
        self._odswiez_stan()
        self.plansza.update()

    def _wymagane(self, pole):
        return pole in karta.WYMAGANE.get(self.plansza.zaznaczone[0], ("x", "y", "szerokosc", "wysokosc", "grubosc", "dlugosc")) or self.plansza.zaznaczone[0] == "zlacza" and pole in ("srednica", "szerokosc", "wysokosc")

    def _ustaw_wymiar(self, q, pole, v):
        """Nieobowiązkowy wymiar bez wartości znika z karty; obowiązkowy zostaje na liście braków."""
        if v is None and not self._wymagane(pole):
            q.pop(pole, None)
        else:
            q[pole] = v
        self._odswiez_stan()
        self.plansza.update()

    # ---- wskazywanie

    def _zmien_narzedzie(self, tryb):
        self.plansza.tryb = tryb
        self.plansza.setCursor(QtCore.Qt.ArrowCursor if tryb == "zaznacz" else QtCore.Qt.CrossCursor)
        self._odswiez_zdjecie()

    def _dodaj(self, lista, dane):
        """Położenie wskazane na zdjęciu ma źródło „zdjecie”, a bez zdjęcia jest tylko szacunkiem."""
        zrodlo = "zdjecie" if self.plansza.strona in self.plansza.proste else "zalozenie"
        q = {n: _zapis(*v) if isinstance(v, tuple) else v for n, v in NOWE[lista].items()}
        q.update({n: _zapis(v, zrodlo) if isinstance(v, float) else v for n, v in dane.items()})
        if lista == "elementy":
            q["strona"] = self.plansza.strona
        if lista in ("ekran", "antena"):
            self.k[lista], i = q, 0
        else:
            if "nazwa" in q:
                q["nazwa"] = self._wolna_nazwa(lista, q["nazwa"])
            self.k[lista].append(q)
            i = len(self.k[lista]) - 1
        self.plansza.zaznaczone = lista, i
        self._odswiez_wybrany()
        self._odswiez_stan()
        self.plansza.update()

    def _wolna_nazwa(self, lista, nazwa):
        zajete = {q.get("nazwa") for q in self.k[lista]}
        propozycje = {"przyciski": ["BOOT", "EN", "RST"], "diody": ["PWR", "D2"], "wyprowadzenia": ["GND", "VCC", "TX", "RX"]}.get(lista, []) + [f"{nazwa} {i}" for i in range(2, 99)]
        return nazwa if nazwa not in zajete else next(n for n in propozycje if n not in zajete)

    def _przesun(self, lista, i, dx, dy):
        q = self._obiekt()
        if q is None:
            return
        if lista == "zlacza":
            os_ = karta.KRAWEDZIE[q["krawedz"]][0]
            pola = (("srodek", dy if os_ == 0 else dx),)
        else:
            pola = (("x", dx), ("y", dy))
        for pole, o in pola:
            q[pole] = _zapis((karta.wartosc(q.get(pole)) or 0.0) + o, "zdjecie" if self.plansza.strona in self.plansza.proste else "zalozenie")
        self._odswiez_wybrany()
        self._odswiez_stan()

    def _usun(self):
        if self.plansza.zaznaczone is None:
            return
        lista, i = self.plansza.zaznaczone
        if lista in ("ekran", "antena"):
            self.k.pop(lista, None)
        elif i < len(self.k[lista]):
            del self.k[lista][i]
        self.plansza.zaznaczone = None
        self._odswiez_wybrany()
        self._odswiez_stan()
        self.plansza.update()

    # ---- zdjęcia

    def _zmien_strone(self, strona):
        self.plansza.strona, self.plansza.zaznaczone = strona, None
        self._odswiez_wybrany()
        self._odswiez_zdjecie()

    def _wczytaj_zdjecie(self):
        plik, _ = QtWidgets.QFileDialog.getOpenFileName(self, T("Zdjęcie płytki"), srodowisko.katalog_projektow(), FILTR_ZDJEC)
        if plik:
            self.wczytaj_zdjecie_z(plik)

    def wczytaj_zdjecie_z(self, plik):
        czytnik = QtGui.QImageReader(plik)
        czytnik.setAutoTransform(True)      # telefon zapisuje obrót tylko w opisie zdjęcia
        obraz = czytnik.read()
        if obraz.isNull():
            QtWidgets.QMessageBox.warning(self, T("Nie wczytano zdjęcia"), f"{os.path.basename(plik)}: {czytnik.errorString()}")
            return
        self.plansza.ustaw_zdjecie(self.plansza.strona, obraz)
        self._proporcja_ze_zdjecia()
        self._odswiez_zdjecie()

    def _proporcja_ze_zdjecia(self):
        """Jeden zmierzony bok daje skalę; drugi wynika z proporcji na zdjęciu, dopóki go nie zmierzono."""
        naroza, plytka = self.plansza.naroza.get(self.plansza.strona), self.k["plytka"]
        if not naroza:
            return
        stosunek, dl, szer = proporcja(naroza), plytka.get("dlugosc"), plytka.get("szerokosc")
        pewne = lambda p: karta.wartosc(p) is not None and karta.zrodlo(p) != "zdjecie"
        if pewne(dl) and not pewne(szer):
            plytka["szerokosc"] = _zapis(karta.wartosc(dl) * stosunek, "zdjecie")
        elif pewne(szer) and not pewne(dl):
            plytka["dlugosc"] = _zapis(karta.wartosc(szer) / stosunek, "zdjecie")
        for n in ("dlugosc", "szerokosc"):
            self.pola[n].ustaw(plytka.get(n))
        self._odswiez_stan()

    def _prostuj(self):
        self._proporcja_ze_zdjecia()
        if karta.wartosc(self.k["plytka"].get("dlugosc")) is None or karta.wartosc(self.k["plytka"].get("szerokosc")) is None:
            self.wskazowka.setText(T("Wpisz długość albo szerokość płytki zmierzoną suwmiarką. Z jednej liczby program policzy skalę całego zdjęcia."))
            self.pola["dlugosc"].liczba.setFocus()
            return
        self.plansza.wyprostuj()
        self._odswiez_zdjecie()

    def _popraw_naroza(self):
        self.plansza.popraw_naroza()
        self._odswiez_zdjecie()

    def _zdjecia_do_zapisu(self):
        """{nazwa pliku: bajty JPG}; przy okazji wpisuje nazwy do karty."""
        rdzen, wynik = karta.identyfikator(self.k["nazwa"] or "podzespol", ""), {}
        self.k["zdjecia"] = {s: n for s, n in (self.k.get("zdjecia") or {}).items() if n in self.pliki_zdjec}
        wynik.update({n: self.pliki_zdjec[n] for n in self.k["zdjecia"].values()})
        for strona, obraz in self.plansza.proste.items():
            if strona not in self.plansza.zdjecia:
                continue      # to zdjęcie przyszło już wyprostowane, razem z paczką
            bajty = QtCore.QByteArray()
            bufor = QtCore.QBuffer(bajty)
            bufor.open(QtCore.QIODevice.WriteOnly)
            obraz.save(bufor, "JPG", JAKOSC_ZDJECIA)
            nazwa = f"{rdzen}_{strona}.jpg"
            self.k["zdjecia"][strona], wynik[nazwa] = nazwa, bytes(bajty)
        return wynik

    # ---- zapis

    def pozycja(self):
        """(pozycja paczki, zdjęcia) z obecnego stanu okna, sprawdzone tą samą drogą co cudze pliki."""
        zdjecia = self._zdjecia_do_zapisu()
        paczka = paczki.z_bajtow("karta.json", json.dumps(self.k, ensure_ascii=False).encode("utf-8"), self.biblioteka.wkrety)
        q = paczka.pozycje[0]
        if q.definicja:
            q.definicja["nakladki"] = karta._nakladki(self.k)
        return q, zdjecia

    def _zapisz(self):
        q, zdjecia = self.pozycja()
        if q.bledy:
            self._pokaz_bledy(q.bledy)
            return
        # Liczby wpisał tu sam użytkownik, więc pomiary zostają pomiarami.
        self.zapisany = skrzynka.dodaj(self.biblioteka, q, zdjecia, pomiary_potwierdzone=True)
        self.accept()

    def _pokaz_bledy(self, bledy):
        for b in bledy:
            self.lista_brakow.insertWidget(0, Komunikat(self.styl, "blad", b[:1].upper() + b[1:] + "."))

    def _zapisz_paczke(self):
        start = os.path.join(srodowisko.katalog_projektow(), karta.identyfikator(self.k["nazwa"] or "podzespol", "") + ".zip")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, T("Zapisz paczkę"), start, T("Paczka podzespołów (*.zip)"))
        if plik:
            self.zapisz_paczke_w(plik if plik.endswith(".zip") else plik + ".zip")

    def zapisz_paczke_w(self, plik):
        q, zdjecia = self.pozycja()
        if q.bledy:
            self._pokaz_bledy(q.bledy)
            return
        definicja, pliki = paczki.przygotuj(q, zdjecia, True)
        paczki.zapisz(plik, [definicja], pliki, self.k["nazwa"])

    def _zapisz_karte(self):
        start = os.path.join(srodowisko.katalog_projektow(), karta.identyfikator(self.k["nazwa"] or "podzespol", "") + ".json")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, T("Zapisz kartę"), start, FILTR_KARTY)
        if plik:
            with open(plik if plik.endswith(".json") else plik + ".json", "w", encoding="utf-8") as f:
                json.dump({**self.k, "zdjecia": {}}, f, ensure_ascii=False, indent=1)

    def _wczytaj_karte(self):
        plik, _ = QtWidgets.QFileDialog.getOpenFileName(self, T("Wczytaj kartę"), srodowisko.katalog_projektow(), FILTR_KARTY)
        if plik:
            self.wczytaj_karte_z(plik)

    def wczytaj_karte_z(self, plik):
        try:
            with open(plik, encoding="utf-8-sig") as f:
                dane = json.load(f)
        except (OSError, ValueError):
            dane = None
        if not isinstance(dane, dict) or dane.get("format") != karta.FORMAT:
            QtWidgets.QMessageBox.warning(self, T("Nie wczytano karty"), T("{0} nie jest kartą podzespołu.").format(os.path.basename(plik)))
            return
        # Ten sam słownik zostaje, bo pola okna trzymają do niego odwołania.
        self.k.clear()
        self.k.update(self._uzupelniona(dane))
        self.plansza.zaznaczone = None
        self._odswiez()

    def _uzupelniona(self, dane):
        k = {**karta.nowa(), **copy.deepcopy(dane)}
        return {**k, "plytka": k["plytka"] if isinstance(k["plytka"], dict) else {}}
