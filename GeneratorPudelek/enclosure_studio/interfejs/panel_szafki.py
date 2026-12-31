"""Ustawienia szafki z szufladami, wspólne dla trybu prostego i zaawansowanego.

Ustawienia szuflad można zmieniać dla wszystkich naraz albo tylko dla tej,
która jest otwarta na planszy. Decyduje o tym jeden przełącznik nad nimi.
"""

from ..rdzen import pietra, projekt as pr, podpowiedzi, szafka, szafka_korpus, szuflada, uklad_pieter, wkrety
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Komunikat, Lista, PoleParametru, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, pl
from .panel_diod import wiersz
from .qt import QtWidgets
from enclosure_studio.jezyk import T

WSZYSTKIE, JEDNA = "wszystkie", "jedna"
Z_SZYBEM = ("tyl", "lewa", "prawa", "obie")
UCHWYTY_SZEROKIE = ("wyciecie", "listwa", "otwor")


class UstawieniaSzuflad(QtWidgets.QWidget):
    """Pola, które mogą mieć własną wartość na każdym piętrze."""

    def __init__(self, strona, z_zakresem):
        super().__init__()
        self.strona, self.sesja, self.pola, self.wybory, self.pstryczki, self.czolowe = strona, strona.sesja, {}, {}, {}, []
        self.zakres = Wybor({WSZYSTKIE: T("Wszystkie szuflady"), JEDNA: ""}, WSZYSTKIE, podpowiedz=podp("zakres_szuflad"), opis=T("Które szuflady zmieniam"))
        self.zakres.wybrano.connect(lambda _: self.odswiez())
        self.zakres.setVisible(z_zakresem)
        self.wspolne = guzik(T("Przywróć wspólne ustawienia tej szuflady"), lambda: self.sesja.zmien(lambda p: pietra.przywroc_wspolne(p, self.sesja.pietro)), "lekki", podp("przywroc_wspolne"))
        self.nazwa = dymek(QtWidgets.QLineEdit(), podp("nazwa_szuflady"))
        self.nazwa.editingFinished.connect(self._zmien_nazwe)
        self.opis_nazwy = etykieta("", "drugi")

    @property
    def nr(self):
        """Piętro, którego dotyczy zmiana; None oznacza wszystkie."""
        return self.sesja.pietro if self.zakres.biezaca == JEDNA and self.sesja.pietro not in pietra.PANELE else None

    def _wartosc(self, nazwa):
        return pietra.ustawienie(self.sesja.projekt, self.sesja.pietro, nazwa)

    def _zmien_nazwe(self):
        tekst, nr = self.nazwa.text().strip(), self.sesja.pietro
        if tekst != pietra.nazwa(self.sesja.projekt, nr):
            self.sesja.ustaw_szafki("nazwa", tekst, nr)

    def pole(self, nazwa, suwak=True):
        opis, jednostka, od, do = pr.OPISY[nazwa]
        w = PoleParametru(self.strona.styl, opis, jednostka, od, do, self._wartosc(nazwa), podp(nazwa), suwak)
        w.zmieniono.connect(lambda v, ostatecznie, n=nazwa: self.sesja.ustaw_szafki(n, v, self.nr, ostatecznie))
        self.pola[nazwa] = w
        return w

    def wybor(self, nazwa, opcje, kolumny=0):
        w = Wybor(opcje, self._wartosc(nazwa), kolumny, podpowiedz=podp(nazwa), opis=podpowiedzi.NAZWY[nazwa])
        w.wybrano.connect(lambda v, n=nazwa: self.sesja.ustaw_szafki(n, v, self.nr))
        self.wybory[nazwa] = w
        return w

    def lista(self, nazwa, opcje):
        w = Lista(opcje, self._wartosc(nazwa), podp(nazwa), podpowiedzi.NAZWY[nazwa])
        w.wybrano.connect(lambda v, n=nazwa: self.sesja.ustaw_szafki(n, v, self.nr))
        self.wybory[nazwa] = w
        return w

    def pstryczek(self, nazwa, opis):
        w = dymek(QtWidgets.QCheckBox(opis), podp(nazwa))
        w.clicked.connect(lambda v, n=nazwa: self.sesja.ustaw_szafki(n, bool(v), self.nr))
        self.pstryczki[nazwa] = w
        return w

    def tylko_czola(self, *pola):
        """Ustawienia, które mają sens tylko wtedy, gdy każda szuflada ma własne czoło."""
        w = QtWidgets.QWidget()
        w.setLayout(pion(*pola, odstep=6))
        self.czolowe.append(w)
        return w

    def odswiez(self):
        nr, projekt = self.sesja.pietro, self.sesja.projekt
        self.zakres.przyciski[JEDNA].setText(T("Tylko szuflada {0}").format(nr))
        self.opis_nazwy.setText(T("Nazwa szuflady {0}").format(nr))
        if not self.nazwa.hasFocus():
            self.nazwa.setText(pietra.nazwa(projekt, nr))
        self.wspolne.setVisible(self.nr is not None and any(k != "nazwa" for k in projekt.get("pietra", {}).get(str(nr), {})))
        for zbior in (self.pola, self.wybory):
            for n, w in zbior.items():
                w.ustaw(self._wartosc(n))
        for n, w in self.pstryczki.items():
            w.setChecked(bool(self._wartosc(n)))
        self._pokaz_zalezne()

    def _pokaz_zalezne(self):
        """Pole znika, gdy rozwiązanie, którego dotyczy, jest wyłączone."""
        uchwyt = self._wartosc("pietro_uchwyt")
        widoczne = {"pietro_uchwyt_szer": uchwyt in UCHWYTY_SZEROKIE, "pietro_uchwyt_sr": uchwyt == "kupiona", "pietro_uchwyt_x": uchwyt != "brak",
                    "pietro_etykieta_wys": self._wartosc("pietro_etykieta") != "brak",
                    **{n: self._wartosc("pietro_przepust") != "brak" for n in ("pietro_przepust_szer", "pietro_przepust_wys", "pietro_przepust_x")}}
        for n, tak in widoczne.items():
            if n in self.pola:
                self.pola[n].setVisible(tak)
        for w in self.czolowe:
            w.setVisible(self.sesja.projekt["parametry"]["szafka_czola"] != "wspolna")


