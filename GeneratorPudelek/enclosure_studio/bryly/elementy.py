"""Uproszczone, kolorowe modele podzespołów do podglądu i kontroli kolizji."""

import math

import Part

from .prymitywy import W, polozenie


def bryla_zastepcza(b):
    dx, dy, dz = b.wymiary
    if min(dx, dy, dz) < 1e-6:
        return None
    if b.ksztalt == "walec":
        r = min(b.wymiary[i] for i in range(3) if i != b.os) / 2
        os = W(*(1 if i == b.os else 0 for i in range(3)))
        srodek = [(b.od[i] + b.do[i]) / 2 for i in range(3)]
        srodek[b.os] = b.od[b.os]
        s = Part.makeCylinder(r, b.wymiary[b.os], W(*srodek), os)
    else:
        s = Part.makeBox(dx, dy, dz, W(*b.od))
        if b.promien:
            s = _zaokraglij(s, b)
    s.Placement = polozenie(b.uklad)
    return s


def _zaokraglij(s, b):
    """Zaokrągla krawędzie równoległe do osi, np. osłonę gniazda USB-C."""
    wzdluz = [e for e in s.Edges if abs(e.tangentAt(e.FirstParameter)[b.os]) > 0.99]
    return s.makeFillet(b.promien, wzdluz)


def model(u, z_przewodami=False):
    """Zwraca (bryły, barwy) elementu; płytka dostaje swoje otwory montażowe."""
    if u.postac.definicja.get("wydruk", {}).get("rodzaj") == "komora_akumulatora":
        from . import akumulator      # ma prawdziwy kształt szyny, bo to na niej sprawdzamy pasowanie komory
        return akumulator.model(u)
    bryly, barwy = [], []
    for b, opis in zip(u.bryly, u.postac.definicja["bryly"]):
        if b.rola == "rezerwa" or b.rola == "przewody" and not z_przewodami:
            continue
        if opis.get("drukowana"):
            continue      # tę część buduje dokładnie sam dodatek, więc zastępcze pudło tylko by na nią zachodziło
        s = bryla_zastepcza(b)
        if s is None:
            continue
        if b.rola == "plytka" and u.postac.otwory():
            s = _z_otworami(s, u, b)
        bryly.append(s)
        barwy.append(b.barwa)
    return bryly, barwy


def _z_otworami(s, u, b):
    dz = b.do[2] - b.od[2] + 2
    walce = [Part.makeCylinder(d / 2, dz, W(x, y, b.od[2] - 1)) for x, y, d in u.postac.otwory()]
    for w in walce:
        w.Placement = polozenie(u.uklad)
    return s.cut(walce)


def przewod(p, punkty):
    """Przewód jako rura z łukami w załamaniach."""
    r = p["srednica"] / 2
    wierzcholki = [W(*q) for q in punkty]
    krawedzie = _zaokraglona_lamana(wierzcholki, p["promien"])
    drut = Part.Wire(krawedzie)
    e = krawedzie[0]
    profil = Part.Wire(Part.makeCircle(r, e.valueAt(e.FirstParameter), e.tangentAt(e.FirstParameter)))
    return drut.makePipeShell([profil], True, False)


def _zaokraglona_lamana(p, promien):
    krawedzie, poczatek = [], p[0]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = (a - b), (c - b)
        kat = u.getAngle(v)
        if kat > 3.13 or kat < 0.01:
            continue
        d = min(promien / math.tan(kat / 2), 0.45 * u.Length, 0.45 * v.Length)
        t1, t2 = b + u.normalize() * d, b + v.normalize() * d
        os = (u + v).normalize()
        r = d * math.tan(kat / 2)
        srodek = b + os * (r / math.sin(kat / 2))
        krawedzie += [Part.makeLine(poczatek, t1), Part.Arc(t1, srodek - os * r, t2).toShape()]
        poczatek = t2
    return krawedzie + [Part.makeLine(poczatek, p[-1])]

