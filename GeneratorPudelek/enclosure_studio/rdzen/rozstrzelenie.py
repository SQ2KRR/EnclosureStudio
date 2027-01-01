"""Widok rozłożony: o ile i w którą stronę odsunąć każdą część, żeby było widać, jak obudowa składa się w całość.

Liczy na samych prostopadłościanach, więc jest natychmiastowy i nie zmienia
ani projektu, ani brył. Część rusza w stronę, z której ją się montuje, i staje
za wszystkim, co zasłaniałoby jej drogę.
"""

from . import pietra, radio_uchwyty
from .przestrzen import SCIANY, iloczyn

ODSTEP = 14.0                # między sąsiednimi częściami po rozłożeniu
STYK = 0.5                   # części, których obrysy ledwo się stykają, nie wchodzą sobie w drogę
PRZOD, TYL, GORA, DOL, LEWO, PRAWO = (0, -1, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1), (-1, 0, 0), (1, 0, 0)
KIERUNKI_PANELI = {"przod": PRZOD, "tyl": TYL, "gora": GORA, "dol": DOL, "lewo": LEWO, "prawo": PRAWO}
CZESCI_RADIA = {"pokrywa_przod": PRZOD, "uszczelka_przod": PRZOD, "raczka": PRZOD, "uszczelka_raczek": PRZOD, "pokrywa_tyl": TYL, "uszczelka_tyl": TYL, "skrzynka_tylna": TYL, "uszczelka_skrzynki": TYL,
                "nozki": DOL, "podpora": DOL, "kablak": DOL, "rekojesc": GORA, "owijka": GORA}
# Opona obejmuje gałkę, więc zaczynają się w tym samym miejscu, a schodzi pierwsza.
NA_KONCU = ("opona", "korbka", "wskaznik", "swiecacy_znak")
# Uszczelki siedzą w rowku panelu, a więc za jego krawędzią, choć wkłada się je przed nim.
PRZED_PANELEM = ("uszczelka_przod", "uszczelka_tyl", "uszczelka_skrzynki", "uszczelka_zlacza", "uszczelka_glosnika")
W_ROWKU = 5.0


def przesuniecia(plan, granice):
    """{klucz: (dx, dy, dz)} pełnego rozłożenia; `granice` to {klucz części albo elementu: (dół, góra)}."""
    wynik = {k: (0.0, 0.0, 0.0) for k in granice}
    grupy, luzem = {}, {f"galka_{i}" for i in plan.luzem}
    for kierunek, klucze in _razem(plan, granice):
        grupy.setdefault(kierunek, []).append(klucze)
    for kierunek, zestawy in grupy.items():
        od_srodka = plan.p["ksztalt"] == "radiowa" and kierunek not in (PRZOD, TYL)
        for klucze, o_ile in _ustaw(kierunek, zestawy, granice, od_srodka, luzem):
            for k in klucze:
                wynik[k] = tuple(o_ile * v for v in kierunek)
    if plan.komora:
        _rozloz_komore(plan, granice, wynik)
    return wynik


def _rozloz_komore(plan, granice, wynik):
    """Komora zsuwa się spod dna, a kaseta z uszczelkami wychodzi z niej ku obudowie, czyli tam, skąd się ją wkręca. Akumulator wyjeżdża do tyłu."""
    os, od_obudowy = plan.komora.uklad.wektor((0, 1, 0)), tuple(round(v) for v in plan.komora.uklad.wektor((0, 0, -1)))
    koniec = _zakres(od_obudowy, granice["korpus"])[1]
    for klucz in ("uszczelka_aku_okna", "kaseta_aku", "uszczelka_aku_kasety", "komora_aku"):
        if klucz in granice:
            od, do = _zakres(od_obudowy, granice[klucz])
            o_ile = koniec + ODSTEP - od
            wynik[klucz] = tuple(round(o_ile * v, 2) + 0.0 for v in od_obudowy)
            koniec = do + o_ile
    if {"klamra_aku", "kaseta_aku"} <= set(granice):
        wynik["klamra_aku"] = tuple(round(a - 2 * ODSTEP * v, 2) for a, v in zip(wynik["kaseta_aku"], os))
    if plan.komora.element in granice:
        glebiej = wynik.get("komora_aku", (0.0, 0.0, 0.0))
        wynik[plan.komora.element] = tuple(round(a + (plan.komora.d["korpus_dl"] + ODSTEP) * v, 2) for a, v in zip(glebiej, os))


def _razem(plan, granice):
    """[(kierunek, [klucze])]: elementy szuflady jadą razem z nią, a wszystko na panelu rozkłada się osobno."""
    zestawy, wynik = {}, []
    for klucz in granice:
        kierunek, zestaw = _miejsce(plan, klucz, granice)
        if kierunek is None:
            continue
        if zestaw is None:
            wynik.append((kierunek, [klucz]))
        else:
            zestawy.setdefault((kierunek, zestaw), []).append(klucz)
    return wynik + [(kierunek, klucze) for (kierunek, _), klucze in zestawy.items()]