def wybor_liczby(strona):
    w = Wybor({str(n): str(n) for n in range(1, pietra.NAJWIECEJ + 1)}, str(strona.p["szafka_pietra"]), 5, podpowiedz=podp("szafka_pietra"), opis=T("Liczba szuflad"))
    w.wybrano.connect(lambda v: strona.sesja.zmien(lambda p: p["parametry"].update(szafka_pietra=int(v))))
    return w


def rozklad(sesja):
    """Przyciski, które same rozkładają płytki po piętrach; `Lista` mówi, dokąd mają patrzeć złącza."""
    kierunek = Lista(uklad_pieter.KIERUNKI, "przod", podp("kierunek_zlaczy"), T("Kierunek złączy w szufladach"))
    yield wiersz(T("Złącza płytek"), kierunek, "kierunek_zlaczy")
    for sposob, opis in uklad_pieter.SPOSOBY.items():
        yield guzik(opis, lambda s=sposob: sesja.rozloz_na_pietra(s, kierunek.currentData()), podpowiedz=podp(f"rozloz_{sposob}"))
    yield guzik(T("Ustaw tę szufladę w rzędzie"), lambda: sesja.ustaw_pietro_w_rzedzie(kierunek.currentData()), podpowiedz=podp("rozloz_rzad"))


