"""Przykręcana ramka, która dociska szybkę do uszczelki TPU.

Kieszeń w pokrywie jest stała, a o grubość szybki skraca się docisk ramki.
Ta sama pokrywa przyjmie więc cienki PET z butelki i trzymilimetrową pleksi:
po zmianie szybki drukuje się od nowa tylko ramkę.

Wkręty wchodzą w pokrywę nieprzelotowo i stoją poza uszczelką, dlatego nie
otwierają drogi wodzie. Ramka jest tak wysoka, żeby cały wkręt się schował.
"""

import math
from dataclasses import dataclass

from . import styk, uszczelka, wkrety
from .ksztalty import DODAJ, OTWOR, obrecz, pudlo, slup, walec
from enclosure_studio.jezyk import T

WYPELNIENIE_ROWKA = 90.0
PRZY_OKNIE, PRZY_BRZEGU = 0.9, 0.8      # gładkie pasy pod szybką po obu stronach rowka
POD_ROWKIEM = 1.2
LUZ_SZYBKI = 0.3                         # na stronę
LUZ_DOCISKU = 0.25
SZCZELINA = 0.2                          # ramka opiera się na szybce, a nie na pokrywie; to wyrównuje błąd grubości
PRZY_KIESZENI = 0.8
PRZY_LBIE = 1.2
NAJMNIEJ_POD_LBEM = 3.0
PODEST = 1.2                             # pod ramką nie stoi woda, a wkręt ma dłuższy gwint
ROZSTAW = 50.0
SCIECIE, FAZA = 3.5, 1.6


@dataclass(frozen=True)
class Oprawa:
    """Odsunięcia od pola obrazu (w płaszczyźnie) i wysokości wzdłuż osi złącza."""

    pole: tuple             # (połowa szerokości, połowa wysokości, promień) pola obrazu
    margines: float
    rowek: uszczelka.Rowek
    polaczenie: wkrety.Polaczenie
    siedzisko: float        # wysokość, na której leży szybka
    szybka_gr: float
    podstawa: float         # wierzch pokrywy albo podestu
    wysokosc: float         # wierzch ramki ponad podstawą
    podest: float
    uszczelka: uszczelka.Przekroj

    def prostokat(self, d):
        s, w, r = self.pole
        return -s - d, -w - d, s + d, w + d

    def promien(self, d):
        return self.pole[2] + d

    @property
    def os_uszczelki(self):
        return self.margines + PRZY_OKNIE + self.rowek.szerokosc / 2

    @property
    def szybka(self):
        return self.margines + PRZY_OKNIE + self.rowek.szerokosc + PRZY_BRZEGU

    @property
    def kieszen(self):
        return self.szybka + LUZ_SZYBKI

    @property
    def os_wkretow(self):
        return self.kieszen + PRZY_KIESZENI + self.polaczenie.wkret["otwor"] / 2

    @property
    def zewnatrz(self):
        return self.os_wkretow + self.polaczenie.wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA + PRZY_LBIE

    @property
    def docisk(self):
        """Wysokość, na której ramka dotyka szybki."""
        return self.siedzisko + self.szybka_gr

    @property
    def szczyt(self):
        return self.podstawa + self.wysokosc

    @property
    def wkrety(self):
        """Środki wkrętów: naroża i środki długich boków."""
        x0, y0, x1, y1 = self.prostokat(self.os_wkretow)
        ile_x, ile_y = (max(math.ceil((b - a) / ROZSTAW - 1e-9), 1) for a, b in ((x0, x1), (y0, y1)))
        poziome = [(x0 + (x1 - x0) * k / ile_x, y) for k in range(ile_x + 1) for y in (y0, y1)]
        return poziome + [(x, y0 + (y1 - y0) * k / ile_y) for k in range(1, ile_y) for x in (x0, x1)]


def uzywana(p):
    return p["szybka"] and p["mocowanie_szybki"] == "ramka"


