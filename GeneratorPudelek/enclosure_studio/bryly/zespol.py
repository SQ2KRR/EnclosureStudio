"""Składa wszystkie części obudowy i sprawdza je na prawdziwych bryłach."""

from dataclasses import dataclass, field

from ..rdzen import konstrukcja, pietra, walidacja, wyprowadzenia
from . import elementy, koszyk, obudowa, radio, rura, szafka, uszczelki
from enclosure_studio.jezyk import T

NAZWY = {"korpus": T("Korpus"), "pokrywa": T("Pokrywa"), "uszczelka": T("Uszczelka TPU"), "narozniki": T("Narożniki TPU"),
         "szuflada": T("Szuflada"), "dekielek_lewy": T("Dekielek lewy"), "dekielek_prawy": T("Dekielek prawy"), "nakretka_lewa": T("Nakrętka dekielka lewego"),
         "nakretka_prawa": T("Nakrętka dekielka prawego"), "uszczelka_lewa": T("Uszczelka dekielka lewego TPU"), "uszczelka_prawa": T("Uszczelka dekielka prawego TPU"),
         "tyl_szafki": T("Tylna ścianka obudowy"), "pokrywa_szafki": T("Pokrywa"), "uchwyt_lewy": T("Uchwyt na ścianę 1"), "uchwyt_prawy": T("Uchwyt na ścianę 2"),
         "pokrywa_przod": T("Panel przedni"), "pokrywa_tyl": T("Panel tylny"), "uszczelka_przod": T("Uszczelka TPU panelu przedniego"), "uszczelka_tyl": T("Uszczelka TPU panelu tylnego"),
         "nozki": T("Nóżki TPU"), "podpora": T("Składana podpórka"), "kablak": T("Kabłąk"), "palak": T("Pałąk z rękojeścią"), "uszczelka_raczek": T("Podkładki TPU pod rączki")}
NUMEROWANE = {"raczka": T("Rączka {0}"), "pokretlo": T("Pokrętło śruby {0}")}
PREFIKSY = {"oprawa": T("Ramka szybki"), "polka": T("Półka"), "ramka": T("Ramka"), "listwa": T("Listwy dociskowe"), "zatyczka": T("Zatyczka TPU"), "klapka": T("Klapka przycisku TPU"), "galka": T("Gałka"), "swiatlowod": T("Światłowód"), "popychacz": T("Przycisk"), "pierscien": T("Pierścień"),
            "szybka": T("Szybka"), "uszczelka_szybki": T("Uszczelka szybki TPU"), "uszczelka_zlacza": T("Uszczelka złącza TPU"), "podkladka": T("Podkładka dławika TPU"),
            "wkladka": T("Wkładka okienka"), "koszyk": T("Podstawa"), "obejma": T("Obejma"), "sanki": T("Sanki"), "dystans": T("Wkładka do szyn"), "tulejki": T("Tulejki"), "glosnik": T("Pierścień głośnika"), "uszczelka_glosnika": T("Uszczelka głośnika TPU"), "opona": T("Opona gałki TPU"), "korbka": T("Korbka gałki"), "wskaznik": T("Wskaźnik gałki")}
SZUFLADOWE = {"szuflada": T("Szuflada {0}"), "uchwyt": T("Gałka szuflady {0}")}
ELASTYCZNE = ("uszczelka", "narozniki", "zatyczka", "klapka", "podkladka", "nozki", "opona")
DOPUSZCZALNE_PRZENIKANIE = 0.02   # mm³: szum numeryczny brył stykających się licem


@dataclass
class Zespol:
    plan: object
    czesci: dict = field(default_factory=dict)      # klucz → bryła
    raport: object = None
    faktury: dict = field(default_factory=dict)     # klucz → SiatkaCzesci części z fakturą
    kontrola: list = field(default_factory=list)    # (opis, objętość, czy dobrze)


