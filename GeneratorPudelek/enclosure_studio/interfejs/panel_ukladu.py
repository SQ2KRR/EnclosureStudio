"""Zakładka „Układ”: automatyczne rozmieszczanie z kilkoma propozycjami do wyboru."""

import time

from ..rdzen import pietra, uklad_auto as ua
from ..rdzen.podpowiedzi import tekst as podp
from ..rdzen.przestrzen import NAZWY_SCIAN, otoczka
from ..rdzen.umieszczenie import W_POKRYWIE
from ..rdzen.wnetrze import BOCZNE
from .kontrolki import Karta, Komunikat, Lista, PoleParametru, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, przewijana
from .panel_elementu import wiersz
from .panel_rury import ulozenie
from .panel_radia import ulozenie as ulozenie_radia
from .panel_szafki import ulozenie as ulozenie_szafki
from .qt import Qt, QtCore, QtGui, QtWidgets
from enclosure_studio.jezyk import T, znak

PORCJA = 0.03    # sekundy pracy między odświeżeniami okna


class MiniaturaUkladu(QtWidgets.QWidget):
    """Rzut z góry propozycji: obrys obudowy i płytki w tej samej skali."""

    def __init__(self, plan, styl):
        super().__init__()
        self.plan, self.styl = plan, styl
        self.setFixedSize(96, 84)

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        if self.plan.szafka and self.plan.szafka.radio:
            self._radio_z_przodu(p)
            return
        if self.plan.szafka:
            self._szafka_z_przodu(p)
            return
        x0, y0, x1, y1 = self.plan.obrys_z_uszami
        s = min((self.width() - 6) / (x1 - x0), (self.height() - 6) / (y1 - y0))

        def na(x, y):
            return QtCore.QPointF(self.width() / 2 + (x - (x0 + x1) / 2) * s, self.height() / 2 - (y - (y0 + y1) / 2) * s)

        p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1.4))
        p.setBrush(self.styl["wnetrze"])
        p.drawRoundedRect(QtCore.QRectF(na(x0, y1), na(x1, y0)), 4, 4)
        for u in sorted(self.plan.umieszczone.values(), key=lambda q: q.na_pokrywie):
            barwa = QtGui.QColor(u.bryly[0].barwa).lighter(150)
            barwa.setAlpha(150 if u.na_pokrywie else 230)
            p.setBrush(barwa)
            p.setPen(QtGui.QPen(self.styl["akcent" if u.na_pokrywie else "tekst_trzeci"], 1))
            obrys = otoczka([(n[0], n[1]) for b in u.sztywne() for n in b.naroza()])
            p.drawPolygon(QtGui.QPolygonF([na(x, y) for x, y in obrys]))


    def _radio_z_przodu(self, p):
        """Przedni panel z ekranem i gałkami, czyli to, po czym poznaje się radiostację."""
        x0, y0, z0, x1, _, z1 = self.plan.obrys_przodu
        s = min((self.width() - 6) / (x1 - x0), (self.height() - 6) / (z1 - z0))

        def na(x, z):
            return QtCore.QPointF(self.width() / 2 + (x - (x0 + x1) / 2) * s, self.height() / 2 - (z - (z0 + z1) / 2) * s)

        p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1.4))
        p.setBrush(self.styl["scianka"])
        p.drawRoundedRect(QtCore.QRectF(na(x0, z1), na(x1, z0)), 4, 4)
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
        for okragly, (a, b, c, d), barwa in self.plan.na_przodzie():
            p.setBrush(self.styl[barwa])
            (p.drawEllipse if okragly else p.drawRect)(QtCore.QRectF(na(a, d), na(c, b)))

    def _szafka_z_przodu(self, p):
        """Z góry szafka jest pustym prostokątem, więc miniatura pokazuje jej czoła."""
        wym = self.plan.szafka
        (x0, x1), z0, z1 = wym.obrys_x, -wym.scianka, wym.ztop + wym.scianka
        s = min((self.width() - 6) / (x1 - x0), (self.height() - 6) / (z1 - z0))

        def na(x, z):
            return QtCore.QPointF(self.width() / 2 + (x - (x0 + x1) / 2) * s, self.height() / 2 - (z - (z0 + z1) / 2) * s)

        p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1.4))
        p.setBrush(self.styl["wnetrze"])
        p.drawRoundedRect(QtCore.QRectF(na(x0, z1), na(x1, z0)), 4, 4)
        p.setBrush(self.styl["scianka"])
        for q in wym.pietra:
            a, b, c, d = q.czolo
            p.drawRoundedRect(QtCore.QRectF(na(a, q.z + d), na(c, q.z + b)), 2, 2)
            p.drawText(QtCore.QRectF(na(a, q.z + d), na(c, q.z + b)), int(Qt.AlignCenter), str(q.nr))


