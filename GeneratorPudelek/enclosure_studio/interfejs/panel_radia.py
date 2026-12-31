"""Ustawienia radiostacji, wspólne dla trybu prostego i zaawansowanego."""

from ..rdzen import pietra, radio_dodatki, radio_uchwyty, szuflada
from ..rdzen.podpowiedzi import NAZWY, tekst as podp
from .kontrolki import Komunikat, Lista, Sekcja, etykieta, guzik, oproznij, pion, pl
from .panel_diod import wiersz
from .panel_szafki import UstawieniaSzuflad, wybor_liczby
from .qt import QtWidgets
from enclosure_studio.jezyk import T

ILE_OTWOROW = {"1": T("Jeden na bok"), "2": T("Dwa na bok")}
Z_NOZKAMI = ("skladana", "nozki", "klejone")


def _pasek(*wiersze):
    """Wiersze w jednym widżecie, żeby dało się je razem schować."""
    w = QtWidgets.QWidget()
    w.setLayout(pion(*wiersze, odstep=6))
    return w


def _ile_otworow(strona):
    w = Lista(ILE_OTWOROW, str(strona.p["radio_boki_ile"]), podp("radio_boki_ile"), T("Liczba otworów na boku"))
    w.wybrano.connect(lambda v: strona.sesja.zmien(lambda p: p["parametry"].update(radio_boki_ile=int(v))))
    return w


def _z_uchwytem(strona, nazwa, opcje):
    """Uchwyt i otwory zależą od siebie: pałąk bez śrub nie ma się na czym trzymać."""
    w = Lista(opcje, strona.p[nazwa], podp(nazwa), NAZWY.get(nazwa, ""))
    w.wybrano.connect(lambda v: strona.sesja.zmien(lambda p: radio_uchwyty.wybierz(p["parametry"], nazwa, v)))
    strona.wybory[nazwa] = w
    return w


def rozklad(sesja):
    yield guzik(T("Rozłóż wszystko od nowa"), lambda: sesja.rozloz_radio(), podpowiedz=podp("rozloz_radio"))
    yield guzik(T("Ułóż tylko tę ściankę"), lambda: sesja.rozloz_radio(sesja.pietro) if sesja.pietro in pietra.PANELE else sesja.ustaw_pietro_w_rzedzie("bez_zmian"), podpowiedz=podp("rozloz_panel"))


class UstawieniaRadia(QtWidgets.QWidget):
    """Najważniejsze wybory: na czym stoi, co ma po bokach i ile szuflad mieści w środku."""

    def __init__(self, strona, pelne):
        super().__init__()
        self.strona, self.sesja, self.pelne = strona, strona.sesja, pelne
        self.liczba, self.wynik, self.ile = wybor_liczby(strona), pion(odstep=4), _ile_otworow(strona)
        uklad = pion(etykieta(T("Przód to ekran i pokrętła, tył to anteny i zasilanie. Ścianki wybierasz nad planszą."), "trzeci", True),
                     etykieta(T("Szuflady w środku"), "drugi"), self.liczba, *rozklad(self.sesja),
                     wiersz(T("Pod spodem"), strona.lista("radio_podpora", radio_dodatki.PODPORY), "radio_podpora"),
                     wiersz(T("Uchwyt na bokach"), _z_uchwytem(strona, "radio_uchwyt", radio_uchwyty.UCHWYTY), "radio_uchwyt"), odstep=6)
        self.przy_palaku = _pasek(wiersz(T("Pokaż pałąk"), strona.lista("radio_palak_pozycja", radio_uchwyty.POZYCJE), "radio_palak_pozycja"))
        self.przy_dwoch = _pasek(wiersz(T("Ile otworów"), self.ile, "radio_boki_ile"))
        self.przy_otworach = _pasek(wiersz(T("Gwint"), strona.lista("radio_boki_sposob", radio_dodatki.SPOSOBY), "radio_boki_sposob"), self.przy_dwoch)
        for w in (self.przy_palaku, _pasek(wiersz(T("Rączki z przodu"), strona.lista("radio_raczki", radio_uchwyty.RACZKI), "radio_raczki"),
                                           wiersz(T("Otwory na bokach"), _z_uchwytem(strona, "radio_boki", radio_dodatki.BOKI), "radio_boki")), self.przy_otworach):
            uklad.addWidget(w)
        uklad.addLayout(self.wynik)
        self.setLayout(uklad)

    def odswiez(self):
        p = self.strona.p
        self.setVisible(self.sesja.radiowa)
        self.liczba.ustaw(str(pietra.ile(self.sesja.projekt)))
        self.ile.ustaw(str(p["radio_boki_ile"]))
        self.przy_otworach.setVisible(p["radio_boki"] != "brak")
        self.przy_palaku.setVisible(p["radio_uchwyt"] == "palak")
        self.przy_dwoch.setVisible(p["radio_uchwyt"] != "palak")
        oproznij(self.wynik)
        calosc = self.sesja.calosc
        if calosc and calosc.szafka and calosc.szafka.radio:
            w = calosc.szafka
            self.wynik.addWidget(Komunikat(self.strona.styl, "informacja", T("Radiostacja {0} mm. Wnętrze profilu ma {1} × {2} × {3} mm.").format(" × ".join(pl(v) for v in calosc.gabaryty), pl(w.w), pl(w.h), pl(w.dl))))


