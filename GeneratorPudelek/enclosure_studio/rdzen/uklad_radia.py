"""Rozkładanie elementów po panelach radiostacji: ekran z lewej, duża gałka z prawej, złącza z tyłu, płytki na szufladach.

Zero planszy leży na środku panelu, a x i y biegną tak, jak widać panel
z zewnątrz. Program tylko proponuje układ; każdy element można potem przesunąć.
"""

import math

from . import galka, pietra, uklad_pieter, walidacja
from .konstrukcja import zbuduj
from .uklad_rury import na_szufladzie, ustaw_w_scianie
from .umieszczenie import umiesc
from .wnetrze import obrys_elementu
from enclosure_studio.jezyk import T

ODSTEP, MIEDZY_BLOKAMI, MIEDZY_ZLACZAMI = 3.0, 6.0, 10.0
DUZA_GALKA = 30.0
NA_SZUFLADE = 30.0            # tyle wysokości profilu zajmuje przeciętna szuflada z płytką
WKRETY = ("wkret_2x10", "wkret_2x6")     # od najmocniejszego; krótszy bierzemy, gdy dłuższy przebiłby panel
MOCOWANIA_PANELU = ("slupki", "dociski", "brak")
STROJENIE = ("enkoder_optyczny_38",)
SZER_TYLU = 110.0
DOCISK = 3.6                 # o tyle słupki docisków wystają poza płytkę
SZEROKIE = ("antena", "dlawik")


# ------------------------------------------------------------------ gdzie co stoi

def gdzie(definicja):
    """Ścianka, na której element ma sens, albo 1, gdy jego miejsce jest na szufladzie."""
    if definicja.get("panel_radia"):
        return definicja["panel_radia"]
    if any(z["rodzaj"] == "okno" for z in definicja.get("zlacza", [])):
        return "przod"
    if na_szufladzie(definicja):
        # Moduł z osią, czujnik ruchu i tym podobne muszą patrzeć na zewnątrz, choć są zwykłymi płytkami.
        return "przod" if definicja["mocowanie"].get("montaz") == "pokrywa" else 1
    return "przod" if definicja["kategoria"] == "Elementy sterujące" else "tyl"


def przenies(projekt, e, nr):
    """Stawia element na wskazanej ściance albo szufladzie razem z tym, co się przez to zmienia."""
    e["pietro"] = nr
    if nr in pietra.PANELE:
        _na_panel(projekt, e)
        return
    d = projekt["definicje"][e["typ"]]
    if e["montaz"] == "pokrywa":
        e.update(montaz="dno", postawa="lezy", kat=0, z=d["mocowanie"]["odstep"])
        rodzaj = d["mocowanie"]["rodzaj"]
        e["mocowanie"]["rodzaj"] = "slupki" if d.get("otwory") and rodzaj in ("wsporniki", "ramka") else rodzaj
    if d.get("zlacza") and not na_szufladzie(d):
        ustaw_w_scianie(e, d, "y-")


def _na_panel(projekt, e):
    d = projekt["definicje"][e["typ"]]
    if d.get("zlacza") and not na_szufladzie(d):
        ustaw_w_scianie(e, d, "pokrywa")
        zaproponuj_galke(projekt, e)
        return
    ekran = d["mocowanie"].get("montaz") == "pokrywa"
    e.update(montaz="pokrywa", postawa="lezy", z=d["mocowanie"]["odstep"] if ekran else 1.0)
    if {**d["mocowanie"], **e["mocowanie"]}["rodzaj"] in ("wsporniki", "ramka", "brak", "polka", "szyny", "zatrzaski", "pionowe"):
        e["mocowanie"]["rodzaj"] = "slupki" if d.get("otwory") else "dociski"
        rodzaje = MOCOWANIA_PANELU[0 if d.get("otwory") else 1:]
    else:
        rodzaje = ()
    if not e["blokady"].get("kat") and _okno_pionowe(projekt, e):
        e["kat"] = (e["kat"] + 90) % 360
    if not dobierz_wkret(projekt, e):
        _inne_mocowanie(projekt, e, rodzaje)


def _inne_mocowanie(projekt, e, rodzaje):
    """Przy małych wyświetlaczach szkło nie zostawia miejsca na słupki; wtedy płytkę łapią dociski, a w ostateczności klej."""
    for rodzaj in rodzaje:
        e["mocowanie"]["rodzaj"] = rodzaj
        if dobierz_wkret(projekt, e):
            return