def policz(p, z, wkret, margines, wew, nad_grzbietem=False):
    """Wymiary ramki dla okna `z`; `nad_grzbietem` skraca wkręty tam, gdzie pokrywa ma od spodu rowek grzbietu."""
    wymiary = "daszkowy", p["szybka_usz_szer"], p["szybka_usz_wys"], p["szybka_usz_scisk"]
    rowek = uszczelka.rowek(*wymiary, WYPELNIENIE_ROWKA)
    siedzisko = wew + math.ceil((POD_ROWKIEM + rowek.glebokosc) * 10 - 1e-6) / 10
    ubytek = styk.wys_grzbietu(p) + 0.3 if nad_grzbietem else 0.0
    podest = 0.0
    if styk.z_wpustem(p):
        # Podest da się wydrukować tylko na pokrywie leżącej płaskim spodem na stole.
        podest = max(PODEST, wkret["min_zazebienie"] + wkrety.ZAPAS_CZUBKA + wkrety.MIN_DNO + ubytek - p["pokrywa"])
    material = p["pokrywa"] + podest - ubytek
    pod_lbem = max(wkret["dlugosc"] + wkrety.ZAPAS_CZUBKA + wkrety.MIN_DNO - material, NAJMNIEJ_POD_LBEM)
    wysokosc = max(pod_lbem + wkret["wysokosc_lba"] + 0.3, p["ramka_okna_wys"])
    pole = z.gniazdo["szer"] / 2, z.gniazdo["wys"] / 2, z.gniazdo.get("r", 0.0)
    return Oprawa(pole, margines, rowek, wkrety.dobierz(wkret, pod_lbem, material), siedzisko, p["szybka_gr"],
                  wew + p["pokrywa"] + podest, wysokosc, podest, uszczelka.do_rowka(*wymiary, rowek, p["szybka_usz_dodatek"]))


def polowy_w_swiecie(z, o):
    """Połowa zajętego miejsca wzdłuż osi X i Y obudowy, niezależnie od obrotu wyświetlacza."""
    s, w = o.pole[0] + o.zewnatrz, o.pole[1] + o.zewnatrz
    return tuple(abs(z.szerokosc[i]) * s + abs(z.wysokosc[i]) * w for i in range(2))


def nad_grzbietem(p, z, o, w):
    """Czy któryś wkręt trafia nad rowek, w który wchodzi grzbiet korpusu."""
    if not styk.z_wpustem(p) or not styk.wys_grzbietu(p):
        return False
    r, szer = o.polaczenie.wkret["otwor"] / 2 + 0.6, styk.WPUST_GR + styk.LUZ_WPUSTU
    for x, y in _w_swiecie(z, o):
        do_scianki = min(x - w.x0, w.x1 - x, y - w.y0, w.y1 - y)
        if -szer - r < do_scianki < styk.LUZ_WPUSTU + r:
            return True
    return False


def _w_swiecie(z, o):
    for a, b in o.wkrety:
        yield tuple(z.punkt[i] + a * z.szerokosc[i] + b * z.wysokosc[i] for i in range(2))


# ------------------------------------------------------------------ kształty

def _osmiokat(o, d, sciecie):
    x0, y0, x1, y1 = o.prostokat(d)
    c = sciecie
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def _pole(czesc, dzialanie, o, d, z0, z1, u, opis, e, rozszerzenie=0.0):
    return pudlo(czesc, dzialanie, *o.prostokat(d), z0, z1, u, opis, e, o.promien(d), rozszerzenie)


def w_pokrywie(o, z, wew, u):
    e, rowek = z.element, o.os_uszczelki + o.rowek.szerokosc / 2
    wynik = [_pole("pokrywa", OTWOR, o, o.margines, wew - 0.5, o.siedzisko + 0.5, u, z.nazwa, e),
             _pole("pokrywa", OTWOR, o, o.kieszen, o.siedzisko, o.podstawa + 1.0, u, T("gniazdo szybki"), e),
             obrecz("pokrywa", OTWOR, *o.prostokat(rowek), o.promien(rowek), o.rowek.szerokosc, o.siedzisko - o.rowek.glebokosc, o.siedzisko + 0.5, u, T("rowek uszczelki szybki"), e)]
    if o.podest:
        wynik += slup("pokrywa", _osmiokat(o, o.zewnatrz, SCIECIE), o.podstawa - o.podest - 0.4, o.podstawa, T("ramka okna"), uklad=u, wlasciciel=e)
    r = o.polaczenie.wkret["otwor"] / 2
    return wynik + [walec("pokrywa", OTWOR, x, y, r, o.podstawa - o.polaczenie.glebokosc, o.podstawa + 0.5, u, T("otwór wkręta ramki"), e) for x, y in o.wkrety]


