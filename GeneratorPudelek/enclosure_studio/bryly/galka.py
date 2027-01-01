"""Bryła gałki z wymiarów policzonych w `rdzen.galka`: obrót przekroju, bok, komory, oś, wskaźnik i skala."""

import math

import numpy as np
import Part

from ..rdzen import galka as opis
from ..rdzen.ksztalty import DODAJ
from . import napisy
from .prymitywy import W, grupy, oczysc, otoczka_okregow, otwory, polacz

LUZ_WKLADKI, GL_SWIATLA = 0.1, 2.0
PONAD = 1.0          # narzędzia wycinające wychodzą poza bryłę, żeby ściany się nie pokrywały


def zbuduj(g):
    u = g.u
    s = _korpus(g)
    if u["ksztalt"] == "stopien":
        s = s.fuse(_kolnierz(g))
    wyciecia = [_os(g)] + _komory(g) + _sruba(g) + _palec(g) + _skala(g)
    if u["ksztalt"] != "gwiazda" and opis.wciecia(g):
        wyciecia += _wciecia(g, *opis.wciecia(g))
    if g.opona:
        wyciecia.append(_rowek_opony(g))
    if u["swiatlo"] != "brak":
        wyciecia += _kanal_swiatla(g, 0.0)
    if u["wskaznik"] != "brak" and u["swiatlo"] != "kreska":
        wyciecia += _wskaznik(g)
    s = s.cut(wyciecia)
    if u["mocowanie"] == "zeberka":
        s = s.fuse(_zeberka(g))
    return s


def czesci(ksztalty):
    """{nazwa części: bryła} samodzielnej gałki; ta sama droga co w obudowie."""
    wynik = {}
    for nazwa in dict.fromkeys(k.czesc for k in ksztalty):
        swoje = [k for k in ksztalty if k.czesc == nazwa]
        s, wyciecia = polacz(grupy([k for k in swoje if k.dzialanie == DODAJ])), otwory(swoje)
        wynik[nazwa] = oczysc(s.cut(wyciecia) if wyciecia else s, nazwa)
    return wynik


def siatki(ksztalty, trojkatow=None):
    """{część: SiatkaCzesci} opon ze wzorem ze ścianki; `trojkatow` ogranicza dokładność na potrzeby podglądu."""
    from ..rdzen import opona_siatka
    from .relief_siatka import SiatkaCzesci
    return {czesc: SiatkaCzesci(punkty, trojkaty, np.zeros(len(trojkaty), dtype=np.int64)) for czesc, (punkty, trojkaty) in opona_siatka.z_ksztaltow(ksztalty, trojkatow).items()}


def wskaznik(g):
    """Ta sama kreska albo kropka jako osobna bryła do druku drugim kolorem."""
    calosc = _korpus(g)
    return Part.makeCompound([calosc.common(k) for k in _wskaznik(g)]).Solids[0]


def swiecacy_znak(g):
    """Przezroczysta wkładka: bierze światło z diody w osi potencjometru i wyprowadza je na czoło gałki."""
    czesci = _kanal_swiatla(g, LUZ_WKLADKI)
    calosc = czesci[0].fuse(czesci[1:]).removeSplitter() if len(czesci) > 1 else czesci[0]
    return _korpus(g).common(calosc).Solids[0]


def _kanal_swiatla(g, luz):
    """Studnia nad osią, a przy świecącym wskaźniku także rowek do brzegu czoła."""
    u, od = g.u, g.os.koniec + 0.5 + luz if luz else g.os.koniec - PONAD
    luk = u["wypuklosc"] if u["czolo"] != "plaskie" else 0.0
    if u["swiatlo"] == "kropka":
        return [Part.makeCylinder(u["swiatlo_sr"] / 2 - luz, g.gora + PONAD - od, W(0, 0, od))]
    szer, dno = min(max(g.r_gora * 0.12, 1.6), 3.0) / 2 - luz, max(g.gora - luk - GL_SWIATLA, g.os.koniec + 0.6)
    # Rowek nie dochodzi do samego brzegu, więc wkładka nie wysuwa się na bok.
    return [Part.makeCylinder(min(u["swiatlo_sr"], g.os.sr) / 2 - luz, g.gora + PONAD - od, W(0, 0, od)),
            Part.makeBox(2 * szer, g.r_gora * 0.84 - luz, g.gora + PONAD - dno - luz, W(-szer, 0, dno + luz))]


