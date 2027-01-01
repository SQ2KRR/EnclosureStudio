"""Komora akumulatora od elektronarzędzi: korpus komory, kaseta ze stykami, klamra i dwie uszczelki.

Kształt szyny, kasety i klamry pochodzi z dodatku AkuZłącza tego samego autora.
Jest tu przeniesiony, a nie wczytywany, bo każdy dodatek ma działać sam.

Liczymy w układzie szyny (`rdzen.akumulator`), a gotowe części przenosimy pod
obudowę. Komorę drukuje się na stojąco, przodem na stole: ciężar akumulatora
działa wtedy wzdłuż warstw, a kanał szyny nie potrzebuje podpór.
"""

import Part

from ..rdzen import akumulator as aku, pancerz, pietra, radio_plecy, wkrety
from ..rdzen.ksztalty import DODAJ, pudlo
from ..rdzen.przestrzen import SWIAT
from . import obudowa
from .prymitywy import W, bryla, drut_prostokata, oczysc, polozenie, utrwal_polozenie
from enclosure_studio.jezyk import T

KOMORA, KASETA, KLAMRA, USZCZELKA_KASETY, USZCZELKA_OKNA = "komora_aku", "kaseta_aku", "klamra_aku", "uszczelka_aku_kasety", "uszczelka_aku_okna"
CZESCI = KOMORA, KASETA, KLAMRA, USZCZELKA_KASETY, USZCZELKA_OKNA

# Wsuwka męska 6,3 mm zmierzona przez autora: czubek, uszka i zacisk na przewodzie.
WS_SZER, WS_GR, WS_DL = 6.2, 0.8, 14.0
USZKA_SZER, USZKA_GR = 7.9, 1.1
ZACISK_DL, ZACISK_SZER, ZACISK_WYS = 9.5, 4.9, 5.0
PRZEWOD_SR, LUZ_WSUWKI = 4.2, 0.2

LUZ_KASETY, LUZ_PODCIECIA, LUZ_SZYJKI, LUZ_ZEBA, DACH_ZAMKA = 0.3, 0.8, 1.0, 0.6, 0.8
GR_KLAMRY, NA_ZGIECIE = 3.0, 5.5
OTWOR_KASETY, LEB = 2.7, (6.4, 2.0)
ROWEK, GL_ROWKA, PASEK, WYS_PASKA = 3.4, 1.7, 2.4, 2.2      # uszczelka wypełnia rowek w ok. 90%, więc po skręceniu plastik opiera się na plastiku
FAZA_SPODU, FAZA_TYLU = 2.0, 1.0
CHWYT_WYS = 22.0
RYFEL_GL, RYFEL_SZER, RYFEL_ODSTEP = 1.2, 3.0, 9.0
DALEKO = 300.0
METAL = "#C9CDD2"


# ------------------------------------------------------------------ klocki w układzie szyny

def blok(x1, x2, y1, y2, z1, z2):
    return Part.makeBox(x2 - x1, y2 - y1, z2 - z1, W(x1, y1, z1))


def _pryzmat(punkty, wektor):
    return Part.Face(Part.makePolygon(punkty + punkty[:1])).extrude(wektor)


def wzdluz_x(punkty, x1, x2):
    """Profil boczny (Y, Z) wyciągnięty w poprzek szyny."""
    return _pryzmat([W(x1, y, z) for y, z in punkty], W(x2 - x1, 0, 0))


def symetryczny(punkty, z1, z2):
    """Prawa strona obrysu (X, Y) razem z odbiciem."""
    return _pryzmat([W(x, y, z1) for x, y in punkty] + [W(-x, y, z1) for x, y in reversed(punkty)], W(0, 0, z2 - z1))


def odbicie(s):
    return s.mirror(W(0, 0, 0), W(1, 0, 0))


def _walec(x, y, srednica, z1, z2):
    return Part.makeCylinder(srednica / 2, z2 - z1, W(x, y, z1))


