"""Które wydrukowane części nadal pasują do projektu, a które trzeba wydrukować ponownie.

Przy oznaczeniu części zapisujemy w projekcie jej odcisk: wymiary, objętość,
pole i sumy położeń wierzchołków. Sumy wykrywają także przesunięty otwór, który
nie zmienia ani objętości, ani wymiarów. Porównujemy sam kształt części,
więc przestawienie całej szuflady w rurze nie każe drukować jej od nowa.
"""

from dataclasses import dataclass
from enclosure_studio.jezyk import T, znak

PASUJE, ZMIENIONA, NIEWYDRUKOWANA, ZBEDNA = "pasuje", "zmieniona", "niewydrukowana", "zbedna"
RAZEM_TOLERANCJA = 0.05      # mm na wymiarze i na sumach: mniej nie widać na wydruku, a szum obliczeń jest dużo mniejszy
WZGLEDNA = 2e-5              # tyle może się różnić objętość tej samej bryły policzonej drugi raz


@dataclass(frozen=True)
class Pozycja:
    klucz: str
    stan: str
    opis: str
    data: str = ""


def porownaj(dawny, nowy):
    """Opis różnicy albo „”, gdy wydrukowana część nadal pasuje."""
    zmiany = [f"{os} {_mm(a)} → {_mm(b)} mm" for os, a, b in zip("XYZ", dawny["wymiary"], nowy["wymiary"]) if abs(a - b) > RAZEM_TOLERANCJA]
    if zmiany:
        return T("inny wymiar: ") + ", ".join(zmiany)
    if dawny.get("faktura") != nowy.get("faktura"):
        return T("inna faktura powierzchni")
    if any(abs(dawny[k] - nowy[k]) > max(WZGLEDNA * abs(dawny[k]), 0.02) for k in ("objetosc", "pole")):
        return T("inny kształt przy tych samych wymiarach zewnętrznych, objętość {0} → {1} cm³").format(_mm(dawny['objetosc'] / 1000, 2), _mm(nowy['objetosc'] / 1000, 2))
    if len(dawny["sumy"]) == len(nowy["sumy"]) and dawny["wierzcholki"] == nowy["wierzcholki"] and any(abs(a - b) > RAZEM_TOLERANCJA + WZGLEDNA * abs(a) for a, b in zip(dawny["sumy"], nowy["sumy"])):
        return T("przesunięty otwór, gniazdo albo słupek")
    return ""


def _mm(v, miejsca=1):
    return f"{v:.{miejsca}f}".replace(".", znak())


def oznacz(projekt, odciski, data):
    projekt.setdefault("wydruki", {}).update({k: {**o, "data": data} for k, o in odciski.items()})


def odznacz(projekt, klucze):
    for k in klucze:
        projekt.get("wydruki", {}).pop(k, None)


def stan(projekt, odciski):
    """[Pozycja] wszystkich części, najpierw te, z którymi trzeba coś zrobić."""
    wydruki, wynik = projekt.get("wydruki") or {}, []
    for klucz, odcisk in odciski.items():
        dawny = wydruki.get(klucz)
        if dawny is None:
            wynik.append(Pozycja(klucz, NIEWYDRUKOWANA, T("nieoznaczona jako wydrukowana")))
            continue
        roznica = porownaj(dawny, odcisk)
        wynik.append(Pozycja(klucz, ZMIENIONA if roznica else PASUJE, roznica or T("wydruk nadal pasuje"), dawny.get("data", "")))
    wynik += [Pozycja(k, ZBEDNA, T("tej części nie ma już w projekcie"), w.get("data", "")) for k, w in wydruki.items() if k not in odciski]
    kolejnosc = (ZMIENIONA, NIEWYDRUKOWANA, ZBEDNA, PASUJE)
    return sorted(wynik, key=lambda q: kolejnosc.index(q.stan))


def do_druku(projekt, odciski):
    """Klucze części, których aktualnego wydruku nie ma."""
    return [q.klucz for q in stan(projekt, odciski) if q.stan in (ZMIENIONA, NIEWYDRUKOWANA)]
