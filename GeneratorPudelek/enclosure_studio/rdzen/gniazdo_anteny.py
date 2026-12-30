"""Gniazdo do anteny G 1/2: antena wkręca się wprost w obudowę, bez nakrętki w środku.

Gwint anteny ma prawie 15 mm, a ścianka 3 mm, więc brakującą długość daje
mufa. W ściance wychodzi do środka, w pokrywie w tę stronę, w którą drukuje
się bez podpór. Kołnierz anteny ma własną uszczelkę w rowku, dlatego
obudowa daje jej tylko płaskie, gładkie pole.

Położenie zwojów jest częścią standardu „Złącze Studio”: szczyt zwoju anteny
przecina kierunek +x w płaszczyźnie pola, więc antena wkręcona w dowolną
obudowę zatrzymuje się w tym samym położeniu.
"""

import math

from .ksztalty import DODAJ, OTWOR, gwint, pryzmat, pudlo, walec
from .przestrzen import Uklad, suma, wektorowy
from enclosure_studio.jezyk import T

RODZAJ = "antena"
SCIANKA_MUFY = 2.6
WYSTAJE = 0.6                # pole przed brzegiem pokrywy: kołnierz ma ścisnąć uszczelkę, a nie oprzeć się o pokrywę
STOZEK = 3.0                 # mufa grubsza przy ściance
FAZA = 0.5
ZAPAS_POLA = 0.1
PODPORA = 0.72               # szerokość podpory względem mufy; węższa zostawiłaby nawis ponad 45°
GLADKIE_POLE = 48.0          # tyle zajmuje kołnierz anteny; tu nie ma faktury ani żeber


def wysuniecie(p, pas):
    return max(pas - p["sciana"], 0.0) + WYSTAJE


def na_zewnatrz(p, montaz):
    """Czy mufa wychodzi ponad pokrywę. Pokrywa z grzbietem drukuje się licem do góry, więc od spodu wisiałaby w powietrzu."""
    return montaz == "pokrywa" and p["uszczelnienie"] and p["styk_pokrywy"] == "wpust"


def lico(p, pas, montaz):
    """Najmniejsza odległość pola od wewnętrznego lica ścianki albo pokrywy."""
    return p["pokrywa"] if montaz == "pokrywa" else p["sciana"] + wysuniecie(p, pas)


def promien_pola(z):
    return z.panel["pole_sr"] / 2 + ZAPAS_POLA


def gladkie_pole(z):
    """Promień miejsca, które na ściance zajmuje kołnierz anteny, także wtedy, gdy opiera się tylko środkiem."""
    return max(GLADKIE_POLE, z.panel["kolnierz_sr"], z.panel["pole_sr"]) / 2 + ZAPAS_POLA


def pole_anteny(z):
    """Promień miejsca, które przed ścianką zajmuje cała antena; tu nie mogą stać uszy, słupy śrub ani łapy."""
    return max(gladkie_pole(z), z.panel["antena_sr"] / 2 + 1.0)


def _promienie(p, q):
    """(rdzeń, dno bruzdy, zewnętrzna ścianka mufy)."""
    rdzen, szczyt = q["gwint_rdzen"] / 2 + p["luz_anteny"], q["gwint_sr"] / 2 + p["luz_anteny"]
    return rdzen, szczyt, szczyt + SCIANKA_MUFY


def nad_osia(p, z, szczelina, listwa):
    """Odległość osi gniazda od brzegu korpusu: pole ma się zmieścić pod stykiem, a mufa pod listwą pokrywy."""
    mufa = _promienie(p, z.panel)[2] + min(z.panel["wsun"], STOZEK)
    return max(promien_pola(z) + szczelina + 0.2, mufa + listwa)


def brak_pod_osia(p, z):
    """O ile podnieść gniazdo, żeby pole nie wyszło poniżej stołu drukarki."""
    return max(promien_pola(z) - p["dno"] - z.punkt[2], 0.0)


