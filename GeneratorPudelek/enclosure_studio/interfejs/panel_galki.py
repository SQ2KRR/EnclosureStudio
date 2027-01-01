"""Ustawienia gałki, która stoi luzem: nazwa, położenie, założenie na oś i powrót do generatora; wspólne dla obu trybów."""

import FreeCADGui as Gui

from ..rdzen import galka, galki
from ..rdzen.podpowiedzi import tekst as podp
from .kontrolki import Komunikat, Liczba, Lista, Sekcja, dymek, etykieta, guzik, pl, poziom
from .panel_diod import wiersz
from .qt import QtWidgets
from enclosure_studio.jezyk import T

NIGDZIE = ""


def opis(g):
    wzor = next((v[0] for k, v in galka.GOTOWE.items() if galka.gotowa(k) == (g["sr"], g["wys"], galka.pelne(g["ust"]))), T("Własna"))
    return T("{0}, Ø{1} × {2} mm").format(wzor, pl(g["sr"]), pl(g["wys"]))


def zaprojektuj(sesja, styl, ident):
    """Ponowne otwarcie generatora z tą samą gałką i tą samą osią."""
    from .okno_galki import OknoGalki      # okno wczytuje podgląd brył, a panel ma się otwierać szybko
    g = galki.znajdz(sesja.projekt, ident)
    okno = OknoGalki(styl, Gui.getMainWindow(), g["ust"], g["sr"], g["wys"], nazwa=g["nazwa"], os_luzem=g["os"])
    if okno.exec():
        sesja.zmien_galke(ident, sr=okno.sr, wys=okno.wys, ust=okno.ust, os=okno.os_wybrana)


def sekcja(sesja, styl, g, z_polozeniem=True):
    ident = g["id"]
    nazwa = dymek(QtWidgets.QLineEdit(g["nazwa"]), podp("galka_nazwa"))
    nazwa.editingFinished.connect(lambda: nazwa.text().strip() not in ("", g["nazwa"]) and sesja.zmien_galke(ident, nazwa=nazwa.text().strip()))
    s = Sekcja(T("Gałka luzem")).dodaj(nazwa, etykieta(opis(g), "drugi", True))
    plan = sesja.calosc
    osie = {k.wlasciciel: sesja.element(k.wlasciciel)["nazwa"] for k in galki.osie(plan)} if plan else {}
    if osie:
        na = Lista({NIGDZIE: T("Stoi luzem"), **osie}, NIGDZIE)
        na.wybrano.connect(lambda i: i and sesja.zaloz_galke(ident, i))
        s.dodaj(wiersz(T("Załóż na"), na, "galka_zaloz_na"), etykieta(T("Możesz też przeciągnąć ją myszą na planszy albo na modelu: blisko osi sama na nią wskoczy."), "trzeci", True))
    else:
        s.dodaj(etykieta(T("Dodaj z biblioteki enkoder albo potencjometr, a potem przeciągnij na niego gałkę."), "trzeci", True))
    if z_polozeniem:
        for pole, tytul in (("x", T("X środka")), ("y", T("Y środka"))):
            liczba = Liczba(-900, 900, g[pole], krok=1.0)
            liczba.valueChanged.connect(lambda v, n=pole: sesja.zmien_galke(ident, **{n: v}))
            s.dodaj(wiersz(tytul, liczba, f"polozenie_{pole}"))
    s.dodaj(poziom(guzik(T("Zaprojektuj gałkę…"), lambda: zaprojektuj(sesja, styl, ident), podpowiedz=podp("zaprojektuj_galke")),
                   guzik(T("Usuń"), lambda: (sesja.zaznacz([ident]), sesja.usun_zaznaczone()), podpowiedz=podp("usun"))))
    if sesja.projekt.get("bez_obudowy"):
        s.dodaj(Komunikat(styl, "informacja", T("W projekcie jest sama gałka, więc obudowa nie powstanie.")),
                guzik(T("Dodaj obudowę"), lambda: sesja.zmien(lambda p: p.update(bez_obudowy=False)), podpowiedz=podp("dodaj_obudowe")))
    return s
