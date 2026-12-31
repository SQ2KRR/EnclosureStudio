"""Korpus szafki: skorupa, prowadnice, tylna ścianka, szyb na przewody i dodatki na zewnątrz.

Szafka drukuje się na plecach, czołem do góry. Półki, listwy i żebra stoją wtedy
pionowo, więc nie potrzebują podpór, a jedyne mosty to okna na przewody.
"""

import math

from . import pietra, radiator, szuflada, wkrety
from .konstrukcja import pozycje
from .ksztalty import DODAJ, OTWOR, PODCIECIE, pryzmat, pudlo, walec
from .szuflada import NA_CZOLE, Z_BOKU
from enclosure_studio.jezyk import T

TYLY = {"pelny": T("Pełny"), "okna": T("Z oknami"), "otwarty": T("Otwarty"), "zdejmowany": T("Przykręcany")}
WYJSCIA = {"tyl_dol": T("Z tyłu na dole"), "tyl_gora": T("Z tyłu u góry"), "kazde": T("Z tyłu na każdym piętrze"), "bok": T("Z boku na dole"), "dol": T("Przez spód"), "gora": T("Przez górę"), "brak": T("Brak")}
WENTYLACJA = {"brak": T("Brak"), "boki": T("Boki"), "gora": T("Góra"), "wszystkie": T("Boki i góra")}
MOCOWANIA = {"brak": T("Stoi luzem"), "uszy_2": T("Dwa uszy"), "uszy_4": T("Cztery uszy"), "zawieszki": T("Zawieszki z tyłu")}
CZESC_TYLU, CZESC_POKRYWY = "tyl_szafki", "pokrywa_szafki"
POKRYWA = T("pokrywa obudowy")
ROZSTAW_SRUB = 90.0          # najdalej tyle od siebie stoją śruby pokrywy, żeby się nie wyginała
POD_LBEM = 3.0               # w grubszej pokrywie łeb śruby chowa się w zagłębieniu
PROG = 1.5                   # o tyle próg na półce wystaje ponad dno szuflady
SKORUPA = "skorupa"          # wspólny właściciel obrysu i komory: komorę wycina się tylko z niego, a nie z prowadnic
WTOPIENIE = 0.3
NAJSZERSZE_OKNO = 40.0       # tyle drukarka przeskakuje mostem bez podpór
OD_CZOLA, OD_BRZEGU = 18.0, 8.0      # pełny pas przegrody przy czole trzyma garb zatrzasku
CIENKO = 1.2
JEZYK_PRZED, JEZYK_ZA, JEZYK_GR, SZCZELINA = 5.0, 18.0, 2.4, 1.0     # długość 18 mm ugina się o ułamek milimetra przy sile kilku niutonów
OD_GORY, ZAWIESZKA = 14.0, 4.5       # położenie i promień otworu, w który wchodzi łeb wkręta w ścianie


def gl_kostek(grubosc):
    """Głębokość kostki na śrubę ścianki o podanej grubości, z zapasem na dowolną śrubę M3×10."""
    return max(10.0 - grubosc, 0.0) + wkrety.ZAPAS_CZUBKA + wkrety.MIN_DNO + 0.4


class Rysownik:
    """Dodaje kształty opisane w układzie szafki."""

    def __init__(self, plan, wym, v):
        self.plan, self.wym, self.v, self.przod, self.bok = plan, wym, v, v.zloz(NA_CZOLE), v.zloz(Z_BOKU)

    def dodaj(self, *ksztalty):
        self.plan.ksztalty += ksztalty

    def pudlo(self, dzialanie, x0, y0, z0, x1, y1, z1, opis, wlasciciel=""):
        self.dodaj(pudlo("korpus", dzialanie, x0, y0, x1, y1, z0, z1, self.v, opis, wlasciciel))

    def profil(self, dzialanie, x0, z0, x1, z1, y0, y1, opis, r=0.0, wlasciciel="", czesc="korpus"):
        """Prostokąt widziany z przodu, ciągnięty w głąb szafki."""
        self.dodaj(pudlo(czesc, dzialanie, x0, z0, x1, z1, -y1, -y0, self.przod, opis, wlasciciel, r))

    def otwor_z_przodu(self, x, z, r, y0, y1, opis, czesc="korpus"):
        self.dodaj(walec(czesc, OTWOR, x, z, r, -y1, -y0, self.przod, opis))

    def otwor_z_boku(self, y, z, r, x0, x1, opis):
        self.dodaj(walec("korpus", OTWOR, y, z, r, x0, x1, self.bok, opis))


