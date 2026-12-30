"""Wnętrze rury: wysuwana szuflada, szyny na krawędzie płytek i mocowanie do nich elektroniki.

Poziom z = 0 to wierzch szuflady, tak jak w prostokątnej obudowie wierzch dna.
Dzięki temu płytka przełożona z pudełka do rury zachowuje swoje mocowanie,
a zmienia się tylko część, z której wyrastają słupki.
"""

import math
from dataclasses import dataclass, field, replace

from . import mocowania, wkrety
from .ksztalty import DODAJ, OTWOR, PODCIECIE, pryzmat, pudlo, walec
from .przestrzen import SWIAT, Uklad, pudlo_swiata, zderzenie
from .umieszczenie import Umieszczony, umiesc
from enclosure_studio.jezyk import T

RODZAJE = {"szuflada": T("Wysuwana szuflada"), "szyny": T("Płytki na szynach"), "pusta": T("Bez prowadnic")}
NIEDOSTEPNE = ("wsporniki", "ramka", "przez_pokrywe", "pionowe")      # te sposoby opierają się o pokrywę albo płaskie ścianki
WARGA, ZACHODZI = 1.8, 2.0                  # szyna szuflady: grubość wargi i jej zakładka na płytę
MIN_ZAKLADKA, NAJWIEKSZA_ZAKLADKA = 1.0, 1.6      # szyna na krawędź płytki
OD_ELEMENTU = 0.15                          # tyle zostaje między wargą rowka a elementem płytki
GR_SANEK, SZER_WKLADKI = 3.0, 3.0
W_SZYNACH = {"auto": T("Dobierz"), "krawedz": T("Krawędzią w rowku"), "sanki": T("Na własnych sankach")}
NAJWYZSZY_ROWEK = 3.0                       # tyle elementów przy krawędzi może objąć rowek, zanim płytka zacznie w nim latać
GR_POLKI = 3.0                              # półka łącząca wargi z rurą
OPOR = 2.5                                  # ściana na końcu rowka, o którą opiera się płytka
OD_DEKIELKA = 0.4
NAJGRUBSZA_PLYTKA = 4.0
WZDLUZ = Uklad(((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))      # x układu = Y obudowy, y = Z obudowy, z = X obudowy


@dataclass
class Szuflada:
    gr: float
    polowa: float = 0.0          # połowa szerokości
    x0: float = 0.0
    x1: float = 0.0
    wciecia: list = field(default_factory=list)      # (x0, y0, x1, y1) miejsca na tylne części złączy dekielka


@dataclass(frozen=True)
class Plyta:
    """To, co jeździ w rowkach: sama płytka elektroniki albo jej sanki."""

    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float
    boki: tuple          # ((y krawędzi, znak, zakładka, z0, z1), …) z zakresem rowka
    sanki: bool = False


@dataclass(frozen=True)
class Szyna:
    """Para rowków na jedną płytę albo kilka takich samych, wsuwanych z tego samego końca."""

    koniec: str
    boki: tuple
    do: float            # położenie końca rowka wzdłuż rury
    elementy: tuple


# ------------------------------------------------------------------ płytki

def grubosc_szuflady(projekt):
    """Tulejki pod szufladą trzyma tylko ona sama, więc wkręt musi się w niej zazębić na wymaganej długości."""
    p, gr = projekt["parametry"], projekt["parametry"]["szuflada_gr"]
    for e in projekt["elementy"]:
        wkret = projekt["wkrety"].get({**projekt["definicje"][e["typ"]]["mocowanie"], **e["mocowanie"]}.get("wkret") or "wkret_2x10")
        if e["montaz"] == "spod" and p["rura_wnetrze"] == "szuflada" and wkret:
            gr = max(gr, wkret["min_zazebienie"])
    return gr


def umiesc_plytke(projekt, e, postac, gr):
    """Płytka na szufladzie albo odwrócona pod nią; jej wysokość liczy się od najbliższej powierzchni szuflady."""
    if e["montaz"] == "spod" and projekt["parametry"]["rura_wnetrze"] == "szuflada":
        postawa = {"lezy": "odwrocony", "odwrocony": "lezy"}.get(e["postawa"], e["postawa"])
        return umiesc(projekt, {**e, "montaz": "pokrywa", "postawa": postawa}, -gr, postac)
    return umiesc(projekt, {**e, "montaz": "dno"}, 0.0, postac)


def bez_otworow_w_boku(u):
    """W walcowej ściance nie ma otworów dla złączy płytek: mogą wyjść tylko przez dekielki. Zwraca (element, uwagi)."""
    uwagi, zlacza, ciche = [], [], []
    for z in u.zlacza:
        if not z.otwarte or z.sciana in ("x-", "x+"):
            zlacza.append(z)
            continue
        if z.rodzaj == "okno":
            uwagi.append(("blad", T("{0}: wyświetlacz nie dojdzie do okrągłej ścianki; użyj obudowy prostokątnej").format(z.nazwa)))
        elif z.rodzaj in ("dostep", "regulacja"):
            ciche.append(z.nazwa)
        else:
            uwagi.append(("blad", T("{0}: złącze płytki może wyjść tylko przez dekielek; obróć płytkę wzdłuż rury albo wybierz „Wtyczka w środku obudowy”").format(z.nazwa)))
        zlacza.append(replace(z, tryb="brak"))
    if ciche:
        uwagi.append(("informacja", T("{0}: zostają w środku rury, dojście jest po wysunięciu płytki").format(', '.join(ciche))))
    u.zlacza = zlacza
    return u, uwagi


def zamocuj(projekt, u, gr, najwezej=0.0):
    """(element, mocowanie, płyta w szynach albo None, uwagi). `najwezej` to połowa szerokości, przy której szyny miną złącza dekielków."""
    wnetrze = projekt["parametry"]["rura_wnetrze"]
    if wnetrze == "pusta":
        return u, mocowania.Mocowanie(), None, []
    if wnetrze == "szyny" and _wchodzi_krawedzia(u, projekt["parametry"]["luz_szyn"], najwezej):
        return u, mocowania.Mocowanie(), _plyta_z_plytki(u, projekt["parametry"]["luz_szyn"]), []
    rodzaj = u.postac.mocowanie(u.e["mocowanie"])["rodzaj"]
    try:
        if u.na_pokrywie:
            return *_na_tulejkach(projekt, u, gr, rodzaj), None, []
        if rodzaj in NIEDOSTEPNE:
            raise mocowania.BladMocowania(T("„{0}” wymaga płaskiej ścianki albo pokrywy; w rurze wybierz słupki, szyny, zatrzaski albo dociski").format(mocowania.NAZWY[rodzaj]))
        if wnetrze == "szuflada":
            u, m, uwagi = _na_plycie(projekt, u, gr, "szuflada")
            return u, m, None, uwagi
        u, m, uwagi = _na_plycie(projekt, u, GR_SANEK, f"sanki_{u.id}")
        return u, m, _sanki(u, m, projekt["parametry"]["luz_szyn"], najwezej), uwagi
    except mocowania.BladMocowania as blad:
        return u, mocowania.Mocowanie(), None, [("blad", str(blad))]


def _wchodzi_krawedzia(u, luz, najwezej):
    """Płytka jedzie krawędzią w rowku, gdy przy krawędziach nie ma pinów ani przewodów; w innym razie dostaje sanki."""
    wybor = u.e["mocowanie"].get("w_szynach", "auto")
    b = u.bryly[0]
    plaska = b.gora[2] - b.dol[2] <= NAJGRUBSZA_PLYTKA and b.uklad.prosty
    mija_zlacza = (b.gora[1] - b.dol[1]) / 2 >= najwezej - ZACHODZI + NAJWIEKSZA_ZAKLADKA or wybor == "krawedz"
    return wybor != "sanki" and plaska and mija_zlacza and None not in [_bok(u, znak, luz) for znak in (1, -1)]


def _na_plycie(projekt, u, gr, czesc):
    """Płyta jest cieńsza niż wkręt, więc płytka podnosi się na tyle, żeby czubek został w słupku."""
    warunki = {**projekt, "parametry": {**projekt["parametry"], "dno": gr}}
    granice, uwagi = {"dno": 0.0, "pokrywa": 1e4}, []
    m = mocowania.zbuduj(warunki, u.e, u.postac, u.uklad, granice, projekt["wkrety"])
    brak = max((w.polaczenie.brak for w in m.wkrety), default=0.0)
    if brak:
        brak = math.ceil(brak * 10 - 1e-6) / 10
        u = _podniesiona(u, brak)
        m = mocowania.zbuduj(warunki, u.e, u.postac, u.uklad, granice, projekt["wkrety"])
        uwagi.append(("informacja", T("płytka stoi {0:.1f} mm wyżej, niż wpisano, bo inaczej wkręt przebiłby płytę pod nią").format(brak)))
    m.ksztalty = [replace(k, czesc=czesc) if k.czesc == "korpus" else k for k in m.ksztalty]
    return u, m, uwagi + m.uwagi


def _podniesiona(u, o_ile):
    nowy = Umieszczony(u.e, u.postac, u.uklad.przesuniety((0.0, 0.0, o_ile)))
    nowy.zlacza = [replace(z, tryb=stare.tryb) for z, stare in zip(nowy.zlacza, u.zlacza)]
    return nowy


def _na_tulejkach(projekt, u, gr, rodzaj):
    """Pod szufladą słupki wymagałyby podpór, więc płytkę odsuwają osobne tulejki nałożone na wkręty."""
    otwory = u.postac.otwory()
    if rodzaj != "slupki" or not otwory:
        raise mocowania.BladMocowania(T("pod szufladą płytkę trzymają tylko wkręty z tulejkami, a do tego potrzebne są otwory; połóż ją na szufladzie"))
    wkret = projekt["wkrety"][u.postac.mocowanie(u.e["mocowanie"]).get("wkret") or "wkret_2x10"]
    (_, _, z0), (_, _, z1) = u.postac.baza()
    odstep = wkret["dlugosc"] - (z1 - z0) - gr
    if odstep < 1.0:
        raise mocowania.BladMocowania(T("{0} jest za krótki, żeby przejść przez płytkę, tulejkę i szufladę").format(wkret['nazwa']))
    spod = u.uklad.punkt((0.0, 0.0, z0))[2]
    u = _podniesiona(u, -gr - odstep - spod)
    m, czesc, e = mocowania.Mocowanie(), f"tulejki_{u.id}", u.id
    polaczenie = wkrety.Polaczenie(wkret, gr, gr, 0.0)
    for x, y, srednica in otwory:
        x_, y_, _ = u.uklad.punkt((x, y, 0.0))
        m.ksztalty += [walec(czesc, DODAJ, x_, y_, max(wkret["slupek"], wkret["przelot"] + 2.4) / 2, -gr - odstep, -gr, SWIAT, T("tulejka dystansowa"), e),
                       walec(czesc, OTWOR, x_, y_, wkret["przelot"] / 2, -gr - odstep - 1, -gr + 1, SWIAT, T("przelot tulejki"), e),
                       walec("szuflada", OTWOR, x_, y_, wkrety.srednica_otworu(wkret, projekt["parametry"]["kompensacja_otworow"]) / 2, -gr - 1, 1.0, SWIAT, T("otwór pod wkręt"), e)]
        m.wkrety.append(mocowania.Wkret(x, y, z1, -1, polaczenie, u.uklad, e))
        mocowania.sprawdz_otwor_plytki(m, wkret, srednica)
    return u, m


# ------------------------------------------------------------------ szuflada w rurze

def punkty_szuflady(gr, bryly):
    """Punkty (y, z), które muszą się zmieścić w rurze, żeby wargi szyn nie zahaczyły o nic, co stoi na szufladzie."""
    niskie = [b for b in bryly if b.dol[2] < WARGA + 0.4 and b.gora[2] > -gr - WARGA - 0.4]
    od, do = min((b.dol[1] for b in niskie), default=-8.0), max((b.gora[1] for b in niskie), default=8.0)
    zapas = ZACHODZI + 0.6
    return [(y, z) for y in (od - zapas, do + zapas) for z in (0.0, -gr)]


def polowa_szuflady(r, os_z, gr, luz):
    """Szuflada sięga prawie do ścianki rury na swojej wysokości."""
    dalej = max(abs(os_z), abs(os_z + gr))
    return math.sqrt(max(r * r - dalej * dalej, 0.0)) - luz - 0.2


def ksztalty_szuflady(rura, luz):
    s, y = rura.szuflada, rura.y
    wynik = [pudlo("szuflada", DODAJ, s.x0, y - s.polowa, s.x1, y + s.polowa, -s.gr, 0.0, SWIAT, "szuflada", r=1.0)]
    wynik += [pudlo("szuflada", OTWOR, *w, -s.gr - 1, 1.0, SWIAT, T("wcięcie szuflady"), r=1.0) for w in s.wciecia]
    for znak in (1, -1):
        a, b = sorted((y + znak * (s.polowa - ZACHODZI), y + znak * (rura.r + 1.0)))
        c, d = sorted((y + znak * (s.polowa - ZACHODZI - 1.0), y + znak * (s.polowa + luz)))
        wynik += [pudlo("korpus", DODAJ, a, -s.gr - luz - WARGA, b, luz + WARGA, rura.czolo("x-"), rura.czolo("x+"), WZDLUZ, T("szyna szuflady"), "szyny"),
                  pudlo("korpus", PODCIECIE, c, -s.gr - luz, d, luz, rura.czolo("x-") - 1, rura.czolo("x+") + 1, WZDLUZ, T("rowek szuflady"), "szyny")]
    return wynik


def wyciecia_plyty(czesc, zakres_x, zakres_z, wystajace):
    """Wycięcia w szufladzie albo sankach na to, co wystaje z dekielka: mufę anteny i wnękę uszczelki."""
    wynik, luz = [], 0.6
    for b in wystajace:
        if b.dol[2] < zakres_z[1] + luz and b.gora[2] > zakres_z[0] - luz and b.dol[0] < zakres_x[1] + luz and b.gora[0] > zakres_x[0] - luz:
            wynik.append(pudlo(czesc, OTWOR, b.dol[0] - 1.0, b.dol[1] - luz, b.gora[0] + luz, b.gora[1] + luz, zakres_z[0] - 1, zakres_z[1] + 1, SWIAT, T("wcięcie szuflady")))
    return wynik


def chwyt_dekielka(projekt, rura, d, przeszkody):
    """Kostka na tarczy, do której przykręca się szufladę: wyciągasz dekielek i wyjeżdża cała elektronika."""
    p, wkret, s = projekt["parametry"], projekt["wkrety"]["wkret_2x10"], rura.szuflada
    znak = 1.0 if d.koniec == "x+" else -1.0
    lico, czesc = (rura.x1 if znak > 0 else rura.x0), f"dekielek_{d.nazwa}"
    pol = wkrety.dobierz(wkret, s.gr, 1e3)
    szer = wkret["slupek"] + 1.0
    # Kostka sięga za wcięcie szuflady, bo dopiero tam jest co przykręcić.
    przy_koncu = [(x1 - s.x0 if znak < 0 else s.x1 - x0) for x0, _, x1, _ in s.wciecia if (x0 < s.x0 if znak < 0 else x1 > s.x1)]
    wys, dl = pol.glebokosc + wkrety.MIN_DNO, 9.0 + max(przy_koncu, default=0.0)
    x0, x1 = sorted((lico + znak * 0.4, lico - znak * dl))
    for odsuniecie in (0.6, 0.55, 0.65, 0.5, 0.7, 0.45, 0.4, 0.3, 0.75):
        pary = [rura.y + b * odsuniecie * s.polowa for b in (1, -1)]
        kostki = [pudlo_swiata((x0, y - szer / 2, -s.gr - wys), (x1, y + szer / 2, -s.gr - 0.1)) for y in pary]
        # Nad łbem musi zostać wolny słup na wkrętak: szufladę przykręca się od góry.
        leb, os = wkret["srednica_lba"] / 2 + 0.3, lico - znak * (dl - szer / 2)
        kostki += [pudlo_swiata((os - leb, y - leb, 0.05), (os + leb, y + leb, 60.0)) for y in pary]
        mieszcza_sie = all(math.hypot(abs(y - rura.y) + szer / 2, -s.gr - wys - rura.z) < rura.r - 0.5 for y in pary)
        if mieszcza_sie and not any(zderzenie(k, b) for k in kostki for b in przeszkody):
            break
    else:
        return [], [], [("blad", "", T("dekielek {0}: nie ma miejsca na przykręcenie szuflady; wybierz drugi dekielek albo zostaw szufladę luzem").format(T(d.nazwa)))]
    x, ksztalty = lico - znak * (dl - szer / 2), []
    for y in pary:
        otwor = wkrety.srednica_otworu(wkret, p["kompensacja_otworow"]) / 2
        ksztalty += [pudlo(czesc, DODAJ, x0, y - szer / 2, x1, y + szer / 2, -s.gr - wys, -s.gr - 0.1, SWIAT, T("chwyt szuflady")),
                     walec(czesc, OTWOR, x, y, otwor, -s.gr - pol.glebokosc, -s.gr + 1, SWIAT, T("otwór pod wkręt")),
                     walec("szuflada", OTWOR, x, y, wkret["przelot"] / 2, -s.gr - 1, 1.0, SWIAT, T("przelot szuflady"))]
    return ksztalty, [wkret, wkret], []


# ------------------------------------------------------------------ szyny na krawędzie płytek

def koniec_wsuwania(u, srodek):
    """Z której strony wsuwa się płytkę: od strony jej złącza, a bez złącza od bliższego końca."""
    wybor = u.e["mocowanie"].get("wsuwanie", "auto")
    if wybor in ("x-", "x+"):
        return wybor
    otwarte = [z.sciana for z in u.zlacza if z.otwarte and z.sciana in ("x-", "x+")]
    if otwarte:
        return otwarte[0]
    b = u.bryly[0]
    return "x-" if (b.dol[0] + b.gora[0]) / 2 <= srodek + 0.01 else "x+"


def _plyta_z_plytki(u, luz):
    b = u.bryly[0]
    return Plyta(b.dol[0], b.gora[0], b.dol[1], b.gora[1], b.dol[2], b.gora[2], tuple(_bok(u, znak, luz) for znak in (1, -1)))


def _sanki(u, m, luz, najwezej):
    """Płyta pod jedną płytką: na długość taka jak ona, na szerokość z miejscem na wargi rowków i na tył złączy dekielka."""
    bryly = [k.bryla() for k in m.ksztalty if k.dzialanie == DODAJ] + [b for b in u.wewnetrzne() if b.dol[2] < WARGA + 0.4]
    zapas, b = ZACHODZI + 0.6, u.bryly[0]
    y0, y1 = min([b.dol[1] + zapas] + [c.dol[1] for c in bryly]) - zapas, max([b.gora[1] - zapas] + [c.gora[1] for c in bryly]) + zapas
    brak = max(najwezej - (y1 - y0) / 2, 0.0)
    y0, y1 = y0 - brak, y1 + brak
    boki = tuple((y, znak, ZACHODZI, -GR_SANEK - luz, luz) for y, znak in ((y1, 1), (y0, -1)))
    mocujace = [k.bryla() for k in m.ksztalty if k.dzialanie == DODAJ]
    x0, x1 = min([b.dol[0]] + [c.dol[0] for c in mocujace]), max([b.gora[0]] + [c.gora[0] for c in mocujace])
    return Plyta(x0, x1, y0, y1, -GR_SANEK, 0.0, boki, True)


def szyny(umieszczone, plyty):
    """([Szyna], uwagi) dla wszystkich płyt; takie same z jednego końca dzielą parę rowków."""
    wynik, uwagi = {}, []
    if not plyty:
        return [], []
    srodek = (min(q.x0 for q in plyty.values()) + max(q.x1 for q in plyty.values())) / 2
    for ident, q in plyty.items():
        u = umieszczone[ident]
        if not q.sanki and any(z1 - z0 > q.z1 - q.z0 + 1.0 for *_, z0, z1 in q.boki):
            uwagi.append(("informacja", ident, T("rowek jest wyższy od płytki, bo omija elementy przy jej krawędzi; płytka może mieć w nim lekki luz")))
        koniec = koniec_wsuwania(u, srodek)
        klucz = (koniec, *(round(v, 2) for bok in q.boki for v in bok))
        do = q.x1 + 0.3 if koniec == "x-" else q.x0 - 0.3
        stara = wynik.get(klucz)
        if stara:
            do = max(do, stara.do) if koniec == "x-" else min(do, stara.do)
        wynik[klucz] = Szyna(koniec, q.boki, do, (stara.elementy if stara else ()) + (ident,))
    return list(wynik.values()), uwagi


def bryly_sanek(plyty):
    return [pudlo_swiata((q.x0, q.y0, q.z0), (q.x1, q.y1, q.z1), "sanki") for q in plyty.values() if q.sanki]


def ksztalty_sanek(plyty):
    return [pudlo(f"sanki_{i}", DODAJ, q.x0, q.y0, q.x1, q.y1, q.z0, q.z1, SWIAT, "sanki", i, 0.8) for i, q in plyty.items() if q.sanki]


def _bok(u, znak, luz):
    """(krawędź, znak, zakładka, z0, z1) rowka: najmniejszy, który omija elementy stojące przy krawędzi; None, gdy żaden."""
    b = u.bryly[0]
    krawedz = b.gora[1] if znak > 0 else b.dol[1]
    proby, zakladka = [], NAJWIEKSZA_ZAKLADKA
    while zakladka >= MIN_ZAKLADKA - 1e-6:
        granica = krawedz - znak * (zakladka + OD_ELEMENTU)
        blisko = [c for c in u.wewnetrzne()[1:] if (c.gora[1] > granica if znak > 0 else c.dol[1] < granica)]
        z0, z1 = min([b.dol[2]] + [c.dol[2] for c in blisko]), max([b.gora[2]] + [c.gora[2] for c in blisko])
        proby.append(((z1 - z0) - (b.gora[2] - b.dol[2]), -zakladka, z0, z1))
        zakladka -= 0.2
    nadmiar, zakladka, z0, z1 = min(proby)
    return (krawedz, znak, -zakladka, z0 - luz, z1 + luz) if nadmiar <= NAJWYZSZY_ROWEK else None


def punkty_szyn(lista, luz):
    """Za krawędzią płytki musi się jeszcze zmieścić ścianka rowka."""
    return [(krawedz + znak * (luz + 0.9), z) for s in lista for krawedz, znak, _, z0, z1 in s.boki for z in (z0, z1)]


def ksztalty_szyn(rura, luz):
    wynik = []
    for n, s in enumerate(rura.szyny):
        znak_x = 1.0 if s.koniec == "x-" else -1.0
        czolo, koniec, grupa = rura.czolo(s.koniec), s.do + znak_x * OPOR, T("szyna {0}").format(n + 1)
        for krawedz, znak, zakladka, z0, z1 in s.boki:
            srodek, sciana = (z0 + z1) / 2, rura.y + znak * (rura.r + 1.0)
            tip, plecy = krawedz - znak * zakladka, krawedz + znak * (luz + 1.6)
            y0, y1 = sorted((tip, plecy))
            x0, x1 = sorted((czolo, koniec))
            wynik.append(pudlo("korpus", DODAJ, x0, y0, x1, y1, z0 - WARGA, z1 + WARGA, SWIAT, T("szyna płytki"), grupa))
            y0, y1 = sorted((plecy - znak * 0.5, sciana))
            wynik.append(pudlo("korpus", DODAJ, x0, y0, x1, y1, srodek - GR_POLKI / 2, srodek + GR_POLKI / 2, SWIAT, T("półka szyny"), grupa))
            # Szyna zaczyna się w połowie rury, a rura drukuje się na stojąco: bez skosu 45° wisiałaby w powietrzu.
            dl = abs(sciana - tip)
            wynik.append(pryzmat("korpus", DODAJ, _trojkat(koniec, tip, sciana, znak_x * dl), srodek - GR_POLKI / 2, srodek + GR_POLKI / 2, SWIAT, T("skos szyny"), grupa))
            for zs, h in ((z0 - WARGA, srodek - z0 + WARGA), (srodek, z1 + WARGA - srodek)):
                wynik.append(pryzmat("korpus", DODAJ, _trojkat(koniec, tip, plecy, znak_x * abs(plecy - tip)), zs, zs + h, SWIAT, T("skos szyny"), grupa))
            y0, y1 = sorted((tip - znak * 1.0, krawedz + znak * luz))
            x0, x1 = sorted((czolo - znak_x, s.do))
            wynik.append(pudlo("korpus", PODCIECIE, x0, y0, x1, y1, z0, z1, SWIAT, T("rowek płytki"), grupa))
    return wynik


def _trojkat(x, tip, sciana, dl):
    """Trójkąt podpierający początek szyny: przy ściance rury dłuższy, przy krawędzi płytki schodzi do zera."""
    punkty = [(x, tip), (x, sciana), (x + dl, sciana)]
    pole = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(punkty, punkty[1:] + punkty[:1]))
    return punkty if pole > 0 else punkty[::-1]


