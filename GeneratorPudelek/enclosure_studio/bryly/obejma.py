"""Bryły obejmy wokół gałki: pierścień, skala, świecące łuki i rowek w panelu."""

import math

import Part

from ..rdzen import obejma as opis
from . import napisy
from .prymitywy import W

GL_SKALI, WYS_CYFR, GR_KRESKI = 0.5, 2.8, 0.6
PRZY_BRZEGU = 0.9            # kreski nie wychodzą na sfazowaną krawędź


def pierscien(o):
    """Wierzch wysokiego kołnierza opada do środka, żeby gałka wyglądała na wpuszczoną w panel."""
    f = opis.FAZA
    if o.rodzaj == "kolnierz":
        wglab = min((o.r - o.r_wew) * 0.55, o.gora - o.lico - 1.0)
        zarys = [(o.r_wew, o.dol), (o.r, o.dol), (o.r, o.gora - f), (o.r - f, o.gora), (o.r_wew + wglab, o.gora), (o.r_wew, o.gora - wglab)]
    else:
        zarys = [(o.r_wew, o.dol), (o.r, o.dol), (o.r, o.gora - f), (o.r - f, o.gora), (o.r_wew, o.gora)]
    s = _obrot(zarys)
    if o.luki:
        s = s.cut([_luk(o, a, 0.0) for a in o.srodki_lukow()])
    return s.cut(_skala(o)) if o.skala else s


def luki(o):
    """Przezroczyste wkładki, odrobinę mniejsze od okien w pierścieniu."""
    return Part.makeCompound([_luk(o, a, opis.LUZ_LUKU, False) for a in o.srodki_lukow()])


def rowek(o):
    a, b = o.r_wew - opis.LUZ_ROWKA, o.r + opis.LUZ_ROWKA
    return _obrot([(a, o.dol), (b, o.dol), (b, o.lico + 1.0), (a, o.lico + 1.0)])


def _obrot(zarys):
    w = [W(r, 0, z) for r, z in zarys]
    return Part.Face(Part.makePolygon(w + w[:1])).revolve(W(), W(0, 0, 1), 360)


def _luk(o, srodek, luz, na_wylot=True):
    """Wycinek pierścienia o zaokrąglonych końcach."""
    a, b = (r + znak * luz for r, znak in zip(o.promien_lukow, (1, -1)))
    z0, z1 = (o.dol - 1.0, o.gora + 1.0) if na_wylot else (o.dol, o.gora)
    r, polowa = (a + b) / 2, math.radians(o.luk) / 2
    pas = Part.makeCylinder(b, z1 - z0, W(0, 0, z0), W(0, 0, 1), math.degrees(2 * polowa)).cut(Part.makeCylinder(a, z1 - z0 + 2.0, W(0, 0, z0 - 1.0)))
    pas.rotate(W(), W(0, 0, 1), math.degrees(srodek - polowa))
    konce = [Part.makeCylinder((b - a) / 2, z1 - z0, W(r * math.cos(k), r * math.sin(k), z0)) for k in (srodek - polowa, srodek + polowa)]
    return pas.multiFuse(konce).removeSplitter()


def _skala(o):
    z0, wynik = o.gora - GL_SKALI, []
    for kat, dl, podpis in opis.kreski(o):
        r = o.r - PRZY_BRZEGU
        kreska = Part.makeBox(dl, GR_KRESKI, GL_SKALI + 1.0, W(o.r_wew + PRZY_BRZEGU, -GR_KRESKI / 2, z0))
        kreska.rotate(W(), W(0, 0, 1), kat)
        wynik.append(kreska)
        if podpis:
            wynik += _cyfry(podpis, (o.r_wew + PRZY_BRZEGU + dl + r) / 2, kat, z0, o.gora + 1.0)
    return wynik


def _cyfry(tekst, promien, kat, z0, z1):
    s = napisy.bryla_napisu(tekst, WYS_CYFR, 0.0, 0.0, z0, z1)
    if s is None:
        return []
    s = s.copy()
    s.rotate(W(), W(0, 0, 1), kat - 90.0)
    s.translate(W(promien * math.cos(math.radians(kat)), promien * math.sin(math.radians(kat)), 0))
    return list(s.Solids)
