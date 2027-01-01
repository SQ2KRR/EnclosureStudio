"""Okno planszy: biblioteka z lewej, plansza w środku, paski widoku, siatki i przekroju."""

from .. import NAZWA
from ..dokument import srodowisko
from ..rdzen import pietra
from ..rdzen.podpowiedzi import tekst as podp
from .biblioteka_panel import PanelBiblioteki
from .kontrolki import Wybor, dymek, etykieta, guzik, menu, miejsce_na_pogrubienie, oproznij, pion, pl, poziom
from .plansza import Plansza
from .przekroj import Przekroj
from .qt import Qt, QtCore, QtGui, QtWidgets
from .rysunek_planszy import WARSTWY
from .styl import ikona_studia
from enclosure_studio.jezyk import T

WIDOKI = {"gora": T("Góra"), "dol": T("Dół"), "przod": T("Przód"), "tyl": T("Tył"), "lewo": T("Lewo"), "prawo": T("Prawo"), "izo": T("Szkic 3D")}
PRZODY = {"y-": "przod", "y+": "tyl", "x-": "lewo", "x+": "prawo"}      # widok, w którym widać czoła szuflad
TRYBY = {"rysunek": T("Rysunek"), "zdjecie": T("Zdjęcie"), "bryla": T("Bryła")}
CALA = "cala"
SIATKI = {"0.5": "0,5", "1.0": "1", "5.0": "5"}
Z_PODPISEM = 4


