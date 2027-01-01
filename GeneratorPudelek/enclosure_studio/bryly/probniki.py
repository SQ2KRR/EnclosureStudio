"""Próbniki do dobrania otworów, szyn, zatrzasków i uszczelki na własnej drukarce.

Wartości startowe w bibliotece są typowe, a nie zmierzone na tej drukarce,
więc przed drukiem całej obudowy warto poświęcić kwadrans na próbnik.
"""

from types import SimpleNamespace

import Part

from ..rdzen import dioda, dlawik, gniazdo_anteny, przycisk
from ..rdzen import uszczelka as obl
from ..rdzen.biblioteka import Biblioteka, Postac
from ..rdzen.ksztalty import DODAJ, OTWOR, Ksztalt
from ..rdzen.mocowania import GRUBOSC_ZACZEPU, ZACHODZENIE
from ..rdzen.projekt import postac
from ..rdzen.przestrzen import SWIAT, Uklad
from . import gwint, koszyk, napisy, radio, rura, szafka
from .uszczelki import odcinek as odcinek_uszczelki
from .prymitywy import W, grupy, oczysc, otwory as wyciecia_z, polacz, slup_prostokata
from enclosure_studio.jezyk import T, znak

PODSTAWA = 2.4
RODZAJE = {
    "otwory_2": T("Otwory pod wkręt Ø2 (1,5–2,1)"), "otwory_3": T("Otwory pod wkręt Ø3 (2,4–3,0)"),
    "szyny": T("Szerokość szyn i luz płytki"), "zatrzaski": T("Wysokość zaczepów"), "uszczelka": T("Rowek i ścisk uszczelki"),
    "gwint": T("Gwint pod dławik (trzy luzy)"), "gwint_anteny": T("Gniazdo do anteny G 1/2 (trzy luzy)"), "gwint_dekielka": T("Gwint dekielka rury (trzy luzy)"), "szuflada": T("Prowadnice szuflady (trzy luzy)"), "palak": T("Zęby pałąka i gwint na boku radiostacji"), "przyciski": T("Drukowane przyciski (trzy luzy, dwie grubości)"),
    "diody": T("Światła diod: prześwit i światłowody"), "koszyk": T("Łoże i obejma koszyka 18650"),
    "pokrywa": T("Plaster pokrywy (okno i otwory)"), "zlacza": T("Wycinek ścianki ze złączami"),
    "faktury": T("Wieża ze wszystkimi fakturami"), "faktura_pokrywy": T("Kawałek pokrywy z fakturą i ramkami"),
}


def _podstawka(dl, szer):
    return slup_prostokata(0, 0, dl, szer, 2.0, 0, PODSTAWA)


def _podpis(tekst, wys, x, y, z=PODSTAWA):
    return napisy.bryla_napisu(tekst, wys, x, y, z - 0.5, z + 0.5)


def _liczba(x, miejsca=1):
    return f"{x:.{miejsca}f}".replace(".", znak())


def otwory(srednice, slupek, wysokosc, kompensacja=0.0):
    """Rząd słupków z otworami o kolejnych średnicach; wkręt ma wejść pewnie i nie rozepchnąć słupka."""
    krok, szer = slupek + 7.0, slupek + 14.0
    s = _podstawka(krok * len(srednice) + 4, szer)
    slupki, wyciecia = [], []
    for i, d in enumerate(srednice):
        x, y = 2 + krok * (i + 0.5), szer - slupek / 2 - 3
        slupki.append(Part.makeCylinder(slupek / 2, wysokosc, W(x, y, PODSTAWA - 0.4)))
        wyciecia.append(Part.makeCylinder((d + kompensacja) / 2, wysokosc, W(x, y, PODSTAWA)))
        wyciecia.append(_podpis(_liczba(d), 3.6, x, 5.0))
    return oczysc(s.multiFuse(slupki).cut(wyciecia), T("próbnik otworów"))


