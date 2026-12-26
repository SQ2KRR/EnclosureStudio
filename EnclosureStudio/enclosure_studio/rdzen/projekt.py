"""Model projektu: zwykły słownik zapisywany w FCStd i w przenośnym JSON.

Pracujemy na słowniku, a nie na zamkniętych klasach, żeby pola dopisane
przez nowszą wersję dodatku przetrwały odczyt i zapis w starszej.
"""

import copy
import json

from .. import WERSJA
from . import biblioteka as bib
from . import styk

FORMAT = "EnclosureStudio"
# 3: słupy, dławiki, ramka szybki i przyciski; 4: światła diod i koszyki; 5: wnęki uszczelek złączy. Starsza wersja by ich nie narysowała.
SCHEMAT = 5

PARAMETRY = {
    "sciana": 2.4, "dno": 2.4, "pokrywa": 3.0, "promien": 4.0,
    "krawedz_dna": "faza", "krawedz_dna_wym": 1.0, "krawedz_pokrywy": "faza", "krawedz_pokrywy_wym": 1.0, "krawedz_styku": 0.3,
    "luz_plytki": 0.3, "odstep_elementow": 1.0, "luz_pokrywy": 0.5,
    "zakladka": 2.4, "luz_zakladki": 0.2,
    "rodzaj_pokrywy": "wkrety", "wkret_pokrywy": "sruba_m3x10", "polozenie_srub": "wewnatrz", "rozstaw_srub": 110.0,
    "uszczelnienie": False, "styk_pokrywy": "listwa",
    "uszczelka_przekroj": "prostokatny", "uszczelka_szer": 2.4, "uszczelka_wys": 2.5, "uszczelka_scisk": 20.0,
    "uszczelka_wypelnienie_rowka": 90.0, "uszczelka_material": "tpu95a", "uszczelka_gestosc": 40.0, "rowek_brzeg": 1.4,
    "uszczelka_dodatek": 0.0, "uszczelki_zlaczy": False,
    "szybka_usz_szer": 2.2, "szybka_usz_wys": 1.6, "szybka_usz_scisk": 20.0, "szybka_usz_dodatek": 0.0,
    "szybka": False, "szybka_gr": 2.0, "szybka_zakladka": 3.0, "szybka_uszczelka": 1.0, "okno_margines": 0.8, "mocowanie_szybki": "klejona", "wkret_ramki": "wkret_2x10",
    "wentylacja": "brak", "szczelina_szer": 1.8, "szczelina_dl": 14.0, "szczelina_odstep": 2.4,
    "zebra": False, "zebro_wys": 1.4, "zebro_szer": 2.4, "zebro_rozstaw": 12.0,
    "zebra_pelne": False, "naroza": "okragle", "cokol": False, "cokol_wys": 5.0,
    "ramka_okna": False, "ramka_okna_wys": 1.6, "ramka_okna_szer": 3.0,
    "luz_gwintu": 0.15, "podkladki_dlawikow": True, "podkladka_gr": 1.5, "luz_prowadnicy": 0.25, "luz_swiatlowodu": 0.1, "barwa_pokrywy": "nieznana",
    "oslony_zlaczy": False, "oslona_wys": 5.0, "narozniki_tpu": False, "naroznik_gr": 2.0,
    "uszy": "brak", "ucho_otwor": 4.5,
    "stopki_slupkow": False, "stopka_wym": 1.5, "pachwiny_dna": False, "pachwina_wym": 1.6, "kolnierze_zlaczy": False, "kolnierz_wys": 1.0,
    "napis": "", "napis_wys": 6.0, "napis_gleb": 0.6, "napis_x": 0.0, "napis_y": 0.0, "napis_auto": False, "napis_czcionka": "plex",
    "min_dx": 0.0, "min_dy": 0.0, "min_dz": 0.0, "max_dx": 0.0, "max_dy": 0.0, "max_dz": 0.0,
    "kompensacja_otworow": 0.0, "material": "PETG", "dysza": 0.4, "orientacja_pokrywy": "auto",
    "limit_trojkatow": 800.0, "dokladnosc_faktur": "normalna",
}