def nazwa_czesci(klucz, projekt=None):
    if klucz == "korpus" and projekt:
        return {"rurowa": T("Rura"), "radiowa": T("Profil")}.get(projekt["parametry"]["ksztalt"], NAZWY[klucz])
    if klucz in NAZWY:
        return NAZWY[klucz]
    prefiks, _, ident = klucz.rpartition("_")
    if prefiks in NUMEROWANE:
        return NUMEROWANE[prefiks].format(ident)
    if prefiks in SZUFLADOWE:
        wlasna = pietra.nazwa(projekt, ident) if projekt else ""
        return SZUFLADOWE[prefiks].format(ident) + (f" {wlasna}" if wlasna else "")
    # Najdłuższy znany początek klucza, a za nim oznaczenie złącza: „uszczelka_zlacza_usb_com” to uszczelka złącza USB COM.
    rodzaj = max((k for k in PREFIKSY if prefiks == k or prefiks.startswith(k + "_")), key=len, default=prefiks.partition("_")[0])
    nazwa = f"{PREFIKSY.get(rodzaj, rodzaj)} {prefiks[len(rodzaj):].replace('_', ' ').strip().upper()}".strip()
    if projekt is None:
        return f"{nazwa} {ident}"
    element = next((e for e in projekt["elementy"] if e["id"] == ident), None)
    if element and len(projekt["definicje"][element["typ"]].get("zlacza", [])) == 1:
        nazwa = PREFIKSY.get(rodzaj, rodzaj)      # przy jedynym złączu jego oznaczenie nic nie wnosi
    return f"{nazwa} – {element['nazwa'] if element else ident}"


def material(klucz):
    return "TPU" if klucz.startswith(ELASTYCZNE) else "przezroczysty" if klucz.startswith(("szybka", "swiatlowod", "wkladka")) else "sztywny"


def kroki(projekt, zespol):
    """Generator: po każdej części oddaje (ułamek, opis), więc interfejs może odświeżyć pasek i przerwać."""
    plan = zespol.plan = konstrukcja.zbuduj(projekt)
    if plan.rura or plan.szafka:
        yield from (_kroki_rury if plan.rura else _kroki_radia if plan.szafka.radio else _kroki_szafki)(plan, zespol)
        return
    uwagi, czesci = [], zespol.czesci
    yield 0.05, "korpus"
    czesci["korpus"] = obudowa.korpus(plan, uwagi)
    yield 0.40, "pokrywa"
    czesci["pokrywa"] = obudowa.pokrywa(plan, uwagi)
    yield 0.65, T("części dodatkowe")
    _dodatkowe(plan, czesci)
    yield 0.78, T("kontrola zderzeń brył")
    zespol.kontrola = kontrola(plan, czesci)
    yield from _faktury(plan, zespol, uwagi)
    yield 0.98, "raport"
    plan.uwagi += uwagi + _przenikania(zespol)
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _kroki_rury(plan, zespol):
    uwagi, czesci, nazwy = [], zespol.czesci, plan.czesci()
    yield 0.05, "rura"
    czesci["korpus"] = rura.korpus(plan, uwagi)
    for i, nazwa in enumerate(nazwy):
        yield 0.35 + 0.35 * i / len(nazwy), nazwa_czesci(nazwa, plan.projekt).lower()
        czesci[nazwa] = rura.czesc(plan, nazwa)
    _koszyki(plan, czesci)
    yield 0.75, T("kontrola zderzeń brył")
    zespol.kontrola = kontrola(plan, rura.bez_zwojow(plan, czesci))
    yield 0.98, "raport"
    plan.uwagi += uwagi + _przenikania(zespol)
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _kroki_szafki(plan, zespol):
    czesci, ile = zespol.czesci, len(plan.szafka.pietra)
    yield 0.02, "korpus"
    czesci["korpus"] = szafka.czesc(plan, "korpus")
    for i, q in enumerate(plan.szafka.pietra):
        nazwa = f"szuflada_{q.nr}"
        yield 0.15 + 0.65 * i / ile, nazwa_czesci(nazwa, plan.projekt).lower()
        czesci[nazwa] = szafka.szuflada(plan, q)
        czesci.update({n: szafka.czesc_szuflady(q, n) for n in q.plan.czesci()})
    if plan.szafka.wspolna:
        czesci["pokrywa_szafki"] = szafka.pokrywa(plan)
    if "tyl_szafki" in plan.czesci():
        czesci["tyl_szafki"] = szafka.czesc(plan, "tyl_szafki")
    _koszyki(plan, czesci)
    yield 0.82, T("kontrola zderzeń brył")
    zespol.kontrola = kontrola(plan, czesci)
    yield 0.98, "raport"
    plan.uwagi += _przenikania(zespol)
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _kroki_radia(plan, zespol):
    """Ścianki powstają jako pokrywy swoich pudełek i dopiero gotowe trafiają na profil."""
    uwagi, czesci, wym = [], zespol.czesci, plan.szafka
    yield 0.02, "korpus"
    czesci["korpus"] = radio.korpus(plan, uwagi)
    for i, (nr, panel) in enumerate(wym.panele.items()):
        yield 0.35 + 0.06 * i, pietra.opis(plan.projekt, nr).lower()
        czesci.update(_czesci_panelu(plan, panel, uwagi))
    for i, q in enumerate(wym.pietra):
        nazwa = f"szuflada_{q.nr}"
        yield 0.70 + 0.1 * i / len(wym.pietra), nazwa_czesci(nazwa, plan.projekt).lower()
        czesci[nazwa] = szafka.szuflada(plan, q)
        czesci.update({n: szafka.czesc_szuflady(q, n) for n in q.plan.czesci()})
    for nazwa in radio.osobne(plan):
        czesci[nazwa] = szafka.czesc(plan, nazwa)
    _koszyki(plan, czesci)
    yield 0.82, T("kontrola zderzeń brył")
    zespol.kontrola = kontrola(plan, czesci)
    yield 0.98, "raport"
    plan.uwagi += uwagi + _przenikania(zespol)
    zespol.raport = walidacja.sprawdz(plan)
    yield 1.0, "gotowe"


