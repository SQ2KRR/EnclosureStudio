"""Karta podzespołu: prosty opis płytki, z którego powstaje pełny wpis biblioteki.

Kartę wypełnia kreator ze zdjęciem albo dowolne AI według „Zestawu dla AI”.
Zawiera tylko to, co da się zmierzyć: wymiary, otwory, złącza, przyciski
i diody. Bryły, ścianki i mocowania dobiera program, więc autor karty nie musi
znać budowy dodatku.

Początek układu leży w lewym dolnym narożu płytki, patrząc od strony elementów.
X biegnie w prawo wzdłuż długości, Y do góry. Wszystko w milimetrach.
"""

import re

from . import biblioteka as bib
from enclosure_studio.jezyk import T

FORMAT, WERSJA = "GeneratorPudelek.karta", "1.0"
KATEGORIE = ("Mikrokontrolery", "GNSS / RTK", "Wyświetlacze", "Czujniki", "Łączność", "Moduły", "Anteny", "Zasilanie", "Własne")
ZRODLA = ("pomiar", "karta", "zdjecie", "zalozenie")
KRAWEDZIE = {"lewa": (0, -1), "prawa": (0, 1), "dolna": (1, -1), "gorna": (1, 1)}      # (oś, zwrot)
STRONY = ("gora", "dol")
OGONKI = str.maketrans("ąćęłńóśźż", "acelnoszz")
STREFA_ANTENY, LUZ_DO_SCIANKI = 8.0, 0.3
POD_SZYNE = 3.4                # od spodu tyle miejsca przy boku płytki zajmuje szyna
NAJMNIEJSZY_ODSTEP = 7.5       # wkręt Ø2×10 przechodzi przez laminat i musi się schować w słupku

# Rodzaj złącza: (nazwa, gniazdo (szer, wys, r), wtyczka (szer, wys, dł, r), źródło wymiarów wtyczki, wejście wtyczki w gniazdo)
USB = {
    "usb_c": ("USB-C", (9.0, 3.2, 1.4), (12.35, 6.5, 35.0, 2.0), "norma", 0.4),
    "usb_micro": ("micro-USB", (8.0, 3.0, 0.6), (10.6, 8.5, 25.6, 1.5), "norma", 0.4),
    "usb_mini": ("mini-USB", (7.5, 3.6, 0.6), (11.0, 8.5, 27.0, 1.5), "norma", 0.4),
}
ZLACZA = {**{k: v[0] for k, v in USB.items()}, "sma": T("SMA na krawędzi płytki"), "prostokatne": T("Inne, prostokątne"), "okragle": T("Inne, okrągłe")}

LICZBA, TEKST, LISTA = "liczba", "tekst", "lista"
_POLOZENIE = {"x": (LICZBA, -20, 400), "y": (LICZBA, -20, 400)}
_OPIS_PLYTKI = {"dlugosc": (LICZBA, 5, 400), "szerokosc": (LICZBA, 5, 400), "grubosc": (LICZBA, 0.4, 6)}
_POLA = {
    "otwory": {**_POLOZENIE, "srednica": (LICZBA, 1, 10)},
    "elementy": {"nazwa": TEKST, "strona": STRONY, **_POLOZENIE, "dlugosc": (LICZBA, 0.5, 400), "szerokosc": (LICZBA, 0.5, 400), "wysokosc": (LICZBA, 0.2, 100)},
    "zlacza": {"nazwa": TEKST, "rodzaj": tuple(ZLACZA), "krawedz": tuple(KRAWEDZIE), "strona": STRONY, "srodek": (LICZBA, 0, 400), "wystaje": (LICZBA, -10, 60),
               "os_od_spodu": (LICZBA, -30, 60), "szerokosc": (LICZBA, 1, 100), "wysokosc": (LICZBA, 1, 60), "srednica": (LICZBA, 1, 60),
               "wtyczka_szerokosc": (LICZBA, 1, 120), "wtyczka_wysokosc": (LICZBA, 1, 80), "wtyczka_dlugosc": (LICZBA, 5, 150)},
    "przyciski": {"nazwa": TEKST, **_POLOZENIE, "wysokosc": (LICZBA, 0.2, 60)},
    "diody": {"nazwa": TEKST, **_POLOZENIE, "wysokosc": (LICZBA, 0.2, 60)},
    "wyprowadzenia": {"nazwa": TEKST, "strona": STRONY, **_POLOZENIE},
}
_EKRAN = {**_POLOZENIE, "szerokosc": (LICZBA, 3, 300), "wysokosc": (LICZBA, 3, 300), "grubosc": (LICZBA, 0.3, 20), "szklo_x": (LICZBA, -20, 400), "szklo_y": (LICZBA, -20, 400),
          "szklo_szerokosc": (LICZBA, 3, 320), "szklo_wysokosc": (LICZBA, 3, 320)}