OPISY = {
    "sciana": ("Ścianka", "mm", 1.2, 6.0), "dno": ("Dno", "mm", 1.2, 6.0), "pokrywa": ("Pokrywa", "mm", 1.6, 8.0),
    "promien": ("Promień naroży", "mm", 0.0, 20.0), "krawedz_dna_wym": ("Krawędź podstawy", "mm", 0.2, 8.0),
    "krawedz_pokrywy_wym": ("Krawędź pokrywy", "mm", 0.2, 6.0), "krawedz_styku": ("Faza na styku części", "mm", 0.0, 1.0),
    "luz_plytki": ("Luz płytki na stronę", "mm", 0.0, 2.0),
    "odstep_elementow": ("Odstęp między elementami", "mm", 0.0, 20.0),
    "luz_pokrywy": ("Luz pod pokrywą", "mm", 0.0, 10.0),
    "zakladka": ("Wysokość zakładki pokrywy", "mm", 0.8, 6.0), "luz_zakladki": ("Luz zakładki", "mm", 0.05, 0.6),
    "rozstaw_srub": ("Największy rozstaw śrub", "mm", 25.0, 200.0),
    "uszczelka_szer": ("Szerokość uszczelki", "mm", 1.0, 8.0), "uszczelka_wys": ("Wysokość uszczelki", "mm", 0.8, 8.0),
    "uszczelka_scisk": ("Nominalny ścisk", "%", 5.0, 40.0),
    "uszczelka_wypelnienie_rowka": ("Największe wypełnienie rowka", "%", 70.0, 98.0),
    "uszczelka_gestosc": ("Udział materiału w przekroju", "%", 15.0, 100.0),
    "rowek_brzeg": ("Ścianka przy rowku", "mm", 0.8, 4.0),
    "uszczelka_dodatek": ("Pogrub uszczelkę, rowek bez zmian", "mm", 0.0, 1.5),
    "szybka_usz_szer": ("Szerokość uszczelki szybki", "mm", 1.6, 4.0), "szybka_usz_wys": ("Wysokość uszczelki szybki", "mm", 1.2, 4.0),
    "szybka_usz_scisk": ("Ścisk uszczelki szybki", "%", 10.0, 40.0), "szybka_usz_dodatek": ("Pogrub uszczelkę, rowek bez zmian", "mm", 0.0, 1.5),
    "szybka_gr": ("Grubość szybki", "mm", 0.1, 5.0), "szybka_zakladka": ("Zakładka szybki", "mm", 1.5, 8.0),
    "szybka_uszczelka": ("Uszczelka szybki", "mm", 0.4, 2.0), "okno_margines": ("Margines okna", "mm", 0.0, 4.0),
    "szczelina_szer": ("Szerokość szczelin", "mm", 0.8, 5.0), "szczelina_dl": ("Długość szczelin", "mm", 4.0, 60.0),
    "szczelina_odstep": ("Odstęp szczelin", "mm", 1.2, 10.0),
    "zebro_wys": ("Wysokość żeber", "mm", 0.6, 4.0), "zebro_szer": ("Szerokość żeber", "mm", 1.0, 6.0),
    "zebro_rozstaw": ("Rozstaw żeber", "mm", 5.0, 40.0),
    "cokol_wys": ("Wysokość cokołu", "mm", 2.0, 20.0),
    "ramka_okna_wys": ("Wysokość ramki ekranu", "mm", 0.6, 4.0), "ramka_okna_szer": ("Szerokość ramki ekranu", "mm", 1.5, 8.0),
    "luz_gwintu": ("Luz gwintu dławika na stronę", "mm", 0.0, 0.5), "podkladka_gr": ("Grubość podkładki dławika", "mm", 0.8, 4.0), "luz_prowadnicy": ("Luz drukowanych przycisków na stronę", "mm", 0.1, 0.6),
    "luz_swiatlowodu": ("Luz światłowodów na stronę", "mm", 0.0, 0.4),
    "oslona_wys": ("Wysunięcie osłon złączy", "mm", 2.0, 15.0), "naroznik_gr": ("Grubość narożników TPU", "mm", 1.2, 4.0),
    "ucho_otwor": ("Otwór w uchu", "mm", 2.0, 8.0),
    "stopka_wym": ("Stopka słupka", "mm", 0.5, 4.0), "pachwina_wym": ("Pachwina przy dnie", "mm", 0.6, 4.0),
    "kolnierz_wys": ("Wysokość kołnierza", "mm", 0.6, 3.0), "dysza": ("Dysza drukarki", "mm", 0.2, 1.0),
    "limit_trojkatow": ("Limit trójkątów na część", "tys.", 50.0, 3000.0),
    "napis_wys": ("Wysokość liter", "mm", 3.0, 30.0), "napis_gleb": ("Głębokość liter", "mm", 0.2, 2.0),
    "napis_x": ("Napis: przesunięcie X", "mm", -200.0, 200.0), "napis_y": ("Napis: przesunięcie Y", "mm", -200.0, 200.0),
    "min_dx": ("Najmniejszy wymiar X (0 = dowolny)", "mm", 0.0, 400.0), "min_dy": ("Najmniejszy wymiar Y (0 = dowolny)", "mm", 0.0, 400.0),
    "min_dz": ("Najmniejszy wymiar Z (0 = dowolny)", "mm", 0.0, 400.0), "max_dx": ("Największy wymiar X (0 = dowolny)", "mm", 0.0, 400.0),
    "max_dy": ("Największy wymiar Y (0 = dowolny)", "mm", 0.0, 400.0), "max_dz": ("Największy wymiar Z (0 = dowolny)", "mm", 0.0, 400.0),
    "kompensacja_otworow": ("Poprawka średnicy otworów", "mm", -0.3, 0.8),
}