def zbuduj(plan, wym, v):
    rys = Rysownik(plan, wym, v)
    for budowa in (_skorupa, _przegrody, _prowadnice, _okna_polek, _opory, _garby, _wkrety_blokad, _pokrywa, _tyl, _wyjscie, _zebra, _wentylacja, _mocowanie, _nozki):
        budowa(rys, wym, wym.p)


# ------------------------------------------------------------------ skorupa

def promien(wym):
    """Komora ma ostre naroża, bo stoją w nich szuflady, więc przy dużym promieniu ścianka w narożu robiłaby się cienka."""
    return min(wym.p["szafka_promien"], max((math.sqrt(2) * wym.scianka - CIENKO) / (math.sqrt(2) - 1), 0.0))


def _zamknieta(p):
    """Czy tylna ścianka jest zrośnięta z korpusem."""
    return p["szafka_tyl"] in ("pelny", "okna")


def _koniec(wym):
    """Dokąd sięgają półki i przegrody: wtopione w tylną ściankę albo równo z krawędzią, na której szafka stoi w druku."""
    return wym.yt + (WTOPIENIE if _zamknieta(wym.p) else 0.0)


def _skorupa(rys, wym, p):
    (x0, x1), (wx0, wx1) = wym.obrys_x, wym.wnetrze_x
    zamknieta = _zamknieta(p)
    rys.profil(DODAJ, x0, -wym.scianka, x1, wym.ztop + wym.scianka, wym.yf, wym.yz if zamknieta else wym.yt, T("obudowa"), promien(wym), SKORUPA)
    rys.profil(PODCIECIE, wx0, 0.0, wx1, wym.ztop, wym.yf - 1.0, wym.yt if zamknieta else wym.yt + 1.0, T("komora obudowy"), 0.0, SKORUPA)
    if promien(wym) < p["szafka_promien"] - 0.05:
        rys.plan.uwagi.append(("informacja", "", T("naroża obudowy mają promień {0:.1f} zamiast {1:.1f} mm, bo większy zostawiłby zbyt cienką ściankę").format(promien(wym), p["szafka_promien"])))


def obrys_czola(wym, q):
    """Obrys szafki we współrzędnych piętra: skrajne czoła dostają od niego te same zaokrąglone naroża."""
    x0, x1 = wym.obrys_x
    return pudlo("korpus", DODAJ, x0, -wym.scianka - q.z, x1, wym.ztop + wym.scianka - q.z, -1.0, q.scianka + 1.0, q.na_czole, r=promien(wym))


def _przegrody(rys, wym, p):
    """Ścianka między szufladami a szybem z boku, z oknem na każdym piętrze."""
    (wx0, wx1), t = wym.wnetrze_x, wym.polka
    for bok, x0, x1, szyb in (("x-", wym.xl - t, wym.xl, (wx0, wym.xl - t)), ("x+", wym.xp, wym.xp + t, (wym.xp + t, wx1))):
        if not wym.szyb(bok):
            continue
        rys.pudlo(DODAJ, x0, wym.yf, -WTOPIENIE, x1, _koniec(wym), wym.ztop + WTOPIENIE, T("przegroda szybu"))
        if wym.wpuszczane:
            rys.pudlo(DODAJ, szyb[0] - WTOPIENIE, wym.yf, -WTOPIENIE, szyb[1] + WTOPIENIE, wym.yf + wym.scianka, wym.ztop + WTOPIENIE, T("zaślepka szybu"))
        for q in wym.pietra:
            z0, z1 = q.z + _nad_prowadnica(q, wym), q.z + q.wys - 3.0
            if z1 - z0 >= 4.0:
                rys.dodaj(pudlo("korpus", OTWOR, wym.yf + OD_CZOLA, z0, wym.yt - OD_BRZEGU, z1, x0 - 0.5, x1 + 0.5, rys.bok, T("okno na przewody"), r=1.9))
            elif q.u("pietro_przepust") != "brak":
                rys.plan.uwagi.append(("ostrzezenie", "", T("{0}: jest za niskie na okno do szybu z boku; zwiększ jego wysokość albo wybierz szyb z tyłu").format(pietra.opis(rys.plan.projekt, q.nr))))


def _nad_prowadnica(q, wym):
    """Od tej wysokości nad spodem szuflady ściana komory jest gładka."""
    return q.dno + 3.0 + (wym.p["szafka_luz_pion"] + wym.polka if wym.skrzydlo else 1.5)


# ------------------------------------------------------------------ prowadnice