_ANTENA = {**_POLOZENIE, "dlugosc": (LICZBA, 1, 200), "szerokosc": (LICZBA, 1, 200)}
WYMAGANE = {"otwory": ("x", "y", "srednica"), "elementy": ("nazwa", "x", "y", "dlugosc", "szerokosc", "wysokosc"), "zlacza": ("rodzaj", "krawedz", "srodek", "wystaje"),
            "przyciski": ("nazwa", "x", "y"), "diody": ("nazwa", "x", "y"), "wyprowadzenia": ("nazwa", "x", "y")}
_KLUCZE = {"format", "wersja", "nazwa", "skrot", "kategoria", "opis", "plytka", "gora", "dol", "ekran", "antena", "zdjecia", "uwagi", *_POLA}

JAK_ZMIERZYC = {
    "plytka.dlugosc": T("zmierz suwmiarką dłuższy bok laminatu, bez wystających gniazd"), "plytka.szerokosc": T("zmierz suwmiarką krótszy bok laminatu"),
    "plytka.grubosc": T("zmierz grubość samego laminatu, zwykle 1,0 albo 1,6 mm"), "gora": T("zmierz od górnej powierzchni laminatu do najwyższego elementu"),
    "dol": T("zmierz od spodu laminatu do końca najdłuższego pinu albo lutu"),
}


class BladKarty(bib.BladBiblioteki):
    """Karty nie da się użyć; `bledy` to lista zdań, które można odesłać autorowi albo AI."""

    def __init__(self, bledy):
        super().__init__("; ".join(bledy))
        self.bledy = list(bledy)


# ------------------------------------------------------------------ odczyt i sprawdzenie

def nowa(nazwa=""):
    return {"format": FORMAT, "wersja": WERSJA, "nazwa": nazwa, "skrot": "", "kategoria": "Własne", "opis": "", "plytka": {"dlugosc": None, "szerokosc": None, "grubosc": {"wartosc": 1.6, "zrodlo": "zalozenie"}},
            "gora": None, "dol": None, **{k: [] for k in _POLA}, "zdjecia": {}, "uwagi": []}


def wartosc(pole):
    """Liczba z pola zapisanego wprost albo jako {wartosc, zrodlo}; None, gdy jej brakuje."""
    return pole.get("wartosc") if isinstance(pole, dict) else pole


def zrodlo(pole):
    """Sama liczba bez źródła jest tylko założeniem: nikt nie powiedział, skąd pochodzi."""
    return pole.get("zrodlo", "zalozenie") if isinstance(pole, dict) else "zalozenie"


def sprawdz(k):
    """Zdania opisujące wszystkie błędy naraz, żeby poprawiać plik jeden raz, a nie po jednym polu."""
    if not isinstance(k, dict) or k.get("format") != FORMAT:
        return [T("pole „format” musi mieć wartość „{0}”").format(FORMAT)]
    bledy = [T("nieznane pole „{0}”; dozwolone: {1}").format(q, ', '.join(sorted(_KLUCZE))) for q in sorted(set(k) - _KLUCZE)]
    if str(k.get("wersja", "")).split(".")[0] != WERSJA.split(".")[0]:
        bledy.append(T("pole „wersja” musi mieć wartość „{0}”").format(WERSJA))
    if not str(k.get("nazwa") or "").strip():
        bledy.append(T("brakuje pola „nazwa”"))
    if k.get("kategoria", "Własne") not in KATEGORIE:
        bledy.append(T("nieznana kategoria „{0}”; dozwolone: {1}").format(k.get('kategoria'), ', '.join(KATEGORIE)))
    bledy += _sprawdz_obiekt("plytka", k.get("plytka") or {}, _OPIS_PLYTKI, ("dlugosc", "szerokosc"))
    for nazwa in ("gora", "dol"):
        bledy += _sprawdz_pole(nazwa, k.get(nazwa), (LICZBA, 0, 100))
    for nazwa, pola in _POLA.items():
        bledy += _sprawdz_liste(nazwa, k.get(nazwa) or [], pola)
    for nazwa, pola, wymagane in (("ekran", _EKRAN, ("x", "y", "szerokosc", "wysokosc", "grubosc")), ("antena", _ANTENA, tuple(_ANTENA))):
        if k.get(nazwa):
            bledy += _sprawdz_obiekt(nazwa, k[nazwa], pola, wymagane)
    if not isinstance(k.get("zdjecia") or {}, dict) or set(k.get("zdjecia") or {}) - set(STRONY):
        bledy.append(T("pole „zdjecia” może mieć tylko „gora” i „dol” z nazwami plików"))
    return bledy or _sprawdz_polozenia(k)


def _sprawdz_liste(nazwa, lista, pola):
    if not isinstance(lista, list):
        return [T("pole „{0}” musi być listą").format(nazwa)]
    return [b for i, q in enumerate(lista) for b in _sprawdz_obiekt(f"{nazwa}[{i}]", q, pola, WYMAGANE[nazwa])]


