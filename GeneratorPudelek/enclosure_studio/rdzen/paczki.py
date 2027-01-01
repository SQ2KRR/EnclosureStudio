"""Paczki z podzespołami: same dane (JSON i zdjęcia), nigdy kod.

Paczka to plik ZIP z kartami albo pełnymi wpisami biblioteki, albo pojedynczy
plik JSON. Czytamy ją w pamięci, nic nie rozpakowujemy na dysk przed zgodą
użytkownika, a z nazw plików bierzemy tylko ostatni człon.
"""

import io
import json
import os
import re
import zipfile
from dataclasses import dataclass, field

from . import biblioteka as bib
from . import karta, konstrukcja, projekt as pr, walidacja
from .przestrzen import obejmij
from enclosure_studio.jezyk import T

FORMAT, WERSJA = "GeneratorPudelek.paczka", "1.0"
OBRAZY = (".jpg", ".jpeg", ".png")
NAJWIEKSZY_PLIK, NAJWIECEJ_PLIKOW = 12 * 1024 * 1024, 200
ROLE = ("plytka", "twarde", "przelotowe", "na_panelu", "przewody", "rezerwa")      # „na_panelu”: część leżąca na zewnętrznym licu, która zasłania na nim miejsce
RODZAJE_ZLACZY = ("usb_c", "usb_micro", "usb_mini", "sma", "gwintowane", "prostokatne", "okragle", "okno", "dostep", "regulacja", "sterowanie", "dlawik", "antena")


@dataclass
class Pozycja:
    """Jeden podzespół z paczki razem z tym, co program o nim wie."""

    plik: str
    definicja: dict = None
    karta: dict = None
    bledy: list = field(default_factory=list)
    braki: list = field(default_factory=list)       # zdania „co jeszcze zmierzyć”
    uwagi: list = field(default_factory=list)

    @property
    def nazwa(self):
        return self.definicja["nazwa"] if self.definicja else (self.karta or {}).get("nazwa") or self.plik

    @property
    def pomiary(self):
        """Wymiary, które plik podaje jako zmierzone; tylko użytkownik wie, czy to prawda."""
        return [w["opis"] for w in (self.definicja or {}).get("wymiary", {}).values() if w.get("zrodlo") in ("pomiar", "potwierdzone")]


@dataclass
class Paczka:
    plik: str
    nazwa: str = ""
    numer: str = ""
    pozycje: list = field(default_factory=list)
    zdjecia: dict = field(default_factory=dict)      # nazwa pliku → bajty
    bledy: list = field(default_factory=list)

    @property
    def dobre(self):
        return [q for q in self.pozycje if q.definicja and not q.bledy]


# ------------------------------------------------------------------ odczyt

def wczytaj(sciezka, wkrety=None):
    """Paczka z pliku ZIP albo JSON; kłopoty trafiają do `bledy`, bo wszystkie pokazujemy naraz."""
    nazwa = os.path.basename(sciezka)
    try:
        if os.path.getsize(sciezka) > 5 * NAJWIEKSZY_PLIK:
            return Paczka(nazwa, bledy=[T("plik jest za duży na paczkę podzespołów")])
        with open(sciezka, "rb") as f:
            return z_bajtow(nazwa, f.read(), wkrety)
    except OSError as blad:
        return Paczka(nazwa, bledy=[T("nie da się odczytać pliku: {0}").format(blad.strerror or blad)])


def z_bajtow(nazwa, dane, wkrety=None):
    paczka = Paczka(nazwa)
    pliki = _z_archiwum(paczka, dane) if zipfile.is_zipfile(io.BytesIO(dane)) else {nazwa: dane}
    opis = _json(pliki.pop("paczka.json", b"{}"))
    if isinstance(opis, dict):
        paczka.nazwa, paczka.numer = str(opis.get("nazwa", "")), str(opis.get("numer", ""))
        if opis and opis.get("format") != FORMAT:
            paczka.bledy.append(T("paczka.json: pole „format” musi mieć wartość „{0}”").format(FORMAT))
    else:
        paczka.bledy.append(T("paczka.json nie jest poprawnym plikiem JSON"))
    for plik, tresc in sorted(pliki.items()):
        if plik.lower().endswith(OBRAZY):
            paczka.zdjecia[plik] = tresc
        elif plik.lower().endswith(".json"):
            paczka.pozycje.append(_pozycja(plik, tresc))
        else:
            paczka.bledy.append(T("{0}: pominięty, bo paczka może zawierać tylko pliki JSON oraz zdjęcia JPG i PNG").format(plik))
    if not paczka.pozycje and not paczka.bledy:
        paczka.bledy.append(T("w pliku nie ma żadnego podzespołu"))
    for q in paczka.pozycje:
        _dokoncz(q, paczka, wkrety or {})
    return paczka