def _prowadnice(rys, wym, p):
    listwa, rodzaj = p["szafka_listwa"], p["szafka_prowadzenie"]
    koniec, przod = _koniec(wym), 0.3 if wym.wpuszczane else 0.0
    for q in wym.pietra:
        if q.nr > 1:
            z0, z1 = q.z - wym.polka, q.z
            if rodzaj == "polki":
                rys.pudlo(DODAJ, wym.xl - WTOPIENIE, wym.yf, z0, wym.xp + WTOPIENIE, koniec, z1, T("półka obudowy"))
            else:
                zasieg = 0.0 if wym.skrzydlo else listwa
                rys.pudlo(DODAJ, wym.xl - WTOPIENIE, wym.yf, z0, zasieg, koniec, z1, T("listwa obudowy"))
                rys.pudlo(DODAJ, wym.szer - zasieg, wym.yf, z0, wym.xp + WTOPIENIE, koniec, z1, T("listwa obudowy"))
        if wym.strefa and not wym.skrzydlo:
            # Próg na półce prowadzi szufladę po bokach, bo między nią a ścianką zostaje miejsce na śruby pokrywy.
            for x0, x1 in ((wym.xl - WTOPIENIE, -wym.luz), (wym.szer + wym.luz, wym.xp + WTOPIENIE)):
                rys.pudlo(DODAJ, x0, przod, q.z - WTOPIENIE, x1, koniec, q.z + q.dno + PROG, T("listwa obudowy"))
        if wym.skrzydlo:
            z0 = q.z + q.dno + p["szafka_luz_pion"]
            rys.pudlo(DODAJ, wym.xl - WTOPIENIE, przod, z0, -wym.luz, wym.gl, z0 + wym.polka, T("listwa obudowy"))
            rys.pudlo(DODAJ, wym.szer + wym.luz, przod, z0, wym.xp + WTOPIENIE, wym.gl, z0 + wym.polka, T("listwa obudowy"))


def _okna_polek(rys, wym, p):
    """Przejście dla przewodów między piętrami; listwy zostawiają je same."""
    if p["szafka_prowadzenie"] != "polki" or p["szafka_przewody"] not in ("tyl", "dna"):
        return
    srodki = [x for q in wym.pietra for x, _, _ in q.przepusty] or [wym.szer / 2]
    polowa = min(NAJSZERSZE_OKNO, wym.szer - 16.0) / 2
    x0, x1 = max(min(srodki) - polowa, 6.0), min(max(srodki) + polowa, wym.szer - 6.0)
    y0 = wym.gl - wym.GL_PRZEZ_DNO if wym.przez_dna else wym.gl + 0.3
    for q in wym.pietra[1:]:
        rys.pudlo(OTWOR, x0, y0, q.z - wym.polka - 1.0, x1, wym.yt, q.z + 1.0, T("okno na przewody"))


def _opory(rys, wym, p):
    """Szufladę bez nakładanego czoła zatrzymują kostki za nią."""
    if not (wym.wpuszczane or wym.wspolna) or wym.yt - wym.gl < 4.0:
        return
    for q in wym.pietra:
        z1 = q.z + min(q.wys - 1.0, 10.0)
        for x0, x1 in ((wym.xl - WTOPIENIE, 1.8), (wym.szer - 1.8, wym.xp + WTOPIENIE)):
            rys.pudlo(DODAJ, x0, q.gl + 0.1, q.z - WTOPIENIE, x1, q.gl + 3.0, z1, T("opór szuflady"))


def _garby(rys, wym, p):
    """Garb siedzi na sprężystym języku wyciętym w boku szafki. Bez niego szuflada musiałaby rozepchnąć całe naroże."""
    for q, y, z0, z1 in _jezyki(wym):
        wys = wym.luz + p["szafka_zatrzask"]
        for bok, sciana, zwrot in (("x-", wym.xl, 1), ("x+", wym.xp, -1)):
            # Od czoła łagodnie, żeby szuflada dała się wsunąć; od tyłu stromo, żeby zatrzymała się przed wypadnięciem.
            zarys = [(sciana - zwrot * WTOPIENIE, y - wys - 0.8), (sciana + zwrot * wys, y), (sciana - zwrot * WTOPIENIE, y + 0.55 * wys)]
            rys.dodaj(pryzmat("korpus", DODAJ, zarys if zwrot > 0 else zarys[::-1], z0, z1, rys.v, T("garb zatrzasku")))
            _jezyk(rys, wym, bok, y, z0, z1)