def _sprawdz_obiekt(sciezka, q, pola, wymagane):
    if not isinstance(q, dict):
        return [T("{0}: musi być obiektem z polami {1}").format(sciezka, ', '.join(pola))]
    bledy = [T("{0}: nieznane pole „{1}”; dozwolone: {2}").format(sciezka, n, ', '.join(pola)) for n in sorted(set(q) - set(pola))]
    bledy += [T("{0}.{1}: brakuje pola; gdy nie znasz wartości, wpisz null").format(sciezka, n) for n in wymagane if n not in q]
    return bledy + [b for n, opis in pola.items() if n in q for b in _sprawdz_pole(f"{sciezka}.{n}", q[n], opis)]


def _sprawdz_pole(sciezka, pole, opis):
    if opis == TEKST:
        return [] if isinstance(pole, str) and pole.strip() else [T("{0}: musi być niepustym tekstem").format(sciezka)]
    if isinstance(opis, tuple) and opis[0] != LICZBA:
        return [] if pole in opis else [T("{0}: wartość „{1}” jest nieznana; dozwolone: {2}").format(sciezka, pole, ', '.join(opis))]
    if isinstance(pole, dict) and (set(pole) - {"wartosc", "zrodlo", "tolerancja", "uwaga"} or pole.get("zrodlo", "zalozenie") not in ZRODLA):
        return [T("{0}: zapis wymiaru to {{\"wartosc\": liczba, \"zrodlo\": jedno z: {1}}}").format(sciezka, ', '.join(ZRODLA))]
    v = wartosc(pole)
    if v is None:
        return []
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return [T("{0}: „{1}” nie jest liczbą").format(sciezka, v)]
    _, od, do = opis
    return [] if od <= v <= do else [T("{0}: {1:g} mm jest poza zakresem {2}–{3} mm").format(sciezka, v, od, do)]


def _sprawdz_polozenia(k):
    """Dopiero przy poprawnych polach wiadomo, czy otwory i złącza trafiają w płytkę."""
    dl, szer = (wartosc(k["plytka"].get(n)) for n in ("dlugosc", "szerokosc"))
    if dl is None or szer is None:
        return []
    bledy = []
    for nazwa in ("otwory", "elementy", "przyciski", "diody", "wyprowadzenia"):
        for i, q in enumerate(k.get(nazwa) or []):
            x, y = wartosc(q.get("x")), wartosc(q.get("y"))
            zapas = 15.0 if nazwa == "elementy" else 0.0
            if x is not None and not -zapas <= x <= dl + zapas or y is not None and not -zapas <= y <= szer + zapas:
                bledy.append(T("{0}[{1}]: punkt ({2}, {3}) leży poza płytką {4:g} × {5:g} mm").format(nazwa, i, x, y, dl, szer))
    for i, z in enumerate(k.get("zlacza") or []):
        granica, s = (szer if z["krawedz"] in ("lewa", "prawa") else dl), wartosc(z.get("srodek"))
        if s is not None and s > granica:
            bledy.append(T("zlacza[{0}].srodek: {1:g} mm wychodzi poza krawędź „{2}” o długości {3:g} mm").format(i, s, z['krawedz'], granica))
        for pole in {"prostokatne": ("szerokosc", "wysokosc"), "okragle": ("srednica",)}.get(z["rodzaj"], ()):
            if pole not in z:
                bledy.append(T("zlacza[{0}]: rodzaj „{1}” wymaga pola „{2}”").format(i, z['rodzaj'], pole))
    return bledy


def braki(k):
    """[(pole, co zrobić)] — czego jeszcze nie wiadomo i jak to zmierzyć."""
    wynik = []
    for sciezka, pole in _wymiary(k):
        if wartosc(pole) is None:
            wynik.append((sciezka, JAK_ZMIERZYC.get(sciezka) or _jak(k, sciezka)))
    return wynik


def _wymiary(k):
    for n in ("dlugosc", "szerokosc", "grubosc"):
        yield f"plytka.{n}", (k.get("plytka") or {}).get(n)
    yield "gora", k.get("gora")
    yield "dol", k.get("dol")
    for nazwa, wymagane in WYMAGANE.items():
        for i, q in enumerate(k.get(nazwa) or []):
            for n in wymagane:
                if isinstance(_POLA[nazwa][n], tuple) and _POLA[nazwa][n][0] == LICZBA:
                    yield f"{nazwa}[{i}].{n}", q.get(n)
    for n in ("x", "y", "szerokosc", "wysokosc", "grubosc") if k.get("ekran") else ():
        yield f"ekran.{n}", k["ekran"].get(n)