def szyny(szerokosc_plytki, grubosc, luzy=(0.1, 0.2, 0.3, 0.4, 0.5)):
    """Pary prowadnic dla rosnącego luzu na stronę; płytkę przykłada się po kolei."""
    krok, szer = 14.0, szerokosc_plytki + 20.0
    s = _podstawka(krok * len(luzy) + 12, szer)
    dodane, wyciecia = [], []
    for i, luz in enumerate(luzy):
        x, y = 12 + krok * i, 10.0
        for y0 in (y - luz - 1.6, y + szerokosc_plytki + luz):
            dodane.append(Part.makeBox(10, 1.6, 3 + grubosc + 0.4, W(x, y0, PODSTAWA - 0.4)))
        for y0 in (y + 4.0, y + szerokosc_plytki - 6.4):
            dodane.append(Part.makeBox(10, 2.4, 3.4, W(x, y0, PODSTAWA - 0.4)))
        wyciecia.append(_podpis(_liczba(luz), 3.2, x + 5, 4.0))
    return oczysc(s.multiFuse(dodane).cut(wyciecia), T("próbnik szyn"))


def zatrzaski(wysokosc_zaczepu, odstep, poprawki=(-0.2, 0.0, 0.2, 0.4)):
    """Zaczepy o różnej wysokości noska; dobry trzyma płytkę bez luzu i nie pęka."""
    krok = 14.0
    s = _podstawka(krok * len(poprawki) + 4, 26)
    dodane, wyciecia = [], []
    for i, d in enumerate(poprawki):
        x, h = 5 + krok * i, PODSTAWA + odstep + wysokosc_zaczepu + d
        u, y = 0.3 + ZACHODZENIE, 20.0
        p = [(y, PODSTAWA - 0.4), (y + GRUBOSC_ZACZEPU, PODSTAWA - 0.4), (y + GRUBOSC_ZACZEPU, h + 2), (y + 0.3, h + 2), (y - u, h + 0.5), (y - u, h), (y, h)]
        punkty = [W(x, a, b) for a, b in p]
        dodane.append(Part.Face(Part.makePolygon(punkty + punkty[:1])).extrude(W(8, 0, 0)))
        dodane.append(Part.makeBox(8, 2.4, odstep + 0.4, W(x, y - 8, PODSTAWA - 0.4)))
        znak = "+" if d > 0 else ""
        wyciecia.append(_podpis(znak + _liczba(d), 3.2, x + 4, 5.0))
    return oczysc(s.multiFuse(dodane).cut(wyciecia), T("próbnik zatrzasków"))


def uszczelki(p, sciski=(10, 15, 20, 25)):
    """Odcinki rowka dla kolejnych ścisków; osobno pasek uszczelki do włożenia."""
    krok, dl = 14.0, 40.0
    s = slup_prostokata(0, 0, krok * len(sciski) + 4, dl + 12, 2.0, 0, 6.0)
    wyciecia = []
    for i, scisk in enumerate(sciski):
        r = obl.rowek(p["uszczelka_przekroj"], p["uszczelka_szer"], p["uszczelka_wys"], scisk, p["uszczelka_wypelnienie_rowka"])
        x = 2 + krok * (i + 0.5)
        if r.glebokosc:
            wyciecia.append(Part.makeBox(r.szerokosc, dl, r.glebokosc + 1, W(x - r.szerokosc / 2, 10, 6 - r.glebokosc)))
        wyciecia.append(_podpis(f"{scisk}%", 3.2, x, 4.0, 6.0))
    pasek = odcinek_uszczelki(p["uszczelka_przekroj"], p["uszczelka_szer"], p["uszczelka_wys"], dl - 1)
    pasek.translate(W(-10, 10.5, 0))
    return oczysc(s.cut([w for w in wyciecia if w]), T("próbnik uszczelki")), pasek


def gwinty_dlawika(q, luz):
    return _gwinty(q, luz, dlawik.promien_czola(q), q["gwint_dl"] + dlawik.ZAPAS_GWINTU, dlawik.zarys(q))


def gwinty_anteny(q, luz):
    """Czoło mieści całą uszczelkę anteny, więc na próbniku widać też, jak dolega do wydruku."""
    return _gwinty(q, luz, q["pole_sr"] / 2, q["mufa_dl"], gniazdo_anteny.zarys(q))