def dystanse(rura, plyty, przeszkody):
    """Wkładki w rowkach między płytką a dekielkiem: bez nich płytka jeździłaby wzdłuż rury."""
    wynik = []
    for s in rura.szyny:
        znak = 1.0 if s.koniec == "x-" else -1.0
        # Od dekielka w głąb: każda płytka opiera się o wkładkę, która stoi przed nią.
        kolejne = sorted(s.elementy, key=lambda i: znak * plyty[i].x0)
        poprzednia = rura.czolo(s.koniec) - znak * (rura.dekielki[s.koniec].tk - OD_DEKIELKA)
        for ident in kolejne:
            q = plyty[ident]
            krawedz = q.x0 if znak > 0 else q.x1
            if znak * (krawedz - poprzednia) > 1.5:
                wynik += _wkladka(ident, q, poprzednia, krawedz - znak * 0.3, znak, przeszkody)
            poprzednia = q.x1 + 0.3 if znak > 0 else q.x0 - 0.3
    return wynik


def _wkladka(ident, q, od, do, znak, przeszkody):
    czesc, (y0, y1), (z0, z1) = f"dystans_{ident}", (q.y0, q.y1), (q.z0, q.z1)
    x0, x1 = sorted((od, do))
    wynik = [pudlo(czesc, DODAJ, x0, a, x1, a + SZER_WKLADKI, z0, z1, SWIAT, "dystans", ident) for a in (y0, y1 - SZER_WKLADKI)]
    poprzeczka = sorted((od, od + znak * min(5.0, x1 - x0)))
    bryla = pudlo_swiata((poprzeczka[0], y0 + SZER_WKLADKI - 0.5, z0), (poprzeczka[1], y1 - SZER_WKLADKI + 0.5, z1))
    if not any(zderzenie(bryla, c, 0.3) for c in przeszkody):
        wynik.append(pudlo(czesc, DODAJ, poprzeczka[0], y0 + SZER_WKLADKI - 0.5, poprzeczka[1], y1 - SZER_WKLADKI + 0.5, z0, z1, SWIAT, "dystans", ident))
    return wynik


