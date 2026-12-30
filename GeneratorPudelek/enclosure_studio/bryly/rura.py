"""Bryły obudowy rurowej: rura z gwintami, dekielki i części wnętrza."""

import Part

from ..rdzen import dekielek, konstrukcja, projekt as pr
from ..rdzen.ksztalty import DODAJ, OTWOR, PODCIECIE
from . import gwint, napisy
from .prymitywy import BladBryly, W, bryla, grupy, oczysc, otwory, polacz, polozenie
from enclosure_studio.jezyk import T, znak

GWINTY = ("gwint", "gwint_zewn")
SCIANKA_TULEI = 2.2
NA_WIERZCHU = (T("opór dekielka"), T("kołnierz rury"), T("pole na boku"), T("kołnierz złącza"))


def _walec(rura, r, x0, x1):
    return Part.makeCylinder(r, x1 - x0, W(x0, rura.y, rura.z), W(1, 0, 0))


def korpus(plan, uwagi, z_gwintem=True):
    """Gwinty nacina się w pełnym wałku, a dopiero potem wierci środek: na cienkiej rurze jądro geometrii gubi zwoje."""
    rura = plan.rura
    x0, x1 = rura.czolo("x-"), rura.czolo("x+")
    swoje = [k for k in plan.ksztalty if k.czesc == "korpus"]
    walek = _walec(rura, rura.rz, x0, x1)
    dobudowki = [bryla(k) for k in swoje if k.opis in NA_WIERZCHU and k.dzialanie == DODAJ]
    if dobudowki:
        walek = walek.multiFuse(dobudowki).common(_walec(rura, 10 * rura.rz, x0, x1))
    for k in (k for k in swoje if k.rodzaj == "gwint_zewn" and z_gwintem):
        walek = gwint.natnij_na_walku(walek, k, _faza(k))
    skorupa = walek.cut([_walec(rura, rura.r, x0 - 1, x1 + 1)] + otwory([k for k in swoje if k.opis == "wybranie pola"]))
    wnetrze = grupy([k for k in swoje if k.opis not in NA_WIERZCHU and k.dzialanie in (DODAJ, PODCIECIE)])
    if wnetrze:
        # Szyny kończą się w ściance: przycięte do połowy jej grubości zrastają się z nią i nie wychodzą na zewnątrz.
        skorupa = skorupa.multiFuse([polacz(wnetrze).common(_walec(rura, rura.r + 0.5 * rura.sciana, x0, x1))])
    for k in (k for k in swoje if k.rodzaj == "gwint" and z_gwintem):
        skorupa = _z_tuleja(skorupa, k)
    wyciecia = otwory([k for k in swoje if k.rodzaj not in GWINTY and k.opis != "wybranie pola"]) + _napis(plan, uwagi)
    return oczysc(skorupa.cut(wyciecia) if wyciecia else skorupa, "rura")


def _z_tuleja(skorupa, k):
    """Gwint dławika nacięty w osobnej tulei i dopiero wstawiony w bok rury: na zakrzywionej ściance zwoje się nie udają."""
    x, y, _, r_szczyt, skok, _ = k.dane
    # Zakres zwojów wystaje o skok za oba końce tulei.
    od, do, r = min(k.z0, k.z1) + skok, max(k.z0, k.z1) - skok, r_szczyt + SCIANKA_TULEI
    ustaw = polozenie(k.uklad)
    wnetrze, tuleja = Part.makeCylinder(r, do - od, W(x, y, od)), Part.makeCylinder(r, do - od, W(x, y, od))
    wnetrze.Placement = tuleja.Placement = ustaw
    return skorupa.cut(wnetrze).fuse(gwint.natnij(tuleja, k))


def _faza(k):
    """Pierścień do ścięcia krawędzi czoła, które w układzie gwintu leży na z = 0: nakrętka łatwiej łapie gwint."""
    r, f = k.dane[3], dekielek.FAZA_RURY
    pierscien = Part.makeCylinder(r + 1, f + 1, W(0, 0, -f)).cut(Part.makeCone(r, r - f - 1, f + 1, W(0, 0, -f)))
    pierscien.Placement = polozenie(k.uklad)
    return pierscien


def _napis(plan, uwagi):
    k = plan.napis_rury
    if k is None:
        return []
    if plan.p["napis_gleb"] > plan.rura.sciana - 1.0:
        uwagi.append(("blad", "", T("napis jest za głęboki: pod literami zostanie mniej niż 1 mm ścianki rury")))
        return []
    x, y, _, wys, tekst = k.dane
    s = napisy.bryla_napisu(tekst, wys, x, y, k.z0, k.z1, plan.p["napis_czcionka"])
    return list(s.Solids) if s else []


