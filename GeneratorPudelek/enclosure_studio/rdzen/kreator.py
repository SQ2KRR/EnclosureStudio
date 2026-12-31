"""Pierwsza obudowa krok po kroku: z kilku odpowiedzi powstaje zwykły projekt, który potem można zmieniać jak każdy inny."""

import copy
from dataclasses import dataclass, field

from . import powierzchnie as pw, projekt as pr, uklad_auto, uklad_rury
from enclosure_studio.jezyk import T

WARUNKI = {
    "dom": (T("W pomieszczeniu"), T("Najprostsza obudowa, bez uszczelek."), "standardowa"),
    "dwor": (T("Na dworze"), T("Uszczelki TPU przy pokrywie i przy każdym złączu."), "uszczelniana"),
    "teren": (T("W terenie"), T("Grube ścianki, słupy śrub na narożach i uszczelki TPU."), "terenowa"),
}
KSZTALTY = {"prostokatna": T("Pudełko"), "rurowa": T("Rura"), "szufladowa": T("Szuflady")}
USB = {"dostep": T("Otwór na wtyczkę"), "srodek": T("Tylko w środku")}
PRZEWOD = {"brak": T("Nie"), "PG7": T("Do Ø6 mm (PG7)"), "PG9": T("Do Ø8 mm (PG9)"), "PG11": T("Do Ø10 mm (PG11)"), "PG13,5": T("Do Ø12 mm (PG13,5)")}
ANTENA = {"brak": T("Bez anteny zewnętrznej"), "plytka": T("Gniazdo SMA z płytki"), "sma": T("Osobne gniazdo SMA w ściance"), "g12": T("Antena wkręcana w obudowę, G 1/2")}
SMA_PANELOWE, GNIAZDO_ANTENY = "sma_panelowe", "gniazdo_anteny_g12"


@dataclass
class Odpowiedzi:
    nazwa: str = T("Moja obudowa")
    ksztalt: str = "prostokatna"
    warunki: str = "dom"
    elementy: dict = field(default_factory=dict)      # {typ: ile sztuk}
    wymiary: dict = field(default_factory=dict)       # {typ: {wymiar: wpis}} uzupełnione braki
    usb: str = "dostep"
    antena: str = "brak"
    przewod: str = "brak"
    droga: str = "tyl"
    przyciski: bool = False
    diody: bool = False
    napis: str = ""
    faktura: str = pw.GLADKA
    material: str = "PETG"


def sma_do_srodka(projekt):
    """Przewód anteny kończy się w środku, więc jedyne gniazdo SMA płytki przestaje potrzebować otworu w ściance."""
    sma = [(e, z["id"]) for e in projekt["elementy"] for z in projekt["definicje"][e["typ"]].get("zlacza", []) if z["rodzaj"] == "sma" and not z.get("panelowe")]
    if len(sma) == 1 and sma[0][0]["zlacza"].get(sma[0][1], {}).get("tryb", "auto") == "auto":
        sma[0][0]["zlacza"].setdefault(sma[0][1], {})["tryb"] = "wewnatrz"


def ma(biblioteka, odpowiedzi, warunek):
    """Czy wśród wybranych płytek jest złącze spełniające warunek; od tego zależy, o co w ogóle warto pytać."""
    return any(warunek(z) for typ, ile in odpowiedzi.elementy.items() if ile for z in biblioteka.podzespoly[typ].get("zlacza", []))


def jest_usb(z):
    return z["rodzaj"].startswith("usb")


def jest_sma(z):
    return z["rodzaj"] == "sma" and not z.get("panelowe")


def jest_przycisk(z):
    return z["rodzaj"] == "dostep" and not z.get("sygnal")


def jest_dioda(z):
    return z["rodzaj"] == "dostep" and z.get("sygnal") == "dioda"


def zbuduj(o, biblioteka, domyslne=None):
    """Projekt z odpowiedzi, jeszcze bez układu: elementy leżą jeden na drugim, dopóki nie ustawi ich `ulozenie`."""
    p = pr.nowy(o.nazwa.strip() or T("Moja obudowa"))
    p["parametry"].update(domyslne or {})
    p["wkrety"] = copy.deepcopy(biblioteka.wkrety)
    pr.zastosuj_profil(p, WARUNKI[o.warunki][2])
    p["parametry"].update(napis=o.napis.strip(), napis_auto=True, material=o.material)
    for typ, ile in o.elementy.items():
        for _ in range(ile):
            e = pr.dodaj_element(p, biblioteka.podzespoly[typ])
            e["wymiary"].update(copy.deepcopy(o.wymiary.get(typ, {})))
    _zlacza_plytek(o, p)
    _przepusty(o, p, biblioteka)
    if o.ksztalt == "rurowa":
        uklad_rury.ustaw_ksztalt(p, "rurowa")
        uklad_rury.uszczelnij(p, o.warunki != "dom")
    elif o.ksztalt == "szufladowa":
        p["parametry"]["szafka_przewody"] = o.droga
        uklad_rury.ustaw_ksztalt(p, "szufladowa")
    elif o.faktura != pw.GLADKA:
        p["faktury"] = {n: pw.domyslna(o.faktura) for n in pw.POWIERZCHNIE if n not in ("pokrywa", "dno")}
    return p