class OknoPlanszy(QtWidgets.QWidget):
    def __init__(self, studio):
        super().__init__()
        self.studio, sesja, styl = studio, studio.sesja, studio.styl
        self.setObjectName("Studio")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(styl.arkusz())
        self.setWindowTitle(NAZWA)
        self.setWindowIcon(QtGui.QIcon(ikona_studia(32)))
        self.plansza = Plansza(sesja, styl)
        self.plansza.prosba_o_dodanie.connect(studio.dodaj_element)
        self.biblioteka = PanelBiblioteki(sesja, styl)
        self.biblioteka.dodaj.connect(studio.dodaj_element)
        self._przywroc_stan(srodowisko.stan_okna())
        self.widoki = Wybor(WIDOKI, "gora", ciasny=True, podpowiedz=podp("widok_planszy"))
        self.widoki.wybrano.connect(self.plansza.ustaw_widok)
        self.widoki.wybrano.connect(lambda _: self._opis_przekroju())
        self.stan = etykieta("", "drugi")
        self.przelacznik_biblioteki = guzik(T("Biblioteka"), wlacznik=True, podpowiedz=podp("biblioteka"))
        self.przelacznik_biblioteki.setStyleSheet(miejsce_na_pogrubienie(self.przelacznik_biblioteki))
        self.przelacznik_biblioteki.setChecked(True)
        self.przelacznik_biblioteki.toggled.connect(self.biblioteka.setVisible)
        self._schowana_z_braku_miejsca = False
        zawartosc = pion(self._gorny_pasek(), self._pasek_pieter(), self.plansza, self._dolny_pasek(), odstep=0)
        zawartosc.setStretch(2, 1)
        self.srodek = QtWidgets.QWidget()
        self.srodek.setLayout(zawartosc)
        uklad = poziom(self.biblioteka, self.srodek, odstep=0)
        uklad.setStretch(1, 1)
        self.setLayout(uklad)
        sesja.zmieniono.connect(self._odswiez)
        self.plansza.komunikat.connect(self.stan.setText)
        self._odswiez()

    def zmiesc_biblioteke(self, szerokosc):
        """Na wąskim ekranie pierwszeństwo ma plansza: biblioteka chowa się sama i wraca, gdy jest na nią miejsce."""
        potrzeba = self.srodek.minimumSizeHint().width() + self.biblioteka.sizeHint().width()
        if szerokosc < potrzeba and self.przelacznik_biblioteki.isChecked() and not self._schowana_z_braku_miejsca:
            self._schowana_z_braku_miejsca = True
            self.przelacznik_biblioteki.setChecked(False)
        elif szerokosc >= potrzeba and self._schowana_z_braku_miejsca:
            self._schowana_z_braku_miejsca = False
            self.przelacznik_biblioteki.setChecked(True)

    def pokaz_widok(self, nazwa):
        """Zmiana widoku spoza paska planszy, np. kostką FreeCAD: przyciski mają się zgadzać z tym, co widać."""
        self.widoki.ustaw(nazwa)
        self.widoki.wybrano.emit(nazwa)

    def _przywroc_stan(self, stan):
        self.plansza.warstwy.update({k: bool(v) for k, v in stan.get("warstwy", {}).items() if k in WARSTWY})
        self.plansza.tryb = stan["tryb"] if stan.get("tryb") in TRYBY else self.plansza.tryb
        self.plansza.siatka = float(stan["siatka"]) if str(stan.get("siatka")) in SIATKI else self.plansza.siatka
        self.plansza.przyciaganie = bool(stan.get("przyciaganie", True))

    # ---- przekrój

    def _pasek_przekroju(self):
        self.przekroj = Przekroj()
        self.wlacz_przekroj = guzik(T("Przekrój"), wlacznik=True, podpowiedz=podp("przekroj"))
        self.wlacz_przekroj.setStyleSheet(miejsce_na_pogrubienie(self.wlacz_przekroj))
        self.wlacz_przekroj.toggled.connect(self._przelacz_przekroj)
        self.suwak_przekroju = dymek(QtWidgets.QSlider(Qt.Horizontal), podp("suwak_przekroju"))
        self.suwak_przekroju.setRange(0, 1000)
        self.suwak_przekroju.setValue(500)
        self.suwak_przekroju.valueChanged.connect(self._przesun_przekroj)
        self.opis_przekroju = etykieta("", "liczba")
        # Przeliczenie brył trwa sekundy, więc po zmianie projektu czekamy, aż użytkownik przestanie klikać.
        self.zegar_przekroju = QtCore.QTimer(self)
        self.zegar_przekroju.setSingleShot(True)
        self.zegar_przekroju.setInterval(700)
        self.zegar_przekroju.timeout.connect(self._odswiez_przekroj)
        for w in (self.suwak_przekroju, self.opis_przekroju):
            w.setVisible(False)
        return self.wlacz_przekroj, self.suwak_przekroju, self.opis_przekroju

    def _przelacz_przekroj(self, tak):
        for w in (self.suwak_przekroju, self.opis_przekroju):
            w.setVisible(tak)
        self.stan.setVisible(not tak)
        if tak:
            self._odswiez_przekroj()
        else:
            self.plansza.przekroj = None
            self.plansza.update()

    def _odswiez_przekroj(self):
        if not self.wlacz_przekroj.isChecked():
            return
        zespol = self.studio.bryly_do_przekroju()
        if zespol is None:
            self.wlacz_przekroj.setChecked(False)
            return
        self.przekroj.zespol = zespol
        if zespol.plan.szafka and not self.studio.sesja.cala_szafka:
            self.studio.sesja.pokaz_pietro(None)      # przekrój tnie całą złożoną szafkę, a nie jedną szufladę
            self.plansza.dopasuj()
        self.plansza.przekroj = self.przekroj
        self._opis_przekroju()

    def _przesun_przekroj(self, wartosc):
        self.przekroj.ulamek = wartosc / 1000
        self._opis_przekroju()

    def _opis_przekroju(self):
        if self.plansza.przekroj and self.plansza.rzut.osie:
            self.opis_przekroju.setText(self.przekroj.opis(self.plansza.rzut))
            self.przekroj.kontury(self.plansza.rzut)
        self.plansza.update()

    def _gorny_pasek(self):
        self.cofnij = guzik(T("Cofnij"), self.studio.sesja.cofnij, podpowiedz=podp("cofnij"))
        self.ponow = guzik(T("Ponów"), self.studio.sesja.ponow, podpowiedz=podp("ponow"))
        dopasuj = guzik(T("Dopasuj"), self.plansza.dopasuj, podpowiedz=podp("dopasuj_widok"))
        obok = guzik(T("Obok 3D"), self.studio.obok_siebie, podpowiedz=podp("obok_3d"))
        widok = guzik(T("Widok 3D"), self.studio.pokaz_3d, podpowiedz=podp("widok_3d"))
        self.narzedzia = guzik(T("Narzędzia"), podpowiedz=podp("narzedzia"))
        self.narzedzia.setMenu(menu(self, self.studio.narzedzia()))
        tryb = Wybor(TRYBY, self.plansza.tryb, ciasny=True, podpowiedz=podp("tryb_rysunku"))
        tryb.wybrano.connect(self._ustaw_tryb)
        warstwy = guzik(T("Warstwy"), podpowiedz=podp("warstwy"))
        warstwy.setMenu(self._menu_warstw())
        for g in (self.narzedzia, obok, widok):
            g.setStyleSheet("padding: 5px;")      # razem z widokami mają się zmieścić na ekranie 1280 px
        p = QtWidgets.QWidget()
        p.setLayout(pion(poziom(self.widoki, None, self.narzedzia, obok, widok), poziom(self.przelacznik_biblioteki, tryb, warstwy, None, self.cofnij, self.ponow, dopasuj), odstep=6, margines=8))
        return p

    def _pasek_pieter(self):
        """Numery szuflad i widok całej szafki; widać go tylko wtedy, gdy obudowa jest szafką."""
        self.pietra, self._pokazane_pietra, self._byla_calosc = poziom(odstep=6), None, False
        self.nazwa_pietra = etykieta("", "trzeci")
        self.pasek_pieter = QtWidgets.QWidget()
        self.opis_pieter = etykieta("", "drugi")
        uklad = poziom(self.opis_pieter, self.pietra, self.nazwa_pietra, None, odstep=8, margines=8)
        uklad.setContentsMargins(8, 0, 8, 6)
        self.pasek_pieter.setLayout(uklad)
        return self.pasek_pieter

    def _odswiez_pietra(self):
        s = self.studio.sesja
        self.pasek_pieter.setVisible(s.pietrowa)
        if not s.pietrowa:
            return
        ile, biezace = pietra.ile(s.projekt), CALA if s.cala_szafka else str(s.pietro)
        if (ile, s.radiowa) != self._pokazane_pietra:
            self._pokazane_pietra = ile, s.radiowa
            oproznij(self.pietra)
            self.opis_pieter.setText(T("Ścianka") if s.radiowa else T("Szuflada nr"))
            self.opis_pieter.setVisible(not s.radiowa or ile <= Z_PODPISEM)      # przy dziesięciu szufladach podpis nie mieści się w wąskim oknie
            opcje = {**(pietra.PANELE if s.radiowa else {}), **{str(n): str(n) for n in range(1, ile + 1)}, CALA: T("Całość") if s.radiowa else T("Cała obudowa")}
            self.wybor_pietra = Wybor(opcje, biezace, ciasny=True, podpowiedz=podp("panel_na_planszy" if s.radiowa else "pietro_na_planszy"), opis=T("Ścianka albo szuflada na planszy") if s.radiowa else T("Szuflada na planszy"))
            self.wybor_pietra.wybrano.connect(self.pokaz_scianke)
            self.pietra.addWidget(self.wybor_pietra)
        self.wybor_pietra.ustaw(biezace)
        if s.cala_szafka != self._byla_calosc:
            # Do ścianki wchodzi się też kliknięciem na planszy, upuszczeniem elementu i z listy w panelu.
            self._byla_calosc = s.cala_szafka
            self._dobierz_widok()
        self.nazwa_pietra.setText("" if s.radiowa else T("Kliknij szufladę, żeby ją otworzyć.") if s.cala_szafka else pietra.nazwa(s.projekt, s.pietro))

    def pokaz_calosc(self):
        """Z zewnątrz widać całą radiostację, a nie jedną jej ściankę."""
        s = self.studio.sesja
        if s.radiowa and not s.cala_szafka:
            s.pokaz_pietro(None)
            self.plansza.dopasuj()

    def pokaz_scianke(self, klucz):
        """Ścianka, szuflada albo całość, od razu w widoku, w którym da się ją zrozumieć."""
        self.studio.sesja.pokaz_pietro(None if klucz == CALA else klucz if klucz in pietra.PANELE else int(klucz))
        self._dobierz_widok()
        self.plansza.dopasuj()

    def _dobierz_widok(self):
        """Pojedynczą ściankę albo szufladę ogląda się z góry, a całość od przodu; z boku widać tylko jej krawędź."""
        s = self.studio.sesja
        if s.cala_szafka and self.plansza.nazwa_rzutu in ("gora", "dol"):
            self.pokaz_widok(PRZODY[s.projekt["parametry"]["szafka_przod"]])
        elif not s.cala_szafka and self.plansza.nazwa_rzutu in PRZODY.values():
            self.pokaz_widok("gora")

    def _dolny_pasek(self):
        siatka = Wybor(SIATKI, str(self.plansza.siatka), ciasny=True, podpowiedz=podp("siatka_planszy"))
        siatka.wybrano.connect(lambda v: setattr(self.plansza, "siatka", float(v)))
        przyciagaj = dymek(QtWidgets.QCheckBox(T("Przyciągaj")), podp("przyciagaj"))
        przyciagaj.setChecked(self.plansza.przyciaganie)
        przyciagaj.toggled.connect(lambda v: setattr(self.plansza, "przyciaganie", v))
        p = QtWidgets.QWidget()
        uklad = poziom(etykieta(T("Siatka mm"), "drugi"), siatka, przyciagaj, *self._pasek_przekroju(), self.stan, odstep=8, margines=8)
        uklad.setStretch(4, 1)
        self.suwak_przekroju.setMinimumWidth(140)
        self.stan.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.stan.setSizePolicy(QtWidgets.QSizePolicy.MinimumExpanding, QtWidgets.QSizePolicy.Preferred)
        p.setLayout(uklad)
        return p

    def _menu_warstw(self):
        m = QtWidgets.QMenu(self)
        for klucz, (opis, _) in WARSTWY.items():
            a = m.addAction(opis)
            a.setCheckable(True)
            a.setChecked(self.plansza.warstwy[klucz])
            a.toggled.connect(lambda v, k=klucz: self._warstwa(k, v))
        return m

    def _warstwa(self, klucz, widoczna):
        self.plansza.warstwy[klucz] = widoczna
        self.plansza.update()

    def _ustaw_tryb(self, tryb):
        self.plansza.tryb = tryb
        self.plansza.update()

    def _odswiez(self):
        s = self.studio.sesja
        self._odswiez_pietra()
        self.plansza.pilnuj_widoku()
        if self.wlacz_przekroj.isChecked():
            self.zegar_przekroju.start()
        self.cofnij.setEnabled(s.historia.mozna_cofnac)
        self.ponow.setEnabled(s.historia.mozna_ponowic)
        if not s.plan:
            self.stan.setText(T("Brakuje wymiarów"))
            return
        if self.plansza.bez_obudowy:
            self.stan.setText("   ".join(f"Ø{pl(g['sr'])} × {pl(g['wys'])} mm" for g in s.projekt["galki"][:3]))
            return
        dx, dy, dz = s.calosc.gabaryty
        self.stan.setText(f"{pl(dx)} × {pl(dy)} × {pl(dz)} mm   {pl(s.calosc.objetosc, 0)} cm³")