def _z_archiwum(paczka, dane):
    wynik = {}
    with zipfile.ZipFile(io.BytesIO(dane)) as z:
        wpisy = [w for w in z.infolist() if not w.is_dir()]
        if len(wpisy) > NAJWIECEJ_PLIKOW:
            paczka.bledy.append(T("paczka ma {0} plików; dozwolone jest {1}").format(len(wpisy), NAJWIECEJ_PLIKOW))
            return wynik
        for w in wpisy:
            nazwa = os.path.basename(w.filename.replace("\\", "/"))
            if not nazwa or nazwa.startswith("."):
                continue
            # Zapisany w archiwum rozmiar może kłamać, więc czytamy najwyżej o bajt więcej, niż wolno.
            with z.open(w) as f:
                tresc = f.read(NAJWIEKSZY_PLIK + 1)
            if len(tresc) > NAJWIEKSZY_PLIK:
                paczka.bledy.append(T("{0}: plik jest za duży").format(nazwa))
                continue
            if nazwa in wynik:
                paczka.bledy.append(T("{0}: dwa pliki o tej samej nazwie").format(nazwa))
            wynik[nazwa] = tresc
    return wynik


def _json(tresc):
    try:
        return json.loads(tresc.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        return None


def _pozycja(plik, tresc):
    dane = _json(tresc)
    if not isinstance(dane, dict):
        return Pozycja(plik, bledy=[T("to nie jest poprawny plik JSON; częste przyczyny to przecinek po ostatnim polu albo tekst przed klamrą")])
    if dane.get("format") == karta.FORMAT:
        q = Pozycja(plik, karta=dane)
        try:
            q.definicja = karta.definicja(dane)
            q.braki = [f"{pole}: {jak}" for pole, jak in karta.braki(dane)]
        except karta.BladKarty as blad:
            q.bledy = blad.bledy
        return q
    if dane.get("schemat") == bib.SCHEMAT_ELEMENTU:
        q = Pozycja(plik, definicja={k: v for k, v in dane.items() if k != "wlasny"})
        q.bledy = sprawdz_pelny(q.definicja)
        if q.bledy:
            q.definicja = None
        else:
            q.braki = [T("{0}: brak wartości").format(q.definicja['wymiary'][n]['opis']) for n in bib.brakujace(q.definicja)]
        return q
    return Pozycja(plik, bledy=[T("nieznany rodzaj pliku; karta podzespołu zaczyna się od \"format\": \"{0}\"").format(karta.FORMAT)])


def sprawdz_pelny(d):
    """Pełny wpis biblioteki z obcej ręki: każde działanie musi dać się policzyć, zanim trafi do projektu."""
    try:
        bib.sprawdz_podzespol(d)
        bledy = [T("wymiary.{0}: brakuje pola „{1}”").format(n, pole) for n, w in d["wymiary"].items() for pole in ("wartosc", "zrodlo", "opis") if pole not in w]
        bledy += [T("wymiary.{0}: nieznane źródło „{1}”").format(n, w.get('zrodlo')) for n, w in d["wymiary"].items() if w.get("zrodlo") not in bib.ZRODLA]
        bledy += [T("bryly[{0}]: nieznana rola „{1}”; dozwolone: {2}").format(i, b.get('rola'), ', '.join(ROLE)) for i, b in enumerate(d["bryly"]) if b.get("rola") not in ROLE]
        bledy += [T("zlacza[{0}]: nieznany rodzaj „{1}”").format(i, z.get('rodzaj')) for i, z in enumerate(d.get("zlacza", [])) if z.get("rodzaj") not in RODZAJE_ZLACZY]
        if bledy or bib.brakujace(d):
            return bledy
        p = bib.Postac(d)
        for i, b in enumerate(p.bryly()):
            if any(a > c + 1e-9 for a, c in zip(b.od, b.do)):
                bledy.append(T("bryly[{0}] „{1}”: pole „od” musi być mniejsze od „do”").format(i, b.nazwa))
        p.strefy(), p.otwory()
        return bledy
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, SyntaxError) as blad:
        return [T("nie da się policzyć podzespołu: {0}: {1}").format(type(blad).__name__, blad)]


