"""Gałki i pokrętła na osie enkoderów, potencjometrów i przełączników.

Ustawienia opisują tylko wygląd i sposób trzymania na osi. Średnicę i wysokość
podaje się osobno, bo dla elementu z biblioteki są jego wymiarami, a w
samodzielnym generatorze wpisuje je użytkownik. Płaskie ścięcie osi i wskaźnik
są po stronie +y, więc gałka wskazuje to, co ścięcie.
"""

import math
from dataclasses import dataclass, replace

from . import bieznik, obejma
from .ksztalty import DODAJ, OTWOR, Ksztalt, walec
from enclosure_studio.jezyk import T

KSZTALTY = {"walec": T("Walec"), "stozek": T("Zwężana ku górze"), "stopien": T("Z kołnierzem"), "gwiazda": T("Gwiazda"), "wielokat": T("Wielokąt"), "strzalka": T("Strzałka")}
CHWYTY = {"zlobki": T("Żłobki"), "drobne": T("Drobne ząbki"), "fale": T("Łagodne fale"), "krata": T("Krata"), "gladki": T("Gładki")}
CZOLA = {"plaskie": T("Płaskie"), "wypukle": T("Wypukłe"), "wklesle": T("Wklęsłe")}
PALCE = {"brak": T("Bez dołka"), "dolek": T("Dołek na palec"), "korbka": T("Obrotowa korbka")}
WSKAZNIKI = {"kreska": T("Kreska"), "kropka": T("Kropka"), "brak": T("Bez wskaźnika")}
SKALE = {"brak": T("Bez skali"), "kreski": T("Kreski"), "cyfry": T("Kreski i cyfry 0–10")}
SWIATLA = {"brak": T("Bez światła"), "kropka": T("Świecąca kropka na środku"), "kreska": T("Świecący wskaźnik")}
MOCOWANIA = {"wcisk": T("Na wcisk"), "zeberka": T("Wcisk z żeberkami"), "nakretka": T("Śruba M3 i nakrętka"), "wkret": T("Śruba M3 w tworzywie")}
OSIE = {"d6": T("6 mm ze ścięciem"), "okragla6": T("6 mm okrągła"), "rowki6": T("6 mm z 18 rowkami"), "cal": T("6,35 mm okrągła"), "d_cal": T("6,35 mm ze ścięciem"), "okragla4": T("4 mm okrągła"), "wlasna": T("Własna")}
WYMIARY_OSI = {"d6": (6.0, 4.5), "okragla6": (6.0, 6.0), "rowki6": (6.0, 6.0), "cal": (6.35, 6.35), "d_cal": (6.35, 5.5), "okragla4": (4.0, 4.0)}      # średnica i grubość w miejscu ścięcia

DOMYSLNE = {
    "ksztalt": "walec", "chwyt": "zlobki", "czolo": "plaskie", "krawedz": 1.0, "zwezenie": 2.0, "wypuklosc": 1.5, "boki": 6,
    "kolnierz_szer": 4.0, "kolnierz_wys": 3.0, "skala": "brak", "wskaznik": "kreska", "wskaznik_osobno": False,
    "palec": "brak", "palec_sr": 14.0, "opona": False, "opona_gr": 2.0, "bieznik": bieznik.ZLOBKI, "bieznik_gl": 0.8, "bieznik_skok": 5.0, "obciaznik": False,
    "mocowanie": "wcisk", "luz": 0.1, "rowki": False, "swiatlo": "brak", "swiatlo_sr": 3.2,
    "obejma": "brak", "obejma_szer": 4.0, "obejma_wys": 1.6, "obejma_skala": "0-10", "obejma_luki": 2, "obejma_luk": 70.0,
}
OPISY = {
    "krawedz": (T("Zaokrąglenie krawędzi"), "mm", 0.0, 6.0), "zwezenie": (T("Zwężenie na stronę"), "mm", 0.5, 12.0), "wypuklosc": (T("Wysokość łuku czoła"), "mm", 0.3, 6.0),
    "boki": (T("Liczba ramion albo boków"), "", 3, 12), "kolnierz_szer": (T("Szerokość kołnierza"), "mm", 1.5, 15.0), "kolnierz_wys": (T("Grubość kołnierza"), "mm", 1.6, 8.0),
    "opona_gr": (T("Grubość opony"), "mm", 1.6, 8.0), "bieznik_gl": (T("Głębokość bieżnika"), "mm", 0.4, 4.0), "bieznik_skok": (T("Odstęp wzoru"), "mm", 1.6, 14.0),
    "swiatlo_sr": (T("Otwór na diodę albo pręt"), "mm", 1.8, 5.3), "obejma_szer": (T("Szerokość obejmy"), "mm", 1.6, 20.0), "obejma_wys": (T("Wysokość obejmy"), "mm", 0.8, 12.0),
    "obejma_luki": (T("Liczba łuków"), "", 1, 4), "obejma_luk": (T("Długość łuku"), "°", 20.0, 160.0),
    "palec_sr": (T("Średnica dołka"), "mm", 8.0, 24.0), "luz": (T("Luz osi na stronę"), "mm", -0.1, 0.5),
}