def _jak(k, sciezka):
    m = re.match(r"(\w+)\[(\d+)\]\.(\w+)", sciezka)
    if not m:
        return T("zmierz ten wymiar ekranu")
    lista, i, pole = m.group(1), int(m.group(2)), m.group(3)
    nazwa = k[lista][i].get("nazwa") or {"otwory": T("otwór {0}").format(i + 1), "zlacza": ZLACZA.get(k[lista][i].get("rodzaj"), T("złącze"))}.get(lista, f"{lista} {i + 1}")
    opis = {"x": T("odległość od lewej krawędzi płytki"), "y": T("odległość od dolnej krawędzi płytki"), "srednica": T("średnica"), "wystaje": T("o ile gniazdo wystaje poza krawędź laminatu"),
            "srodek": T("odległość osi złącza od początku krawędzi"), "wysokosc": T("wysokość nad laminatem")}.get(pole, pole)
    return T("{0}: zmierz, {1}").format(nazwa, opis)


# ------------------------------------------------------------------ zamiana na wpis biblioteki

def identyfikator(nazwa, przedrostek="wlasny_"):
    rdzen = re.sub(r"[^a-z0-9]+", "_", nazwa.lower().translate(OGONKI)).strip("_") or "podzespol"
    return przedrostek + rdzen


class _Budowa:
    """Zbiera nazwane wymiary, żeby użytkownik mógł je potem poprawić w zakładce Element."""

    def __init__(self, k):
        self.k, self.wymiary, self.bryly, self.zlacza, self.zajete = k, {}, [], [], set()

    def wymiar(self, nazwa, pole, opis, domyslna=None, krytyczny=False):
        v = wartosc(pole)
        dane = {"wartosc": v if v is not None else domyslna, "zrodlo": zrodlo(pole) if v is not None else "zalozenie" if domyslna is not None else "brak", "opis": opis}
        if isinstance(pole, dict):
            dane.update({n: pole[n] for n in ("tolerancja", "uwaga") if n in pole})
        if krytyczny:
            dane["krytyczny"] = True
        self.wymiary[nazwa] = dane
        return nazwa

    def stala(self, nazwa, liczba, zr, opis, krytyczny=False):
        return self.wymiar(nazwa, {"wartosc": liczba, "zrodlo": "zalozenie"}, opis, krytyczny=krytyczny) if zr == "zalozenie" else self._z_normy(nazwa, liczba, zr, opis)

    def _z_normy(self, nazwa, liczba, zr, opis):
        self.wymiary[nazwa] = {"wartosc": liczba, "zrodlo": zr, "opis": opis}
        return nazwa

    def ident(self, nazwa):
        """Krótki identyfikator złącza, powtórzony nazwą nadal niepowtarzalny."""
        rdzen = identyfikator(nazwa, "")[:20].strip("_") or "zlacze"
        wolny = next(q for q in [rdzen, *(f"{rdzen}_{i}" for i in range(2, 99))] if q not in self.zajete)
        self.zajete.add(wolny)
        return wolny

    def bryla(self, nazwa, rola, od, do, barwa, **reszta):
        self.bryly.append({"nazwa": nazwa, "rola": rola, "od": od, "do": do, "barwa": barwa, **reszta})


def definicja(k, ident=None):
    """Pełny opis podzespołu w schemacie biblioteki; braki zostają brakami, a program zapyta o nie przed użyciem."""
    bledy = sprawdz(k)
    if bledy:
        raise BladKarty(bledy)
    b, plytka = _Budowa(k), k["plytka"]
    b.wymiar("pcb_dl", plytka.get("dlugosc"), T("Długość płytki"), krytyczny=True)
    b.wymiar("pcb_szer", plytka.get("szerokosc"), T("Szerokość płytki"), krytyczny=True)
    b.wymiar("pcb_gr", plytka.get("grubosc"), T("Grubość laminatu"), 1.6)
    b.wymiar("wys_gora", k.get("gora"), T("Najwyższy element nad laminatem"), krytyczny=True)
    b.wymiar("wys_dol", k.get("dol"), T("Piny i luty pod laminatem"), krytyczny=True)
    b.bryla(T("płytka"), "plytka", [0, 0, 0], ["pcb_dl", "pcb_szer", "pcb_gr"], "#1F6B4A")
    otwory = [{"x": b.wymiar(f"otwor{i}_x", q.get("x"), T("Otwór {0}: od lewej krawędzi").format(i)), "y": b.wymiar(f"otwor{i}_y", q.get("y"), T("Otwór {0}: od dolnej krawędzi").format(i)),
               "srednica": b.wymiar(f"otwor{i}_sr", q.get("srednica"), T("Otwór {0}: średnica").format(i))} for i, q in enumerate(k.get("otwory") or [], 1)]
    _elementy(b, k)
    for i, z in enumerate(k.get("zlacza") or [], 1):
        _zlacze(b, i, z)
    for lista, sygnal in (("przyciski", ""), ("diody", "dioda")):
        for i, q in enumerate(k.get(lista) or [], 1):
            _na_plytce(b, i, q, sygnal)
    if k.get("ekran"):
        _ekran(b, k["ekran"])
    nazwa = k["nazwa"].strip()
    d = {"schemat": bib.SCHEMAT_ELEMENTU, "id": ident or identyfikator(nazwa), "nazwa": nazwa, "skrot": (k.get("skrot") or nazwa).strip()[:18], "kategoria": k.get("kategoria", "Własne"),
         "opis": k.get("opis") or T("Płytka opisana kartą podzespołu."), "wymiary": b.wymiary, "bryly": b.bryly, "otwory": otwory, "zlacza": b.zlacza, "strefy": _strefy(k), "przylacza": _przylacza(b, k),
         "mocowanie": _mocowanie(k, otwory), "nakladki": _nakladki(k), "zdjecia": [], "uwagi": [str(u) for u in k.get("uwagi") or []]}
    bib.sprawdz_podzespol(d)
    return d