# Profil to tylko zestaw wartości początkowych: po wyborze każdy parametr
# pozostaje niezależny, dlatego profile dają się łączyć.
PROFILE = {
    "standardowa": ("Standardowa", {"sciana": 2.4, "dno": 2.4, "pokrywa": 3.0, "promien": 4.0}, "objetosc"),
    "uszczelniana": ("Uszczelniana", {"sciana": 2.4, "dno": 2.4, "pokrywa": 4.0, "promien": 4.0}, "objetosc"),
    "wzmocniona": ("Wzmocniona", {"sciana": 3.2, "dno": 3.2, "pokrywa": 4.0, "promien": 6.0}, "objetosc"),
    "plaska": ("Płaska", {"sciana": 2.0, "dno": 2.0, "pokrywa": 2.6, "promien": 4.0}, "wysokosc"),
    "kompaktowa": ("Kompaktowa", {"sciana": 2.0, "dno": 2.0, "pokrywa": 2.6, "promien": 3.0,
                                  "odstep_elementow": 0.6, "luz_pokrywy": 0.3}, "objetosc"),
    "terenowa": ("Terenowa", {"sciana": 3.0, "dno": 3.0, "pokrywa": 5.0, "promien": 6.0}, "objetosc"),
}
# Luzy między częściami w zależności od tego, jak dokładnie drukuje konkretna maszyna.
TOLERANCJE = {
    "ciasne": ("Ciasne", {"luz_zakladki": 0.12, "luz_plytki": 0.2}),
    "standardowe": ("Standard", {"luz_zakladki": 0.2, "luz_plytki": 0.3}),
    "luzne": ("Luźne", {"luz_zakladki": 0.3, "luz_plytki": 0.5}),
}
CECHY = {
    "uszczelnienie": {"uszczelnienie": True, "polozenie_srub": "na_zewnatrz", "rozstaw_srub": 55.0, "pokrywa": 4.0,
                      "wentylacja": "brak", "rodzaj_pokrywy": "wkrety", "szybka": True, "uszczelki_zlaczy": True},
    "wzmocnienie": {"zebra": True, "oslony_zlaczy": True, "narozniki_tpu": True, "sciana": 3.2, "dno": 3.2, "promien": 6.0,
                    "stopki_slupkow": True, "pachwiny_dna": True, "kolnierze_zlaczy": True},
    # Styl terenowy zawsze jest uszczelniany: jego słupy śrub stoją na zewnątrz obwodu uszczelki.
    "teren": {"naroza": "pancerne", "cokol": True, "zebra": True, "zebra_pelne": True, "zebro_wys": 2.4, "zebro_szer": 3.0, "zebro_rozstaw": 22.0,
              "ramka_okna": True, "mocowanie_szybki": "ramka", "styk_pokrywy": "wpust", "uszczelka_przekroj": "daszkowy", "uszczelka_szer": 2.2, "uszczelka_wys": 2.6, "uszczelka_scisk": 15.0,
              "krawedz_dna": "faza", "krawedz_dna_wym": 1.2, "krawedz_pokrywy": "faza", "krawedz_pokrywy_wym": 1.4,
              "stopki_slupkow": True, "pachwiny_dna": True, "napis_czcionka": "szablonowa"},
}