# ------------------------------------------------------------------ korpus

def _korpus(g):
    u = g.u
    s = _obrot(g)
    if u["ksztalt"] == "strzalka":
        return s.common(_strzalka(g))
    if u["ksztalt"] == "gwiazda":
        return _bez_ostrych_ramion(s.cut(_wciecia(g, *opis.wciecia(g))))
    zarys = opis.zarys_boku(g)
    if zarys is None:
        return s
    return s.common(_zwezany(zarys, g) if u["ksztalt"] == "stozek" else _slup(zarys, g.dol - PONAD, g.gora + 10.0))


def _obrot(g):
    """Przekrój osiowy: bok, zaokrąglona krawędź i czoło."""
    u, z0, z1 = g.u, g.dol, g.gora
    luk = u["wypuklosc"] if u["czolo"] != "plaskie" else 0.0
    brzeg = z1 - luk if u["czolo"] == "wypukle" else z1
    k = min(u["krawedz"], g.r_gora * 0.4, (brzeg - z0) * 0.45)
    a, b, c, d = W(0, 0, z0), W(g.r_dol, 0, z0), W(g.r_gora, 0, brzeg - k), W(g.r_gora - k, 0, brzeg)
    boki = [Part.makeLine(a, b)] + _bok(g, brzeg - k)
    if k > 0.05:
        s = k * math.sqrt(0.5)
        boki.append(Part.Arc(c, W(g.r_gora - k + s, 0, brzeg - k + s), d).toShape())
    szczyt = W(0, 0, {"wypukle": z1, "wklesle": z1 - luk}.get(u["czolo"], z1))
    if luk:
        # Łuk przez brzeg, środek i brzeg po drugiej stronie; bierzemy z niego połowę.
        pelny = Part.Arc(W(d.x, 0, d.z), szczyt, W(-d.x, 0, d.z))
        boki.append(Part.Arc(d, pelny.value((pelny.FirstParameter * 3 + pelny.LastParameter) / 4), szczyt).toShape())
    else:
        boki.append(Part.makeLine(d, szczyt))
    boki.append(Part.makeLine(szczyt, a))
    return Part.Face(Part.Wire(boki)).revolve(W(), W(0, 0, 1), 360)


def _bok(g, brzeg):
    """Odcinki boku od dołu do początku zaokrąglenia; krata ma w nim rowki V o bokach pod 45°."""
    punkty = [W(g.r_dol, 0, g.dol)]
    for z in opis.rowki_kraty(g):
        r = g.r_dol + (g.r_gora - g.r_dol) * (z - g.dol) / (g.gora - g.dol)
        punkty += [W(r, 0, z - 0.8), W(r - 0.8, 0, z), W(r, 0, z + 0.8)]
    punkty.append(W(g.r_gora, 0, brzeg))
    return [Part.makeLine(a, b) for a, b in zip(punkty, punkty[1:])]


def _slup(punkty, z0, z1):
    w = [W(x, y, z0) for x, y in punkty]
    return Part.Face(Part.makePolygon(w + w[:1])).extrude(W(0, 0, z1 - z0))


def _zwezany(punkty, g):
    """Ząbki zwężanej gałki schodzą się ku górze razem z nią."""
    def zarys(z):
        skala = (g.r_dol + (g.r_gora - g.r_dol) * (z - g.dol) / (g.gora - g.dol)) / g.r_dol
        w = [W(x * skala, y * skala, z) for x, y in punkty]
        return Part.makePolygon(w + w[:1])
    return Part.makeLoft([zarys(g.dol - PONAD), zarys(g.gora + 3.0)], True, True)


def _bez_ostrych_ramion(s):
    """Pionowe krawędzie między wcięciami uciskałyby palce."""
    pionowe = [e for e in s.Edges if e.BoundBox.XLength < 0.01 and e.BoundBox.YLength < 0.01 and e.BoundBox.ZLength > 2.0]
    for r in (2.0, 1.2, 0.6):
        try:
            wynik = s.makeFillet(r, pionowe)
        except Part.OCCError:
            continue
        if wynik.isValid():
            return wynik
    return s