def kolizje_wsuwania(rura, umieszczone):
    """Czy każda płytka przejdzie drogę od końca rury do swojego miejsca."""
    for s in rura.szyny:
        for ident in s.elementy:
            u, czolo = umieszczone[ident], rura.czolo(s.koniec)
            for inna in rura.szyny:
                if inna is s:
                    continue
                if any(_na_drodze(b, czolo, s.koniec, inna, rura) for b in u.sztywne()):
                    nazwy = ", ".join(umieszczone[i].e["nazwa"] for i in inna.elementy)
                    yield "blad", ident, T("płytki nie da się wsunąć, bo na drodze jest szyna: {0}; wsuwaj ją z drugiej strony albo zmień wysokość").format(nazwy)
                    break
            for inny in umieszczone.values():
                if inny.id not in s.elementy and not any(z.panelowe for z in inny.zlacza) and _mija(u, inny, s.koniec):
                    yield "informacja", ident, T("wsuń przed „{0}”, bo potem droga będzie zajęta").format(inny.e['nazwa'])


def _na_drodze(b, czolo, koniec, inna, rura):
    x0, x1 = sorted((czolo, b.gora[0] if koniec == "x-" else b.dol[0]))
    droga = pudlo_swiata((x0, b.dol[1], b.dol[2]), (x1, b.gora[1], b.gora[2]))
    a0, a1 = sorted((rura.czolo(inna.koniec), inna.do))
    for krawedz, znak, zakladka, z0, z1 in inna.boki:
        y0, y1 = sorted((krawedz - znak * zakladka, rura.y + znak * rura.r))
        srodek = (z0 + z1) / 2
        if zderzenie(droga, pudlo_swiata((a0, y0, srodek - GR_POLKI / 2), (a1, y1, srodek + GR_POLKI / 2)), -0.05):
            return True
        c0, c1 = sorted((krawedz - znak * zakladka, krawedz + znak * 1.6))
        if any(zderzenie(droga, pudlo_swiata((a0, c0, h0), (a1, c1, h1)), -0.05) for h0, h1 in ((z0 - WARGA, z0), (z1, z1 + WARGA))):
            return True
    return False


def _mija(u, inny, koniec):
    """Czy między płytką a jej końcem rury stoi inny element, którego obrys zachodzi na jej drogę."""
    for b in u.sztywne():
        for c in inny.sztywne():
            przed = c.gora[0] <= b.dol[0] + 0.1 if koniec == "x-" else c.dol[0] >= b.gora[0] - 0.1
            if przed and b.dol[1] < c.gora[1] and c.dol[1] < b.gora[1] and b.dol[2] < c.gora[2] and c.dol[2] < b.gora[2]:
                return True
    return False
