"""Biblioteka podzespołów z miniaturami i okno wymiarów podzespołu."""

import copy
import os
import re
import time

from ..dokument import skrzynka, srodowisko
from ..dokument.srodowisko import sciezka_zdjecia
from ..rdzen import biblioteka as bib, paczki
from ..rdzen.podpowiedzi import tekst as podp
from ..rdzen.przestrzen import obejmij
from .kontrolki import Liczba, Sekcja, Wybor, dymek, etykieta, guzik, menu, oproznij, pion, poziom, przewijana
from .plansza import MIME
from .qt import Qt, QtCore, QtGui, QtWidgets, Signal
from enclosure_studio.jezyk import T, znak

MINIATURA = QtCore.QSize(74, 50)
ILE_OSTATNICH = 6
CO_ILE_ZAGLADAC, ZDAZY_SIE_ZAPISAC = 3000, 1.0      # ms między sprawdzeniami katalogu; s, po których plik na pewno jest cały
OGONKI = str.maketrans("ąćęłńóśźż", "acelnoszz")


def miniatura(definicja, styl):
    """Prawdziwe zdjęcie, jeśli jest w dodatku, a w przeciwnym razie zwymiarowany rysunek."""
    plik = definicja.get("miniatura") or definicja.get("nakladki", {}).get("gora", {}).get("plik")
    if plik:
        obraz = QtGui.QPixmap(sciezka_zdjecia(plik))
        if not obraz.isNull():
            return obraz.scaled(2 * MINIATURA, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return _rysunek(definicja, styl)


def _rysunek(definicja, styl):
    mapa = QtGui.QPixmap(2 * MINIATURA)
    mapa.fill(Qt.transparent)
    if bib.brakujace(definicja):
        return mapa
    bryly = bib.Postac(definicja).bryly()
    od, do = obejmij(bryly)
    skala = min((mapa.width() - 8) / max(do[0] - od[0], 1), (mapa.height() - 8) / max(do[1] - od[1], 1))
    p = QtGui.QPainter(mapa)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.translate(mapa.width() / 2, mapa.height() / 2)
    p.scale(skala, -skala)
    p.translate(-(od[0] + do[0]) / 2, -(od[1] + do[1]) / 2)
    for b in sorted(bryly, key=lambda x: x.gora[2]):
        if b.rola in ("przewody", "rezerwa"):
            continue
        p.setPen(QtGui.QPen(styl["tekst_drugi"], 0))
        p.setBrush(QtGui.QColor(b.barwa))
        p.drawRect(QtCore.QRectF(b.dol[0], b.dol[1], b.gora[0] - b.dol[0], b.gora[1] - b.dol[1]))
    p.end()
    return mapa


class Kafel(QtWidgets.QFrame):
    """Podzespół do przeciągnięcia na planszę; podwójne kliknięcie dodaje go na środek."""

    dodaj = Signal(str)
    menu = Signal(str, QtCore.QPoint)

    def __init__(self, definicja, styl, mapa=None, ulubiony=False):
        """Bez miniatury powstaje niski wiersz zwartej listy."""
        super().__init__()
        self.typ, self._start = definicja["id"], None
        self.setProperty("rola", "karta")
        self.setCursor(Qt.OpenHandCursor)
        dymek(self, T("{0}\n{1}\n\nPrzeciągnij na planszę albo kliknij dwukrotnie. Prawy przycisk: ulubione, własne grupy, wymiary i kopia własna.").format(definicja['nazwa'], definicja['opis']))
        nazwa = etykieta(("★ " if ulubiony else "") + definicja["skrot"], zawijaj=True)
        nazwa.setStyleSheet("font-weight: 600;")
        opis = etykieta(self._wymiary(definicja), "trzeci", zawijaj=True)
        if mapa is None:
            self.setLayout(pion(nazwa, opis, odstep=0, margines=4))
            return
        obraz = QtWidgets.QLabel()
        obraz.setPixmap(mapa)
        obraz.setFixedSize(MINIATURA)
        obraz.setAlignment(Qt.AlignCenter)
        self.setLayout(poziom(obraz, pion(nazwa, opis, None, odstep=1), odstep=8, margines=6))
        self.layout().setStretch(1, 1)

    @staticmethod
    def _wymiary(d):
        braki = bib.brakujace(d)
        if braki:
            return T("brakuje wymiarów: {0}").format(len(braki))
        if d.get("warianty") and "warianty_nazwa" not in d:
            return ", ".join(w["nazwa"] for w in d["warianty"])
        od, do = obejmij(bib.Postac(d).bryly())
        dopisek = T(" · własny") if d.get("wlasny") else ""
        return " × ".join(f"{do[i] - od[i]:.1f}".rstrip("0").rstrip(".").replace(".", znak()) for i in range(3)) + " mm" + dopisek

    def mousePressEvent(self, z):
        if z.button() == Qt.LeftButton:
            self._start = z.pos()

    def mouseMoveEvent(self, z):
        if self._start is None or (z.pos() - self._start).manhattanLength() < 6:
            return
        self._start = None
        dane = QtCore.QMimeData()
        dane.setData(MIME, QtCore.QByteArray(self.typ.encode("utf-8")))
        ciag = QtGui.QDrag(self)
        ciag.setMimeData(dane)
        # Własną ikonę przeciągania zastępuje obrys elementu rysowany na planszy w skali.
        pusta = QtGui.QPixmap(1, 1)
        pusta.fill(Qt.transparent)
        ciag.setPixmap(pusta)
        ciag.exec_(Qt.CopyAction) if hasattr(ciag, "exec_") else ciag.exec(Qt.CopyAction)

    def mouseDoubleClickEvent(self, _):
        self.dodaj.emit(self.typ)

    def contextMenuEvent(self, z):
        self.menu.emit(self.typ, z.globalPos())


class Uklad:
    """Które podzespoły pokazać w jakich grupach; bez okna, więc da się to sprawdzić osobno."""

    def __init__(self, biblioteka, stan):
        self.biblioteka, self.stan = biblioteka, stan

    def grupy(self, fraza=""):
        """[(klucz, tytuł, [podzespoły], [(klucz, tytuł, [podzespoły])])] — ostatnie pole to podgrupy."""
        wynik = []
        for klucz, tytul, lista in self._osobiste():
            wynik.append((klucz, tytul, self._pasujace(lista, fraza), []))
        for kategoria, podzespoly in self.biblioteka.kategorie().items():
            pasujace, podgrupy = self._pasujace(podzespoly, fraza), {}
            for d in pasujace:
                podgrupy.setdefault(d.get("podgrupa", ""), []).append(d)
            if len(podgrupy) < 2:
                wynik.append((kategoria, T(kategoria), pasujace, []))
                continue
            wynik.append((kategoria, T(kategoria), podgrupy.pop("", []), [(f"{kategoria}/{n}", n, lista) for n, lista in podgrupy.items()]))
        return [g for g in wynik if g[2] or g[3] or (g[0].startswith("grupa:") and not fraza)]

    def _osobiste(self):
        znane = self.biblioteka.podzespoly
        yield "ulubione", T("Ulubione"), [znane[t] for t in self.stan["ulubione"] if t in znane]
        yield "ostatnie", T("Ostatnio używane"), [znane[t] for t in self.stan["ostatnie"] if t in znane]
        for nazwa, typy in self.stan["grupy"].items():
            yield f"grupa:{nazwa}", nazwa, [znane[t] for t in typy if t in znane]

    @staticmethod
    def _pasujace(podzespoly, fraza):
        slowa = _uprosc(fraza).split()
        return [d for d in podzespoly if all(s in _uprosc(f"{d['nazwa']} {d['skrot']} {d['opis']} {d.get('podgrupa', '')} {T(d['kategoria'])}") for s in slowa)]

    # ---- zmiany

    def uzyto(self, typ):
        self.stan["ostatnie"] = ([typ] + [t for t in self.stan["ostatnie"] if t != typ])[:ILE_OSTATNICH]

    def przelacz_ulubiony(self, typ):
        ulubione = self.stan["ulubione"]
        ulubione.remove(typ) if typ in ulubione else ulubione.append(typ)

    def przelacz_w_grupie(self, nazwa, typ):
        typy = self.stan["grupy"].setdefault(nazwa, [])
        typy.remove(typ) if typ in typy else typy.append(typ)


def _uprosc(tekst):
    """Bez wielkości liter i ogonków, żeby „dlawik” znalazł „Dławik”."""
    return tekst.lower().translate(OGONKI)


class PanelBiblioteki(QtWidgets.QWidget):
    dodaj = Signal(str)

    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl, self._miniatury, self.sekcje = sesja, styl, {}, {}
        self.uklad = Uklad(sesja.biblioteka, srodowisko.stan_biblioteki())
        self.szukaj = dymek(QtWidgets.QLineEdit(), podp("szukaj_podzespolu"))
        self.szukaj.setPlaceholderText(T("Szukaj podzespołu"))
        self.szukaj.setClearButtonEnabled(True)
        self.szukaj.textChanged.connect(self.odswiez)
        self.widok = Wybor({"kafle": T("Kafle"), "lista": T("Lista")}, self.uklad.stan["widok"], ciasny=True, podpowiedz=podp("widok_biblioteki"))
        self.widok.wybrano.connect(self._zmien_widok)
        self.zwin = guzik(T("Zwiń"), self._zwin_wszystko, "lekki", podp("zwin_biblioteke"))
        self.lista = pion(odstep=2)
        self.obszar = przewijana(self.lista)
        self.lista.setContentsMargins(10, 4, 10, 10)
        gora = pion(etykieta(T("Biblioteka"), "tytul"), self.szukaj, poziom(self.widok, None, self.zwin, odstep=4), margines=10)
        self.nowosci = pion(odstep=4)
        dol = pion(self.nowosci, guzik(T("Nowy ze zdjęcia…"), self.nowy_ze_zdjecia, podpowiedz=podp("nowy_ze_zdjecia")), self._wiecej(), odstep=6, margines=10)
        self.setLayout(pion(gora, self.obszar, dol, odstep=0))
        self.setFixedWidth(238)
        self.odswiez()
        self._widziane, self.zegar = None, QtCore.QTimer(self, interval=CO_ILE_ZAGLADAC, timeout=self.sprawdz_skrzynke)
        self.zegar.start()

    def _wiecej(self):
        g = guzik(T("Więcej sposobów"), podpowiedz=podp("wiecej_podzespolow"))
        g.setMenu(menu(g, [
            (T("Dodaj z pliku…"), T("Otwiera kartę podzespołu albo paczkę ZIP, pokazuje, co jest w środku, i pyta o zgodę."), self._z_pliku),
            (T("Zestaw dla AI…"), T("Gotowy tekst, po którym dowolne AI przygotuje podzespół ze zdjęcia i Twoich wymiarów."), self.zestaw_ai),
            (T("Z samych wymiarów…"), T("Prosta płytka z czterema otworami: wpisujesz wymiary i nazwę, bez zdjęcia."), self._nowy), None,
            (T("Zapisz moje podzespoły…"), T("Zapisuje wszystkie Twoje własne podzespoły razem ze zdjęciami w jednej paczce ZIP."), self._zapisz_moje),
        ]))
        return g

    # ---- rysowanie

    def odswiez(self, *_):
        oproznij(self.lista)
        self.sekcje = {}
        fraza = self.szukaj.text().strip()
        for klucz, tytul, podzespoly, podgrupy in self.uklad.grupy(fraza):
            ile = len(podzespoly) + sum(len(p[2]) for p in podgrupy)
            sekcja = self._sekcja(klucz, f"{tytul}   {ile}", fraza)
            for d in podzespoly:
                sekcja.dodaj(self._kafel(d))
            for podklucz, podtytul, lista in podgrupy:
                pod = self._sekcja(podklucz, f"{podtytul}   {len(lista)}", fraza)
                pod.naglowek.setProperty("rola", "podsekcja")
                pod.uklad.setContentsMargins(0, 2, 0, 4)
                for d in lista:
                    pod.dodaj(self._kafel(d))
                sekcja.dodaj(pod)
            if not ile:
                sekcja.dodaj(etykieta(T("Pusta grupa. Dodaj do niej podzespół prawym przyciskiem."), "trzeci", True))
            self.lista.addWidget(sekcja)
        if not self.sekcje:
            self.lista.addWidget(etykieta(T("Nic nie pasuje. Wpisz fragment nazwy albo załóż własny podzespół."), "drugi", True))
        for plik, blad in self.sesja.biblioteka.pominiete:
            self.lista.addWidget(etykieta(T("Pominięto {0}: {1}").format(plik, blad), "trzeci", zawijaj=True))
        self.lista.addStretch(1)
        self._opisz_zwin()

    def _sekcja(self, klucz, tytul, fraza):
        """Podczas szukania grupy z wynikami są otwarte, ale zapamiętane zwinięcie się nie zmienia."""
        s = Sekcja(tytul, bool(fraza) or klucz not in self.uklad.stan["zwiniete"])
        s.naglowek.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)      # długa nazwa grupy rozpychała kolumnę i ucinała kafle
        s.naglowek.setStyleSheet("min-width: 1px; width: 1px;")      # inaczej Qt bierze za najmniejszą szerokość cały napis
        s.uklad.setSpacing(4 if self.uklad.stan["widok"] == "lista" else 6)
        s.przelaczono.connect(lambda otwarta, k=klucz: self._zapamietaj_zwiniecie(k, otwarta))
        self.sekcje[klucz] = s
        return s

    def _kafel(self, d):
        k = Kafel(d, self.styl, self._mapa(d) if self.uklad.stan["widok"] == "kafle" else None, d["id"] in self.uklad.stan["ulubione"])
        k.dodaj.connect(self.dodaj)
        k.menu.connect(self._menu)
        return k

    def _mapa(self, d):
        """Ten sam podzespół bywa w kilku grupach, a lista odświeża się przy każdej literze szukania."""
        klucz = (d["id"], self.styl.nazwa)
        if klucz not in self._miniatury:
            mapa = miniatura(d, self.styl).scaled(2 * MINIATURA, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            mapa.setDevicePixelRatio(2.0)
            self._miniatury[klucz] = mapa
        return self._miniatury[klucz]

    # ---- zapamiętane wybory

    def _zapisz(self, odswiez=True):
        srodowisko.zapisz_stan_biblioteki(self.uklad.stan)
        if odswiez:
            polozenie = self.obszar.verticalScrollBar().value()
            self.odswiez()
            QtCore.QTimer.singleShot(0, self, lambda: self.obszar.verticalScrollBar().setValue(polozenie))

    def _zapamietaj_zwiniecie(self, klucz, otwarta):
        if self.szukaj.text().strip():
            return
        zwiniete = set(self.uklad.stan["zwiniete"])
        self.uklad.stan["zwiniete"] = sorted(zwiniete - {klucz} if otwarta else zwiniete | {klucz})
        self._zapisz(odswiez=False)
        self._opisz_zwin()

    def _opisz_zwin(self):
        self.zwin.setText(T("Zwiń") if any(s.otwarta for s in self.sekcje.values()) else T("Rozwiń"))

    def _zwin_wszystko(self):
        zwin = any(s.otwarta for s in self.sekcje.values())
        self.uklad.stan["zwiniete"] = sorted(self.sekcje) if zwin else []
        self._zapisz()

    def _zmien_widok(self, widok):
        self.uklad.stan["widok"] = widok
        self._zapisz()

    def uzyto(self, typ):
        self.uklad.uzyto(typ)
        self._zapisz()

    # ---- menu podzespołu

    def _menu(self, typ, miejsce):
        self.menu_podzespolu(typ).exec(miejsce)

    def menu_podzespolu(self, typ):
        m, stan = QtWidgets.QMenu(self), self.uklad.stan
        m.addAction(T("Dodaj na środek planszy")).triggered.connect(lambda *_: self.dodaj.emit(typ))
        m.addAction(T("Usuń z ulubionych") if typ in stan["ulubione"] else T("Dodaj do ulubionych")).triggered.connect(lambda *_: (self.uklad.przelacz_ulubiony(typ), self._zapisz()))
        grupy = m.addMenu(T("Moje grupy"))
        for nazwa, typy in stan["grupy"].items():
            a = grupy.addAction(nazwa)
            a.setCheckable(True)
            a.setChecked(typ in typy)
            a.triggered.connect(lambda *_, n=nazwa: (self.uklad.przelacz_w_grupie(n, typ), self._zapisz()))
        grupy.addSeparator()
        grupy.addAction(T("Nowa grupa…")).triggered.connect(lambda *_: self._nowa_grupa(typ))
        for nazwa in stan["grupy"]:
            grupy.addAction(T("Usuń grupę „{0}”").format(nazwa)).triggered.connect(lambda *_, n=nazwa: (stan["grupy"].pop(n), self._zapisz()))
        m.addSeparator()
        m.addAction(T("Wymiary i kopia własna…")).triggered.connect(lambda *_: self._edytuj(typ))
        definicja = self.sesja.biblioteka.podzespoly[typ]
        m.addAction(T("Zapisz jako paczkę…")).triggered.connect(lambda *_: self._zapisz_paczke([definicja], typ))
        if definicja.get("wlasny"):
            m.addAction(T("Usuń z mojej biblioteki")).triggered.connect(lambda *_: self._usun_wlasny(typ))
        return m

    def _nowa_grupa(self, typ):
        nazwa, tak = QtWidgets.QInputDialog.getText(self, T("Nowa grupa"), T("Nazwa grupy podzespołów:"))
        if tak and nazwa.strip():
            self.uklad.stan["grupy"].setdefault(nazwa.strip(), [])
            self.uklad.przelacz_w_grupie(nazwa.strip(), typ)
            self._zapisz()

    # ---- nowe podzespoły

    def _po_dodaniu(self, typy):
        self._miniatury.clear()
        for typ in typy:
            self.uklad.uzyto(typ)
        self._zapisz()

    def nowy_ze_zdjecia(self):
        from .okno_karty import OknoKarty      # kreator korzysta z tego modułu, więc zwykły import by się zapętlił
        okno = OknoKarty(self.sesja.biblioteka, self.styl, self)
        if okno.exec() and okno.zapisany:
            self._po_dodaniu([okno.zapisany["id"]])

    def zestaw_ai(self):
        from .okno_paczki import OknoZestawu
        OknoZestawu(self.styl, self).exec()

    def _z_pliku(self):
        from .okno_paczki import FILTR_PACZKI
        plik, _ = QtWidgets.QFileDialog.getOpenFileName(self, T("Dodaj podzespoły"), srodowisko.katalog_projektow(), FILTR_PACZKI)
        if plik:
            self.pokaz_paczke(plik)

    def pokaz_paczke(self, plik):
        from .okno_paczki import OknoPaczki
        okno = OknoPaczki(paczki.wczytaj(plik, self.sesja.biblioteka.wkrety), self.sesja.biblioteka, self.styl, self)
        zgoda = okno.exec()
        try:
            skrzynka.odloz(plik, bool(zgoda))
        except OSError as blad:
            QtWidgets.QMessageBox.warning(self, T("Nie przeniesiono pliku"), T("Podzespół jest już w bibliotece, ale plik został w katalogu: {0}").format(blad))
        if okno.dodane:
            self._po_dodaniu([d["id"] for d in okno.dodane])
        self.sprawdz_skrzynke()

    def sprawdz_skrzynke(self):
        """Nowy plik w obserwowanym katalogu daje przycisk w bibliotece, a nie okno, które wyskakuje w środku pracy."""
        pliki = [(p, czas) for p, czas in skrzynka.oczekujace() if time.time() - czas > ZDAZY_SIE_ZAPISAC]
        if pliki == self._widziane:
            return
        self._widziane = pliki
        oproznij(self.nowosci)
        if pliki:
            self.nowosci.addWidget(guzik(T("Nowe pliki: {0}. Sprawdź").format(len(pliki)), lambda: self.pokaz_paczke(pliki[0][0]), "glowny", podp("skrzynka_nowe")))

    def _zapisz_moje(self):
        moje = [d for d in self.sesja.biblioteka.podzespoly.values() if d.get("wlasny")]
        if not moje:
            QtWidgets.QMessageBox.information(self, T("Moje podzespoły"), T("Nie masz jeszcze własnych podzespołów."))
            return
        self._zapisz_paczke(moje, "moje_podzespoly")

    def _zapisz_paczke(self, definicje, nazwa):
        plik, _ = QtWidgets.QFileDialog.getSaveFileName(self, T("Zapisz paczkę"), os.path.join(srodowisko.katalog_projektow(), nazwa + ".zip"), T("Paczka podzespołów (*.zip)"))
        if plik:
            self.zapisz_paczke_w(plik if plik.endswith(".zip") else plik + ".zip", definicje)

    def zapisz_paczke_w(self, plik, definicje):
        zdjecia = {}
        for d in definicje:
            zdjecia.update(skrzynka.zdjecia_podzespolu(d))
        paczki.zapisz(plik, definicje, zdjecia, T("Moje podzespoły") if len(definicje) > 1 else definicje[0]["nazwa"])

    def _usun_wlasny(self, typ):
        self.sesja.biblioteka.usun_wlasny(typ)
        self._miniatury.clear()
        self._zapisz()

    def _nowy(self):
        self._edytuj("plytka_wlasna")

    def _edytuj(self, typ):
        okno = OknoWymiarow(self.sesja.biblioteka.podzespoly[typ], self, zapis_do_biblioteki=True)
        if okno.exec():
            self.sesja.biblioteka.zapisz_podzespol(okno.wynik())
            self._miniatury.clear()
            self.odswiez()


class OknoWymiarow(QtWidgets.QDialog):
    """Edycja wymiarów podzespołu: uzupełnienie braków przed dodaniem albo zapis kopii w bibliotece."""

    def __init__(self, definicja, rodzic, zapis_do_biblioteki=False):
        super().__init__(rodzic)
        self.definicja, self.zapis = copy.deepcopy(definicja), zapis_do_biblioteki
        self.setWindowTitle(T("Wymiary: ") + definicja["nazwa"])
        self.setMinimumWidth(480)
        self.pola = {}
        uklad = pion(odstep=8)
        if zapis_do_biblioteki:
            self._pola_nazwy(uklad)
        for nazwa, w in self.definicja["wymiary"].items():
            if not isinstance(w["wartosc"], str):
                uklad.addLayout(self._wiersz(nazwa, w))
        uklad.addStretch(1)
        obszar = przewijana(uklad)
        obszar.setMinimumHeight(420)
        self.ok = guzik(T("Zapisz w mojej bibliotece") if zapis_do_biblioteki else T("Dodaj do projektu"), self.accept, "glowny", podp("zapisz_podzespol" if zapis_do_biblioteki else "dodaj_z_wymiarami"))
        self.setLayout(pion(obszar, poziom(None, guzik(T("Anuluj"), self.reject, podpowiedz=podp("anuluj")), self.ok, margines=10), odstep=0))
        self._sprawdz()

    def _pola_nazwy(self, uklad):
        wlasna = self.definicja.get("wlasny")
        self.nazwa = dymek(QtWidgets.QLineEdit(self.definicja["nazwa"] + ("" if wlasna else T(" (moja)"))), podp("nazwa_podzespolu"))
        self.nazwa.textChanged.connect(self._sprawdz)
        uklad.addLayout(poziom(etykieta(T("Nazwa")), self.nazwa))

    def _wiersz(self, nazwa, w):
        # Zero w tym polu znaczy „nie podano”; żaden wymiar biblioteki nie przyjmuje tu znaczenia zera.
        pole = Liczba(0, 500, w["wartosc"] or 0.0)
        pole.setSpecialValueText(T("podaj") if w["wartosc"] is None else "")
        pole.valueChanged.connect(self._sprawdz)
        dymek(pole, podp("wymiar_podzespolu"))
        self.pola[nazwa] = pole
        opis = etykieta(w["opis"], zawijaj=True)
        dopisek = bib.ZRODLA[w["zrodlo"]] + (f" · {w['uwaga']}" if w.get("uwaga") else "")
        lewa = pion(opis, etykieta(dopisek, "trzeci", zawijaj=True), odstep=0)
        wiersz = poziom(lewa, pole)
        wiersz.setStretch(0, 1)
        return wiersz

    def _sprawdz(self, *_):
        braki = [n for n, p in self.pola.items() if self.definicja["wymiary"][n]["wartosc"] is None and p.value() <= 0]
        nazwa_ok = not self.zapis or bool(self.nazwa.text().strip())
        self.ok.setEnabled((self.zapis or not braki) and nazwa_ok)

    def zmienione(self):
        """Wymiary różne od wyjściowych, gotowe do wpisania w element projektu."""
        wynik = {}
        for nazwa, pole in self.pola.items():
            stara = self.definicja["wymiary"][nazwa]["wartosc"]
            if pole.value() > 0 and (stara is None or abs(stara - pole.value()) > 1e-6):
                wynik[nazwa] = {"wartosc": pole.value(), "zrodlo": "potwierdzone"}
        return wynik

    def wynik(self):
        d = self.definicja
        for nazwa, w in self.zmienione().items():
            d["wymiary"][nazwa].update(w)
        if not d.get("wlasny"):
            d["id"] = _identyfikator(self.nazwa.text())
            d["skrot"] = self.nazwa.text().strip()[:18]
        d["nazwa"] = self.nazwa.text().strip()
        return d


def _identyfikator(nazwa):
    rdzen = re.sub(r"[^a-z0-9]+", "_", _uprosc(nazwa)).strip("_") or "podzespol"
    return f"wlasny_{rdzen}"