class Uklad:
    """Położenia wspólne dla komory, kasety i klamry."""

    def __init__(self, k):
        self.k, self.d = k, k.d
        self.czubek = self.d["dl_wsuniecia"]
        self.uszka = self.czubek - WS_DL
        self.zacisk = self.uszka - USZKA_GR - ZACISK_DL - 0.3
        self.tyl_kasety = self.zacisk - GR_KLAMRY - NA_ZGIECIE
        self.czolo = -self.d["luz_wzdluz"] / 2
        self.dno_kasety = -self.d["d_poklad"] + 0.5
        self.zaczep = self.d["a_zab"] + self.d["luz_wzdluz"] / 2

    def styki(self):
        """(znak, x, strona skrzydełek zacisku); skrzydełka patrzą na środek kasety."""
        x, plus = self.d["x_stykow"], self.d["plus_strona"]
        return [("+", plus * x, -plus), ("-", -plus * x, plus)]

    def wkrety_kasety(self):
        return [(s * self.k.x_wkretu, y) for s in (1, -1) for y in (self.tyl_kasety + 1, -5, self.czubek + 2)]

    def petla_kasety(self):
        p = aku.POL_KASETY + LUZ_KASETY + 3.2
        return -p, self.tyl_kasety - 3.4, p, self.czubek + 4.9

    def petla_okna(self):
        p = aku.POL_KASETY + 3
        return -p, self.tyl_kasety - 2.5, p, self.zacisk + 3.5


def _petla(obrys, szerokosc, z1, z2):
    """Pas wzdłuż zaokrąglonego prostokąta, który jest jego linią środkową."""
    x0, y0, x1, y1 = obrys

    def slup(d, od, do):
        return Part.Face(drut_prostokata(x0 - d, y0 - d, x1 + d, y1 + d, 4 + d, od)).extrude(W(0, 0, do - od))
    return slup(szerokosc / 2, z1, z2).cut(slup(-szerokosc / 2, z1 - 1, z2 + 1))


def _rowek(obrys, lico):
    return _petla(obrys, ROWEK, lico - GL_ROWKA, lico + 0.01)


def _uszczelka(obrys, lico):
    return _petla(obrys, PASEK, lico - GL_ROWKA, lico - GL_ROWKA + WYS_PASKA)


# ------------------------------------------------------------------ komora

def _skorupa(plan, k, uwagi):
    return _skorupa_radia(plan, k, uwagi) if plan.szafka else _skorupa_pudelka(plan, k, uwagi)


def _skorupa_radia(plan, k, uwagi):
    """Klocek za tylną ścianą profilu; z boku, u góry i u dołu leży w jednej płaszczyźnie z profilem."""
    wym = plan.szafka
    zew = wym.w + wym.scianka if wym.plecy.strona == "x+" else k.dlugosc - wym.scianka
    s = bryla(pudlo("", DODAJ, zew - k.dlugosc, -wym.scianka, zew, wym.h + wym.scianka, -k.glebokosc, 0.0, SWIAT, r=pietra.naroze(plan.p)))
    s = obudowa.wykoncz(s, "faza", FAZA_SPODU, -k.glebokosc, uwagi, T("komora akumulatora"))
    s.Placement = polozenie(radio_plecy.NA_PLASKO.przesuniety((0.0, wym.dl + k.dno, 0.0))).multiply(s.Placement)
    return utrwal_polozenie(s)


def _skorupa_pudelka(plan, k, uwagi):
    """Pełny klocek o obrysie obudowy; fazę u góry ma taką samą jak dno, więc na styku powstaje równy rowek ozdobny."""
    p = plan.p
    gora, dol = -p["dno"], -p["dno"] - k.glebokosc
    zew = aku.lico(plan)
    s = _obrys_ze_slupami(plan, zew, dol, gora) if zew > p["sciana"] + plan.wysieg_scianki else obudowa.slup(plan, zew, dol, gora)
    s = obudowa.wykoncz(s, p["krawedz_dna"], plan.krawedz_dna, gora, uwagi, T("komora akumulatora"))
    return obudowa.wykoncz(s, "faza", FAZA_SPODU, dol, uwagi, T("spód komory akumulatora"))


def _obrys_ze_slupami(plan, zew, dol, gora):
    """Słupy śrub mają ścięte naroża, więc komora pod nimi też."""
    w, c = plan.wnetrze, pancerz.SCIECIE_NAROZA
    x0, y0, x1, y1 = w.x0 - zew, w.y0 - zew, w.x1 + zew, w.y1 + zew
    return _pryzmat([W(x, y, dol) for x, y in ((x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c))], W(0, 0, gora - dol))


def _nad_garbem(u, x1, x2):
    """Wybranie na obudowę przycisku; skos omija ją także w chwili wsuwania."""
    d, k = u.d, u.k
    y, koniec, pod_szyna = d["y_konca_scian"], d["tyl_od_czola"] + DALEKO, -d["d_poklad"] + LUZ_PODCIECIA
    return wzdluz_x([(y, pod_szyna - 1), (y, pod_szyna), (k.koniec_plyty, k.spod), (k.koniec_plyty, aku.SPOD_GARBU), (koniec, aku.SPOD_GARBU), (koniec, pod_szyna - 1)], x1, x2)