def _czesci_panelu(plan, panel, uwagi, wybrane=lambda nazwa: True):
    """Pokrywa pudełka z tym, co do niej należy, we współrzędnych radiostacji."""
    nr, czesci = panel.nazwa, {}
    if nr in pietra.KONCE and wybrane("pokrywa"):
        czesci[f"pokrywa_{nr}"] = radio.pokrywa(plan, panel, uwagi)
    osobne = {}
    _dodatkowe(panel.plan, osobne, wybrane)
    czesci.update({f"uszczelka_{nr}" if n == "uszczelka" else n: radio.na_miejsce(s, panel.uklad) for n, s in osobne.items()})
    return czesci


def _przenikania(zespol):
    return [("blad", "", T("{0}: części przenikają się o {1:.2f} mm³").format(opis, v)) for opis, v, dobrze in zespol.kontrola if not dobrze]


def _faktury(plan, zespol, uwagi):
    """Relief na siatkach części; bryły BREP pozostają gładkie i parametryczne."""
    if not plan.projekt.get("faktury"):
        return
    try:
        from . import relief_siatka
    except ImportError:
        uwagi.append(("ostrzezenie", "", T("faktury wymagają biblioteki numpy, której nie ma w tym FreeCAD; powierzchnie zostały gładkie")))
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
    _koszyki(plan, czesci, wybrane)
    if "korpus" in czesci and p["narozniki_tpu"] and p["polozenie_srub"] == "wewnatrz" and p["rodzaj_pokrywy"] != "wsuwana":
        czesci["narozniki"] = obudowa.narozniki_tpu(plan, czesci["korpus"], czesci["pokrywa"])


def _koszyki(plan, czesci, wybrane=lambda nazwa: True):
    for u in plan.umieszczone.values():
        if u.postac.definicja.get("wydruk", {}).get("rodzaj") == "koszyk_18650" and wybrane(f"koszyk_{u.id}"):
            czesci.update(koszyk.czesci(u))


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
    if z.plan.rura:
        z.czesci.update({n: rura.czesc(z.plan, n) for n in z.plan.czesci() if material(n) == "TPU"})
        return z
    if z.plan.szafka and z.plan.szafka.radio:
        for panel in z.plan.szafka.panele.values():
            z.czesci.update(_czesci_panelu(z.plan, panel, [], lambda nazwa: material(nazwa) == "TPU"))
        z.czesci.update({n: szafka.czesc(z.plan, n) for n in radio.osobne(z.plan) if material(n) == "TPU"})
        return z
    if z.plan.szafka:
        z.czesci.update({n: szafka.czesc_szuflady(q, n) for q in z.plan.szafka.pietra for n in q.plan.czesci() if material(n) == "TPU"})
        return z
    _dodatkowe(z.plan, z.czesci, lambda nazwa: material(nazwa) == "TPU")
    return z


