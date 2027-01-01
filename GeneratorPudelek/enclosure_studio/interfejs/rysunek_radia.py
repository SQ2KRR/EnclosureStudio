"""Rysunek całej radiostacji na planszy: z przodu i z tyłu gotowy panel, z pozostałych stron prześwietlenie."""

from ..rdzen import kratka, pietra, radio
from ..rdzen.ksztalty import DODAJ, NA_ZEWNATRZ, OTWOR, PODCIECIE
from ..rdzen.radio_dodatki import SKORUPA
from ..rdzen.radio_uchwyty import PALAKI
from .qt import Qt, QtCore, QtGui
from enclosure_studio.jezyk import T

NA_PANELU = ("ramka_glosnika", "kolnierz_galki", "swiecace_luki", "opona", "galka", "swiecacy_znak", "korbka", "oprawa", "raczka")      # od najniższego, bo późniejsze zasłania wcześniejsze
POD_SPODEM = ("nozki", "podpora")
Z_BOKU = ("kablak", *PALAKI, "pokretlo", "rekojesc", "owijka")
ZE_WZOREM = "gora", "lewo", "prawo"
RAMKA_KRATKI = T("ramka kratki")
BARWY_CZESCI = {"galka": "akcent", "korbka": "tekst_trzeci", "opona": "tekst_drugi", "kolnierz_galki": "linia", "ramka_glosnika": "linia", "swiecace_luki": "ok", "swiecacy_znak": "ok", "nozki": "ok", "pokretlo": "akcent", "raczka": "linia", **{k: "linia" for k in PALAKI}, "kablak": "linia", "rekojesc": "linia", "owijka": "tekst_drugi"}


