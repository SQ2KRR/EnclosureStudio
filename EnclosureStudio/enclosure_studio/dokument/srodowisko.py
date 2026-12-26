"""Miejsca zapisu i ustawienia użytkownika.

Ścieżki pochodzą zawsze z FreeCAD, bo w wersji Flatpak i AppImage
katalog danych jest gdzie indziej.
"""

import json
import os

import FreeCAD as App

from .. import sciezka
from ..rdzen.biblioteka import Biblioteka

USTAWIENIA = "User parameter:BaseApp/Preferences/Mod/EnclosureStudio"
ILE_OSTATNICH = 8
_biblioteka = None


def katalog_danych():
    return os.path.join(App.getUserAppDataDir(), "EnclosureStudio")


def biblioteka(odswiez=False):
    global _biblioteka
    if _biblioteka is None or odswiez:
        _biblioteka = Biblioteka(os.path.join(katalog_danych(), "biblioteka"))
    return _biblioteka


def sciezka_zdjecia(plik):
    """Zdjęcie podzespołu: najpierw z biblioteki użytkownika, żeby własna płytka też miała miniaturę i nakładkę."""
    plik = os.path.basename(plik)
    wlasne = os.path.join(katalog_danych(), "biblioteka", "zdjecia", plik)
    return wlasne if os.path.isfile(wlasne) else sciezka("zasoby", "zdjecia", plik)


def ustawienia():
    return App.ParamGet(USTAWIENIA)


# ------------------------------------------------------------------ zapamiętane wybory

def _z_ustawien(nazwa):
    """Słownik zapisany jako tekst JSON; uszkodzony wpis traktujemy jak brak."""
    try:
        dane = json.loads(ustawienia().GetString(nazwa, ""))
    except ValueError:
        return {}
    return dane if isinstance(dane, dict) else {}


def ostatnia_faktura():
    """Ustawienia ostatnio użytej faktury, wzór wyjściowy dla następnej powierzchni."""
    return _z_ustawien("OstatniaFaktura")


def zapamietaj_fakture(faktura):
    ustawienia().SetString("OstatniaFaktura", json.dumps(faktura))


def domyslne_parametry():
    """Parametry obudowy, od których użytkownik chce zaczynać nowe projekty."""
    return _z_ustawien("DomyslneParametry")


def zapisz_domyslne_parametry(parametry):
    """Napis i narzucone gabaryty należą do konkretnej obudowy, więc do wartości domyślnych nie wchodzą."""
    pomin = ("napis", "min_", "max_")
    ustawienia().SetString("DomyslneParametry", json.dumps({k: v for k, v in parametry.items() if not k.startswith(pomin)}))


def stan_okna():
    return _z_ustawien("StanOkna")


def zapisz_stan_okna(stan):
    ustawienia().SetString("StanOkna", json.dumps(stan))


def ostatnie_projekty():
    """Pliki ostatnio otwarte lub zapisane, od najnowszego. Usuniętych nie pokazujemy."""
    return [p for p in _z_ustawien("OstatnieProjekty").get("pliki", []) if os.path.isfile(p)]


def zapamietaj_projekt(plik):
    plik = os.path.abspath(plik)
    pliki = [plik] + [p for p in _z_ustawien("OstatnieProjekty").get("pliki", []) if p != plik]
    ustawienia().SetString("OstatnieProjekty", json.dumps({"pliki": pliki[:ILE_OSTATNICH]}))


def katalog_projektow():
    """Tu otwiera się okno wyboru projektu; bez żadnego projektu tam, gdzie ostatnio trafił eksport, bo on też zapisuje JSON."""
    pliki = _z_ustawien("OstatnieProjekty").get("pliki", [])
    return _istniejacy(os.path.dirname(pliki[0])) if pliki else katalog_eksportu()


def katalog_eksportu():
    return _istniejacy(ustawienia().GetString("KatalogEksportu", ""))


def zapamietaj_katalog_eksportu(katalog):
    ustawienia().SetString("KatalogEksportu", katalog)


def _istniejacy(katalog):
    """Katalog albo najbliższy, który po nim został: rozpakowane archiwa z „Pobranych” szybko znikają."""
    while katalog and not os.path.isdir(katalog):
        wyzej = os.path.dirname(katalog)
        katalog = wyzej if wyzej != katalog else ""
    return katalog or os.path.expanduser("~")


# ------------------------------------------------------------------ profile drukarki

POLA_PROFILU = ("kompensacja_otworow", "luz_plytki", "luz_zakladki", "material", "dysza",
                "uszczelka_scisk", "uszczelka_szer", "uszczelka_wys", "uszczelka_material", "uszczelka_gestosc")


def _plik_profili():
    return os.path.join(katalog_danych(), "profile_druku.json")


def profile_druku():
    try:
        with open(_plik_profili(), encoding="utf-8") as f:
            dane = json.load(f)
        return dane if isinstance(dane, dict) else {}
    except (OSError, ValueError):
        return {}


def zapisz_profil_druku(nazwa, projekt):
    """Zapamiętuje luzy i otwory dobrane na próbnikach dla konkretnej drukarki i materiału."""
    dane = profile_druku()
    otwory = {i: w["otwor"] for i, w in projekt["wkrety"].items()}
    dane[nazwa] = {"parametry": {k: projekt["parametry"][k] for k in POLA_PROFILU}, "otwory": otwory}
    os.makedirs(katalog_danych(), exist_ok=True)
    with open(_plik_profili(), "w", encoding="utf-8") as f:
        json.dump(dane, f, ensure_ascii=False, indent=1)


def zastosuj_profil_druku(nazwa, projekt):
    profil = profile_druku()[nazwa]
    projekt["parametry"].update({k: v for k, v in profil["parametry"].items() if k in projekt["parametry"]})
    for ident, otwor in profil["otwory"].items():
        if ident in projekt["wkrety"]:
            projekt["wkrety"][ident]["otwor"] = otwor
