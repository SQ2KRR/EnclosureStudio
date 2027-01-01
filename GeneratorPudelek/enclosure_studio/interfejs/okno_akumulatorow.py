"""Lista gotowych obudów z akumulatorem na plecach: jedno kliknięcie daje projekt z wyposażeniem."""

from ..rdzen import aku_gotowe
from ..rdzen.podpowiedzi import tekst as podp
from .galeria import Galeria
from .kontrolki import etykieta, guzik, pion, poziom, przewijana
from .panel_akumulatora import zdjecie
from .qt import QtWidgets
from enclosure_studio.jezyk import T

OBRAZ = 270, 222


class OknoAkumulatorow(QtWidgets.QDialog):
    def __init__(self, sesja, styl, rodzic):
        super().__init__(rodzic)
        self.wybrana = None
        self.setWindowTitle(T("Gotowe obudowy z akumulatorem"))
        self.setStyleSheet(styl.arkusz())
        self.setMinimumSize(960, 480)
        self.galeria = Galeria({k: (zdjecie(styl, f"gotowa_{k}", OBRAZ), g.nazwa, g.opis, self._wymiary(k, sesja.biblioteka)) for k, g in aku_gotowe.GOTOWE.items()}, 3)
        self.galeria.wybrano.connect(self._wybrano)
        self.galeria.zatwierdzono.connect(lambda _: self.accept())
        self.opis = etykieta(T("Kliknij obrazek, żeby zobaczyć opis. Dwuklik od razu otwiera."), "drugi", True)
        self.otworz = guzik(T("Otwórz na planszy"), self.accept, "glowny", podp("aku_gotowa_otworz"))
        self.otworz.setEnabled(False)
        t = pion(etykieta(T("Akumulator wsuwa się od tyłu i kończy równo ze ścianką. Na planszy zmienisz potem każdy element, a w panelu także akumulator."), "drugi", True), self.galeria, odstep=8)
        t.addStretch(1)
        self.setLayout(pion(przewijana(t), self.opis, poziom(None, guzik(T("Anuluj"), self.reject, podpowiedz=podp("anuluj")), self.otworz), odstep=10, margines=14))
        self.layout().setStretch(0, 1)

    @staticmethod
    def _wymiary(klucz, biblioteka):
        return " × ".join(f"{v:.0f}" for v in aku_gotowe.na_stol(klucz, biblioteka)) + " mm"

    def _wybrano(self, klucz):
        g = aku_gotowe.GOTOWE[klucz]
        self.wybrana = klucz
        self.opis.setText(f"{g.nazwa}: {g.opis}")
        self.otworz.setEnabled(True)