def _jezyki(wym):
    """[(szuflada, y garbu, z0, z1)] wszystkich zatrzasków szafki."""
    for q in wym.pietra:
        tor = szuflada.tor(q, wym)
        if tor:
            z0, z1 = (0.0, q.dno + wym.p["szafka_luz_pion"]) if wym.skrzydlo else (tor[2] + 0.4, tor[3] - 0.4)
            yield q, tor[0], q.z + z0, q.z + z1


def _jezyk(rys, wym, bok, y, z0, z1):
    """Trzy szczeliny wokół języka; nasada zostaje z tyłu, bo w druku to ona jest na dole."""
    grubosc = wym.polka if wym.szyb(bok) else wym.scianka
    lico = wym.xl if bok == "x-" else wym.xp
    zewn = lico - grubosc if bok == "x-" else lico + grubosc
    x0, x1 = min(lico, zewn) - 0.01, max(lico, zewn) + 0.01
    od, do = y - JEZYK_PRZED, y + JEZYK_ZA
    for a, b, c, d in ((od, z0 - SZCZELINA, do, z0), (od, z1, do, z1 + SZCZELINA), (od - SZCZELINA, z0 - SZCZELINA, od, z1 + SZCZELINA)):
        rys.dodaj(pudlo("korpus", OTWOR, a, b, c, d, x0, x1, rys.bok, T("szczelina języka")))
    if grubosc > JEZYK_GR + 0.05:
        # Gruba ścianka byłaby za sztywna, więc język jest z zewnątrz podcięty.
        p0, p1 = sorted((zewn, lico - JEZYK_GR if bok == "x-" else lico + JEZYK_GR))
        rys.dodaj(pudlo("korpus", OTWOR, od, z0, do, z1, p0 - 0.01, p1, rys.bok, T("szczelina języka")))


def _wkrety_blokad(rys, wym, p):
    (x0, x1), (wx0, wx1) = wym.obrys_x, wym.wnetrze_x
    for q in wym.pietra:
        if q.kostka:
            bok, y, z, wkret = q.kostka
            od, do = (x0 - 1.0, wx0 + 0.5) if bok == "x-" else (wx1 - 0.5, x1 + 1.0)
            rys.otwor_z_boku(y, q.z + z, wkret["przelot"] / 2, od, do, T("otwór wkręta blokady"))


# ------------------------------------------------------------------ wspólna pokrywa

def _pokrywa(rys, wym, p):
    """Płyta na całym przodzie. Otwory na złącza i ekrany dokładają do niej szuflady."""
    if not wym.wspolna:
        return
    (x0, x1), z0, z1, s, r = wym.obrys_x, -wym.scianka, wym.ztop + wym.scianka, wym.czola, promien(wym)
    f = min(p["szafka_czolo_faza"], s - szuflada.MIN_SCIANKA)
    rys.dodaj(pudlo(CZESC_POKRYWY, DODAJ, x0, z0, x1, z1, 0.0, s - f, rys.przod, POKRYWA, r=r))
    if f > 0.05:
        rys.dodaj(pudlo(CZESC_POKRYWY, DODAJ, x0 + f, z0 + f, x1 - f, z1 - f, s, s - f, rys.przod, POKRYWA, r=max(r - f, 0.0), rozszerzenie=f))
    wkret = rys.plan.projekt["wkrety"].get(p["wkret_pokrywy"])
    if wkret is None:
        rys.plan.uwagi.append(("blad", "", T("nieznany wkręt pokrywy „{0}”").format(p["wkret_pokrywy"])))
        return
    pod_lbem = min(s - wkrety.zaglebienie_lba(wkret, s), POD_LBEM)
    gl = max(gl_kostek(pod_lbem), wkret.get("glebokosc_wkladki", 0.0) + 1.0 + wkrety.MIN_DNO)
    polaczenie = wkrety.dobierz(wkret, pod_lbem, gl)
    if not polaczenie.poprawne:
        rys.plan.uwagi.append(("blad", "", T("pokrywa: {0}").format(polaczenie.komunikat)))
    for bok in ("x-", "x+"):
        _sruby_pokrywy(rys, wym, bok, wkret, gl, polaczenie, pod_lbem)