class UstawieniaSzafki(QtWidgets.QWidget):
    """Najważniejsze wybory; w trybie zaawansowanym resztę pokazują osobne sekcje."""

    def __init__(self, strona, pelne):
        super().__init__()
        self.strona, self.pelne, self.sesja = strona, pelne, strona.sesja
        self.liczba, self.wynik, self.szuflady = wybor_liczby(strona), pion(odstep=4), None
        uklad = pion(etykieta(T("Liczba szuflad"), "drugi"), self.liczba, etykieta(T("Rozłóż płytki"), "drugi"), *rozklad(self.sesja), odstep=6)
        uklad.addLayout(wiersz(T("Przewody"), strona.lista("szafka_przewody", szafka.DROGI), "szafka_przewody"))
        if not pelne:
            self.szuflady = s = UstawieniaSzuflad(strona, False)
            uklad.addLayout(wiersz(T("Przód obudowy"), strona.lista("szafka_czola", szafka.CZOLA), "szafka_czola"))
            uklad.addWidget(s.tylko_czola(wiersz(T("Uchwyty"), s.lista("pietro_uchwyt", szuflada.UCHWYTY), "pietro_uchwyt"), wiersz(T("Napis na czole"), s.lista("pietro_etykieta", szuflada.ETYKIETY), "pietro_etykieta")))
            uklad.addLayout(wiersz(T("Tył obudowy"), strona.lista("szafka_tyl", szafka_korpus.TYLY), "szafka_tyl"))
            uklad.addLayout(wiersz(T("Na ścianę"), strona.lista("szafka_mocowanie", szafka_korpus.MOCOWANIA), "szafka_mocowanie"))
            uklad.addWidget(s.opis_nazwy)
            uklad.addWidget(s.nazwa)
        uklad.addLayout(self.wynik)
        self.setLayout(uklad)

    def odswiez(self):
        self.setVisible(self.sesja.szufladowa)
        self.liczba.ustaw(str(pietra.ile(self.sesja.projekt)))
        if self.szuflady:
            self.szuflady.odswiez()
        oproznij(self.wynik)
        calosc = self.sesja.calosc
        if calosc and calosc.szafka:
            self.wynik.addWidget(Komunikat(self.strona.styl, "informacja", opis_szafki(calosc)))


def opis_szafki(plan):
    q = plan.szafka.pietra[0]
    wysokosci = ", ".join(pl(k.plan.wnetrze.h) for k in reversed(plan.szafka.pietra))
    return T("Obudowa {0} mm. Szuflada w środku ma {1} × {2} mm. Wysokości od góry: {3} mm.").format(" × ".join(pl(v) for v in plan.gabaryty), pl(q.szer - 2 * q.scianka), pl(q.gl - q.scianka), wysokosci)