# ------------------------------------------------------------------ kontrola na bryłach

def kontrola(plan, czesci):
    """Wspólna objętość części między sobą i z podzespołami; elastyczne pomijamy, bo z założenia są ściśnięte."""
    sztywne = {k: _Bryla(s) for k, s in czesci.items() if material(k) != "TPU"}
    wynik = [_para(nazwa_czesci(a, plan.projekt) + T(" i ") + nazwa_czesci(b, plan.projekt), sztywne[a], sztywne[b])
             for i, a in enumerate(sztywne) for b in list(sztywne)[i + 1:] if not _skrecone(plan, a, b)]
    for u in plan.umieszczone.values():
        model = [_Bryla(s) for s in elementy.model(u)[0]]
        for klucz, s in sztywne.items():
            if klucz in (f"galka_{u.id}", f"swiatlowod_{u.id}", f"wskaznik_{u.id}"):
                continue      # gałka jest wciśnięta na oś, a światłowód sam jest tym elementem
            wynik.append(_para(nazwa_czesci(klucz, plan.projekt) + T(" i ") + u.e['nazwa'], s, model))
    return wynik


def _skrecone(plan, a, b):
    """Rura i to, co się na nią nakręca: zwoje celowo na siebie zachodzą, a ich luz sprawdzają testy na siatkach."""
    if not plan.rura or "korpus" not in (a, b):
        return False
    nakrecane = {f"nakretka_{s}" for s in ("lewa", "prawa")} | {f"dekielek_{d.nazwa}" for d in plan.rura.dekielki.values() if d.rodzaj == "wkrecany"}
    return bool({a, b} & nakrecane)


class _Bryla:
    """Kształt z zapamiętanymi granicami ścian: moletka ma ich tysiące, a pyta się o nie przy każdej parze."""

    def __init__(self, ksztalt):
        self.ksztalt, self.granice = ksztalt, ksztalt.BoundBox
        self.sciany = [(s.BoundBox, s.Surface if s.Surface.TypeId == "Part::GeomPlane" else None) for s in ksztalt.Faces]

    def siega(self, inna):
        """Fałsz tylko wtedy, gdy na pewno nie ma tu styku: żadna ściana nie wchodzi w granice drugiej bryły, a one leżą na zewnątrz."""
        for granice, plaszczyzna in self.sciany:
            # Skośny pałąk ma ścianę w kształcie U, której granice obejmują cały panel; rozstrzyga dopiero jej płaszczyzna.
            if granice.intersect(inna.granice) and (not plaszczyzna or inna.granice.isCutPlane(plaszczyzna.Position, plaszczyzna.Axis)):
                return True
        return self._otacza(inna.granice.Center)

    def _otacza(self, punkt):
        """Punkt we wnętrzu ma ściany po obu stronach na każdej osi; dopiero wtedy warto pytać jądro, które przy moletce liczy sekundę."""
        for os in range(3):
            na_osi = [z for z in (_zakresy(granice) for granice, _ in self.sciany) if all(z[i][0] <= punkt[i] <= z[i][1] for i in range(3) if i != os)]
            if not (any(z[os][0] <= punkt[os] for z in na_osi) and any(z[os][1] >= punkt[os] for z in na_osi)):
                return False
        return self.ksztalt.isInside(punkt, 1e-6, True)


def _zakresy(granice):
    return (granice.XMin, granice.XMax), (granice.YMin, granice.YMax), (granice.ZMin, granice.ZMax)


def _para(opis, a, b):
    lista = b if isinstance(b, list) else [b]
    bliskie = [s for s in lista if a.granice.intersect(s.granice) and a.siega(s) and s.siega(a)]
    objetosc = sum(a.ksztalt.common(s.ksztalt).Volume for s in bliskie)
    return opis, objetosc, objetosc < DOPUSZCZALNE_PRZENIKANIE
