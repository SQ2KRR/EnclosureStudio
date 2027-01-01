"""Gotowe obudowy z akumulatorem od elektronarzędzi na plecach, razem z wyposażeniem.

Gotowa obudowa to zwykły projekt: po otwarciu można w niej przesunąć każdy
element, zmienić profil, a nawet akumulator. Położenia liczą się od środka
wnętrza, a akumulator wsuwa się od tyłu.
"""

import copy
from dataclasses import dataclass, field

from . import akumulator, konstrukcja, projekt as pr, uklad_radia
from .umieszczenie import dosun_do_sciany
from .uklad_rury import ustaw_w_scianie
from enclosure_studio.jezyk import T

SOLIDNA = {"sciana": 3.0, "dno": 3.0, "pokrywa": 4.0, "promien": 6.0, "krawedz_dna_wym": 1.0, "krawedz_pokrywy_wym": 1.4, "rozstaw_srub": 90.0}


@dataclass(frozen=True)
class Gotowa:
    nazwa: str
    opis: str
    akumulator: str
    profil: str
    parametry: dict
    pokrywa: tuple                                  # (typ, x, y, obrót)
    dno: tuple                                      # (typ, x, y, obrót)
    sciany: tuple = ()                              # (typ, ścianka, przesunięcie wzdłuż niej, wysokość osi)
    galki: dict = field(default_factory=dict)       # {typ: wzór z generatora gałek}
    zlacza: dict = field(default_factory=dict)      # {typ: {złącze: tryb}}
    warianty: dict = field(default_factory=dict)


GOTOWE = {
    "sterownik": Gotowa(
        T("Sterownik z DeWaltem"), T("Ekran 2,42 cala, pokrętło z gumą, włącznik i dwie kontrolki. W środku Arduino Nano, dwa przekaźniki i przetwornica."),
        "dcb182", "standardowa", {**SOLIDNA, "aku_styl": "rowki", "napis": "STEROWNIK"},
        (("oled_m242_ssd1309", 0, 28, 0), ("enkoder_ec11", 0, -24, 0), ("kontrolka_led_m8", -27, -24, 0), ("kontrolka_led_m8", 27, -24, 0), ("przelacznik_dzwigniowy_m6", -27, -44, 0), ("przycisk_metal_m10", 27, -44, 0)),
        (("przekaznik_2", 0, 36, 0), ("arduino_nano_usb_c", 0, 3, 0), ("lm2596_modul", 0, -24, 0)),
        galki={"enkoder_ec11": "mala_opona"}, zlacza={"arduino_nano_usb_c": {"usb_c": "brak"}}),
    "zasilacz": Gotowa(
        T("Zasilacz przenośny X20V"), T("Woltomierz, włącznik, bezpiecznik i trzy gniazda wyjściowe na pokrywie. W środku przetwornica 5 A."),
        "pap20b3", "standardowa", {**SOLIDNA, "barwy": "czarny", "napis": "12 V"},
        (("woltomierz_led_48x29", 0, 38, 0), ("przelacznik_kolyskowy_okragly_20", -25, 6, 0), ("bezpiecznik_5x20", 25, 6, 0), ("kontrolka_led_m8", 0, 6, 0), ("powerpole_panel", 0, -46, 0), ("xt60e_panel", -22, -22, 0), ("gniazdo_dc_m11", 25, -22, 0)),
        (("xl4015_modul", 0, 20, 0),)),
    "terenowa": Gotowa(
        T("Terenowa X20V"), T("Szczelna, ze słupami śrub i żebrami. Ekran 2,42 cala za szybką, trzy metalowe przyciski, gniazdo antenowe SMA i dławik na przewód."),
        "pap204a1", "terenowa", {"barwy": "oliwkowy", "aku_styl": "rowki", "napis": "TEREN", "rozstaw_srub": 40.0},
        (("oled_m242_ssd1309", 0, 25, 0), ("przycisk_metal_m16", -26, -26, 0), ("przycisk_metal_m16", 0, -26, 0), ("przycisk_metal_m16", 26, -26, 0)),
        (("esp32_devkit_v1_30", 0, 24, 0), ("lm2596_modul", 0, -14, 0)),
        (("dlawik_pg", "x-", -3, 16.0), ("sma_panelowe", "x+", -3, 16.0)),
        zlacza={"esp32_devkit_v1_30": {"usb": "brak"}}, warianty={"dlawik_pg": "PG9"}),
}


def nowa(klucz, biblioteka, projekt=None):
    """Gotowa obudowa w nowym projekcie; `projekt` może wnieść domyślne luzy użytkownika."""
    g, projekt = GOTOWE[klucz], projekt or pr.nowy()
    projekt.update(nazwa=g.nazwa, wkrety=copy.deepcopy(biblioteka.wkrety))
    pr.zastosuj_profil(projekt, g.profil)
    projekt["parametry"].update(g.parametry)
    akumulator.zaloz(projekt, biblioteka, g.akumulator)
    _wysrodkuj(projekt)
    for typ, x, y, kat in (*g.pokrywa, *g.dno):
        pr.dodaj_element(projekt, biblioteka.podzespoly[typ], x, y, kat)
    for miejsce in g.sciany:
        _w_sciance(projekt, biblioteka, g, *miejsce)
    for e in projekt["elementy"]:
        e["zlacza"].update({z: {"tryb": tryb} for z, tryb in g.zlacza.get(e["typ"], {}).items()})
        if e["typ"] in g.galki:
            uklad_radia.zaproponuj_galke(projekt, e, g.galki[e["typ"]])
    return projekt


def na_stol(klucz, biblioteka):
    """Wymiary gotowej obudowy w milimetrach: szerokość, głębokość i wysokość razem z komorą."""
    return konstrukcja.zbuduj(nowa(klucz, biblioteka)).gabaryty


def _wysrodkuj(projekt):
    """Środek wnętrza wypada w zerze planszy, więc położenia z tabeli czyta się wprost."""
    e = akumulator.element(projekt)
    w = pr.postac(projekt, e).w
    dosun_do_sciany(projekt, e["id"], akumulator.RODZAJ, w["dl_wnetrza"] / 2)


def _w_sciance(projekt, biblioteka, g, typ, sciana, wzdluz, os_z):
    """Złącze w ściance; `os_z` to wysokość jego osi nad dnem."""
    definicja = biblioteka.podzespoly[typ]
    e = pr.dodaj_element(projekt, definicja)
    if typ in g.warianty:
        pr.ustaw_wariant(projekt, e["id"], T(g.warianty[typ]))
    ustaw_w_scianie(e, definicja, sciana)
    e["yx"[sciana[0] == "y"]] = float(wzdluz)
    polowa = [b - a for a, b in zip(*pr.postac(projekt, e).baza())][2] / 2
    e["z"] = os_z - polowa
    w = pr.postac(projekt, akumulator.element(projekt)).w
    zlicowana = {"y-": -w["dl_wnetrza"] / 2, "y+": w["dl_wnetrza"] / 2, "x-": -w["pol_wnetrza"], "x+": w["pol_wnetrza"]}[sciana]
    dosun_do_sciany(projekt, e["id"], definicja["zlacza"][0]["id"], zlicowana)
