"""Rysunek całej szafki na planszy: korpus, prowadnice, szuflady z zawartością i czoła."""

from ..rdzen import pietra, przewody as prz, szuflada
from ..rdzen.ksztalty import DODAJ, OTWOR, PODCIECIE, pudlo
from ..rdzen.przestrzen import iloczyn
from ..rdzen.szafka_korpus import CZESC_POKRYWY, CZESC_TYLU, POKRYWA, SKORUPA
from .qt import Qt, QtCore, QtGui
from enclosure_studio.jezyk import T

P, PF = QtCore.QPointF, QtGui.QPolygonF
PRZEWOD = "#C9544C"
PRZOD = szuflada.CZOLO, szuflada.UCHWYT, POKRYWA
NIEWIDOCZNE_Z_PRZODU = (szuflada.OBNIZENIE, szuflada.TOR, szuflada.NAPIS)


class RysunekSzafki:
    """Metody dokładane do planszy; korzystają z jej skali, rzutu i stylu."""

    def _rysuj_szafke(self, p, plan):
        """Prześwietlenie: widać zawartość wszystkich szuflad, a od strony czół same czoła z uchwytami i numerami."""
        for dzialanie, barwa in ((DODAJ, "scianka"), (PODCIECIE, "wnetrze")):
            p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1.2))
            p.setBrush(self.styl[barwa])
            for k in plan.ksztalty:
                if k.wlasciciel == SKORUPA and k.dzialanie == dzialanie:
                    p.drawPath(self._sciezka_ksztaltu(k))
        self._ksztalty_szafki(p, [k for k in plan.ksztalty if k.czesc in ("korpus", CZESC_TYLU) and k.dzialanie == DODAJ and k.wlasciciel != SKORUPA], "scianka")
        for q in plan.szafka.pietra:
            self._skrzynka(p, plan, q)
        for u in self._od_najdalszego(plan):
            self._rysuj_element(p, u)
        self._przewody_szafki(p, plan)
        self._ksztalty_szafki(p, [k for k in plan.ksztalty if k.opis in PRZOD and k.dzialanie == DODAJ], "zaglebienie")
        if self._widac_czola(plan):
            self._wyciecia_czol(p, plan)
        for q in plan.szafka.pietra:
            self._podpis_pietra(p, plan, q)
        if self.warstwy["wymiary"]:
            self._rysuj_wymiary(p, plan)

    def _widac_czola(self, plan):
        return iloczyn(self.rzut.ku_widzowi, pietra.obrot(plan.projekt).wektor((0, -1, 0))) > 0.99

    def _ksztalty_szafki(self, p, ksztalty, barwa):
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
        p.setBrush(self.styl[barwa])
        for k in ksztalty:
            if not k.rozszerzenie:      # faza czoła ma ten sam zarys co samo czoło
                p.drawPath(self._sciezka_ksztaltu(k))

    def _naroza_skrzynki(self, plan, q, gora=None):
        """Obrys szuflady we współrzędnych złożonej szafki."""
        v = pietra.obrot(plan.projekt)
        return [v.punkt((x, y, q.z + z)) for x in (0.0, q.szer) for y in (0.0 if plan.szafka.wspolna else -q.scianka, q.gl) for z in (0.0, q.wys_skrzynki if gora is None else gora)]

    def _skrzynka(self, p, plan, q):
        wybrana = q.nr == self.sesja.pietro
        p.setPen(QtGui.QPen(self.styl["akcent" if wybrana else "tekst_drugi"], 1.6 if wybrana else 1))
        p.setBrush(self.styl.polprzezroczysta("scianka", 90))
        niski = max(szuflada.wys_boku(q, b) for b in ("x-", "x+", "y+"))
        p.drawPolygon(self._wielokat(self._naroza_skrzynki(plan, q, niski)))

    def _przewody_szafki(self, p, plan):
        if not self.warstwy["przewody"]:
            return
        for k in plan.projekt["przewody"]:
            punkty = prz.trasa(k, plan.umieszczone)
            if punkty:
                p.setPen(QtGui.QPen(QtGui.QColor(PRZEWOD), max(k["srednica"] * self.skala, 2), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(Qt.NoBrush)
                p.drawPolyline(PF([self.rzutuj(a) for a in punkty]))

    def _wyciecia_czol(self, p, plan):
        """Otwory przycięte do własnego czoła, bo wycięcie na palec jest kołem sięgającym ponad nie."""
        p.setPen(QtGui.QPen(self.styl["tekst_drugi"], 1))
        p.setBrush(self.styl["powierzchnia"])
        czola = {k.czesc: self._sciezka_ksztaltu(k).boundingRect() for k in plan.ksztalty if k.opis in (szuflada.CZOLO, POKRYWA) and not k.rozszerzenie}
        if plan.szafka.wspolna:
            czola.update({f"szuflada_{q.nr}": czola[CZESC_POKRYWY] for q in plan.szafka.pietra})
        for k in plan.ksztalty:
            if k.dzialanie == OTWOR and k.czesc in czola and k.opis not in NIEWIDOCZNE_Z_PRZODU and self._przechodzi_przez_czolo(plan, k):
                p.save()
                p.setClipRect(czola[k.czesc])
                p.drawPath(self._sciezka_ksztaltu(k))
                p.restore()
        if plan.szafka.wspolna:
            self._granice_pieter(p, plan)
        for k in plan.ksztalty:
            if k.opis == szuflada.NAPIS:
                self._rysuj_tekst(p, self._wielokat_bryly(k.bryla()).boundingRect(), k.dane[4], k.dane[3], self.styl["tekst"])

    def _granice_pieter(self, p, plan):
        """Wspólna pokrywa zasłania szuflady, więc przerywana linia pokazuje, gdzie kończy się jedna, a zaczyna druga."""
        v, (x0, x1) = pietra.obrot(plan.projekt), plan.szafka.obrys_x
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1, Qt.DashLine))
        for q in plan.szafka.pietra[1:]:
            z = q.z - plan.szafka.polka / 2
            p.drawLine(self.rzutuj(v.punkt((x0, 0.0, z))), self.rzutuj(v.punkt((x1, 0.0, z))))

    @staticmethod
    def _przechodzi_przez_czolo(plan, k):
        v = pietra.obrot(plan.projekt)
        y = [v.odwrotnie(n)[1] for n in k.bryla().naroza()]
        return min(y) < -0.3 and max(y) > -0.3

    def _podpis_pietra(self, p, plan, q):
        """Numer i nazwa obok szafki, bo z boku i z góry czół nie widać."""
        if self.rzut.osie == (0, 1):
            return      # w widoku z góry piętra leżą jedno na drugim
        ramka = self._wielokat(self._naroza_skrzynki(plan, q)).boundingRect()
        x1 = max(self.rzutuj(n).x() for n in ((plan.obrys_zewnetrzny[0], plan.obrys_zewnetrzny[1], 0), (plan.obrys_zewnetrzny[2], plan.obrys_zewnetrzny[3], 0)))
        p.setPen(self.styl["akcent" if q.nr == self.sesja.pietro else "tekst_drugi"])
        p.setFont(self.styl.pismo(8.5, grube=q.nr == self.sesja.pietro))
        p.drawText(QtCore.QRectF(x1 + 10, ramka.top(), 220, ramka.height()), int(Qt.AlignLeft | Qt.AlignVCenter), pietra.opis(plan.projekt, q.nr))

    def pietro_pod(self, q):
        """Numer piętra pod kursorem w widoku całej szafki; liczy się cała szerokość szafki, nie tylko sama szuflada."""
        plan = self.sesja.plan_planszy
        if not plan or not plan.szafka or not self.rzut.osie:
            return None
        if plan.szafka.radio:
            return self._sciana_pod(q, plan)
        if self.rzut.osie == (0, 1):
            return len(plan.szafka.pietra)
        for s in plan.szafka.pietra:
            od, do = (self.rzutuj((0, 0, z)).y() for z in (s.z, s.z + s.wys + plan.szafka.polka))
            if do <= q.y() < od:
                return s.nr
        return None

    # ---------------------------------------------------------------- szkic 3D

    def _rysuj_szafke_izo(self, p, plan):
        sciany = []
        for u in plan.umieszczone.values():
            for b in u.sztywne():
                sciany += self._sciany_bryly(b, QtGui.QColor(b.barwa), 255)
        for q in plan.szafka.pietra:
            # Skrzynka szuflady nie ma własnego kształtu w planie, a bez dna płytki wisiałyby w powietrzu.
            dno = pudlo("", DODAJ, 0.0, 0.0, q.szer, q.gl, q.z, q.z + q.dno, pietra.obrot(plan.projekt))
            sciany += self._sciany_bryly(dno.bryla(), self.styl["scianka"], 255)
        for k in plan.ksztalty:
            if k.dzialanie == DODAJ and k.wlasciciel != SKORUPA and k.czesc != CZESC_TYLU and not k.rozszerzenie:
                czolo = k.opis in PRZOD
                sciany += self._sciany_bryly(k.bryla(), self.styl.lico if czolo else self.styl["scianka"], 200 if czolo else 255)
        self._rysuj_sciany(p, sciany)
        p.setPen(QtGui.QPen(self.styl["akcent"], 1.2))
        p.setBrush(self.styl.polprzezroczysta("scianka", 28))
        for k in plan.ksztalty:
            if k.wlasciciel == SKORUPA and k.dzialanie == DODAJ:
                p.drawPolygon(self._wielokat_bryly(k.bryla()))