def z_opona(wzor, gr, **zmiany):
    """Ustawienia gałki z oponą o bieżniku z głębokością i odstępem, które do niego pasują."""
    _, gl, skok = bieznik.WZORY[wzor]
    return {"opona": True, "opona_gr": gr, "bieznik": wzor, "bieznik_gl": gl, "bieznik_skok": skok, **zmiany}


def najciensza_opona(wzor):
    """Najmniejsza grubość gumy, przy której pod rowkami tego bieżnika nic nie pęknie."""
    return round(bieznik.WZORY[wzor][1] + bieznik.POD_ROWKIEM - OPONA_WYSTAJE, 1)


DUZA = {"palec": "dolek", "krawedz": 2.0, "obciaznik": True, "mocowanie": "nakretka", "wskaznik": "brak"}
# Nazwa → (średnica, wysokość, zmiany względem DOMYSLNE).
GOTOWE = {
    "strojenie": (T("Strojenie z oponą"), 52.0, 24.0, {"opona": True, "chwyt": "zlobki", "palec": "dolek", "czolo": "plaskie", "krawedz": 2.0, "obciaznik": True, "mocowanie": "nakretka", "wskaznik": "brak"}),
    "teren": (T("Opona terenowa"), 54.0, 26.0, z_opona("kostka", 3.0, **DUZA)),
    "traktor": (T("Opona traktorowa"), 56.0, 24.0, z_opona("jodelka", 3.0, **DUZA)),
    "szosa": (T("Opona szosowa"), 50.0, 20.0, z_opona("szosowa", 2.5, **DUZA)),
    "moleta": (T("Opona moletowana"), 48.0, 22.0, z_opona("romby", 2.0, **DUZA)),
    "nowoczesna": (T("Ze świecącymi łukami"), 52.0, 20.0, z_opona("plaster_miodu", 2.4, **DUZA, obejma="swiatlo", obejma_szer=7.0, obejma_wys=4.0)),
    "tarcza": (T("Retro z tarczą 0–100"), 42.0, 20.0, {"chwyt": "drobne", "krawedz": 1.5, "mocowanie": "nakretka", "obejma": "skala", "obejma_skala": "0-100", "obejma_szer": 9.0, "obejma_wys": 1.8}),
    "okopana": (T("Terenowa w kołnierzu"), 50.0, 24.0, z_opona("romby", 2.4, **DUZA, obejma="kolnierz", obejma_szer=5.0, obejma_wys=8.0)),
    "mala_opona": (T("Mała z oponą"), 22.0, 15.0, z_opona("kostka", 2.6, krawedz=0.8)),
    "mala_guma": (T("Mała z cienką gumą"), 18.0, 15.0, z_opona("romby", 1.6, krawedz=0.8, bieznik_gl=0.6, bieznik_skok=3.0)),
    "podswietlana": (T("Podświetlana, na diodę 3 mm"), 20.0, 15.0, {"chwyt": "drobne", "krawedz": 0.8, "swiatlo": "kreska", "obejma": "plaska", "obejma_szer": 2.6, "obejma_wys": 1.6}),
    "korbka": (T("Strojenie z korbką"), 56.0, 22.0, {"palec": "korbka", "chwyt": "drobne", "krawedz": 2.0, "obciaznik": True, "mocowanie": "nakretka", "wskaznik": "brak"}),
    "moletowana": (T("Jak toczona z aluminium"), 40.0, 20.0, {"chwyt": "drobne", "krawedz": 1.2, "czolo": "wklesle", "wypuklosc": 0.8, "mocowanie": "nakretka"}),
    "skala": (T("Ze skalą 0–10"), 34.0, 17.0, {"ksztalt": "stopien", "chwyt": "zlobki", "skala": "cyfry", "kolnierz_szer": 6.0, "kolnierz_wys": 2.4}),
    "radiowa": (T("Mała z kołnierzem"), 18.0, 15.0, {"ksztalt": "stopien", "chwyt": "drobne", "kolnierz_szer": 2.0, "kolnierz_wys": 2.4, "krawedz": 0.8}),
    "klasyczna": (T("Klasyczna"), 18.0, 14.0, {}),
    "stozkowa": (T("Zwężana"), 20.0, 16.0, {"ksztalt": "stozek", "chwyt": "drobne", "czolo": "wypukle", "wypuklosc": 1.2}),
    "strzalka": (T("Strzałka do przełącznika"), 32.0, 16.0, {"ksztalt": "strzalka", "chwyt": "gladki", "krawedz": 1.0}),
    "gwiazda": (T("Gwiazda do kabłąka"), 36.0, 16.0, {"ksztalt": "gwiazda", "chwyt": "gladki", "krawedz": 2.0, "wskaznik": "brak"}),
    "szesciokat": (T("Sześciokątna"), 24.0, 14.0, {"ksztalt": "wielokat", "chwyt": "gladki", "boki": 6}),
    "krata": (T("W kratę"), 28.0, 18.0, {"chwyt": "krata", "krawedz": 1.0}),
    "gladka": (T("Gładka, wypukła"), 22.0, 14.0, {"chwyt": "gladki", "czolo": "wypukle", "krawedz": 2.0}),
}