def _wneka(u):
    """Miejsce na akumulator razem z całą drogą wsuwania."""
    k, d, tyl = u.k, u.d, u.d["tyl_od_czola"]
    przod, bok = tyl - d["korpus_dl"], d["korpus_szer"] / 2 + aku.LUZ_OBOK
    wierzch_korpusu, pod_szyna = -d["d_poklad"] - 1.0, -d["d_poklad"] + LUZ_PODCIECIA
    kanal = d["szer_polki"] / 2 + d["luz_bok"]
    jezyk = blok(-d["pol_jezyka"], d["pol_jezyka"], k.koniec_plyty - 1, d["koniec_jezyka"], k.spod, aku.SPOD_GARBU + 1)
    return [blok(-bok, bok, przod - 1.5, tyl + DALEKO, -DALEKO, wierzch_korpusu),
            blok(-d["pol_garbu"], d["pol_garbu"], przod + 2, tyl + DALEKO, wierzch_korpusu - 1, pod_szyna),
            blok(-kanal, kanal, d["y_kanalu"], k.koniec_plyty, pod_szyna - 1, k.spod),
            _nad_garbem(u, -d["pol_garbu"], d["pol_garbu"]).cut(jezyk)]


def _wargi(u):
    """Dwie listwy pod półką szyny: to one niosą akumulator. Górna krawędź powtarza skos półki."""
    d = u.d
    wewn, zewn = d["szer_szyjki"] / 2 + LUZ_SZYJKI, d["szer_polki"] / 2 + d["luz_bok"]
    przod, tyl = -d["b_polka_przod"] - d["luz_pion"], -d["c_polka_tyl"] - d["luz_pion"]
    od, do, dno = d["y_kanalu"] - 1, d["y_podciecia"] - d["zapas_warg"], -d["d_poklad"] + LUZ_PODCIECIA
    # Skos wargi zaczyna się wcześniej niż skos półki, więc błąd jego położenia nie zaklinuje akumulatora.
    profil = [(od, dno), (do, dno), (do, tyl - 0.8), (do - 1.5, tyl), (d["y_rampy_do"] - 1.5, tyl), (d["y_rampy_od"] - 1.5, przod), (od, przod)]
    prawa = wzdluz_x(profil, wewn, zewn + 1).cut(_nad_garbem(u, d["szer_polki"] / 2, zewn + 2))
    if "y_blokow" in d:
        prawa = prawa.cut(blok(wewn - 1, d["szer_blokow"] / 2 + 0.6, d["y_blokow"] - 1.5, do + 1, dno - 1, -d["z_blokow"] + 0.6))
    return [prawa, odbicie(prawa)]


def _zamek(u):
    """Ślepa kieszeń na ząb: nad nią zostaje pełna płyta, więc przez zamek nie dostanie się woda."""
    k, d = u.k, u.d
    pol, koniec = d["szer_zeba"] / 2 + LUZ_ZEBA, d["koniec_jezyka"]
    faza = min(3.0, (koniec - u.zaczep) * 0.45)
    wejscie = [(koniec - faza, k.spod), (koniec + 1, k.spod), (koniec + 1, k.spod + (faza + 1) * 0.67)]
    return [blok(-pol, pol, d["y_zeba"] - 2, u.zaczep, k.spod - 1, d["wys_zeba"] + DACH_ZAMKA), wzdluz_x(wejscie, -pol - 2, pol + 2)]


def _kolnierz(u, luz):
    k = u.k
    x, tyl, przod = k.pol_kolnierza + luz, u.tyl_kasety - LUZ_KASETY - 6 - luz, k.przod_kolnierza + luz
    return wzdluz_x([(tyl, k.polka), (przod, k.polka), (przod + k.wierzch - k.polka, k.wierzch), (tyl, k.wierzch)], -x, x)


def _chwyty(u):
    """Wycięcia w policzkach od strony otwartego końca: palce łapią akumulator za boki."""
    d, r = u.d, CHWYT_WYS / 2
    srodek, y = -(d["d_poklad"] + d["korpus_wys"]) / 2 + 3, d["tyl_od_czola"] - aku.DL_CHWYTU + r
    return [blok(-DALEKO, DALEKO, y, y + DALEKO, srodek - r, srodek + r), Part.makeCylinder(r, 2 * DALEKO, W(-DALEKO, y, srodek), W(1, 0, 0))]


