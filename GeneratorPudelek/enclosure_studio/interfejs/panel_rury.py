"""Wybór kształtu obudowy i ustawienia rury, wspólne dla trybu prostego i zaawansowanego."""

from ..rdzen import dekielek, rura_wnetrze, uklad_rury
from ..rdzen.podpowiedzi import tekst as podp
from . import miniatury
from .kontrolki import Komunikat, Sekcja, Wybor, dymek, etykieta, guzik, oproznij, pion, pl
from .panel_diod import wiersz
from .qt import QtWidgets
from enclosure_studio.jezyk import T

KSZTALTY = {"prostokatna": T("Pudełko"), "rurowa": T("Rura"), "szufladowa": T("Szuflady"), "radiowa": T("Radiostacja")}
SZUFLADA_PRZY = {"brak": T("Luzem w rurze"), "lewy": T("Przykręcona do lewego dekielka"), "prawy": T("Przykręcona do prawego dekielka")}
UCHWYTY_RURY = {"brak": T("Bez uchwytów"), "2": T("Dwa zatrzaskowe")}
OPIS_WNETRZA = {
    "szuflada": T("Płaska płyta wsuwana w rowki rury. Płytki przykręcasz do niej na stole, z góry albo od spodu."),
    "szyny": T("Każda płytka jedzie w swoich rowkach, z lewej albo z prawej strony. Płytka z pinami przy krawędzi dostaje własne sanki."),
    "pusta": T("Gładkie wnętrze na pakiet akumulatorów albo elektronikę owiniętą pianką."),
}


def wybor_ksztaltu(strona):
    """Duże przyciski na samej górze; `strona` to PanelProsty albo PanelObudowy."""
    w = Wybor(KSZTALTY, strona.p["ksztalt"], 2, podpowiedz=podp("ksztalt"), opis=T("Kształt obudowy: pudełko, rura, szuflady w środku albo radiostacja"),
              rysunki=miniatury.ksztaltow())
    w.wybrano.connect(strona.sesja.ustaw_ksztalt)
    strona.wybory["ksztalt"] = w
    return w


class UstawieniaRury(QtWidgets.QWidget):
    """Wnętrze, dekielki i wymiary; pokazuje się tylko przy kształcie rurowym."""

    def __init__(self, strona, pelne):
        super().__init__()
        self.strona, self.pelne = strona, pelne
        self.opis = etykieta("", "trzeci", True)
        self.wynik = pion(odstep=4)
        szuflada = strona.lista("szuflada_przy", SZUFLADA_PRZY)
        self.tylko_szuflada = QtWidgets.QWidget()
        self.tylko_szuflada.setLayout(pion(wiersz(T("Szuflada"), szuflada, "szuflada_przy")))
        uklad = pion(etykieta(T("Co jest w środku"), "drugi"), strona.wybor("rura_wnetrze", rura_wnetrze.RODZAJE, 1), self.opis, self.tylko_szuflada,
                     wiersz(T("Lewy dekielek"), strona.lista("dekielek_lewy", dekielek.RODZAJE), "dekielek_lewy"),
                     wiersz(T("Prawy dekielek"), strona.lista("dekielek_prawy", dekielek.RODZAJE), "dekielek_prawy"),
                     strona.pole("rura_sr", suwak=False), strona.pole("rura_dl", suwak=False), odstep=6)
        if not pelne:
            uklad.addLayout(wiersz(T("Na ścianę"), strona.lista("uszy", UCHWYTY_RURY), "uszy"))
        uklad.addWidget(guzik(T("Ułóż płytki w rzędzie"), strona.sesja.uloz_w_rurze, podpowiedz=podp("uloz_w_rurze")))
        uklad.addLayout(self.wynik)
        self.setLayout(uklad)

    def odswiez(self):
        p, plan = self.strona.p, self.strona.sesja.plan
        self.setVisible(p["ksztalt"] == "rurowa")
        self.opis.setText(OPIS_WNETRZA[p["rura_wnetrze"]])
        self.tylko_szuflada.setVisible(p["rura_wnetrze"] == "szuflada")
        oproznij(self.wynik)
        if plan and plan.rura:
            q, dl = plan.rura, plan.gabaryty[0]
            rodzaje = ", ".join(f"{T(d.nazwa)} {dekielek.RODZAJE[d.rodzaj].lower()}" for d in q.dekielki.values())
            self.wynik.addWidget(Komunikat(self.strona.styl, "informacja", T("Rura Ø{0} × {1} mm, z dekielkami {2} mm. Dekielki: {3}.").format(pl(2 * q.rz), pl(q.dlugosc), pl(dl), rodzaje)))


