"""Podgląd paczki z podzespołami i zgoda na dodanie, a także „Zestaw dla AI”."""

import os

from ..dokument import skrzynka, srodowisko
from ..rdzen import paczki, zestaw_ai
from ..rdzen.podpowiedzi import tekst as podp
from .biblioteka_panel import _rysunek
from .kontrolki import Karta, Komunikat, dymek, etykieta, guzik, pion, pl, poziom, przewijana
from .qt import Qt, QtCore, QtGui, QtWidgets
from enclosure_studio.jezyk import T

FILTR_PACZKI = T("Podzespoły (*.zip *.json)")
MINIATURA = QtCore.QSize(120, 80)


class OknoPaczki(QtWidgets.QDialog):
    """Nic nie trafia do biblioteki, dopóki użytkownik nie zobaczy, co to jest, i nie naciśnie „Dodaj”."""

    def __init__(self, paczka, biblioteka, styl, rodzic):
        super().__init__(rodzic)
        self.paczka, self.biblioteka, self.styl, self.dodane, self.wybrane = paczka, biblioteka, styl, [], {}
        self.setWindowTitle(T("Nowe podzespoły"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(600, 460)
        tytul = paczka.nazwa or paczka.plik
        tresc = pion(etykieta(f"{tytul}{T(", wersja {0}").format(paczka.numer) if paczka.numer else ''}", "tytul"),
                     etykieta(T("Sprawdź, co jest w środku. Plik zawiera tylko wymiary i zdjęcia, nigdy kod."), "drugi", True), odstep=8)
        for b in paczka.bledy:
            tresc.addWidget(Komunikat(styl, "ostrzezenie", b[:1].upper() + b[1:] + "."))
        for q in paczka.pozycje:
            tresc.addWidget(self._pozycja(q))
        tresc.addStretch(1)
        self.pomiary = dymek(QtWidgets.QCheckBox(T("Wymiary oznaczone jako pomiar zmierzyłem sam")), podp("paczka_pomiary"))
        self.pomiary.setVisible(any(q.pomiary for q in paczka.dobre))
        self.kopiuj = guzik(T("Kopiuj opis poprawek dla AI"), self._kopiuj, podpowiedz=podp("paczka_opis_ai"))
        self.kopiuj.setVisible(bool(paczka.bledy) or any(q.bledy or q.braki for q in paczka.pozycje))
        self.odrzuc = guzik(T("Odrzuć"), self.reject, podpowiedz=podp("paczka_odrzuc"))
        self.dodaj = guzik(T("Dodaj do biblioteki"), self._dodaj, "glowny", podp("paczka_dodaj"))
        self.setLayout(pion(przewijana(tresc), self.pomiary, poziom(self.kopiuj, None, self.odrzuc, self.dodaj), odstep=8, margines=12))
        self._opisz()

    def _pozycja(self, q):
        gorny = pion(odstep=3)
        if q.definicja and not q.bledy:
            w = dymek(QtWidgets.QCheckBox(q.nazwa), podp("paczka_wybor"))
            w.setChecked(True)
            w.toggled.connect(self._opisz)
            self.wybrane[q.definicja["id"]] = w
            gorny.addWidget(w)
            gabaryty = paczki.gabaryty(q.definicja)
            if gabaryty:
                gorny.addWidget(etykieta(" × ".join(pl(v) for v in gabaryty) + T(" mm, grupa {0}, złącza: {1}").format(q.definicja['kategoria'], len(q.definicja['zlacza'])), "trzeci", True))
            if q.definicja["id"] in self.biblioteka.podzespoly:
                gorny.addWidget(Komunikat(self.styl, "ostrzezenie", T("Taki podzespół już jest w bibliotece. Dodanie zastąpi go w nowych projektach, a stare zachowają swoją kopię.")))
        else:
            gorny.addWidget(etykieta(q.nazwa, "drugi", True))
        for poziom_, lista, przedrostek in (("blad", q.bledy, ""), ("ostrzezenie", q.braki, T("Do zmierzenia, ")), ("informacja", q.uwagi, "")):
            for b in lista:
                gorny.addWidget(Komunikat(self.styl, poziom_, (przedrostek + b if przedrostek else b[:1].upper() + b[1:]) + "."))
        obraz = QtWidgets.QLabel()
        obraz.setFixedSize(MINIATURA)
        obraz.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        mapa = self._mapa(q)
        if mapa is not None:
            obraz.setPixmap(mapa.scaled(MINIATURA, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        uklad = poziom(obraz, gorny, odstep=10)
        uklad.setStretch(1, 1)
        return Karta(uklad, 8)

    def _mapa(self, q):
        if not q.definicja or q.bledy:
            return None
        n = (q.definicja.get("nakladki") or {}).get("gora")
        if n and n["plik"] in self.paczka.zdjecia:
            mapa = QtGui.QPixmap()
            if mapa.loadFromData(self.paczka.zdjecia[n["plik"]]):
                return mapa
        return _rysunek(q.definicja, self.styl)

    def _opisz(self, *_):
        ile = sum(w.isChecked() for w in self.wybrane.values())
        self.dodaj.setText(T("Dodaj do biblioteki: {0}").format(ile) if len(self.wybrane) > 1 else T("Dodaj do biblioteki"))
        self.dodaj.setEnabled(ile > 0)

    def _kopiuj(self):
        QtWidgets.QApplication.clipboard().setText(paczki.opis_dla_ai(self.paczka))
        self.kopiuj.setText(T("Skopiowano, wklej w rozmowie z AI"))

    def _dodaj(self):
        for q in self.paczka.dobre:
            if self.wybrane[q.definicja["id"]].isChecked():
                self.dodane.append(skrzynka.dodaj(self.biblioteka, q, self.paczka.zdjecia, self.pomiary.isChecked()))
        self.accept()


class OknoZestawu(QtWidgets.QDialog):
    """Instrukcja, którą wkleja się do dowolnego AI, i katalog, do którego trafia odpowiedź."""

    def __init__(self, styl, rodzic):
        super().__init__(rodzic)
        self.setWindowTitle(T("Zestaw dla AI"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(640, 520)
        self.pole = dymek(QtWidgets.QPlainTextEdit(zestaw_ai.tekst()), podp("zestaw_tekst"))
        self.pole.setReadOnly(True)
        self.wynik = etykieta("", "drugi", True)
        self.katalog = etykieta("", "drugi", True)
        kroki = (T("1. Skopiuj zestaw i wklej go w rozmowie z dowolnym AI, na przykład Claude albo ChatGPT.\n"
                 "2. Dołącz zdjęcie płytki z góry i wymiary, o które AI zapyta.\n"
                 "3. Zapisz odpowiedź jako plik .json i wrzuć do obserwowanego katalogu. Program sam ją sprawdzi i zapyta, czy dodać."))
        self.setLayout(pion(etykieta(kroki, "drugi", True), self.pole, self.wynik,
                            poziom(guzik(T("Kopiuj zestaw"), self._kopiuj, "glowny", podp("zestaw_kopiuj")), guzik(T("Zapisz do pliku…"), self._zapisz, podpowiedz=podp("zestaw_zapisz")), None), self.katalog,
                            poziom(guzik(T("Otwórz katalog"), self._otworz, podpowiedz=podp("skrzynka_otworz")), guzik(T("Zmień katalog…"), self._zmien, podpowiedz=podp("skrzynka_zmien")), None,
                                   guzik(T("Zamknij"), self.accept, podpowiedz=podp("zamknij_okno"))), odstep=8, margines=14))
        self.layout().setStretch(1, 1)
        self._opisz_katalog()

    def _opisz_katalog(self):
        self.katalog.setText(T("Obserwowany katalog: {0}").format(skrzynka.zaloz()))

    def _kopiuj(self):
        QtWidgets.QApplication.clipboard().setText(self.pole.toPlainText())
        self.wynik.setText(T("Zestaw jest w schowku. Wklej go w rozmowie z AI."))

    def _zapisz(self):
        start = os.path.join(srodowisko.katalog_projektow(), "zestaw_dla_ai.md")
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, T("Zapisz zestaw dla AI"), start, T("Tekst (*.md *.txt)"))
        if plik:
            with open(plik, "w", encoding="utf-8") as f:
                f.write(self.pole.toPlainText())
            self.wynik.setText(T("Zapisano: {0}").format(plik))

    def _otworz(self):
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(skrzynka.zaloz()))

    def _zmien(self):
        k = QtWidgets.QFileDialog.getExistingDirectory(self, T("Katalog na nowe podzespoły"), skrzynka.katalog())
        if k:
            skrzynka.ustaw_katalog(k)
            self._opisz_katalog()
