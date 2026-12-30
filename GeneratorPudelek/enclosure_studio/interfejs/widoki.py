"""Rzuty planszy. Każdy widok to obrót (układ prawoskrętny), nigdy odbicie lustrzane."""

import math
from dataclasses import dataclass

from ..rdzen.przestrzen import iloczyn, wektorowy
from enclosure_studio.jezyk import T


@dataclass(frozen=True)
class Rzut:
    nazwa: str
    prawo: tuple      # kierunek obudowy biegnący na ekranie w prawo
    gora: tuple       # … i w górę
    osie: tuple       # indeksy osi obudowy odpowiadające ekranowym (u, v); None w izometrii

    @property
    def ku_widzowi(self):
        return wektorowy(self.prawo, self.gora)

    def punkt(self, p):
        return iloczyn(p, self.prawo), iloczyn(p, self.gora)

    def glebokosc(self, p):
        return iloczyn(p, self.ku_widzowi)

    def przesuniecie(self, du, dv):
        """Przesunięcie na ekranie wyrażone w układzie obudowy."""
        return tuple(du * self.prawo[i] + dv * self.gora[i] for i in range(3))


RZUTY = {
    "gora": Rzut(T("Góra"), (1, 0, 0), (0, 1, 0), (0, 1)),
    "dol": Rzut(T("Dół"), (1, 0, 0), (0, -1, 0), (0, 1)),
    "przod": Rzut(T("Przód"), (1, 0, 0), (0, 0, 1), (0, 2)),
    "tyl": Rzut(T("Tył"), (-1, 0, 0), (0, 0, 1), (0, 2)),
    "lewo": Rzut(T("Lewo"), (0, -1, 0), (0, 0, 1), (1, 2)),
    "prawo": Rzut(T("Prawo"), (0, 1, 0), (0, 0, 1), (1, 2)),
}


def izometria(obrot=-35.0, pochylenie=35.0):
    a, b = math.radians(obrot), math.radians(pochylenie)
    prawo = (math.cos(a), math.sin(a), 0.0)
    gora = (-math.sin(a) * math.sin(b), math.cos(a) * math.sin(b), math.cos(b))
    return Rzut("3D", prawo, gora, None)