def _elementy(b, k):
    """Opisane elementy trafiają na swoje miejsca; resztę płytki zajmuje jedno pudło, bo lepiej zostawić za dużo miejsca niż za mało."""
    for strona, wys, nazwa, barwa in (("gora", "wys_gora", "elementy", "#30353C"), ("dol", "wys_dol", T("piny i luty"), "#B9BDC2")):
        # Element bez wysokości przykryje zbiorcze pudło, które sięga najwyższego punktu płytki.
        opisane = [q for q in k.get("elementy") or [] if q.get("strona", "gora") == strona and wartosc(q.get("wysokosc")) is not None]
        for q in opisane:
            x, y, dl, szer, w = (wartosc(q.get(n)) or 0.0 for n in ("x", "y", "dlugosc", "szerokosc", "wysokosc"))
            b.bryla(q["nazwa"], "twarde", [x, y, "pcb_gr" if strona == "gora" else -w], [x + dl, y + szer, f"pcb_gr + {w}" if strona == "gora" else 0], "#4A515A")
        najwyzej = max((wartosc(q.get("wysokosc")) or 0.0 for q in opisane), default=0.0)
        zadane = wartosc(k.get(strona))
        if opisane and (zadane is None or najwyzej >= zadane - 0.1):
            continue
        if zadane == 0:
            continue
        x0, x1 = _wolne_od_otworow(k)
        bok = f"min({POD_SZYNE if strona == 'dol' and not _na_wkrety(k) else 1}, pcb_szer/4)"
        b.bryla(nazwa, "twarde", [x0, bok, "pcb_gr" if strona == "gora" else f"-{wys}"], [f"pcb_dl - {x1}", f"pcb_szer - {bok}", f"pcb_gr + {wys}" if strona == "gora" else 0], barwa)


def _wolne_od_otworow(k):
    """Odsunięcie pudła elementów od lewej i prawej krawędzi, żeby łby wkrętów miały miejsce."""
    dl, lewa, prawa = wartosc(k["plytka"].get("dlugosc")), 1.0, 1.0
    for q in k.get("otwory") or []:
        x = wartosc(q.get("x"))
        if x is None or dl is None:
            return 6.5, 6.5
        if x < dl / 4:
            lewa = max(lewa, round(x + 3.2, 1))
        elif x > 3 * dl / 4:
            prawa = max(prawa, round(dl - x + 3.2, 1))
    return lewa, prawa


def _zlacze(b, i, z):
    nazwa, rodzaj = z.get("nazwa") or ZLACZA[z["rodzaj"]], z["rodzaj"]
    id_, p = b.ident(nazwa), f"zl{i}"
    os_, zwrot = KRAWEDZIE[z["krawedz"]]
    srodek = b.wymiar(f"{p}_srodek", z.get("srodek"), T("{0}: oś od początku krawędzi").format(nazwa), krytyczny=True)
    wystaje = b.wymiar(f"{p}_wystaje", z.get("wystaje"), T("{0}: wysunięcie poza płytkę").format(nazwa), krytyczny=True)
    if rodzaj == "sma":
        _sma(b, p, id_, nazwa, z, os_, zwrot, srodek, wystaje)
        return
    ksztalt, wys = _gniazdo(b, p, nazwa, z)
    os_z = b.wymiar(f"{p}_os_z", z.get("os_od_spodu"), T("{0}: wysokość osi od spodu laminatu").format(nazwa), f"pcb_gr + {wys}/2" if z.get("strona", "gora") == "gora" else f"-{wys}/2", krytyczny=True)
    opis = {"id": id_, "nazwa": nazwa, "rodzaj": rodzaj, "punkt": _punkt(os_, zwrot, wystaje, srodek, os_z), "os": [zwrot if n == os_ else 0 for n in range(3)],
            "sciana_od_czola": f"-({wystaje} - {LUZ_DO_SCIANKI})", "gniazdo": ksztalt}
    wtyczka = _wtyczka(b, p, nazwa, z)
    if wtyczka:
        opis.update(wtyczka=wtyczka, wtyk_od_czola=USB[rodzaj][4] if rodzaj in USB else 0.4)
    b.zlacza.append(opis)
    szer = ksztalt.get("szer", ksztalt.get("srednica"))
    _bryla_zlacza(b, nazwa, os_, zwrot, wystaje, srodek, szer, os_z, wys, 6.0, "walec" if ksztalt["ksztalt"] == "okrag" else "pudlo", r=ksztalt.get("r", 0.0))


