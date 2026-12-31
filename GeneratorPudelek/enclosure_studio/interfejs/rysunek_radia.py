"""Rysunek całej radiostacji na planszy: z przodu i z tyłu gotowy panel, z pozostałych stron prześwietlenie."""

from ..rdzen import pietra, radio
from ..rdzen.ksztalty import DODAJ, NA_ZEWNATRZ, OTWOR, PODCIECIE
from ..rdzen.radio_dodatki import SKORUPA
from .qt import QtGui

NA_PANELU = ("galka", "opona", "korbka", "oprawa", "raczka")
POD_SPODEM = ("nozki", "podpora")
Z_BOKU = ("kablak", "palak", "pokretlo")
BARWY_CZESCI = {"galka": "akcent", "korbka": "tekst_trzeci", "opona": "tekst_drugi", "nozki": "ok", "pokretlo": "akcent", "raczka": "linia", "palak": "linia", "kablak": "linia"}


class RysunekRadia:
    """Metody dokładane do planszy; korzystają z jej skali, rzutu i stylu."""

    def _rysuj_radio(self, p, plan):
        if self.nazwa_rzutu in pietra.KONCE:
            self._panel_z_zewnatrz(p, plan, self.nazwa_rzutu)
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
        for poczatek in NA_PANELU if nr == "przod" else ():
            for k in (k for k in plan.ksztalty if k.czesc.startswith(poczatek) and k.dzialanie == DODAJ):
                if poczatek == "oprawa":
                    self._ramka_ekranu(p, plan, k)
                else:
                    self._kontury(p, [k], BARWY_CZESCI.get(poczatek, "zaglebienie"))
        if przed_panelem:
            self._uchwyty(p, plan, Z_BOKU)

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