NAD_PANELEM = 0.6            # gałka nie ociera o obudowę
SCIANKA, NAD_OSIA = 1.6, 1.7               # najcieńszy bok wokół komory i materiał nad końcem osi
Z_OPONA = "walec", "stopien"                # opona naciąga się od góry na prosty walec, także nad kołnierzem
NAD_KOLNIERZEM, PRZY_KOMORZE = 0.8, 1.2
NAJWYZSZY_WZOR = 1.5
OPONA_WYSTAJE, ZLOBEK_OPONY = 0.6, 1.3      # o ile guma jest szersza od gałki i promień żłobka
SRUBA_SR, SRUBA_GWINT, NAKRETKA_KLUCZ, NAKRETKA_GR = 3.4, 2.8, 5.7, 2.7      # M3 z luzem
KORBKA_SR, KORBKA_WYS, KORBKA_OTWOR = 9.0, 16.0, 9.0
KORBKA_LUZ = 0.3
SKALA_ZAKRES, SKALA_ODSTEPY = 300.0, 10
SKALA_GL, WYS_CYFR = 0.5, 3.2
PODZIALKA_KRATY = 3.4
STEPIENIE = 0.15                           # ząbki wychodzą poza obrót, więc ich czubki są stępione, a przecięcie brył nie trafia w same wierzchołki
WCHODZI = 5.0                              # krótsze osadzenie na osi zawodzi


@dataclass(frozen=True)
class Os:
    """Oś elementu i to, co gałka musi ominąć; wysokości liczy się od lica ścianki."""

    sr: float
    plaska: float               # grubość w miejscu ścięcia; równa średnicy, gdy oś jest pełna
    koniec: float
    rowki: bool = False         # oś z 18 rowkami
    komora_sr: float = 0.0      # nakrętka albo łby śrub pod gałką
    komora_wys: float = 0.0


@dataclass(frozen=True)
class Galka:
    """Gotowe wymiary dla generatora brył; `z` liczy się od lica ścianki."""

    ust: tuple                  # posortowane pary ustawień, żeby kształt dało się porównać i zapamiętać
    r: float                    # największy promień razem z kołnierzem
    r_dol: float                # korpusu przy dole
    r_gora: float               # i przy czole
    dol: float
    gora: float
    os: Os
    luz: float
    komora_r: float
    zeby: int                   # liczba żłobków, ząbków albo fal
    obciaznik: tuple = ()       # (promień wewnętrzny, zewnętrzny, wierzch) pierścieniowej komory
    palec: tuple = ()           # (odległość od osi, promień, głębokość)
    opona: tuple = ()           # (dół, góra, promień dna rowka)
    sruba_z: float = 0.0
    obejma: object = None       # pierścień na panelu wokół gałki

    @property
    def u(self):
        return dict(self.ust)