def _gniazdo(b, p, nazwa, z):
    """(kształt otworu, nazwa wymiaru wysokości) gniazda."""
    if z["rodzaj"] == "okragle":
        sr = b.wymiar(f"{p}_sr", z.get("srednica"), T("{0}: średnica gniazda").format(nazwa), krytyczny=True)
        return {"ksztalt": "okrag", "srednica": sr}, sr
    if z["rodzaj"] in USB:
        szer, wys, r = USB[z["rodzaj"]][1]
        b.wymiar(f"{p}_szer", z.get("szerokosc"), T("{0}: szerokość gniazda").format(nazwa), szer)
        b.wymiar(f"{p}_wys", z.get("wysokosc"), T("{0}: wysokość gniazda").format(nazwa), wys)
    else:
        r = 0.5
        b.wymiar(f"{p}_szer", z.get("szerokosc"), T("{0}: szerokość gniazda").format(nazwa), krytyczny=True)
        b.wymiar(f"{p}_wys", z.get("wysokosc"), T("{0}: wysokość gniazda").format(nazwa), krytyczny=True)
    return {"ksztalt": "prostokat", "szer": f"{p}_szer", "wys": f"{p}_wys", "r": r}, f"{p}_wys"


def _wtyczka(b, p, nazwa, z):
    if z["rodzaj"] in USB:
        szer, wys, dl, r = USB[z["rodzaj"]][2]
        zr = USB[z["rodzaj"]][3]
        pola = (("szer", "wtyczka_szerokosc", szer, T("szerokość")), ("wys", "wtyczka_wysokosc", wys, T("wysokość")), ("dl", "wtyczka_dlugosc", dl, T("długość")))
        for krotko, pole, liczba, opis in pola:
            tekst = T("{0}: {1} obudowy wtyczki").format(nazwa, opis)
            b.wymiar(f"{p}_wt_{krotko}", z[pole], tekst) if pole in z else b.stala(f"{p}_wt_{krotko}", liczba, zr, tekst)
        return {"ksztalt": "prostokat", "szer": f"{p}_wt_szer", "wys": f"{p}_wt_wys", "r": r, "dlugosc": f"{p}_wt_dl"}
    if not {"wtyczka_szerokosc", "wtyczka_wysokosc"} <= set(z):
        return None
    b.wymiar(f"{p}_wt_szer", z["wtyczka_szerokosc"], T("{0}: szerokość wtyczki").format(nazwa), krytyczny=True)
    b.wymiar(f"{p}_wt_wys", z["wtyczka_wysokosc"], T("{0}: wysokość wtyczki").format(nazwa), krytyczny=True)
    b.wymiar(f"{p}_wt_dl", z.get("wtyczka_dlugosc"), T("{0}: długość wtyczki").format(nazwa), 30.0)
    return {"ksztalt": "prostokat", "szer": f"{p}_wt_szer", "wys": f"{p}_wt_wys", "r": 1.0, "dlugosc": f"{p}_wt_dl"}


def _punkt(os_, zwrot, wystaje, srodek, z):
    czolo = f"-{wystaje}" if zwrot < 0 else f"{('pcb_dl', 'pcb_szer')[os_]} + {wystaje}"
    return [czolo, srodek, z] if os_ == 0 else [srodek, czolo, z]


def _bryla_zlacza(b, nazwa, os_, zwrot, wystaje, srodek, szer, os_z, wys, w_glab, ksztalt="pudlo", rola="przelotowe", od_krawedzi=None, r=0.0):
    krawedz = ("pcb_dl", "pcb_szer")[os_]
    wzdluz = (f"-{wystaje}", od_krawedzi if od_krawedzi is not None else w_glab) if zwrot < 0 else (f"{krawedz} + {-(od_krawedzi if od_krawedzi is not None else w_glab)}", f"{krawedz} + {wystaje}")
    w_poprzek = (f"{srodek} - {szer}/2", f"{srodek} + {szer}/2")
    od, do = ([a[i] for a in ((wzdluz, w_poprzek) if os_ == 0 else (w_poprzek, wzdluz))] + [f"{os_z} {'-+'[i]} {wys}/2"] for i in (0, 1))
    b.bryla(nazwa, rola, od, do, "#D5D8DB", ksztalt=ksztalt, os=os_, **({"r": r} if r else {}))