def ramka(o, z, u, kompensacja=0.0):
    czesc, e, dol = f"oprawa_{z.element}", z.element, o.podstawa + SZCZELINA
    wkret = o.polaczenie.wkret
    wynik = slup(czesc, _osmiokat(o, o.zewnatrz, SCIECIE), dol, o.szczyt, T("ramka szybki"), faza_gora=FAZA, uklad=u, wlasciciel=e)
    if o.docisk < dol - 0.01:
        wynik.append(_pole(czesc, DODAJ, o, o.kieszen - LUZ_DOCISKU, o.docisk, dol + 0.3, u, T("ramka szybki"), e))
    elif o.docisk > dol + 0.01:
        wynik.append(_pole(czesc, OTWOR, o, o.kieszen, dol - 1.0, o.docisk, u, T("miejsce na szybkę"), e))
    # Okno ramki rozchyla się ku górze, żeby ekran było widać także z ukosa.
    od, leb = o.margines + 0.4, wkret["srednica_lba"] / 2 + wkrety.LUZ_LBA
    do = min(o.os_wkretow - leb - 1.0, od + 0.8 * (o.szczyt - o.docisk))
    wynik.append(_pole(czesc, OTWOR, o, od, min(o.docisk, dol) - 0.1, o.szczyt + 0.01, u, T("światło ramki"), e, max(do - od, 0.0)))
    for x, y in o.wkrety:
        wynik += [walec(czesc, OTWOR, x, y, (wkret["przelot"] + kompensacja) / 2, dol - 1.0, o.szczyt + 1.0, u, T("przelot wkręta"), e),
                  walec(czesc, OTWOR, x, y, leb, o.szczyt - wkret["wysokosc_lba"] - 0.3, o.szczyt + 1.0, u, T("zagłębienie łba"), e)]
    return wynik


def szybka(o, z, u):
    return pudlo(f"szybka_{z.element}", DODAJ, *o.prostokat(o.szybka), o.siedzisko, o.docisk, u, "szybka", z.element, o.promien(o.szybka))


def uwagi(p, z, o):
    pogrub = o.polaczenie.wkret["min_zazebienie"] - o.polaczenie.zazebienie
    if pogrub > 1e-6:
        yield "blad", (T("{0}: wkręt ramki trzyma w pokrywie tylko na {1:.1f} mm; pogrub pokrywę do {2:.1f} mm albo wybierz styk „Grzbiet i płaska pokrywa”, który dodaje podest").format(z.nazwa, o.polaczenie.zazebienie, p['pokrywa'] + pogrub))
    if o.podstawa - o.siedzisko < 0.3:
        yield "blad", T("{0}: pokrywa jest za cienka na rowek uszczelki szybki; pogrub ją").format(z.nazwa)
    if o.uszczelka.szer < uszczelka.NAJWEZSZA:
        yield "ostrzezenie", T("{0}: pogrubiona uszczelka szybki ma tylko {1:.1f} mm szerokości, żeby zmieścić się w rowku; dodaj mniej wysokości").format(z.nazwa, o.uszczelka.szer)
    na_wkret = nacisk(p, o) * _obwod(o) / len(o.wkrety)
    if na_wkret > uszczelka.SILA_WKRETA.get(o.polaczenie.wkret["srednica"], 90.0):
        yield "ostrzezenie", T("{0}: uszczelka szybki odpycha ramkę z siłą ok. {1:.0f} N na wkręt; zmniejsz jej ścisk albo szerokość").format(z.nazwa, na_wkret)
    if p["szybka_gr"] < 0.8:
        yield "informacja", (T("{0}: szybkę {1:.2f} mm wytnij według wzornika z eksportu, z gładkiego miejsca: przetłoczenie butelki biegnące nad uszczelką będzie przeciekać").format(z.nazwa, p['szybka_gr']))


def nacisk(p, o):
    """Szacowana siła uszczelki na milimetr obwodu."""
    q = o.uszczelka
    return uszczelka.nacisk_liniowy(q.rodzaj, q.szer, q.wys, q.scisk, p["uszczelka_material"], p["uszczelka_gestosc"])


def _obwod(o):
    x0, y0, x1, y1 = o.prostokat(o.os_uszczelki)
    return uszczelka.obwod_zaokraglony(x1 - x0, y1 - y0, o.promien(o.os_uszczelki))
