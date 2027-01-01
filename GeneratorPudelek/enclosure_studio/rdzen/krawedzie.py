"""Wykończenie krawędzi poziomych: osobno dół podstawy, góra pokrywy i styk obu części."""

import math
from enclosure_studio.jezyk import T

RODZAJE = {"brak": T("Ostra"), "faza": T("Faza"), "zaokraglenie": T("Zaokrąglenie")}
MIN_W_NAROZU = 1.2       # tyle materiału musi zostać między krawędzią zewnętrzną a wnętrzem
PRZY_LBIE = 0.6          # płaski pas między zagłębieniem łba a fazą lub zaokrągleniem
ZAPAS_STYKU = 0.6        # prosta część boku pokrywy, żeby krawędź nie doszła do styku


def promien_zewnetrzny(p):
    """Promień naroży od zewnątrz; panele radiostacji mają go większy niż promień, od którego liczy się wnętrze i uszczelka."""
    return p.get("promien_zewn", p["promien"])


def najwiekszy(rodzaj, bok, spod):
    """Największy wymiar, przy którym naroże ścianki `bok` i płyty `spod` nie robi się cieńsze niż minimum."""
    if rodzaj == "faza":
        return max(bok + spod - MIN_W_NAROZU * math.sqrt(2), 0.0)
    a, b = min(bok, spod), max(bok, spod)
    # Odległość wewnętrznego naroża od łuku o promieniu r: r − √((r − bok)² + (r − spod)²) ≥ minimum.
    r = b
    while r < 20.0 and r + 0.05 - math.hypot(max(r + 0.05 - bok, 0.0), max(r + 0.05 - spod, 0.0)) >= MIN_W_NAROZU:
        r += 0.05
    return r if r > b else a


def wymiar(p, koniec):
    """Rzeczywisty wymiar krawędzi „dna” albo „pokrywy” po ograniczeniu grubością; 0, gdy krawędź jest ostra."""
    rodzaj = p[f"krawedz_{koniec}"]
    if rodzaj == "brak":
        return 0.0
    if koniec == "dna":
        granica = najwiekszy(rodzaj, p["sciana"], p["dno"])
    else:
        granica = p["pokrywa"] - max(p["krawedz_styku"], 0.0) - ZAPAS_STYKU
    return round(max(min(p[f"krawedz_{koniec}_wym"], granica), 0.0), 3)
