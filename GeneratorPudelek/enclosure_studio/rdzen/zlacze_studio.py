"""Wymiana gniazda anteny z dodatkiem do anten: plik JSON „studio.zlacze-montazowe” w wersji 1.0.

Format i wzory pochodzą z pakietu `montaz` dodatku do anten (`definicja.py`).
Ta strona robi tylko gwintowaną mufę, więc czyta i zapisuje rodzaj „gwint”.
Oba programy zostają niezależne: łączy je sam plik.
"""

import json
from dataclasses import asdict, dataclass, fields
from math import isfinite
from enclosure_studio.jezyk import T

FORMAT, WERSJA = "studio.zlacze-montazowe", "1.0"
GWINT, WKRECANY, NAKRETKA, TPU = "gwint", "wkrecany", "nakretka", "tpu"
# Średnica zewnętrzna, skok, głębokość zarysu; te same liczby co po drugiej stronie, bo z nich liczy się zgodność.
ROZMIARY = {"G 1/2": (20.955, 25.4 / 14, 0.640327 * 25.4 / 14), "G 3/4": (26.441, 25.4 / 14, 0.640327 * 25.4 / 14),
            "G 1": (33.249, 25.4 / 11, 0.640327 * 25.4 / 11), "M20x1,5": (20.0, 1.5, 0.61343 * 1.5), "M25x1,5": (25.0, 1.5, 0.61343 * 1.5)}
ZAPAS_MUFY = 0.2             # czop anteny kończy się tuż przed końcem mufy, żeby kołnierz na pewno doszedł do lica
NAJWIEKSZA_ROZNICA = 0.01


class BladDefinicji(ValueError):
    """Pliku nie wolno użyć: inny format, wersja, jednostki albo wymiary, które się nie zgadzają."""


@dataclass(frozen=True)
class Zlacze:
    """Pola i wartości domyślne dokładnie jak w dodatku do anten."""

    rodzaj: str = GWINT
    rozmiar: str = "G 1/2"
    montaz: str = NAKRETKA
    zazebienie: float = 12.0
    luz_promieniowy: float = 0.3
    luz_osiowy: float = 0.5
    scianka: float = 3.0
    kolnierz: float = 0.0
    grubosc_kolnierza: float = 5.0
    uszczelka: str = TPU
    przekroj: float = 2.0
    sciskanie: float = 0.25
    kanal: float = 11.0
    kabel: float = 2.5
    wtyczka: float = 10.5
    promien_giecia: float = 12.0
    wkret: float = 3.0
    rozstaw: float = 40.0
    srednica_rury: float = 21.3
    srednica_czopa: float = 24.0

    @property
    def gwint(self):
        return ROZMIARY[self.rozmiar]

    @property
    def dlugosc_trzpienia(self):
        return self.scianka + 6.5 * self.gwint[1] if self.montaz == NAKRETKA else self.zazebienie

    @property
    def promien_otworu(self):
        return self.gwint[0] / 2 + self.luz_promieniowy

    @property
    def uszczelka_wewn(self):
        return self.promien_otworu + 1.2

    @property
    def uszczelka_zewn(self):
        return self.uszczelka_wewn + (1.6 if self.uszczelka == TPU else 1.0) * self.przekroj

    @property
    def promien_kolnierza(self):
        najmniejszy = (self.uszczelka_zewn if self.uszczelka != "brak" else self.promien_otworu + 2) + 2.0
        return max(self.kolnierz / 2, najmniejszy)

    @property
    def scianka_przy_kanale(self):
        return self.gwint[0] / 2 - self.gwint[2] - self.luz_promieniowy / 2 - self.kanal / 2

    @property
    def glebokosc_obudowy(self):
        return self.dlugosc_trzpienia + 2.0


POCHODNE = ("promien_otworu", "promien_kolnierza", "dlugosc_trzpienia", "glebokosc_obudowy", "scianka_przy_kanale")


def z_gniazda(p, w):
    """Definicja złącza dla policzonego gniazda anteny; `w` to jego wymiary."""
    rozmiar = min(ROZMIARY, key=lambda r: abs(ROZMIARY[r][0] - w["gwint_sr"]) + abs(ROZMIARY[r][1] - w["gwint_skok"]))
    if abs(ROZMIARY[rozmiar][0] - w["gwint_sr"]) > 0.05 or abs(ROZMIARY[rozmiar][1] - w["gwint_skok"]) > 0.01:
        raise BladDefinicji(T("gwint Ø{0:g} o skoku {1:g} mm nie należy do wspólnego standardu; dostępne są {2}").format(w['gwint_sr'], w['gwint_skok'], ', '.join(ROZMIARY)))
    return Zlacze(rozmiar=rozmiar, montaz=WKRECANY, zazebienie=round(w["mufa_dl"] - ZAPAS_MUFY, 2), luz_promieniowy=round(2 * p["luz_anteny"], 3), scianka=round(w["lico"], 2),
                  kolnierz=w["kolnierz_sr"], grubosc_kolnierza=w["kolnierz_gr"], przekroj=w["usz_gr"], kanal=w["kanal_sr"])


