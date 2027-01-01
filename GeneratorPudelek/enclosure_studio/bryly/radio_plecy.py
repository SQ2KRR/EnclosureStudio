"""Skrzynka tylna radiostacji z akumulatorem: pudełko obok komory, otwarte ku profilowi przez okno."""

from ..rdzen import akumulator as aku, radio_plecy as tyl, wkrety
from ..rdzen.przestrzen import SWIAT
from . import obudowa
from .akumulator import PASEK, ROWEK, GL_ROWKA, WYS_PASKA, z_nozkami
from .prymitywy import W, bryla, drut_prostokata, oczysc, polozenie, utrwal_polozenie
from ..rdzen.ksztalty import OTWOR, pudlo
import Part

ROWEK_OD_OKNA = 2.4               # oś uszczelki dookoła okna
RYFEL_GL, RYFEL_SZER, RYFEL_ODSTEP = 1.2, 3.0, 7.0
RYFEL_OD_KONCA = 9.0              # rowki nie dochodzą do panelu, bo tam jest uszczelka i śruby


def _petla(okno, szer, z0, z1):
    x0, y0, x1, y1 = okno

    def slup(d, od, do):
        d += ROWEK_OD_OKNA
        return Part.Face(drut_prostokata(x0 - d, y0 - d, x1 + d, y1 + d, 4.0 + d, od)).extrude(W(0, 0, do - od))
    return slup(szer / 2, z0, z1).cut(slup(-szer / 2, z0 - 1, z1 + 1))


def _na_scianie(wym, s):
    """Z układu, w którym zero leży na licu tylnej ściany, a z patrzy ku przodowi."""
    s.Placement = polozenie(tyl.NA_PLASKO.przesuniety((0.0, wym.dl + tyl.SCIANA_TYLU, 0.0))).multiply(s.Placement)
    return utrwal_polozenie(s)


def uszczelka(plan):
    return _na_scianie(plan.szafka, _petla(plan.szafka.plecy.okno, PASEK, -GL_ROWKA, WYS_PASKA - GL_ROWKA))


def _ryfle(plan):
    """Rowki ku tyłowi na górze skrzynki; w druku stoją pionowo, więc nie potrzebują podpór."""
    wym = plan.szafka
    x0, x1 = wym.plecy.skrzynka
    od, do, lico = x0 + 11.0, x1 - 11.0, wym.h + wym.scianka
    ile = int((do - od) / RYFEL_ODSTEP)
    poczatek = (od + do - ile * RYFEL_ODSTEP) / 2
    return [bryla(pudlo("", OTWOR, poczatek + i * RYFEL_ODSTEP - RYFEL_SZER / 2, lico - RYFEL_GL, poczatek + i * RYFEL_ODSTEP + RYFEL_SZER / 2, lico + 1.0, -wym.plecy.glebokosc + RYFEL_OD_KONCA, 1.0, SWIAT)) for i in range(ile + 1)]


def skrzynka(plan, uwagi):
    wym, q = plan.szafka, plan.szafka.plecy
    panel, wkret = wym.panele["tyl"], plan.projekt["wkrety"][aku.SRUBA]
    s = obudowa.korpus(panel.plan, uwagi)
    s.Placement = polozenie(panel.uklad).multiply(s.Placement)
    s = utrwal_polozenie(s)
    otwor = (wkret["otwor"] + plan.p["kompensacja_otworow"]) / 2
    glebokosc = wkret["dlugosc"] - tyl.SCIANA_TYLU + wkrety.ZAPAS_CZUBKA
    dno = tyl.pietra.DNO_SKRZYNKI
    slupki = [Part.makeCylinder(tyl.R_SLUPKA, tyl.WYS_SLUPKA, W(x, z, -dno - tyl.WYS_SLUPKA + 0.2)) for x, z in q.sruby]
    s = s.fuse([_na_scianie(wym, a) for a in slupki])
    x0, y0, x1, y1 = q.okno
    usun = [Part.makeCylinder(otwor, glebokosc + 1, W(x, z, -glebokosc)) for x, z in q.sruby]
    usun += [bryla(pudlo("", OTWOR, x0, y0, x1, y1, -dno - 1.0, 1.0, SWIAT, r=4.0)), _petla(q.okno, ROWEK, -GL_ROWKA, 1.0)]
    usun += _ryfle(plan) if plan.p["aku_styl"] == "rowki" else []
    s = s.cut([_na_scianie(wym, a) for a in usun])
    nozki = [k for k in plan.wlasne if k.czesc == tyl.SKRZYNKA]
    return oczysc(z_nozkami(s, nozki) if nozki else s, "skrzynka tylna")


def czesci(plan, uwagi, wybrane=lambda nazwa: True):
    budowa = {tyl.SKRZYNKA: lambda: skrzynka(plan, uwagi), tyl.USZCZELKA: lambda: uszczelka(plan)}
    return {n: f() for n, f in budowa.items() if wybrane(n)}
