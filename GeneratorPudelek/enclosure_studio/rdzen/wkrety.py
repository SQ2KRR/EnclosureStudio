"""Dobór głębokości otworu i zazębienia wkręta.

To obudowa ma pasować do wkrętów, które leżą w szufladzie, a nie odwrotnie.
Dlatego moduł podaje, ile materiału potrzebuje cały wkręt, a mocowania
i wysokość wnętrza dopasowują się do tej liczby.
"""

from dataclasses import dataclass
from enclosure_studio.jezyk import T

MIN_DNO = 0.8            # materiał pod końcem otworu: wkręt nie może przebić obudowy
ZAPAS_CZUBKA = 0.5       # wolne miejsce na wióry i czubek wkręta
MIN_POD_LBEM = 1.4       # pokrywa pod łbem schowanym w zagłębieniu
LUZ_LBA = 0.3            # luz zagłębienia na stronę
RODZAJE = {"samogwintujacy": T("wkręt samogwintujący w tworzywo"), "metryczna": T("śruba metryczna formująca gwint w tworzywie"),
           "wkladka": T("śruba metryczna w mosiężnej wkładce")}


def do_wyboru(wkrety, biezacy=""):
    """Nazwy do listy: najpierw to, co leży w szufladzie, potem reszta z dopiskiem, żeby nie kupować przez pomyłkę."""
    swoje = {k: w["nazwa"] for k, w in wkrety.items() if w.get("posiadany")}
    obce = {k: w["nazwa"] + T(" (trzeba dokupić)") for k, w in wkrety.items() if k not in swoje}
    if biezacy in obce:
        obce[biezacy] = wkrety[biezacy]["nazwa"]
    return {**swoje, **obce}


@dataclass(frozen=True)
class Polaczenie:
    wkret: dict
    glebokosc: float     # otworu, od powierzchni przylegania w głąb słupka
    zazebienie: float
    brak: float          # ile milimetrów materiału brakuje, żeby wkręt się schował
    komunikat: str = ""

    @property
    def poprawne(self):
        return not self.komunikat


def potrzebny_material(wkret, grubosc_mocowana):
    """Grubość słupka razem z dnem, w której schowa się cały wkręt."""
    return wkret["dlugosc"] - grubosc_mocowana + ZAPAS_CZUBKA + MIN_DNO


def dobierz(wkret, grubosc_mocowana, material_pod):
    """`material_pod` to słupek razem z dnem lub pokrywą, w które wchodzi wkręt."""
    zazebienie = max(wkret["dlugosc"] - grubosc_mocowana, 0.0)
    brak = max(potrzebny_material(wkret, grubosc_mocowana) - material_pod, 0.0)
    if brak < 1e-6:
        brak = 0.0
    komunikat = ""
    if zazebienie < wkret["min_zazebienie"] - 1e-6:
        # Rada dotyczy konstrukcji, a nie zakupów: użytkownik ma pracować tymi wkrętami, które posiada.
        komunikat = (T("{0} trzyma na {1:.1f} mm, a potrzeba co najmniej {2:.1f} mm; zmniejsz grubość pod łbem o {3:.1f} mm albo wybierz inny sposób mocowania").format(wkret['nazwa'], zazebienie, wkret['min_zazebienie'], wkret['min_zazebienie'] - zazebienie))
    elif brak:
        komunikat = T("{0} przebiłby obudowę: brakuje {1:.1f} mm materiału").format(wkret['nazwa'], brak)
    # Otwór kończy się przed licem także wtedy, gdy wkręt jest za długi.
    glebokosc = min(zazebienie + ZAPAS_CZUBKA, max(material_pod - MIN_DNO, 0.0))
    return Polaczenie(wkret, glebokosc, zazebienie, brak, komunikat)


def srednica_otworu(wkret, kompensacja):
    """Średnica otworu pod wkręt lub wkładkę z poprawką konkretnej drukarki."""
    return wkret["otwor"] + kompensacja


def zaglebienie_lba(wkret, pokrywa):
    """Głębokość gniazda na łeb; pod łbem zawsze zostaje nośna warstwa pokrywy."""
    return max(min(wkret["wysokosc_lba"], pokrywa - MIN_POD_LBEM), 0.0)