def _ryfle(u):
    """Rowki wzdłuż kierunku druku, o skośnych bokach: lepszy chwyt i żadnych podpór."""
    k, wynik = u.k, []
    gora, dol = k.spod - 6.0, k.wierzch - k.glebokosc + 8.0
    ile = int((gora - dol) / RYFEL_ODSTEP) + 1
    for n in range(ile):
        z = gora - (gora - dol - (ile - 1) * RYFEL_ODSTEP) / 2 - n * RYFEL_ODSTEP
        a, b, x = RYFEL_SZER / 2 + RYFEL_GL / 2, RYFEL_SZER / 2, k.polowa
        prawy = _pryzmat([W(x + 0.5, -DALEKO, z - a), W(x + 0.5, -DALEKO, z + a), W(x - RYFEL_GL, -DALEKO, z + b - RYFEL_GL / 2), W(x - RYFEL_GL, -DALEKO, z - b + RYFEL_GL / 2)], W(0, 2 * DALEKO, 0))
        wynik += [prawy, odbicie(prawy)]
    return wynik


def _w_obudowie(k, s):
    s = s.copy()
    s.Placement = polozenie(k.uklad).multiply(s.Placement)
    return utrwal_polozenie(s)


def _otwory_srub(plan, k):
    wkret = plan.projekt["wkrety"][aku.SRUBA]
    glebokosc = wkret["dlugosc"] - k.dno + wkrety.ZAPAS_CZUBKA
    return [_walec(x, y, wkret["otwor"] + plan.p["kompensacja_otworow"], k.wierzch - glebokosc, k.wierzch + 1) for x, y in k.sruby]


def komora(plan, uwagi):
    k = plan.komora
    u, otwor = Uklad(k), aku.POL_KASETY + LUZ_KASETY
    usun = _wneka(u) + _chwyty(u) + (_ryfle(u) if plan.p["aku_styl"] == "rowki" else [])
    surowa = _skorupa(plan, k, uwagi).cut([_w_obudowie(k, s) for s in usun])
    surowa = surowa.fuse([_w_obudowie(k, s) for s in _wargi(u)])
    wkrety_ = [_walec(x, y, OTWOR_KASETY, k.polka - 8.5, k.polka + 1) for x, y in u.wkrety_kasety()]
    usun = [blok(-otwor, otwor, u.tyl_kasety - LUZ_KASETY, u.czubek + 1.6, -u.d["d_poklad"] - 1.5, k.wierzch), _kolnierz(u, LUZ_KASETY), *_zamek(u), *wkrety_, _rowek(u.petla_kasety(), k.polka), *_otwory_srub(plan, k)]
    gotowa = surowa.cut([_w_obudowie(k, s) for s in usun])
    nozki = [s for s in plan.ksztalty if s.czesc == KOMORA]
    return oczysc(z_nozkami(gotowa, nozki) if nozki else gotowa, T("komora akumulatora"))


def z_nozkami(s, ksztalty):
    """Podstawki pod samoprzylepne nóżki tylnej pary."""
    s = s.fuse([bryla(k) for k in ksztalty if k.dzialanie == DODAJ])
    return s.cut([bryla(k) for k in ksztalty if k.dzialanie != DODAJ])


# ------------------------------------------------------------------ kaseta i klamra

def _kieszen(u, x, strona, tyl):
    """Miejsce na uszka i zacisk wsuwki."""
    g, z, pol = WS_GR / 2, -u.d["gl_stykow"], USZKA_SZER / 2 + LUZ_WSUWKI
    a, b = sorted((x - strona * (g + LUZ_WSUWKI), x + strona * (ZACISK_WYS - g + LUZ_WSUWKI + 0.3)))
    return blok(a, b, tyl, u.uszka, z - pol, z + pol)


def _szczelina(u, x):
    g, s, z = WS_GR / 2 + LUZ_WSUWKI, WS_SZER / 2 + LUZ_WSUWKI, -u.d["gl_stykow"]
    return blok(x - g, x + g, u.uszka - 1, u.czolo + 1, z - s, z + s)


def _znak(symbol, x, y, z):
    """Wgłębiony plus albo minus: pomylenie biegunów ma być trudne."""
    r, g = 2.5, 0.6
    pozioma = blok(x - r, x + r, y - g, y + g, z - 0.8, z + 1)
    return [pozioma, blok(x - g, x + g, y - r, y + r, z - 0.8, z + 1)] if symbol == "+" else [pozioma]