def _gwinty(q, luz, r, dl, zarys, poprawki=(-0.1, 0.0, 0.1)):
    """Trzy gwinty o rosnącym luzie. Oś leży poziomo, tak jak w ściance obudowy, bo tak samo opadną zwoje."""
    krok, wys = 2 * r + 2, 2 * r + PODSTAWA
    s = slup_prostokata(0, 0, krok * len(poprawki) + 2, dl, 0, 0, wys)
    wyciecia, luzy = [], [max(luz + d, 0.0) for d in poprawki]
    poziomo = ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))        # oś z układu biegnie wzdłuż +y
    for i, x in enumerate(luzy):
        u = Uklad(poziomo, (1 + krok * (i + 0.5), 0.0, PODSTAWA + r))
        s = gwint.natnij(s, Ksztalt("korpus", OTWOR, "gwint", (0.0, 0.0, q["gwint_rdzen"] / 2 + x, q["gwint_sr"] / 2 + x, q["gwint_skok"], zarys), -q["gwint_skok"], dl + q["gwint_skok"], u, T("próbnik gwintu")))
        glebokosc, faza = (q["gwint_sr"] - q["gwint_rdzen"]) / 2, dlawik.FAZA
        wyciecia += wyciecia_z([Ksztalt("korpus", OTWOR, "walec", (0.0, 0.0, q["gwint_rdzen"] / 2 + x), -1.0, dl + 1.0, u),
                                Ksztalt("korpus", OTWOR, "walec", (0.0, 0.0, q["gwint_rdzen"] / 2 + x), glebokosc + faza, -0.01, u, rozszerzenie=glebokosc + faza)])
        wyciecia.append(_podpis(_liczba(x, 2), 3.6, 1 + krok * (i + 0.5), dl / 2, wys))
    return oczysc(s.cut(wyciecia), T("próbnik gwintu"))


def przyciski(p, luzy=(0.15, 0.25, 0.35), nad_plytka=7.0):
    """Płytka z prowadnicami oraz po jednym przycisku i pierścieniu z każdej grubości, z tych samych kształtów co w obudowie."""
    krok, wynik, ksztalty = 18.0, [], []
    for rzad, (rozmiar, (_, glowka)) in enumerate(przycisk.ROZMIARY.items()):
        for i, luz in enumerate(luzy):
            z = SimpleNamespace(ident=rozmiar, element=str(i), nazwa=T("próbnik"), ustawienia={"przycisk": {"glowka_sr": glowka}})
            u = Uklad(SWIAT.obrot, (krok * (i + 0.5), krok * (rzad + 0.5) + 6.0, 0.0))
            nowe, _ = przycisk.ksztalty({**p, "luz_prowadnicy": luz, "uszczelnienie": False}, z, nad_plytka, nad_plytka + p["pokrywa"], u, krok / 2)
            ksztalty += [k for k in nowe if k.czesc == "pokrywa"]
            if i == 1:
                wynik += [(f"{T('Przycisk') if n == 0 else T('Pierścień')} {rozmiar}", _z_ksztaltow([k for k in nowe if k.czesc == czesc])) for n, czesc in enumerate(przycisk.nazwy_czesci(z))]
    plytka = slup_prostokata(0, 0, krok * len(luzy), 2 * krok + 6, 2.0, nad_plytka, nad_plytka + p["pokrywa"])
    podpisy = [_podpis(_liczba(luz, 2), 3.6, krok * (i + 0.5), 4.0, nad_plytka + p["pokrywa"]) for i, luz in enumerate(luzy)]
    plytka = plytka.multiFuse(grupy([k for k in ksztalty if k.dzialanie == DODAJ])).cut(wyciecia_z(ksztalty) + podpisy)
    # Licem do dołu, żeby prowadnice stały na płytce.
    plytka.rotate(W(), W(1, 0, 0), 180)
    return [(T("Płytka z prowadnicami"), oczysc(plytka, T("próbnik przycisków"))), *wynik]


