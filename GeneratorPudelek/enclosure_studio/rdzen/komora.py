"""Parametry wymiennej komory ogniw; wszystkie wymiary w milimetrach."""
from dataclasses import dataclass, asdict
import math
from enclosure_studio.jezyk import T

OGNIWA = {"18650": (18.0, 65.0), "26650": (26.0, 65.0), "AA": (14.5, 50.5)}
ZAMKNIECIA = {"gwint": T("Gwint drukowany"), "bagnet": T("Bagnet, obrót 45°")}
UCHWYTY = {"moneta": T("Nacięcie na monetę"), "uchwyt": T("Uchwyt palcami"), "zlobki": T("Żłobki obwodowe")}

@dataclass(frozen=True)
class Komora:
    typ: str = "18650"
    liczba: int = 1
    srednica: float = 18.0
    dlugosc: float = 65.0
    luz: float = 0.6
    scianka: float = 3.0
    sprezyna: float = 5.0  # przestrzeń na sprężynę po ściśnięciu
    styk: float = 10.0    # średnica zakupionej blaszki
    glebokosc_styku: float = 0.8
    przewod: float = 2.0
    zamkniecie: str = "gwint"
    uchwyt: str = "moneta"
    luz_zamka: float = 0.25
    oring: float = 1.5    # 0 = bez uszczelki; średnica przekroju
    scisk: float = 20.0

    def sprawdz(self):
        if self.typ not in OGNIWA or self.liczba not in (1, 2, 3):
            raise ValueError(T("Wybierz 1–3 ogniwa obsługiwanego typu."))
        if self.zamkniecie not in ZAMKNIECIA or self.uchwyt not in UCHWYTY:
            raise ValueError(T("Nieznany rodzaj zamknięcia."))
        for k, v in asdict(self).items():
            if isinstance(v, (int, float)) and not math.isfinite(v):
                raise ValueError(T("Nieprawidłowa wartość: {0}").format(k))
        if not (10 <= self.srednica <= 30 and 40 <= self.dlugosc <= 85 and 0.3 <= self.luz <= 2 and
                2.4 <= self.scianka <= 6 and 0 <= self.sprezyna <= 20 and
                3 <= self.styk <= self.srednica - 3 and 0.3 <= self.glebokosc_styku <= 1.5 and
                0.8 <= self.przewod <= 3 and 0.15 <= self.luz_zamka <= 0.5 and
                (self.oring == 0 or 1 <= self.oring <= 2.5) and 10 <= self.scisk <= 30):
            raise ValueError(T("Wymiary poza zakresem albo zbyt duży styk dla wybranego ogniwa."))
        if self.glebokosc_styku + self.przewod / 2 > 2.6:
            raise ValueError(T("Styk i przewód nie mieszczą się w krążku stykowym."))
        return self

    @property
    def r(self): return (self.srednica + self.luz) / 2
    @property
    def dno(self): return 3.5
    @property
    def dl_ogniw(self): return self.liczba * self.dlugosc
    @property
    def z_styku(self): return self.dno + self.sprezyna + self.dl_ogniw
    @property
    def z_zamka(self): return self.z_styku + 3.2 + 0.4
    @property
    def dl_zamka(self): return 8.0
    @property
    def czolo(self): return self.z_zamka + self.dl_zamka
    @property
    def skok(self): return 2.0
    @property
    def r_zamka(self): return self.r + 0.75
    @property
    def r_zew(self):
        # Rezerwa na mechaniczną głębokość gwintu/bagnetu i rowek czołowy.
        return self.r_zamka + 1.0 + max(self.scianka, self.szer_rowka + 1.6)
    @property
    def gleb_rowka(self): return self.oring * (1 - self.scisk/100)
    @property
    def szer_rowka(self):
        return math.pi * self.oring ** 2 / (4 * self.gleb_rowka * 0.8) if self.oring else 0
    @property
    def r_oring(self): return self.r_zew - 0.8 - self.szer_rowka / 2