def _strzalka(g):
    r, czubek = g.r * 0.62, 1.6
    return otoczka_okregow(0, 0, r, 0, g.r - czubek, czubek, g.dol - PONAD, g.gora + 10.0)


def _kolnierz(g):
    """Górny brzeg kołnierza ma fazę, więc skalę widać też z góry i pod kątem."""
    wys, faza = g.u["kolnierz_wys"], min(g.u["kolnierz_wys"] * 0.4, 1.0)
    return Part.makeCylinder(g.r, wys - faza, W(0, 0, g.dol)).fuse(Part.makeCone(g.r, g.r - faza, faza, W(0, 0, g.dol + wys - faza)))


def _wciecia(g, ile, promien, gl):
    r, wynik = max(g.r_dol, g.r_gora), []
    nachylenie = math.atan2(g.r_dol - g.r_gora, g.gora - g.dol)
    od = g.dol + g.u["kolnierz_wys"] if g.u["ksztalt"] == "stopien" else g.dol - PONAD
    for k in range(ile):
        a = 2 * math.pi * (k + 0.5) / ile + math.pi / 2
        na_dole = r + promien - gl - (od - g.dol) * math.tan(nachylenie)
        kier = W(-math.sin(nachylenie) * math.cos(a), -math.sin(nachylenie) * math.sin(a), math.cos(nachylenie))
        wynik.append(Part.makeCylinder(promien, g.gora - od + 12.0, W(na_dole * math.cos(a), na_dole * math.sin(a), od), kier))
    return wynik


def _rowek_opony(g):
    """Boki rowka są pod 45°, więc gałka nie potrzebuje podpór, a opona sama się w nim środkuje."""
    dol, gora, r = g.opona
    skos = g.r_dol - r
    zostaje = [Part.makeCylinder(r, gora - dol, W(0, 0, dol)), Part.makeCone(g.r_dol, r, skos, W(0, 0, dol)), Part.makeCone(r, g.r_dol, skos, W(0, 0, gora - skos))]
    return Part.makeCylinder(g.r_dol + PONAD, gora - dol, W(0, 0, dol)).cut(zostaje)


# ------------------------------------------------------------------ od spodu

def _os(g):
    punkty = [W(x, y, g.dol - PONAD) for x, y in opis.przekroj_osi(g)]
    return Part.Face(Part.makePolygon(punkty + punkty[:1])).extrude(W(0, 0, g.os.koniec + 0.5 - g.dol + PONAD))


def _komory(g):
    wynik = []
    if g.komora_r:
        wynik.append(Part.makeCylinder(g.komora_r, g.os.komora_wys - g.dol + PONAD, W(0, 0, g.dol - PONAD)))
        # Stożek nad komorą zamiast płaskiego sufitu: gałka drukowana spodem na stole nie potrzebuje w środku podpór. Śruba dociskowa potrzebuje jednak pełnej piasty.
        na_osi = g.os.sr / 2 + g.luz
        wys = min(g.komora_r - na_osi, max(g.os.koniec - g.os.komora_wys - opis.WCHODZI, 0.0))
        if wys > 0.3 and not g.sruba_z:
            wynik.append(Part.makeCone(g.komora_r, g.komora_r - wys, wys, W(0, 0, g.os.komora_wys)))
    if g.obciaznik:
        wew, zew, wierzch = g.obciaznik
        z0 = g.dol - PONAD
        wynik.append(Part.makeCylinder(zew, wierzch - z0, W(0, 0, z0)).cut(Part.makeCylinder(wew, wierzch - z0, W(0, 0, z0))))
    return wynik


def _sruba(g):
    """Śruba dociska oś od strony ścięcia; nakrętkę wsuwa się od spodu."""
    u = g.u
    if u["mocowanie"] not in ("nakretka", "wkret"):
        return []
    z, lico = g.sruba_z, g.os.plaska - g.os.sr / 2
    otwor = Part.makeCylinder((opis.SRUBA_SR if u["mocowanie"] == "nakretka" else opis.SRUBA_GWINT) / 2, g.r + 5.0, W(0, 0, z), W(0, 1, 0))
    if u["mocowanie"] == "wkret":
        # Za piastą łeb i klucz przechodzą swobodnie, gwint ma tylko ostatnie 6 mm przy osi.
        return [otwor, Part.makeCylinder(opis.SRUBA_SR / 2, g.r, W(0, lico + 7.0, z), W(0, 1, 0))]
    b, y = opis.NAKRETKA_KLUCZ / 2, lico + 1.8
    szczyt = z + b / math.cos(math.pi / 6)
    return [otwor, Part.makeBox(2 * b, opis.NAKRETKA_GR, szczyt - g.dol + PONAD, W(-b, y, g.dol - PONAD))]