def _sma(b, p, id_, nazwa, z, os_, zwrot, srodek, wystaje):
    """Gniazdo SMA lutowane na krawędzi: kwadratowy kołnierz za ścianką, gwint przez ściankę."""
    os_z = b.wymiar(f"{p}_os_z", z.get("os_od_spodu"), T("{0}: oś od spodu laminatu").format(nazwa), 1.8, krytyczny=True)
    kolnierz = b.stala(f"{p}_kolnierz", 2.25, "zalozenie", T("{0}: lico kołnierza od krawędzi płytki").format(nazwa), True)
    bok = b.stala(f"{p}_kolnierz_bok", 6.5, "zalozenie", T("{0}: bok kołnierza").format(nazwa))
    gwint = b.stala(f"{p}_gwint", 6.35, "norma", T("{0}: średnica gwintu 1/4″-36").format(nazwa))
    nakretka = b.stala(f"{p}_nakretka", 9.3, "zalozenie", T("{0}: nakrętka wtyku po narożnikach").format(nazwa))
    b.zlacza.append({"id": id_, "nazwa": nazwa, "rodzaj": "sma", "punkt": _punkt(os_, zwrot, wystaje, srodek, os_z), "os": [zwrot if n == os_ else 0 for n in range(3)],
                     "sciana_od_czola": f"-({wystaje} - {kolnierz} - {LUZ_DO_SCIANKI})", "wtyk_od_czola": f"-({wystaje} - {kolnierz} - 2.0)", "gniazdo": {"ksztalt": "okrag", "srednica": gwint},
                     "wtyczka": {"ksztalt": "okrag", "srednica": nakretka, "dlugosc": 39},
                     "uszczelka": {"gwint": gwint, "kolnierz": f"{bok}*1.4142", "kolnierz_od_czola": f"-({wystaje} - {kolnierz})"}})
    _bryla_zlacza(b, T("kołnierz: {0}").format(nazwa), os_, zwrot, kolnierz, srodek, bok, os_z, bok, 0, rola="twarde")
    _bryla_zlacza(b, nazwa, os_, zwrot, wystaje, srodek, gwint, os_z, gwint, 0, "walec", od_krawedzi=-2.25)


def _na_plytce(b, i, q, sygnal):
    p, slowo = ("dioda" if sygnal else "przycisk") + str(i), "dioda" if sygnal else "przycisk"
    x = b.wymiar(f"{p}_x", q.get("x"), T("{0} {1}: od lewej krawędzi").format(slowo.capitalize(), q['nazwa']))
    y = b.wymiar(f"{p}_y", q.get("y"), T("{0} {1}: od dolnej krawędzi").format(slowo.capitalize(), q['nazwa']))
    wys = b.wymiar(f"{p}_wys", q.get("wysokosc"), T("{0} {1}: wysokość nad laminatem").format(slowo.capitalize(), q['nazwa']), 0.8 if sygnal else 2.0)
    b.zlacza.append({"id": b.ident(q["nazwa"]), "nazwa": f"{slowo} {q['nazwa']}", "rodzaj": "dostep", **({"sygnal": "dioda"} if sygnal else {}), "domyslnie": "brak", "punkt": [x, y, f"pcb_gr + {wys}"],
                     "os": [0, 0, 1], "sciana_od_czola": 0, "gniazdo": {"ksztalt": "okrag", "srednica": 2.0 if sygnal else 2.6}})


def _ekran(b, q):
    x, y = b.wymiar("ekran_x", q.get("x"), T("Obraz ekranu: od lewej krawędzi płytki"), krytyczny=True), b.wymiar("ekran_y", q.get("y"), T("Obraz ekranu: od dolnej krawędzi płytki"), krytyczny=True)
    szer, wys = b.wymiar("ekran_szer", q.get("szerokosc"), T("Szerokość obrazu"), krytyczny=True), b.wymiar("ekran_wys", q.get("wysokosc"), T("Wysokość obrazu"), krytyczny=True)
    gr = b.wymiar("ekran_gr", q.get("grubosc"), T("Szkło ekranu nad laminatem"), krytyczny=True)
    # Bez wymiarów szkła przyjmujemy 1 mm brzegu wokół obrazu; prawdziwe szkło jest zwykle większe, więc okno na pewno się w nim zmieści.
    sx, sy = b.wymiar("szklo_x", q.get("szklo_x"), T("Szkło: od lewej krawędzi"), "ekran_x - 1"), b.wymiar("szklo_y", q.get("szklo_y"), T("Szkło: od dolnej krawędzi"), "ekran_y - 1")
    ss, sw = b.wymiar("szklo_szer", q.get("szklo_szerokosc"), T("Szerokość szkła"), "ekran_szer + 2"), b.wymiar("szklo_wys", q.get("szklo_wysokosc"), T("Wysokość szkła"), "ekran_wys + 2")
    b.bryla(T("szkło ekranu"), "twarde", [sx, sy, "pcb_gr"], [f"{sx} + {ss}", f"{sy} + {sw}", f"pcb_gr + {gr}"], "#2B3038")
    b.zlacza.append({"id": b.ident("okno"), "nazwa": T("okno wyświetlacza"), "rodzaj": "okno", "punkt": [f"{x} + {szer}/2", f"{y} + {wys}/2", f"pcb_gr + {gr}"], "os": [0, 0, 1], "sciana_od_czola": 0.5,
                     "gniazdo": {"ksztalt": "prostokat", "szer": szer, "wys": wys, "r": 0.8}, "szklo": {"szer": ss, "wys": sw}})


