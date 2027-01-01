"""Biblioteka podzespołów i wkrętów.

Każdy podzespół to osobny plik JSON. Pliki fabryczne leżą w dodatku,
pliki użytkownika w jego katalogu danych i mają pierwszeństwo, więc
aktualizacja dodatku nigdy nie nadpisze własnych pomiarów.
"""

import copy
import json
import os
import re

from .. import sciezka
from . import wyrazenia
from .przestrzen import Bryla, Uklad
from enclosure_studio.jezyk import T

SCHEMAT_ELEMENTU = 2
ZRODLA = {
    "pomiar": T("pomiar użytkownika"),
    "potwierdzone": T("potwierdzone przez użytkownika"),
    "zdjecie": T("szacunek ze zdjęcia"),
    "zalozenie": T("założenie"),
    "wyliczenie": T("wyliczone"),
    "norma": T("wymiar z normy"),
    "karta": T("karta katalogowa"),
    "model": T("z pliku modelu"),
    "brak": T("brak wymiaru"),
}
POLA_TEKSTU = {"nazwa", "skrot", "opis", "uwaga", "uwagi", "podgrupa", "montaz_opis", "jak", "inne", "kroki", "kroki_koncowe", "nastawy", "warianty_nazwa", "wariant"}
KOLEJNOSC = ("Mikrokontrolery", "GNSS / RTK", "Wyświetlacze", "Czujniki", "Łączność", "Moduły", "Elementy sterujące", "Złącza panelowe", "Anteny", "Zasilanie", "Własne")
OBUDOWA_DOMYSLNA = {"lico_dlawika": 6.0, "lico_anteny": 3.6, "mufa_na_zewnatrz": 0.0, "sciana_zew": 3.0, "dno_gr": 3.0, "panel_gr": 3.0}      # do miniatur w bibliotece, zanim element trafi do obudowy
PEWNE = ("pomiar", "potwierdzone", "wyliczenie", "norma", "model")


class BladBiblioteki(ValueError):
    pass


def w_jezyku(o, pole=""):
    """Opis fabrycznego podzespołu z tekstami w języku sesji. Kategorii nie ruszamy, bo program po niej rozpoznaje grupę."""
    if isinstance(o, dict):
        return {k: w_jezyku(v, k) for k, v in o.items()}
    if isinstance(o, list):
        return [w_jezyku(v, pole) for v in o]
    return T(o) if isinstance(o, str) and pole in POLA_TEKSTU else o


def bez_tekstow(o):
    """Sam opis techniczny: dwa takie same podzespoły w różnych językach mają być równe."""
    if isinstance(o, dict):
        return {k: bez_tekstow(v) for k, v in o.items() if k not in POLA_TEKSTU}
    return [bez_tekstow(v) for v in o] if isinstance(o, list) else o


