"""Składa wszystkie części obudowy i sprawdza je na prawdziwych bryłach."""

from dataclasses import dataclass, field

from ..rdzen import konstrukcja, walidacja, wyprowadzenia
from . import elementy, koszyk, obudowa, uszczelki

NAZWY = {"korpus": "Korpus", "pokrywa": "Pokrywa", "uszczelka": "Uszczelka TPU", "narozniki": "Narożniki TPU"}
PREFIKSY = {"oprawa": "Ramka szybki", "polka": "Półka", "ramka": "Ramka", "listwa": "Listwy dociskowe", "zatyczka": "Zatyczka TPU", "galka": "Gałka", "swiatlowod": "Światłowód", "popychacz": "Przycisk", "pierscien": "Pierścień",
            "szybka": "Szybka", "uszczelka_szybki": "Uszczelka szybki TPU", "uszczelka_zlacza": "Uszczelka złącza TPU", "podkladka": "Podkładka dławika TPU",
            "wkladka": "Wkładka okienka", "koszyk": "Podstawa", "obejma": "Obejma"}
ELASTYCZNE = ("uszczelka", "narozniki", "zatyczka", "podkladka")
DOPUSZCZALNE_PRZENIKANIE = 0.02   # mm³: szum numeryczny brył stykających się licem


@dataclass
class Zespol:
    plan: object
    czesci: dict = field(default_factory=dict)      # klucz → bryła
    raport: object = None
    faktury: dict = field(default_factory=dict)     # klucz → SiatkaCzesci części z fakturą
    kontrola: list = field(default_factory=list)    # (opis, objętość, czy dobrze)


def nazwa_czesci(klucz, projekt=None):
    if klucz in NAZWY:
        return NAZWY[klucz]
    prefiks, _, ident = klucz.rpartition("_")
    rodzaj, _, reszta = prefiks.partition("_")
    nazwa = PREFIKSY.get(prefiks) or f"{PREFIKSY.get(rodzaj, rodzaj)} {reszta.replace('_', ' ').upper()}".strip()
    if projekt is None:
        return f"{nazwa} {ident}"
    element = next((e["nazwa"] for e in projekt["elementy"] if e["id"] == ident), ident)
    return f"{nazwa} – {element}"


def material(klucz):
    return "TPU" if klucz.startswith(ELASTYCZNE) else "przezroczysty" if klucz.startswith(("szybka", "swiatlowod", "wkladka")) else "sztywny"


def kroki(projekt, zespol):
    """Generator: po każdej części oddaje (ułamek, opis), więc interfejs może odświeżyć pasek i przerwać."""
    plan = zespol.plan = konstrukcja.zbuduj(projekt)
    uwagi, czesci = [], zespol.czesci
    yield 0.05, "korpus"
    czesci["korpus"] = obudowa.korpus(plan, uwagi)
    yield 0.40, "pokrywa"
    czesci["pokrywa"] = obudowa.pokrywa(plan, uwagi)
    yield 0.65, "części dodatkowe"
    _dodatkowe(plan, czesci)
    yield 0.78, "kontrola zderzeń brył"
    zespol.kontrola = kontrola(plan, czesci)
    yield from _faktury(plan, zespol, uwagi)
    yield 0.98, "raport"
    plan.uwagi += uwagi + [("blad", "", f"{opis}: części przenikają się o {v:.2f} mm³") for opis, v, dobrze in zespol.kontrola if not dobrze]
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _faktury(plan, zespol, uwagi):
    """Relief na siatkach części; bryły BREP pozostają gładkie i parametryczne."""
    if not plan.projekt.get("faktury"):
        return
    try:
        from . import relief_siatka
    except ImportError:
        uwagi.append(("ostrzezenie", "", "faktury wymagają biblioteki numpy, której nie ma w tym FreeCAD; powierzchnie zostały gładkie"))
        return
    for i, klucz in enumerate(("korpus", "pokrywa")):
        generator = relief_siatka.kroki_czesci(klucz, zespol.czesci[klucz], plan, uwagi, konstrukcja.prostokat_napisu(plan))
        siatka = None
        while True:
            try:
                yield 0.86 + 0.06 * i, next(generator)
            except StopIteration as koniec:
                siatka = koniec.value
                break
        if siatka is not None:
            zespol.faktury[klucz] = siatka


def _dodatkowe(plan, czesci, wybrane=lambda nazwa: True):
    p = plan.p
    if p["uszczelnienie"]:
        czesci["uszczelka"] = uszczelki.obwodowa(plan, konstrukcja.os_uszczelki(plan))
    for z in (z for z in plan.zlacza() if z.rodzaj == "okno" and z.element in plan.oprawy):
        czesci[f"uszczelka_szybki_{z.element}"] = uszczelki.szybki(plan.oprawy[z.element], wyprowadzenia.uklad_zlacza(z))
    for nazwa in filter(wybrane, plan.czesci()):
        czesci[nazwa] = obudowa.czesc_dodatkowa(plan, nazwa)
    for u in plan.umieszczone.values():
        if u.postac.definicja.get("wydruk", {}).get("rodzaj") == "koszyk_18650" and wybrane(f"koszyk_{u.id}"):
            czesci.update(koszyk.czesci(u))
    if "korpus" in czesci and p["narozniki_tpu"] and p["polozenie_srub"] == "wewnatrz" and p["rodzaj_pokrywy"] != "wsuwana":
        czesci["narozniki"] = obudowa.narozniki_tpu(plan, czesci["korpus"], czesci["pokrywa"])


def zbuduj(projekt):
    z = Zespol(None)
    for _ in kroki(projekt, z):
        pass
    return z


def tylko_tpu(projekt):
    """Uszczelki, podkładki i zatyczki bez budowania korpusu: wynik jest po sekundzie, a nie po minucie.

    Nakładek na naroża tu nie ma, bo są odlewem gotowego korpusu.
    """
    z = Zespol(konstrukcja.zbuduj(projekt))
    _dodatkowe(z.plan, z.czesci, lambda nazwa: material(nazwa) == "TPU")
    return z


# ------------------------------------------------------------------ kontrola na bryłach

def kontrola(plan, czesci):
    """Wspólna objętość części między sobą i z podzespołami; elastyczne pomijamy, bo z założenia są ściśnięte."""
    sztywne = {k: s for k, s in czesci.items() if material(k) != "TPU"}
    wynik = [_para(f"{nazwa_czesci(a)} i {nazwa_czesci(b)}", sztywne[a], sztywne[b])
             for i, a in enumerate(sztywne) for b in list(sztywne)[i + 1:]]
    for u in plan.umieszczone.values():
        model = [s for s in elementy.model(u)[0]]
        for klucz, s in sztywne.items():
            if klucz in (f"galka_{u.id}", f"swiatlowod_{u.id}"):
                continue      # gałka jest wciśnięta na oś, a światłowód sam jest tym elementem
            wynik.append(_para(f"{nazwa_czesci(klucz)} i {u.e['nazwa']}", s, model))
    return wynik


def _para(opis, a, b):
    lista = b if isinstance(b, list) else [b]
    bliskie = [s for s in lista if a.BoundBox.intersect(s.BoundBox)]
    objetosc = sum(a.common(s).Volume for s in bliskie)
    return opis, objetosc, objetosc < DOPUSZCZALNE_PRZENIKANIE