def czesc(plan, nazwa, z_gwintem=True):
    """Dekielek, nakrętka, szuflada albo drobna część: suma dodanych kształtów, gwint, na końcu otwory."""
    swoje = [k for k in plan.ksztalty if k.czesc == nazwa]
    s = polacz(grupy([k for k in swoje if k.dzialanie in (DODAJ, PODCIECIE)]))
    zwoje = [k for k in swoje if k.rodzaj == "gwint" and z_gwintem]
    wyciecia = [k for k in swoje if k.dzialanie == OTWOR and k.rodzaj not in GWINTY]
    if not zwoje:
        narzedzia = otwory(wyciecia)
        return oczysc(s.cut(narzedzia) if narzedzia else s, nazwa)
    for k in zwoje:
        s = gwint.natnij(s, k)
    # Przy bryle ze zwojami jądro geometrii potrafi po cichu pominąć jedno z wielu narzędzi, więc duże otwory idą pojedynczo.
    for k in (k for k in wyciecia if k.opis != "żłobek"):
        s = s.cut(otwory([k]))
    zlobki = otwory([k for k in wyciecia if k.opis == "żłobek"])
    gotowa = oczysc(s.cut(zlobki) if zlobki else s, nazwa)
    if gotowa.Volume > czesc(plan, nazwa, False).Volume + 1.0:
        raise BladBryly(T("{0}: nie udało się wyciąć wnętrza").format(nazwa))
    return gotowa


def bez_zwojow(plan, czesci):
    """Te same części z gładkimi otworami w miejscu gwintów.

    Część wspólną bryły ze zwojami jądro geometrii liczy długo i z błędami, a do
    kontroli wystarczy materiał między zwojami, bo jest go tylko więcej.
    """
    zwoje = {k.czesc for k in plan.ksztalty if k.rodzaj in GWINTY}
    return {n: s if n not in zwoje else korpus(plan, [], False) if n == "korpus" else czesc(plan, n, False) for n, s in czesci.items()}


def obrot_do_druku(plan, klucz):
    """Kierunek części, który na stole drukarki ma patrzeć w dół."""
    if klucz == "korpus":
        # Na dole staje koniec z szerszym kołnierzem: lepiej trzyma się stołu.
        szerszy = max(plan.rura.dekielki.values(), key=lambda d: d.r_najwiekszy if d.rodzaj in dekielek.SRUBOWE else 0.0)
        return W(-1 if szerszy.koniec == "x-" else 1, 0, 0)
    if klucz.startswith("dekielek"):
        d = plan.rura.dekielki["x-" if klucz.endswith("lewy") else "x+"]
        if d.dodatkowa_dl:
            return W(1 if d.koniec == "x-" else -1, 0, 0)
    if klucz.startswith(("dekielek", "nakretka")):
        # Zewnętrznym licem na stole: gwint, chwyty i mufa rosną do góry bez podpór.
        return W(-1 if klucz.endswith(("lewy", "lewa")) else 1, 0, 0)
    if klucz.startswith(("uszczelka_lewa", "uszczelka_prawa", "uchwyt")):
        return W(1, 0, 0)
    return None


# ------------------------------------------------------------------ próbnik gwintu

def probnik_gwintu(projekt, odchylki=(-0.1, 0.0, 0.1)):
    """[(nazwa, bryła)]: krótki koniec rury i trzy nakrętki o różnym luzie, w średnicy z projektu."""
    rura = konstrukcja.zbuduj(projekt).rura if projekt["parametry"]["ksztalt"] == "rurowa" else None
    pusty = pr.nowy(T("Próbnik"))
    pusty["wkrety"] = projekt["wkrety"]
    pusty["parametry"].update({k: projekt["parametry"][k] for k in pr.RUROWE}, ksztalt="rurowa", rura_wnetrze="pusta", dekielek_lewy="wkrecany", dekielek_prawy="dwuczesciowy", rura_dl=0.0)
    if rura:
        pusty["parametry"]["rura_sr"] = 2 * rura.rz
    plan = konstrukcja.zbuduj(pusty)
    q = plan.rura
    koniec = q.czolo("x+") - q.dekielki["x+"].na_rurze - 3.0
    # Rurę skraca prosta płaszczyzna z dala od zwojów, bo cięcie przez gwint jądro geometrii psuje.
    dalej = Part.makeBox(1000, 1000, 1000, W(koniec - 1000, q.y - 500, q.z - 500))
    wynik = [(T("Koniec rury"), oczysc(korpus(plan, []).cut(dalej), T("koniec rury")))]
    luz = projekt["parametry"]["luz_dekielka"]
    for odchylka in odchylki:
        pusty["parametry"]["luz_dekielka"] = max(luz + odchylka, 0.05)
        plan = konstrukcja.zbuduj(pusty)
        nakretka, d = czesc(plan, "nakretka_prawa"), plan.rura.dekielki["x+"]
        wynik.append((T("Nakrętka, luz {0:.2f} mm").format(d.luz).replace(".", znak()), nakretka.cut(_kreski(plan.rura, d, 1 + odchylki.index(odchylka)))))
    for _, s in wynik:
        s.rotate(W(), W(0, 1, 0), 90)
    return wynik


def _kreski(rura, d, ile):
    """Jedna, dwie albo trzy kreski na licu nakrętki: napis byłby na tak wąskim brzegu nieczytelny."""
    lico, r = rura.x1 + d.grubosc, d.r_nakretki
    return [Part.makeBox(1.0, 1.2, 4.0, W(lico - 0.6, rura.y - 0.6 + 3.0 * (i - (ile - 1) / 2), rura.z + r - 5.0)) for i in range(ile)]