class Biblioteka:
    def __init__(self, katalog_uzytkownika=None):
        self.katalog_uzytkownika = katalog_uzytkownika
        self.podzespoly, self.wkrety, self.pominiete = {}, {}, []
        self.wczytaj()

    def wczytaj(self):
        self.podzespoly, self.wkrety, self.pominiete = {}, {}, []
        for katalog, wlasny in self._katalogi():
            self._wczytaj_katalog(os.path.join(katalog, "podzespoly"), self.podzespoly, sprawdz_podzespol, wlasny)
            self._wczytaj_katalog(os.path.join(katalog, "wkrety"), self.wkrety, sprawdz_wkret, wlasny)

    def _katalogi(self):
        yield sciezka("biblioteka"), False
        if self.katalog_uzytkownika:
            yield self.katalog_uzytkownika, True

    def _wczytaj_katalog(self, katalog, cel, sprawdzenie, wlasny):
        if not os.path.isdir(katalog):
            return
        for plik in sorted(p for p in os.listdir(katalog) if p.endswith(".json")):
            try:
                with open(os.path.join(katalog, plik), encoding="utf-8") as f:
                    dane = json.load(f)
                sprawdzenie(dane)
            except (OSError, ValueError, KeyError, TypeError) as blad:
                # Jeden zepsuty plik nie może zablokować całej biblioteki.
                self.pominiete.append((plik, str(blad)))
                continue
            dane["wlasny"] = wlasny
            cel[dane["id"]] = dane if wlasny else w_jezyku(dane)

    def zapisz_podzespol(self, definicja):
        """Zapisuje podzespół w bibliotece użytkownika i od razu go udostępnia."""
        if not self.katalog_uzytkownika:
            raise BladBiblioteki(T("brak katalogu biblioteki użytkownika"))
        dane = {k: v for k, v in definicja.items() if k != "wlasny"}
        sprawdz_podzespol(dane)
        katalog = os.path.join(self.katalog_uzytkownika, "podzespoly")
        os.makedirs(katalog, exist_ok=True)
        with open(os.path.join(katalog, dane["id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(dane, f, ensure_ascii=False, indent=1)
        self.podzespoly[dane["id"]] = {**copy.deepcopy(dane), "wlasny": True}

    def usun_wlasny(self, typ):
        """Odkłada własny podzespół do „usuniete” zamiast go kasować; jeśli zastępował fabryczny, tamten wraca."""
        katalog = os.path.join(self.katalog_uzytkownika, "usuniete")
        os.makedirs(katalog, exist_ok=True)
        os.replace(os.path.join(self.katalog_uzytkownika, "podzespoly", typ + ".json"), os.path.join(katalog, typ + ".json"))
        self.wczytaj()

    def na_liscie(self, p):
        """Zastąpiony podzespół zostaje w bibliotece dla starych projektów, ale nowych nie zaśmieca; własnego nie ukrywamy."""
        return p.get("wlasny") or p.get("nastepca") not in self.podzespoly

    def kategorie(self):
        """Podzespoły według kategorii, od najczęściej używanych."""
        wynik = {}
        for p in filter(self.na_liscie, self.podzespoly.values()):
            wynik.setdefault(p["kategoria"], []).append(p)
        return dict(sorted(wynik.items(), key=lambda k: (KOLEJNOSC.index(k[0]) if k[0] in KOLEJNOSC else len(KOLEJNOSC), k[0])))


def sprawdz_podzespol(d):
    if d.get("schemat") != SCHEMAT_ELEMENTU:
        raise BladBiblioteki(T("nieobsługiwany schemat podzespołu: {0}").format(d.get('schemat')))
    if not str(d["id"]).replace("_", "").isalnum():
        raise BladBiblioteki(T("identyfikator może zawierać tylko litery, cyfry i podkreślenia"))
    for klucz in ("nazwa", "kategoria", "wymiary", "bryly", "mocowanie"):
        if klucz not in d:
            raise BladBiblioteki(T("brak pola „{0}”").format(klucz))
    if not d["bryly"] or d["bryly"][0]["rola"] != "plytka":
        # Pierwsza bryła jest bazą położenia; w elementach przykręcanych do ścianki jest nią korpus.
        if d["kategoria"] not in ("Złącza panelowe", "Elementy sterujące") and not any(z.get("panelowe") for z in d.get("zlacza", [])):
            raise BladBiblioteki(T("pierwsza bryła musi mieć rolę „plytka”"))


def uzupelnij_uszczelki(d):
    """Gniazdom SMA w projektach sprzed 0.6.0 dopisuje opis kołnierza, żeby pierścień TPU działał bez odświeżania podzespołu."""
    znane = (({"sma_gwint", "sma_kolnierz", "sma_kolnierz_bok"}, {"gwint": "sma_gwint", "kolnierz": "sma_kolnierz_bok*1.4142", "kolnierz_od_czola": "-(dlugosc_z_sma - pcb_dl - sma_kolnierz)"}),
             ({"gwint", "kolnierz", "dlugosc_gwintu"}, {"gwint": "gwint", "kolnierz": "kolnierz*1.1547", "kolnierz_od_czola": "-dlugosc_gwintu"}))
    for z in d.get("zlacza", []):
        opis = next((o for nazwy, o in znane if nazwy <= set(d["wymiary"])), None)
        if z["rodzaj"] == "sma" and opis:
            z.setdefault("uszczelka", dict(opis))


def sprawdz_wkret(d):
    for klucz in ("id", "nazwa", "srednica", "dlugosc", "srednica_lba", "wysokosc_lba", "przelot", "otwor", "slupek"):
        if klucz not in d:
            raise BladBiblioteki(T("brak pola „{0}”").format(klucz))


# ------------------------------------------------------------------ wymiary

def wartosci(definicja, zmiany=None, obudowa=None):
    """Słownik gotowych liczb; None oznacza wymiar, którego brakuje. `obudowa` to wymiary, które zna dopiero projekt."""
    surowe = {n: w["wartosc"] for n, w in definicja["wymiary"].items()}
    surowe.update({n: z["wartosc"] for n, z in (zmiany or {}).items() if n in surowe})
    gotowe = {n: v for n, v in surowe.items() if v is None or isinstance(v, (int, float))}
    zalezne = {n: v for n, v in surowe.items() if n not in gotowe}
    gotowe.update({**OBUDOWA_DOMYSLNA, **(obudowa or {})})
    while zalezne:
        nowe = {n: _sprobuj(v, gotowe) for n, v in zalezne.items() if wyrazenia.nazwy(v) <= set(gotowe)}
        if not nowe:
            raise BladBiblioteki(T("wymiary odwołują się do siebie w kółko: ") + ", ".join(sorted(zalezne)))
        gotowe.update(nowe)
        zalezne = {n: v for n, v in zalezne.items() if n not in nowe}
    return gotowe


def _sprobuj(wyrazenie, gotowe):
    try:
        return wyrazenia.oblicz(wyrazenie, gotowe)
    except wyrazenia.BrakWymiaru:
        return None


def zrodlo_wymiaru(definicja, zmiany, nazwa):
    if nazwa in (zmiany or {}):
        return zmiany[nazwa].get("zrodlo", "potwierdzone")
    return definicja["wymiary"][nazwa]["zrodlo"]


def niepewne(definicja, zmiany=None, zlacza=None):
    """Krytyczne wymiary, które pochodzą ze zdjęcia albo z założenia.

    `zlacza` to ustawienia złączy elementu: wtyczki do zaślepionego gniazda nie trzeba mierzyć.
    """
    zbedne = _tylko_w_zaslepionych(definicja, zlacza or {})
    return [n for n, w in definicja["wymiary"].items()
            if w.get("krytyczny") and n not in zbedne and zrodlo_wymiaru(definicja, zmiany, n) not in PEWNE]


def _tylko_w_zaslepionych(definicja, zlacza):
    """Wymiary, których używają wyłącznie złącza bez otworu."""
    otwarte, zamkniete = [], []
    for z in definicja.get("zlacza", []):
        tryb = zlacza.get(z["id"], {}).get("tryb", z.get("domyslnie", "auto"))
        (zamkniete if tryb == "brak" else otwarte).append(z)
    if not zamkniete:
        return set()
    reszta = {k: v for k, v in definicja.items() if k in ("bryly", "otwory", "strefy", "przylacza", "mocowanie")}
    return _uzyte(definicja, zamkniete) - _uzyte(definicja, [reszta, otwarte])


def _uzyte(definicja, opis):
    """Nazwy wymiarów występujące w opisie, także pośrednio przez wymiary wyliczane."""
    slowa, wymiary = set(re.findall(r"\w+", json.dumps(opis))), definicja["wymiary"]
    uzyte, nowe = set(), {n for n in wymiary if n in slowa}
    while nowe:
        uzyte |= nowe
        nowe = {n for u in nowe if isinstance(wymiary[u]["wartosc"], str) for n in wyrazenia.nazwy(wymiary[u]["wartosc"]) if n in wymiary} - uzyte
    return uzyte


def wariant(definicja, e):
    """Wybrany rozmiar albo rodzaj podzespołu; {} gdy nie ma wyboru.

    Projekt sprzed wprowadzenia wyboru zna tylko wymiary, więc rozpoznajemy wariant po nich.
    """
    warianty = definicja.get("warianty", [])
    if not warianty:
        return {}
    w = wartosci(definicja, e.get("wymiary"))
    po_nazwie = {q["nazwa"]: q for q in warianty}
    pasujacy = next((q for q in warianty if all(w[k] == liczba_wariantu(v) for k, v in q["wymiary"].items())), None)
    return po_nazwie.get(e.get("wariant")) or pasujacy or po_nazwie.get(definicja.get("wariant"), warianty[0])


def liczba_wariantu(v):
    """Wariant podaje samą liczbę albo liczbę z własnym źródłem, gdy jest mniej pewna niż w bazie."""
    return v["wartosc"] if isinstance(v, dict) else v


def brakujace(definicja, zmiany=None):
    return [n for n, v in wartosci(definicja, zmiany).items() if v is None]


# ------------------------------------------------------------------ geometria lokalna

class Postac:
    """Podzespół z policzonymi wymiarami, w swoim układzie lokalnym."""

    def __init__(self, definicja, zmiany=None, obudowa=None):
        self.definicja = definicja
        self.w = wartosci(definicja, zmiany, obudowa)

    def liczba(self, wyrazenie):
        return wyrazenia.oblicz(wyrazenie, self.w)

    def punkt(self, trojka):
        return tuple(self.liczba(x) for x in trojka)

    def bryly(self, uklad=None, wlasciciel=""):
        return [Bryla(b["nazwa"], b["rola"], self.punkt(b["od"]), self.punkt(b["do"]), uklad or Uklad(),
                      b.get("ksztalt", "pudlo"), b.get("os", 2), b.get("barwa", "#808080"), wlasciciel, b.get("r", 0.0))
                for b in self.definicja["bryly"]]

    def strefy(self, uklad=None, wlasciciel=""):
        return [Bryla(s["nazwa"], s["rodzaj"], self.punkt(s["od"]), self.punkt(s["do"]), uklad or Uklad(),
                      wlasciciel=wlasciciel)
                for s in self.definicja.get("strefy", [])]

    def otwory(self):
        return [(self.liczba(o["x"]), self.liczba(o["y"]), self.liczba(o["srednica"]))
                for o in self.definicja.get("otwory", [])]

    def baza(self):
        """Granice bryły bazowej: to jej środek i spód wyznaczają położenie elementu."""
        b = self.definicja["bryly"][0]
        return self.punkt(b["od"]), self.punkt(b["do"])

    def mocowanie(self, zmiany=None):
        return {**self.definicja["mocowanie"], **(zmiany or {})}