def _okno_pionowe(projekt, e):
    """Ekran radiostacji leży szerzej niż wyżej."""
    z = next((z for z in umiesc(projekt, e).zlacza if z.rodzaj == "okno"), None)
    if z is None or "szer" not in z.gniazdo:
        return False
    szeroko = abs(z.szerokosc[0]) > 0.5
    return (z.gniazdo["szer"] < z.gniazdo["wys"]) == szeroko and z.gniazdo["szer"] != z.gniazdo["wys"]


def dobierz_wkret(projekt, e):
    """Najdłuższy wkręt, który nie przebije panelu na wylot; fałsz, gdy z tym mocowaniem nie pasuje żaden."""
    if e["mocowanie"].get("rodzaj") not in ("slupki", "dociski"):
        return True
    nr = pietra.pietro(projekt, e)
    for wkret in (w for w in WKRETY if w in projekt["wkrety"]):
        e["mocowanie"]["wkret"] = wkret
        panel = pietra.podprojekt(projekt, nr)
        plan = zbuduj({**panel, "elementy": [q for q in panel["elementy"] if q["id"] == e["id"]]})
        if e["id"] in plan.mocowania and not any(u.element == e["id"] for u in walidacja.sprawdz(plan).bledy):
            return True
    return False


def zaproponuj_galke(projekt, e, nazwa=None):
    """Element z osią dostaje gałkę z generatora; własnego wyboru użytkownika nie ruszamy."""
    d = projekt["definicje"][e["typ"]]
    if "galka_sr" not in d["wymiary"]:
        return
    z = d["zlacza"][0]["id"]
    if nazwa is None and "galka" in e["zlacza"].get(z, {}):
        return
    if nazwa is None:
        nazwa = "strojenie" if e["typ"] in STROJENIE else "strzalka" if e["typ"].startswith("przelacznik") else "radiowa"
    zaloz_galke(e, z, *galka.gotowa(nazwa))


def zaloz_galke(e, z, sr, wys, ust):
    """Wygląd gałki jest ustawieniem złącza, a jej wielkość wymiarem elementu, bo od niej zależy miejsce na panelu."""
    e["zlacza"].setdefault(z, {})["galka"] = ust
    e["wymiary"].update(galka_sr={"wartosc": sr, "zrodlo": "potwierdzone"}, galka_wys={"wartosc": wys, "zrodlo": "potwierdzone"})


# ------------------------------------------------------------------ rozkład na ściankach

def _prostokat(projekt, e):
    """Miejsce elementu na panelu razem z ramką szybki, gałką i mocowaniem."""
    nr = pietra.pietro(projekt, e)
    u = umiesc(projekt, e)
    x0, y0, x1, y1 = obrys_elementu(pietra.podprojekt(projekt, nr), u, przy_brzegu=False)
    if e["mocowanie"].get("rodzaj") == "dociski":
        x0, y0, x1, y1 = x0 - DOCISK, y0 - DOCISK, x1 + DOCISK, y1 + DOCISK
    if any(z.rodzaj in SZEROKIE for z in u.zlacza):
        # Podstawa anteny i nakrętka dławika są przed panelem szersze niż ich gniazda za nim.
        x0, x1, y0, y1 = (f(v, *(q[i] for b in u.bryly if b.rola != "przewody" for q in (b.dol, b.gora))) for f, v, i in ((min, x0, 0), (max, x1, 0), (min, y0, 1), (max, y1, 1)))
    return x0, y0, x1, y1


def _wymiar(projekt, e):
    x0, y0, x1, y1 = _prostokat(projekt, e)
    return x1 - x0, y1 - y0