def _dokoncz(q, paczka, wkrety):
    """Zdjęcia, których brakuje, i próba w pustej obudowie: dopiero ona mówi, czy podzespół naprawdę działa."""
    if not q.definicja:
        return
    for strona, n in list((q.definicja.get("nakladki") or {}).items()):
        if n.get("plik") not in paczka.zdjecia:
            q.uwagi.append(T("nie ma zdjęcia „{0}”, więc podzespół dostanie rysunek zamiast zdjęcia").format(n.get('plik')))
            del q.definicja["nakladki"][strona]
    if q.definicja.get("miniatura") and q.definicja["miniatura"] not in paczka.zdjecia:
        del q.definicja["miniatura"]
    if q.braki or q.bledy:
        return
    try:
        q.uwagi += _proba(q.definicja, wkrety)
    except Exception as blad:  # noqa: BLE001 — cudzy opis może zepsuć rachunek na wiele sposobów, a każdy z nich dyskwalifikuje plik
        q.bledy.append(T("program nie potrafi zbudować obudowy z tym podzespołem: {0}: {1}").format(type(blad).__name__, blad))


def _proba(d, wkrety):
    p = pr.nowy(T("Próba"))
    p["wkrety"] = dict(wkrety)
    pr.dodaj_element(p, d)
    raport = walidacja.sprawdz(konstrukcja.zbuduj(p))
    return [T("w próbnej obudowie: {0}").format(u.tresc) for u in raport.bledy]


# ------------------------------------------------------------------ dodawanie

def obniz_pomiary(definicja):
    """Bez potwierdzenia użytkownika „pomiar” z cudzego pliku jest tylko założeniem."""
    for w in definicja["wymiary"].values():
        if w.get("zrodlo") in ("pomiar", "potwierdzone"):
            w["zrodlo"] = "zalozenie"
    return definicja


def gabaryty(definicja):
    """(dł, szer, wys) całego podzespołu albo None, gdy brakuje wymiarów."""
    if bib.brakujace(definicja):
        return None
    od, do = obejmij(bib.Postac(definicja).bryly())
    return tuple(do[i] - od[i] for i in range(3))


def nazwa_zdjecia(definicja, plik):
    """Nazwa z identyfikatorem podzespołu: dwie paczki z plikiem gora.jpg nie nadpiszą sobie zdjęć."""
    return plik if plik.startswith(definicja["id"]) else f"{definicja['id']}_{re.sub(r'[^A-Za-z0-9._-]+', '_', plik)}"


def przygotuj(pozycja, zdjecia, pomiary_potwierdzone):
    """(definicja, {plik: bajty}) gotowe do zapisania w bibliotece użytkownika."""
    d = json.loads(json.dumps(pozycja.definicja))
    if not pomiary_potwierdzone:
        obniz_pomiary(d)
    pliki = {}
    for n in (d.get("nakladki") or {}).values():
        nowa = nazwa_zdjecia(d, n["plik"])
        pliki[nowa] = zdjecia[n["plik"]]
        n["plik"] = nowa
    if d.get("miniatura"):
        nowa = nazwa_zdjecia(d, d["miniatura"])
        pliki[nowa] = zdjecia[d["miniatura"]]
        d["miniatura"] = nowa
    return d, pliki


def zapisz(sciezka, definicje, zdjecia, nazwa="", numer="1.0"):
    """Paczka z wybranych podzespołów, do wysłania komuś albo przeniesienia na drugi komputer."""
    with zipfile.ZipFile(sciezka, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("paczka.json", json.dumps({"format": FORMAT, "wersja": WERSJA, "nazwa": nazwa, "numer": numer}, ensure_ascii=False, indent=1))
        for d in definicje:
            z.writestr(f"podzespoly/{d['id']}.json", json.dumps({k: v for k, v in d.items() if k != "wlasny"}, ensure_ascii=False, indent=1))
        for plik, tresc in zdjecia.items():
            z.writestr(f"zdjecia/{plik}", tresc)


# ------------------------------------------------------------------ rozmowa z AI

def opis_dla_ai(paczka):
    """Tekst do wklejenia z powrotem: co jest źle i w jakiej postaci odesłać poprawkę."""
    wiersze = [T("Plik „{0}” z kartą podzespołu nie przeszedł sprawdzenia. Popraw go i odeślij cały plik JSON, bez komentarzy.").format(paczka.plik), ""]
    wiersze += [f"- {b}" for b in paczka.bledy]
    for q in paczka.pozycje:
        if q.bledy or q.braki:
            wiersze.append(f"{q.plik}:")
            wiersze += [T("- błąd: {0}").format(b) for b in q.bledy] + [T("- brak wartości: {0}. Nie zgaduj; zapytaj mnie o ten pomiar.").format(b) for b in q.braki]
    wiersze += ["", T("Zasady: pole „format” to „{0}”, wymiary w milimetrach jako {{\"wartosc\": liczba, \"zrodlo\": \"pomiar\" | \"karta\" | \"zdjecie\" | \"zalozenie\"}}. Źródło „pomiar” wolno wpisać tylko dla liczb, które sam Ci podałem.").format(karta.FORMAT)]
    return "\n".join(wiersze)