def _zeberka(g):
    """Trzy żeberka w otworze zgniatają się przy pierwszym wciśnięciu i kasują luz."""
    r, od, do = g.os.sr / 2 + g.luz, max(g.os.komora_wys, g.dol) + 1.0, g.os.koniec
    return [Part.makeCylinder(0.45, do - od, W((r + 0.15) * math.cos(a), (r + 0.15) * math.sin(a), od)) for a in (-math.pi / 2, math.pi * 0.08, math.pi * 0.92)]


# ------------------------------------------------------------------ czoło

def _palec(g):
    if not g.palec:
        return []
    od_osi, r, gl = g.palec
    a = opis.kat_palca(g)
    x, y = od_osi * math.cos(a), od_osi * math.sin(a)
    if g.u["palec"] == "korbka":
        return [Part.makeCylinder(opis.SRUBA_GWINT / 2, gl + PONAD, W(x, y, g.gora - gl))]
    kula = (r * r + gl * gl) / (2 * gl)
    return [Part.makeSphere(kula, W(x, y, _czolo_w(g, od_osi) - gl + kula))]


def _czolo_w(g, od_osi):
    """Wysokość czoła w danej odległości od osi."""
    u = g.u
    if u["czolo"] == "plaskie":
        return g.gora
    ubytek = u["wypuklosc"] * min(od_osi / max(g.r_gora - u["krawedz"], 1.0), 1.0) ** 2
    return g.gora - ubytek if u["czolo"] == "wypukle" else g.gora - u["wypuklosc"] + ubytek


def _wskaznik(g):
    u, r = g.u, g.r if g.u["ksztalt"] == "strzalka" else g.r_gora
    gl = 0.8 + (u["wypuklosc"] if u["czolo"] != "plaskie" else 0.0)
    if u["wskaznik"] == "kropka":
        promien = min(max(r * 0.12, 1.2), 2.5)
        return [Part.makeCylinder(promien, gl + PONAD, W(0, r * 0.72, g.gora - gl))]
    szer = min(max(r * 0.09, 1.2), 2.4)
    return [Part.makeBox(szer, r + 2.0 - r * 0.38, gl + PONAD, W(-szer / 2, r * 0.38, g.gora - gl))]


def _skala(g):
    u = g.u
    if u["skala"] == "brak" or u["ksztalt"] != "stopien":
        return []
    z = g.dol + u["kolnierz_wys"]
    z0, ile, wynik = z - opis.SKALA_GL, opis.SKALA_ODSTEPY, []
    cyfry = u["skala"] == "cyfry" and g.r - g.r_dol > opis.WYS_CYFR + 1.6
    for k in range(ile + 1):
        a = math.radians(90 + opis.SKALA_ZAKRES / 2 - opis.SKALA_ZAKRES * k / ile)
        dl = 1.6 if cyfry else (g.r - g.r_dol) * (0.75 if k % 5 == 0 else 0.5)
        kreska = Part.makeBox(dl + 2.0, 0.7, u["kolnierz_wys"], W(g.r - dl, -0.35, z0 if cyfry else z0))
        kreska.rotate(W(), W(0, 0, 1), math.degrees(a))
        wynik.append(kreska)
        if cyfry:
            wynik += _cyfra(str(k), (g.r - dl + g.r_dol) / 2, a, z0, z + PONAD)
    return wynik


def _cyfra(tekst, promien, a, z0, z1):
    s = napisy.bryla_napisu(tekst, opis.WYS_CYFR, 0.0, 0.0, z0, z1)
    if s is None:
        return []
    s = s.copy()
    s.rotate(W(), W(0, 0, 1), math.degrees(a) - 90)
    s.translate(W(promien * math.cos(a), promien * math.sin(a), 0))
    return list(s.Solids)
