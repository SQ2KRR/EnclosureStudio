"""Piętra szafki z szufladami: co stoi na którym i jakie ma ustawienia.

Każde ustawienie szuflady ma wartość wspólną dla całej szafki, a pojedyncze
piętro może mieć własną. Dzięki temu dziesięć szuflad ustawia się tak samo
szybko jak jedną, a mimo to każda może być inna.
"""

import math

from .przestrzen import Uklad, obrot_z, sciana_dla_osi
from enclosure_studio.jezyk import T

NAJWIECEJ = 10
KATY_PRZODU = {"y-": 0, "x+": 90, "y+": 180, "x-": 270}
LOKALNE = {"x-": (-1, 0, 0), "x+": (1, 0, 0), "y-": (0, -1, 0), "y+": (0, 1, 0)}
# Szuflada to pudełko otwarte od góry. Wszystko, co opisuje pokrywę i wygląd zwykłej obudowy, należy w szafce do jej korpusu.
BEZ_POKRYWY = {
    "ksztalt": "prostokatna", "rodzaj_pokrywy": "brak", "pokrywa": 0.0, "zakladka": 0.0, "promien": 0.8, "krawedz_dna": "brak", "krawedz_pokrywy": "brak",
    "uszczelnienie": False, "uszczelki_zlaczy": False, "uszczelki_otworow": False, "uszczelki_pokrywy": False, "szybka": False, "wentylacja": "brak",
    "zebra": False, "radiator": "brak", "naroza": "okragle", "cokol": False, "ramka_okna": False, "oslony_zlaczy": False, "narozniki_tpu": False, "uszy": "brak", "napis": "",
    **{f"{granica}_d{os}": 0.0 for granica in ("min", "max") for os in "xyz"},
}


# Wspólna pokrywa leży w druku licem na stole, więc nic nie może z niej wystawać; dławik dostaje za to dłuższą tuleję od środka.
PLASKI_PRZOD = {"plaski_przod": True, "kolnierze_zlaczy": False}


def ile(projekt):
    return min(max(int(projekt["parametry"]["szafka_pietra"]), 1), NAJWIECEJ)


def pietro(projekt, e):
    """Numer piętra elementu. Po zmniejszeniu liczby pięter element zjeżdża na najwyższe, a po zwiększeniu wraca na swoje."""
    return min(max(int(e.get("pietro", 1)), 1), ile(projekt))


def elementy(projekt, nr):
    return [e for e in projekt["elementy"] if pietro(projekt, e) == nr]


# ------------------------------------------------------------------ ustawienia piętra

def ustawienie(projekt, nr, nazwa):
    return projekt.get("pietra", {}).get(str(nr), {}).get(nazwa, projekt["parametry"][nazwa])


def ma_wlasne(projekt, nr, nazwa):
    return nazwa in projekt.get("pietra", {}).get(str(nr), {})


def ustaw(projekt, nazwa, wartosc, nr=None):
    """Bez numeru zmienia wszystkie piętra, więc usuwa też ich własne wartości tego ustawienia."""
    if nr is not None:
        projekt.setdefault("pietra", {}).setdefault(str(nr), {})[nazwa] = wartosc
        return
    projekt["parametry"][nazwa] = wartosc
    for wlasne in projekt.get("pietra", {}).values():
        wlasne.pop(nazwa, None)


def przywroc_wspolne(projekt, nr):
    """Kasuje własne ustawienia piętra; nazwa zostaje, bo opisuje zawartość, a nie wygląd."""
    wlasne = projekt.get("pietra", {}).get(str(nr), {})
    projekt.setdefault("pietra", {})[str(nr)] = {k: v for k, v in wlasne.items() if k == "nazwa"}


def nazwa(projekt, nr):
    return projekt.get("pietra", {}).get(str(nr), {}).get("nazwa", "").strip()


def opis(projekt, nr):
    wlasna = nazwa(projekt, nr)
    return T("Szuflada {0}").format(nr) + (f" ({wlasna})" if wlasna else "")


# ------------------------------------------------------------------ kierunki