def kaseta(u):
    k, pol, tyl = u.k, aku.POL_KASETY, u.tyl_kasety
    calosc = blok(-pol, pol, tyl, u.czolo, u.dno_kasety, k.polka + 1).fuse([blok(-pol, pol, tyl, u.czubek + 1, k.spod, k.polka + 1), _kolnierz(u, 0)])
    x0, y0, x1, y1 = aku.okno(k)
    usun = [blok(-pol + 1.8, pol - 1.8, tyl - 1, u.zacisk, u.dno_kasety + 0.8, k.polka), blok(x0, x1, y0, y1, k.polka - 1, k.wierzch + 1), _rowek(u.petla_okna(), k.wierzch)]
    for x, y in u.wkrety_kasety():
        usun += [_walec(x, y, 3.4, 0, k.wierzch + 1), _walec(x, y, LEB[0], k.wierzch - LEB[1], k.wierzch + 1)]
    for symbol, x, strona in u.styki():
        usun += [_kieszen(u, x, strona, u.zacisk - 1), _szczelina(u, x), *_znak(symbol, x, u.czolo + 7, k.wierzch)]
    return calosc.cut(usun)


def klamra(u):
    """Podpiera wsuwki od tyłu, więc wpychany akumulator ich nie cofnie. Przewody skręcają w niej ku obudowie."""
    luz, tyl, z, pol = 0.2, u.tyl_kasety, -u.d["gl_stykow"], aku.POL_KASETY - 1.8
    kloc = blok(-pol + luz, pol - luz, tyl, u.zacisk - 0.1, u.dno_kasety + 0.8 + luz, u.k.polka - luz)
    palce, usun, g, r = [], [], WS_GR / 2, PRZEWOD_SR / 2
    for _, x, strona in u.styki():
        a, b = sorted((x - strona * g, x + strona * (ZACISK_WYS - g)))
        for kier in (1, -1):
            z1, z2 = sorted((z + kier * (ZACISK_SZER / 2 + 0.25), z + kier * USZKA_SZER / 2))
            palce.append(blok(a, b, u.zacisk - 0.5, u.uszka - USZKA_GR - 0.1, z1, z2))
        os = x + strona * (ZACISK_WYS / 2 - g)
        usun += [Part.makeCylinder(r, 40, W(os, tyl - 1, z), W(0, 1, 0)), blok(os - r, os + r, tyl - 1, tyl + NA_ZGIECIE, z, 30)]
    return kloc.cut(usun).fuse(palce)


def czesci(plan, uwagi, wybrane=lambda nazwa: True):
    """{klucz: bryła} w układzie obudowy."""
    k, u = plan.komora, Uklad(plan.komora)
    budowa = {KOMORA: lambda: komora(plan, uwagi), KASETA: lambda: kaseta(u), KLAMRA: lambda: klamra(u),
              USZCZELKA_KASETY: lambda: _uszczelka(u.petla_kasety(), k.polka), USZCZELKA_OKNA: lambda: _uszczelka(u.petla_okna(), k.wierzch)}
    return {n: f() if n == KOMORA else oczysc(_w_obudowie(k, f()), n) for n, f in budowa.items() if wybrane(n)}


# ------------------------------------------------------------------ akumulator do podglądu i kontroli zderzeń

def wsuwki(u):
    wynik, g, z = [], WS_GR / 2, -u.d["gl_stykow"]
    for _, x, strona in u.styki():
        uszka = blok(-g, 0, -USZKA_GR, 0, -USZKA_SZER / 2, USZKA_SZER / 2)
        zacisk = blok(-g, ZACISK_WYS - g, -USZKA_GR - ZACISK_DL, -USZKA_GR, -ZACISK_SZER / 2, ZACISK_SZER / 2)
        s = blok(-g, g, 0, WS_DL, -WS_SZER / 2, WS_SZER / 2).fuse([uszka, zacisk])
        s = odbicie(s) if strona < 0 else s
        s.translate(W(x, u.uszka, z))
        wynik.append(s)
    return wynik