def _sruby_pokrywy(rys, wym, bok, wkret, gl, polaczenie, pod_lbem):
    """Kostki stoją między prowadnicami, więc szuflada przejeżdża obok nich. Z tyłu mają skos, bo w druku wiszą nad stołem."""
    lico, szuflady, grubosc = _pas_kostek(wym, bok, wkret["slupek"])
    x, otwor = lico + math.copysign(wkret["slupek"] / 2 - grubosc, szuflady - lico), wkrety.srednica_otworu(wkret, wym.p["kompensacja_otworow"]) / 2
    miejsca = _wysokosci_kostek(wym, bok, wkret["slupek"])
    if not miejsca:
        rys.plan.uwagi.append(("blad", "", T("nie ma miejsca na śruby pokrywy; podwyższ jedną z szuflad")))
    for z0 in miejsca:
        z1, wtopione = z0 + wkret["slupek"], lico - math.copysign(WTOPIENIE, szuflady - lico)
        zarys = [(wtopione, 0.0), (szuflady, 0.0), (szuflady, gl), (wtopione, gl + abs(szuflady - wtopione))]
        rys.dodaj(pryzmat("korpus", DODAJ, zarys if szuflady > lico else zarys[::-1], z0, z1, rys.v, T("kostka pokrywy")))
        rys.otwor_z_przodu(x, (z0 + z1) / 2, otwor, -0.5, max(polaczenie.glebokosc, wkret.get("glebokosc_wkladki", 0.0) + 1.0 if wkret["rodzaj"] == "wkladka" else 0.0), T("otwór pod wkręt"))
        rys.otwor_z_przodu(x, (z0 + z1) / 2, wkret["przelot"] / 2, -wym.czola - 0.5, 0.5, T("otwór wkręta pokrywy"), CZESC_POKRYWY)
        if wym.czola > pod_lbem + 0.05:
            rys.otwor_z_przodu(x, (z0 + z1) / 2, wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA, -wym.czola - 0.5, -pod_lbem, T("zagłębienie łba"), CZESC_POKRYWY)
        rys.plan.wkrety_szuflady.append(wkret)
        wym.sruby.append(wkret)


def _pas_kostek(wym, bok, szer):
    """(lico ścianki, krawędź kostki od strony szuflady, grubość ścianki za kostką); szyb z boku ma dla kostek własne miejsce."""
    znak = 1 if bok == "x-" else -1
    if wym.szyb(bok):
        lico = wym.wnetrze_x[0 if bok == "x-" else 1]
        return lico, lico + znak * (szer - wym.scianka), wym.scianka
    return (wym.xl, -wym.luz, wym.scianka) if bok == "x-" else (wym.xp, wym.szer + wym.luz, wym.scianka)


def _wysokosci_kostek(wym, bok, a):
    """Spody kostek: najniższa, najwyższa i tyle pośrednich, żeby śruby nie stały dalej niż `ROZSTAW_SRUB` od siebie."""
    if wym.szyb(bok):
        mozliwe = [n * (wym.ztop - a) / 20 for n in range(21)] if wym.ztop >= 2 * a else [max(wym.ztop - a, 0.0) / 2]
    else:
        mozliwe = [z for q in wym.pietra for z in _kostki_pietra(wym, q, a)]
    if not mozliwe:
        return []
    odcinki = max(math.ceil((mozliwe[-1] - mozliwe[0]) / ROZSTAW_SRUB), 1)
    cele = [mozliwe[0] + n * (mozliwe[-1] - mozliwe[0]) / odcinki for n in range(odcinki + 1)]
    return sorted({min(mozliwe, key=lambda z: abs(z - cel)) for cel in cele})


def _kostki_pietra(wym, q, a):
    """Na dole i na górze wolnego miejsca nad prowadnicą; w niskiej szufladzie zostaje jedno albo żadne."""
    dol = q.z + q.dno + (wym.p["szafka_luz_pion"] + wym.polka if wym.skrzydlo else PROG)
    gora = q.z + q.wys
    return [] if gora - dol < a else [dol, gora - a] if gora - dol >= 2 * a else [(dol + gora - a) / 2]


# ------------------------------------------------------------------ tył

def _tyl(rys, wym, p):
    if p["szafka_tyl"] == "okna":
        for q in wym.pietra:
            z0, z1 = q.z + 5.0, q.z + q.wys - (20.0 if p["szafka_mocowanie"] == "zawieszki" and q.nr == len(wym.pietra) else 4.0)
            if z1 - z0 > 6.0 and wym.szer > 24.0:
                rys.profil(OTWOR, 8.0, z0, wym.szer - 8.0, z1, wym.yt - 0.5, wym.yz + 1.0, T("okno tylnej ścianki"), 2.9)
    if p["szafka_tyl"] == "zdejmowany":
        _tyl_przykrecany(rys, wym, p)