def _zlacza_plytek(o, p):
    for e in p["elementy"]:
        for z in p["definicje"][e["typ"]].get("zlacza", []):
            if jest_usb(z) and o.usb == "srodek":
                e["zlacza"].setdefault(z["id"], {})["tryb"] = "wewnatrz"
            elif jest_przycisk(z) and o.przyciski:
                e["zlacza"].setdefault(z["id"], {})["tryb"] = "przycisk"
            elif jest_dioda(z) and o.diody:
                e["zlacza"].setdefault(z["id"], {})["tryb"] = "przeswit"
            elif jest_sma(z) and o.antena in ("sma", "g12", "brak"):
                e["zlacza"].setdefault(z["id"], {})["tryb"] = "wewnatrz"


def _przepusty(o, p, biblioteka):
    typ = {"sma": SMA_PANELOWE, "g12": GNIAZDO_ANTENY}.get(o.antena)
    if typ:
        e = pr.dodaj_element(p, biblioteka.podzespoly[typ])
        if o.ksztalt != "rurowa" and typ == GNIAZDO_ANTENY:
            # Antena ma patrzeć w niebo, więc w pudełku domyślnie stoi na pokrywie; w rurze to samo daje dekielek.
            uklad_rury.ustaw_w_scianie(e, p["definicje"][typ], "pokrywa")
    if o.przewod != "brak":
        e = pr.dodaj_element(p, biblioteka.podzespoly["dlawik_pg"])
        pr.ustaw_wariant(p, e["id"], o.przewod)


def szukanie(projekt, wynik, limit_czasu=10.0):
    """Generator układu pudełka, ten sam co w zakładce Układ; rura układa się od razu, więc go nie potrzebuje."""
    return uklad_auto.szukaj(uklad_auto.Zadanie(copy.deepcopy(projekt), limit_czasu=limit_czasu), wynik)


def probniki(projekt):
    """[(rodzaj próbnika, po co)] — tylko te, których dotyczy ta obudowa, od najważniejszego."""
    p, zlacza = projekt["parametry"], [z["rodzaj"] for e in projekt["elementy"] for z in projekt["definicje"][e["typ"]].get("zlacza", [])]
    wynik = []
    if p["ksztalt"] == "rurowa":
        wynik.append(("gwint_dekielka", T("Trzy nakrętki z różnym luzem. Najlepiej pasującą wartość wpisz jako luz gwintu dekielka.")))
    if p["ksztalt"] == "szufladowa":
        wynik.append(("szuflada", T("Jedna mała szuflada i trzy ramki z różnym luzem. Wybierz tę, w której jedzie lekko i się nie chwieje.")))
    if "antena" in zlacza:
        wynik.append(("gwint_anteny", T("Wkręć w niego antenę i wybierz luz, przy którym wchodzi lekko, ale się nie kiwa.")))
    if "dlawik" in zlacza:
        wynik.append(("gwint", T("Wkręć swój dławik ręką i wybierz najlepszy z trzech luzów.")))
    if any(e["mocowanie"].get("rodzaj", projekt["definicje"][e["typ"]]["mocowanie"]["rodzaj"]) in ("slupki", "wsporniki") for e in projekt["elementy"]):
        wynik.append(("otwory_2", T("Wkręć wkręt Ø2 w kolejne otwory. Właściwy trzyma mocno i nie rozpycha słupka.")))
    if any(e["mocowanie"].get("rodzaj", projekt["definicje"][e["typ"]]["mocowanie"]["rodzaj"]) == "szyny" for e in projekt["elementy"]) or p["rura_wnetrze"] == "szyny" and p["ksztalt"] == "rurowa":
        wynik.append(("szyny", T("Wsuń płytkę w kolejne pary szyn i wybierz luz, przy którym jedzie bez siły.")))
    if any(z.get("tryb") == "przycisk" for e in projekt["elementy"] for z in e["zlacza"].values()) and not p["uszczelki_pokrywy"]:
        wynik.append(("przyciski", T("Sprawdź, z którym luzem przycisk chodzi lekko i sam wraca.")))
    if p["uszczelnienie"] and p["ksztalt"] == "prostokatna":
        wynik.append(("uszczelka", T("Rowek i uszczelka TPU: zobaczysz, czy ścisk jest równy.")))
    return wynik