class RysunekRadia:
    """Metody dokładane do planszy; korzystają z jej skali, rzutu i stylu."""

    def _rysuj_radio(self, p, plan):
        if self.nazwa_rzutu in pietra.KONCE:
            self._panel_z_zewnatrz(p, plan, self.nazwa_rzutu)
        elif self.lico and self.nazwa_rzutu in ZE_WZOREM:
            self._bok_z_zewnatrz(p, plan)
        else:
            self._przeswietlone_radio(p, plan)
        if self.warstwy["wymiary"]:
            self._rysuj_wymiary(p, plan)

    def _kontury(self, p, ksztalty, barwa, alfa=None):
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
        p.setBrush(self.styl[barwa] if alfa is None else self.styl.polprzezroczysta(barwa, alfa))
        for k in ksztalty:
            p.drawPath(self._sciezka_ksztaltu(k))

    def _panel_z_zewnatrz(self, p, plan, nr):
        """Panel zasłania wnętrze, a przez jego otwory widać ekran, przyciski i osie."""
        czesc = f"pokrywa_{nr}"
        self._kontury(p, [k for k in plan.ksztalty if k.dzialanie == DODAJ and (k.czesc in POD_SPODEM or k.czesc == "korpus" and k.opis in NA_ZEWNATRZ)], "scianka")
        for i in plan.szafka.panele[nr].elementy:
            self._rysuj_element(p, plan.umieszczone[i])
        # Rozłożony pałąk stoi przed przednim panelem, a z tyłu widać tylko to, co wystaje zza radiostacji.
        przed_panelem = nr == "przod" and plan.p["radio_palak_pozycja"] == "podstawka"
        if not przed_panelem:
            self._uchwyty(p, plan, Z_BOKU)
        lico = QtGui.QPainterPath()
        for k in plan.ksztalty:
            if k.czesc == czesc and k.dzialanie == DODAJ:
                lico = lico.united(self._sciezka_ksztaltu(k))
        for k in plan.ksztalty:
            if k.czesc == czesc and k.dzialanie == OTWOR and radio.na_wylot(plan, nr, k):
                lico = lico.subtracted(self._sciezka_ksztaltu(k))
        p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1.2))
        p.setBrush(self.styl["scianka"])
        p.drawPath(lico)
        self._na_licu(p, plan, nr)
        for poczatek in NA_PANELU if nr == "przod" else ():
            for k in (k for k in plan.ksztalty if k.czesc.startswith(poczatek) and k.dzialanie == DODAJ):
                if k.opis == RAMKA_KRATKI:
                    self._ramka_kratki(p, k)
                elif poczatek == "oprawa":
                    self._ramka_ekranu(p, plan, k)
                else:
                    self._kontury(p, [k], BARWY_CZESCI.get(poczatek, "zaglebienie"))
        if przed_panelem:
            self._uchwyty(p, plan, Z_BOKU)

    def _bok_z_zewnatrz(self, p, plan):
        """Góra albo bok z wybranym wzorem; ten sam rachunek tworzy potem siatkę do druku."""
        from . import podglad_faktury as pf      # wymaga numpy, a bez faktur plansza ma działać i tak
        nazwa, barwa = pf.WIDOKI[self.nazwa_rzutu], self.styl.lico
        self._podglad_faktur = self._podglad_faktur or pf.PodgladFaktur()
        obraz, (x0, y0, x1, y1) = self._podglad_faktur.lico(plan, nazwa, barwa)
        lico = max(self.rzut.glebokosc(n) for k in plan.ksztalty if k.wlasciciel == SKORUPA and k.czesc == "korpus" and k.dzialanie == DODAJ for n in k.bryla().naroza())
        wystaje = [k for k in plan.ksztalty if k.dzialanie == DODAJ and (k.czesc in POD_SPODEM or k.czesc == "korpus" and k.opis in NA_ZEWNATRZ or k.opis == radio.PLYTA_PANELU)]
        przed_licem = [k for k in wystaje if max(self.rzut.glebokosc(n) for n in k.bryla().naroza()) > lico + 0.05]
        self._pelne(p, [k for k in wystaje if k not in przed_licem], barwa.darker(125))
        self._pelne(p, [k for k in plan.ksztalty if k.wlasciciel == SKORUPA and k.czesc == "korpus" and k.dzialanie == DODAJ], barwa)
        p.drawImage(QtCore.QRectF(self.na_ekran(x0, y1), self.na_ekran(x1, y0)), obraz)
        p.setBrush(self.styl["zaglebienie"])
        for punkty in self._podglad_faktur.otwory(nazwa):
            p.drawPolygon(QtGui.QPolygonF([self.na_ekran(u, v) for u, v in punkty]))
        self._pelne(p, przed_licem, barwa.darker(108))
        self._uchwyty(p, plan, NA_PANELU)
        self._uchwyty(p, plan, Z_BOKU, 120)

    def _pelne(self, p, ksztalty, barwa):
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
        p.setBrush(barwa)
        for k in ksztalty:
            p.drawPath(self._sciezka_ksztaltu(k))

    def _na_licu(self, p, plan, nr):
        """Czoło miernika i klawisze leżą na panelu, więc rysuje się je po nim, w ich własnych barwach."""
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
        for i in plan.szafka.panele[nr].elementy:
            for b in (b for b in plan.umieszczone[i].bryly if b.rola == "na_panelu"):
                p.setBrush(QtGui.QColor(b.barwa))
                p.drawPolygon(self._wielokat_bryly(b))

    def _ramka_kratki(self, p, k):
        """Setki oczek siatki zastępuje kreskowanie; z daleka i tak widać tylko fakturę."""
        self._kontury(p, [k], "linia")
        pole = self._sciezka_ksztaltu(k).boundingRect().adjusted(*(znak * kratka.RAMKA * self.skala for znak in (1, 1, -1, -1)))
        p.fillRect(pole, QtGui.QBrush(self.styl["tekst_drugi"], Qt.CrossPattern))

    def _uchwyty(self, p, plan, poczatki, alfa=None):
        for poczatek in poczatki:
            self._kontury(p, [k for k in plan.ksztalty if k.czesc.startswith(poczatek) and k.dzialanie == DODAJ], BARWY_CZESCI.get(poczatek, "zaglebienie"), alfa)

    def _ramka_ekranu(self, p, plan, k):
        """Ramka szybki ma w środku otwór, przez który widać ekran."""
        s = self._sciezka_ksztaltu(k)
        for q in plan.ksztalty:
            if q.czesc == k.czesc and q.dzialanie == OTWOR:
                s = s.subtracted(self._sciezka_ksztaltu(q))
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
        p.setBrush(self.styl["zaglebienie"])
        p.drawPath(s)

    def _przeswietlone_radio(self, p, plan):
        self._kontury(p, [k for k in plan.ksztalty if k.dzialanie == DODAJ and (k.czesc in POD_SPODEM or k.czesc == "korpus" and k.opis in NA_ZEWNATRZ)], "zaglebienie")
        for dzialanie, barwa in ((DODAJ, "scianka"), (PODCIECIE, "wnetrze")):
            self._kontury(p, [k for k in plan.ksztalty if k.wlasciciel == SKORUPA and k.czesc == "korpus" and k.dzialanie == dzialanie], barwa)
        self._kontury(p, [k for k in plan.ksztalty if k.opis == radio.SZYNA], "scianka", 150)
        self._kontury(p, [k for k in plan.ksztalty if k.opis == radio.PLYTA_PANELU], "zaglebienie")
        for q in plan.szafka.pietra:
            self._skrzynka(p, plan, q)
        for u in self._od_najdalszego(plan):
            self._rysuj_element(p, u)
        self._przewody_szafki(p, plan)
        self._uchwyty(p, plan, NA_PANELU)
        self._uchwyty(p, plan, Z_BOKU, 120)      # przez ramię pałąka widać z boku szuflady, które da się kliknąć
        for q in plan.szafka.pietra:
            self._podpis_pietra(p, plan, q)

    def _sciana_pod(self, q, plan):
        """Panel albo szuflada pod kursorem w widoku całej radiostacji."""
        wym, rzut = plan.szafka, self.nazwa_rzutu
        if rzut in pietra.KONCE:
            return rzut
        if rzut not in pietra.BOKI:
            return None
        y0, y1 = sorted(self.rzutuj((0.0, y, 0.0)).x() if rzut in ("lewo", "prawo") else self.rzutuj((0.0, y, 0.0)).y() for y in (0.0, wym.dl))
        gdzie = q.x() if rzut in ("lewo", "prawo") else q.y()
        if y0 <= gdzie <= y1:
            if rzut in ("gora", "dol"):
                return rzut
            for s in wym.pietra:
                gora, dol = (self.rzutuj((0.0, 0.0, z)).y() for z in (s.z + s.wys, s.z))
                if gora <= q.y() < dol:
                    return s.nr
            return rzut
        przod_mniejszy = self.rzutuj((0.0, 0.0, 0.0)).x() < self.rzutuj((0.0, 1.0, 0.0)).x() if rzut in ("lewo", "prawo") else self.rzutuj((0.0, 0.0, 0.0)).y() < self.rzutuj((0.0, 1.0, 0.0)).y()
        return "przod" if (gdzie < y0) == przod_mniejszy else "tyl"