def _tyl_przykrecany(rys, wym, p):
    projekt = rys.plan.projekt
    wkret = projekt["wkrety"].get(p["wkret_pokrywy"])
    if wkret is None:
        rys.plan.uwagi.append(("blad", "", T("nieznany wkręt pokrywy „{0}”").format(p["wkret_pokrywy"])))
        return
    (x0, x1), (wx0, wx1), a, gl = wym.obrys_x, wym.wnetrze_x, wkret["slupek"] + 1.0, gl_kostek(wym.tyl)
    polaczenie = wkrety.dobierz(wkret, wym.tyl, gl)
    if not polaczenie.poprawne:
        rys.plan.uwagi.append(("blad", "", T("tylna ścianka: {0}").format(polaczenie.komunikat)))
    rys.profil(DODAJ, x0, -wym.scianka, x1, wym.ztop + wym.scianka, wym.yt, wym.yz, T("tylna ścianka"), promien(wym), czesc=CZESC_TYLU)
    otwor = wkrety.srednica_otworu(wkret, p["kompensacja_otworow"]) / 2
    for x, kx in ((wx0 + a / 2, wx0 - WTOPIENIE), (wx1 - a / 2, wx1 + WTOPIENIE)):
        for z, kz in ((a / 2, -WTOPIENIE), (wym.ztop - a / 2, wym.ztop + WTOPIENIE)):
            zx, zz = sorted((kx, x + math.copysign(a / 2, x - kx))), sorted((kz, z + math.copysign(a / 2, z - kz)))
            rys.pudlo(DODAJ, zx[0], wym.yt - gl, zz[0], zx[1], wym.yt, zz[1], T("kostka tylnej ścianki"))
            rys.otwor_z_przodu(x, z, otwor, wym.yt - polaczenie.glebokosc, wym.yt + 0.5, T("otwór pod wkręt"))
            rys.otwor_z_przodu(x, z, wkret["przelot"] / 2, wym.yt - 0.5, wym.yz + 0.5, T("otwór wkręta tylnej ścianki"), CZESC_TYLU)
            rys.plan.wkrety_szuflady.append(wkret)


def _czesc_tylu(p):
    return CZESC_TYLU if p["szafka_tyl"] == "zdejmowany" else "korpus"


def _wyjscie(rys, wym, p):
    """Otwór, którym wiązka przewodów opuszcza szafkę; stoi na końcu szybu."""
    rodzaj, droga = p["szafka_wyjscie"], p["szafka_przewody"]
    if rodzaj == "brak" or droga in ("brak", "czola"):
        return
    r, z_tylu = p["szafka_wyjscie_sr"] / 2, rodzaj in ("tyl_dol", "tyl_gora", "kazde")
    if z_tylu and p["szafka_tyl"] == "otwarty":
        return
    if not z_tylu and droga in ("tyl", "dna"):
        miejsce = max((wym.yt - wym.gl) / 2 - 1.0, 0.0)
        if miejsce < r:
            rys.plan.uwagi.append(("ostrzezenie", "", T("wyjście przewodów Ø{0:g} mm nie mieści się w szybie; pogłęb go do {1:.0f} mm albo wybierz wyjście z tyłu").format(2 * r, 2 * r + 2)))
            return
    # Pod zawieszką zostaje pełna ścianka, bo na niej wisi cała szafka.
    najwyzej = wym.ztop - r - 3.0 - (OD_GORY + ZAWIESZKA if p["szafka_mocowanie"] == "zawieszki" else 0.0)
    for x, y in _srodki_szybu(wym, r):
        if z_tylu:
            for z in {"tyl_dol": [r + 3.0], "tyl_gora": [najwyzej], "kazde": [min(_z_wyjscia(q, r), najwyzej) for q in wym.pietra]}[rodzaj]:
                rys.otwor_z_przodu(x, z, r, wym.yt - 1.0, wym.yz + 1.0, T("wyjście przewodów"), _czesc_tylu(p))
        elif rodzaj == "bok":
            od, do = (wym.obrys_x[0] - 1.0, wym.wnetrze_x[0] + 0.5) if x < 0 else (wym.wnetrze_x[1] - 0.5, wym.obrys_x[1] + 1.0)
            rys.otwor_z_boku(y, r + 3.0, r, od, do, T("wyjście przewodów"))
        else:
            z0, z1 = (-wym.scianka - 1.0, 0.5) if rodzaj == "dol" else (wym.ztop - 0.5, wym.ztop + wym.scianka + 1.0)
            rys.dodaj(walec("korpus", OTWOR, x, y, r, z0, z1, rys.v, T("wyjście przewodów")))