class _Blok:
    """Prostokąt z rozłożonymi elementami; położenia liczy się od jego środka."""

    def __init__(self, miejsca=(), szer=0.0, wys=0.0):
        self.miejsca, self.szer, self.wys = list(miejsca), szer, wys

    @classmethod
    def element(cls, projekt, e):
        return cls([(e, 0.0, 0.0)], *_wymiar(projekt, e))

    @classmethod
    def obok(cls, bloki, odstep=ODSTEP):
        bloki = [b for b in bloki if b.miejsca]
        szer, x, miejsca = sum(b.szer for b in bloki) + odstep * max(len(bloki) - 1, 0), 0.0, []
        for b in bloki:
            miejsca += [(e, dx - szer / 2 + x + b.szer / 2, dy) for e, dx, dy in b.miejsca]
            x += b.szer + odstep
        return cls(miejsca, szer, max((b.wys for b in bloki), default=0.0))

    @classmethod
    def pod_soba(cls, bloki, odstep=ODSTEP):
        bloki = [b for b in bloki if b.miejsca]
        wys, y, miejsca = sum(b.wys for b in bloki) + odstep * max(len(bloki) - 1, 0), 0.0, []
        for b in bloki:
            miejsca += [(e, dx, dy + wys / 2 - y - b.wys / 2) for e, dx, dy in b.miejsca]
            y += b.wys + odstep
        return cls(miejsca, max((b.szer for b in bloki), default=0.0), wys)

    @classmethod
    def rzedy(cls, projekt, elementy, szer, odstep=ODSTEP):
        """Elementy w rzędach nie szerszych niż `szer`; ostatni rząd nie zostaje z jednym elementem, gdy da się podzielić równiej."""
        bloki = [cls.element(projekt, e) for e in elementy]
        if not bloki:
            return cls()
        suma = sum(b.szer + odstep for b in bloki) - odstep
        ile = max(math.ceil(suma / max(szer, max(b.szer for b in bloki)) - 1e-6), 1)
        w_rzedzie = math.ceil(len(bloki) / ile)
        return cls.pod_soba([cls.obok(bloki[k:k + w_rzedzie], odstep) for k in range(0, len(bloki), w_rzedzie)], odstep)

    def ustaw(self, projekt):
        for e, x, y in self.miejsca:
            x0, y0, x1, y1 = _prostokat(projekt, e)
            e["x"], e["y"] = round(e["x"] + x - (x0 + x1) / 2, 1), round(e["y"] + y - (y0 + y1) / 2, 1)


def _srednica_galki(projekt, e):
    return umiesc(projekt, e).postac.liczba("galka_sr") if "galka_sr" in projekt["definicje"][e["typ"]]["wymiary"] else 0.0


def _przod(projekt, elementy):
    ekrany = [e for e in elementy if any(z["rodzaj"] == "okno" for z in projekt["definicje"][e["typ"]].get("zlacza", []))]
    galki = [e for e in elementy if e not in ekrany and (_srednica_galki(projekt, e) or e["typ"].startswith("pokretlo") or "enkoder" in e["typ"])]
    duze = [e for e in galki if max(_wymiar(projekt, e)) >= DUZA_GALKA]
    male, reszta = [e for e in galki if e not in duze], [e for e in elementy if e not in ekrany + galki]
    gora_lewa, gora_prawa = _Blok.obok([_Blok.element(projekt, e) for e in ekrany]), _Blok.obok([_Blok.element(projekt, e) for e in duze])
    gniazda = [e for e in reszta if projekt["definicje"][e["typ"]]["kategoria"] == "Złącza panelowe"]
    pod_ekranem = max(gora_lewa.szer, 70.0)
    lewa = _Blok.pod_soba([gora_lewa, _Blok.rzedy(projekt, [e for e in reszta if e not in gniazda], pod_ekranem), _Blok.rzedy(projekt, gniazda, pod_ekranem)])
    prawa = _Blok.pod_soba([gora_prawa, _Blok.rzedy(projekt, male, max(gora_prawa.szer * 1.3, 75.0))])
    return _Blok.obok([lewa, prawa], MIEDZY_BLOKAMI)


def _rodzaj_zlacza(e):
    """Anteny z lewej, zasilanie z prawej: tak przewód zasilania nie leży na wejściu odbiornika."""
    nazwa = e["typ"]
    if any(k in nazwa for k in ("so239", "gniazdo_n", "sma", "anten")):
        return 0
    return 2 if any(k in nazwa for k in ("xt60", "powerpole", "gniazdo_dc", "bezpiecznik")) else 1


def rozloz_panel(projekt, nr):
    """Układa od nowa wszystko, co na tym panelu nie jest zablokowane."""
    ruchome = [e for e in pietra.elementy(projekt, nr) if not e["blokady"].get("pozycja")]
    if not ruchome:
        return
    if nr == "przod":
        blok = _przod(projekt, ruchome)
    else:
        # Panel i tak ma szerokość przodu, więc złącza mogą stanąć luźno, a palce zmieszczą się między wtykami.
        przod = max([SZER_TYLU] + [2 * max(-q[0], q[2]) for q in (_prostokat(projekt, e) for e in pietra.elementy(projekt, "przod"))])
        blok = _Blok.rzedy(projekt, sorted(ruchome, key=_rodzaj_zlacza), przod, MIEDZY_ZLACZAMI)
    blok.ustaw(projekt)


