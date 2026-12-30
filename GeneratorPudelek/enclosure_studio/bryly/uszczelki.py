"""Bryły uszczelek TPU: obwodowa z planu obudowy oraz niezależna z wymiarów lub szkicu.

Każda leży na stole płaskim spodem i nie ma nawisów ponad 45°, bo podpory
z TPU odrywają się razem z powierzchnią, która ma uszczelniać.
"""

import math

import Part

from ..rdzen.uszczelka import GRZBIET_DASZKA, PODSTAWA_DASZKA
from ..rdzen.uszczelka_zlacza import Ramka
from .prymitywy import BLAD_JADRA, BladBryly, W, drut_prostokata, oczysc, polozenie, slup_prostokata, utrwal_polozenie
from enclosure_studio.jezyk import T

ODSTEP_NA_STOLE = 4.0


def _profil(rodzaj, szer, wys, punkt, styczna):
    """Przekrój prostopadły do ścieżki, spodem na z = punkt.z."""
    w_bok = styczna.cross(W(0, 0, 1)).normalize()
    a, b = szer / 2, wys / 2
    if rodzaj == "daszkowy":
        grzbiet, bok = a * GRZBIET_DASZKA, wys * PODSTAWA_DASZKA
        rogi = [punkt + w_bok * x + W(0, 0, z) for x, z in ((-a, 0), (a, 0), (a, bok), (grzbiet, wys), (-grzbiet, wys), (-a, bok))]
        return Part.makePolygon(rogi + rogi[:1])
    # Od miejsca, w którym łuk schodzi poniżej 45°, prowadzi do stołu prosta stopka. Dokłada 1–3% pola.
    s = math.hypot(a, b)
    na_luku = [punkt + w_bok * (x * a * a / s) + W(0, 0, b - b * b / s) for x in (1, -1)]
    stopka = [punkt + w_bok * (x * (s - b)) for x in (1, -1)]
    luk = _luk_elipsy(punkt + W(0, 0, b), w_bok, a, b, math.atan2(-b, a))
    return Part.Wire([luk, Part.makeLine(na_luku[1], stopka[1]), Part.makeLine(stopka[1], stopka[0]), Part.makeLine(stopka[0], na_luku[0])])


def _luk_elipsy(srodek, w_bok, a, b, od):
    """Łuk przez górę elipsy między kątami `od` i 180° − `od`, liczonymi od osi `w_bok` ku górze."""
    normalna = w_bok.cross(W(0, 0, 1))
    if abs(a - b) < 1e-6:
        punkty = [srodek + w_bok * (a * math.cos(t)) + W(0, 0, a * math.sin(t)) for t in (od, math.pi / 2, math.pi - od)]
        return Part.Arc(*punkty).toShape()
    if a > b:
        return Part.ArcOfEllipse(Part.Ellipse(srodek + w_bok * a, srodek + W(0, 0, b), srodek), od, math.pi - od).toShape()
    # Oś wielka stoi pionowo, więc kąty liczy się od góry; płaszczyznę wyznacza ta sama normalna.
    elipsa = Part.Ellipse(srodek + W(0, 0, b), srodek - w_bok * a, srodek)
    assert elipsa.Axis.dot(normalna) > 0
    return Part.ArcOfEllipse(elipsa, od - math.pi / 2, math.pi / 2 - od).toShape()


def wzdluz_drutu(drut, rodzaj, szer, wys):
    """Uszczelka o osi w podanym zamkniętym, płaskim drucie leżącym w płaszczyźnie XY."""
    if not drut.isClosed():
        raise BladBryly(T("oś uszczelki musi być zamkniętym konturem"))
    if rodzaj in ("prostokatny", "plaski"):
        return oczysc(_pas(drut, szer).extrude(W(0, 0, wys)), "uszczelka")
    if rodzaj == "okragly":
        wys = szer
    krawedz = _prosta_krawedz(drut)
    t = (krawedz.FirstParameter + krawedz.LastParameter) / 2
    profil = _profil(rodzaj, szer, wys, krawedz.valueAt(t), krawedz.tangentAt(t))
    s = _od_srodka(drut, krawedz, t).makePipeShell([profil], True, False)
    return oczysc(s if s.ShapeType == "Solid" else Part.Solid(s), "uszczelka")


def odcinek(rodzaj, szer, wys, dl):
    """Prosty kawałek uszczelki do próbnika, leżący na z = 0 wzdłuż osi Y."""
    if rodzaj in ("prostokatny", "plaski"):
        return Part.makeBox(szer, dl, wys)
    return Part.Face(_profil(rodzaj, szer, szer if rodzaj == "okragly" else wys, W(szer / 2, 0, 0), W(0, 1, 0))).extrude(W(0, dl, 0))


def _pas(drut, szer):
    """Płaski pas o stałej szerokości; naroża zewnętrzne zaokrąglone, jak przy rowku frezowanym."""
    lico = Part.Face(drut)
    try:
        zewn, wewn = lico.makeOffset2D(szer / 2), lico.makeOffset2D(-szer / 2)
    except BLAD_JADRA as blad:
        raise BladBryly(T("kontur jest zbyt ciasny na uszczelkę tej szerokości")) from blad
    pas = zewn.cut(wewn)
    if pas.isNull() or not pas.Faces:
        raise BladBryly(T("kontur jest zbyt ciasny na uszczelkę tej szerokości"))
    return Part.makeCompound(pas.Faces) if len(pas.Faces) > 1 else pas.Faces[0]


def _prosta_krawedz(drut):
    proste = [e for e in drut.Edges if isinstance(e.Curve, Part.Line)]
    return max(proste or drut.Edges, key=lambda e: e.Length)