def _z_wyjscia(q, r):
    """Wyjście naprzeciw przepustu szuflady, jeżeli ta go ma."""
    return q.z + min(max(q.przepusty[0][2] if q.przepusty else q.wys / 2, r + 1.0), max(q.wys - r - 1.0, r + 1.0))


def _srodki_szybu(wym, r):
    if "y+" in wym.boki_przewodow:
        return [(wym.szer / 2, (wym.gl + wym.yt) / 2)]
    wx0, wx1 = wym.wnetrze_x
    y = wym.yt - max(r + 3.0, 10.0)
    return [(wx0 + wym.szyb(b) / 2, y) if b == "x-" else (wx1 - wym.szyb(b) / 2, y) for b in wym.boki_przewodow]


# ------------------------------------------------------------------ na zewnątrz

def _zajete_boki(rys, wym):
    """Zakresy wysokości zajęte na bokach szafki przez otwory na wtyczki i wkręty blokad: {bok: [(z0, z1)]}."""
    wynik = {"x-": [], "x+": []}
    for k in rys.plan.ksztalty:
        if k.dzialanie != OTWOR or k.czesc != "korpus":
            continue
        n = [rys.v.odwrotnie(a) for a in k.bryla().naroza()]
        x0, x1, z0, z1 = min(a[0] for a in n), max(a[0] for a in n), min(a[2] for a in n), max(a[2] for a in n)
        for bok, trafia in (("x-", x0 < wym.obrys_x[0]), ("x+", x1 > wym.obrys_x[1])):
            if trafia:
                wynik[bok].append((z0 - radiator.PRZY_WTYCZCE, z1 + radiator.PRZY_WTYCZCE))
    return wynik


def _pozycje_zeber(wym, p, zajete=()):
    r, polowa = promien(wym), p["radiator_gr"] / 2
    return [z for z in radiator.pozycje(-wym.scianka + r, wym.ztop + wym.scianka - r, p) if not any(a - polowa < z < b + polowa for a, b in zajete)]


def _zebra(rys, wym, p):
    b, wys, (x0, x1) = p["radiator_gr"] / 2, p["radiator_wys"], wym.obrys_x
    if radiator.na_scianach(p):
        zajete = _zajete_boki(rys, wym)
        for bok, od, do in (("x-", x0 - wys, x0 + WTOPIENIE), ("x+", x1 - WTOPIENIE, x1 + wys)):
            for z in _pozycje_zeber(wym, p, zajete[bok]):
                rys.profil(DODAJ, od, z - b, do, z + b, _poczatek_zebra(wym, bok, z, b), wym.yz, radiator.OPIS, min(0.6, b / 2))
    if p["radiator"] in ("pokrywa", "sciany_i_pokrywa"):
        gora, r = wym.ztop + wym.scianka, promien(wym)
        for x in radiator.pozycje(x0 + r, x1 - r, p):
            rys.profil(DODAJ, x - b, gora - WTOPIENIE, x + b, gora + wys, wym.yf, wym.yz, radiator.OPIS, min(0.6, b / 2))


def _poczatek_zebra(wym, bok, z, polowa):
    """Żebro na wysokości języka zaczyna się dopiero za nim, bo inaczej by go usztywniło."""
    if wym.szyb(bok):
        return wym.yf      # język jest wtedy w przegrodzie, a nie w boku szafki
    konce = [y + JEZYK_ZA + 1.0 for _, y, z0, z1 in _jezyki(wym) if z0 - SZCZELINA < z + polowa and z1 + SZCZELINA > z - polowa]
    return max(konce, default=wym.yf)


def _wentylacja(rys, wym, p):
    """Szczeliny biegną w głąb szafki, czyli w druku pionowo; między żebrami radiatora trafiają w przerwy."""
    b, dl, gdzie = p["szczelina_szer"] / 2, p["szczelina_dl"], p["szafka_wentylacja"]
    ys = pozycje(wym.yf + OD_BRZEGU + dl / 2, wym.yt - OD_BRZEGU - dl / 2, dl + 5.0, [], 0)
    if gdzie in ("boki", "wszystkie"):
        zebra = _pozycje_zeber(wym, p) if radiator.na_scianach(p) else []
        for z in _wysokosci_szczelin(wym, p, b, zebra):
            for y in ys:
                for x0, x1 in ((wym.obrys_x[0] - 0.5, wym.wnetrze_x[0] + 0.5), (wym.wnetrze_x[1] - 0.5, wym.obrys_x[1] + 0.5)):
                    rys.dodaj(pudlo("korpus", OTWOR, y - dl / 2, z - b, y + dl / 2, z + b, x0, x1, rys.bok, T("szczelina"), r=b * 0.98))
    if gdzie in ("gora", "wszystkie"):
        zebra = radiator.pozycje(wym.obrys_x[0] + promien(wym), wym.obrys_x[1] - promien(wym), p) if p["radiator"] in ("pokrywa", "sciany_i_pokrywa") else []
        xs = _miedzy(zebra) if zebra else pozycje(wym.wnetrze_x[0] + 5.0, wym.wnetrze_x[1] - 5.0, 2 * b + p["szczelina_odstep"], [], b)
        for x in xs:
            for y in ys:
                rys.pudlo(OTWOR, x - b, y - dl / 2, wym.ztop - 0.5, x + b, y + dl / 2, wym.ztop + wym.scianka + 0.5, T("szczelina"))