def _strefy(k):
    q = k.get("antena")
    if not q:
        return []
    x, y, dl, szer = (wartosc(q.get(n)) or 0.0 for n in ("x", "y", "dlugosc", "szerokosc"))
    s = STREFA_ANTENY
    return [{"rodzaj": "antena", "nazwa": T("strefa anteny WiFi"), "od": [x - s, y - s, f"pcb_gr - {s}"], "do": [x + dl + s, y + szer + s, f"pcb_gr + {s}"]}]


def _przylacza(b, k):
    wynik = [{"id": b.ident(q["nazwa"]), "nazwa": q["nazwa"], "punkt": [wartosc(q.get("x")) or 0.0, wartosc(q.get("y")) or 0.0, "-wys_dol" if q.get("strona", "dol") == "dol" else "pcb_gr"]} for q in k.get("wyprowadzenia") or []]
    return wynik or [{"id": "srodek", "nazwa": "przewody", "punkt": ["pcb_dl/2", "pcb_szer/2", "pcb_gr + wys_gora"]}]


def _na_wkrety(k):
    """Czy płytkę da się przykręcić: co najmniej dwa otwory, przez które przejdzie wkręt Ø2."""
    srednice = [wartosc(q.get("srednica")) for q in k.get("otwory") or []]
    return len(srednice) >= 2 and all(s is None or s >= 2.2 for s in srednice)


def _podparcie(k):
    """Odsunięcie szyny od boku płytki: najbliżej krawędzi, ale tam, gdzie od spodu nie ma opisanych pinów."""
    dl, szer = (wartosc(k["plytka"].get(n)) for n in ("dlugosc", "szerokosc"))
    zajete = []
    for q in k.get("elementy") or []:
        x, y, a, b = (wartosc(q.get(n)) for n in ("x", "y", "dlugosc", "szerokosc"))
        if q.get("strona") == "dol" and None not in (x, y, a, b) and dl and x < dl - 7 and x + a > 7:
            zajete.append((y, y + b))
    kandydaci = [0.5 * i for i in range(2, int(2 * (szer or 0) / 2 - 5) + 1)]
    wolne = lambda od: not any(y0 < od + 2.3 and y1 > od - 0.3 for y0, y1 in zajete)
    return next((od for od in kandydaci if wolne(od) and wolne(szer - od - 2)), 1.0)


def _mocowanie(k, otwory):
    dol, na_wkrety = wartosc(k.get("dol")) or 0.0, _na_wkrety(k)
    wspolne = {"wkret": "wkret_2x10", "podpory": [], "podparcie_od_boku": _podparcie(k), "podparcie_szer": 2.0, "podparcie_od": "min(7, pcb_dl/4)", "podparcie_do": "pcb_dl - min(7, pcb_dl/4)", "wys_zaczepu": "pcb_gr + 0.3",
               "strefy_ogranicznika": [[1, "min(6, pcb_szer/3)"], ["pcb_szer - min(6, pcb_szer/3)", "pcb_szer - 1"]], "strefa_zatrzaskow": ["pcb_dl/2 - 5", "pcb_dl/2 + 5"]}
    if k.get("ekran"):
        return {"rodzaj": "wsporniki" if na_wkrety else "brak", "mozliwe": ["wsporniki", "slupki", "brak"] if na_wkrety else ["brak"], "odstep": 0.5, "montaz": "pokrywa", **wspolne}
    if na_wkrety:
        return {"rodzaj": "slupki", "mozliwe": ["slupki", "szyny", "zatrzaski", "dociski", "polka", "brak"], "odstep": max(round(dol + 1.5, 1), NAJMNIEJSZY_ODSTEP), **wspolne}
    if any(z["rodzaj"] == "sma" and z["krawedz"] in ("dolna", "gorna") for z in k.get("zlacza") or []):
        # Kołnierz SMA wystaje pod płytkę dokładnie tam, gdzie biegłaby szyna.
        return {"rodzaj": "dociski", "mozliwe": ["dociski", "brak"], "odstep": max(round(dol + 1.5, 1), NAJMNIEJSZY_ODSTEP), **wspolne}
    return {"rodzaj": "szyny", "mozliwe": ["szyny", "zatrzaski", "dociski", "brak"], "odstep": max(round(dol + 2.0, 1), 4.0), **wspolne}


def _nakladki(k):
    """Zdjęcie jest przycięte dokładnie do krawędzi laminatu, więc wystarczy podać jego wymiary; bez nich nie wiadomo, w jakiej skali je pokazać."""
    dl, szer = (wartosc(k["plytka"].get(n)) for n in ("dlugosc", "szerokosc"))
    if not dl or not szer:
        return {}
    return {strona: {"plik": plik, "od": [0, 0], "do": [dl, szer]} for strona, plik in (k.get("zdjecia") or {}).items() if plik}