def pelne(ust):
    return {**DOMYSLNE, **{k: v for k, v in (ust or {}).items() if k in DOMYSLNE}}


def gotowa(nazwa):
    """(średnica, wysokość, ustawienia) gotowego zestawu."""
    _, sr, wys, zmiany = GOTOWE[nazwa]
    return sr, wys, pelne(zmiany)


def policz(ust, sr, wys, dol, os, nazwa="", lico=None):
    """(Galka, uwagi): sprawdza, co się zmieści, i podnosi gałkę, która nie zakryłaby osi. `lico` to powierzchnia panelu, gdy gałka stoi w jego wnęce."""
    u, uwagi, r, przed = pelne(ust), [], sr / 2, f"{nazwa}: " if nazwa else ""
    gora = max(dol + wys, os.koniec + NAD_OSIA)
    if gora > dol + wys + 0.05:
        uwagi.append(("informacja", przed + T("gałka ma {0:.1f} mm wysokości, bo musi zakryć całą oś").format(gora - dol)))
    if os.koniec - max(os.komora_wys, dol) < WCHODZI:
        uwagi.append(("ostrzezenie", przed + T("oś wchodzi w gałkę tylko na {0:.1f} mm; wybierz element z dłuższą osią albo cieńszą ściankę").format(max(os.koniec - max(os.komora_wys, dol), 0.0))))
    r_dol = r - (u["kolnierz_szer"] if u["ksztalt"] == "stopien" else 0.0)
    r_dol = max(r_dol, os.sr / 2 + 2.0)
    r_gora = max(r_dol - u["zwezenie"], os.sr / 2 + 2.0) if u["ksztalt"] == "stozek" else r_dol
    komora = os.komora_sr / 2 + 0.6 if os.komora_wys > dol else 0.0
    if komora > r - 1.2:
        uwagi.append(("ostrzezenie", przed + T("gałka jest węższa niż to, co ma zakryć; zwiększ średnicę do {0:.0f} mm").format(math.ceil(2 * (komora + 1.2)))))
        komora = r - 1.2
    opona = _opona(u, r_dol, dol, gora, os, komora, przed, uwagi)
    sruba_z = _wysokosc_sruby(u, os, dol, komora)
    palec = _palec(u, r_gora, os, gora, przed, uwagi)
    obciaznik = _obciaznik(u, r_dol, opona, os, dol, gora, palec, przed, uwagi)
    if u["mocowanie"] in ("nakretka", "wkret") and sruba_z + 2.0 > os.koniec:
        uwagi.append(("ostrzezenie", przed + T("oś jest za krótka na śrubę dociskową; wybierz wcisk")))
    g = Galka(tuple(sorted(u.items())), r, r_dol, r_gora, dol, gora, os, u["luz"], komora, _zeby(u, r_dol), obciaznik, palec, opona, sruba_z)
    return replace(g, obejma=obejma.policz(u, promien_calosci(g), dol - NAD_PANELEM if lico is None else lico, przed, uwagi)), uwagi


def promien_calosci(g):
    """Gałka razem z oponą, która wystaje z jej boku."""
    return max(g.r, promien_opony(g) if g.opona else 0.0)


def zasieg_z_obejma(ust, sr):
    """Promień miejsca na panelu, które zajmie gałka z obejmą; policzony z samych ustawień, bo układ pyta o to przed zbudowaniem gałki."""
    u = pelne(ust)
    guma = max(OPONA_WYSTAJE, bieznik.WZOR_NAD_GALKA + u["bieznik_gl"]) if u["opona"] else 0.0
    pierscien = obejma.policz(u, sr / 2 + guma, 0.0, "", [])
    return pierscien.r + obejma.LUZ_ROWKA if pierscien else 0.0


def _zeby(u, r):
    podzialka = {"zlobki": 5.2, "drobne": 1.8, "krata": PODZIALKA_KRATY, "fale": 7.5}.get(u["chwyt"])
    return max(int(round(2 * math.pi * r / podzialka)), 6) if podzialka else 0