def _miejsce(plan, klucz, granice):
    """(kierunek, nazwa zestawu); kierunek None zostawia część na miejscu, a zestaw None każe jej ruszać samej."""
    ident = klucz.rpartition("_")[2]
    if ident in plan.luzem:
        # Gałka luzem już stoi osobno; rusza tylko to, co się na nią zakłada.
        return (_os_galki(plan, ident), None) if klucz.startswith(NA_KONCU) else (None, None)
    if ident in plan.umieszczone:
        return _miejsce_elementu(plan, ident)
    if klucz == "korpus":
        return None, None
    ksztalt = plan.p["ksztalt"]
    if klucz.startswith("szuflada") and ident.isdigit():
        return _przod_szafki(plan), f"szuflada_{ident}"
    if ksztalt == "radiowa":
        if klucz.startswith(("pokretlo", radio_uchwyty.RAMIE_PALAKA)):
            return _w_bok(plan, klucz, granice), None
        if klucz in (radio_uchwyty.PALAK, radio_uchwyty.CHWYT_PALAKA):
            return GORA if plan.p["radio_palak_pozycja"] == "rekojesc" else DOL, None
        return next((v for k, v in CZESCI_RADIA.items() if klucz == k or klucz.startswith(k + "_")), None), None
    if ksztalt == "szufladowa":
        return ({"pokrywa_szafki": _przod_szafki(plan), "tyl_szafki": tuple(-v for v in _przod_szafki(plan))}.get(klucz) or _w_bok(plan, klucz, granice)), None
    if ksztalt == "rurowa":
        return (LEWO if "lew" in klucz else PRAWO if "praw" in klucz or klucz.startswith("szuflada") else None), None
    if klucz in ("pokrywa", "uszczelka"):
        return GORA, None
    return DOL if klucz == "narozniki" or "_aku" in klucz else None, None


def _os_galki(plan, ident):
    return tuple(round(v) for v in plan.luzem[ident][0].uklad.wektor((0, 0, 1)))


def _miejsce_elementu(plan, ident):
    u, projekt = plan.umieszczone[ident], plan.projekt
    if pietra.radiowa(projekt):
        nr = pietra.pietro(projekt, u.e)
        if nr == pietra.PLECY:
            return None, None
        return (KIERUNKI_PANELI[nr], None) if nr in pietra.PANELE else (PRZOD, f"szuflada_{nr}")
    if plan.p["ksztalt"] == "szufladowa":
        return _przod_szafki(plan), f"szuflada_{pietra.pietro(projekt, u.e)}"
    sciana = next((z.sciana for z in u.zlacza if z.panelowe and z.otwarte and z.sciana), None)
    if plan.p["ksztalt"] == "rurowa":
        return (SCIANY[sciana], None) if sciana in ("x-", "x+") else (PRAWO, "wnetrze")
    if u.e["montaz"] == "pokrywa" or sciana == "pokrywa":
        return GORA, None
    return (SCIANY[sciana], None) if sciana else (GORA, ident)


def _przod_szafki(plan):
    return PRZOD if plan.p["ksztalt"] == "radiowa" else pietra.LOKALNE[plan.p["szafka_przod"]]


def _w_bok(plan, klucz, granice):
    od, do = granice[klucz]
    srodek = sum(v[0] for v in granice["korpus"]) / 2
    return LEWO if (od[0] + do[0]) / 2 < srodek else PRAWO


def _ustaw(kierunek, zestawy, granice, od_srodka, nieruchome=()):
    """Od części najgłębiej schowanej: każda staje za tymi, które już stoją na jej drodze, a korpus jest pierwszą z nich.

    Głośnik w ściance profilu przykręca się od wewnątrz (`od_srodka`), więc tam kolejność liczy się od ścianki.
    """
    pudla = [(klucze, _obejmij([granice[k] for k in klucze])) for klucze in zestawy]
    lico = _zakres(kierunek, granice["korpus"])[1] if od_srodka and "korpus" in granice else None

    def kolejnosc(q):
        poczatek = _zakres(kierunek, q[1])[0]
        if lico is not None and poczatek < lico - W_ROWKU:
            return 0, -poczatek, False
        return 1, poczatek - W_ROWKU * q[0][0].startswith(PRZED_PANELEM), q[0][0].startswith(NA_KONCU)
    pudla.sort(key=kolejnosc)
    stoja, wynik = [(granice[k], _zakres(kierunek, granice[k])[1]) for k in granice if k == "korpus" or k in nieruchome], []
    for klucze, pudlo in pudla:
        od, do = _zakres(kierunek, pudlo)
        o_ile = max([2 * ODSTEP] + [koniec + ODSTEP - od for inne, koniec in stoja if _zachodza(kierunek, inne, pudlo)])
        stoja.append((pudlo, do + o_ile))
        wynik.append((klucze, round(o_ile, 2)))
    return wynik


def _obejmij(pudla):
    return tuple(min(q[0][i] for q in pudla) for i in range(3)), tuple(max(q[1][i] for q in pudla) for i in range(3))


def _zakres(kierunek, pudlo):
    a, b = (iloczyn(kierunek, naroze) for naroze in pudlo)
    return min(a, b), max(a, b)


def _zachodza(kierunek, a, b):
    """Czy w rzucie wzdłuż kierunku ruchu obrysy się pokrywają."""
    return all(a[0][i] < b[1][i] - STYK and b[0][i] < a[1][i] - STYK for i in range(3) if not kierunek[i])