def uklad(z):
    """Oś z na zewnątrz, y w górę i x w prawo dla patrzącego z zewnątrz; w pokrywie x i y jak na planszy."""
    if abs(z.os[2]) > 0.5:
        return Uklad(((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), z.punkt)
    x, y = wektorowy((0.0, 0.0, 1.0), z.os), (0.0, 0.0, 1.0)
    return Uklad(tuple((x[i], y[i], z.os[i]) for i in range(3)), z.punkt)


def ksztalty(p, z, wew, czesc, faza_dna=0.0):
    """Kształty gniazda; `wew` to położenie wewnętrznego lica wzdłuż osi złącza."""
    q, e, u = z.panel, z.element, uklad(z)
    czolo = wew + q["lico"]
    tyl = czolo - q["mufa_dl"]
    rdzen, szczyt, mufa = _promienie(p, q)
    wynik = _pole_w_pokrywie(p, z, wew, czolo, u) if czesc == "pokrywa" else _pole_na_sciance(p, z, wew, czolo, u, faza_dna)
    if wew - tyl > 0.05:
        wynik.append(walec(czesc, DODAJ, 0, 0, mufa, tyl, wew + 0.3, u, T("mufa anteny"), e, min(wew - tyl, STOZEK)))
        if czesc == "korpus":
            b = PODPORA * mufa
            wynik.append(pudlo(czesc, DODAJ, -b, -z.punkt[2] - 0.3, b, 0.0, tyl, wew + 0.3, u, T("podpora mufy"), e))
    # Początek helisy leży o całkowitą liczbę skoków pod polem: to ustala fazę zwojów.
    od = czolo - (math.ceil(q["mufa_dl"] / q["gwint_skok"]) + 1) * q["gwint_skok"]
    glebokosc = szczyt - rdzen + FAZA
    return wynik + [
        gwint(czesc, 0, 0, rdzen, szczyt, q["gwint_skok"], od, czolo + q["gwint_skok"], u, T("gwint {0}").format(z.nazwa), e, zarys(q)),
        walec(czesc, OTWOR, 0, 0, rdzen, tyl - 1, czolo + 1, u, T("rdzeń {0}").format(z.nazwa), e),
        walec(czesc, OTWOR, 0, 0, rdzen, czolo - glebokosc, czolo + 0.01, u, T("faza {0}").format(z.nazwa), e, glebokosc)]


def zarys(q):
    """Kąt 55° i dno bruzdy P/6, tak jak w nakrętce anteny."""
    return q["gwint_kat"], q["gwint_skok"] / 12


def _pole_w_pokrywie(p, z, wew, czolo, u):
    zew = wew + p["pokrywa"]
    if czolo <= zew + 0.05:
        return []
    return [walec("pokrywa", DODAJ, 0, 0, promien_pola(z), zew - 0.3, czolo, u, T("pole anteny"), z.element)]


def _pole_na_sciance(p, z, wew, czolo, u, faza):
    """Płaskie pole stojące na stole drukarki, więc bez podpór; u góry ścięte jak kołnierz dławika."""
    r, zew, dol = promien_pola(z), wew + p["sciana"], -p["dno"] - z.punkt[2]
    k = r * math.tan(math.pi / 8)
    zarys_pola = [(-r, dol + faza), (r, dol + faza), (r, k), (k, r), (-k, r), (-r, k)]
    wynik = [pryzmat("korpus", DODAJ, zarys_pola, zew - 0.3, czolo, u, T("pole anteny"), z.element)]
    if faza > 0.05:
        wynik.append(_stopa_pola(z, r, zew, czolo, dol, faza))
    return wynik


def _stopa_pola(z, r, zew, czolo, dol, faza):
    """Dolna krawędź pola dostaje tę samą fazę co korpus, żeby pierwsza warstwa nie wystawała."""
    gora, bok = (0.0, 0.0, 1.0), wektorowy(z.os, (0.0, 0.0, 1.0))
    w_bok = Uklad(tuple((z.os[i], gora[i], bok[i]) for i in range(3)), z.punkt)
    skos = min(faza, czolo - zew)
    profil = [(zew - 0.3, dol), (czolo - skos, dol), (czolo, dol + skos), (czolo, dol + faza + 0.01), (zew - 0.3, dol + faza + 0.01)]
    return pryzmat("korpus", DODAJ, profil, -r, r, w_bok, T("cokół pola anteny"), z.element)


def uszczelka(z, wew):
    """Pierścień TPU do rowka w kołnierzu anteny; leży na polu gniazda."""
    q, u, czolo, nazwa = z.panel, uklad(z), wew + z.panel["lico"], f"uszczelka_zlacza_{z.element}"
    return [walec(nazwa, DODAJ, 0, 0, q["usz_zew"] / 2, czolo, czolo + q["usz_gr"], u, T("uszczelka anteny"), z.element),
            walec(nazwa, OTWOR, 0, 0, q["usz_wew"] / 2, czolo - 1, czolo + q["usz_gr"] + 1, u, T("otwór uszczelki anteny"), z.element)]


def uwagi(p, z, brzeg):
    """[(poziom, treść)] o położeniu gniazda w ściance."""
    wynik, r = [], promien_pola(z)
    if z.panel["pole_sr"] / 2 < z.panel["usz_zew"] / 2 + 1.0:
        wynik.append(("blad", T("{0}: pole Ø{1:g} mm jest za małe dla uszczelki Ø{2:g} mm").format(z.nazwa, z.panel['pole_sr'], z.panel['usz_zew'])))
    if z.punkt[2] + r > brzeg + 0.05:
        wynik.append(("blad", T("{0}: pole sięga {1:.1f} mm nad styk z pokrywą i uszczelka anteny nie miałaby oparcia; opuść gniazdo").format(z.nazwa, z.punkt[2] + r - brzeg)))
    pod_dnem = z.panel["kolnierz_sr"] / 2 - p["dno"] - z.punkt[2]
    if pod_dnem > 0.05:
        rada = T(" Z łapami do przykręcenia wybierz podparcie „Cały kołnierz”.") if p["uszy"] != "brak" else ""
        wynik.append(("ostrzezenie" if rada else "informacja", T("{0}: kołnierz anteny wystaje {1:.1f} mm poniżej dna, więc obudowa z anteną nie położy się na płasko.{2}").format(z.nazwa, pod_dnem, rada)))
    return wynik


def srodek_uszczelki(z, wew):
    return suma(z.punkt, z.os, wew + z.panel["lico"])