def _opona(u, r, dol, gora, os, komora, przed, uwagi):
    """(dół, góra, promień dna rowka). Grubsza guma siedzi w głębszym podcięciu, a pod nią musi zostać cała piasta."""
    if not u["opona"] or u["ksztalt"] not in Z_OPONA:
        return ()
    gr, brzeg = u["opona_gr"], max(2.0, u["krawedz"] + 0.8)
    od_dolu = u["kolnierz_wys"] + NAD_KOLNIERZEM if u["ksztalt"] == "stopien" else 1.5
    srodek = max(os.sr / 2 + 2.0, os.plaska - os.sr / 2 + 1.8 + NAKRETKA_GR + 1.0 if u["mocowanie"] == "nakretka" else 0.0)
    if komora:
        # W małej gałce podcięcie zaczyna się dopiero nad nakrętką elementu; niżej na oba wgłębienia zabrakłoby ścianki.
        od_dolu = max(od_dolu, os.komora_wys - dol - max(r - komora - PRZY_KOMORZE, 0.0))
    if r - gr < srodek:
        uwagi.append(("ostrzezenie", przed + T("pod oponą nie ma miejsca na piastę; zwiększ średnicę do {0:.0f} mm albo weź cieńszą oponę").format(math.ceil(2 * (srodek + gr)))))
        return ()
    if u["bieznik"] not in (bieznik.ZLOBKI, "gladka") and u["bieznik_gl"] > najglebszy_bieznik(u) + 0.05:
        uwagi.append(("informacja", przed + T("bieżnik ma {0:.1f} mm głębokości, bo pod rowkiem musi zostać guma; na głębszy weź grubszą oponę").format(najglebszy_bieznik(u))))
    # Boki rowka idą pod 45°, więc grubsza opona potrzebuje wyższej gałki.
    potrzeba = od_dolu + brzeg + 2 * gr + 2.0
    if gora - dol < potrzeba:
        uwagi.append(("ostrzezenie", przed + T("na tę oponę gałka jest za niska; potrzebuje {0:.0f} mm wysokości").format(math.ceil(potrzeba))))
        return ()
    return dol + od_dolu, gora - brzeg, r - gr


def promien_opony(g):
    """Rowki wycina się w gumie, a wzór ze ścianki dokłada na niej, więc taka opona wystaje bardziej."""
    if g.u["bieznik"] in bieznik.ZE_SCIANEK:
        return g.r_dol + bieznik.WZOR_NAD_GALKA + min(g.u["bieznik_gl"], najglebszy_bieznik(g.u))
    return g.r_dol + OPONA_WYSTAJE


def najglebszy_bieznik(ust):
    """Pod rowkiem musi zostać guma, inaczej opona pęknie przy zakładaniu. Wzór ze ścianki leży na gumie, więc jej nie osłabia."""
    if ust["bieznik"] in bieznik.ZE_SCIANEK:
        return NAJWYZSZY_WZOR
    return max(ust["opona_gr"] + OPONA_WYSTAJE - bieznik.POD_ROWKIEM, 0.4)


def _wysokosc_sruby(u, os, dol, komora):
    """Śruba trafia w dolną część osi, ale nad komorą nakrętki elementu."""
    if u["mocowanie"] not in ("nakretka", "wkret"):
        return 0.0
    return max(dol, os.komora_wys if komora else dol) + NAKRETKA_KLUCZ / 2 + 0.8


def _palec(u, r, os, gora, przed, uwagi):
    if u["palec"] == "brak" or u["ksztalt"] in ("strzalka", "gwiazda"):
        return ()
    promien = u["palec_sr"] / 2 if u["palec"] == "dolek" else KORBKA_SR / 2
    odleglosc = r - promien - max(u["krawedz"], 1.0) - 0.8
    if odleglosc < promien * 0.75:
        uwagi.append(("ostrzezenie", przed + T("dołek na palec albo korbka nie mieści się na czole; zwiększ średnicę gałki")))
        return ()
    if u["palec"] == "korbka":
        return odleglosc, promien, min(KORBKA_OTWOR, gora - os.komora_wys - 2.0)
    # Nad końcem osi musi zostać materiał, gdy dołek sięga środka gałki.
    return odleglosc, promien, min(3.5, promien * 0.45, 3.5 if odleglosc - promien > os.sr / 2 else gora - os.koniec - 0.8)