def rozloz(projekt):
    """Rozdziela elementy między ścianki i szuflady, a potem układa każdą z nich."""
    plytki = []
    for e in projekt["elementy"]:
        if e["blokady"].get("pozycja") and "pietro" in e:
            continue
        nr = gdzie(projekt["definicje"][e["typ"]])
        if nr in pietra.PANELE:
            przenies(projekt, e, nr)
        else:
            przenies(projekt, e, e["pietro"] if e.get("pietro") not in (*pietra.PANELE, None) else 1)
            plytki.append(e)
    for nr in pietra.PANELE:
        rozloz_panel(projekt, nr)
    rozloz_szuflady(projekt, plytki)


def rozloz_szuflady(projekt, plytki):
    """Tyle szuflad, ile mieści się w wysokości wyznaczonej przez panele; płytki po równo od najszerszej."""
    wysokosc = max((max(_prostokat(projekt, e)[3] for e in swoje) * 2 for nr in pietra.KONCE for swoje in [pietra.elementy(projekt, nr)] if swoje), default=0.0)
    projekt["parametry"]["szafka_pietra"] = min(max(round(wysokosc / NA_SZUFLADE), 1), max(len(plytki), 1), pietra.NAJWIECEJ)
    zajete = {nr: 0.0 for nr in range(1, pietra.ile(projekt) + 1)}
    for e in sorted(plytki, key=lambda e: -max(_wymiar_plytki(projekt, e))):
        e["pietro"] = min(zajete, key=lambda nr: (zajete[nr], nr))
        zajete[e["pietro"]] += max(_wymiar_plytki(projekt, e)) + ODSTEP
    for nr in zajete:
        uklad_pieter.ustaw_rzad(projekt, nr, "bez_zmian")


def _wymiar_plytki(projekt, e):
    od, do = umiesc(projekt, {**e, "montaz": "dno"}).postac.baza()
    return do[0] - od[0], do[1] - od[1]


# ------------------------------------------------------------------ pojedyncze elementy

def dostaw(projekt, e, nr, cel=(0.0, 0.0)):
    """Nowy element staje w wolnym miejscu panelu najbliżej punktu `cel` albo za ostatnim na szufladzie."""
    przenies(projekt, e, nr)
    if nr not in pietra.PANELE:
        uklad_pieter.dostaw(projekt, e)
        return
    inne = [_prostokat(projekt, q) for q in pietra.elementy(projekt, nr) if q is not e]
    e["x"] = e["y"] = 0.0
    x0, y0, x1, y1 = _prostokat(projekt, e)
    szer, wys = x1 - x0 + ODSTEP, y1 - y0 + ODSTEP
    dx, dy = max([60.0, szer / 2, abs(cel[0]) + szer / 2] + [abs(v) for q in inne for v in (q[0], q[2])]), max([20.0, wys / 2, abs(cel[1]) + wys / 2] + [abs(v) for q in inne for v in (q[1], q[3])])
    miejsce = pietra.wolne_miejsce((-dx, -dy, dx, dy), szer, wys, inne, cel, 2.0) or (max((q[2] for q in inne), default=0.0) + szer / 2, 0.0)
    e["x"], e["y"] = round(miejsce[0] - (x0 + x1) / 2, 1), round(miejsce[1] - (y0 + y1) / 2, 1)


# ------------------------------------------------------------------ zmiana kształtu obudowy

def wejdz(projekt):
    """Elementy z innej obudowy trafiają na panele i szuflady; projekt, który już był radiostacją, wraca do swojego podziału."""
    projekt["parametry"]["szafka_przod"] = "y-"      # w radiostacji przodem jest zawsze przedni panel
    if not any(e.get("pietro") in pietra.PANELE for e in projekt["elementy"]):
        for e in projekt["elementy"]:
            e.pop("pietro", None)
        rozloz(projekt)
        return
    for e in projekt["elementy"]:
        przenies(projekt, e, e["pietro"] if e.get("pietro") in pietra.PANELE else pietra.pietro(projekt, e))


def wyjdz(projekt):
    """W innych obudowach zostaje jedna pokrywa: przód trafia na nią, a złącza z tyłu na tylną ściankę."""
    for e in projekt["elementy"]:
        if e.get("pietro") in pietra.PANELE and e["pietro"] != "przod" and not na_szufladzie(projekt["definicje"][e["typ"]]) and projekt["definicje"][e["typ"]]["zlacza"][0]["rodzaj"] != "glosnik":
            ustaw_w_scianie(e, projekt["definicje"][e["typ"]], "y+")
            e["z"] = 14.0
    uklad_pieter.wyjdz(projekt)


def opis_miejsca(projekt, nr):
    return pietra.opis(projekt, nr) if nr not in pietra.PANELE else T("{0} radiostacji").format(pietra.PANELE[nr])