def _od_srodka(drut, krawedz, t):
    """Zaczyna ścieżkę w środku prostego odcinka, żeby szew wyciągnięcia nie wypadł w narożu."""
    kolejne = [e for e in Part.sortEdges(drut.Edges)[0]]
    n = next(i for i, e in enumerate(kolejne) if e.isSame(krawedz) or e.CenterOfMass.isEqual(krawedz.CenterOfMass, 1e-6))
    e = kolejne[n]
    polowy = e.split((e.FirstParameter + e.LastParameter) / 2).Edges
    if e.Orientation == "Reversed":
        polowy = polowy[::-1]
    return Part.Wire(Part.sortEdges([polowy[1]] + kolejne[n + 1:] + kolejne[:n] + [polowy[0]])[0])


def prostokatna(x0, y0, x1, y1, r, rodzaj, szer, wys, z=0.0):
    """Uszczelka po zaokrąglonym prostokącie; przekroje proste liczymy wprost, bez odsuwania konturu."""
    if rodzaj in ("prostokatny", "plaski"):
        d = szer / 2
        zewn = Part.Face(drut_prostokata(x0 - d, y0 - d, x1 + d, y1 + d, r + d, z)).extrude(W(0, 0, wys))
        wewn = Part.Face(drut_prostokata(x0 + d, y0 + d, x1 - d, y1 - d, max(r - d, 0), z - 1)).extrude(W(0, 0, wys + 2))
        return oczysc(zewn.cut(wewn), "uszczelka")
    if rodzaj == "daszkowy":
        return _prostokatna_daszkowa(x0, y0, x1, y1, r, szer, wys, z)
    s = wzdluz_drutu(drut_prostokata(x0, y0, x1, y1, max(r, szer), 0), rodzaj, szer, wys)
    s.translate(W(0, 0, z))
    return s


def _prostokatna_daszkowa(x0, y0, x1, y1, r, szer, wys, z):
    """Podstawa z prostymi bokami i grzbiet zwężony ku górze; naroża są dokładnymi stożkami."""
    d, g, bok = szer / 2, szer / 2 * GRZBIET_DASZKA, wys * PODSTAWA_DASZKA

    def drut(o, h):
        return drut_prostokata(x0 - o, y0 - o, x1 + o, y1 + o, max(r + o, 0.0), z + h)

    zewn = Part.makeLoft([drut(d, 0), drut(d, bok), drut(g, wys)], True, True)
    # Narzędzie wewnętrzne wychodzi ponad grzbiet po tym samym skosie, żeby nie dzielić z nim ściany.
    skos = (d - g) / (wys - bok)
    wewn = Part.makeLoft([drut(-d, -1), drut(-d, bok), drut(-g + skos * 0.5, wys + 0.5)], True, True)
    return oczysc(zewn.cut(wewn), "uszczelka")


def obwodowa(plan, os_uszczelki):
    """Uszczelka w stanie swobodnym, ułożona na dnie rowka."""
    p = plan.p
    x0, y0, x1, y1, r = os_uszczelki
    r = max(r, p["promien"] - p["sciana"] + plan.os_rowka)
    z = plan.wnetrze.h - plan.szczelina - plan.ocena_uszczelki.rowek.glebokosc
    q = plan.ocena_uszczelki.przekroj
    return prostokatna(x0, y0, x1, y1, r, q.rodzaj, q.szer, q.wys, z)


def szybki(oprawa, uklad):
    """Uszczelka pod szybkę dociskaną ramką, ułożona na dnie rowka w pokrywie."""
    d = oprawa.os_uszczelki
    x0, y0, x1, y1 = oprawa.prostokat(d)
    s = prostokatna(x0, y0, x1, y1, oprawa.promien(d), oprawa.uszczelka.rodzaj, oprawa.uszczelka.szer, oprawa.uszczelka.wys, oprawa.siedzisko - oprawa.rowek.glebokosc)
    s.Placement = polozenie(uklad)
    return utrwal_polozenie(s)


def pierscienie(q, sztuk=1):
    """Pierścienie albo ramki pod złącza panelowe, ułożone na stole w siatce."""
    if q.szerokosc <= 0.4:
        raise BladBryly(T("średnica zewnętrzna musi być większa od wewnętrznej o co najmniej 0,8 mm"))
    wzor = _ramka(q) if isinstance(q, Ramka) else Part.makeCylinder(q.zew / 2, q.gr).cut(Part.makeCylinder(q.wew / 2, q.gr + 2, W(0, 0, -1)))
    b = wzor.BoundBox
    w_rzedzie, wynik = math.ceil(math.sqrt(sztuk)), []
    for i in range(sztuk):
        s = wzor.copy()
        s.translate(W((b.XLength + ODSTEP_NA_STOLE) * (i % w_rzedzie), (b.YLength + ODSTEP_NA_STOLE) * (i // w_rzedzie), 0))
        wynik.append(s)
    return wynik[0] if sztuk == 1 else Part.makeCompound(wynik)


def _ramka(q):
    x, y = q.szer / 2, q.wys / 2
    zewn = slup_prostokata(-x - q.pas, -y - q.pas, x + q.pas, y + q.pas, q.r + q.pas, 0, q.gr)
    return oczysc(zewn.cut(slup_prostokata(-x, -y, x, y, q.r, -1, q.gr + 1)), "uszczelka")


def rowek_narzedzie(drut, szer, gleb):
    """Bryła do wycięcia rowka w dowolnym modelu użytkownika."""
    s = _pas(drut, szer).extrude(W(0, 0, gleb))
    return oczysc(s, "rowek")