class SekcjeSzafki:
    """Dokładne ustawienia dla trybu zaawansowanego."""

    def __init__(self, strona):
        self.strona = strona
        self.szuflady = s = UstawieniaSzuflad(strona, True)
        self.szyb = strona.pole("szafka_szyb", suwak=False)
        self.wyjscie = [strona.lista("szafka_wyjscie", szafka_korpus.WYJSCIA), strona.pole("szafka_wyjscie_sr")]
        self.wkret = Lista(wkrety.do_wyboru(strona.sesja.projekt["wkrety"], strona.p["wkret_pokrywy"]), strona.p["wkret_pokrywy"], podp("wkret_pokrywy"), T("Wkręt"))
        self.wkret.wybrano.connect(lambda v: strona.sesja.zmien(lambda p: p["parametry"].update(wkret_pokrywy=v)))
        self.wiersz_wkretu = QtWidgets.QWidget()      # osobna lista, bo ta z sekcji pudełka jest przy szufladach schowana
        self.wiersz_wkretu.setLayout(pion(wiersz(T("Śruby pokrywy"), self.wkret, "wkret_pokrywy")))
        self.sekcje = [
            Sekcja(T("Szuflady")).dodaj(
                s.zakres, s.opis_nazwy, s.nazwa, s.pole("pietro_wys", suwak=False), s.pole("pietro_bok_wys", suwak=False), s.pole("pietro_scianka"), s.pole("pietro_dno_gr"),
                etykieta(T("Dno"), "drugi"), s.wybor("pietro_dno", szuflada.DNA),
                etykieta(T("Przepust na przewody"), "drugi"), s.wybor("pietro_przepust", szuflada.PRZEPUSTY, 2), s.pole("pietro_przepust_szer"), s.pole("pietro_przepust_wys"), s.pole("pietro_przepust_x", suwak=False),
                s.tylko_czola(
                    etykieta(T("Czoło"), "drugi"), s.wybor("pietro_czolo", szuflada.CZOLA_PIETRA, 1),
                    wiersz(T("Uchwyt"), s.lista("pietro_uchwyt", szuflada.UCHWYTY), "pietro_uchwyt"), s.pole("pietro_uchwyt_szer"), s.pole("pietro_uchwyt_sr"), s.pole("pietro_uchwyt_x", suwak=False),
                    etykieta(T("Napis na czole"), "drugi"), s.wybor("pietro_etykieta", szuflada.ETYKIETY), s.pole("pietro_etykieta_wys"),
                    etykieta(T("Blokada"), "drugi"), s.wybor("pietro_blokada", szuflada.BLOKADY, 2), s.pstryczek("pietro_stop", T("Zatrzymaj szufladę, zanim wypadnie"))),
                s.wspolne),
            Sekcja(T("Prowadzenie i luzy szuflad")).dodaj(
                strona.wybor("szafka_prowadzenie", szafka.PROWADZENIA, 1), strona.pole("szafka_listwa"), strona.pole("szafka_polka"),
                strona.pole("szafka_luz_bok"), strona.pole("szafka_luz_pion"), strona.pole("szafka_zatrzask")),
            Sekcja(T("Korpus obudowy")).dodaj(
                etykieta(T("Szuflady otwierają się na"), "drugi"), strona.wybor("szafka_przod", szafka.PRZODY), strona.pole("szafka_sciana"), strona.pole("szafka_promien"),
                strona.pole("szafka_szer", suwak=False), strona.pole("szafka_gl", suwak=False)),
            Sekcja(T("Przód obudowy")).dodaj(strona.wybor("szafka_czola", szafka.CZOLA, 1), self.wiersz_wkretu, strona.pole("szafka_szczelina"), strona.pole("szafka_czolo_r"), strona.pole("szafka_czolo_faza")),
            Sekcja(T("Tył obudowy i wyjście przewodów")).dodaj(
                strona.wybor("szafka_tyl", szafka_korpus.TYLY, 2), strona.pole("szafka_tyl_gr"), self.szyb, wiersz(T("Wyjście"), self.wyjscie[0], "szafka_wyjscie"), self.wyjscie[1]),
            Sekcja(T("Nóżki"), False).dodaj(strona.pstryczek("szafka_nozki", T("Gniazda na samoprzylepne nóżki")), strona.pole("szafka_nozka_sr")),
        ]

    def odswiez(self):
        p, widac = self.strona.p, self.strona.sesja.szufladowa
        for s in self.sekcje:
            s.setVisible(widac)
        self.szuflady.odswiez()
        self.wkret.ustaw(p["wkret_pokrywy"])
        self.wiersz_wkretu.setVisible(p["szafka_czola"] == "wspolna")
        self.szyb.setVisible(p["szafka_przewody"] in Z_SZYBEM)
        for w in self.wyjscie:
            w.setEnabled(p["szafka_przewody"] not in ("brak", "czola"))
        self.strona.pola["szafka_listwa"].setVisible(p["szafka_prowadzenie"] != "polki")
        self.strona.pola["szafka_tyl_gr"].setVisible(p["szafka_tyl"] != "otwarty")
        self.strona.pola["szafka_nozka_sr"].setVisible(p["szafka_nozki"])
        for n in ("szafka_szczelina", "szafka_czolo_r", "szafka_zatrzask"):
            self.strona.pola[n].setVisible(p["szafka_czola"] != "wspolna")


def ulozenie(sesja):
    """Strona „Układ” dla szafki."""
    return Sekcja(T("Układ w szufladach")).dodaj(
        etykieta(T("Program dzieli płytki między szuflady i ustawia je w rzędzie. Wyświetlacze i pokrętła trafiają na przód obudowy."), "drugi", True), *rozklad(sesja),
        etykieta(T("Zablokowane elementy zostają na miejscu. Poniżej poszukasz ciaśniejszego układu dla szuflady otwartej na planszy."), "trzeci", True))