def diody(p, grubosci=(0.4, 0.6, 0.8, 1.0), luzy=(0.05, 0.1, 0.2)):
    """Płytka z prześwitami od spodu i otworami na filament 1,75 mm; licem na stole, jak pokrywa obudowy."""
    krok, wys = 12.0, max(p["pokrywa"], 2.0)
    dl = krok * max(len(grubosci), len(luzy))
    s = slup_prostokata(0, 0, dl, 34, 2.0, 0, wys)
    wyciecia = []
    for i, g in enumerate(grubosci):
        x = krok * (i + 0.5)
        wyciecia += [Part.makeBox(3, 3, wys, W(x - 1.5, 24, g)), _podpis(_liczba(g), 3.6, x, 19.5, wys)]
    for i, luz in enumerate(luzy):
        x = krok * (i + 0.5)
        wyciecia += [Part.makeCylinder(dioda.FILAMENT / 2 + luz + p["kompensacja_otworow"] / 2, wys + 2, W(x, 11, -1)), _podpis(_liczba(luz, 2), 3.6, x, 5.0, wys)]
    return oczysc(s.cut(wyciecia), T("próbnik diod"))


def _z_ksztaltow(ksztalty):
    s, wyciecia = polacz(grupy([k for k in ksztalty if k.dzialanie != OTWOR])), wyciecia_z(ksztalty)
    return oczysc(s.cut(wyciecia) if wyciecia else s, T("próbnik"))


def plaster_pokrywy(plan, pokrywa, grubosc=1.0):
    """Plaster od wewnętrznej strony pokrywy: widać na nim okno i otwory pokrywy."""
    x0, y0, x1, y1 = plan.obrys_zewnetrzny
    ciecie = Part.makeBox(x1 - x0 + 2, y1 - y0 + 2, grubosc, W(x0 - 1, y0 - 1, plan.wnetrze.h))
    return pokrywa.common(ciecie)


def wycinek_zlaczy(plan, korpus, sciana, zapas=3.0):
    """Ścianka ze złączami z kawałkiem dna i mocowaniami przy niej."""
    zlacza = [z for z in plan.zlacza() if z.otwarte and z.sciana == sciana and z.rodzaj != "okno"]
    if not zlacza:
        return None
    x0, y0, x1, y1 = plan.obrys_zewnetrzny
    i = 1 if sciana[0] == "x" else 0
    od, do = min(z.punkt[i] for z in zlacza) - 14, max(z.punkt[i] for z in zlacza) + 14
    gora = max(z.punkt[2] + _polowa_wysokosci(z) for z in zlacza) + zapas
    glebokosc = 16.0
    if i == 1:
        a = x1 - glebokosc if sciana == "x+" else x0 - 1
        kostka = Part.makeBox(glebokosc + 1, do - od, gora + plan.p["dno"], W(a, od, -plan.p["dno"]))
    else:
        a = y1 - glebokosc if sciana == "y+" else y0 - 1
        kostka = Part.makeBox(do - od, glebokosc + 1, gora + plan.p["dno"], W(od, a, -plan.p["dno"]))
    s = korpus.common(kostka)
    return max(s.Solids, key=lambda b: b.Volume) if s.Solids else None


def _polowa_wysokosci(z):
    k = z.wtyczka or z.gniazdo
    return k.get("wys", k.get("srednica")) / 2