def do_json(z):
    return json.dumps({"format": FORMAT, "wersja": WERSJA, "jednostki": "mm",
                       "uklad": {"plaszczyzna_styku": "z = 0, zewnętrzna powierzchnia ścianki obudowy", "kierunek": "+z od obudowy do anteny",
                                 "kat_zero": "+x: pierwszy wkręt lub występ, szczyt zwoju gwintu w z = 0"},
                       "zlacze": asdict(z), "pochodne": {k: round(getattr(z, k), 4) for k in POCHODNE}}, ensure_ascii=False, indent=2)


def z_json(tekst):
    try:
        dane = json.loads(tekst)
    except ValueError as blad:
        raise BladDefinicji(T("to nie jest poprawny plik JSON: {0}").format(blad)) from None
    if not isinstance(dane, dict) or dane.get("format") != FORMAT:
        raise BladDefinicji(T("to nie jest definicja złącza z dodatku do anten"))
    if str(dane.get("wersja", "")).split(".")[0] != WERSJA.split(".")[0]:
        raise BladDefinicji(T("wersja {0} definicji nie jest obsługiwana; ten program zna {1}").format(dane.get('wersja'), WERSJA))
    if dane.get("jednostki") != "mm" or not isinstance(dane.get("zlacze"), dict):
        raise BladDefinicji(T("w pliku brakuje wymiarów w milimetrach"))
    z = _zlacze(dane["zlacze"])
    if z.rodzaj != GWINT:
        raise BladDefinicji(T("obudowa robi gniazda gwintowane, a plik opisuje rodzaj „{0}”; w dodatku do anten wybierz gwint").format(z.rodzaj))
    if z.rozmiar not in ROZMIARY:
        raise BladDefinicji(T("nieznany gwint „{0}”; dostępne są {1}").format(z.rozmiar, ', '.join(ROZMIARY)))
    _porownaj(z, dane.get("pochodne", {}))
    return z


def _zlacze(zapisane):
    znane = {f.name: type(f.default) for f in fields(Zlacze)}
    nieznane = sorted(set(zapisane) - set(znane))
    if nieznane:
        raise BladDefinicji(T("nieznane pola: {0}").format(', '.join(nieznane)))
    try:
        z = Zlacze(**{k: znane[k](v) for k, v in zapisane.items()})
    except (TypeError, ValueError):
        raise BladDefinicji(T("wymiar złącza ma zły typ")) from None
    if not all(isfinite(v) and 0 <= v <= 300 for v in asdict(z).values() if isinstance(v, float)):
        raise BladDefinicji(T("wymiar złącza jest spoza zakresu 0–300 mm"))
    return z


def _porownaj(z, pochodne):
    """Drugi program liczy te same wymiary po swojemu; różnica znaczy, że wydrukowane części by się nie zeszły."""
    for nazwa, wartosc in pochodne.items() if isinstance(pochodne, dict) else ():
        if nazwa in POCHODNE and abs(getattr(z, nazwa) - float(wartosc)) > NAJWIEKSZA_ROZNICA:
            raise BladDefinicji(T("wymiar „{0}” wynosi w pliku {1}, a z definicji wychodzi {2:.3f} mm").format(nazwa, wartosc, getattr(z, nazwa)))


def do_gniazda(z):
    """({wymiar gniazda: wartość}, luz gwintu na stronę, uwagi) do wpisania w projekcie."""
    srednica, skok, zarys = z.gwint
    metryczny = z.rozmiar.startswith("M")
    wymiary = {"gwint_sr": srednica, "gwint_skok": round(skok, 4), "gwint_rdzen": round(srednica - 2 * (0.5413 * skok if metryczny else zarys), 3), "gwint_kat": 60.0 if metryczny else 55.0,
               "mufa_dl": round(max(z.dlugosc_trzpienia if z.montaz == WKRECANY else z.zazebienie, 4 * skok) + ZAPAS_MUFY, 2),
               "kolnierz_sr": round(2 * z.promien_kolnierza, 2), "kolnierz_gr": z.grubosc_kolnierza, "usz_wew": round(2 * z.uszczelka_wewn, 2), "usz_zew": round(2 * z.uszczelka_zewn, 2),
               "usz_gr": z.przekroj, "kanal_sr": z.kanal}
    uwagi = [] if z.montaz == WKRECANY else [T("plik opisuje antenę na nakrętkę; obudowa ma gwint w mufie, więc nakrętka nie będzie potrzebna")]
    return wymiary, z.luz_promieniowy / 2, uwagi


def wpisz(projekt, ident, z):
    """Przenosi wymiary z pliku do gniazda w projekcie; zwraca uwagi dla użytkownika."""
    from . import projekt as pr      # projekt jest wyżej w kolejności warstw, a tu potrzebna jest tylko jedna funkcja
    wymiary, luz, uwagi = do_gniazda(z)
    for nazwa, wartosc in wymiary.items():
        pr.ustaw_wymiar(projekt, ident, nazwa, wartosc, "model")
    projekt["parametry"]["luz_anteny"] = round(luz, 3)
    return uwagi