class SekcjeRadia:
    """Dokładne ustawienia dla trybu zaawansowanego."""

    def __init__(self, strona):
        self.strona = strona
        self.szuflady = s = UstawieniaSzuflad(strona, True)
        self.pret = _pasek(wiersz(T("Stal w rękojeści"), strona.lista("radio_palak_pret", radio_uchwyty.PRETY), "radio_palak_pret"))
        self.sekcje = [
            Sekcja(T("Wielkość radiostacji")).dodaj(*(strona.pole(n, suwak=False) for n in ("radio_szer", "radio_wys", "radio_gl")), strona.pole("radio_panel_przod"), strona.pole("radio_panel_tyl"), strona.pole("radio_zapas")),
            Sekcja(T("Nóżki i podpórka")).dodaj(strona.pole("radio_podpora_kat"), strona.pole("radio_nozka_wys"), strona.pole("radio_nozka_sr")),
            Sekcja(T("Uchwyty do noszenia")).dodaj(
                strona.pole("radio_masa"), strona.pole("radio_palak_sr"), strona.pole("radio_palak_gr"), strona.pole("radio_luz_zebow"),
                self.pret, strona.pole("radio_raczki_sr"), strona.pole("radio_raczki_wysieg")),
            Sekcja(T("Położenie otworów na bokach")).dodaj(strona.pole("radio_boki_rozstaw"), strona.pole("radio_boki_od_przodu", suwak=False), strona.pole("radio_boki_wys", suwak=False)),
            Sekcja(T("Szuflady radiostacji"), False).dodaj(
                s.zakres, s.opis_nazwy, s.nazwa, s.pole("pietro_wys", suwak=False), s.pole("pietro_bok_wys", suwak=False), s.pole("pietro_scianka"), s.pole("pietro_dno_gr"),
                etykieta(T("Dno"), "drugi"), s.wybor("pietro_dno", szuflada.DNA), s.wspolne),
        ]

    def odswiez(self):
        p, widac = self.strona.p, self.strona.sesja.radiowa
        for s in self.sekcje:
            s.setVisible(widac)
        self.sekcje[1].setVisible(widac and p["radio_podpora"] in Z_NOZKAMI)
        palak, raczki = p["radio_uchwyt"] == "palak", p["radio_raczki"] != "brak"
        self.sekcje[2].setVisible(widac and (palak or raczki))
        self.sekcje[3].setVisible(widac and p["radio_boki"] != "brak")
        self.pret.setVisible(palak)
        for pole, potrzebne in (("radio_masa", palak), ("radio_palak_sr", palak), ("radio_palak_gr", palak), ("radio_luz_zebow", palak), ("radio_raczki_sr", raczki), ("radio_raczki_wysieg", raczki)):
            self.strona.pola[pole].setVisible(potrzebne)
        if widac and self.strona.sesja.pietro not in pietra.PANELE:
            self.szuflady.odswiez()
        self.szuflady.zakres.setVisible(self.strona.sesja.pietro not in pietra.PANELE)
        self.strona.pola["radio_podpora_kat"].setVisible(p["radio_podpora"] == "skladana")
        self.strona.pola["radio_nozka_wys"].setVisible(p["radio_podpora"] != "klejone")
        self.strona.pola["radio_boki_rozstaw"].setVisible(p["radio_boki_ile"] == 2 and not palak)


def ulozenie(sesja):
    """Strona „Układ” dla radiostacji."""
    return Sekcja(T("Układ radiostacji")).dodaj(
        etykieta(T("Ekran staje z lewej, duża gałka z prawej, a małe pokrętła pod nią. Złącza trafiają na tył, głośnik na górę, a płytki na szuflady."), "drugi", True), *rozklad(sesja),
        etykieta(T("Zablokowane elementy zostają na miejscu. Położenie zmienisz też myszą: zero planszy to środek ścianki."), "trzeci", True))