def _obciaznik(u, r, opona, os, dol, gora, palec, przed, uwagi):
    """Pierścieniowa komora na stalowe podkładki albo śrut w żywicy: cięższa gałka kręci się dalej sama."""
    if not u["obciaznik"]:
        return ()
    wew, zew = max(os.sr / 2 + 5.0 + (3.0 if u["mocowanie"] == "nakretka" else 0.0), 0.0), (opona[2] if opona else r) - 2.2
    wierzch = gora - 2.0 - (palec[2] + 1.0 if palec else max(u["krawedz"], 1.0))
    if zew - wew < 4.0 or wierzch - dol < 5.0:
        uwagi.append(("ostrzezenie", przed + T("na komorę obciążnika gałka jest za mała; potrzeba ok. 40 mm średnicy")))
        return ()
    return wew, zew, wierzch


# ------------------------------------------------------------------ kształty planu

def ksztalty(g, ident, uklad, wlasciciel=""):
    """Gałka i jej osobne części jako kształty planu; `ident` kończy nazwy części."""
    u, swoje = g.u, dict(uklad=uklad, wlasciciel=wlasciciel)
    wynik = [Ksztalt(f"galka_{ident}", DODAJ, "galka", (g,), g.dol, g.gora, opis=T("gałka"), **swoje)]
    if g.opona:
        wynik += _opona_tpu(g, f"opona_{ident}", swoje)
    if u["palec"] == "korbka" and g.palec:
        wynik += _korbka(g, f"korbka_{ident}", swoje)
    if u["swiatlo"] != "brak":
        wynik.append(Ksztalt(f"swiecacy_znak_{ident}", DODAJ, "swiecacy_znak", (g,), g.os.koniec, g.gora, opis=T("świecący znak"), **swoje))
    if g.obejma:
        wynik += obejma.ksztalty(g.obejma, ident, swoje)
    if u["wskaznik_osobno"] and u["wskaznik"] != "brak" and u["swiatlo"] != "kreska":
        wynik.append(Ksztalt(f"wskaznik_{ident}", DODAJ, "wskaznik_galki", (g,), g.gora - 1.0, g.gora, opis=T("wskaźnik"), **swoje))
    return wynik


def _opona_tpu(g, czesc, swoje):
    dol, gora, dno = g.opona
    opis, u, skok = T("opona gałki"), g.u, g.u["bieznik_skok"]
    gl, r = min(u["bieznik_gl"], najglebszy_bieznik(u)), promien_opony(g)
    if u["bieznik"] != bieznik.ZLOBKI:
        return [Ksztalt(czesc, DODAJ, "opona_galki", (bieznik.Opona(r, g.r_dol, dno, dol, gora, u["bieznik"], gl, skok),), dol, gora, opis=opis, **swoje)]
    skos = g.r_dol - dno
    wynik = [walec(czesc, DODAJ, 0, 0, r, dol, gora, opis=opis, **swoje), walec(czesc, OTWOR, 0, 0, dno, dol - 1.0, gora + 1.0, opis=opis, **swoje),
             walec(czesc, OTWOR, 0, 0, dno, dol + skos, dol, opis=opis, rozszerzenie=skos, **swoje), walec(czesc, OTWOR, 0, 0, dno, gora - skos, gora, opis=opis, rozszerzenie=skos, **swoje)]
    ile, promien = max(int(2 * math.pi * r / skok), 12), max(ZLOBEK_OPONY, gl)
    od_osi = r + promien - gl
    for k in range(ile):
        a = 2 * math.pi * k / ile
        wynik.append(walec(czesc, OTWOR, od_osi * math.cos(a), od_osi * math.sin(a), promien, dol - 1.0, gora + 1.0, opis="chwyt", **swoje))
    return wynik


def _korbka(g, czesc, swoje):
    """Uchwyt kręci się na śrubie M3 z łbem schowanym od góry."""
    od_osi, r, _ = g.palec
    a = kat_palca(g)
    x, y, z0, opis = od_osi * math.cos(a), od_osi * math.sin(a), g.gora + KORBKA_LUZ, T("korbka")
    return [walec(czesc, DODAJ, x, y, r, z0, z0 + KORBKA_WYS - 1.5, opis=opis, **swoje), walec(czesc, DODAJ, x, y, r - 1.5, z0 + KORBKA_WYS, z0 + KORBKA_WYS - 1.5, opis=opis, rozszerzenie=1.5, **swoje),
            walec(czesc, OTWOR, x, y, SRUBA_SR / 2, z0 - 1.0, z0 + KORBKA_WYS + 1.0, opis=opis, **swoje), walec(czesc, OTWOR, x, y, 3.1, z0 + KORBKA_WYS - 3.4, z0 + KORBKA_WYS + 1.0, opis=opis, **swoje)]


