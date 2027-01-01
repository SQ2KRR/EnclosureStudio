"""Obejma: pierścień na panelu wokół gałki. Zasłania szczelinę, niesie skalę albo świeci łukami.

Siedzi w płytkim rowku panelu, więc sama trafia na środek; trzyma ją kropla
kleju. Łuki świecą dzięki diodom 3 mm wsuniętym w panel od tyłu.
"""

import math
from dataclasses import dataclass

from .ksztalty import DODAJ, OTWOR, Ksztalt, walec
from enclosure_studio.jezyk import T

RODZAJE = {"brak": T("Bez obejmy"), "plaska": T("Płaski pierścień"), "kolnierz": T("Wysoki kołnierz"), "skala": T("Tarcza ze skalą"), "swiatlo": T("Świecące łuki")}
SKALE = {"0-10": T("0–10"), "0-100": T("0–100"), "obrot": T("0–90 na pełnym obrocie"), "kreski": T("Same kreski")}
# Rodzaj → (szerokość, wysokość), od których zaczyna się po jego wybraniu.
WIELKOSCI = {"plaska": (3.0, 1.6), "kolnierz": (4.0, 5.0), "skala": (8.0, 1.8), "swiatlo": (7.0, 4.0)}
LUZ = 1.2                    # między gałką a obejmą, na stronę
ROWEK, LUZ_ROWKA = 0.6, 0.15
NA_CYFRY, NA_LUKI, WYS_LUKOW = 6.5, 5.6, 3.0
SCIANKA, LUZ_LUKU = 1.4, 0.1
DIODA, NA_DIODE = 3.2, 26.0  # otwór na diodę 3 mm i długość łuku, którą jedna jeszcze równo oświetla
FAZA = 0.5
ZAKRES = 300.0


@dataclass(frozen=True)
class Obejma:
    rodzaj: str
    r_wew: float
    r: float
    lico: float              # zewnętrzna powierzchnia panelu
    gora: float
    skala: str = ""
    luki: int = 0
    luk: float = 0.0         # stopni

    @property
    def dol(self):
        return self.lico - ROWEK

    @property
    def promien_lukow(self):
        return self.r_wew + SCIANKA, self.r - SCIANKA

    def srodki_lukow(self):
        """Kąty w radianach; dwa łuki stoją po bokach gałki, a jeden nad nią."""
        poczatek = math.pi / 2 if self.luki != 2 else 0.0
        return [poczatek + 2 * math.pi * k / self.luki for k in range(self.luki)]

    def diody(self):
        """[(x, y)] otworów na diody, rozłożonych równo wzdłuż łuków."""
        r, wynik = sum(self.promien_lukow) / 2, []
        ile = max(int(math.ceil(math.radians(self.luk) * r / NA_DIODE)), 1)
        for srodek in self.srodki_lukow():
            for k in range(ile):
                a = srodek + math.radians(self.luk) * ((k + 0.5) / ile - 0.5)
                wynik.append((r * math.cos(a), r * math.sin(a)))
        return wynik


def policz(u, r_galki, lico, przed, uwagi):
    """Obejma dla gałki o promieniu `r_galki` albo None. Za wąską na cyfry lub diody poszerza i mówi o tym."""
    rodzaj = u["obejma"]
    if rodzaj == "brak":
        return None
    szer, wys = u["obejma_szer"], u["obejma_wys"]
    potrzeba = {"skala": NA_CYFRY if u["obejma_skala"] != "kreski" else 3.0, "swiatlo": NA_LUKI}.get(rodzaj, 0.0)
    if szer < potrzeba - 1e-6:
        uwagi.append(("informacja", przed + T("obejma ma {0:.1f} mm szerokości, bo węższa nie zmieści {1}").format(potrzeba, T("cyfr") if rodzaj == "skala" else T("diod"))))
        szer = potrzeba
    if rodzaj == "swiatlo":
        wys = max(wys, WYS_LUKOW)
    r_wew, luki = r_galki + LUZ, int(u["obejma_luki"]) if rodzaj == "swiatlo" else 0
    luk = min(u["obejma_luk"], 360.0 / luki - 16.0) if luki else 0.0      # między łukami musi zostać mostek, który trzyma oba pierścienie razem
    return Obejma(rodzaj, r_wew, r_wew + szer, lico, lico + wys, u["obejma_skala"] if rodzaj == "skala" else "", luki, luk)


def kreski(o):
    """[(kąt w stopniach, długość, podpis)] od zera u dołu z lewej, zgodnie z ruchem wskazówek zegara."""
    if o.skala == "obrot":
        return [(90.0 - 3.6 * k, 2.2 if k % 10 == 0 else 1.6 if k % 5 == 0 else 1.0, str(k) if k % 10 == 0 else "") for k in range(100)]
    ile, co = {"0-10": (50, 5), "0-100": (50, 5), "kreski": (30, 3)}[o.skala]
    podpis = {"0-10": lambda k: str(k // co), "0-100": lambda k: str(10 * k // co)}.get(o.skala, lambda k: "")
    return [(90.0 + ZAKRES / 2 - ZAKRES * k / ile, 2.2 if k % co == 0 else 1.1, podpis(k) if k % co == 0 else "") for k in range(ile + 1)]


def ksztalty(o, ident, swoje):
    """Drukowane części: pierścień i przezroczyste łuki."""
    wynik = [Ksztalt(f"kolnierz_galki_{ident}", DODAJ, "obejma", (o,), o.dol, o.gora, opis=T("obejma gałki"), **swoje)]
    if o.luki:
        wynik.append(Ksztalt(f"swiecace_luki_{ident}", DODAJ, "swiecace_luki", (o,), o.dol, o.gora, opis=T("świecący łuk"), **swoje))
    return wynik


def w_panelu(o, czesc, wew, swoje):
    """Rowek, który ustawia pierścień, i otwory na diody."""
    wynik = [Ksztalt(czesc, OTWOR, "rowek_obejmy", (o,), o.dol, o.lico + 1.0, opis=T("rowek obejmy"), **swoje)]
    if o.luki:
        wynik += [walec(czesc, OTWOR, x, y, DIODA / 2, wew - 1.0, o.lico + 1.0, opis=T("otwór na diodę 3 mm"), **swoje) for x, y in o.diody()]
    return wynik