# Nowe projekty dostają grubszą uszczelkę szybki; 1,6 mm zostaje domyślne, żeby otwarty stary projekt się nie zmienił.
STARTOWE = {"napis_auto": True, "szybka_usz_szer": 2.4, "szybka_usz_wys": 2.4, "szybka_usz_scisk": 25.0}


class BladProjektu(ValueError):
    pass


def nowy(nazwa="Nowa obudowa"):
    return {"format": FORMAT, "schemat": SCHEMAT, "nazwa": nazwa, "profil": "standardowa",
            "parametry": {**PARAMETRY, **STARTOWE}, "elementy": [], "przewody": [], "definicje": {}, "wkrety": {},
            "faktury": {}, "nastepny_numer": 1}


def zastosuj_profil(projekt, profil, uszczelnienie=False, wzmocnienie=False):
    if profil not in PROFILE:
        raise BladProjektu(f"nieznany profil: {profil}")
    p = projekt["parametry"]
    cechy = ("uszczelnienie", "zebra", "oslony_zlaczy", "narozniki_tpu", "szybka", "polozenie_srub", "rozstaw_srub",
             "odstep_elementow", "luz_pokrywy", "rodzaj_pokrywy", "uszczelki_zlaczy", "stopki_slupkow", "pachwiny_dna", "kolnierze_zlaczy", *CECHY["teren"])
    p.update({k: PARAMETRY[k] for k in cechy})
    p.update(PROFILE[profil][1])
    if wzmocnienie or profil == "wzmocniona":
        p.update(CECHY["wzmocnienie"])
    if uszczelnienie or profil in ("uszczelniana", "terenowa"):
        p.update(CECHY["uszczelnienie"])
        # Śruby na zewnątrz zajmują naroża, więc nie ma miejsca na nakładki TPU.
        p["narozniki_tpu"] = False
    if profil == "terenowa":
        p.update({**CECHY["teren"], **PROFILE[profil][1], "rozstaw_srub": 50.0})
    projekt["profil"] = profil


# ------------------------------------------------------------------ elementy

def przykrec_szybke(projekt, tak=True):
    """Włącza ramkę dociskową razem z tym, czego wymaga: płaskim spodem pokrywy albo jej grubością."""
    p = projekt["parametry"]
    p.update(szybka=True, mocowanie_szybki="ramka" if tak else "klejona")
    if not tak:
        return
    if p["uszczelnienie"]:
        p["styk_pokrywy"] = "wpust"
    else:
        p["pokrywa"] = max(p["pokrywa"], 5.4)


def _opis(definicja):
    """Kopia podzespołu z biblioteki, taka jaką trzyma projekt."""
    return copy.deepcopy({k: v for k, v in definicja.items() if k != "wlasny"})


