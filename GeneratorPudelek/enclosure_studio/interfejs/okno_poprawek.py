"""Okno „Poprawki z wydruku”: co wyszło za ciasno albo za luźno, trafia do luzów projektu i profilu drukarki."""

import datetime

from ..dokument import srodowisko
from ..rdzen import poprawki
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Komunikat, Liczba, Lista, Wybor, dymek, etykieta, guzik, oproznij, pion, poziom
from .okno_uszczelki import Okno
from .panel_diod import wiersz
from .qt import QtWidgets
from enclosure_studio.jezyk import T

SPOSOBY = {"ocena": T("Na wyczucie"), "pomiar": T("Zmierzyłem suwmiarką")}


class OknoPoprawek(Okno):
    def __init__(self, sesja, styl, rodzic, profil=""):
        super().__init__(styl, rodzic, T("Poprawki z wydruku"))
        self.sesja = sesja
        self.miejsce = Lista({k: m.nazwa for k, m in poprawki.MIEJSCA.items()}, "otwory")
        self.miejsce.wybrano.connect(self._policz)
        self.opis = etykieta("", "trzeci", True)
        self.sposob = Wybor(SPOSOBY, "ocena", 2, podpowiedz=podp("poprawka_sposob"), opis=T("Skąd wiesz"))
        self.sposob.wybrano.connect(self._policz)
        self.ocena = Wybor({k: n for k, (n, _) in poprawki.OCENY.items()}, "za_ciasno", 2, podpowiedz=podp("poprawka_ocena"), opis=T("Jak wyszło"))
        self.ocena.wybrano.connect(self._policz)
        self.co = Lista({poprawki.OTWOR: T("Otwór, gwint w środku"), poprawki.WALEK: T("Część, która w niego wchodzi")}, poprawki.OTWOR)
        self.mialo, self.wyszlo = Liczba(0.5, 300, 20.65, krok=0.05), Liczba(0.5, 300, 20.65, krok=0.05)
        self.co.wybrano.connect(self._policz)
        for pole in (self.mialo, self.wyszlo):
            pole.valueChanged.connect(self._policz)
        self.pomiar = QtWidgets.QWidget()
        self.pomiar.setLayout(pion(wiersz(T("Co zmierzyłeś"), self.co, "poprawka_co"), wiersz(T("Miało być"), self.mialo, "poprawka_mialo"), wiersz(T("Wyszło"), self.wyszlo, "poprawka_wyszlo")))
        self.profil = dymek(QtWidgets.QComboBox(), podp("poprawka_profil"))
        self.profil.setEditable(True)
        self.profil.addItems([""] + sorted(srodowisko.profile_druku()))
        self.profil.setCurrentText(profil)
        self.profil.lineEdit().setPlaceholderText(T("Nazwa drukarki i materiału"))
        self.wynik, self.historia = pion(odstep=4), pion(odstep=2)
        self.zapisz = guzik(T("Zastosuj poprawkę"), self._zastosuj, "glowny", podp("poprawka_zastosuj"))
        uklad = pion(etykieta(T("Wskaż, co nie pasowało. Program zmieni tylko ten jeden luz."), "drugi", True), wiersz(T("Miejsce"), self.miejsce, "poprawka_miejsce"), self.opis,
                     self.sposob, self.ocena, self.pomiar, odstep=8, margines=14)
        uklad.addLayout(self.wynik)
        uklad.addLayout(wiersz(T("Zapisz też w profilu"), self.profil, "poprawka_profil"))
        uklad.addLayout(self.historia)
        uklad.addLayout(poziom(None, guzik(T("Zamknij"), self.accept, podpowiedz=podp("zamknij_okno")), self.zapisz))
        self.setLayout(uklad)
        self.profil.currentTextChanged.connect(self._pokaz_historie)
        self._policz()
        self._pokaz_historie()

    def poprawka(self):
        klucz = self.miejsce.currentData()
        if self.sposob.biezaca == "pomiar":
            return poprawki.ze_zmierzonego(self.sesja.projekt, klucz, self.mialo.value(), self.wyszlo.value(), self.co.currentData())
        return poprawki.z_oceny(self.sesja.projekt, klucz, self.ocena.biezaca)

    def _policz(self, *_):
        q = self.poprawka()
        self.opis.setText(poprawki.MIEJSCA[q.miejsce].opis)
        self.pomiar.setVisible(self.sposob.biezaca == "pomiar")
        self.ocena.setVisible(self.sposob.biezaca == "ocena")
        oproznij(self.wynik)
        self.wynik.addWidget(Komunikat(self.styl, "ostrzezenie" if q.przycieta else "informacja", poprawki.opis(q)))
        self.zapisz.setEnabled(q.zmienia)

    def _zastosuj(self):
        q, nazwa = self.poprawka(), self.profil.currentText().strip()
        self.sesja.zmien(lambda p: poprawki.zastosuj(p, q))
        if nazwa:
            srodowisko.zapisz_profil_druku(nazwa, self.sesja.projekt, {"data": datetime.date.today().isoformat(), "opis": poprawki.opis(q)})
        self._policz()
        oproznij(self.wynik)
        self.wynik.addWidget(Komunikat(self.styl, "gotowe", T("Zapisano. {0} Przelicz bryły i zobacz w zakładce Kontrola, co wydrukować ponownie.").format(poprawki.opis(q))))
        self._pokaz_historie()

    def _pokaz_historie(self, *_):
        oproznij(self.historia)
        wpisy = srodowisko.profile_druku().get(self.profil.currentText().strip(), {}).get("poprawki", [])
        for w in wpisy[-3:][::-1]:
            self.historia.addWidget(etykieta(f"{w.get('data', '')}  {w.get('opis', '')}", "trzeci", True))