def _wysokosci_szczelin(wym, p, b, zebra):
    wynik = []
    for q in wym.pietra:
        od, do = q.z + _nad_prowadnica(q, wym), q.z + q.wys - 2.0
        wynik += [z for z in _miedzy(zebra) if od + b < z < do - b] if zebra else pozycje(od + b, do - b, 2 * b + p["szczelina_odstep"], [], b) if do - od > 2 * b else []
    return wynik


def _miedzy(osie):
    return [(a + b) / 2 for a, b in zip(osie, osie[1:])]


def _mocowanie(rys, wym, p):
    rodzaj = p["szafka_mocowanie"]
    if rodzaj.startswith("uszy"):
        _uszy(rys, wym, p, 4 if rodzaj.endswith("4") else 2)
    elif rodzaj == "zawieszki":
        _zawieszki(rys, wym, p)


def _uszy(rys, wym, p, ile):
    """Uszy licują z tylną ścianką, więc szafka przylega do ściany, a w druku leżą na stole."""
    r = p["ucho_otwor"] / 2
    polowa, dl = r + 4.0, 2 * r + 9.0 + (p["radiator_wys"] if radiator.na_scianach(p) else 0.0)
    zs = [wym.ztop / 2] if ile == 2 else [polowa, wym.ztop - polowa]
    tyl = wym.yz if _zamknieta(p) else wym.yt
    for z in zs:
        for x0, x1, srodek in ((wym.obrys_x[0] - dl, wym.obrys_x[0] + 1.0, wym.obrys_x[0] - dl + r + 4.0), (wym.obrys_x[1] - 1.0, wym.obrys_x[1] + dl, wym.obrys_x[1] + dl - r - 4.0)):
            rys.profil(DODAJ, x0, z - polowa, x1, z + polowa, tyl - 4.0, tyl, T("ucho montażowe"), 3.0)
            rys.otwor_z_przodu(srodek, z, r, tyl - 5.0, tyl + 1.0, T("otwór ucha"))


def _zawieszki(rys, wym, p):
    if p["szafka_tyl"] == "otwarty":
        rys.plan.uwagi.append(("ostrzezenie", "", T("zawieszki potrzebują tylnej ścianki; wybierz uszy albo inny tył")))
        return
    z, rozstaw, czesc = wym.ztop - OD_GORY, min(wym.szer / 2 - 10.0, 40.0), _czesc_tylu(p)
    for x in (wym.szer / 2 - rozstaw, wym.szer / 2 + rozstaw) if rozstaw > 8.0 else (wym.szer / 2,):
        rys.otwor_z_przodu(x, z, ZAWIESZKA, wym.yt - 0.5, wym.yz + 0.5, T("zawieszka"), czesc)
        rys.profil(OTWOR, x - 2.3, z, x + 2.3, z + 10.0, wym.yt - 0.5, wym.yz + 0.5, T("zawieszka"), 2.2, czesc=czesc)


def _nozki(rys, wym, p):
    """Płytkie gniazda: samoprzylepna nóżka nie zsunie się z krawędzi."""
    if not p["szafka_nozki"]:
        return
    r, gl = p["szafka_nozka_sr"] / 2 + 0.3, min(1.0, wym.scianka - 1.0)
    odstep = max(promien(wym), 2.0) + r + 1.0
    for x in (wym.obrys_x[0] + odstep, wym.obrys_x[1] - odstep):
        for y in (wym.yf + odstep, wym.yt - odstep):
            rys.dodaj(walec("korpus", OTWOR, x, y, r, -wym.scianka - 1.0, -wym.scianka + gl, rys.v, T("gniazdo nóżki")))
