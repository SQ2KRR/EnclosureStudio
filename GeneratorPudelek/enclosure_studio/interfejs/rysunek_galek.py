"""Gałki na planszy: te na osiach i te luzem, razem z podpowiedzią, na którą oś właśnie trafiają."""

import dataclasses
import math

from ..rdzen import galka, galki, palety, pietra
from ..rdzen.ksztalty import DODAJ
from ..rdzen.przestrzen import SWIAT, Uklad, iloczyn
from .qt import Qt, QtCore, QtGui
from enclosure_studio.jezyk import T

KOLEJNOSC = ("kolnierz_galki", "swiecace_luki", "opona", "galka", "swiecacy_znak", "wskaznik", "korbka")      # od najniższej, bo późniejsze zasłania wcześniejsze
NA_OSI, LUZEM, CIAGNIETA = 110, 255, 170      # krycie: spod założonej gałki ma być widać element, który się przesuwa
CEL = 11.0                   # promień znacznika osi na ekranie


class RysunekGalek:
    """Metody dokładane do planszy; korzystają z jej skali, rzutu i stylu."""

    # ---- układy

    @property
    def uklad_planszy(self):
        """Ze współrzędnych tego, co widać na planszy, do całej obudowy."""
        s = self.sesja
        if s.cala_szafka or not s.pietrowa or not s.calosc:
            return SWIAT
        if s.pietro in pietra.PANELE:
            return s.calosc.szafka.panele[s.pietro].uklad
        return Uklad(przesuniecie=tuple(s.calosc.szafka.pietra[s.pietro - 1].przesuniecie))

    def galki_luzem(self):
        """{gałka: kształty} tych, które należą do oglądanej ścianki, we współrzędnych planszy."""
        s, v = self.sesja, _odwrotny(self.uklad_planszy)
        if not s.calosc:
            return {}
        jedna = s.radiowa and not s.cala_szafka
        return {i: [dataclasses.replace(k, uklad=v.zloz(k.uklad)) for k in ksztalty] for i, ksztalty in s.calosc.luzem.items()
                if not jedna or galki.panel(s.projekt, galki.znajdz(s.projekt, i) or {}) == s.pietro}

    def osie_planszy(self):
        return galki.osie(self.sesja.plan_planszy) if self.sesja.plan_planszy else []

    def siedzenie(self, k):
        """Punkt na osi, w którym wypada środek założonej gałki."""
        return k.uklad.punkt((0.0, 0.0, (k.z0 + k.z1) / 2))

    def galka_pod(self, q):
        """Gałka luzem pod kursorem; ostatnia leży na wierzchu."""
        if self.nazwa_rzutu == "izo" or not self.warstwy["galki"]:
            return None
        return next((i for i, ksztalty in reversed(list(self.galki_luzem().items())) if any(self._sciezka_ksztaltu(k).contains(q) for k in ksztalty if k.dzialanie == DODAJ)), None)

    # ---- rysowanie

    def _rysuj_galki(self, p, plan):
        """Gałki na osiach: półprzezroczyste i bez zmiany tego, co da się chwycić, bo ciągnie się za element."""
        if not self.warstwy["galki"]:
            return
        zalozone = [k for k in plan.ksztalty if k.dzialanie == DODAJ and k.wlasciciel in plan.umieszczone and k.wlasciciel not in plan.luzem]
        self._czesci_galki(p, zalozone, 255 if self.lico else NA_OSI)
        for ident in dict.fromkeys(k.wlasciciel for k in zalozone if k.czesc.startswith("galka_")):
            u = plan.umieszczone[ident]      # podpis elementu wraca na wierzch, bo zakryła go gałka
            self._podpis_elementu(p, u, self._sylwetka(u).boundingRect(), ident in self.sesja.zaznaczenie)

    def _rysuj_galki_luzem(self, p):
        if not self.warstwy["galki"]:
            return
        ciagnieta = self.gest if self.gest and self.gest["rodzaj"] == "galka" and self.gest["ruszony"] else None
        for ident, ksztalty in self.galki_luzem().items():
            if ciagnieta and ident == ciagnieta["galka"]:
                continue
            self._rysuj_luzna(p, ident, ksztalty)
        if ciagnieta:
            self._rysuj_luzna(p, ciagnieta["galka"], ciagnieta["ksztalty"], CIAGNIETA)
            self._rysuj_osie(p, ciagnieta["cel"])      # na wierzchu, bo duża gałka zasłoniłaby oś, w którą się celuje

    def _rysuj_luzna(self, p, ident, ksztalty, krycie=LUZEM):
        self._czesci_galki(p, ksztalty, krycie)
        zarys = QtGui.QPainterPath()
        for k in (k for k in ksztalty if k.dzialanie == DODAJ):
            zarys = zarys.united(self._sciezka_ksztaltu(k))
        zaznaczona = ident in self.sesja.zaznaczenie
        if zaznaczona:
            p.setPen(QtGui.QPen(self.styl["akcent"], 2.4))
            p.setBrush(Qt.NoBrush)
            p.drawPath(zarys.simplified())
        g = galki.znajdz(self.sesja.projekt, ident)
        if g:
            self._tabliczka(p, T("Gałka {0}").format(g["nazwa"]), zarys.boundingRect(), zaznaczona)

    def _tabliczka(self, p, tekst, ramka, zaznaczona):
        """Podpis pod gałką, żeby nie zasłaniał jej czoła."""
        p.setFont(self.styl.pismo(8.5, grube=True))
        m = p.fontMetrics()
        szer = m.horizontalAdvance(tekst) + 10
        pole = QtCore.QRectF(ramka.center().x() - szer / 2, ramka.bottom() + 4, szer, m.height() + 3)
        p.setPen(Qt.NoPen)
        p.setBrush(self.styl["akcent"] if zaznaczona else self.styl.polprzezroczysta("powierzchnia", 215))
        p.drawRoundedRect(pole, 3, 3)
        p.setPen(self.styl["na_akcencie" if zaznaczona else "tekst"])
        p.drawText(pole, int(Qt.AlignCenter), tekst)

    def _czesci_galki(self, p, ksztalty, krycie):
        for rodzaj in KOLEJNOSC:
            for k in (k for k in ksztalty if k.dzialanie == DODAJ and k.czesc.startswith(rodzaj + "_")):
                p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
                barwa = QtGui.QColor.fromRgbF(*palety.barwa(k.czesc, self.sesja.projekt["parametry"]["barwy"]))      # te same kolory co na modelu
                barwa.setAlpha(krycie)
                p.setBrush(barwa)
                p.drawPath(self._sciezka_ksztaltu(k))
                if k.rodzaj == "galka":
                    self._czolo_galki(p, k)

    def _czolo_galki(self, p, k):
        """Brzeg czoła, wskaźnik i dołek na palec: po nich poznaje się gałkę i widać, w którą stronę patrzy."""
        if iloczyn(k.uklad.wektor((0, 0, 1)), self.rzut.ku_widzowi) < 0.99:
            return
        g = k.dane[0]
        u, na_ekran = g.u, lambda x, y: self.rzutuj(k.uklad.punkt((x, y, g.gora)))
        p.setBrush(Qt.NoBrush)
        r = max(g.r_gora - max(u["krawedz"], 0.6), 1.0) * self.skala
        if u["ksztalt"] in ("walec", "stozek", "stopien"):
            p.drawEllipse(na_ekran(0, 0), r, r)
        if u["wskaznik"] != "brak":
            p.setPen(QtGui.QPen(self.styl["tekst"], max(1.2 * self.skala, 2), Qt.SolidLine, Qt.FlatCap))
            p.drawLine(na_ekran(0, g.r_gora * 0.4), na_ekran(0, g.r_gora * 0.95))
        if g.palec:
            a = galka.kat_palca(g)
            p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
            p.setBrush(QtGui.QColor(0, 0, 0, 40))
            p.drawEllipse(na_ekran(g.palec[0] * math.cos(a), g.palec[0] * math.sin(a)), g.palec[1] * self.skala, g.palec[1] * self.skala)

    def _rysuj_osie(self, p, cel):
        """Podczas przeciągania widać wszystkie osie, a ta, na którą gałka trafi po puszczeniu, jest wypełniona."""
        for k in self.osie_planszy():
            q, trafiona = self.rzutuj(self.siedzenie(k)), cel is not None and k.wlasciciel == cel.wlasciciel
            p.setPen(QtGui.QPen(self.styl["akcent"], 3 if trafiona else 1.6, Qt.SolidLine if trafiona else Qt.DashLine))
            p.setBrush(self.styl.polprzezroczysta("akcent", 110 if trafiona else 30))
            p.drawEllipse(q, CEL, CEL)
            p.drawLine(q - QtCore.QPointF(CEL + 5, 0), q + QtCore.QPointF(CEL + 5, 0))
            p.drawLine(q - QtCore.QPointF(0, CEL + 5), q + QtCore.QPointF(0, CEL + 5))


def _odwrotny(v):
    obrot = tuple(tuple(v.obrot[j][i] for j in range(3)) for i in range(3))
    return Uklad(obrot, tuple(-a for a in Uklad(obrot).wektor(v.przesuniecie)))