class PanelUkladu(QtWidgets.QWidget):
    def __init__(self, sesja, styl):
        super().__init__()
        self.sesja, self.styl, self.szukanie, self.wynik = sesja, styl, None, None
        self.cel, self.karty = "objetosc", []
        self.wybor_celu = Wybor(ua.CELE, self.cel, 2, podpowiedz=podp("cel_ukladu"), opis=T("Cel układu automatycznego"))
        self.wybor_celu.wybrano.connect(lambda c: setattr(self, "cel", c))
        self.siatka = PoleParametru(styl, T("Siatka położeń"), "mm", 0.5, 5.0, 1.0, podp("siatka_ukladu"), suwak=False)
        self.obracaj = dymek(QtWidgets.QCheckBox(T("Wolno obrócić wyświetlacz")), podp("obracaj_ekran"))
        self.sciany = pion(odstep=6)
        self.start = guzik(T("Zaproponuj układy"), self._start, "glowny", podp("zaproponuj"))
        self.postep = QtWidgets.QProgressBar()
        self.postep.setVisible(False)
        self.propozycje = pion(odstep=8)
        t = pion(odstep=8)
        self.w_rurze = ulozenie(sesja, styl)
        self.w_pudelku = QtWidgets.QWidget()
        strona, t = t, pion(odstep=8)
        self.w_pudelku.setLayout(t)
        t.addWidget(Sekcja(T("Cel")).dodaj(self.wybor_celu))
        t.addWidget(Sekcja(T("Ścianki złączy")).dodaj(self.sciany))
        t.addWidget(Sekcja(T("Szukanie"), False).dodaj(self.siatka, self.obracaj))
        t.addWidget(etykieta(T("Zablokowane elementy zostają na miejscu. Zadane gabaryty ustawisz w zakładce Obudowa, w sekcji „Wymiary narzucone”."), "trzeci", True))
        t.addWidget(self.start)
        t.addWidget(self.postep)
        t.addLayout(self.propozycje)
        strona.addWidget(self.w_rurze)
        self.w_szafce = ulozenie_szafki(sesja)
        strona.addWidget(self.w_szafce)
        self.w_radiu = ulozenie_radia(sesja)
        strona.addWidget(self.w_radiu)
        strona.addWidget(self.w_pudelku)
        strona.addStretch(1)
        self.setLayout(pion(przewijana(strona)))
        self.zegar = QtCore.QTimer(self)
        self.zegar.setInterval(0)
        self.zegar.timeout.connect(self._porcja)
        self._narzucone, self._zlacza = {}, None
        sesja.zmieniono.connect(self._odswiez_sciany)
        self._odswiez_sciany()

    # ---- narzucone ścianki

    def _odswiez_sciany(self):
        self.w_rurze.setVisible(self.sesja.rurowa)
        # Panel radiostacji ma własny układ; ogólne szukanie przydaje się tam tylko w szufladzie.
        self.w_pudelku.setVisible(not self.sesja.rurowa and self.sesja.pietro not in pietra.PANELE)
        self.w_radiu.setVisible(self.sesja.radiowa)
        self.w_szafce.setVisible(self.sesja.szufladowa)
        zlacza = [(e["id"], e["nazwa"], z["id"], z["nazwa"]) for e in self.sesja.elementy_planszy
                  for z in self.sesja.projekt["definicje"][e["typ"]].get("zlacza", []) if z["rodzaj"] not in W_POKRYWIE]
        if zlacza == self._zlacza:
            return
        self._zlacza = zlacza
        oproznij(self.sciany)
        for eid, nazwa, zid, zl in zlacza:
            lista = Lista({"": T("dowolna"), **{b: NAZWY_SCIAN[b] for b in BOCZNE}}, self._narzucone.get((eid, zid), ""))
            lista.wybrano.connect(lambda v, k=(eid, zid): self._narzuc(k, v))
            self.sciany.addLayout(wiersz(f"{nazwa}: {zl}", lista, "scianka_w_ukladzie"))
        if not zlacza:
            self.sciany.addWidget(etykieta(T("Żaden element nie ma złączy bocznych."), "trzeci"))
        if any(z["rodzaj"] == "dlawik" for e in self.sesja.elementy_planszy for z in self.sesja.projekt["definicje"][e["typ"]].get("zlacza", [])):
            self.sciany.addWidget(etykieta(T("Wybierz dla dławika i zaślepionego gniazda USB tę samą ściankę, a staną na jednej osi i wtyczka wejdzie prosto."), "trzeci", True))

    def _narzuc(self, klucz, sciana):
        if sciana:
            self._narzucone[klucz] = sciana
        else:
            self._narzucone.pop(klucz, None)

    # ---- szukanie porcjami

    def _start(self):
        if self.szukanie:
            self._koniec(T("Szukanie przerwane."))
            return
        oproznij(self.propozycje)
        self.wynik = ua.Wynik()
        zadanie = self.sesja.zadanie_auto(self.cel, dict(self._narzucone), self.siatka.pole.value(), self.obracaj.isChecked())
        self.szukanie = ua.szukaj(zadanie, self.wynik)
        self.start.setText(T("Przerwij"))
        self.postep.setValue(0)
        self.postep.setVisible(True)
        self.zegar.start()

    def _porcja(self):
        """Liczy przez ułamek sekundy i oddaje sterowanie, żeby okno odpowiadało na kliknięcia."""
        koniec = time.monotonic() + PORCJA
        try:
            while time.monotonic() < koniec:
                krok = next(self.szukanie)
                self.postep.setValue(int(100 * krok.ulamek))
                self.postep.setFormat(T(krok.opis))
        except StopIteration:
            self._pokaz_wynik()
        except (ua.BrakRozwiazania, ValueError) as blad:
            self._koniec(T("Brak rozwiązania: {0}.").format(blad), "blad")

    def _koniec(self, tresc="", poziom="ostrzezenie"):
        self.zegar.stop()
        self.szukanie = None
        self.start.setText(T("Zaproponuj układy"))
        self.postep.setVisible(False)
        if tresc:
            oproznij(self.propozycje)
            self.propozycje.addWidget(Komunikat(self.styl, poziom, tresc))

    def _pokaz_wynik(self):
        self._koniec()
        self.karty = []
        if self.wynik.przerwano_czasem:
            self.propozycje.addWidget(Komunikat(self.styl, "ostrzezenie", T("Skończył się czas szukania; propozycje mogą być gorsze niż zwykle.")))
        for i, q in enumerate(self.wynik.propozycje):
            karta = self._karta(i, q)
            self.karty.append(karta)
            self.propozycje.addWidget(karta)
        if any(q.zmiany for q in self.wynik.propozycje):
            self.propozycje.addWidget(Komunikat(self.styl, "informacja", T("Ze śrubami w środku żaden układ nie mieści śrub pokrywy. Te propozycje przenoszą je na zewnątrz; cofniesz to razem z układem.")))
        self.propozycje.addWidget(etykieta(T("To dobre układy znalezione na siatce, niekoniecznie najlepsze z możliwych."), "trzeci", True))

    def _karta(self, i, q):
        dx, dy, dz = q.plan.gabaryty
        opis = etykieta(f"{dx:.1f} × {dy:.1f} × {dz:.1f}".replace(".", znak()), "liczba")
        ostrzezenia = len(q.ostrzezenia)
        stan = T("błędy: {0}").format(len(q.raport.bledy)) if q.raport.bledy else T("ostrzeżenia: {0}").format(ostrzezenia) if ostrzezenia else T("bez uwag")
        wiazki = T(" · przewody {0:.0f} cm").format(q.przewody / 10) if q.przewody else ""
        prawa = pion(etykieta(T("Propozycja {0}").format(i + 1)), opis, etykieta(f"{q.plan.objetosc:.0f} cm³{wiazki} · {stan}", "trzeci", True), odstep=1)
        if q.zmiany:
            prawa.addWidget(etykieta(T("Przenosi śruby pokrywy na zewnątrz"), "trzeci", True))
        prawa.addStretch(1)
        uklad = QtWidgets.QHBoxLayout()
        uklad.addWidget(MiniaturaUkladu(q.plan, self.styl))
        uklad.addLayout(prawa, 1)
        karta = Karta(uklad)
        karta.setCursor(Qt.PointingHandCursor)
        dymek(karta, podp("propozycja"))
        karta.klik.connect(lambda: self._wybierz(i))
        return karta

    def _wybierz(self, i):
        for n, k in enumerate(self.karty):
            k.zaznacz(n == i)
        wzor = self.wynik.propozycje[i].projekt
        polozenia = {e["id"]: (e["x"], e["y"], e["kat"]) for e in wzor["elementy"]}
        trasy = {q["id"]: q["punkty"] for q in wzor["przewody"]}

        def zmiana(p):
            p["parametry"].update(self.wynik.propozycje[i].zmiany)
            for e in p["elementy"]:
                if e["id"] in polozenia:
                    e["x"], e["y"], e["kat"] = polozenia[e["id"]]
            for q in p["przewody"]:
                q["punkty"] = [list(v) for v in trasy.get(q["id"], q["punkty"])]
        self.sesja.zmien(zmiana)