def _szyna(d):
    """Szyna bez zęba: to ona decyduje o pasowaniu."""
    pol, szyjka, dno = d["szer_polki"] / 2, d["szer_szyjki"] / 2, -d["d_poklad"] - 2
    przod, tyl, koniec = -d["b_polka_przod"], -d["c_polka_tyl"], d["y_podciecia"]
    if "dl_ramion" in d:
        od = -d["dl_ramion"]
        obrys = [(pol - d["sciecie_szer"], od), (pol, od + d["sciecie_dl"]), (pol, d["y_zbocza"])]
        blok_tylny = [blok(-pol, pol, koniec, d["y_zbocza"], dno, 0)]
    else:
        od, srodek = 0.0, d["szer_srodek"] / 2
        obrys = [(szyjka, 0), (szyjka, 6.4), (srodek, 11.0), (srodek, d["y_stopnia"]), (pol, d["y_stopnia"]), (pol, koniec)]
        blok_tylny = [blok(-pol, pol, koniec, d["y_garbu"], dno, 0), blok(-d["szer_blokow"] / 2, d["szer_blokow"] / 2, d["y_blokow"], koniec, dno, -d["z_blokow"])]
    spod = [(od, 0), (obrys[-1][1], 0), (obrys[-1][1], tyl), (d["y_rampy_do"], tyl), (d["y_rampy_od"], przod), (od, przod)]
    s = symetryczny(obrys, tyl, 0).common(wzdluz_x(spod, -pol, pol)).fuse([blok(-szyjka, szyjka, od, koniec, dno, -0.5).common(symetryczny(obrys, dno, 0)), *blok_tylny])
    return s.cut(blok(-d["rozstaw_ramion"] / 2, d["rozstaw_ramion"] / 2, od - 1, 0, dno - 1, 1)) if "dl_ramion" in d else s


def zab(d, schowany=0.0):
    szczyt = d["wys_zeba"] - schowany
    profil = [(d["y_zeba"], -2 - schowany), (d["y_zeba"], 0.5 - schowany), (d["a_zab"] - 2, szczyt), (d["a_zab"], szczyt), (d["a_zab"], -2 - schowany)]
    return wzdluz_x(profil, -d["szer_zeba"] / 2, d["szer_zeba"] / 2)


def _garb(d):
    """Uproszczona obudowa przycisku."""
    dno, tyl = -d["d_poklad"] - 2, d["tyl_od_czola"]
    if "dl_ramion" not in d:
        y = d["y_garbu"]
        return [wzdluz_x([(y - 10, dno), (y - 10, -10.6), (y - 5.5, -9.3), (y - 1.5, -5.1), (y + 2.5, 0.7), (y + 6, 6), (tyl - 1, -9), (tyl - 1, dno)], -30.5, 30.5)]
    prog, szczyt, pol = d["a_zab"] + d["odstep_garbu"], d["y_zbocza"] + 5, d["szer_polki"] / 2
    zbocze = [(d["y_zbocza"] - d["d_poklad"] / 0.86, dno), (d["y_zbocza"] - d["d_poklad"] / 0.86, -d["d_poklad"]), (szczyt, 4.3), (prog + 30, 4), (prog + 30, dno)]
    srodek = [(prog, dno), (prog, 1), (prog + 3, 6), (prog + 30, 4), (prog + 30, dno)]
    return [wzdluz_x(zbocze, -33, 33).cut(blok(-pol, pol, -60, prog, -60, 60)), wzdluz_x(srodek, -pol - 1, pol + 1)]


def akumulator(d, schowany=0.0):
    """Bryła odniesienia, nie do druku. `schowany` to ugięcie zęba podczas wsuwania."""
    tyl, pol, wierzch = d["tyl_od_czola"], d["korpus_szer"] / 2, -d["d_poklad"] - 1.8
    skrzynka = blok(-pol, pol, tyl - d["korpus_dl"], tyl, -d["korpus_wys"], wierzch)
    skrzynka = skrzynka.makeFillet(8.0, [e for e in skrzynka.Edges if abs(e.tangentAt(e.FirstParameter).z) > 0.99])
    poklad = blok(-30.5, 30.5, tyl - d["korpus_dl"] + 7, tyl - 10, wierzch - 0.1, -d["d_poklad"])
    return skrzynka.fuse([poklad, _szyna(d), zab(d, schowany), *_garb(d)]).removeSplitter()


def model(u):
    """(bryły, barwy) akumulatora i wsuwek we współrzędnych obudowy."""
    d, miejsce = u.postac.w, polozenie(aku.uklad_szyny(u))
    barwa = next(b.barwa for b in u.bryly if b.rola == "przelotowe")
    bryly = [akumulator(d), *wsuwki(Uklad(aku.Komora(u.id, d, SWIAT, 0.0, 0.0)))]
    for s in bryly:
        s.Placement = miejsce.multiply(s.Placement)
    return [utrwal_polozenie(s) for s in bryly], [barwa] + [METAL] * (len(bryly) - 1)