def sekcje_rury(strona):
    """Dokładniejsze ustawienia dla trybu zaawansowanego."""
    return [
        Sekcja(T("Rura i szuflada")).dodaj(strona.pole("rura_sciana"), strona.pole("szuflada_gr"), strona.pole("luz_szyn")),
        Sekcja(T("Dekielki rury")).dodaj(strona.pole("dekielek_gr"), strona.pole("dekielek_gwint"), strona.pole("luz_dekielka"),
                                      etykieta(T("Boki nakrętki"), "drugi"), strona.wybor("dekielek_uchwyt", dekielek.UCHWYTY),
                                      etykieta(T("Gwint ma skok 1,5 mm. Zanim wydrukujesz całą rurę, sprawdź luz na próbniku gwintu dekielka."), "trzeci", True)),
        Sekcja(T("Stożek i sonda")).dodaj(strona.pole("dekielek_stozek_dl"), strona.pole("dekielek_nos_sr"), strona.pole("dekielek_nos_dl"), strona.pole("dekielek_nos_otwor")),
        Sekcja(T("Uszczelka dekielków")).dodaj(strona.pole("rura_usz_gr"), strona.pole("rura_usz_scisk")),
    ]


def ulozenie(sesja, styl):
    """Strona „Układ” dla rury: jeden przycisk zamiast szukania na siatce."""
    return Sekcja(T("Układ w rurze")).dodaj(
        etykieta(T("Płytki stają jedna za drugą, a te ze złączami na końcach. Złącza i anteny trafiają na przemian do obu dekielków, przyciski na bok rury."), "drugi", True),
        guzik(T("Ułóż płytki w rzędzie"), sesja.uloz_w_rurze, "glowny", podp("uloz_w_rurze")),
        etykieta(T("Zablokowane elementy zostają na miejscu. Kolejność zmienisz, przeciągając płytki wzdłuż rury."), "trzeci", True))


def wiersze_montazu(sesja, e, d, lista_klasa):
    """Położenie płytki względem szuflady i strona, z której wsuwa się ją w szyny."""
    p, m = sesja.projekt["parametry"], e["mocowanie"]

    def zmien(**nowe):
        sesja.zmien(lambda _: m.update(nowe))

    if p["rura_wnetrze"] == "szuflada":
        gdzie = lista_klasa({"dno": T("Na szufladzie"), "spod": T("Pod szufladą")}, "spod" if e["montaz"] == "spod" else "dno")
        gdzie.wybrano.connect(lambda v: sesja.zmien(lambda _: e.update(montaz=v)))
        yield wiersz(T("Miejsce"), gdzie, "miejsce_w_rurze")
    if p["rura_wnetrze"] == "szyny":
        jak = lista_klasa(rura_wnetrze.W_SZYNACH, m.get("w_szynach", "auto"))
        jak.wybrano.connect(lambda v: zmien(w_szynach=v))
        yield wiersz(T("W szynach"), jak, "w_szynach")
        strona = lista_klasa({"auto": T("Dobierz"), "x-": T("Od lewej"), "x+": T("Od prawej")}, m.get("wsuwanie", "auto"))
        strona.wybrano.connect(lambda v: zmien(wsuwanie=v))
        yield wiersz(T("Wsuwana"), strona, "wsuwanie")


def na_osi(sesja, e):
    """Złącze dekielka na osi rury albo w dowolnym miejscu."""
    if uklad_rury.na_szufladzie(sesja.projekt["definicje"][e["typ"]]):
        return None
    c = dymek(QtWidgets.QCheckBox(T("Program wybiera miejsce na dekielku")), podp("na_osi"))
    c.setChecked(e["mocowanie"].get("na_osi", True))

    def zmien(tak):
        if tak:
            sesja.zmien(lambda _: e["mocowanie"].update(na_osi=True))
        else:
            sesja.zmien(lambda _: sesja.uwolnij_z_osi(e["id"]))
    c.clicked.connect(lambda v: zmien(bool(v)))
    return c