def kat_palca(g):
    """Dołek i korbka stoją po prawej u góry, a gdy jest wskaźnik, po przeciwnej stronie niż on."""
    return -math.pi / 2 if g.u["wskaznik"] != "brak" else math.pi / 4


def dlugosc_sruby_korbki(g):
    """Handlowa długość śruby M3: przez korbkę i w gałkę."""
    potrzeba = KORBKA_WYS - 3.4 + KORBKA_LUZ + g.palec[2] - 1.0
    return max(n for n in (12, 16, 20, 25, 30) if n <= potrzeba + 0.5)


# ------------------------------------------------------------------ zarysy

def przekroj_osi(g):
    """Zarys otworu na oś: koło, koło ze ścięciem albo 18 ząbków."""
    r, luz = g.os.sr / 2 + g.luz, g.luz
    if g.os.rowki or g.u["rowki"]:
        return [(q * math.cos(math.pi * k / 18), q * math.sin(math.pi * k / 18)) for k in range(36) for q in ((r if k % 2 else r - 0.28),)]
    return kolo_ze_scieciem(r, g.os.plaska - g.os.sr / 2 + luz)


def kolo_ze_scieciem(r, plaska, n=48):
    """Koło ścięte na wysokości `plaska`; przy pełnej osi ścięcie wypada poza kołem."""
    if plaska >= r - 1e-6:
        return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    a = math.asin(plaska / r)
    od, zakres = math.pi - a, math.pi + 2 * a
    return [(r * math.cos(od + zakres * k / n), r * math.sin(od + zakres * k / n)) for k in range(n + 1)]


def zarys_boku(g):
    """Wielokąt zarysu korpusu w rzucie z góry; None, gdy bok jest okrągły albo wycinają go walce z `wciecia`."""
    u, r = g.u, max(g.r_dol, g.r_gora)
    if u["ksztalt"] == "wielokat":
        return [(r * math.cos(2 * math.pi * k / u["boki"] + math.pi / 2), r * math.sin(2 * math.pi * k / u["boki"] + math.pi / 2)) for k in range(int(u["boki"]))]
    if u["ksztalt"] in ("strzalka", "gwiazda") or g.opona or u["chwyt"] not in ("drobne", "krata"):
        return None
    gl = 0.55 if u["chwyt"] == "drobne" else 0.8
    return [(q * math.cos(a), q * math.sin(a)) for k in range(2 * g.zeby) for q, a in ((r + STEPIENIE if k % 2 else r - gl, math.pi * k / g.zeby),)]


def wciecia(g):
    """(liczba, promień walca, głębokość) wcięć na boku; None, gdy ich nie ma."""
    u, r = g.u, max(g.r_dol, g.r_gora)
    if u["ksztalt"] == "gwiazda":
        n = max(int(u["boki"]), 3)
        return n, 2.2 * r / n, 0.24 * r
    if g.opona or u["ksztalt"] in ("wielokat", "strzalka"):
        return None
    return {"zlobki": (g.zeby, 1.5, 0.8), "fale": (g.zeby, 4.0, 1.2)}.get(u["chwyt"])


def rowki_kraty(g):
    """Wysokości poziomych rowków, które z pionowymi ząbkami dają kratę."""
    u = g.u
    if u["chwyt"] != "krata" or g.opona or u["ksztalt"] not in ("walec", "stopien", "stozek"):
        return []
    od, do = g.dol + (u["kolnierz_wys"] if u["ksztalt"] == "stopien" else 0.0) + 2.5, g.gora - max(u["krawedz"], 0.5) - 2.0
    ile = max(int((do - od) / PODZIALKA_KRATY), 0)
    return [od + (do - od - ile * PODZIALKA_KRATY) / 2 + k * PODZIALKA_KRATY for k in range(ile + 1)] if do > od else []