def zbuduj(rodzaj, projekt, zespol=None):
    """Zwraca listę (nazwa, bryła albo siatka) dla wybranego próbnika."""
    p, wk = projekt["parametry"], projekt["wkrety"]
    if rodzaj in ("faktury", "faktura_pokrywy"):
        from . import probki_faktur      # wymaga numpy, a pozostałe próbniki nie
        siatka = (probki_faktur.wieza if rodzaj == "faktury" else probki_faktur.kawalek_pokrywy)(projekt)
        return [(RODZAJE[rodzaj], siatka.do_mesh())]
    if rodzaj == "otwory_2":
        return [(T("Próbnik Ø2"), otwory([1.5 + 0.1 * i for i in range(7)], wk["wkret_2x10"]["slupek"], 10.0, p["kompensacja_otworow"]))]
    if rodzaj == "otwory_3":
        return [(T("Próbnik Ø3"), otwory([2.4 + 0.1 * i for i in range(7)], wk["wkret_3x10"]["slupek"], 11.0, p["kompensacja_otworow"]))]
    if rodzaj == "szyny":
        return [(T("Próbnik szyn"), szyny(*_plytka_na_szynach(projekt)))]
    if rodzaj == "zatrzaski":
        return [(T("Próbnik zatrzasków"), zatrzaski(4.3, 5.0))]
    if rodzaj == "uszczelka":
        rowki, pasek = uszczelki(p)
        return [(T("Próbnik rowków"), rowki), (T("Pasek uszczelki TPU"), pasek)]
    if rodzaj == "gwint":
        nazwa, q = _dlawik(projekt)
        return [(T("Próbnik gwintu {0}").format(nazwa), gwinty_dlawika(q, p["luz_gwintu"]))]
    if rodzaj == "gwint_anteny":
        s, w_pokrywie = gwinty_anteny(_gniazdo_anteny(projekt), p["luz_anteny"]), _antena_w_pokrywie(projekt)
        if w_pokrywie:
            s.rotate(W(), W(1, 0, 0), -90)      # w pokrywie oś gwintu stoi pionowo, a zwoje drukowane inaczej wychodzą inaczej
        return [(T("Próbnik gniazda anteny G 1/2 do {0}").format('pokrywy' if w_pokrywie else T('ścianki')), s)]
    if rodzaj == "gwint_dekielka":
        return rura.probnik_gwintu(projekt)
    if rodzaj == "szuflada":
        return szafka.probnik(projekt)
    if rodzaj == "palak":
        return radio.probnik_palaka(projekt)
    if rodzaj == "przyciski":
        return przyciski(p)
    if rodzaj == "diody":
        return [(T("Próbnik świateł diod"), diody(p))]
    if rodzaj == "koszyk":
        loze, obejma = koszyk.probka()
        return [(T("Próbka łoża 18650"), loze), (T("Próbka obejmy 18650"), obejma)]
    if zespol is None:
        raise ValueError(T("ten próbnik wymaga przeliczonej obudowy"))
    if zespol.plan.rura:
        raise ValueError(T("rura nie ma pokrywy ani płaskich ścianek; do przymierzenia złączy wydrukuj sam dekielek, jest wystarczająco mały"))
    if zespol.plan.szafka:
        raise ValueError(T("do przymierzenia złączy wydrukuj samą pokrywę albo jedną szufladę; są wystarczająco małe"))
    if rodzaj == "pokrywa":
        return [(T("Plaster pokrywy"), plaster_pokrywy(zespol.plan, zespol.czesci["pokrywa"]))]
    wycinki = [(T("Wycinek ścianki {0}").format(s), wycinek_zlaczy(zespol.plan, zespol.czesci["korpus"], s)) for s in ("x-", "x+", "y-", "y+")]
    return [(n, s) for n, s in wycinki if s]


def _dlawik(projekt):
    """Nazwa i gwint pierwszego dławika w projekcie; bez niego typowy PG11."""
    for e in projekt["elementy"]:
        f = postac(projekt, e)
        if "gwint_sr" in f.w:
            return e["nazwa"], f.w
    return "PG11", {"gwint_sr": 18.6, "gwint_skok": 25.4 / 18, "gwint_rdzen": 17.26, "klucz": 22.0, "gwint_dl": 8.0}


def _gniazdo_anteny(projekt):
    """Wymiary gniazda anteny z projektu, a bez niego z biblioteki."""
    dane = next((postac(projekt, e) for e in projekt["elementy"] if e["typ"] == "gniazdo_anteny_g12"), None)
    return (dane or Postac(Biblioteka().podzespoly["gniazdo_anteny_g12"])).w


def _antena_w_pokrywie(projekt):
    return any(e["typ"] == "gniazdo_anteny_g12" and e["montaz"] == "pokrywa" for e in projekt["elementy"])


def _plytka_na_szynach(projekt):
    """Szerokość i grubość pierwszej płytki na szynach; bez niej typowe ESP32."""
    for e in projekt["elementy"]:
        f = postac(projekt, e)
        if f.mocowanie(e["mocowanie"])["rodzaj"] in ("szyny", "zatrzaski"):
            od, do = f.baza()
            return do[1] - od[1], do[2] - od[2]
    return 28.5, 1.6