def dodaj_element(projekt, definicja, x=0.0, y=0.0, kat=0):
    typ = definicja["id"]
    projekt["definicje"][typ] = _opis(definicja)
    numer = projekt["nastepny_numer"]
    projekt["nastepny_numer"] = numer + 1
    mocowanie = definicja["mocowanie"]
    element = {"id": f"e{numer}", "typ": typ, "nazwa": definicja["skrot"], "x": x, "y": y,
               "z": mocowanie["odstep"], "kat": kat, "postawa": "lezy", "montaz": mocowanie.get("montaz", "dno"),
               "mocowanie": {}, "zlacza": {}, "wymiary": {}, "blokady": {}}
    projekt["elementy"].append(element)
    return element


def element(projekt, ident):
    for e in projekt["elementy"]:
        if e["id"] == ident:
            return e
    raise BladProjektu(f"brak elementu {ident}")


def usun_elementy(projekt, identy):
    identy = set(identy)
    projekt["elementy"] = [e for e in projekt["elementy"] if e["id"] not in identy]
    projekt["przewody"] = [p for p in projekt["przewody"]
                           if p["od"][0] not in identy and p["do"][0] not in identy]


def wymien_typ(projekt, ident, definicja):
    """Zmienia podzespół na inny, zachowując położenie, blokady i identyfikator."""
    e = element(projekt, ident)
    projekt["definicje"][definicja["id"]] = _opis(definicja)
    wybrany = e.pop("wariant", None)
    if e["nazwa"] in (projekt["definicje"][e["typ"]]["skrot"], wybrany):
        e["nazwa"] = definicja["skrot"]
    e.update(typ=definicja["id"], wymiary={})
    # Podwójny koszyk zamiast pojedynczego ma dalej trzymać ten sam rodzaj ogniwa.
    if any(w["nazwa"] == wybrany for w in definicja.get("warianty", [])):
        ustaw_wariant(projekt, ident, wybrany)


def jest_nowszy_opis(projekt, definicja):
    return _opis(definicja) != projekt["definicje"].get(definicja["id"])


def odswiez_opis(projekt, definicja):
    """Bierze z biblioteki nowszy opis podzespołu; wymiary i ustawienia wpisane w projekcie zostają."""
    projekt["definicje"][definicja["id"]] = _opis(definicja)


def ustaw_wariant(projekt, ident, nazwa):
    """Zmienia rozmiar albo rodzaj podzespołu, np. dławika; źródła wymiarów zostają z biblioteki."""
    e = element(projekt, ident)
    d = projekt["definicje"][e["typ"]]
    wariant = next((w for w in d.get("warianty", []) if w["nazwa"] == nazwa), None)
    if wariant is None:
        raise BladProjektu(f"podzespół nie ma wariantu „{nazwa}”")
    # „PG11” to dobra nazwa elementu, ale rodzaj ogniwa opisuje zawartość koszyka, a nie sam koszyk.
    if "warianty_nazwa" not in d and e["nazwa"] in (d["skrot"], e.get("wariant")):
        e["nazwa"] = nazwa
    e["wariant"] = nazwa
    for k, v in wariant["wymiary"].items():
        e["wymiary"][k] = dict(v) if isinstance(v, dict) else {"wartosc": v, "zrodlo": d["wymiary"][k]["zrodlo"]}


def ustaw_wymiar(projekt, ident, nazwa, wartosc, zrodlo="potwierdzone"):
    e = element(projekt, ident)
    if nazwa not in projekt["definicje"][e["typ"]]["wymiary"]:
        raise BladProjektu(f"element nie ma wymiaru „{nazwa}”")
    e["wymiary"][nazwa] = {"wartosc": wartosc, "zrodlo": zrodlo}


def postac(projekt, e):
    return bib.Postac(projekt["definicje"][e["typ"]], e.get("wymiary"), {"lico_dlawika": styk.lico_dlawika(projekt["parametry"])})


# ------------------------------------------------------------------ zapis i odczyt