def obrot(projekt):
    """Obraca układ szafki, w którym przód patrzy w −Y, do wybranej strony otwierania."""
    return Uklad(obrot_z(KATY_PRZODU[projekt["parametry"]["szafka_przod"]]))


def sciana_swiata(projekt, lokalna):
    return sciana_dla_osi(obrot(projekt).wektor(LOKALNE[lokalna]))


def sciana_lokalna(projekt, sciana):
    return next(k for k in LOKALNE if sciana_swiata(projekt, k) == sciana)


def w_poprzek(projekt):
    """Czy szerokość szuflady biegnie wzdłuż osi Y projektu."""
    return KATY_PRZODU[projekt["parametry"]["szafka_przod"]] % 180 == 90


# ------------------------------------------------------------------ szuflada jako zwykłe pudełko

def parametry(projekt, nr):
    """Parametry pudełka, którym jest szuflada. Wspólna pokrywa ma jedną grubość, więc decyduje najgrubsza potrzebna."""
    p, wspolna = projekt["parametry"], projekt["parametry"]["szafka_czola"] == "wspolna"
    sciana = max(ustawienie(projekt, n, "pietro_scianka") for n in (range(1, ile(projekt) + 1) if wspolna else (nr,)))
    return {**p, **BEZ_POKRYWY, "sciana": sciana, "dno": ustawienie(projekt, nr, "pietro_dno_gr"), **(PLASKI_PRZOD if wspolna else {})}


def podprojekt(projekt, nr, **narzucone):
    """Szuflada jest pudełkiem bez pokrywy, więc mocowania, otwory i kontrolę liczy ten sam kod co w każdej obudowie.

    Elementy i przewody są tymi samymi słownikami co w projekcie: trasa poprowadzona na piętrze od razu w nim zostaje.
    """
    p = {**parametry(projekt, nr), **narzucone}
    swoje = [_bez_pokrywy(e) for e in elementy(projekt, nr)]
    identy = {e["id"] for e in swoje}
    przewody = [q for q in projekt["przewody"] if q["od"][0] in identy and q["do"][0] in identy]
    return {**projekt, "parametry": p, "elementy": swoje, "przewody": przewody, "faktury": {}}


def _bez_pokrywy(e):
    if e["montaz"] != "pokrywa" and not e["mocowanie"].get("dopasuj_okno"):
        return e
    return {**e, "montaz": "dno" if e["montaz"] == "pokrywa" else e["montaz"], "mocowanie": {**e["mocowanie"], "dopasuj_okno": False}}


def miedzy_pietrami(projekt):
    """Przewody, których końce leżą w różnych szufladach."""
    gdzie = {e["id"]: pietro(projekt, e) for e in projekt["elementy"]}
    return [q for q in projekt["przewody"] if len({gdzie.get(q["od"][0]), gdzie.get(q["do"][0])} - {None}) == 2]


# ------------------------------------------------------------------ szukanie wolnego miejsca

def wolne_miejsce(obszar, szer, wys, zajete, cel, krok=1.0):
    """Środek prostokąta najbliższy punktu `cel`, który mieści się w obszarze i nie zachodzi na zajęte; None, gdy go nie ma."""
    x0, y0, x1, y1 = obszar
    xs, ys = _pozycje(x0 + szer / 2, x1 - szer / 2, cel[0], krok), _pozycje(y0 + wys / 2, y1 - wys / 2, cel[1], krok)
    for x, y in sorted(((x, y) for x in xs for y in ys), key=lambda q: math.dist(q, cel)):
        if not any(x - szer / 2 < b[2] and x + szer / 2 > b[0] and y - wys / 2 < b[3] and y + wys / 2 > b[1] for b in zajete):
            return x, y
    return None


def _pozycje(od, do, cel, krok):
    """Siatka zaczepiona w punkcie docelowym, żeby bez przeszkód wypadło dokładnie on."""
    if do < od - 1e-6:
        return []
    srodek = min(max(cel, od), do)
    wstecz, naprzod = int((srodek - od) / krok + 1e-6), int((do - srodek) / krok + 1e-6)
    return [srodek + n * krok for n in range(-wstecz, naprzod + 1)]
