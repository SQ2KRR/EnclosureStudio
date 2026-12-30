"""Rysunek obudowy rurowej na planszy: rura, dekielki, szuflada i pola na boku."""

import math

from ..rdzen.dekielek import KONCE, SRUBOWE
from ..rdzen.ksztalty import DODAJ, OTWOR
from .qt import Qt, QtCore, QtGui
from enclosure_studio.jezyk import T

P = QtCore.QPointF
WNETRZE = ("szuflada", "sanki_", "dystans_", "tulejki_")
SZYNY = (T("szyna szuflady"), T("szyna płytki"), T("półka szyny"), T("żebro ustalające"))
NA_BOKU = (T("pole na boku"), T("opór dekielka"), T("kołnierz rury"))


class RysunekRury:
    """Metody dokładane do planszy; korzystają z jej skali, rzutu i stylu."""

    def _rysuj_rure(self, p, plan):
        """Przekrój wzdłuż rury albo jej okrągły widok od końca."""
        zewn, wewn = self._obrys_rury(plan)
        p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1.2))
        p.setBrush(self.styl["scianka"])
        for s in self._dekielki(plan):
            p.drawPath(s)
        for k in plan.ksztalty:
            if k.dzialanie == DODAJ and (k.opis in NA_BOKU or k.czesc.startswith("uchwyt")):
                p.drawPath(self._sciezka_ksztaltu(k))
        p.drawPath(zewn)
        p.fillPath(wewn, self.styl["wnetrze"])
        p.setBrush(Qt.NoBrush)
        p.drawPath(wewn)

    def _obrys_rury(self, plan):
        rura = plan.rura
        x0, x1 = rura.czolo("x-"), rura.czolo("x+")
        if self.rzut.osie == (1, 2):
            srodek = self.rzutuj((0, rura.y, rura.z))
            return self._kolo(srodek, rura.rz), self._kolo(srodek, rura.r)
        return self._pas(rura, x0, x1, rura.rz), self._pas(rura, rura.x0, rura.x1, rura.r)

    def _kolo(self, srodek, r):
        s = QtGui.QPainterPath()
        s.addEllipse(srodek, r * self.skala, r * self.skala)
        return s

    def _pas(self, rura, x0, x1, r):
        """Prostokąt widoku z boku: odcinek rury o podanym promieniu."""
        a = self.rzutuj((x0, rura.y - r, rura.z - r))
        b = self.rzutuj((x1, rura.y + r, rura.z + r))
        s = QtGui.QPainterPath()
        s.addRect(QtCore.QRectF(a, b).normalized())
        return s

    def _dekielki(self, plan):
        rura = plan.rura
        if self.rzut.osie == (1, 2):
            # W widoku od końca widać tylko dekielek bliższy patrzącemu.
            blizszy = rura.dekielki["x+" if self.rzut.ku_widzowi[0] > 0 else "x-"]
            return [self._kolo(self.rzutuj((0, rura.y, rura.z)), blizszy.r_najwiekszy)]
        wynik = []
        for koniec, d in rura.dekielki.items():
            znak, czolo = (1 if koniec == "x+" else -1), rura.czolo(koniec)
            dol = 0.0 if d.rodzaj in SRUBOWE else -d.dl_gwintu - 1.0
            if d.dodatkowa_dl:
                baza = d.tk + d.grubosc
                koniec = baza + (d.dl_stozka if d.rodzaj != "kopula" else d.rz)
                # W rzucie bocznym oba przekroje promieniowe są identyczne.
                if d.rodzaj == "kopula":
                    punkty = [(0, -d.rz)] + [(baza + d.rz * math.cos(a), d.rz * math.sin(a)) for a in (math.pi*(i/24-.5) for i in range(25))] + [(0, d.rz)]
                else:
                    r = d.r_nosa
                    punkty = [(0, -d.rz), (baza, -d.rz), (koniec, -r), (d.lico, -r),
                               (d.lico, r), (koniec, r), (baza, d.rz), (0, d.rz)]
                sciezka = QtGui.QPainterPath()
                for i, (a, r) in enumerate(punkty):
                    v = self.rzutuj((czolo + znak * a, rura.y + r, rura.z + r))
                    (sciezka.moveTo if i == 0 else sciezka.lineTo)(v)
                sciezka.closeSubpath()
                wynik.append(sciezka)
            else:
                wynik.append(self._pas(rura, *sorted((czolo + znak * dol, czolo + znak * d.lico)), d.r_najwiekszy))
        return wynik

    def _rysuj_wnetrze_rury(self, p, plan):
        """Szuflada i szyny pod elementami; słupki i zaczepy razem z nimi."""
        ksztalty = [k for k in plan.ksztalty if k.dzialanie == DODAJ and (k.czesc.startswith(WNETRZE) or k.opis in SZYNY)]
        kolejnosc = {"szuflada": 0, "sanki": 0}
        for k in sorted(ksztalty, key=lambda k: kolejnosc.get(k.opis, 1)):
            plyta = k.opis in kolejnosc
            p.setPen(QtGui.QPen(self.styl["tekst_trzeci"], 1))
            p.setBrush(self.styl.polprzezroczysta("scianka", 110 if plyta else 200))
            p.drawPath(self._sciezka_ksztaltu(k))
        p.setBrush(self.styl["wnetrze"])
        for k in plan.ksztalty:
            if k.opis == "wcięcie szuflady" and self.rzut.osie == (0, 1):
                p.drawPath(self._sciezka_ksztaltu(k))

    def _rysuj_otwory_rury(self, p, plan):
        """Otwory przycięte do grubości ścianki i dekielków, żeby było widać, gdzie przechodzą."""
        zewn, wewn = self._obrys_rury(plan)
        material = zewn.subtracted(wewn)
        for s in self._dekielki(plan) + [self._sciezka_ksztaltu(k) for k in plan.ksztalty if k.opis == "pole na boku"]:
            material = material.united(s.subtracted(wewn))
        czesci = {"korpus"} | {f"dekielek_{n}" for n in KONCE.values()}
        p.setPen(QtGui.QPen(self.styl["akcent"], 1))
        p.setBrush(self.styl["powierzchnia"])
        for k in plan.ksztalty:
            if k.dzialanie != OTWOR or k.czesc not in czesci or not k.wlasciciel or k.opis == "wybranie pola":
                continue
            os = k.uklad.wektor((0, 0, 1))
            zwrot = sum(a * b for a, b in zip(os, self.rzut.ku_widzowi))
            if zwrot > -0.99:
                s = self._sciezka_ksztaltu(k)
                p.drawPath(s if zwrot > 0.99 else s.intersected(material))

    def _rysuj_rure_z_zewnatrz(self, p, plan):
        """Warstwa „Pokrywa” w rurze pokazuje ją zamkniętą: pola, otwory i napis na boku."""
        zewn, _ = self._obrys_rury(plan)
        p.setPen(QtGui.QPen(self.styl["tekst"], 1.4))
        p.setBrush(self.styl.lico)
        for s in [zewn, *self._dekielki(plan)]:
            p.drawPath(s)
        if self.rzut.osie == (1, 2):
            self._rysuj_otwory_rury(p, plan)
            return
        ku = self.rzut.ku_widzowi
        for k in plan.ksztalty:
            if k.opis not in ("pole na boku",) and not (k.czesc == "korpus" and k.dzialanie == OTWOR and k.wlasciciel and k.opis != "wybranie pola"):
                continue
            os = k.uklad.wektor((0, 1, 0)) if k.opis == "pole na boku" else k.uklad.wektor((0, 0, 1))
            if sum(a * b for a, b in zip(os, ku)) < 0.99:
                continue
            p.setBrush(self.styl.lico.darker(108) if k.dzialanie == DODAJ else self.styl["zaglebienie"])
            p.drawPath(self._sciezka_ksztaltu(k))

    def _rysuj_rure_izo(self, p, plan):
        """Obrys rury na szkicu 3D: dwa okręgi i dwie krawędzie."""
        rura, (x0, x1) = plan.rura, plan.rura.zakres_x
        p.setBrush(self.styl.polprzezroczysta("scianka", 28))
        p.setPen(QtGui.QPen(self.styl["akcent"], 1.2))
        kolka = [[(x, rura.y + rura.rz * math.cos(t * math.pi / 24), rura.z + rura.rz * math.sin(t * math.pi / 24)) for t in range(48)] for x in (x0, x1)]
        p.drawPolygon(self._wielokat(kolka[0] + kolka[1]))
        for kolo in kolka:
            p.drawPolygon(QtGui.QPolygonF([self.rzutuj(q) for q in kolo]))