def do_json(projekt, wciecie=1):
    return json.dumps(projekt, ensure_ascii=False, indent=wciecie, sort_keys=False)


def z_json(tekst):
    try:
        dane = json.loads(tekst)
    except ValueError:
        raise BladProjektu("to nie jest poprawny plik JSON") from None
    if not isinstance(dane, dict) or dane.get("format") != FORMAT:
        raise BladProjektu("to nie jest projekt Enclosure Studio")
    return przenies(dane)


def przenies(dane):
    """Dostosowuje dane do bieżącego schematu, nie gubiąc pól nieznanych."""
    if dane.get("schemat", 0) > SCHEMAT:
        potrzebna = f"wersję {dane['wersja_dodatku']}" if "wersja_dodatku" in dane else "nowszą"
        raise BladProjektu(f"zapisała go nowsza wersja dodatku niż ta, która teraz działa ({WERSJA}). Zainstaluj {potrzebna} i uruchom FreeCAD ponownie")
    wynik = {**nowy(), **_przenies_schemat(copy.deepcopy(dane))}
    wynik["parametry"] = {**PARAMETRY, **wynik["parametry"]}
    for e in wynik["elementy"]:
        for klucz in ("mocowanie", "zlacza", "wymiary", "blokady"):
            e.setdefault(klucz, {})
        if e["typ"] not in wynik["definicje"]:
            raise BladProjektu(f"projekt nie zawiera definicji podzespołu „{e['typ']}”")
    for definicja in wynik["definicje"].values():
        bib.sprawdz_podzespol(definicja)
        bib.uzupelnij_uszczelki(definicja)
    wynik["schemat"] = SCHEMAT
    return wynik


def _przenies_schemat(dane):
    """Schemat 1 miał jedną fazę dla podstawy i pokrywy; nowy projekt ma wyglądać dokładnie tak jak stary."""
    if dane.get("schemat", 0) >= 2:
        return dane
    p = dane.setdefault("parametry", {})
    faza = float(p.pop("faza", 1.0))
    for koniec in ("dna", "pokrywy"):
        p.setdefault(f"krawedz_{koniec}", "faza" if faza > 0.05 else "brak")
        p.setdefault(f"krawedz_{koniec}_wym", max(faza, 0.2))
    p.setdefault("krawedz_styku", 0.0)
    return dane


def ogranicz_parametr(nazwa, wartosc):
    """Przycina liczbę do zakresu bezpiecznego; zwraca (wartość, czy przycięto)."""
    if nazwa not in OPISY:
        return wartosc, False
    _, _, od, do = OPISY[nazwa]
    przycieta = min(max(float(wartosc), od), do)
    return przycieta, abs(przycieta - wartosc) > 1e-9


# ------------------------------------------------------------------ historia

class Historia:
    """Cofanie i ponawianie na kopiach całego projektu.

    Projekt ma kilkanaście kilobajtów, więc pełne kopie są prostsze
    i pewniejsze niż odwracanie pojedynczych operacji.
    """

    def __init__(self, projekt, pojemnosc=200):
        self.pojemnosc = pojemnosc
        self._stany, self._pozycja = [copy.deepcopy(projekt)], 0

    def zapisz(self, projekt):
        if projekt == self._stany[self._pozycja]:
            return False
        self._stany = self._stany[:self._pozycja + 1][-self.pojemnosc:]
        self._stany.append(copy.deepcopy(projekt))
        self._pozycja = len(self._stany) - 1
        return True

    @property
    def mozna_cofnac(self):
        return self._pozycja > 0

    @property
    def mozna_ponowic(self):
        return self._pozycja < len(self._stany) - 1

    def cofnij(self):
        self._pozycja = max(0, self._pozycja - 1)
        return copy.deepcopy(self._stany[self._pozycja])

    def ponow(self):
        self._pozycja = min(len(self._stany) - 1, self._pozycja + 1)
        return copy.deepcopy(self._stany[self._pozycja])
